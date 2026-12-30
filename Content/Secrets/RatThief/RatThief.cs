using System;
using System.IO;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatThief
{
	/// <summary>
	/// The rat thief of Loot Stolen (0.29.0, user: "a small (0.75x of player) rat thief must spawn digging out of the ground
	/// (reference for rat design on image of the prompt for you to follow) and it goes to verify the chest, when damaged a scene
	/// must play of him swearing at the player then digging away leaving 5 platinum coins behind and completing the quest. if it
	/// is not hit by a player for 8 seconds it just steals the most valuable item of the chest and diggs away (does not complete
	/// the quest, players must repeat process)"). Only <see cref="RatQuestSystem"/> sends him.
	/// <list type="number">
	/// <item><b>Emerge</b> (<see cref="EmergeTicks"/>): he rises out of the floor beside the chest, drawn cut off at the floor
	/// line, the floor's own dust thrown up. Untouchable.</item>
	/// <item><b>Sneak</b> to the chest on tiptoe, then <b>Rummage</b> in it. From the moment he is out, the clock runs: hit him
	/// (any player's hit: town NPCs never target him, his contact damage being 0, decompiled <c>NPC.AI_007_TownEntities</c>,
	/// and traps can't hurt him) and he is caught; leave him <see cref="StealTicks"/> and he takes the chest's most valuable
	/// item (<see cref="RatQuestSystem.Worth"/>; the whole stack) into the rat's stash and holds it over his head.</item>
	/// <item>Caught: <b>Swear</b> (<see cref="SwearTicks"/>): he spins on whoever hit him, stamps and shakes his fist under a
	/// bubble of grawlix; then he <b>digs away</b>, and where he went down lie 5 Platinum Coins: Loot Stolen is done.</item>
	/// <item>Not caught: he digs away with the loot (or empty-handed when the chest was emptied or gone).</item>
	/// </list>
	/// He never dies (<see cref="CheckDead"/>: life back to 1, as the bosses' cinematic does) and never despawns on his own
	/// (<see cref="CheckActive"/>); he leaves by digging, at the latest after <see cref="MaxLifeTicks"/>. The server decides
	/// every step (ai[0] the phase, ai[1] its clock, ai[2] the chest + 1, ai[3] the stolen item's type; the floor line rides the
	/// extra AI); clients only draw.
	/// </summary>
	public class RatThief : CogpunkNPC
	{
		private enum Phase { Emerge, Sneak, Rummage, Swear, DigAway, Flee }

		/// <summary>0.75 of the player's 20 x 42 hitbox (the user's size).</summary>
		public const int Width = 16, Height = 30;
		public const int Life = 80;                                    // never dies; enough that a weak hit doesn't show as lethal
		public const int EmergeTicks = 40, DigTicks = 44;
		public const int StealTicks = 8 * 60;                          // "if it is not hit by a player for 8 seconds"
		public const int GiveUpTicks = StealTicks + 4 * 60;            // can't reach the chest: away empty-handed
		public const int SwearTicks = 130;
		public const int MaxLifeTicks = 40 * 60;
		public const float SneakSpeed = 1.4f, SneakAccel = 0.12f;
		public const float ReachX = 10f;                               // px from the chest's side where he stops
		public const float StealReach = 56f;                           // px from the chest's centre he can take from
		public const int CoinReward = 5;                               // "leaving 5 platinum coins behind"
		// the sheet (art/secrets/make_rat_thief_art.py): 24 x 20 art cells at 2x, stacked with 2 px between them, facing right
		public const int CellW = 48, CellH = 40, Gap = 2, Frames = 19;
		public const int FootX = 24;                                   // px from the cell's left to his feet (facing right)
		public const int IdleFrame = 0, IdleCount = 2, SneakFrame = 2, SneakCount = 6, RummageFrame = 8, RummageCount = 3;
		public const int SwearFrame = 11, SwearCount = 4, DigFrame = 15, DigCount = 2, CarryFrame = 17, CarryCount = 2;
		public const int HeadTop = 2;                                  // px from the cell's top to the top of his head (the ear)
		public const int BubbleW = 40, BubbleH = 26, BubbleFrames = 4;

		private static Asset<Texture2D> bubble;
		private static readonly SoundStyle DigSound = SoundID.Dig with { Pitch = 0.25f, Volume = 0.8f, MaxInstances = 2 };
		private static readonly SoundStyle SqueakSound = SoundID.NPCHit1 with { Pitch = 0.9f, Volume = 0.7f };

		private float floorY;                                          // px: the floor line he digs through (synced)
		private int exposed;                                           // server: ticks since he came out
		private Point chestTile;                                       // server: the chest's top-left when he was sent
		private int lastPhase = -1;                                    // clients: phase changes (their one-shot sounds)

		private Phase CurrentPhase => (Phase)(int)NPC.ai[0];
		private ref float Timer => ref NPC.ai[1];
		private int ChestIndex => (int)NPC.ai[2] - 1;
		private int StolenType => (int)NPC.ai[3];
		private static bool IsAuthority => Main.netMode != NetmodeID.MultiplayerClient;

		public override void SetStaticDefaults() {
			CogpunkSets.Beast[Type] = true;
			Main.npcFrameCount[Type] = Frames;
			NPCID.Sets.CantTakeLunchMoney[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });   // a secret
			NPCID.Sets.ImmuneToRegularBuffs[Type] = true;              // no damage over time: only a hit counts
			bubble = DepthLayers.RequestOptional(Texture + "_Bubble");
		}

		public override void Unload() {
			bubble = null;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, 0, 0);
			NPC.damage = 0;
			NPC.knockBackResist = 0f;
			NPC.aiStyle = -1;
			NPC.lavaImmune = true;
			NPC.dontTakeDamageFromHostiles = true;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.dontTakeDamage = true;
			NPC.npcSlots = 0f;
			NPC.value = 0f;
			NPC.HitSound = SqueakSound;
			NPC.DeathSound = null;
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => 0f;    // only RatQuestSystem sends him

		public override bool CheckActive() => false;                       // he leaves by digging, never by despawning

		public override bool CheckDead() {
			NPC.life = Math.Max(1, NPC.life);
			return false;
		}

		public override bool? DrawHealthBar(byte hbPosition, ref float scale, ref Vector2 position) => false;

		/// <summary>Server: the floor row came in ai[3] (<see cref="RatQuestSystem"/>'s spawn); kept as the floor line, ai[3] freed
		/// for the loot; the chest's spot remembered so a chest built over the same index can't be robbed.</summary>
		public override void OnSpawn(IEntitySource source) {
			floorY = NPC.ai[3] * 16f;
			NPC.ai[3] = 0f;
			int i = ChestIndex;
			chestTile = i >= 0 && i < Main.maxChests && Main.chest[i] != null ? new Point(Main.chest[i].x, Main.chest[i].y) : Point.Zero;
			NPC.direction = NPC.spriteDirection = 1;
			if (i >= 0 && i < Main.maxChests && Main.chest[i] != null) {
				NPC.direction = NPC.spriteDirection = (Main.chest[i].x + 1) * 16f > NPC.Center.X ? 1 : -1;
			}
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(floorY);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			floorY = reader.ReadSingle();
		}

		private Chest TargetChest {
			get {
				int i = ChestIndex;
				if (i < 0 || i >= Main.maxChests || Main.chest[i] is not Chest chest || chest.x != chestTile.X || chest.y != chestTile.Y) {
					return null;
				}
				return chest;
			}
		}

		private void ChangePhase(Phase next) {
			NPC.ai[0] = (int)next;
			Timer = 0f;
			NPC.netUpdate = true;
		}

		/// <summary>Server: gone, quietly (no loot, no death), as vanilla despawns (decompiled <c>NPC.CheckActive</c>).</summary>
		private void Leave() {
			RatQuestSystem.RatLeft();
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NPC.netSkip = -1;
				NPC.life = 0;
				NetMessage.SendData(MessageID.SyncNPC, -1, -1, null, NPC.whoAmI);
			}
		}

		// AI

		public override void AI() {
			Timer++;
			Phase phase = CurrentPhase;
			bool digging = phase is Phase.Emerge or Phase.DigAway or Phase.Flee;
			NPC.noGravity = digging;
			NPC.noTileCollide = digging;
			NPC.dontTakeDamage = phase is not (Phase.Sneak or Phase.Rummage);
			NPC.spriteDirection = NPC.direction;
			if (IsAuthority && phase is Phase.Sneak or Phase.Rummage) {
				exposed++;
			}
			if (IsAuthority && Timer > MaxLifeTicks && phase is not (Phase.DigAway or Phase.Flee)) {
				StartDig(Phase.Flee);
				return;
			}
			switch (phase) {
				case Phase.Emerge:
					Rise(1f - Ease(Timer / EmergeTicks));
					if (IsAuthority && Timer >= EmergeTicks) {
						NPC.Bottom = new Vector2(NPC.Bottom.X, floorY);
						ChangePhase(Phase.Sneak);
					}
					break;
				case Phase.Sneak:
					Sneak();
					break;
				case Phase.Rummage:
					NPC.velocity.X *= 0.7f;
					if (IsAuthority) {
						FaceChest();
						if (exposed >= StealTicks) {
							Steal();
						}
					}
					break;
				case Phase.Swear:
					NPC.velocity.X = 0f;
					if (IsAuthority && Timer >= SwearTicks) {
						StartDig(Phase.DigAway);
					}
					break;
				case Phase.DigAway:
				case Phase.Flee:
					Rise(Ease(Timer / DigTicks));
					if (IsAuthority && Timer >= DigTicks) {
						Gone(phase == Phase.DigAway);
					}
					break;
			}
			if (!Main.dedServ) {
				Effects(phase);
			}
		}

		private static float Ease(float t) {
			t = MathHelper.Clamp(t, 0f, 1f);
			return t * t * (3f - 2f * t);
		}

		/// <summary>Under the floor by <paramref name="below"/> (0: standing on it, 1: a whole body under it).</summary>
		private void Rise(float below) {
			NPC.velocity = Vector2.Zero;
			if (floorY > 0f) {
				NPC.Bottom = new Vector2(NPC.Bottom.X, floorY + Height * MathHelper.Clamp(below, 0f, 1f));
			}
		}

		private void FaceChest() {
			Chest chest = TargetChest;
			if (chest == null) {
				return;
			}
			int dir = (chest.x + 1) * 16f > NPC.Center.X ? 1 : -1;
			if (dir != NPC.direction) {
				NPC.direction = dir;
				NPC.netUpdate = true;
			}
		}

		/// <summary>On tiptoe to the near side of the chest; there, he rummages. A chest gone: away. Stuck: he rummages where he
		/// is (and takes nothing unless in reach).</summary>
		private void Sneak() {
			if (!IsAuthority) {
				return;                                                // clients follow the synced velocity
			}
			Chest chest = TargetChest;
			if (chest == null) {
				StartDig(Phase.Flee);
				return;
			}
			float left = chest.x * 16f, right = (chest.x + 2) * 16f;
			float goal = NPC.Center.X < left ? left - ReachX - Width * 0.5f : NPC.Center.X > right ? right + ReachX + Width * 0.5f : NPC.Center.X;
			float dx = goal - NPC.Center.X;
			if (Math.Abs(dx) <= 3f || Timer > 5 * 60) {
				NPC.velocity.X = 0f;
				ChangePhase(Phase.Rummage);
				FaceChest();
				return;
			}
			int dir = dx > 0f ? 1 : -1;
			if (dir != NPC.direction) {
				NPC.direction = dir;
				NPC.netUpdate = true;
			}
			NPC.velocity.X = MathHelper.Clamp(NPC.velocity.X + dir * SneakAccel, -SneakSpeed, SneakSpeed);
			Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
		}

		/// <summary>Server: eight seconds unseen: the chest's most valuable stack (the first one when nothing is worth anything)
		/// goes into the rat's stash, the chest slot is sent, the world is told; out of reach after <see cref="GiveUpTicks"/>,
		/// he goes empty-handed.</summary>
		private void Steal() {
			Chest chest = TargetChest;
			Vector2 centre = chest == null ? NPC.Center : new Vector2((chest.x + 1) * 16f, (chest.y + 1) * 16f);
			bool inReach = chest != null && Vector2.Distance(centre, NPC.Center) <= StealReach;
			if (!inReach) {
				if (chest == null || exposed >= GiveUpTicks) {
					StartDig(Phase.Flee);
				}
				return;
			}
			int best = -1;
			long bestWorth = 0L;
			int count = Math.Min(chest.item.Length, Chest.maxItems);
			for (int s = 0; s < count; s++) {
				Item item = chest.item[s];
				if (item == null || item.IsAir) {
					continue;
				}
				long worth = RatQuestSystem.Worth(item);
				if (best < 0 || worth > bestWorth) {
					best = s;
					bestWorth = worth;
				}
			}
			if (best >= 0) {
				Item taken = chest.item[best].Clone();
				chest.item[best].TurnToAir();
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncChestItem, -1, -1, null, ChestIndex, best);
				}
				RatQuestSystem.AddToStash(taken);
				NPC.ai[3] = taken.type;
				RatQuestSystem.Announce("Mods.Cogpunk.Secrets.RatThief.Stole", "[i:" + taken.type + "]");
			}
			StartDig(Phase.Flee);
		}

		private void StartDig(Phase dig) {
			floorY = NPC.Bottom.Y;
			NPC.velocity = Vector2.Zero;
			ChangePhase(dig);
		}

		/// <summary>Server: under the floor for good. Caught: the coins where he went down and the quest done.</summary>
		private void Gone(bool caught) {
			if (caught) {
				Rectangle spot = new((int)NPC.Center.X - 8, (int)floorY - 16, 16, 16);
				SafeSpawn.TryNewItem(NPC.GetSource_Loot(), spot, ItemID.PlatinumCoin, CoinReward, out _);
				RatQuestSystem.Complete();
			}
			Leave();
		}

		/// <summary>Every side runs the strike; the server reacts: caught while out, he swears at the one who hit him.</summary>
		public override void HitEffect(NPC.HitInfo hit) {
			if (IsAuthority && CurrentPhase is Phase.Sneak or Phase.Rummage) {
				int who = NPC.lastInteraction;
				Player attacker = who >= 0 && who < Main.maxPlayers && Main.player[who].active ? Main.player[who]
					: Main.player[Player.FindClosest(NPC.position, NPC.width, NPC.height)];
				NPC.direction = attacker.Center.X >= NPC.Center.X ? 1 : -1;
				NPC.velocity = Vector2.Zero;
				NPC.dontTakeDamage = true;
				ChangePhase(Phase.Swear);
			}
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 4; i++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.Smoke, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(1.5f, 1.5f);
					d.scale = 0.9f;
				}
			}
		}

		// Looks

		/// <summary>Clients: the floor's dust while he digs, his sounds on each phase's first tick.</summary>
		private void Effects(Phase phase) {
			bool changed = (int)phase != lastPhase;
			lastPhase = (int)phase;
			Vector2 at = new(NPC.Center.X, floorY);
			if (phase is Phase.Emerge or Phase.DigAway or Phase.Flee) {
				if (changed) {
					SoundEngine.PlaySound(DigSound, at);
				}
				if ((int)Timer % 3 == 0 && floorY > 0f) {
					SafeSpawn.TryTileDust((int)(NPC.Center.X / 16f) + Main.rand.Next(-1, 2), (int)(floorY / 16f));
				}
				if ((int)Timer % 14 == 7) {
					SoundEngine.PlaySound(DigSound with { Volume = 0.45f }, at);
				}
			}
			if (phase == Phase.Swear && changed) {
				SoundEngine.PlaySound(SqueakSound with { Pitch = 1f }, NPC.Center);
			}
			if (phase == Phase.Swear && (int)Timer % 24 == 12 && (int)Timer < SwearTicks - 20) {
				SoundEngine.PlaySound(SoundID.NPCHit1 with { Pitch = 0.6f + Main.rand.NextFloat(0.3f), Volume = 0.45f }, NPC.Center);
			}
			if (phase == Phase.Flee && changed && StolenType > 0) {
				SoundEngine.PlaySound(SoundID.Grab, NPC.Center);
			}
			if (phase == Phase.DigAway && changed) {
				SoundEngine.PlaySound(SoundID.CoinPickup with { Pitch = -0.2f }, at);
			}
		}

		public override void FindFrame(int frameHeight) {
			NPC.frameCounter++;
			int frame;
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Emerge:
				case Phase.DigAway:
					frame = DigFrame + t / 6 % DigCount;
					break;
				case Phase.Flee:
					frame = StolenType > 0 ? CarryFrame + t / 8 % CarryCount : DigFrame + t / 6 % DigCount;
					break;
				case Phase.Sneak:
					frame = Math.Abs(NPC.velocity.X) > 0.15f ? SneakFrame + (int)(NPC.frameCounter / 6 % SneakCount) : IdleFrame;
					break;
				case Phase.Rummage:
					frame = RummageFrame + t / 9 % RummageCount;
					break;
				case Phase.Swear:
					frame = SwearFrame + t / 6 % SwearCount;
					break;
				default:
					frame = IdleFrame + (int)(NPC.frameCounter / 30 % IdleCount);
					break;
			}
			NPC.frame.Y = Math.Clamp(frame, 0, Frames - 1) * frameHeight;
		}

		/// <summary>The cell over his feet (the art faces right), cut off at the floor line while he digs; the grawlix bubble while
		/// he swears; the loot held over his head as he leaves with it.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			Texture2D texture = TextureAssets.Npc[Type].Value;
			int frame = Math.Clamp(NPC.frame.Y / Math.Max(1, NPC.frame.Height), 0, Frames - 1);
			Rectangle source = new(0, frame * (CellH + Gap), CellW, CellH);
			if (source.Bottom > texture.Height || source.Right > texture.Width) {
				return false;                                     // the fallback texture: nothing rather than garbage
			}
			bool left = NPC.spriteDirection < 0;
			Vector2 feet = NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY);
			Vector2 topLeft = new(MathF.Round(feet.X - (left ? CellW - FootX : FootX)), MathF.Round(feet.Y - CellH));
			if (CurrentPhase is Phase.Emerge or Phase.DigAway or Phase.Flee && floorY > 0f && !NPC.IsABestiaryIconDummy) {
				int shown = (int)(floorY - screenPos.Y - topLeft.Y);
				shown = Math.Clamp(shown & ~1, 0, CellH);              // whole art pixels
				if (shown <= 0) {
					return false;
				}
				source.Height = shown;
			}
			Color colour = NPC.GetAlpha(drawColor);
			spriteBatch.Draw(texture, topLeft, source, colour, 0f, Vector2.Zero, 1f, left ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
			if (CurrentPhase == Phase.Flee && StolenType > 0) {
				DrawLoot(spriteBatch, topLeft, colour, source.Height);
			}
			if (CurrentPhase == Phase.Swear) {
				DrawBubble(spriteBatch, topLeft, left);
			}
			return false;
		}

		private void DrawLoot(SpriteBatch spriteBatch, Vector2 topLeft, Color colour, int shown) {
			int type = StolenType;
			if (type <= 0 || type >= TextureAssets.Item.Length) {
				return;
			}
			Main.instance.LoadItem(type);
			Texture2D icon = TextureAssets.Item[type].Value;
			Rectangle itemFrame = Main.itemAnimations[type] != null ? Main.itemAnimations[type].GetFrame(icon) : icon.Frame();
			float scale = Math.Min(1f, 24f / Math.Max(1, Math.Max(itemFrame.Width, itemFrame.Height)));
			float bottom = topLeft.Y + HeadTop;                    // held up in both paws, over his head
			if (bottom > topLeft.Y + shown) {
				return;                                            // under the floor already
			}
			Vector2 at = new(MathF.Round(topLeft.X + CellW * 0.5f), MathF.Round(bottom));
			spriteBatch.Draw(icon, at, itemFrame, colour, 0f, new Vector2(itemFrame.Width * 0.5f, itemFrame.Height), scale, SpriteEffects.None, 0f);
		}

		/// <summary>A speech bubble of grawlix over his head, on the side he faces, its symbols changing every few ticks.</summary>
		private void DrawBubble(SpriteBatch spriteBatch, Vector2 topLeft, bool left) {
			if (bubble?.IsLoaded != true || (int)Timer < 6) {
				return;
			}
			Texture2D tex = bubble.Value;
			int f = (int)Timer / 8 % BubbleFrames;
			Rectangle source = new(0, f * (BubbleH + Gap), BubbleW, BubbleH);
			if (source.Bottom > tex.Height || source.Right > tex.Width) {
				return;
			}
			float x = left ? topLeft.X + CellW * 0.5f - BubbleW + 6f : topLeft.X + CellW * 0.5f - 6f;
			Vector2 at = new(MathF.Round(x), MathF.Round(topLeft.Y + HeadTop - BubbleH - 2f));
			Color light = Color.Lerp(Lighting.GetColor(NPC.Center.ToTileCoordinates()), Color.White, 0.6f);
			spriteBatch.Draw(tex, at, source, light, 0f, Vector2.Zero, 1f, left ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
		}
	}
}

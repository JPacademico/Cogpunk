using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.GrottoGarden.MagicalSnailRigData;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// The Magical Snail (0.73.0, user: "Magical Snail (with cristals on his back) ... should be an fixed npc (2x player size) on this area
	/// that asks for 20 of each biome flower/plant"; redrawn in 0.74.0, user: "it should look more mystical and cooler with a bigger shell
	/// instead of stupid"): an old spirit under a great spiral shell, on its mound in the Grotto-Garden. It talks (vanilla's own chat window:
	/// ExampleMod 1.4.4's bone merchant) and feeds on the flowers it is given: each hangs in the air before it, comes apart, and its light runs
	/// into the shell (<see cref="GluttonousSnailSystem"/>). Shards of its crystals circle it. Nothing hurts it, moves it or makes it leave
	/// but the ruin of its garden (<see cref="GrottoGardenSystem.Ruin"/>): its lights turn red at half of what it stands, and past that it
	/// rears up in a rage and is gone in a burst of magic (<see cref="SnailPuff"/>).
	/// <para><c>ai[0]</c> what it does (0 rests, 1 feeds, 2 blazes, full at last, 3 rages), <c>ai[1]</c> for how long, <c>ai[2]</c> which herbs it
	/// was brought (a bit a kind): set by the server, synced. Its frames, its lights and its shards are each client's own.</para>
	/// </summary>
	public class MagicalSnail : CogpunkNPC
	{
		public const int Width = 120, Height = 92;               // over twice a player's 42 px of height, without its crystals
		public const int IdleTicks = 9, FeedTicks = 6, BlazeTicks = 7, RageTicks = 6;
		public const int FeedRounds = 3, BlazeRounds = 3;
		public const int RageLasts = 108, HidesAfter = 12, GoneAfter = 16;   // its rage, then the ticks into the burst it is hidden and removed
		private const int Rests = 0, Feeds = 1, Blazes = 2, Rages = 3;
		private const int Circling = 6;                          // the shards that circle it
		private const float CircleWide = 58f, CircleDeep = 12f, CircleHigh = 45f;   // px: the ring they go round, and how far over its heart

		private static Asset<Texture2D> glow, anger, shard, halo;
		private static string said;                              // the local player's window: its last words over the list
		private static int shown;                                // the flowers eaten when that list was written
		private static readonly SoundStyle Chime = SoundID.Item25 with { Pitch = -0.35f, PitchVariance = 0.2f, Volume = 0.55f, MaxInstances = 3 };
		private static readonly SoundStyle Bloom = SoundID.Item29 with { Pitch = -0.3f, Volume = 0.8f, MaxInstances = 2 };
		private static readonly SoundStyle Rage = SoundID.DD2_WyvernScream with { Pitch = -0.75f, Volume = 1.2f, MaxInstances = 1 };

		private int frame, clock;
		private float circle, haste, temper;                    // where its shards are on their way, how fast they go, how red its lights are (0 to 1)
		private bool sawDone;

		private int State => (int)NPC.ai[0];

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.ActsLikeTownNPC[Type] = true;               // it is talked to, never fought
			NPCID.Sets.NoTownNPCHappiness[Type] = true;
			NPCID.Sets.ImmuneToAllBuffs[Type] = true;
			NPCID.Sets.CantTakeLunchMoney[Type] = true;
			if (!Main.dedServ) {
				glow = DepthLayers.RequestOptional(Texture + "_Glow");
				anger = DepthLayers.RequestOptional(Texture + "_Anger");
				shard = DepthLayers.RequestOptional(Texture + "_Shard");
				halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
			}
		}

		public override void Unload() {
			glow = anger = shard = halo = null;
			said = null;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			NPC.lifeMax = 250;
			NPC.damage = 0;
			NPC.defense = 0;
			NPC.knockBackResist = 0f;
			NPC.friendly = true;
			NPC.dontTakeDamage = true;
			NPC.dontTakeDamageFromHostiles = true;
			NPC.immortal = true;
			NPC.lavaImmune = true;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.aiStyle = -1;
			NPC.npcSlots = 0f;
			NPC.HitSound = SoundID.NPCHit1;
			NPC.DeathSound = SoundID.NPCDeath1;
			SpawnModBiomes = new[] { ModContent.GetInstance<GrottoGardenBiome>().Type };
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.UIInfoProvider = new TownNPCUICollectionInfoProvider(ContentSamples.NpcBestiaryCreditIdsByNpcNetIds[Type]);   // known once talked to
			bestiaryEntry.Info.Add(BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.UndergroundJungle);
			bestiaryEntry.Info.Add(new FlavorTextBestiaryInfoElement("Mods.Cogpunk.NPCs.MagicalSnail.Bestiary"));
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => 0f;

		public override bool CheckActive() => false;             // it never wanders off

		public override bool CanChat() => State != Rages;

		public override bool? CanBeHitByItem(Player player, Item item) => false;

		public override bool? CanBeHitByProjectile(Projectile projectile) => false;

		public override bool CanBeHitByNPC(NPC attacker) => false;

		// ---- the server's word -----------------------------------------------------------------------------------------------------

		/// <summary>Server or a single player: it feeds on the kinds in <paramref name="herbs"/> (a bit each) or, <paramref name="full"/> at last,
		/// blazes.</summary>
		internal static void React(bool full, int herbs) => Set(full ? Blazes : Feeds, herbs);

		/// <summary>Server or a single player: its garden is ruined. False when there is no snail to see it.</summary>
		internal static bool Enrage() => Set(Rages, 0);

		private static bool Set(int state, int herbs) {
			int type = ModContent.NPCType<MagicalSnail>();
			bool any = false;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.type != type || (int)npc.ai[0] == Rages) {
					continue;
				}
				npc.ai[0] = state;
				npc.ai[1] = 0f;
				npc.ai[2] = herbs;
				npc.netUpdate = true;
				any = true;
			}
			return any;
		}

		public override void AI() {
			NPC.velocity = Vector2.Zero;
			if (GrottoGardenSystem.Exists) {
				NPC.Bottom = GrottoGardenSystem.Seat;
				NPC.direction = NPC.spriteDirection = GrottoGardenSystem.Facing;
			}
			NPC.life = NPC.lifeMax;
			NPC.timeLeft = 600;
			int state = State;
			int lasts = state == Feeds ? FeedTicks * R.FeedFrames * FeedRounds : BlazeTicks * R.BlazeFrames * BlazeRounds;
			if (state != Rests) {
				NPC.ai[1]++;
				if (state != Rages && NPC.ai[1] >= lasts) {
					NPC.ai[0] = Rests;
					NPC.ai[1] = 0f;                                // every side counts the same ticks: nothing to send
				}
			}
			if (!Main.dedServ) {
				Live(state);
			}
			if (state == Rages && NPC.ai[1] >= RageLasts + GoneAfter && Main.netMode != NetmodeID.MultiplayerClient) {
				GluttonousSnailSystem.TellGone();
				NPC.active = false;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
				}
			}
		}

		// ---- what a client sees ------------------------------------------------------------------------------------------------------

		private bool Hidden => State == Rages && NPC.ai[1] >= RageLasts + HidesAfter;

		/// <summary>Clients: its frames, its shards, its lights, its sparks; the local player's window kept true.</summary>
		private void Live(int state) {
			clock++;
			int t = (int)NPC.ai[1];
			frame = state switch {
				Feeds => R.Feed + t / FeedTicks % R.FeedFrames,
				Blazes => R.Blaze + t / BlazeTicks % R.BlazeFrames,
				Rages => R.Rage + (t / RageTicks < R.RageFrames ? t / RageTicks : 4 + t / 4 % (R.RageFrames - 4)),   // rears, then shakes where it stands
				_ => R.Idle + clock / IdleTicks % R.IdleFrames,
			};
			haste = MathHelper.Lerp(haste, state switch { Rages => 0.085f, Blazes => 0.05f, Feeds => 0.024f, _ => 0.011f }, 0.04f);
			circle = (circle + haste) % MathHelper.TwoPi;
			temper = MathHelper.Clamp(temper + (state == Rages || GrottoGardenSystem.Upset ? 0.04f : -0.02f), 0f, 1f);
			Window(state);
			if (Hidden) {
				return;
			}
			float shine = Shine, calm = 1f - temper;
			Lighting.AddLight(At(R.CrestX, R.CrestY), 1.05f * shine, 0.36f * shine, 0.44f * shine);
			Lighting.AddLight(At(R.HeartX, R.HeartY), 0.85f, 0.55f + 0.12f * calm, 0.18f + 0.12f * calm);
			Lighting.AddLight(At(R.LampX[frame], R.LampY[frame]), 0.35f + 0.75f * temper, 0.42f + 0.36f * calm, 0.12f + 0.80f * calm);
			Lighting.AddLight(At(R.Lamp2X[frame], R.Lamp2Y[frame]), 0.28f + 0.65f * temper, 0.36f + 0.30f * calm, 0.10f + 0.68f * calm);
			if (state == Feeds) {
				Feeding(t);
			}
			else if (state == Blazes && t % (BlazeTicks * R.BlazeFrames) == BlazeTicks) {
				SoundEngine.PlaySound(Bloom, NPC.Center);
			}
			else if (state == Rages) {
				Raging(t);
			}
			if (Main.rand.NextBool(state is Blazes or Rages ? 2 : 14) && CogpunkClientConfig.RollEffect()) {
				int c = Main.rand.Next(R.TipX.Length);                 // sparks off its crystals
				if (SafeSpawn.TryNewDust(At(R.TipX[c], R.TipY[c]) - new Vector2(8f, 2f), 16, 24, DustID.GemRuby, out Dust spark)) {
					spark.noGravity = true;
					spark.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(-1.2f, -0.3f));
					spark.scale = Main.rand.NextFloat(0.6f, 1.05f);
				}
			}
		}

		/// <summary>The flower before it comes apart, and its light streams into the heart of the shell.</summary>
		private void Feeding(int t) {
			int cycle = FeedTicks * R.FeedFrames, k = t % cycle;
			if (k == FeedTicks * 3) {
				SoundEngine.PlaySound(Chime, NPC.Center);
			}
			if (k < FeedTicks * 3 || k > FeedTicks * 7 || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 from = At(R.MouthX, R.MouthY), heart = At(R.HeartX, R.HeartY);
			if (SafeSpawn.TryNewDust(from - new Vector2(8f), 16, 16, k % 3 == 0 ? DustID.GemEmerald : DustID.Enchanted_Gold, out Dust mote)) {
				mote.noGravity = true;
				mote.velocity = (heart - mote.position) * 0.055f + new Vector2(0f, -1.6f);
				mote.scale = Main.rand.NextFloat(0.9f, 1.4f);
			}
		}

		private void Raging(int t) {
			if (t == RageTicks * 3) {
				SoundEngine.PlaySound(Rage, NPC.Center);
			}
			if (t < RageLasts && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, t % 3 == 0 ? DustID.GemRuby : DustID.Torch, out Dust d)) {
				d.noGravity = true;
				d.velocity = (d.position - NPC.Center) * 0.04f + new Vector2(0f, -1.5f);
				d.scale = Main.rand.NextFloat(1f, 1.7f);
			}
			if (t == RageLasts) {
				SnailPuff.Play(NPC.Bottom - new Vector2(0f, 58f));
			}
		}

		/// <summary>The local player's window: closed as it rages, its list kept to the server's count, its thanks when it is full.</summary>
		private void Window(int state) {
			bool done = GluttonousSnailSystem.Done;
			if (Main.LocalPlayer.talkNPC == NPC.whoAmI) {
				if (state == Rages) {
					Main.LocalPlayer.SetTalkNPC(-1);
					Main.npcChatText = "";
				}
				else if (done && !sawDone && clock > 1) {
					Main.npcChatText = Language.GetTextValue(GluttonousSnailSystem.TextKey + "Thanks");   // co-op: the server said so
				}
				else if (!done && said != null && shown != GluttonousSnailSystem.TotalGiven) {
					Main.npcChatText = WithList(said);                 // the server's count came back, or a friend gave some
				}
			}
			sawDone = done;
		}

		/// <summary>How bright its lights burn: a slow breath, and full while it blazes or rages.</summary>
		private float Shine => State is Blazes or Rages ? 1f : 0.84f + 0.13f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.4f);

		/// <summary>A point of its rig in the world (mirrored for the way it faces).</summary>
		private Vector2 At(int x, int y) => NPC.Bottom + new Vector2(-x * NPC.spriteDirection, y);

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (Hidden) {
				return false;
			}
			bool dummy = NPC.IsABestiaryIconDummy, flip = NPC.spriteDirection == 1;
			float scale = dummy ? NPC.scale : 1f;
			int f = dummy ? 0 : Math.Clamp(frame, 0, R.Frames - 1);
			Vector2 anchor = NPC.Bottom - screenPos + new Vector2(0f, 2f);
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			Color light = dummy ? Color.White : OwnLight(drawColor);
			if (!dummy) {
				Glow(spriteBatch, anchor, R.CrestX, R.CrestY + 20, 2.3f, new Color(200, 40, 70), 0.42f * Shine);
				DrawShards(spriteBatch, anchor, behind: true);
			}
			DepthLayers.DrawCell(spriteBatch, TextureAssets.Npc[Type].Value, f, R.Columns, R.CellWidth, R.CellHeight, 2, R.OriginX, R.OriginY, anchor, 0, light, flip, scale);
			float shine = dummy ? 1f : Shine;
			Lights(spriteBatch, glow, f, anchor, shine * (1f - temper), flip, scale);
			Lights(spriteBatch, anger, f, anchor, shine * temper, flip, scale);
			if (dummy) {
				return false;
			}
			Color lamp = Color.Lerp(new Color(60, 190, 230), new Color(255, 110, 40), temper);
			Glow(spriteBatch, anchor, R.LampX[f], R.LampY[f], 0.75f, lamp, 0.8f * shine);
			Glow(spriteBatch, anchor, R.Lamp2X[f], R.Lamp2Y[f], 0.75f, lamp, 0.65f * shine);
			Glow(spriteBatch, anchor, R.HeartX, R.HeartY, 1.1f, Color.Lerp(new Color(220, 170, 70), new Color(255, 110, 30), temper), 0.38f * shine);
			DrawShards(spriteBatch, anchor, behind: false);
			if (State == Feeds) {
				DrawMeal(spriteBatch, anchor);
			}
			return false;
		}

		/// <summary>It is never lost in the dark, nor dyed by its own lights: a faint moonlight of its own under whatever falls on it.</summary>
		private static Color OwnLight(Color c) => new(Math.Max(c.R, (byte)168), Math.Max(c.G, (byte)166), Math.Max(c.B, (byte)200));

		private static void Lights(SpriteBatch spriteBatch, Asset<Texture2D> sheet, int f, Vector2 anchor, float strength, bool flip, float scale) {
			if (strength > 0.01f && sheet?.IsLoaded == true) {
				DepthLayers.DrawCell(spriteBatch, sheet.Value, f, R.Columns, R.CellWidth, R.CellHeight, 2, R.OriginX, R.OriginY, anchor, 0,
					Color.White * MathHelper.Clamp(strength, 0f, 1f), flip, scale);
			}
		}

		/// <summary>A soft light added at a point of its rig (a banded texture, black where there is none: alpha 0 adds).</summary>
		private void Glow(SpriteBatch spriteBatch, Vector2 anchor, int x, int y, float size, Color colour, float strength) {
			if (halo?.IsLoaded != true) {
				return;
			}
			Texture2D tex = halo.Value;
			Color c = colour * strength;
			c.A = 0;
			spriteBatch.Draw(tex, anchor + new Vector2(-x * NPC.spriteDirection, y), null, c, 0f, tex.Size() / 2f, size, SpriteEffects.None, 0f);
		}

		/// <summary>The shards that circle its crest, on a ring seen from a little above, clear of its head and its heart: half of them behind it,
		/// half before.</summary>
		private void DrawShards(SpriteBatch spriteBatch, Vector2 anchor, bool behind) {
			if (shard?.IsLoaded != true) {
				return;
			}
			Vector2 middle = anchor + new Vector2(-R.CrestX * NPC.spriteDirection, R.HeartY - CircleHigh);
			for (int k = 0; k < Circling; k++) {
				float a = circle + k * MathHelper.TwoPi / Circling, depth = MathF.Sin(a);
				if (depth < 0f != behind) {
					continue;
				}
				Vector2 at = middle + new Vector2(MathF.Cos(a) * CircleWide, depth * CircleDeep + 4f * MathF.Sin(clock * 0.03f + k * 1.7f));
				Rectangle source = new(0, k % R.Shards * (R.ShardCell + 2), R.ShardCell, R.ShardCell);
				at = new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));
				Color c = behind ? new Color(150, 130, 160) : Color.White;
				spriteBatch.Draw(shard.Value, at - new Vector2(R.ShardCell / 2f), source, c * Shine, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			}
		}

		/// <summary>The herb of this round, hanging in the air before it until it comes apart.</summary>
		private void DrawMeal(SpriteBatch spriteBatch, Vector2 anchor) {
			int cycle = FeedTicks * R.FeedFrames, t = (int)NPC.ai[1], k = t % cycle;
			if (k >= FeedTicks * 4) {
				return;
			}
			int herb = Meal((int)NPC.ai[2], t / cycle);
			Main.instance.LoadItem(herb);
			Texture2D tex = TextureAssets.Item[herb].Value;
			float rise = MathHelper.SmoothStep(34f, 0f, MathHelper.Clamp(k / (FeedTicks * 2.5f), 0f, 1f));
			Vector2 at = anchor + new Vector2(-R.MouthX * NPC.spriteDirection, R.MouthY + rise);
			at = new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));
			Glow(spriteBatch, anchor, R.MouthX, R.MouthY + (int)rise, 0.7f, new Color(150, 220, 130), 0.55f);
			spriteBatch.Draw(tex, at, null, Color.White, 0f, new Vector2(tex.Width / 2, tex.Height / 2), 1f, SpriteEffects.None, 0f);
		}

		/// <summary>The <paramref name="round"/>-th kind among those it was brought (round and round).</summary>
		private static int Meal(int herbs, int round) {
			int kinds = 0;
			for (int k = 0; k < GluttonousSnailSystem.Kinds; k++) {
				kinds += herbs >> k & 1;
			}
			int left = kinds > 0 ? round % kinds : 0;
			for (int k = 0; k < GluttonousSnailSystem.Kinds; k++) {
				if ((herbs >> k & 1) != 0 && left-- == 0) {
					return GluttonousSnailSystem.Herb(k);
				}
			}
			return GluttonousSnailSystem.Herb(0);
		}

		// ---- its talk (the local player's) ---------------------------------------------------------------------------------------

		/// <summary>Its words, and under them what it still wants (kept up to date while the window is open).</summary>
		private static string WithList(string words) {
			said = words;
			shown = GluttonousSnailSystem.TotalGiven;
			return words + "\n" + GluttonousSnailSystem.List();
		}

		public override string GetChat() {
			bool first = !GluttonousSnailSystem.Found;
			GluttonousSnailSystem.Talk();
			bool done = GluttonousSnailSystem.Done;
			string words = Language.GetTextValue(GluttonousSnailSystem.TextKey + (GrottoGardenSystem.Upset ? "Angry" + (1 + Main.rand.Next(2))
				: done ? "Full" + (1 + Main.rand.Next(4)) : first ? "Hello" : "Hungry" + (1 + Main.rand.Next(3))));
			if (done) {
				said = null;
				return words;
			}
			return WithList(words);
		}

		public override void SetChatButtons(ref string button, ref string button2) {
			button = Language.GetTextValue(GluttonousSnailSystem.TextKey + (GluttonousSnailSystem.Done ? "ChatButton" : "GiveButton"));
		}

		public override void OnChatButtonClicked(bool firstButton, ref string shop) {
			if (!firstButton) {
				return;
			}
			if (GluttonousSnailSystem.Done) {
				Main.npcChatText = GetChat();
				return;
			}
			int flowers = GluttonousSnailSystem.GiveFrom(Main.LocalPlayer);
			if (GluttonousSnailSystem.Done) {                      // a single player's last flower: done at once
				Main.npcChatText = Language.GetTextValue(GluttonousSnailSystem.TextKey + "Thanks");
				return;
			}
			Main.npcChatText = WithList(flowers > 0 ? Language.GetTextValue(GluttonousSnailSystem.TextKey + "Ate", flowers)
				: Language.GetTextValue(GluttonousSnailSystem.TextKey + "Nothing"));
		}
	}
}

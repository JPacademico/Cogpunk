using System;
using System.IO;
using Cogpunk.Content.Research;
using Cogpunk.Content.Underground.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Underground.NPCs.CrystalLizardRigData;

namespace Cogpunk.Content.Underground.NPCs
{
	/// <summary>The Crystal Lizard: a slate gecko with cut crystals growing out of its back, a lucky find (redrawn in 0.70.0, user: "improve the design
	/// of the crystal lizards"; art/underground/make_crystal_lizard_art.py).</summary>
	public class CrystalLizard : GridWalkerNPC
	{
		private enum Phase { Calm, Flee, Dig }

		public const int Life = 160, Defense = 32;
		public const float AlertRange = 14f * 16f;
		public const int FleeTicks = 5 * 60;
		public const int DigTicks = 40, DigVulnerableTicks = 20, DigGraceTicks = 90;
		public const int CorneredTicks = 40;
		public const float FleeSpeed = 6.2f, FleeAccel = 0.35f, JumpSpeed = 6.5f, CalmSpeed = 0.5f, CalmAccel = 0.05f;
		public const int CalmWalkTicks = 90, CalmCycle = 270;
		public const float SpawnWeight = 0.012f;
		public const int TearstoneOdds = 10;
		public const int GoldMin = 1, GoldMax = 5, GemMin = 1, GemMax = 3;
		public const int TwinklingGoldMin = 1, TwinklingGoldMax = 3;
		public const int TailOdds = 6;

		public const int GemCount = R.GemCount;
		/// <summary>
		/// How often each gem grows, and with Twinkling: the four rarer ones (ruby, diamond, amber, jade) 29% -> 52%.
		/// </summary>
		private static readonly int[] GemWeights = { 22, 19, 16, 14, 11, 6, 8, 4 };
		private static readonly int[] TwinklingWeights = { 10, 11, 13, 14, 15, 14, 13, 10 };
		private static readonly short[] GemDusts = { DustID.GemAmethyst, DustID.GemTopaz, DustID.GemSapphire, DustID.GemEmerald, DustID.GemRuby,
			DustID.GemDiamond, DustID.GemAmber, DustID.GemEmerald };
		private static readonly Vector3[] GemLights = { new(0.20f, 0.06f, 0.24f), new(0.24f, 0.18f, 0.04f), new(0.06f, 0.12f, 0.28f),
			new(0.06f, 0.24f, 0.08f), new(0.26f, 0.05f, 0.05f), new(0.20f, 0.22f, 0.26f), new(0.26f, 0.14f, 0.04f), new(0.06f, 0.24f, 0.18f) };

		/// <summary>The item of gem <paramref name="k"/>.</summary>
		public static int GemItem(int k) => k switch {
			0 => ItemID.Amethyst,
			1 => ItemID.Topaz,
			2 => ItemID.Sapphire,
			3 => ItemID.Emerald,
			4 => ItemID.Ruby,
			5 => ItemID.Diamond,
			6 => ItemID.Amber,
			_ => ModContent.ItemType<Gems.Items.Jade>(),
		};

		private byte gem;                                               // synced (SendExtraAI): the server's roll
		private bool tailDropped;                                       // synced: the server's roll
		private bool tailShed;                                          // this client has dropped the tail's gore

		/// <summary>Its gem (0.<see cref="GemCount"/> - 1).</summary>
		public int Gem => gem;

		private static Asset<Texture2D> far, glow;

		private Phase CurrentPhase => (Phase)State;
		private ref float FleeDir => ref NPC.ai[2];                     // the way it runs (-1, 1), set by the server
		private ref float Stuck => ref NPC.ai[3];                       // ticks without headway (every side, from the same motion)

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => null;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Caverns;

		/// <summary>The rig origin from the hitbox's middle (facing left: the body box isn't centred on it).</summary>
		public const int RigShift = -(R.BodyLeft + R.BodyRight) / 2;

		protected override Vector2 DrawAnchor => NPC.Bottom + new Vector2(NPC.spriteDirection == 1 ? -RigShift : RigShift, 0f);

		/// <summary>While digging away it sinks into the ground over <see cref="DigTicks"/> (the sprite cut at the ground line).</summary>
		protected override int Buried => CurrentPhase == Phase.Dig ? (int)(Math.Clamp(Timer / DigTicks, 0f, 1f) * R.CellHeight) & ~1 : 0;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			far = glow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Beast[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = R.BodyRight - R.BodyLeft;
			NPC.height = -R.BodyTop;
			SetExpertStats(Life, 0, Defense);
			NPC.damage = 0;                                              // harmless: it only runs
			NPC.knockBackResist = 0.3f;
			NPC.HitSound = SoundID.NPCHit5;                             // a crystal's chime
			NPC.DeathSound = SoundID.Item27;                            // shattering crystal
			NPC.value = 0f;                                             // its coins come from a separate drop rule
			NPC.aiStyle = -1;
			NPC.rarity = 3;                                             // the Lifeform Analyzer calls it out
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		/// <summary>The server (or singleplayer), as it appears: its gem, rolled with the nearest player's Twinkling.</summary>
		public override void OnSpawn(Terraria.DataStructures.IEntitySource source) {
			if (!IsAuthority) {
				return;
			}
			int nearest = Player.FindClosest(NPC.position, NPC.width, NPC.height);
			bool twinkling = nearest >= 0 && nearest < Main.maxPlayers && Main.player[nearest].active
				&& Main.player[nearest].GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Twinkling);
			gem = RollGem(twinkling);
			NPC.netUpdate = true;
		}

		/// <summary>A gem by <see cref="GemWeights"/> (or <see cref="TwinklingWeights"/>).</summary>
		public static byte RollGem(bool twinkling) {
			int[] weights = twinkling ? TwinklingWeights : GemWeights;
			int total = 0;
			for (int k = 0; k < weights.Length; k++) {
				total += weights[k];
			}
			int roll = Main.rand.Next(Math.Max(1, total));
			for (int k = 0; k < weights.Length; k++) {
				roll -= weights[k];
				if (roll < 0) {
					return (byte)k;
				}
			}
			return 0;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(gem);
			writer.Write(tailDropped);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			gem = (byte)Math.Min((int)reader.ReadByte(), GemCount - 1);      // a bad byte can't index past the sheet
			tailDropped = reader.ReadBoolean();
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			Player player = spawnInfo.Player;
			bool underground = player.ZoneDirtLayerHeight || player.ZoneRockLayerHeight;
			return underground && !player.ZoneDungeon && !player.ZoneLihzhardTemple && !spawnInfo.PlayerInTown && !spawnInfo.Water
				&& !NPC.AnyNPCs(Type) ? SpawnWeight : 0f;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(Economy.EnemyCoinPayout.HalfGoldRoll(GoldMin, GoldMax));
			LeadingConditionRule bonus = new(new TwinklingCondition());
			bonus.OnSuccess(Economy.EnemyCoinPayout.HalfGoldRoll(TwinklingGoldMin, TwinklingGoldMax));
			npcLoot.Add(bonus);
			for (int k = 0; k < GemCount; k++) {
				npcLoot.Add(ItemDropRule.ByCondition(new GemCondition(k), GemItem(k), 1, GemMin, GemMax));   // the gem on its back
			}
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Tearstone>(), TearstoneOdds));
		}

		/// <summary>The lizard's crystals are gem <c>k</c>.</summary>
		private sealed class GemCondition : IItemDropRuleCondition
		{
			private readonly int k;

			public GemCondition(int k) {
				this.k = k;
			}

			public bool CanDrop(DropAttemptInfo info) => info.npc?.ModNPC is CrystalLizard lizard && lizard.gem == k;

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => Language.GetTextValue("Mods.Cogpunk.DropConditions.LizardGem");
		}

		/// <summary>The player it drops for has Twinkling researched.</summary>
		private sealed class TwinklingCondition : IItemDropRuleCondition
		{
			public bool CanDrop(DropAttemptInfo info) => info.player != null && info.player.active
				&& info.player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.Twinkling);

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => Language.GetTextValue("Mods.Cogpunk.DropConditions.Twinkling");
		}

		protected override void UpdateState() {
			switch (CurrentPhase) {
				case Phase.Flee:
					Flee();
					break;
				case Phase.Dig:
					NPC.velocity.X *= 0.6f;
					NPC.dontTakeDamage = Timer >= DigVulnerableTicks;
					if (IsAuthority && Timer >= DigTicks) {
						NPC.active = false;                            // gone into the rock: no loot (it didn't die)
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
						}
					}
					break;
				default:
					Calm();
					break;
			}
			if (!Main.dedServ) {
				Effects();
			}
		}

		/// <summary>Calm: a few slow steps, a rest (0.70.0: it never stopped, so nobody saw it breathe, blink or taste the air), and back the way
		/// it came; the server watches for a player coming close.</summary>
		private void Calm() {
			int dir = NPC.direction == 0 ? -1 : NPC.direction, beat = (int)Timer % CalmCycle;
			Run(dir, beat < CalmWalkTicks ? CalmSpeed : 0f, CalmAccel, 4f);
			FaceMotion(dir);
			if (!IsAuthority) {
				return;
			}
			if (beat == CalmCycle - 1) {
				NPC.direction = -dir;                                   // turns round
				NPC.netUpdate = true;
			}
			if ((int)Timer % 10 == 0) {
				foreach (Player player in Main.ActivePlayers) {
					if (!player.dead && Vector2.DistanceSquared(player.Center, NPC.Center) <= AlertRange * AlertRange) {
						Startle();
						break;
					}
				}
			}
		}

		/// <summary>Server: it bolts, away from the nearest player.</summary>
		private void Startle() {
			if (!IsAuthority || CurrentPhase != Phase.Calm) {
				return;
			}
			int nearest = Player.FindClosest(NPC.position, NPC.width, NPC.height);
			float away = nearest >= 0 && nearest < Main.maxPlayers && Main.player[nearest].active
				? (NPC.Center.X >= Main.player[nearest].Center.X ? 1f : -1f) : -NPC.direction;
			FleeDir = away;
			Stuck = 0f;
			ChangeState((int)Phase.Flee);
		}

		private void Flee() {
			int dir = FleeDir >= 0f ? 1 : -1;
			bool landed = Grounded;                                      // before Run: against a wall it jumps again this same tick
			Run(dir, FleeSpeed, FleeAccel, JumpSpeed);
			FaceMotion(dir);
			Stuck = Math.Abs(NPC.velocity.X) < 0.3f ? Stuck + 1f : 0f;
			if (!IsAuthority) {
				return;
			}
			if (Stuck >= CorneredTicks) {
				FleeDir = -dir;                                          // cornered: it doubles back past them
				Stuck = 0f;
				NPC.netUpdate = true;
			}
			else if ((int)Timer % 30 == 0) {
				int nearest = Player.FindClosest(NPC.position, NPC.width, NPC.height);
				if (nearest >= 0 && nearest < Main.maxPlayers && Main.player[nearest].active
					&& Vector2.DistanceSquared(Main.player[nearest].Center, NPC.Center) < 6f * 16f * 6f * 16f) {
					float away = NPC.Center.X >= Main.player[nearest].Center.X ? 1f : -1f;
					if (away != FleeDir) {
						FleeDir = away;                                  // a player got round it: away from them again
						NPC.netUpdate = true;
					}
				}
			}
			// 0.64.0 (user: "when cristal lizards gue stuck on terrain and start jumping it should still counf for his timer to dig
			// away"): Run re-jumps on the very tick a stuck lizard lands, so the ground is read before it; and if the ground never
			// holds it (a pit it can't climb, deep water) it digs away anyway DigGraceTicks later
			if (Timer >= FleeTicks && (landed || Grounded || Timer >= FleeTicks + DigGraceTicks)) {
				if (NPC.velocity.Y < 0f) {
					NPC.velocity.Y = 0f;                                 // the jump Run just started is cancelled
				}
				ChangeState((int)Phase.Dig);
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (NPC.life > 0) {
				Startle();                                               // any hit sets it running (the server's copy decides)
				if (IsAuthority && !tailDropped && Main.rand.NextBool(TailOdds)) {
					tailDropped = true;                                  // it lets go of its tail (synced: every client drops the gore)
					NPC.netUpdate = true;
				}
			}
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 4 : 18;
			short shard = GemDusts[Math.Clamp((int)gem, 0, GemCount - 1)];
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 2 == 0 ? shard : DustID.Stone, out Dust d)) {
					d.noGravity = i % 3 != 0;
					d.velocity *= NPC.life > 0 ? 1f : 1.8f;
				}
			}
		}

		private void Effects() {
			if (tailDropped && !tailShed) {
				ShedTail();
			}
			if (CurrentPhase == Phase.Flee && Timer == 1f) {
				SoundEngine.PlaySound(SoundID.Item25 with { Pitch = 0.6f, Volume = 0.5f }, NPC.Center);   // a startled chirp
			}
			if (CurrentPhase == Phase.Dig) {
				if (Timer == 1f) {
					SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.2f }, NPC.Bottom);
				}
				if ((int)Timer % 4 == 0 && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(NPC.BottomLeft - new Vector2(0f, 6f), NPC.width, 6, DustID.Dirt, out Dust dirt)) {
					dirt.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), Main.rand.NextFloat(-3f, -1f));
				}
			}
			int g = Math.Clamp((int)gem, 0, GemCount - 1);
			if (Main.rand.NextBool(30) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(NPC.position, NPC.width, 8, GemDusts[g], out Dust sparkle)) {
				sparkle.noGravity = true;                               // its crystals glint
				sparkle.velocity = Vector2.Zero;
				sparkle.scale = 0.6f;
			}
			Lighting.AddLight(NPC.Top + new Vector2(0f, 6f), GemLights[g]);
		}

		/// <summary>Every client, once: the tail drops where it joined the body and lies twitching (a gore, client-side); a
		/// lizard already tailless when this client first sees it (joined late) sheds nothing.</summary>
		private void ShedTail() {
			tailShed = true;
			if (NPC.oldPosition == Vector2.Zero) {
				return;                                                  // just appeared here without its tail: nothing to drop
			}
			int facing = NPC.spriteDirection == 1 ? 1 : -1;             // the art faces left: its tail is on its right
			Vector2 join = DrawAnchor + new Vector2(-facing * R.TailJoinX, R.TailJoinY);
			int type = ModContent.GoreType<Gores.CrystalLizard_Tail>();
			Vector2 at = join - new Vector2(facing == 1 ? R.TailCellWidth - R.TailBaseX : R.TailBaseX, R.TailBaseY);
			if (SafeSpawn.TryNewGore(NPC.GetSource_FromThis(), at, new Vector2(-facing * 1.2f, -2.2f), type, out Gore tail)) {
				Gores.CrystalLizard_Tail.Face(tail, facing);
			}
			SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.5f, Volume = 0.4f }, join);
		}

		/// <summary>The far legs, the body in its gem's column (with or without its tail) and its gem's glow.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			float scale = dummy ? NPC.scale : 1f;
			int frame = dummy ? 0 : Frame;
			int sink = GroundContact.Sink(Type, frame);                 // its feet 2 px into the ground (0.63.1)
			Vector2 anchor = DrawAnchor - screenPos + new Vector2(0f, NPC.gfxOffY + sink);
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			bool flip = NPC.spriteDirection == 1;                       // the art faces left
			Color light = NPC.GetAlpha(drawColor);
			int buried = dummy ? 0 : Math.Max(0, Buried);
			int g = Math.Clamp((int)gem, 0, GemCount - 1);
			int column = g + (tailDropped && !dummy ? GemCount : 0);
			DepthLayers.DrawWalker(spriteBatch, far?.Value, null, null, frame, CellWidth, CellHeight, 2, OriginX, OriginY, anchor, light,
				flip, dummy ? 0f : MaxParallax, scale, 1, buried, sink);
			DepthLayers.DrawCell(spriteBatch, Terraria.GameContent.TextureAssets.Npc[Type].Value, frame * R.MiddleColumns + column, R.MiddleColumns,
				CellWidth, CellHeight, 2, OriginX, OriginY, anchor, buried, light, flip, scale, sink);
			if (glow?.IsLoaded == true) {
				DepthLayers.DrawCell(spriteBatch, glow.Value, frame * GemCount + g, GemCount, CellWidth, CellHeight, 2, OriginX, OriginY,
					anchor, buried, Color.White * NPC.Opacity, flip, scale, sink);
			}
			return false;
		}

		/// <summary>A rest, 9 ticks a step: it breathes, puts its tongue out, flicks its tail, blinks.</summary>
		private static readonly byte[] IdleSteps = { 0, 0, 1, 1, 0, 0, 1, 2, 3, 2, 1, 0, 0, 4, 4, 0, 1, 1, 5, 0 };
		public const int AlertTicks = 9;

		protected override int PickFrame() {
			switch (CurrentPhase) {
				case Phase.Dig:
					return R.Dig + Math.Clamp((int)(Timer * R.DigFrames / DigTicks), 0, R.DigFrames - 1);
				case Phase.Flee:
					if (Timer < AlertTicks) {
						return R.Alert + (Timer < 3f ? 0 : 1);           // the moment it notices you: up on its forelegs
					}
					if (!Grounded) {
						return R.Run + 1;
					}
					NPC.frameCounter += Math.Abs(NPC.velocity.X);
					if (NPC.frameCounter >= R.RunStep * R.RunFrames) {
						NPC.frameCounter -= R.RunStep * R.RunFrames;
					}
					return R.Run + (int)(NPC.frameCounter / Math.Max(1, R.RunStep)) % R.RunFrames;
			}
			if (Math.Abs(NPC.velocity.X) > 0.2f) {
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				if (NPC.frameCounter >= R.RunStep * R.RunFrames) {
					NPC.frameCounter -= R.RunStep * R.RunFrames;
				}
				return R.Run + (int)(NPC.frameCounter / Math.Max(1, R.RunStep)) % R.RunFrames;
			}
			return R.Idle + IdleSteps[Math.Clamp(((int)Timer % CalmCycle - CalmWalkTicks) / 9, 0, IdleSteps.Length - 1)];
		}
	}
}

using System;
using Cogpunk.Content.Research;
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
using Terraria.GameContent;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Underground.NPCs.DrillerRigData;

namespace Cogpunk.Content.Underground.NPCs
{
	/// <summary>
	/// The Driller.
	/// <para>In Hardmode it carries Hardmode's ores (0.84.0, user: "drillers should start to drop hardmode ores on hardmode"); for the rest it is the same bot (0.84.1, user: "keep the
	/// old driller just change the loot to hardmode ores, i liked better the pre hardmode design").</para>
	/// <para>The server decides when it bores in and surfaces (state in <c>ai[0]</c>, the switches synced); while
	/// drilling it syncs its position and velocity every <see cref="DrillSyncTicks"/> ticks (worms do it often too);
	/// every side steers the same way between syncs.</para>
	/// <para>Underground: while drilling it is drawn behind the tiles (<c>NPC.behindTiles</c>, as vanilla's worms), so
	/// the rock hides what is buried, and its body isn't drawn at all once it is fully inside blocks (<see cref="FullyBuried"/>,
	/// a few tile reads a tick on clients). Only its drill glow shows through the rock, drawn after the tiles
	/// (<see cref="DrillerGlowSystem"/>), dimmer and flickering while it is buried; its ember light lights the rock round it.</para>
	/// </summary>
	public class Driller : GridWalkerNPC
	{
		private enum Phase { Roll, Bore, Drill }

		public const int Life = 96, ContactDamage = 19, Defense = 8;
		public const float KnockbackResist = 0.5f;         // Terraria stores the fraction of incoming knockback applied
		public const float RollSpeed = 2.4f, RollAccel = 0.08f, JumpSpeed = 6.5f;
		public const int StuckTicks = 90, StrandedTicks = 150, FarRows = 8;
		public const int BoreTicks = 24, MinDrillTicks = 40, MaxDrillTicks = 6 * 60, DrillSyncTicks = 12;
		public const float DrillSpeed = 5f, DrillAccel = 0.12f, DrillTurn = 0.06f;
		public const float SurfaceRange = 6f * 16f, SightRange = 18f * 16f;
		public const float SpawnWeight = 0.08f;

		private static Asset<Texture2D> glow, drillSheet, drillGlow;

		private Phase CurrentPhase => (Phase)State;
		private bool buried;                                            // clients: fully inside solid blocks this tick

		/// <summary>Drilling (synced state): drawn behind the tiles, its glow over them.</summary>
		public bool Drilling => CurrentPhase == Phase.Drill;
		private ref float Stuck => ref NPC.ai[2];                      // server: ticks without headway (or stranded)
		private ref float Stranded => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => null;
		protected override Asset<Texture2D> NearSheet => null;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Caverns;

		/// <summary>The rig origin from the hitbox's middle (facing left: the drill makes the body box lopsided).</summary>
		public const int RigShift = -(R.BodyLeft + R.BodyRight) / 2;

		protected override Vector2 DrawAnchor => NPC.Bottom + new Vector2(NPC.spriteDirection == 1 ? -RigShift : RigShift, 0f);

		protected override void LoadSheets() {
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			drillSheet = DepthLayers.RequestOptional(Texture + "_Drill");
			drillGlow = DepthLayers.RequestOptional(Texture + "_DrillGlow");
		}

		public override void Unload() {
			glow = drillSheet = drillGlow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = R.BodyRight - R.BodyLeft;
			NPC.height = -R.BodyTop;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = Item.buyPrice(silver: 4);                     // a little over the Undead Miner's 2.5 silver
			NPC.aiStyle = -1;
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			Player player = spawnInfo.Player;
			bool underground = player.ZoneDirtLayerHeight || player.ZoneRockLayerHeight;
			return underground && !player.ZoneDungeon && !player.ZoneLihzhardTemple && !player.ZoneGlowshroom && !spawnInfo.PlayerInTown
				&& !spawnInfo.Water ? SpawnWeight : 0f;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			LeadingConditionRule basicOres = new(new Finds(plus: false, hard: false));
			basicOres.OnSuccess(new OneFromRulesRule(1, ItemDropRule.Common(ItemID.CopperOre, 1, 3, 6), ItemDropRule.Common(ItemID.TinOre, 1, 3, 6),
				ItemDropRule.Common(ItemID.IronOre, 1, 3, 6), ItemDropRule.Common(ItemID.LeadOre, 1, 3, 6)));
			npcLoot.Add(basicOres);

			LeadingConditionRule upgraded = new(new Finds(plus: true, hard: false));
			upgraded.OnSuccess(new OneFromRulesRule(1, ItemDropRule.Common(ItemID.SilverOre, 1, 4, 7), ItemDropRule.Common(ItemID.TungstenOre, 1, 4, 7),
				ItemDropRule.Common(ItemID.GoldOre, 1, 4, 7), ItemDropRule.Common(ItemID.PlatinumOre, 1, 4, 7)));
			npcLoot.Add(upgraded);

			LeadingConditionRule hardOres = new(new Finds(plus: false, hard: true));
			hardOres.OnSuccess(new OneFromRulesRule(1, ItemDropRule.Common(ItemID.CobaltOre, 1, 3, 6), ItemDropRule.Common(ItemID.PalladiumOre, 1, 3, 6),
				ItemDropRule.Common(ItemID.MythrilOre, 1, 3, 6), ItemDropRule.Common(ItemID.OrichalcumOre, 1, 3, 6)));
			npcLoot.Add(hardOres);

			LeadingConditionRule hardUpgraded = new(new Finds(plus: true, hard: true));
			hardUpgraded.OnSuccess(new OneFromRulesRule(1, ItemDropRule.Common(ItemID.MythrilOre, 1, 4, 7), ItemDropRule.Common(ItemID.OrichalcumOre, 1, 4, 7),
				ItemDropRule.Common(ItemID.AdamantiteOre, 1, 4, 7), ItemDropRule.Common(ItemID.TitaniumOre, 1, 4, 7)));
			npcLoot.Add(hardUpgraded);

			LeadingConditionRule gems = new(new Finds(plus: true, hard: null));
			gems.OnSuccess(new OneFromRulesRule(2,
				ItemDropRule.Common(ItemID.Amethyst, 1, 1, 2), ItemDropRule.Common(ItemID.Topaz, 1, 1, 2),
				ItemDropRule.Common(ItemID.Sapphire, 1, 1, 2), ItemDropRule.Common(ItemID.Emerald, 1, 1, 2),
				ItemDropRule.Common(ItemID.Ruby, 1, 1, 2), ItemDropRule.Common(ItemID.Diamond, 1, 1, 2),
				ItemDropRule.Common(ItemID.Amber, 1, 1, 2), ItemDropRule.Common(ModContent.ItemType<Gems.Items.Jade>(), 1, 1, 2)));
			npcLoot.Add(gems);
		}

		/// <summary>What it carries goes by who beat it (Driller+ researched or not) and by the world (Hardmode or not; null: either).</summary>
		private sealed class Finds : IItemDropRuleCondition
		{
			private readonly bool plus;
			private readonly bool? hard;

			public Finds(bool plus, bool? hard) {
				this.plus = plus;
				this.hard = hard;
			}

			public bool CanDrop(DropAttemptInfo info) {
				bool researched = info.player != null && info.player.active && info.player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.DrillerPlus);
				return researched == plus && (hard == null || hard == Main.hardMode);
			}

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() {
				string key = hard == true ? plus ? "DrillerHardPlus" : "DrillerHard" : plus ? "DrillerPlus" : null;
				return key == null ? null : Terraria.Localization.Language.GetTextValue("Mods.Cogpunk.DropConditions." + key);
			}
		}

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			switch (CurrentPhase) {
				case Phase.Bore:
					NPC.velocity.X *= 0.85f;
					if (target != null) {
						NPC.direction = NPC.spriteDirection = target.Center.X >= NPC.Center.X ? 1 : -1;
					}
					if (IsAuthority && Timer >= BoreTicks) {
						Vector2 aim = target != null ? (target.Center - NPC.Center).SafeNormalize(Vector2.UnitY) : Vector2.UnitY;
						NPC.velocity = aim * 2f;                        // it noses in towards them
						ChangeState((int)Phase.Drill);
					}
					break;
				case Phase.Drill:
					DrillAt(target);
					break;
				default:
					RollAt(target);
					break;
			}
			NPC.noGravity = NPC.noTileCollide = CurrentPhase == Phase.Drill;
			NPC.behindTiles = CurrentPhase == Phase.Drill;
			if (!Main.dedServ) {
				buried = CurrentPhase == Phase.Drill && FullyBuried();
				if (CurrentPhase == Phase.Drill) {
					DrillerGlowSystem.NoteDrilling();
				}
				Effects();
			}
		}

		/// <summary>Rolling: a fighter; the server counts how long it has been stuck or stranded and bores in.</summary>
		private void RollAt(Player target) {
			int dir = target != null ? (target.Center.X >= NPC.Center.X ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			bool wants = target != null && Math.Abs(target.Center.X - NPC.Center.X) > 16f;
			Run(wants ? dir : 0, RollSpeed, RollAccel, JumpSpeed);
			FaceMotion(dir);
			if (!IsAuthority || target == null) {
				return;
			}
			Stuck = wants && Math.Abs(NPC.velocity.X) < 0.3f ? Stuck + 1f : Math.Max(0f, Stuck - 2f);
			bool far = Math.Abs(target.Center.Y - NPC.Center.Y) > FarRows * 16f;
			bool sight = Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height);
			Stranded = far && !sight ? Stranded + 1f : 0f;
			if (Stuck >= StuckTicks || Stranded >= StrandedTicks) {
				Stuck = Stranded = 0f;
				ChangeState((int)Phase.Bore);
			}
		}

		/// <summary>Drilling: a worm's head. It turns its velocity towards the target a little a tick and speeds up to
		/// <see cref="DrillSpeed"/>; the server surfaces it only in open air.</summary>
		private void DrillAt(Player target) {
			Vector2 want = target != null ? (target.Center - NPC.Center).SafeNormalize(Vector2.UnitY) : Vector2.UnitY;
			Vector2 dir = NPC.velocity.SafeNormalize(want);
			float turn = MathHelper.WrapAngle(want.ToRotation() - dir.ToRotation());
			dir = dir.RotatedBy(MathHelper.Clamp(turn, -DrillTurn, DrillTurn));
			float speed = Math.Min(DrillSpeed, NPC.velocity.Length() + DrillAccel);
			NPC.velocity = dir * speed;
			if (Math.Abs(NPC.velocity.X) > 0.1f) {
				NPC.direction = NPC.spriteDirection = Math.Sign(NPC.velocity.X);
			}
			if (!IsAuthority) {
				return;
			}
			if ((int)Timer % DrillSyncTicks == 0) {
				NPC.netUpdate = true;
			}
			if (Timer < MinDrillTicks || Collision.SolidCollision(NPC.position, NPC.width, NPC.height)) {
				return;                                                // still in the rock (it never surfaces inside a block)
			}
			bool near = target != null && Vector2.DistanceSquared(target.Center, NPC.Center) <= SurfaceRange * SurfaceRange;
			bool seen = target != null && Vector2.DistanceSquared(target.Center, NPC.Center) <= SightRange * SightRange
				&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height);
			if (near || seen || Timer >= MaxDrillTicks || target == null) {
				NPC.velocity *= 0.5f;
				ChangeState((int)Phase.Roll);
			}
		}

		private void Effects() {
			if (CurrentPhase == Phase.Bore && Timer == 1f) {
				SoundEngine.PlaySound(SoundID.Item22 with { Pitch = 0.2f, Volume = 0.6f, MaxInstances = 3 }, NPC.Center);   // the drill revs
			}
			if (CurrentPhase == Phase.Drill) {
				bool buried = Collision.SolidCollision(NPC.position, NPC.width, NPC.height);
				if (buried && (int)Timer % 12 == 0) {
					SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.2f, Volume = 0.45f, MaxInstances = 3 }, NPC.Center);
				}
				if (buried && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(NPC.Center - new Vector2(10f), 20, 20, DustID.Dirt, out Dust d)) {
					d.velocity = -NPC.velocity * 0.3f + Main.rand.NextVector2Circular(1.5f, 1.5f);
					d.noGravity = Main.rand.NextBool();
				}
			}
			else if (Main.rand.NextBool(24) && CogpunkClientConfig.RollEffect()) {
				Vector2 stack = DrawAnchor + new Vector2(NPC.spriteDirection == 1 ? -10f : 10f, -26f);
				if (SafeSpawn.TryNewDust(stack - new Vector2(3f), 6, 6, DustID.Smoke, out Dust puff)) {
					puff.velocity = new Vector2(0f, -0.8f);                 // a puff from its stack
					puff.scale = 0.9f;
				}
			}
			Lighting.AddLight(NPC.Center, 0.18f, 0.07f, 0.02f);                // its ember eye
		}

		/// <summary>Every tile under its body is solid (at most 5 x 3 reads, bounds-checked).</summary>
		private bool FullyBuried() {
			int x0 = (int)(NPC.position.X / 16f), x1 = (int)((NPC.position.X + NPC.width - 1f) / 16f);
			int y0 = (int)(NPC.position.Y / 16f), y1 = (int)((NPC.position.Y + NPC.height - 1f) / 16f);
			if (x1 - x0 > 5 || y1 - y0 > 5) {
				return false;
			}
			for (int x = x0; x <= x1; x++) {
				for (int y = y0; y <= y1; y++) {
					if (!TileSafety.TryGetTile(x, y, out Tile t) || !t.HasTile || t.IsActuated || !Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType]) {
						return false;
					}
				}
			}
			return true;
		}

		protected override int PickFrame() {
			int step = CurrentPhase == Phase.Bore ? 3 : Math.Abs(NPC.velocity.X) > 0.2f ? 6 : 14;
			return (int)(Main.GameUpdateCount / (uint)step % (uint)R.Frames);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (CurrentPhase != Phase.Drill || NPC.IsABestiaryIconDummy || drillSheet?.IsLoaded != true) {
				return base.PreDraw(spriteBatch, screenPos, drawColor);
			}
			if (buried) {
				return false;                                              // fully in the rock: only its glow shows (DrillerGlowSystem)
			}
			DrillFrame(screenPos, out Vector2 at, out Rectangle source);
			spriteBatch.Draw(drillSheet.Value, at, source, NPC.GetAlpha(drawColor));   // behind the tiles while drilling
			return false;
		}

		/// <summary>The drill sheet's cell for its heading and spin, and where it is drawn (on the 2 px grid).</summary>
		private void DrillFrame(Vector2 screenPos, out Vector2 at, out Rectangle source) {
			float angle = NPC.velocity.LengthSquared() > 0.01f ? NPC.velocity.ToRotation() : (NPC.direction == 1 ? 0f : MathHelper.Pi);
			int heading = (int)MathF.Round(angle / MathHelper.TwoPi * R.Headings);
			heading = ((heading % R.Headings) + R.Headings) % R.Headings;
			int spin = (int)(Main.GameUpdateCount / 3u % (uint)R.Spins);
			source = new Rectangle(heading * R.DrillStride, spin * R.DrillStride, R.DrillCell, R.DrillCell);
			at = NPC.Center - screenPos - new Vector2(R.DrillCell * 0.5f);
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
		}

		/// <summary>Clients, after the tiles (<see cref="DrillerGlowSystem"/>): the drill's glow over the rock, full while it shows,
		/// dimmer and flickering while it is fully buried.</summary>
		internal void DrawDrillGlow(SpriteBatch spriteBatch) {
			if (!Drilling || drillGlow?.IsLoaded != true || NPC.IsABestiaryIconDummy) {
				return;
			}
			DrillFrame(Main.screenPosition, out Vector2 at, out Rectangle source);
			if (source.Right > drillGlow.Value.Width || source.Bottom > drillGlow.Value.Height) {
				return;
			}
			float strength = 1f;
			if (buried) {
				float flicker = MathF.Sin(Main.GlobalTimeWrappedHourly * 9f + NPC.whoAmI) * 0.5f + 0.5f;
				strength = 0.55f + 0.3f * flicker;
			}
			spriteBatch.Draw(drillGlow.Value, at, source, Color.White * (NPC.Opacity * strength));
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 14;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 2 == 0 ? DustID.Iron : DustID.GoldCoin, out _);
			}
		}
	}
}

namespace Cogpunk.Content.Underground.NPCs
{
	/// <summary>
	/// The drilling Drillers' glow, drawn after the tiles (vanilla's <c>Main.DoDraw</c> calls <c>SystemLoader.PostDrawTiles</c>
	/// right after the tiles and the NPCs in front of them, with the sprite batch ended, decompiled), so it shows through the
	/// rock that hides their bodies (<see cref="Driller"/>). Nothing runs unless a Driller drilled this tick or the last
	/// (<see cref="NoteDrilling"/>); one pass over the active NPCs, the texture cached by the NPC; Begin and End always
	/// paired (finally); never on a server.
	/// </summary>
	public sealed class DrillerGlowSystem : ModSystem
	{
		private static uint lastDrilling = uint.MaxValue;

		/// <summary>Clients: a Driller is drilling this tick.</summary>
		public static void NoteDrilling() => lastDrilling = Main.GameUpdateCount;

		public override void ClearWorld() => lastDrilling = uint.MaxValue;

		public override void PostDrawTiles() {
			if (Main.dedServ || lastDrilling == uint.MaxValue || !SlowMotion.Lately(lastDrilling, 1)) {
				return;
			}
			SpriteBatch batch = Main.spriteBatch;
			batch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				foreach (NPC npc in Main.ActiveNPCs) {
					if (npc.ModNPC is Driller driller) {
						driller.DrawDrillGlow(batch);
					}
				}
			}
			finally {
				batch.End();
			}
		}
	}
}

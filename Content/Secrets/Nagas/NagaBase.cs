using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Nagas.NagaRigData;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// A Naga of the Fundamental Ruins (0.37.0, user, 2026-12-12: "Nagas are the ancestrals of the lizhard and are serpent
	/// ancestral warriors with great magical affinity and resistance due to their magic absorbing scales. They are comming to the
	/// present world through time distorting propperties of the ruins fundamental stone. They are very territorialists and devout
	/// to their queen."; "naga enemies should have 50% magic resistance and resist most debuffs (except tar and tetanus), they
	/// should be 2x the player in size").
	/// <para>Twice a player: a 40 x 84 box, the sprite 112 px from its feet to its hood (art/secrets/naga/make_naga_art.py, the
	/// user's design modelled and posed; far, middle and near planes, a glow). Magic hits deal <see cref="MagicResist"/> less
	/// (<see cref="ModifyIncomingHit"/>: every class that counts as magic, judged where the hit is worked out). Every debuff
	/// but the Tar Plague and Tetanus is refused (<see cref="NagaSystem"/>, after every mod's buffs exist); whip tags still land.
	/// They come only once the ruins are open (all four mechanical bosses, 0.94.0) and only in them (<see cref="FundamentalRuinsSpawnRules"/> keeps them in the pool), on a
	/// floor with room for their height (<see cref="SpawnNPC"/>), shimmering in through the stones' distortion.</para>
	/// </summary>
	public abstract class NagaBase : GridWalkerNPC
	{
		public const int Width = 40, Height = 84;                 // twice a player's 20 x 42
		public const float MagicResist = 0.5f;                    // "50% magic resistance"
		public const int SpawnSearchColumns = 6, SpawnSearchRows = 6;
		public const int ArrivalTicks = 40;                       // the time-distortion shimmer as it arrives

		/// <summary>The spawn weight in the ruins (a Raider is commoner than a Mage).</summary>
		protected abstract float SpawnWeight { get; }

		/// <summary>The variant's sheets (far, near, glow), per type.</summary>
		protected abstract ref Asset<Texture2D> FarField { get; }
		protected abstract ref Asset<Texture2D> NearField { get; }
		protected abstract ref Asset<Texture2D> GlowField { get; }

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int Columns => R.Columns;
		protected override Asset<Texture2D> FarSheet => FarField;
		protected override Asset<Texture2D> NearSheet => NearField;
		protected override Asset<Texture2D> GlowSheet => GlowField;
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<FundamentalRuinsBiome>().ModBiomeBestiaryInfoElement;

		/// <summary>Server: a Naga Bezorro's rift brought for his intro (0.44.0, <see cref="Bosses.Bezorro.Bezorro"/>): it falls to his
		/// cut and drops nothing (no coins, no banner count: <see cref="PreKill"/>).</summary>
		public bool Herald;

		public override bool PreKill() => !Herald;

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<NagaScale>(), 1, 1, 3));
		}

		/// <summary>Ticks since it appeared (client-side, visual: the arrival shimmer).</summary>
		protected ref float Age => ref NPC.localAI[3];

		/// <summary>The rival enemy it fights, as its index + 1 (0: none), set by the server (<see cref="ChooseAim"/>; synced).</summary>
		protected ref float RivalSlot => ref NPC.ai[3];

		/// <summary>
		/// Every side, once a tick after <c>Retarget</c> (0.38.0, the feud: <see cref="NagaFeud"/>): what it goes for. The server
		/// picks every <see cref="GridWalkerNPC.RetargetInterval"/> ticks (or when its rival is gone): with a living player within
		/// <see cref="NagaFeud.PlayerPriorityRange"/> no rival at all ("prioritize the players"), else the nearest rival within
		/// <see cref="NagaFeud.RivalRange"/>, kept in <see cref="RivalSlot"/>. Every side then aims at that rival while it lives,
		/// else at its player target, so the walk follows synced data only.
		/// </summary>
		protected AimTarget ChooseAim() {
			if (IsAuthority && (Timer % RetargetInterval == 1f || (RivalSlot > 0f && NagaFeud.RivalAt((int)RivalSlot - 1) == null))) {
				int rival = NagaFeud.PlayerNear(NPC.Center) ? -1 : NagaFeud.NearestRival(NPC.Center, NagaFeud.RivalRange);
				if (rival + 1 != (int)RivalSlot) {
					RivalSlot = rival + 1;
					NPC.netUpdate = true;
				}
			}
			NPC rivalNpc = RivalSlot > 0f ? NagaFeud.RivalAt((int)RivalSlot - 1) : null;
			return rivalNpc != null ? AimTarget.Of(rivalNpc) : AimTarget.Of(Target);
		}

		protected override void LoadSheets() {
			FarField = DepthLayers.RequestOptional(Texture + "_Far");
			NearField = DepthLayers.RequestOptional(Texture + "_Near");
			GlowField = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			FarField = NearField = GlowField = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Naga[Type] = true;
		}

		protected void BaseDefaults(int life, int contact, int defense, float knockbackResist) {
			Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(life, contact, defense);
			NPC.knockBackResist = knockbackResist;
			NPC.HitSound = SoundID.NPCHit26;                       // the Lihzahrd's scales: their descendants
			NPC.DeathSound = SoundID.NPCDeath29;
			NPC.aiStyle = -1;
			NPC.npcSlots = 1.5f;
		}

		/// <summary>"magic absorbing scales": half of every magic hit.</summary>
		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			if (modifiers.DamageType != null && modifiers.DamageType.CountsAsClass(DamageClass.Magic)) {
				modifiers.FinalDamage *= 1f - MagicResist;
			}
		}

		/// <summary>Not before the ruins open: a Mage's lightning goes through walls, at whoever digs past them too.</summary>
		public override float SpawnChance(NPCSpawnInfo spawnInfo) =>
			Main.hardMode && FundamentalRuinsWards.Opened ? FundamentalRuinsSpawnRules.SpawnWeight(spawnInfo, SpawnWeight) : 0f;

		/// <summary>Server: a floor with room for its height near the chosen tile (the Jaeger's search), still in the ruins; none, no
		/// spawn (vanilla reads <see cref="Main.maxNPCs"/> as "nothing spawned").</summary>
		public override int SpawnNPC(int tileX, int tileY) {
			return TryFindSpawnGround(tileX, tileY, inRuins: true, out Point floor)
				&& SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), floor.X, floor.Y, Type, out NPC npc) ? npc.whoAmI : Main.maxNPCs;
		}

		protected static bool TryFindSpawnGround(int tileX, int tileY, bool inRuins, out Point floor) {
			int halfW = (Width / 16 + 1) / 2;
			int tall = Height / 16 + 1;
			for (int k = 0; k <= SpawnSearchColumns * 2; k++) {
				int x = tileX + (k % 2 == 0 ? k / 2 : -(k / 2 + 1));
				for (int dy = -SpawnSearchRows; dy <= SpawnSearchRows; dy++) {
					int ground = tileY + dy;
					if (!NagaGround.Solid(x, ground) || NagaGround.Solid(x, ground - 1) || !NagaGround.Clear(x - halfW, x + halfW, ground - tall, ground - 1)
						|| FundamentalRuinsSystem.ContainsTile(new Point(x, ground - 1)) != inRuins) {
						continue;
					}
					floor = new Point(x * 16 + 8, ground * 16);
					return true;
				}
			}
			floor = default;
			return false;
		}

		/// <summary>Every side, every tick before the state machine: the arrival clock (visual).</summary>
		protected void TickAge() {
			if (Age < ArrivalTicks) {
				Age++;
				if (Age == 1f && !Main.dedServ) {
					NagaEffects.Arrival(NPC.Center, NPC.width, NPC.height);
				}
			}
		}

		/// <summary>Faces the target (or the way it walks).</summary>
		protected void Face(int dir) {
			if (dir != 0) {
				NPC.direction = NPC.spriteDirection = dir;
			}
		}

		protected int WalkFrame() {
			if (!Grounded) {
				return R.Walk + 1;
			}
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				float cycle = R.WalkStep * R.WalkFrames;
				if (NPC.frameCounter >= cycle) {
					NPC.frameCounter -= cycle;
				}
				return R.Walk + (int)(NPC.frameCounter / R.WalkStep) % R.WalkFrames;
			}
			NPC.frameCounter = 0;
			return R.Idle + (int)(Main.GameUpdateCount / 10 % R.IdleFrames);
		}

		/// <summary>The glow fades in with the body.</summary>
		protected override float GlowStrength => NPC.IsABestiaryIconDummy ? 1f : MathHelper.Clamp(Age / ArrivalTicks, 0f, 1f);

		/// <summary>The arrival shimmer: the body fades in through the stones' distortion over its first ticks.</summary>
		public override Color? GetAlpha(Color drawColor) {
			if (Age >= ArrivalTicks || NPC.IsABestiaryIconDummy) {
				return null;
			}
			float t = MathHelper.Clamp(Age / ArrivalTicks, 0f, 1f);
			return drawColor * t;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 4 : 18;
			for (int i = 0; i < count && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.GoldFlame : DustID.Blood, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(2.5f, 2.5f);
					d.noGravity = i % 3 == 0;
				}
			}
			if (NPC.life > 0) {
				return;
			}
			NagaEffects.Departure(NPC.Center, NPC.width, NPC.height);
			float dir = hit.HitDirection != 0 ? hit.HitDirection : -NPC.direction;
			for (int k = 0; k < GorePieces.Length; k++) {
				if (Mod.TryFind(Name + "_Gore" + GorePieces[k], out ModGore gore)) {
					Vector2 at = NPC.position + new Vector2(NPC.width * 0.3f, k == 0 ? 6f : (k == 1 ? NPC.height * 0.36f : NPC.height * 0.68f));
					Vector2 vel = NPC.velocity * 0.35f + new Vector2(
						dir * (k == 0 ? 2.8f : (k == 1 ? -2.2f : 1.6f)) + Main.rand.NextFloat(-1.2f, 1.2f),
						(k == 0 ? -3.8f : (k == 1 ? -2.6f : -1.4f)) + Main.rand.NextFloat(-0.8f, 0.8f));
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), at, vel, gore.Type, out _);
				}
			}
		}

		private static readonly string[] GorePieces = { "Head", "Arm", "Tail" };
	}

	/// <summary>Tile tests for the Nagas' footing (spawns, barriers): through <see cref="TileSafety"/>.</summary>
	internal static class NagaGround
	{
		public static bool Solid(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile tile) && tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType]
				&& !Main.tileSolidTop[tile.TileType];
		}

		public static bool Clear(int x0, int x1, int y0, int y1) {
			for (int x = x0; x <= x1; x++) {
				for (int y = y0; y <= y1; y++) {
					if (!TileSafety.InWorld(x, y) || Solid(x, y)) {
						return false;
					}
				}
			}
			return true;
		}
	}
}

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
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Coghaven.NPCs.CogscorpionRigData;

namespace Cogpunk.Content.Coghaven.NPCs
{
	/// <summary>
	/// Cogscorpion, an uncommon Underground Desert enemy built like a palace guardian, with bronze plates edged in
	/// red lacquer, a jade head plate and a jade sting. It comes only after Skeletron (0.38.0).
	/// <para>It skitters at its target and hurts by touch alone. Its sheet keeps the strike's frames, unused.</para>
	/// <para>Its rare drop is the <see cref="Desert.Items.Deathsting"/> (1 in <see cref="DeathstingOdds"/>, 0.38.0); the world's first
	/// kill of one opens the "Wanted: Emperor Scorpion" poster (<see cref="Secrets.Wanted.EmperorScorpionQuest"/>: vanilla's banner
	/// kill count, kept with the world).</para>
	/// <para>Vanilla's walker sync (ai[0]/ai[1], the template's state and timer).</para>
	/// </summary>
	public class Cogscorpion : GridWalkerNPC
	{
		public const int Life = 320, ContactDamage = 56, Defense = 10;
		public const float WalkSpeed = 1.6f, WalkAccel = 0.08f, JumpSpeed = 6.5f;
		public const int JadeOdds = 4, JadeMin = 1, JadeMax = 2;
		public const int DeathstingOdds = 10;                // 0.40.0 (user: "dathsting is too rare, make it 1 in 10"; was 1 in 25)
		public const float SpawnWeight = 0.12f;
		public const float Value = 900f;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GoreNames = { "Cogscorpion_GoreTail", "Cogscorpion_GoreClaw", "Cogscorpion_GoreBody" };

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.UndergroundDesert;

		protected override float GlowStrength => 0.8f;

		/// <summary>The gores it falls apart into (the Emperor Scorpion has its own, in its black chitin).</summary>
		protected virtual string[] DeathGores => GoreNames;

		/// <summary>The dust its plates shed when struck.</summary>
		protected virtual int PlateDust => DustID.Copper;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			far = near = glow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;    // bronze and jade
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = 52;
			NPC.height = 26;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = 0.5f;
			NPC.HitSound = SoundID.NPCHit4;                  // metal
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = Value;
			NPC.aiStyle = -1;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Gems.Items.Jade>(), JadeOdds, JadeMin, JadeMax));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Desert.Items.Deathsting>(), DeathstingOdds));
		}

		/// <summary>Underground Desert caves, after Skeletron (0.38.0, user: "make so cogscorpions can only spawn after skeletron").</summary>
		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			Point tile = new(spawnInfo.SpawnTileX, spawnInfo.SpawnTileY);
			return NPC.downedBoss3 && spawnInfo.DesertCave && tile.Y >= Main.worldSurface && !spawnInfo.PlayerInTown
				&& !spawnInfo.Water && !spawnInfo.Invasion && !CoghavenSystem.ContainsTile(tile)
				&& !OldBrassTown.OldBrassTownSystem.ContainsTile(tile)
				? SpawnWeight : 0f;
		}

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			Run(target != null ? dir : 0, WalkSpeed, WalkAccel, JumpSpeed);
			FaceMotion(dir);
			if (!Main.dedServ) {
				Effects();
			}
		}

		/// <summary>Clients: a puff of steam from its vents now and then.</summary>
		private void Effects() {
			if (Main.rand.NextBool(90) && CogpunkClientConfig.RollEffect()) {
				Vector2 vent = NPC.Bottom + new Vector2(10f * -NPC.direction, -28f);
				if (SafeSpawn.TryNewDust(vent, 2, 2, DustID.Smoke, out Dust s, 0f, -1f, 120, new Color(238, 241, 243), 0.9f)) {
					s.noGravity = true;
				}
			}
		}

		protected override int PickFrame() {
			if (!Grounded) {
				return R.Walk + 1;
			}
			if (Math.Abs(NPC.velocity.X) > 0.1f) {
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				if (NPC.frameCounter >= R.WalkStep * R.WalkFrames) {
					NPC.frameCounter -= R.WalkStep * R.WalkFrames;
				}
				return R.Walk + (int)(NPC.frameCounter / R.WalkStep) % R.WalkFrames;
			}
			return R.Walk;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 16;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.GemEmerald : PlateDust, out _);
			}
			if (NPC.life > 0) {
				return;
			}
			string[] gores = DeathGores;
			for (int i = 0; i < gores.Length; i++) {
				if (Mod.TryFind(gores[i], out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center, NPC.velocity * 0.4f + Main.rand.NextVector2Circular(3f, 3f), gore.Type, out _);
				}
			}
		}
	}
}

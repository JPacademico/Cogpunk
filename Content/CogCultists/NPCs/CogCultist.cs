using System;
using Cogpunk.Content.Bosses.Horacio.Items;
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
using R = Cogpunk.Content.CogCultists.NPCs.CogCultistRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// Cog Cultist (0.49.0 / 0.49.1): a Hardmode Cogpunk counterpart to Terraria's Moon Cultists (Lunatic Devotee and
	/// Blue Cultist Archer). Design and base Moon-Cultist animations only — no attacks and no natural spawn location.
	/// Since 0.50.0 it is the prototype the spawning cultists wear (<see cref="CogCultistVariant"/>: the Mage, the Archer and
	/// the Assassin); it never spawns and is hidden from the bestiary (<see cref="CogCultistSpawnRules"/>).
	/// <para>Undisturbed, it performs the Moon Cultist's rhythmic worship bow and arm-raising chant (<see
	/// cref="Phase.Worship"/>) beneath a purely visual translucent cogwheel slowly spinning in the air (projected ahead
	/// and above a lone cultist, or shared in the air at the centre of a nearby worshipping group like vanilla's
	/// Mysterious Tablet). Once struck, it breaks worship into <see cref="Phase.Alert"/>, striding smoothly towards its
	/// target and holding a guard stance at <see cref="KeepRange"/> without attacking, returning to worship once left
	/// alone.</para>
	/// </summary>
	public class CogCultist : GridWalkerNPC
	{
		private enum Phase { Worship, Alert }

		public const int Life = 500, ContactDamage = 0, Defense = 18;       // Expert (anchored to Blue Cultist Archer 420 / 14 & Lunatic Devotee)
		public const int Width = 20, Height = 42;
		public const float KnockbackResist = 0.45f;
		public const float WalkSpeed = 1.35f, WalkAccel = 0.08f, JumpSpeed = 7.2f;
		public const float KeepRange = 9f * 16f;
		public const float BackstepRange = 5f * 16f;
		public const int WorshipFrameTicks = 7;                             // 8 frames * 7 ticks = 56-tick bow cycle (~vanilla's 49-tick Devotee bow)
		public const int IdleFrameTicks = 12;
		public const int CalmDownTicks = 300;
		public const float WalkAnimDistance = R.WalkStep;                   // 5 px/frame * 8 frames = 40 px per full stride (~2.0 strides/s)

		// Purely visual floating translucent ritual cog while worshipping
		public const int RitualCogFrameTicks = 6;                           // 16 frames across 90 deg * 6 ticks = 96 ticks/90 deg = 6.4 s per full 360 turn
		public const float RitualCogSoloAhead = 18f, RitualCogSoloHeight = 68f;
		public const float RitualCogGroupHeight = 72f;
		public const float RitualGroupRangeX = 14f * 16f, RitualGroupRangeY = 6f * 16f;
		private const int MaxClusterPasses = 8;

		private static Asset<Texture2D> far, near, glow, ritualCog;
		private static readonly string[] GoreNames = {
			"CogCultist_GoreHead",
			"CogCultist_GoreArm",
			"CogCultist_GoreCog",
		};

		// Client-only visual fade & world anchor for the translucent worship cog
		private float cogFade;
		private Vector2 cogWorldPos;

		private Phase CurrentPhase => (Phase)State;

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.TheDungeon;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			ritualCog = DepthLayers.RequestOptional(Texture + "_RitualCog");
		}

		public override void Unload() {
			far = near = glow = ritualCog = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.CogCultist[Type] = true;                             // a person, no machine since 0.85.0 (user: "Cog cultists should not be considered mechs"): poison works on one
			// ContactDamage is 0 (no attacks yet); opt into Expert/Master life scaling (250 / 500 / 750).
			NPCID.Sets.NeedsExpertScaling[Type] = true;
		}

		public override void SetDefaults() {
			Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit1;                                  // vanilla's cultists' (decompiled NPC.SetDefaults, type 438); a machine's until 0.85.0
			NPC.DeathSound = SoundID.NPCDeath1;
			NPC.value = 1000f;                              // Blue Cultist Archer's value (decompiled NPC.SetDefaults, type 379)
			NPC.lavaImmune = true;                          // matches vanilla Moon Cultists (types 379 and 438)
			NPC.aiStyle = -1;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;   // no attacks yet

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => 0f;                   // no natural spawn location yet

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<CultistFlyer>(), CultistFlyer.DropDenominator));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Scrap.Items.RustedCog>(), 1, 1, 3));            // the machines' (MechanicalEnemyLoot), kept: what they pray with
		}

		/// <summary>
		/// Allocation-free transitive cluster of nearby worshipping Cog Cultists so 2+ cultists bowing near each other
		/// face and share one floating translucent cog between them (like vanilla's Moon Cultists round the Mysterious
		/// Tablet), while a lone cultist projects one in front and above itself.
		/// </summary>
		private void FindWorshipCluster(out int count, out int leader, out float centerX, out float topFloorY) {
			float minX = NPC.Center.X, maxX = NPC.Center.X;
			float minY = NPC.Bottom.Y, maxY = NPC.Bottom.Y;
			bool expanded = true;
			for (int pass = 0; expanded && pass < MaxClusterPasses; pass++) {   // D0: capped (each pass only grows the box)
				expanded = false;
				for (int i = 0; i < Main.maxNPCs; i++) {
					NPC other = Main.npc[i];
					if (!other.active || other.type != Type || (int)other.ai[0] != (int)Phase.Worship) {
						continue;
					}
					float ox = other.Center.X, oy = other.Bottom.Y;
					if (ox >= minX - RitualGroupRangeX && ox <= maxX + RitualGroupRangeX
						&& oy >= minY - RitualGroupRangeY && oy <= maxY + RitualGroupRangeY) {
						if (ox < minX) { minX = ox; expanded = true; }
						if (ox > maxX) { maxX = ox; expanded = true; }
						if (oy < minY) { minY = oy; expanded = true; }
						if (oy > maxY) { maxY = oy; expanded = true; }
					}
				}
			}

			count = 0;
			leader = NPC.whoAmI;
			for (int i = 0; i < Main.maxNPCs; i++) {
				NPC other = Main.npc[i];
				if (!other.active || other.type != Type || (int)other.ai[0] != (int)Phase.Worship) {
					continue;
				}
				float ox = other.Center.X, oy = other.Bottom.Y;
				if (ox >= minX - 1f && ox <= maxX + 1f && oy >= minY - 1f && oy <= maxY + 1f) {
					count++;
					if (i < leader) {
						leader = i;
					}
				}
			}
			centerX = (minX + maxX) * 0.5f;
			topFloorY = minY;
		}

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			bool wantCog = false;
			Vector2 desiredCogPos = default;

			switch (CurrentPhase) {
				case Phase.Alert:
					float adx = Math.Abs(dx);
					int moveDir = 0;
					if (target != null) {
						if (adx > KeepRange) {
							moveDir = dir;
						}
						else if (adx < BackstepRange) {
							moveDir = -dir;
						}
					}
					Run(moveDir, WalkSpeed, WalkAccel, JumpSpeed);
					MirrorJump(target, JumpSpeed);
					FaceMotion(dir);
					if (NPC.justHit && IsAuthority) {
						Timer = 0f;
						NPC.netUpdate = true;
					}
					if (IsAuthority && Grounded && target == null && Timer >= CalmDownTicks) {
						ChangeState((int)Phase.Worship);
					}
					break;

				default:
					Run(0, 0f, WalkAccel * 3f, JumpSpeed);
					FindWorshipCluster(out int clusterCount, out int leader, out float clusterX, out float topFloorY);
					int worshipDir = dir;
					if (clusterCount >= 2) {
						float toCenter = clusterX - NPC.Center.X;
						worshipDir = Math.Abs(toCenter) > 4f ? (toCenter >= 0f ? 1 : -1) : (NPC.whoAmI % 2 == 0 ? 1 : -1);
						if (leader == NPC.whoAmI) {
							wantCog = true;
							desiredCogPos = new Vector2(clusterX, topFloorY - RitualCogGroupHeight);
						}
					}
					else {
						wantCog = true;
						desiredCogPos = new Vector2(NPC.Bottom.X + worshipDir * RitualCogSoloAhead, NPC.Bottom.Y - RitualCogSoloHeight);
					}
					NPC.direction = NPC.spriteDirection = worshipDir;

					if (!Main.dedServ) {
						int wIdx = ((int)(Timer / WorshipFrameTicks)) % R.WorshipFrames;
						float pulse = wIdx <= 1 ? 0.28f : 0.15f;
						Lighting.AddLight(NPC.Center, pulse, pulse * 0.55f, pulse * 0.18f);
					}
					if (IsAuthority && (NPC.justHit || NPC.life < NPC.lifeMax)) {
						ChangeState((int)Phase.Alert);
					}
					break;
			}

			if (!Main.dedServ) {
				if (wantCog) {
					cogWorldPos = cogFade <= 0.04f ? desiredCogPos : Vector2.Lerp(cogWorldPos, desiredCogPos, 0.2f);
					cogFade = Math.Min(1f, cogFade + 0.04f);
					Lighting.AddLight(cogWorldPos, 0.24f * cogFade, 0.17f * cogFade, 0.06f * cogFade);
				}
				else {
					cogFade = Math.Max(0f, cogFade - 0.05f);
				}
			}
		}

		protected override int PickFrame() {
			if (!Grounded) {
				return NPC.velocity.Y < 0f ? R.Air : R.Air + 1;
			}
			if (CurrentPhase == Phase.Worship) {
				int step = Math.Max(0, (int)(Timer / WorshipFrameTicks)) % R.WorshipFrames;
				return R.Worship + step;
			}
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				if (NPC.frameCounter >= WalkAnimDistance * R.WalkFrames) {
					NPC.frameCounter -= WalkAnimDistance * R.WalkFrames;
				}
				return R.Walk + (int)(NPC.frameCounter / WalkAnimDistance) % R.WalkFrames;
			}
			NPC.frameCounter += 1.0;
			if (NPC.frameCounter >= IdleFrameTicks * R.IdleFrames) {
				NPC.frameCounter -= IdleFrameTicks * R.IdleFrames;
			}
			return R.Idle + (int)(NPC.frameCounter / IdleFrameTicks) % R.IdleFrames;
		}

		protected override void DrawExtras(SpriteBatch spriteBatch, Vector2 anchor, Color light, bool flip, float scale, bool dummy) {
			if (dummy || cogFade <= 0.01f || ritualCog?.IsLoaded != true) {
				return;
			}
			uint clock = Main.GameUpdateCount;
			int cogFrame = (int)((clock / RitualCogFrameTicks) % R.RitualCogFrames);
			float bob = MathF.Round(MathF.Sin(clock * 0.045f) * 1.3f) * 2f;   // 2 px grid-snapped gentle hover
			Vector2 screenCenter = cogWorldPos - Main.screenPosition + new Vector2(0f, bob);
			screenCenter = new Vector2(MathF.Round(screenCenter.X), MathF.Round(screenCenter.Y));

			int stride = R.RitualCogSize + R.RitualCogPadding;
			Rectangle src = new Rectangle(0, cogFrame * stride, R.RitualCogSize, R.RitualCogSize);
			Vector2 origin = new Vector2(R.RitualCogSize * 0.5f, R.RitualCogSize * 0.5f);

			// Ethereal translucent golden hologram blend (premultiplied AlphaBlend: ~45% visible, slightly luminous)
			float pulse = 0.42f + 0.07f * MathF.Sin(clock * 0.07f);
			float strength = cogFade * pulse * NPC.Opacity;
			Color tint = new Color(
				(byte)Math.Clamp((int)(255f * strength * 1.12f), 0, 255),
				(byte)Math.Clamp((int)(238f * strength * 1.08f), 0, 255),
				(byte)Math.Clamp((int)(185f * strength), 0, 255),
				(byte)Math.Clamp((int)(255f * strength * 0.78f), 0, 255));
			spriteBatch.Draw(ritualCog.Value, screenCenter, src, tint, 0f, origin, scale, SpriteEffects.None, 0f);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 4 : 16;
			for (int i = 0; i < count; i++) {
				int dustType = i % 4 == 0 ? DustID.Gold : DustID.Blood;                 // a person under the gilt (0.85.0)
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, dustType, out _, hit.HitDirection * 1.4f, -1.2f);
			}
			if (NPC.life <= 0) {
				foreach (string name in GoreNames) {
					if (Mod.TryFind(name, out ModGore gore)) {
						SafeSpawn.TryNewGore(
							NPC.GetSource_Death(),
							NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
							NPC.velocity * 0.5f + Main.rand.NextVector2Circular(2.8f, 2.8f),
							gore.Type,
							out _);
					}
				}
			}
		}
	}
}

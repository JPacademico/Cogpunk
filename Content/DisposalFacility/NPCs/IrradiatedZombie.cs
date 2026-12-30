using System;
using Cogpunk.Content.Banners;
using Cogpunk.Content.DisposalFacility.Sludge;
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
using H = Cogpunk.Content.DisposalFacility.NPCs.IrradiatedZombieHeadRigData;
using R = Cogpunk.Content.DisposalFacility.NPCs.IrradiatedZombieRigData;

namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>
	/// Irradiated Zombie (0.75.0, user: ""irradiated zombie" a faster zombie that on death summons its flying zombie head that spits corrosive projectiles"):
	/// one of the repository's keepers, still in its hazard suit; its size, its stance and its box are the default zombie's (0.76.0, user: "irradiated zombies
	/// should look like deafult terraria zombies but with a hazmat suit"). It runs, faster than any zombie of vanilla's, jumps with whoever it is after, and
	/// when it falls its head goes on without it (<see cref="IrradiatedZombieHead"/>).
	/// </summary>
	public class IrradiatedZombie : GridWalkerNPC, IFacilityNative
	{
		// Expert; anchor: the Dungeon's armored bones after Plantera (decompiled NPC 269, 273, 277: 1100, 1000 and 800 life, 140, 90 and 140 by touch, 34, 50 and 32 defense in Expert)
		public const int Life = 900, ContactDamage = 100, Defense = 30;
		public const float RunSpeed = 5.2f, RunAccel = 0.16f, JumpSpeed = 8.2f;      // the armored bones run at about 3
		public const float SpawnWeight = 1f;
		public const int StaggerTicks = 14, MaxAlive = 6;
		public const int Width = 18, Height = 40;                  // vanilla's zombie (decompiled NPC 3)
		public const float StrideFrame = 15f;                      // px run to a frame

		private static Asset<Texture2D> glow;
		private float stride;
		private ref float Reeling => ref NPC.localAI[0];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => null;
		protected override Asset<Texture2D> NearSheet => null;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override float GlowStrength => 0.85f + 0.15f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f + NPC.whoAmI);
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<FacilityBiome>().ModBiomeBestiaryInfoElement;

		protected override void LoadSheets() => glow = DepthLayers.RequestOptional(Texture + "_Glow");

		public override void Unload() => glow = null;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Undead[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<CorrosiveStain>()] = true;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = 0.35f;
			NPC.HitSound = SoundID.NPCHit1;
			NPC.DeathSound = SoundID.NPCDeath2;
			NPC.value = Item.buyPrice(silver: 12);
			NPC.aiStyle = -1;
			SpawnModBiomes = new[] { ModContent.GetInstance<FacilityBiome>().Type };
			EnemyBanners.SetBanner(this);
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => NPC.CountNPCS(Type) < MaxAlive ? FacilitySpawnRules.Weight(spawnInfo, SpawnWeight) : 0f;

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ItemID.Ectoplasm, 6));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.GlowingResidue>(), 2, 1, 2));
			npcLoot.Add(ItemDropRule.Common(ItemID.GreaterHealingPotion, 12));
		}

		public override bool? CanFallThroughPlatforms() => Target is Player t && t.Top.Y > NPC.Bottom.Y;

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = Math.Abs(dx) < 12f ? NPC.direction : Math.Sign(dx);
			if (Reeling > 0f) {
				Reeling--;
			}
			Run(target != null ? dir : 0, Reeling > 0f ? RunSpeed * 0.3f : RunSpeed, RunAccel, JumpSpeed);
			MirrorJump(target, JumpSpeed);
			FaceMotion(dir);
			stride += Math.Abs(NPC.velocity.X);
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(NPC.Top + new Vector2(0f, 6f), 0.08f, 0.26f, 0.03f);
			if (Main.rand.NextBool(260)) {
				SoundEngine.PlaySound(SoundID.Zombie1 with { Pitch = -0.35f, Volume = 0.6f, MaxInstances = 2 }, NPC.Center);
			}
			if (Main.rand.NextBool(12) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(24)), new Vector2(NPC.velocity.X * 0.1f, -0.5f));
			}
		}

		protected override int PickFrame() => Reeling > 0f ? R.Stagger + (Reeling > StaggerTicks / 2 ? 0 : 1) : NPC.velocity.Y != 0f ? R.Run + 2 : Math.Abs(NPC.velocity.X) < 0.3f ? R.Run
			: R.Run + (int)(stride / StrideFrame) % R.RunFrames;      // in the air, its stride, as vanilla's

		public override void HitEffect(NPC.HitInfo hit) {
			if (hit.Damage > 40) {
				Reeling = StaggerTicks;
			}
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < (NPC.life <= 0 ? 18 : 4) && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 3 == 0 ? DustID.GreenBlood : DustID.Blood, out Dust d)) {
					d.velocity = new Vector2(hit.HitDirection * Main.rand.NextFloat(0.5f, 3f), Main.rand.NextFloat(-3f, 0.5f));
				}
			}
			if (NPC.life <= 0) {
				for (int k = 1; k <= 4; k++) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(0f, 6f * k), new Vector2(hit.HitDirection * Main.rand.NextFloat(1f, 3f), -Main.rand.NextFloat(1f, 3f)),
						Mod.Find<ModGore>("IrradiatedZombie_Gore" + k).Type, out _);
				}
			}
		}

		/// <summary>The server: the head takes off.</summary>
		public override void OnKill() {
			if (SafeSpawn.TryNewNPC(NPC.GetSource_Death(), (int)NPC.Center.X, (int)NPC.Top.Y + 16, ModContent.NPCType<IrradiatedZombieHead>(), out NPC head, target: NPC.target)) {
				head.velocity = new Vector2(NPC.velocity.X * 0.3f, -7f);
				head.netUpdate = true;
			}
		}
	}

	/// <summary>
	/// An irradiated zombie's head, on its own: it keeps <see cref="Range"/> px off whoever it is after, sways, and spits <see cref="CorrosiveSpit"/> at them
	/// every <see cref="SpitEvery"/> ticks, its jaw dropping <see cref="WarnTicks"/> ticks before. Nothing trails behind it (user, 2026-12-25: "remove the
	/// green effect from the back of the floating head it is feeling disruptive"): no fire, no specks, and what light it has comes from its face.
	/// </summary>
	public class IrradiatedZombieHead : StateMachineNPC, IFacilityNative
	{
		public const int Life = 380, ContactDamage = 70, Defense = 20, SpitDamage = 76;
		public const float Range = 210f, Speed = 6.2f, Turn = 0.055f, SpitSpeed = 9.5f;
		public const int SpitEvery = 118, WarnTicks = 28, RiseTicks = 34;

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			CogpunkSets.Undead[Type] = true;
			Main.npcFrameCount[Type] = H.Frames;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<CorrosiveStain>()] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });      // it is on the zombie's page
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() => glow = null;

		public override void SetDefaults() {
			NPC.width = 24;
			NPC.height = 24;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = 0.5f;
			NPC.noGravity = true;
			NPC.noTileCollide = false;
			NPC.HitSound = SoundID.NPCHit2;
			NPC.DeathSound = SoundID.NPCDeath2 with { Pitch = 0.3f };
			NPC.value = Item.buyPrice(silver: 3);
			NPC.aiStyle = -1;
			NPC.npcSlots = 0.5f;
			SpawnModBiomes = new[] { ModContent.GetInstance<FacilityBiome>().Type };
		}

		public override bool? CanFallThroughPlatforms() => true;

		/// <summary>Ticks until its next spit, the same on every side (<c>ai[1]</c> is the timer).</summary>
		private int Until => SpitEvery - (int)Timer % SpitEvery;

		protected override void UpdateState() {
			if (IsAuthority && (Timer % 30f == 1f || !NPC.HasValidTarget)) {
				int old = NPC.target;
				NPC.TargetClosest(false);
				NPC.netUpdate |= NPC.target != old;
			}
			Player target = NPC.HasValidTarget ? Main.player[NPC.target] : null;
			if (Timer < RiseTicks || target == null) {
				NPC.velocity *= 0.95f;                              // it goes up out of its collar first
			}
			else {
				float sway = MathF.Sin(Timer * 0.035f + NPC.whoAmI) * 1.0f;
				Vector2 spot = target.Center + new Vector2(sway * Range, -Range * (0.62f + 0.12f * MathF.Sin(Timer * 0.06f)));
				Vector2 to = spot - NPC.Center;
				float d = to.Length();
				Vector2 want = d > 1f ? to / d * Math.Min(Speed, d * 0.06f) : Vector2.Zero;
				NPC.velocity += (want - NPC.velocity) * Turn;
				if (NPC.collideX) {
					NPC.velocity.X = -NPC.oldVelocity.X * 0.6f;
				}
				if (NPC.collideY) {
					NPC.velocity.Y = -NPC.oldVelocity.Y * 0.6f;
				}
				NPC.direction = NPC.spriteDirection = target.Center.X > NPC.Center.X ? 1 : -1;
				if (IsAuthority && Until == SpitEvery && Vector2.DistanceSquared(target.Center, NPC.Center) < 700f * 700f) {
					Vector2 from = NPC.Center + new Vector2(NPC.direction * 8f, 6f);
					Vector2 v = (target.Center + target.velocity * 10f - from).SafeNormalize(Vector2.UnitY) * SpitSpeed - new Vector2(0f, 1.6f);
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, v, ModContent.ProjectileType<CorrosiveSpit>(), ExpertStats.HostileProjectile(NPC, SpitDamage), 1f, out _);
				}
			}
			NPC.rotation = MathHelper.Clamp(NPC.velocity.X * 0.04f, -0.35f, 0.35f);
			if (Main.dedServ) {
				return;
			}
			float mouthful = Until <= WarnTicks ? 1f : 0.35f;
			Lighting.AddLight(NPC.Center + new Vector2(NPC.spriteDirection * 12f, 0f), 0.08f * mouthful, 0.28f * mouthful, 0.03f * mouthful);
			if (Until == SpitEvery && target != null) {
				SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = 0.2f, Volume = 0.55f, MaxInstances = 3 }, NPC.Center);
			}
		}

		public override void FindFrame(int frameHeight) {
			int until = Until;
			int frame = until <= WarnTicks ? H.Spit + (until > WarnTicks / 2 ? 0 : 1) : until > SpitEvery - 9 ? H.Spit + 2 : until > SpitEvery - 16 ? H.Spit + 3 : H.Hover + (int)Timer / 6 % H.HoverFrames;
			NPC.frame.Y = frame * frameHeight;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < (NPC.life <= 0 ? 16 : 3) && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(NPC.Center + Main.rand.NextVector2Circular(9f, 9f), Main.rand.NextVector2Circular(3f, 3f));
			}
			if (NPC.life <= 0) {
				for (int k = 1; k <= 2; k++) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position, Main.rand.NextVector2Circular(3f, 3f), Mod.Find<ModGore>("IrradiatedZombieHead_Gore" + k).Type, out _);
				}
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool flip = NPC.spriteDirection == 1;
			Rectangle source = new(0, NPC.frame.Y / Math.Max(1, NPC.frame.Height) * (H.CellHeight + 2), H.CellWidth, H.CellHeight);
			Vector2 origin = new(flip ? H.CellWidth - H.OriginX : H.OriginX, H.OriginY);
			SpriteEffects effects = flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			spriteBatch.Draw(TextureAssets.Npc[Type].Value, NPC.Center - screenPos, source, Color.Lerp(drawColor, Color.White, 0.2f), NPC.rotation, origin, 1f, effects, 0f);
			if (glow?.IsLoaded == true) {
				spriteBatch.Draw(glow.Value, NPC.Center - screenPos, source, Color.White, NPC.rotation, origin, 1f, effects, 0f);
			}
			return false;
		}
	}

	/// <summary>What it spits: a glob that drops as it goes and stains whom it hits (<see cref="CorrosiveStain"/>).</summary>
	public class CorrosiveSpit : CogpunkProjectile
	{
		public const float Fall = 0.09f;

		public override void SetStaticDefaults() => Main.projFrames[Type] = 3;

		public override void SetDefaults() {
			Projectile.width = 12;
			Projectile.height = 12;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = 1;
			Projectile.timeLeft = 240;
			Projectile.aiStyle = -1;
			Projectile.ignoreWater = true;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			Projectile.velocity.Y += Fall;
			Projectile.rotation = Projectile.velocity.ToRotation() + MathHelper.Pi;       // the glob's head is at the left of its picture
			if (++Projectile.frameCounter >= 5) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % 3;
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.10f, 0.36f, 0.04f);
				if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
					SludgeSystem.Mote(Projectile.Center, Projectile.velocity * 0.1f);
				}
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) => CorrosiveStain.Give(target);

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.NPCDeath9 with { Pitch = 0.1f, Volume = 0.35f, MaxInstances = 4 }, Projectile.Center);
			for (int k = 0; k < 7 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(Projectile.Center, Main.rand.NextVector2Circular(2.4f, 2.4f));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * 14, sheet.Width, 12);
			Main.EntitySpriteDraw(sheet, Projectile.Center - Main.screenPosition, source, Color.White, Projectile.rotation, new Vector2(7f, 6f), 1f, SpriteEffects.None);
			return false;
		}
	}
}

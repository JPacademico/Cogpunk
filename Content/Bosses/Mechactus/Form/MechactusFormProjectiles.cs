using System;
using System.IO;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// The form's minigun needle: the Cak-ti's own (its sprite, 0.64.5), generic damage, and since 0.65.0 it sticks, stacks and
	/// bursts as the Cak-ti's does (<see cref="StickingNeedle"/>). The Core's research counts here (<see cref="MechactusCoreChain"/>):
	/// Spiked bursts them sooner and harder, and cools the other weapons; Pointy sharpens them and makes the thrown ones home: they
	/// pop out for <see cref="PopTicks"/>, then dive on another enemy in reach (each its own pick), or back on the same one when
	/// there is no other. <c>ai[1]</c> of a thrown needle is the enemy it homes on (-1: none).
	/// </summary>
	public class MechactusCoreSpike : StickingNeedle
	{
		public const int PopTicks = 8, HomeTicks = 58;
		public const float HomeReach = 40f * 16f, HomeSpeed = 17f;

		public override string Texture => CaktiSpike.NeedleTexture;

		private ResearchPlayer Research => CactusResearch.OwnerResearch(Projectile);

		private bool Homing => MechactusCoreChain.Has(Research, ResearchNodes.CorePointy);

		protected override int NeedlesToBurst => MechactusCoreChain.NeedlesToBurst(Research);

		protected override double BurstMultiplier => MechactusCoreChain.BurstMultiplier(Research) * CactusResearch.BurstBonus(Projectile);

		protected override int FlightUpdates => 0;

		protected override bool PiercesOnce => MechactusCoreChain.Has(Research, ResearchNodes.PenetratingThorns);

		/// <summary>Once the mech is gone its needles work loose within a minute instead of staying for the enemy's life.</summary>
		protected override bool HoldsOn => (uint)Projectile.owner < Main.maxPlayers
			&& Main.player[Projectile.owner].GetModPlayer<MechactusFormPlayer>().Form;

		/// <summary>The floor doesn't stop a homing needle: half of a burst on a walking enemy leaves downwards.</summary>
		protected override bool FlungHitsTiles => !Homing;

		protected override int ThrownTicks => Homing ? PopTicks + HomeTicks : base.ThrownTicks;

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 90;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override void OnSpawn(IEntitySource source) {
			NeedleDamage = Math.Max(1, Projectile.damage);
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (Homing) {
				modifiers.ArmorPenetration += ResearchNodes.CorePointyArmorPen;
			}
		}

		protected override void OnBurst(NPC host) {
			if (MechactusCoreChain.Has(Research, ResearchNodes.CoreSpiked)) {
				Main.player[Projectile.owner].GetModPlayer<MechactusFormPlayer>().CoolWeapons(ResearchNodes.CoreSpikedCooldownTicks);
			}
		}

		protected override void OnFlung(int host) {
			Victim = Homing ? PickTarget(host) : -1;
		}

		/// <summary>Owner: one of the other enemies in reach and in sight of where the needle left (any, at random, so a burst spreads
		/// over them), or the one it left; -1 when there is none.</summary>
		private int PickTarget(int host) {
			int hostRoot = RootEnemyIndex(host), seen = 0, pick = -1;
			Vector2 from = host >= 0 && host < Main.maxNPCs ? Main.npc[host].Center : Projectile.Center;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (RootEnemyIndex(npc.whoAmI) == hostRoot || !Huntable(npc)
					|| Vector2.DistanceSquared(npc.Center, from) > HomeReach * HomeReach
					|| !Collision.CanHitLine(from, 1, 1, npc.Center, 1, 1)) {
					continue;
				}
				seen++;
				if (Main.rand.NextBool(seen)) {
					pick = npc.whoAmI;
				}
			}
			return pick >= 0 ? pick : host >= 0 && host < Main.maxNPCs && Main.npc[host].CanBeChasedBy(Projectile) ? host : -1;
		}

		private bool Huntable(NPC npc) => npc.CanBeChasedBy(Projectile) && Projectile.localNPCImmunity[npc.whoAmI] == 0;

		protected override void FlungAI() {
			if (!Homing) {
				return;
			}
			int age = ThrownTicks - Projectile.timeLeft;
			if (age < PopTicks) {
				Projectile.velocity *= 0.93f;
				return;
			}
			int target = (int)Victim;
			NPC npc = target >= 0 && target < Main.maxNPCs ? Main.npc[target] : null;
			if (npc == null || !npc.CanBeChasedBy(Projectile)) {
				// Its prey died on the way: another, if there is one (the owner looks a few times, not every tick).
				if (Projectile.owner == Main.myPlayer && age % 8 == 0) {
					int next = PickTarget(-1);
					if (next != target) {
						Victim = next;
						Projectile.netUpdate = true;
					}
				}
				return;
			}
			if (age == PopTicks) {
				Projectile.localNPCImmunity[target] = 0;                 // back on the enemy it left: it may hit it again now
			}
			Vector2 want = (npc.Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * HomeSpeed;
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, age < PopTicks + 6 ? 0.22f : 0.4f);
		}

		protected override void OnFlungPierce() {
			if (Homing) {
				Victim = PickTarget(-1);
				Projectile.netUpdate = true;
			}
		}
	}

	/// <summary>
	/// Upgraded's attack (0.65.0, user: "a new attack (player has to set button) being the presurized spike shot dealing 250 damage
	/// and piercing up to 5 targets (5s colldown)"): Mechactus's own sniper needle in friendly colours, a lime streak instead of his
	/// ember one. Tiles stop it.
	/// </summary>
	public class MechactusCoreRail : CogpunkProjectile
	{
		public const float Speed = 22f;
		public const int TrailCopies = 9;
		public const float TrailStep = 12f;

		public override string Texture => CaktiSpike.NeedleTexture;

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = MechactusCore.RailTargets;
			Projectile.timeLeft = 120;
			Projectile.extraUpdates = 2;                                  // 66 px a tick, as his
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                           // each enemy once
		}

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				Shoot();
			}
			Lighting.AddLight(Projectile.Center, 0.45f, 0.9f, 0.25f);
			// every update, 22 px apart: a line of sparks hangs where it went by (it is off the screen in a few ticks)
			if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.Center - new Vector2(2f), 4, 4, DustID.GreenTorch, out Dust d)) {
				d.noGravity = true;
				d.velocity = Projectile.velocity * 0.04f;
				d.scale = 1.5f;
			}
		}

		/// <summary>Every client, its first tick: the pressure let go at the muzzle.</summary>
		private void Shoot() {
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = 0.45f, Volume = 0.7f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item40 with { Pitch = -0.2f, Volume = 0.8f }, Projectile.Center);
			int count = CogpunkClientConfig.RollEffect() ? 14 : 5;
			Vector2 forward = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, i % 2 == 0 ? DustID.GreenTorch : DustID.Smoke, out Dust d)) {
					d.noGravity = true;
					d.velocity = forward * Main.rand.NextFloat(1f, 7f) + Main.rand.NextVector2Circular(1.6f, 1.6f);
					d.scale = 1.3f;
				}
			}
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, -forward, 4f, 9f, 12, 800f, "Cogpunk:MechactusRail"));
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (MechactusCoreChain.Has(CactusResearch.OwnerResearch(Projectile), ResearchNodes.CorePointy)) {
				modifiers.ArmorPenetration += ResearchNodes.CorePointyArmorPen;
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.2f, Volume = 0.7f }, Projectile.Center);
			for (int i = 0; i < 8; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, i % 2 == 0 ? DustID.JunglePlants : DustID.GreenTorch, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.noGravity = i % 2 != 0;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D strip = TextureAssets.Projectile[Type].Value;
			Vector2 pos = Projectile.Center - Main.screenPosition;
			int row = HeadingSprite.RowOf(Projectile.velocity, StickingNeedle.Headings);
			Vector2 step = Projectile.velocity.SafeNormalize(Vector2.UnitX) * TrailStep;
			for (int k = TrailCopies; k >= 1; k--) {
				// the needle's own fading copies, solid enough to show on a bright sky, and the lime light over them
				float fade = 1f - k / (TrailCopies + 1f);
				HeadingSprite.Draw(strip, pos - step * k, row, StickingNeedle.Cell, StickingNeedle.Gap, Color.White * fade);
				HeadingSprite.Draw(strip, pos - step * k, row, StickingNeedle.Cell, StickingNeedle.Gap, new Color(140, 255, 90, 0) * fade);
			}
			HeadingSprite.Draw(strip, pos, row, StickingNeedle.Cell, StickingNeedle.Gap, Color.White);
			return false;
		}
	}

	/// <summary>
	/// The form's cactus missile: launched from its back, it arcs to the point the owner clicked (<c>ai[0]</c>, <c>ai[1]</c>)
	/// in <c>ai[2]</c> ticks from where it left (its <c>velocity</c> holds the start minus the target: synced with the spawn,
	/// never integrated, so every side follows the same arc), then blows up (<see cref="MechactusCoreChain.NukeRadius"/>,
	/// hurting each enemy once during <see cref="BlastTicks"/>) and throws <see cref="Spikes"/> needles upwards. Tiles cut
	/// the flight short. With "How Do They Find Their Target?" it homes: the end of its arc rides the enemy nearest the click
	/// (<see cref="quarry"/>: the owner's pick, synced), and passes to another if that one dies.
	/// </summary>
	public class MechactusCoreNuke : CogpunkProjectile
	{
		public const int BlastTicks = 4;
		public const int BoomTicks = 36;                                   // how long the blast shows
		public const int Spikes = 6;
		public const float ArcHeight = 90f;
		public const float LockReach = 24f * 16f;

		private int quarry = -1;
		private Vector2 start, goal;
		private bool launched;

		private Vector2 Target => new(Projectile.ai[0], Projectile.ai[1]);
		private float Flight => Math.Max(1f, Projectile.ai[2]);
		private ref float Age => ref Projectile.localAI[0];
		private ref float Blast => ref Projectile.localAI[1];            // ticks into the blast (0 = flying)

		private ResearchPlayer Research => CactusResearch.OwnerResearch(Projectile);

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = 2;
		}

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 140;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                           // each enemy once
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => Blast > 0f && Blast <= BlastTicks + 1 ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) =>
			MechBlast.Reaches(Projectile.Center, MechactusCoreChain.NukeRadius(Research), targetHitbox);

		public override void OnSpawn(IEntitySource source) {
			// before vanilla's first sync of it (decompiled NewProjectile: OnSpawn, then message 27), so everyone gets its target with it
			quarry = MechactusCoreChain.Has(Research, ResearchNodes.CoreHoming) ? FindQuarry(Target) : -1;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write((short)quarry);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int told = reader.ReadInt16();
			quarry = told >= 0 && told < Main.maxNPCs ? told : -1;
		}

		private int FindQuarry(Vector2 near) {
			int best = -1;
			float bestSq = LockReach * LockReach;
			foreach (NPC npc in Main.ActiveNPCs) {
				float sq = Vector2.DistanceSquared(npc.Center, near);
				if (sq < bestSq && npc.CanBeChasedBy(Projectile)) {
					best = npc.whoAmI;
					bestSq = sq;
				}
			}
			return best;
		}

		private void Track() {
			if (quarry < 0) {
				return;
			}
			NPC npc = Main.npc[quarry];
			if (npc.CanBeChasedBy(Projectile)) {
				goal = Vector2.Lerp(goal, npc.Center, 0.25f);
				return;
			}
			if (Projectile.owner == Main.myPlayer) {
				quarry = FindQuarry(goal);
				Projectile.netUpdate = true;
			}
		}

		public override void AI() {
			if (Blast > 0f) {
				Blast++;
				float left = 1f - Blast / BoomTicks;
				Lighting.AddLight(Projectile.Center, 1.1f * left, 1.2f * left, 0.4f * left);
				if (Blast > BoomTicks) {
					Projectile.Kill();
				}
				return;
			}
			if (!launched) {
				launched = true;
				goal = Target;
				start = Target + Projectile.velocity;
				Launch();
			}
			Track();
			Age++;
			float u = MathHelper.Clamp(Age / Flight, 0f, 1f);
			Vector2 before = Projectile.Center;
			Vector2 pos = Vector2.Lerp(start, goal, u) - new Vector2(0f, MathF.Sin(u * MathHelper.Pi) * ArcHeight);
			if (!MathSafety.IsFinite(pos)) {
				Projectile.Kill();
				return;
			}
			Projectile.Center = pos;
			Vector2 step = pos - before;
			if (step.LengthSquared() > 0.01f) {
				Projectile.rotation = step.ToRotation() + MathHelper.PiOver2;   // the sprite's nose points up
			}
			if (!Main.dedServ && Age % 2 == 0 && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(3f), 6, 6, Age % 4 == 0 ? DustID.Torch : DustID.Smoke, out Dust d)) {
					d.velocity = -step * 0.2f;
					d.noGravity = true;
				}
			}
			bool hitGround = u > 0.25f && Collision.SolidCollision(Projectile.Center - new Vector2(4f), 8, 8);
			if (u >= 1f || hitGround) {
				Detonate();
			}
		}

		/// <summary>Every side, its first tick: the rack is empty now; clients hear and see it go.</summary>
		private void Launch() {
			if ((uint)Projectile.owner < Main.maxPlayers) {
				Main.player[Projectile.owner].GetModPlayer<MechactusFormPlayer>().NoteLaunch();
			}
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item61 with { Pitch = -0.1f, Volume = 0.7f }, start);
			int count = CogpunkClientConfig.RollEffect() ? 8 : 3;
			for (int i = 0; i < count; i++) {
				if (SafeSpawn.TryNewDust(start + new Vector2(-6f, 8f), 12, 8, i % 2 == 0 ? DustID.Smoke : DustID.Torch, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-1.6f, 1.6f), Main.rand.NextFloat(0.5f, 2.5f));
					d.noGravity = true;
				}
			}
		}

		private void Detonate() {
			Blast = 1f;
			float radius = MechactusCoreChain.NukeRadius(Research);
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.1f, Volume = 0.8f }, Projectile.Center);
				MechBlast.Sparks(Projectile.Center, radius, 16);
			}
			if (Projectile.owner == Main.myPlayer) {
				int spike = ModContent.ProjectileType<MechactusCoreSpike>();
				// the owner's damage bonus is in the missile's own damage already
				int damage = Math.Max(1, Projectile.damage * MechactusCoreChain.SpikeDamage(Research) / Math.Max(1, MechactusCoreChain.NukeDamage(Research)));
				for (int i = 0; i < Spikes; i++) {
					float deg = -160f + i * (140f / (Spikes - 1));
					Vector2 v = MathHelper.ToRadians(deg).ToRotationVector2() * 9f;
					if (SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center - new Vector2(0f, 8f), v, spike, damage, 1f,
						out Projectile s, Projectile.owner)) {
						s.CritChance = Projectile.CritChance;
					}
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Blast > 0f) {
				MechBlast.Draw(Projectile.Center, MechactusCoreChain.NukeRadius(Research), (Blast - 1f) / BoomTicks, Projectile.identity * 0.37f);
				return false;
			}
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = tex.Height / 2 - 2;
			int frame = (int)(Age / 4) % 2;
			Rectangle src = new(0, frame * (fh + 2), tex.Width, fh);
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			Main.EntitySpriteDraw(tex, pos, src, Color.Lerp(lightColor, Color.White, 0.35f), Projectile.rotation, new Vector2(tex.Width * 0.5f, fh * 0.5f), 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>The form's plating breaking, shown on every client: the owner spawns it (harmless, it lives two ticks) and
	/// its first update throws the parts, the sparks and the bang wherever it runs.</summary>
	public class MechactusFormBurst : CogpunkProjectile
	{
		public override string Texture => CaktiSpike.NeedleTexture;

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 3;
			Projectile.tileCollide = false;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] != 0f) {
				return;
			}
			Projectile.localAI[0] = 1f;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f, Volume = 0.9f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.NPCDeath14 with { Pitch = 0.3f, Volume = 0.6f }, Projectile.Center);
			int count = CogpunkClientConfig.RollEffect() ? 30 : 10;
			for (int i = 0; i < count; i++) {
				int type = i % 3 == 0 ? DustID.GreenTorch : (i % 3 == 1 ? DustID.Electric : DustID.Smoke);
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(18f), 36, 36, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(5f, 5f);
					d.noGravity = true;
				}
			}
			MechactusHusk.ThrowParts(Projectile, 4f, hat: true);
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}
}

using System;
using System.Runtime.CompilerServices;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	/// <summary>
	/// "Slimed!"'s debuff on an enemy that touched its player. Vanilla's own Slimed (<c>BuffID.Slimed</c>) only
	/// colours an NPC (decompiled 1.4.4 <c>NPC.UpdateNPC_BuffSetFlags</c> sets <c>drippingSlime</c>, a tint and
	/// drips), so this one shows the same drips and also slows the enemy as vanilla's slows a player (<see
	/// cref="NPCHaste.ApplySlow"/>: half speed; bosses, worms and the like only drip). Vanilla's own Slimed is left
	/// as it is.
	/// </summary>
	public class ResearchSlimed : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
		}

		public override void Update(NPC npc, ref int buffIndex) {
			npc.drippingSlime = true;
			NPCHaste.ApplySlow(npc, 2);                          // refreshed every tick while the debuff lasts
		}
	}

	/// <summary>
	/// "Calcified"'s bone (reworked 0.31.0; user, 2026-12-09: "the flying bone on kill effect that the skeleton node unlocks should
	/// now hover in the air for 3 seconds and heal the player by 10 health when touched instead of dealing damage to enemies. it
	/// should also now come from the player when the player takes damage (make security measures so it isnt instanteneouly touched
	/// by the player on spawn, to prevent instant heal on hit) instead of on enemy kill"). Thrown up and out of its player as they
	/// are hurt (<see cref="ResearchPlayer.OnHurt"/>), it slows over <see cref="LaunchTicks"/> to a stop, hovers for <see
	/// cref="ResearchNodes.CalcifiedHoverTicks"/> and crumbles; touched by its player it heals <see
	/// cref="ResearchNodes.CalcifiedHeal"/> (vanilla's <c>Player.Heal</c>) and is gone. It deals no damage.
	/// <para><b>No heal on the hit itself</b>: it can be taken only once it is armed: <see cref="ArmTicks"/> after it was thrown
	/// <b>and</b> after it has been clear of its player once (it starts inside them), so a touch is always a second, deliberate
	/// one. Taken only below full life (a heart's rule), so a bone isn't spent for nothing; at most <see
	/// cref="ResearchNodes.CalcifiedMaxBones"/> of a player's are out at once.</para>
	/// <para>D2: a player projectile; the pickup is judged on its owner's client (the clear flag lives there, in
	/// <c>localAI[0]</c>) and the kill syncs (vanilla sends message 29 from the owner); the heal shows and syncs through
	/// <c>Player.Heal</c>. The bob is drawn only (per drawn frame, sub-pixel: smooth motion), so every side agrees on the hitbox.
	/// Spins through <see cref="Spins"/> pre-drawn turns, fast in the throw, slow in the hover.</para>
	/// </summary>
	public class CalcifiedBone : CogpunkProjectile
	{
		public const int Spins = 8;
		public const int LaunchTicks = 30, ArmTicks = 30;
		public const int Life = LaunchTicks + ResearchNodes.CalcifiedHoverTicks;
		public const float LaunchSpeed = 6.5f, LaunchCone = 1.05f, Drag = 0.88f;
		public const float BobPixels = 2f, BobSeconds = 1.6f;
		private const int Cell = 14, Stride = 16;

		private ref float Cleared => ref Projectile.localAI[0];      // the owner: 1 once it has been clear of its player

		/// <summary>Ticks since it was thrown (every side counts <c>timeLeft</c> down the same).</summary>
		private int Age => Life - Projectile.timeLeft;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Spins;
		}

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.damage = 0;
			Projectile.DamageType = DamageClass.Default;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		/// <summary>The throw: up and out at a random angle (the owner rolls it; the spawn carries the velocity).</summary>
		public static Vector2 ThrowVelocity() => -Vector2.UnitY.RotatedBy(Main.rand.NextFloat(-LaunchCone, LaunchCone)) * LaunchSpeed;

		public override void AI() {
			if (Age < LaunchTicks) {
				Projectile.velocity *= Drag;
			}
			else {
				Projectile.velocity = Vector2.Zero;
			}
			int frameTicks = Age < LaunchTicks ? 3 : 9;
			if (++Projectile.frameCounter >= frameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + (Projectile.velocity.X >= 0f ? 1 : Spins - 1)) % Spins;
			}
			if (!Main.dedServ && Age >= ArmTicks) {
				Lighting.AddLight(Projectile.Center, 0.30f, 0.16f, 0.14f);   // a warm glow: it can be taken
			}
			if (Projectile.owner != Main.myPlayer || Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers) {
				return;
			}
			Player owner = Main.player[Projectile.owner];
			if (owner == null || !owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			bool touching = owner.Hitbox.Intersects(Projectile.Hitbox);
			if (!touching) {
				Cleared = 1f;                              // it has left the player it came out of
			}
			if (touching && Cleared >= 1f && Age >= ArmTicks && owner.statLife < owner.statLifeMax2) {
				owner.Heal(ResearchNodes.CalcifiedHeal);
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Grab with { Pitch = 0.3f, Volume = 0.8f }, Projectile.Center);
				}
				Projectile.Kill();
			}
		}

		/// <summary>The throw stops against a block; it hovers where it stopped.</summary>
		public override bool OnTileCollide(Vector2 oldVelocity) {
			Projectile.velocity = Vector2.Zero;
			return false;
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 4; i++) {
				Core.Safety.SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Bone, out _);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, Spins - 1) * Stride, Cell, Cell);
			// the hover's bob, eased in as the throw settles, per drawn frame (smooth motion)
			float settle = MathHelper.Clamp((Age - LaunchTicks * 0.5f) / (LaunchTicks * 0.5f), 0f, 1f);
			float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * MathHelper.TwoPi / BobSeconds) * BobPixels * settle;
			// fainter until it can be taken (a fade in code, no translucent pixels in the sprite)
			float armed = MathHelper.Clamp(Age / (float)ArmTicks, 0f, 1f);
			Color color = Color.Lerp(lightColor, Color.White, 0.35f * armed) * (0.55f + 0.45f * armed);
			Vector2 at = Projectile.Center - Main.screenPosition + new Vector2(0f, bob) - new Vector2(Cell * 0.5f);
			Main.EntitySpriteDraw(texture, at, source, color, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}

	public sealed class TriggerFingerShot : GlobalProjectile
	{
		private sealed class Volley
		{
			public int Projectiles;
			public bool DealtDamage;
		}

		private static readonly ConditionalWeakTable<EntitySource_ItemUse, Volley> volleys = new();
		private Volley volley;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) {
			return lateInstantiation && entity.friendly && !entity.hostile && entity.DamageType.CountsAsClass(DamageClass.Ranged);
		}

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (projectile.owner != Main.myPlayer || projectile.owner >= Main.maxPlayers || projectile.owner < 0) {
				return;
			}
			if (source is EntitySource_ItemUse use && projectile.damage > 0 && use.Item.CountsAsClass(DamageClass.Ranged)
				&& projectile.type != ModContent.ProjectileType<Weapons.BanditsSlash>()
				&& Main.player[projectile.owner].GetModPlayer<ResearchPlayer>().Has(ResearchNodes.TriggerFinger)) {
				volley = volleys.GetValue(use, static _ => new Volley());
			}
			else if (source is EntitySource_Parent { Entity: Projectile parent } && parent.owner == projectile.owner
				&& parent.TryGetGlobalProjectile<TriggerFingerShot>(out var origin)) {
				volley = origin.volley;
			}
			if (volley != null) {
				volley.Projectiles++;
			}
		}

		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			if (volley != null && damageDone > 0) {
				volley.DealtDamage = true;
			}
		}

		public override void OnKill(Projectile projectile, int timeLeft) {
			if (volley != null && --volley.Projectiles == 0 && !volley.DealtDamage) {
				Main.player[projectile.owner].GetModPlayer<ResearchPlayer>().ShotMissed();
			}
		}
	}
}

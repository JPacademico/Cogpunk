using System;
using Cogpunk.Content.Jungle.NPCs;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using C = Cogpunk.Content.Bosses.Bezorro.Items.RhinoHelmetChain;
using R = Cogpunk.Content.Jungle.NPCs.RhinoBeetleRigData;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>
	/// Horn on steel, where somebody has just run into the helm (user: "cool clash animation when it happens"): a star that bursts, two arcs of sparks thrown to both sides and a ring that runs out, over a blink of a frame in which
	/// the wearer's head goes into it (<see cref="RhinoSkillPlayer.Butt"/>). <c>ai[0]</c>: what for, a clash or a melee hit that pays a bounce back (<see cref="PaidMode"/>, <c>ai[1]</c>: for how many); its velocity: which way
	/// the horns point. It hurts nobody.
	/// </summary>
	public sealed class HornClash : CogpunkProjectile
	{
		public const float PaidMode = 1f;
		private const int Cell = 112, Stride = 114, Pictures = 7, TicksEach = 3;

		private ref float Age => ref Projectile.localAI[0];
		private bool Pays => Projectile.ai[0] == PaidMode;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 8;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.aiStyle = -1;
			Projectile.timeLeft = Pictures * TicksEach;
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => false;

		public override void AI() {
			if (Age++ > 0f || Main.dedServ) {
				return;
			}
			Player owner = Main.player[Projectile.owner];
			int way = Projectile.velocity.X < 0f ? -1 : 1;
			KabutoShellLayer.Flare(owner);
			if (!Pays) {
				owner.GetModPlayer<RhinoSkillPlayer>().Butt(way);
			}
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = Pays ? 0.5f : -0.1f, Volume = 0.9f, MaxInstances = 4 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item37 with { Pitch = Pays ? 0.1f : -0.4f, Volume = 0.8f, MaxInstances = 4 }, Projectile.Center);
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, new Vector2(way, 0f), Pays ? 3f + Projectile.ai[1] : 5f, 9f, 10, 800f, "Cogpunk:HornClash"));
			}
			for (int k = 0; k < 20 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center, 0, 0, k % 3 == 0 ? DustID.PurpleTorch : DustID.GoldFlame, out Dust d)) {
					float to = k % 2 == 0 ? way : -way;                          // to both sides, as two blades that meet
					d.velocity = new Vector2(to * Main.rand.NextFloat(2f, 8f), Main.rand.NextFloat(-5f, 2f));
					d.noGravity = k % 4 != 0;
					d.scale = Main.rand.NextFloat(1f, 1.7f);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp((int)(Age / TicksEach), 0, Pictures - 1) * Stride, Cell, Cell);
			Vector2 at = Projectile.Center - Main.screenPosition;
			float size = Pays ? 0.75f + 0.10f * MathHelper.Clamp(Projectile.ai[1], 1f, 5f) : 1f, dim = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f;
			SpriteEffects flip = Projectile.velocity.X < 0f ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			RhinoSkillSystem.Glow(at, C.GlowOf(C.FormOf(Main.player[Projectile.owner])) * (0.6f * dim * (1f - Age / (Pictures * TicksEach))), 150f * size);
			Main.EntitySpriteDraw(sheet, at, source, Color.White * dim, 0f, new Vector2(Cell * 0.5f), size == 1f ? 1f : MathF.Round(size * 2f) / 2f, flip);
			return false;
		}
	}

	/// <summary>
	/// Stampede (user: "bounced attacks generate a quick ramming spectral beetle that pierces through enemies (1 for every bounce, no cooldown)"): the Rhino Beetle's charge as a spirit, off the way the bounce went. Where that is
	/// level it runs along the ground (over steps and down drops), else it flies straight, through walls and through everybody, each once, for <see cref="C.BeetlePercent"/>% of the weapon in hand.
	/// </summary>
	public sealed class StampedeBeetle : CogpunkProjectile
	{
		public const float Speed = 21f;
		private const int Life = 52, Fades = 12;
		private const float Level = 0.34f;

		private ref float Age => ref Projectile.localAI[0];
		private bool Runs => Projectile.ai[0] == 0f;

		/// <summary>The wearer's own client: one more, towards <paramref name="way"/>.</summary>
		internal static void Send(Player player, Vector2 way) {
			way = way.SafeNormalize(Vector2.UnitX * player.direction);
			bool level = Math.Abs(way.Y) < Level;
			if (level) {
				way = new Vector2(way.X < 0f ? -1f : 1f, 0f);
			}
			SafeSpawn.TryNewProjectile(player.GetSource_Misc("RhinoHelmet"), player.Center - way * 26f + new Vector2(0f, level ? -4f : 0f), way * Speed, ModContent.ProjectileType<StampedeBeetle>(), C.Share(C.Strength(player), C.BeetlePercent), 6f,
				out _, player.whoAmI, level ? 0f : 1f);
		}

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 7;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 76;
			Projectile.height = 48;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.timeLeft = Life;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override bool? CanCutTiles() => false;

		public override void AI() {
			Age++;
			if (Runs) {
				int ahead = (int)((Projectile.Center.X + Math.Sign(Projectile.velocity.X) * 20f) / 16f);
				if (SlamWave.Surface(ahead, Projectile.Bottom.Y, 5, 10, out int row)) {
					Projectile.velocity.Y = MathHelper.Clamp((row * 16f + 2f - Projectile.Bottom.Y) * 0.35f, -12f, 12f);
				}
				else {
					Projectile.velocity.Y *= 0.8f;
				}
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.35f, 0.28f, 0.7f);
			if (Age == 1f) {
				SoundEngine.PlaySound(SoundID.NPCHit18 with { Pitch = -0.6f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
			}
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.BottomLeft - new Vector2(0f, 6f), Projectile.width, 6, DustID.PurpleTorch, out Dust d)) {
				d.velocity = new Vector2(-Projectile.velocity.X * 0.1f, -Main.rand.NextFloat(0.5f, 2f));
				d.noGravity = true;
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = Math.Sign(Projectile.velocity.X);
			if (target.velocity.Y < -4f) {
				modifiers.DisableKnockback();                      // it doesn't bring down whom the ram has just thrown up
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float seen = MathHelper.Clamp(Math.Min((Age + 1f) / 5f, Projectile.timeLeft / (float)Fades), 0f, 1f);
			int frame = (int)(Age / 3f) % R.ChargeFrames;
			Rectangle source = new(0, frame * (R.CellHeight + 2), R.CellWidth, R.CellHeight);
			Texture2D body = TextureAssets.Projectile[Type].Value;
			if (source.Bottom > body.Height) {
				return false;
			}
			bool right = Projectile.velocity.X > 0f;
			float turn = Runs ? 0f : right ? Projectile.velocity.ToRotation() : MathHelper.WrapAngle(Projectile.velocity.ToRotation() - MathHelper.Pi);
			Vector2 origin = new(right ? R.CellWidth - R.OriginX : R.OriginX, R.OriginY), foot = new Vector2(0f, Projectile.height * 0.5f + 2f).RotatedBy(turn);
			SpriteEffects flip = right ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			for (int k = Projectile.oldPos.Length - 1; k >= 1; k -= 2) {
				if (Projectile.oldPos[k] != Vector2.Zero) {
					Main.EntitySpriteDraw(body, Projectile.oldPos[k] + Projectile.Size * 0.5f + foot - Main.screenPosition, source, new Color(90, 70, 200, 0) * (0.5f * seen * (1f - k / 8f)), turn, origin, 1f, flip);
				}
			}
			Vector2 at = Projectile.Center + foot - Main.screenPosition;
			Main.EntitySpriteDraw(body, at, source, Color.White * (0.72f * seen), turn, origin, 1f, flip);
			Main.EntitySpriteDraw(body, at, source, new Color(150, 130, 255, 0) * (0.45f * seen), turn, origin, 1f, flip);
			return false;
		}
	}
}

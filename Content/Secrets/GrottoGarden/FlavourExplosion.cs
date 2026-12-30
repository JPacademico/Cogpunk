using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// The Eternal Fruit's last node (0.90.0, user: ""Flavour Explosion" it triggers a high damage aura explosion (cool effect) when consumed dealing 500 holy area damage scaling with all damage classes"): cut
	/// across, an apple shows five petals round a star of five seeds, and so does a church's rose window. The bite draws light in for <see cref="Gather"/> ticks, throws a window of glass open around the
	/// eater, as wide as what it hits, and that bursts (<c>Assets/Effects/FlavourExplosion</c>), green for the Fruit of Life, violet for the Fruit of Death.
	/// <list type="bullet">
	/// <item><b>What it hits</b>: every enemy its rim passes over on its way out, <see cref="EternalFruitChain.ExplosionTiles"/> tiles far, walls or not, once each, a many-part enemy once in all. It
	/// stays on the eater, who may run.</item>
	/// <item><b>How hard</b>: <see cref="EternalFruitChain.DamageOf"/>, worked out as it opens, when the bite's own meal counts already. Holy: no defense, no criticals, and the undead take more.</item>
	/// </list>
	/// A projectile of the eater's: vanilla syncs it, and their client works out whom it hits. <c>ai[0]</c> is 1 for death.
	/// </summary>
	public sealed class FlavourExplosion : CogpunkProjectile
	{
		public const int Gather = 8, Open = 16, Life = 66;
		private const int CracksAt = 19;
		private const float Margin = 110f;                          // px round what it hits: where its shards fly to
		public const float Radius = EternalFruitChain.ExplosionTiles * 16f;

		// lead, four panes from dark to light, bright glass, gold, white (art/effects/FlavourExplosion.fx): the palette's Emerald, its Amethyst and Bloom, Brass and Gilt
		private static readonly Vector3[] lifeRamp = Ramp(new(8, 34, 22), new(12, 70, 42), new(20, 110, 62), new(38, 160, 80), new(78, 212, 106), new(200, 250, 160), new(223, 185, 78), new(255, 250, 222));
		private static readonly Vector3[] deathRamp = Ramp(new(26, 14, 26), new(78, 22, 88), new(128, 36, 140), new(194, 44, 112), new(234, 76, 140), new(250, 150, 178), new(223, 185, 78), new(255, 250, 222));
		private static Asset<Effect> shader;

		private bool[] struck;                                      // the owner's client: whom it has hit, by the body

		public override string Texture => "Cogpunk/Content/Secrets/GrottoGarden/EternalFruit";

		private static Vector3[] Ramp(params Color[] colors) => Array.ConvertAll(colors, static c => c.ToVector3());

		private bool Death => Projectile.ai[0] != 0f;
		private int Age => Life - Projectile.timeLeft;
		private float Opened => MathHelper.Clamp((Age - Gather) / (float)Open, 0f, 1f);

		/// <summary>How far its rim is (the shader's <c>Front</c>), px.</summary>
		private float Front {
			get {
				float v = 1f - Opened;
				return Radius * (1f - v * v * v);
			}
		}

		/// <summary>The eater's own client.</summary>
		internal static void Burst(Player eater, bool death) {
			SafeSpawn.TryNewProjectile(eater.GetSource_Misc("Cogpunk:FlavourExplosion"), eater.Center, Vector2.Zero, ModContent.ProjectileType<FlavourExplosion>(), EternalFruitChain.DamageOf(eater), 8f, out _,
				eater.whoAmI, ai0: death ? 1f : 0f, critical: true);
		}

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)(Radius + Margin) + 40;
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/FlavourExplosion")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/FlavourExplosion");
			}
		}

		public override void Unload() => shader = null;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.DamageType = ModContent.GetInstance<HolyDamageClass>();
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.ownerHitCheck = false;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override bool CanHitPvp(Player target) => false;

		/// <summary>While its rim is on its way, and the tick it arrives.</summary>
		public override bool? CanDamage() => Age > Gather && Age <= Gather + Open + 1 ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 nearest = Vector2.Clamp(Projectile.Center, targetHitbox.TopLeft(), targetHitbox.BottomRight());
			return Vector2.DistanceSquared(nearest, Projectile.Center) <= Front * Front;
		}

		private static int Body(NPC npc) => npc.realLife >= 0 && npc.realLife < Main.maxNPCs ? npc.realLife : npc.whoAmI;

		public override bool? CanHitNPC(NPC target) => target.friendly || target.CountsAsACritter || struck?[Body(target)] == true ? false : null;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => modifiers.HitDirectionOverride = target.Center.X < Projectile.Center.X ? -1 : 1;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			struck ??= new bool[Main.maxNPCs];
			struck[Body(target)] = true;
		}

		public override void AI() {
			Player eater = Main.player[Projectile.owner];
			if (eater.active && !eater.dead && MathSafety.IsFinite(eater.Center)) {
				Projectile.Center = eater.Center;                      // an aura: it opens round them wherever they go
			}
			Projectile.velocity = Vector2.Zero;
			int age = Age;
			if (age == Gather + 1 && Projectile.owner == Main.myPlayer) {
				Projectile.damage = EternalFruitChain.DamageOf(eater);   // with the meal in them
			}
			if (Main.dedServ) {
				return;
			}
			if (age <= 1) {
				SoundEngine.PlaySound(SoundID.Item4 with { Pitch = 0.45f, Volume = 0.55f }, Projectile.Center);
			}
			else if (age == Gather + 1) {
				Thrown();
			}
			else if (age == CracksAt + 3) {
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.35f, Volume = 1f }, Projectile.Center);        // glass
				SoundEngine.PlaySound(SoundID.Shatter with { Pitch = 0.15f, Volume = 0.8f }, Projectile.Center);
				Splinters();
			}
			Shine(age);
		}

		/// <summary>Clients, as it opens: a chime and a blow, and everybody near it feels it.</summary>
		private void Thrown() {
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = Death ? -0.35f : 0.15f, Volume = 0.9f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.25f, Volume = 0.8f }, Projectile.Center);
			if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 7f, 8f, 22, 1100f, "Cogpunk:FlavourExplosion"));
			}
		}

		/// <summary>Clients, as it bursts: splinters and drops of juice that fall after the glass is gone.</summary>
		private void Splinters() {
			int count = CogpunkClientConfig.RollEffect() ? 54 : 18, glass = Death ? DustID.GemAmethyst : DustID.GemEmerald, juice = Death ? DustID.PinkTorch : DustID.GreenTorch;
			for (int k = 0; k < count; k++) {
				Vector2 way = (k * MathHelper.TwoPi / count + Main.rand.NextFloat(0.1f)).ToRotationVector2();
				int kind = k % 3 == 0 ? DustID.GoldFlame : k % 3 == 1 ? glass : juice;
				if (SafeSpawn.TryNewDust(Projectile.Center + way * Main.rand.NextFloat(0.15f, 0.95f) * Radius, 0, 0, kind, out Dust d)) {
					d.velocity = way * Main.rand.NextFloat(2f, 6f) - new Vector2(0f, Main.rand.NextFloat(0f, 2f));
					d.scale = Main.rand.NextFloat(1.1f, 1.6f);
					d.noGravity = k % 3 == 0;
				}
			}
		}

		/// <summary>Clients: its light, in the middle and round its rim, as it opens and as it goes out.</summary>
		private void Shine(int age) {
			float gone = MathHelper.Clamp((age - CracksAt) / (float)(Life - CracksAt), 0f, 1f), bright = age <= Gather ? 0.5f * age / Gather : 1f - gone;
			if (bright <= 0f) {
				return;
			}
			Vector3 glow = (Death ? new Vector3(1.05f, 0.42f, 0.85f) : new Vector3(0.62f, 1.05f, 0.52f)) * bright;
			Lighting.AddLight(Projectile.Center, glow * 1.3f);
			for (int k = 0; k < 10 && age > Gather; k++) {
				Lighting.AddLight(Projectile.Center + (k * MathHelper.TwoPi / 10f).ToRotationVector2() * Front * (k % 2 == 0 ? 0.9f : 0.5f), glow);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (shader?.IsLoaded != true || !MathSafety.IsFinite(Projectile.Center)) {
				return false;
			}
			Effect fx = shader.Value;
			EffectTechnique glass = fx.Techniques["Glass"], light = fx.Techniques["Light"];
			if (glass == null || light == null) {
				return false;
			}
			int half = (int)MathF.Ceiling((Radius + Margin) / 2f) * 2;
			Vector2 at = Projectile.Center - Main.screenPosition;
			Rectangle quad = new((int)MathF.Round(at.X / 2f) * 2 - half, (int)MathF.Round(at.Y / 2f) * 2 - half, half * 2, half * 2);
			float gone = MathHelper.Clamp((Age - CracksAt) / (float)(Life - CracksAt), 0f, 1f);
			fx.Parameters["uGather"]?.SetValue(MathHelper.Clamp(Age / (float)Gather, 0f, 1f));
			fx.Parameters["uOpen"]?.SetValue(Opened);
			fx.Parameters["uBreak"]?.SetValue(gone);
			fx.Parameters["uRadius"]?.SetValue(Radius);
			fx.Parameters["uQuad"]?.SetValue(half * 2f);
			fx.Parameters["uSeed"]?.SetValue(Projectile.identity * 0.73f % 41f + 0.7f);
			fx.Parameters["uTurn"]?.SetValue(-MathHelper.PiOver2 + 0.35f * Opened + 0.4f * gone);
			fx.Parameters["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			fx.Parameters["uRamp"]?.SetValue(Death ? deathRamp : lifeRamp);
			SpriteBatch sb = Main.spriteBatch;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			sb.End();
			try {
				fx.CurrentTechnique = glass;
				sb.Begin(SpriteSortMode.Immediate, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, quad, Color.White);
				sb.End();
				fx.CurrentTechnique = light;
				sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx, Main.GameViewMatrix.TransformationMatrix);
				sb.Draw(pixel, quad, Color.White);
				sb.End();
			}
			finally {
				fx.CurrentTechnique = glass;
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			}
			return false;
		}
	}
}

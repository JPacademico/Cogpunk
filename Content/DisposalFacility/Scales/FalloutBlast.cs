using System;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// An irradiated enemy that goes off (<see cref="ScalesChain"/>, Chain Reaction): a mushroom cloud no taller than a house, her trefoil in its flash (<c>Assets/Effects/Fallout</c>, drawn by <see cref="ScalesArt"/>, all of them in
	/// one go). It is only seen: whom it hurts has been worked out by whoever set it off (<see cref="IrradiatedBlasts"/>, the server). <c>ai[0]</c>: how far it reaches, px (its ring runs that far); the cloud itself is smaller, so that
	/// a crowd of them doesn't hide the fight.
	/// </summary>
	public sealed class FalloutBlast : CogpunkProjectile
	{
		public const int Life = 60;

		public override string Texture => "Cogpunk/Content/DisposalFacility/Sludge/SludgeMote";       // nothing of it is drawn

		internal float Radius => float.IsFinite(Projectile.ai[0]) ? MathHelper.Clamp(Projectile.ai[0], 32f, 320f) : 112f;
		/// <summary>px: the cloud itself.</summary>
		internal float Body => Radius * 0.82f;
		internal int Age => Life - Projectile.timeLeft;

		/// <summary>The server or a single player.</summary>
		internal static void Set(Vector2 at, float radius) =>
			SafeSpawn.TryNewProjectile(new EntitySource_Misc("Cogpunk:IrradiatedScales"), at, Vector2.Zero, ModContent.ProjectileType<FalloutBlast>(), 0, 0f, out _, ai0: radius);

		public override void SetStaticDefaults() => ProjectileID.Sets.DrawScreenCheckFluff[Type] = 520;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			Projectile.hide = true;                                    // DrawBehind
		}

		/// <summary>Over the enemies, under every other projectile: nobody's shot is hidden in the smoke.</summary>
		public override void DrawBehind(int index, System.Collections.Generic.List<int> behindNPCsAndTiles, System.Collections.Generic.List<int> behindNPCs, System.Collections.Generic.List<int> behindProjectiles,
			System.Collections.Generic.List<int> overPlayers, System.Collections.Generic.List<int> overWiresUI) => behindProjectiles.Add(index);

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override bool? CanDamage() => false;

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0]++ == 0f) {
				Boom();
			}
			float bright = MathF.Exp(-Age / 13f) * 1.2f;
			Lighting.AddLight(Projectile.Center, 0.55f * bright, 1.05f * bright, 0.16f * bright);
			Lighting.AddLight(Projectile.Center - new Vector2(0f, Body * (1f - MathF.Exp(-Age / 17f))), 0.40f * bright, 0.80f * bright, 0.12f * bright);
		}

		private void Boom() {
			Vector2 at = Projectile.Center;
			SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.25f, Volume = 0.7f, PitchVariance = 0.15f, MaxInstances = 4 }, at);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.5f, Volume = 0.6f, MaxInstances = 4 }, at);
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(at, Main.LocalPlayer.Center) < 1200f * 1200f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Vector2.UnitY, 3f, 8f, 12, 1100f, "Cogpunk:Fallout"));
			}
			for (int k = 0; k < 8 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(at + Main.rand.NextVector2Circular(16f, 12f), Main.rand.NextVector2Circular(4.5f, 3.5f) - new Vector2(0f, Main.rand.NextFloat(0.5f, 2.5f)));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			ScalesArt.DrawClouds(Main.spriteBatch);
			return false;
		}
	}
}

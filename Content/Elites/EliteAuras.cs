using System;
using Cogpunk.Core.Configs;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	/// <summary>
	/// The elites' auras (0.18.0, user: "rework the aura visual effect of the elite enemies, it is stiff and ugly currently. make
	/// it more visualy appealing but not overwelming"; until then a dashed ring sprite scaled five times up, <see
	/// cref="EliteVisuals"/>'s fallback now). Each aura power (the Guard, Slow and Soul auras, <see cref="EliteEffects.AuraRadius"/>,
	/// 10 px further in for each one more, as before) is drawn by <c>Assets/Effects/EliteAura</c>: a thin rim of its colour with two
	/// brighter arcs sweeping slowly round it, a soft glow just inside it, and a faint field with thin pulses running outward,
	/// clear round the enemy itself. All of them in one additive batch after the NPCs are drawn (<see cref="PostDrawTiles"/>:
	/// vanilla calls it between the NPCs and the projectiles, no batch open), at most <see cref="MaxAuras"/> a frame, only those
	/// that reach the screen. Reduce Flashing stills the arcs and pulses. Clients only; drawing only.
	/// </summary>
	public sealed class EliteAuras : ModSystem
	{
		public const int MaxAuras = 8;
		public const float Margin = 4f, RingStep = 10f;

		internal static readonly Color GuardColor = new(223, 185, 78), SlowColor = new(198, 189, 255), SoulColor = new(118, 220, 162);
		private static Asset<Effect> shader;

		/// <summary>The shader is there: the elites' sprite rings stand down (<see cref="EliteVisuals"/>).</summary>
		internal static bool ShaderReady => shader?.IsLoaded == true;

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/EliteAura")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/EliteAura");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void PostDrawTiles() {
			if (!ShaderReady) {
				return;
			}
			Effect fx = shader.Value;
			bool begun = false;
			int drawn = 0;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			float time = Main.GlobalTimeWrappedHourly;
			Vector2 view = new Vector2(Main.screenWidth, Main.screenHeight) / Math.Max(0.1f, Main.GameViewMatrix.Zoom.X);
			Vector2 mid = Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f;
			SpriteBatch sb = Main.spriteBatch;
			try {
				foreach (NPC npc in Main.ActiveNPCs) {
					if (drawn >= MaxAuras) {
						break;
					}
					if (npc.Opacity <= 0f || EliteNPC.GetTier(npc) == EliteTier.None) {
						continue;
					}
					float radius = EliteEffects.AuraRadius;
					Vector2 centre = npc.Center + new Vector2(0f, npc.gfxOffY);
					if (MathF.Abs(centre.X - mid.X) > view.X * 0.5f + radius || MathF.Abs(centre.Y - mid.Y) > view.Y * 0.5f + radius) {
						continue;
					}
					for (int k = 0; k < 3 && drawn < MaxAuras; k++) {
						ElitePower power = k == 0 ? ElitePower.GuardAura : k == 1 ? ElitePower.SlowAura : ElitePower.SoulAura;
						if (!EliteNPC.HasPower(npc, power)) {
							continue;
						}
						if (!begun) {
							sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
								Main.GameViewMatrix.TransformationMatrix);
							begun = true;
						}
						Color colour = k == 0 ? GuardColor : k == 1 ? SlowColor : SoulColor;
						float quad = (radius + Margin) * 2f;
						fx.Parameters["uTime"]?.SetValue(time);
						fx.Parameters["uRadius"]?.SetValue(radius);
						fx.Parameters["uQuad"]?.SetValue(quad);
						fx.Parameters["uSeed"]?.SetValue(npc.whoAmI * 0.73f + k * 2.1f);
						fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
						Vector2 at = centre - Main.screenPosition - new Vector2(quad * 0.5f);
						int left = (int)MathF.Round(at.X / 2f) * 2, top = (int)MathF.Round(at.Y / 2f) * 2;
						colour.A = (byte)(255 * MathHelper.Clamp(npc.Opacity, 0f, 1f));
						// the whole texture over a destination rectangle: texture coordinates 0..1 across the quad
						sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(left, top, (int)quad, (int)quad), colour);
						radius -= RingStep;
						drawn++;
					}
				}
			}
			finally {
				if (begun) {
					sb.End();
				}
			}
		}
	}
}

using Cogpunk.Core.Configs;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// The distortion round Bezorro while he charges behind his shield (user: "cool visual increasing distorcion arround him for
	/// the charge effect"): a vanilla scene filter (<c>Assets/Effects/BezorroHaze</c>, art/effects/BezorroHaze.fx) that bends the
	/// finished picture round him in rings running inwards, harder as the charge grows, a ring of violet light closing in on him.
	/// The boss asks for it every tick of the charge (<see cref="Request"/>, clients); the filter is switched on and off only when
	/// that starts or stops (vanilla fades it). Vanilla runs scene filters only with the Color or White lighting (decompiled
	/// <c>Main.DoDraw</c>); without them the charge still shows its motes, shield and sound. Reduce Flashing softens it.
	/// </summary>
	public sealed class BezorroHaze : ModSystem
	{
		public const string FilterName = "Cogpunk:BezorroHaze";
		public const float Radius = 11f * 16f;
		private static Asset<Effect> shader;
		private static Filter filter;
		private static Vector4 haze;
		private static uint requestedAt;
		private static bool requested;

		internal static Vector4 Haze => haze;

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset("Cogpunk/Assets/Effects/BezorroHaze")) {
				return;
			}
			shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/BezorroHaze");
			filter = new Filter(new BezorroHazeShaderData(shader, "BezorroHazePass").UseColor(new Color(124, 107, 224)).UseIntensity(1f),
				EffectPriority.High);
			Filters.Scene[FilterName] = filter;
		}

		public override void Unload() {
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			filter = null;
			shader = null;
			requested = false;
		}

		public override void ClearWorld() {
			requested = false;
			haze = Vector4.Zero;
		}

		/// <summary>Clients, every tick of the charge: the haze round <paramref name="centre"/> at <paramref name="charge"/> (0..1).</summary>
		public static void Request(Vector2 centre, float charge) {
			if (Main.dedServ) {
				return;
			}
			float k = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.6f : 1f;
			haze = new Vector4(centre.X, centre.Y, Radius, MathHelper.Clamp(charge, 0f, 1f) * k);
			requestedAt = Main.GameUpdateCount;
			requested = true;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || filter == null || shader?.IsLoaded != true) {
				return;
			}
			bool want = requested && SlowMotion.Lately(requestedAt, 2);
			if (!want) {
				requested = false;
			}
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, new Vector2(haze.X, haze.Y));
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}
	}

	/// <summary>The filter's shader data: vanilla's uniforms plus the haze (<c>uHaze</c>) and the view in world px
	/// (<see cref="SceneFilterView"/>).</summary>
	public sealed class BezorroHazeShaderData : ScreenShaderData
	{
		public BezorroHazeShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				fx.Parameters["uHaze"]?.SetValue(BezorroHaze.Haze);
				SceneFilterView.Set(fx);
			}
			base.Apply();
		}
	}
}

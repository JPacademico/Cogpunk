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

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// What the Salamancer's last charge does to the air of her hall (0.78.0): a vanilla scene filter (<c>Assets/Effects/SalamancerHaze</c>,
	/// art/effects/SalamancerHaze.fx) that bends the finished picture: everything is drawn in towards the sun over her mouth, then a wall of bent light runs out from
	/// it, and the air beside the beam boils. She asks for it on every tick of the charge (<see cref="Request"/>, clients); the filter is switched on and off only when that
	/// starts or stops. Vanilla runs scene filters only with the Color or White lighting (decompiled <c>Main.DoDraw</c>); without them the rest of the charge shows
	/// as it is. Reduce Flashing softens it.
	/// </summary>
	public sealed class SalamancerHaze : ModSystem
	{
		public const string FilterName = "Cogpunk:SalamancerHaze";
		private const string Path = "Cogpunk/Assets/Effects/SalamancerHaze";
		private static Asset<Effect> shader;
		private static Filter filter;
		private static uint requestedAt;
		private static bool requested;

		/// <summary>The sun (its place in the world, how far it reaches, how hard it draws), the wall (from where, how far it has come, how hard it bends) and the beam (its
		/// axis, her mouth's height, half its width, how hot).</summary>
		internal static Vector4 Sun { get; private set; }
		internal static Vector4 Shock { get; private set; }
		internal static Vector4 Beam { get; private set; }

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset(Path)) {
				return;
			}
			shader = ModContent.Request<Effect>(Path);
			filter = new Filter(new SalamancerHazeShaderData(shader, "SalamancerHazePass").UseColor(new Color(178, 240, 40)).UseIntensity(1f), EffectPriority.VeryHigh);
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
			Sun = Shock = Beam = Vector4.Zero;
		}

		/// <summary>Clients, on every tick of the charge: each as above, its last number 0 to 1 (0: not now).</summary>
		public static void Request(Vector4 sun, Vector4 shock, Vector4 beam) {
			if (Main.dedServ) {
				return;
			}
			float k = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f;
			sun.W = MathHelper.Clamp(sun.W, 0f, 1f) * k;
			shock.W = MathHelper.Clamp(shock.W, 0f, 1f) * k;
			beam.W = MathHelper.Clamp(beam.W, 0f, 1f) * k;
			Sun = sun;
			Shock = shock;
			Beam = beam;
			requestedAt = Main.GameUpdateCount;
			requested = true;
		}

		private static Vector4 Settled(Vector4 v) {
			v.W = v.W < 0.01f ? 0f : v.W * 0.86f;
			return v;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || filter == null || shader?.IsLoaded != true) {
				return;
			}
			bool want = requested && SlowMotion.Lately(requestedAt, 2);
			if (!want) {                                               // she has let go of it, or is dead: the air settles while vanilla fades the filter out
				requested = false;
				Sun = Settled(Sun);
				Shock = Settled(Shock);
				Beam = Settled(Beam);
			}
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, new Vector2(Sun.X, Sun.Y));
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}
	}

	/// <summary>The filter's shader data: vanilla's uniforms, what she asked for, and the view in world px (<see cref="SceneFilterView"/>).</summary>
	public sealed class SalamancerHazeShaderData : ScreenShaderData
	{
		public SalamancerHazeShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				fx.Parameters["uSun"]?.SetValue(SalamancerHaze.Sun);
				fx.Parameters["uShock"]?.SetValue(SalamancerHaze.Shock);
				fx.Parameters["uBeam"]?.SetValue(SalamancerHaze.Beam);
				SceneFilterView.Set(fx);
			}
			base.Apply();
		}
	}
}

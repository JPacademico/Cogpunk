using System;
using Cogpunk.Core.Configs;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Jadey.Weapons.JadeGlaiveFormRigData;
using R = Cogpunk.Content.Bosses.Jadey.Weapons.JadeGlaiveRigData;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// The Jade Cursed Glaives' looks by form (0.36.0): the transformations' sheets (art/bosses/jadey/make_glaive_forms_art.py:
	/// the user's two designs posed through the base glaive's own 3D swing and spin) and the infusion's glow shader
	/// (art/effects/JadeGlaiveGlow.fx). Clients only; a missing asset falls back to the base glaive's look.
	/// </summary>
	public sealed class JadeGlaiveArt : ModSystem
	{
		private const string Dir = "Cogpunk/Content/Bosses/Jadey/Weapons/";
		private static readonly string[] Names = { null, "JadeDemonGlaive", "FellflameGlaive" };

		private static Asset<Texture2D>[] icons, slashes, trails, spins;
		private static Asset<Effect> glow;

		/// <summary>The infusion glow's colour by form (lime jade, the demon's acid lime, the fellflame's hot yellow-green).</summary>
		private static readonly Color[] GlowColours = { new(120, 255, 110), new(170, 255, 60), new(215, 255, 50) };

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			icons = new Asset<Texture2D>[Names.Length];
			slashes = new Asset<Texture2D>[Names.Length];
			trails = new Asset<Texture2D>[Names.Length];
			spins = new Asset<Texture2D>[Names.Length];
			for (int k = 1; k < Names.Length; k++) {
				icons[k] = Optional(Dir + Names[k]);
				slashes[k] = Optional(Dir + Names[k] + "_Slash");
				trails[k] = Optional(Dir + Names[k] + "_Trail");
				spins[k] = Optional(Dir + Names[k] + "_Thrown");
			}
			const string fx = "Cogpunk/Assets/Effects/JadeGlaiveGlow";
			if (ModContent.HasAsset(fx)) {
				glow = ModContent.Request<Effect>(fx);
			}
		}

		public override void Unload() {
			icons = slashes = trails = spins = null;
			glow = null;
		}

		private static Asset<Texture2D> Optional(string path) => ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;

		private static Texture2D Loaded(Asset<Texture2D>[] set, GlaiveForm form) {
			int k = (int)form;
			return set != null && k > 0 && k < set.Length && set[k]?.IsLoaded == true ? set[k].Value : null;
		}

		/// <summary>The form's inventory sprite, or null for the base glaive (or a missing sheet).</summary>
		internal static Texture2D Icon(GlaiveForm form) => Loaded(icons, form);

		/// <summary>A slash frame's sheet and cell: the form's own (its cells are taller), else the base glaive's.</summary>
		internal static Texture2D SlashSheet(GlaiveForm form, out int cellWidth, out int cellHeight, out int originX, out int originY) {
			Texture2D own = Loaded(slashes, form);
			if (own != null) {
				int k = (int)form - 1;
				cellWidth = F.CellWidth[k];
				cellHeight = F.CellHeight[k];
				originX = F.OriginX[k];
				originY = F.OriginY[k];
				return own;
			}
			cellWidth = R.CellWidth;
			cellHeight = R.CellHeight;
			originX = R.OriginX;
			originY = R.OriginY;
			return TextureAssets.Projectile[ModContent.ProjectileType<JadeGlaiveSlash>()].Value;
		}

		/// <summary>The form's own phantom slash (0.36.1: drawn at its longer reach, on its slash cells), or null for the base's
		/// (the slash's _Trail texture, on the base cells). Both sheets of a form must be loaded to use its cells.</summary>
		internal static Texture2D FormTrail(GlaiveForm form) => Loaded(slashes, form) != null ? Loaded(trails, form) : null;

		/// <summary>The slash's hit reach against the base glaive's: 1 for the base, more for the longer forms.</summary>
		internal static float ReachScale(GlaiveForm form) => form == GlaiveForm.Jade ? 1f : F.ReachScale[(int)form - 1];

		/// <summary>The thrown glaive's square box against enemies (px) for the form.</summary>
		internal static int ThrowHitSize(GlaiveForm form) => form == GlaiveForm.Jade ? JadeGlaiveThrown.HitSize : F.ThrowHitSize[(int)form - 1];

		/// <summary>The thrown glaive's spin sheet and cell for the form.</summary>
		internal static Texture2D SpinSheet(GlaiveForm form, out int cell) {
			Texture2D own = Loaded(spins, form);
			if (own != null) {
				cell = F.SpinCell[(int)form - 1];
				return own;
			}
			cell = R.SpinCell;
			return TextureAssets.Projectile[ModContent.ProjectileType<JadeGlaiveThrown>()].Value;
		}

		internal static Color GlowColour(GlaiveForm form) => GlowColours[Math.Clamp((int)form, 0, GlowColours.Length - 1)];

		/// <summary>
		/// The infusion's glow (user: "when the glaive is infused it has a cool faint shader glow on the blades"): the frame drawn
		/// again with the sprite's own transform through the glow shader, added. Vanilla's projectile batch (decompiled
		/// <c>Main.DrawProjectiles</c> and <c>DrawCachedProjs</c>: Deferred, AlphaBlend, <c>DefaultSamplerState</c>, no depth,
		/// <c>Rasterizer</c>, <c>Transform</c>) is restored exactly, even on an exception. Nothing without the shader.
		/// </summary>
		internal static void DrawGlow(Texture2D sheet, Vector2 at, Rectangle frame, float rotation, Vector2 origin, SpriteEffects flip,
			GlaiveForm form, float strength) {
			if (glow?.IsLoaded != true || sheet == null || strength <= 0f) {
				return;
			}
			Effect fx = glow.Value;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			fx.Parameters["uFrame"]?.SetValue(new Vector4(frame.X / (float)sheet.Width, frame.Y / (float)sheet.Height,
				frame.Right / (float)sheet.Width, frame.Bottom / (float)sheet.Height));
			fx.Parameters["uTexel"]?.SetValue(new Vector2(1f / sheet.Width, 1f / sheet.Height));
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uStrength"]?.SetValue(MathHelper.Clamp(strength, 0f, 1f));
			fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
			SpriteBatch sb = Main.spriteBatch;
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				sb.Draw(sheet, at, frame, GlowColour(form), rotation, origin, 1f, flip, 0f);
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}

		/// <summary>The glow's strength while infused: faint, breathing a little (still with Reduce flashing).</summary>
		internal static float InfusedStrength() {
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			return calm ? 0.6f : 0.6f + 0.15f * MathF.Sin(Main.GlobalTimeWrappedHourly * 4f);
		}
	}
}

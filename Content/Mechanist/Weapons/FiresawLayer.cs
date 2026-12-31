using System;
using System.Collections.Generic;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Draws a <see cref="SawSword"/> in its wielder's hand, by its <see cref="SawShape"/>: the saw at the swing's angle with its chain running (<c>Swing</c>, a frame every <see cref="SawShape.FrameTicks"/> ticks), what burns on it
	/// always (<c>Swing_Glow</c>), its fire on top while it burns (<c>Fire</c>, at full brightness), and through the slash a smear: the saw again where it was the last <see cref="Ghosts"/> ticks, fainter each tick back, under the
	/// real one (the slam's smear, <c>Core.Combat.SlamTrailLayer</c>).
	/// <para>Under it all, the phantom slash: a crescent over the arc the blade swept in the last <see
	/// cref="TrailTicks"/> ticks, round the shoulder (vanilla's arm points along the blade, so the blade's line runs
	/// through the shoulder: the hand <see cref="ArmReach"/> px out, decompiled <c>Player.GetFrontHandPosition</c>),
	/// its leading edge on the blade. The sheets (<c>Trail</c>, <c>TrailFire</c> out to the
	/// fire's reach) hold <see cref="TrailFrames"/> crescents, each <see cref="TrailStep"/> longer; the one nearest
	/// the sweep is turned onto the blade and mirrored for an up-slash, added onto what is behind it (alpha 0 under
	/// premultiplied blending: light, never a dark smear) at <see cref="TrailOpacity"/>, fuller the faster the blade
	/// moves. It grows through the slash and shrinks into the blade as the swing settles.</para>
	/// <para>A saw with a <c>Burn</c> sheet leaves its burning slash in the air where it was made (<see cref="FiresawPlayer.BurnAge"/>), and there it is eaten away.</para>
	/// <para>Each copy is posed exactly as vanilla poses a held swing (decompiled
	/// <c>PlayerDrawLayers.DrawPlayer_27_HeldItem</c>: at <c>itemLocation</c>, turned by <c>itemRotation</c>, the
	/// item's scale, mirrored by <c>itemEffect</c>), except that its pivot is the grip on the blade's axis (<see
	/// cref="SawShape.GripX"/>, <see cref="SawShape.GripY"/>) instead of the sprite's corner, so the hand holds the
	/// grip with the fuel canister behind it.</para>
	/// </summary>
	public sealed class FiresawLayer : PlayerDrawLayer
	{
		public const int Ghosts = 3, Gap = 2;
		private static readonly float[] Opacity = { 0.45f, 0.28f, 0.13f };

		// the phantom slash
		public const int TrailFrames = 6;
		public const float TrailStep = 24f * MathHelper.Pi / 180f;   // frame k spans (k + 1) steps
		public const int TrailTicks = 3;                             // the sweep it shows: the last 3 ticks
		public const float TrailMin = 0.2f;                          // radians: a shorter sweep shows none
		public const float TrailFull = 1.4f;                         // radians: a sweep this long shows at full opacity
		public const float TrailOpacity = 0.5f;
		public const float ArmReach = 10f;                           // the hand's distance out along the blade from the shoulder

		private sealed record Sheets(Asset<Texture2D> Swing, Asset<Texture2D> SwingGlow, Asset<Texture2D> Fire, Asset<Texture2D> Trail, Asset<Texture2D> TrailFire, Asset<Texture2D> Burn);

		private static readonly Dictionary<string, Sheets> sheets = new();

		/// <summary>Every saw's pictures, asked for once.</summary>
		public override void SetStaticDefaults() {
			if (Main.dedServ) {
				return;
			}
			foreach (SawSword saw in ModContent.GetContent<SawSword>()) {
				string path = "Cogpunk/Content/Mechanist/Weapons/" + saw.Shape.Name;
				sheets[saw.Shape.Name] = new Sheets(DepthLayers.RequestOptional(path + "Swing"), DepthLayers.RequestOptional(path + "Swing_Glow"), DepthLayers.RequestOptional(path + "Fire"), DepthLayers.RequestOptional(path + "Trail"),
					DepthLayers.RequestOptional(path + "TrailFire"), DepthLayers.RequestOptional(path + "Burn"));
			}
		}

		public override void Unload() => sheets.Clear();

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (drawInfo.shadow != 0f) {
				return false;
			}
			FiresawPlayer it = drawInfo.drawPlayer.GetModPlayer<FiresawPlayer>();
			return it.Active || it.BurnAge < FiresawPlayer.BurnTicks;
		}

		private static bool Has(Asset<Texture2D> sheet) => sheet?.IsLoaded == true;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			FiresawPlayer swing = player.GetModPlayer<FiresawPlayer>();
			if (swing.BurnAge < FiresawPlayer.BurnTicks && swing.BurnOf is SawShape left && sheets.TryGetValue(left.Name, out Sheets burnt) && Has(burnt.Burn)) {
				AddBurn(ref drawInfo, swing, left, burnt.Burn.Value);
			}
			if (!swing.Active || swing.Saw is not SawShape it || !sheets.TryGetValue(it.Name, out Sheets its) || !Has(its.Swing)) {
				return;
			}
			bool burning = SawSword.Burning(player) && Has(its.Fire), glows = Has(its.SwingGlow);
			float scale = player.GetAdjustedItemScale(player.HeldItem);
			Color light = player.HeldItem.GetAlpha(Lighting.GetColor((int)(player.Center.X / 16f), (int)(player.Center.Y / 16f)));
			int frame = (int)(Main.GameUpdateCount / it.FrameTicks % it.Frames);
			float done = SawSword.Done(player);
			if (done >= SawSword.WindEnd && done < SawSword.OverEnd) {   // the smear: through the slash and its overshoot
				AddTrail(ref drawInfo, player, it, its, burning, scale);
				for (int k = Ghosts; k >= 1; k--) {
					if (SawSword.Done(player, k) < SawSword.WindEnd - 0.05f) {
						continue;                                  // nothing to trail before the slash starts
					}
					float ghost = SawSword.SwingAngle(player, k);
					Add(ref drawInfo, player, its.Swing.Value, it.Size, it.GripX, it.GripY, frame, ghost, light * Opacity[k - 1], scale);
					if (burning) {
						Add(ref drawInfo, player, its.Fire.Value, it.FireSize, it.GripX, it.FireGripY, frame, ghost, Color.White * Opacity[k - 1], scale);
					}
				}
			}
			float facing = SawSword.SwingAngle(player);
			Add(ref drawInfo, player, its.Swing.Value, it.Size, it.GripX, it.GripY, frame, facing, light, scale);
			if (glows) {
				Add(ref drawInfo, player, its.SwingGlow.Value, it.Size, it.GripX, it.GripY, frame, facing, Color.White, scale);
			}
			if (burning) {
				Add(ref drawInfo, player, its.Fire.Value, it.FireSize, it.GripX, it.FireGripY, frame, facing, Color.White, scale);
			}
		}

		/// <summary>The phantom slash: the crescent nearest the blade's sweep over the last <see cref="TrailTicks"/> ticks, its
		/// pivot on the shoulder, its leading edge along the blade, mirrored when the blade turns counter-clockwise on screen.</summary>
		private static void AddTrail(ref PlayerDrawSet drawInfo, Player player, SawShape it, Sheets its, bool burning, float scale) {
			Asset<Texture2D> sheet = burning ? its.TrailFire : its.Trail;
			if (!Has(sheet)) {
				return;
			}
			float facing = SawSword.SwingAngle(player);
			Vector2 now = SwingPose.BladeDirection(player, facing);
			Vector2 back = SwingPose.BladeDirection(player, SawSword.SwingAngle(player, TrailTicks));
			float sweep = MathF.Atan2(back.X * now.Y - back.Y * now.X, Vector2.Dot(back, now));   // + clockwise on screen
			float span = MathF.Abs(sweep);
			if (!float.IsFinite(span) || span < TrailMin) {
				return;
			}
			SwingPose.Compute(player, facing, out Vector2 hand, out _);
			Vector2 shoulder = drawInfo.Position + (hand - now * ArmReach - player.position);
			int frame = Math.Clamp((int)(span / TrailStep + 0.5f), 1, TrailFrames) - 1;
			AddCrescent(ref drawInfo, sheet.Value, burning ? it.FireTrail : it.Trail, frame, shoulder, now.ToRotation(), sweep > 0f, SizeOf(it, burning, scale), TrailOpacity * MathHelper.Clamp(span / TrailFull, 0.35f, 1f));
		}

		/// <summary>The slash its fire left in the air: where it was made, frame after frame less of it.</summary>
		private static void AddBurn(ref PlayerDrawSet drawInfo, FiresawPlayer swing, SawShape it, Texture2D sheet) {
			float u = swing.BurnAge / (float)FiresawPlayer.BurnTicks;
			AddCrescent(ref drawInfo, sheet, it.FireTrail, Math.Clamp((int)(u * it.BurnFrames), 0, it.BurnFrames - 1), swing.BurnAt, swing.BurnTurn, swing.BurnClockwise, SizeOf(it, true, swing.BurnScale),
				CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.35f : 0.62f);
		}

		/// <summary>How much larger than drawn: the crescents are drawn for a blade of scale 1, and the arm doesn't grow with it.</summary>
		private static float SizeOf(SawShape it, bool burning, float scale) {
			float reach = burning ? it.FireReach : it.Reach;
			return (ArmReach + reach * scale) / (ArmReach + reach);
		}

		/// <param name="cell">The shoulder in a frame (X, Y) and the frame's size.</param>
		private static void AddCrescent(ref PlayerDrawSet drawInfo, Texture2D sheet, Rectangle cell, int frame, Vector2 shoulder, float turn, bool clockwise, float size, float opacity) {
			Rectangle source = new(0, frame * (cell.Height + Gap), cell.Width, cell.Height);
			if (source.Bottom > sheet.Height) {
				return;
			}
			Vector2 at = new((int)(shoulder.X - Main.screenPosition.X), (int)(shoulder.Y - Main.screenPosition.Y));
			Vector2 origin = new(cell.X, clockwise ? cell.Y : cell.Height - cell.Y);
			Color color = new Color(255, 255, 255, 0) * opacity;      // alpha 0: added onto what is behind it
			drawInfo.DrawDataCache.Add(new DrawData(sheet, at, source, color, turn, origin, size, clockwise ? SpriteEffects.None : SpriteEffects.FlipVertically));
		}

		/// <summary>One copy of a sheet (square frames of <paramref name="size"/>, <see cref="Gap"/> px apart) posed at
		/// <paramref name="facing"/>, pivoting on the grip.</summary>
		private static void Add(ref PlayerDrawSet drawInfo, Player player, Texture2D sheet, int size, int gripX, int gripY, int frame, float facing,
			Color color, float scale) {
			Rectangle source = new(0, frame * (size + Gap), size, size);
			if (source.Bottom > sheet.Height) {
				return;
			}
			SwingPose.Compute(player, facing, out Vector2 hand, out float rotation);
			Vector2 location = drawInfo.Position + (hand - player.position);   // as PlayerDrawSet.ItemLocation is made
			Vector2 at = new((int)(location.X - Main.screenPosition.X), (int)(location.Y - Main.screenPosition.Y));
			Vector2 origin = new(player.direction == 1 ? gripX : size - gripX, player.gravDir == -1f ? size - gripY : gripY);
			drawInfo.DrawDataCache.Add(new DrawData(sheet, at, source, color, rotation, origin, scale, drawInfo.itemEffect));
		}
	}
}

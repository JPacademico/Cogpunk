using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>How he looks this tick, worked out from the fight (<see cref="LethalLearningMechanism"/>.Visuals) and drawn by <see cref="MindBody"/>.</summary>
	public struct MindLook
	{
		/// <summary>The world's light on him, and the light of his eye.</summary>
		public Color Light, Tint;
		/// <summary>His skin: 0 whole, 1 to 3 tearing, 4 gone.</summary>
		public int Stage;
		/// <summary>How far each half of him stands aside, and up (px).</summary>
		public float Open, LeftUp, RightUp;
		/// <summary>0..1 and over: the lights in his grooves, the eye's light on his folds, the light in the barrels behind him.</summary>
		public float Glow, Spill, Mouths;
		public int Clock, Gauge;
		/// <summary>1 as he is; less: he fades.</summary>
		public float Strength;
	}

	/// <summary>
	/// The Lethal Learning Mechanism's body (0.87.0): the barrels, the column of light between his halves, the two halves (in skin, torn, in steel), the machine on them and his eye; at
	/// most sixteen pictures from three sheets in the game's own batch. His halves breathe, quake and open by whole px, never turned or stretched, so his pixels stay where they are.
	/// </summary>
	public static class MindBody
	{
		public static void Draw(SpriteBatch sb, Vector2 at, in MindLook look, MindEye eye) {
			Texture2D body = MindArt.Body, glow = MindArt.Glow;
			short[] t = R.Body, g = R.Glow;
			Color light = look.Light * look.Strength;
			int stage = Math.Clamp(look.Stage, 0, R.HalfStages - 1);
			float open = MindArt.Snap(look.Open);
			Vector2 left = at + new Vector2(-open, MindArt.Snap(look.LeftUp)), right = at + new Vector2(open, MindArt.Snap(look.RightUp));
			MindArt.Put(sb, body, t, R.Back, at, light);
			if (look.Mouths > 0.02f) {
				MindArt.Put(sb, glow, g, R.Mouths, at, MindArt.Added(look.Tint, look.Mouths * look.Strength));
			}
			if (open >= 2f) {
				MindArt.Put(sb, body, t, R.Core, at, light);
				MindArt.Put(sb, glow, g, R.Plasma + look.Clock / 5 % R.PlasmaFrames, at, MindArt.Added(Color.Lerp(look.Tint, Color.White, 0.25f), Math.Min(1.4f, 0.55f + look.Glow) * look.Strength));
			}
			MindArt.Put(sb, body, t, R.HalfLeft + stage, left, light);
			MindArt.Put(sb, body, t, R.HalfRight + stage, right, light);
			if (stage >= R.HalfStages - 1 && look.Glow > 0.02f) {
				int frame = look.Clock / 6 % R.GrooveFrames;
				Color groove = MindArt.Added(look.Tint, look.Glow * look.Strength);
				MindArt.Put(sb, glow, g, R.GroovesLeft + frame, left, groove);
				MindArt.Put(sb, glow, g, R.GroovesRight + frame, right, groove);
			}
			if (look.Spill > 0.02f) {
				Color spill = MindArt.Added(look.Tint, look.Spill * look.Strength);
				MindArt.Put(sb, glow, g, R.SpillLeft, left, spill);
				MindArt.Put(sb, glow, g, R.SpillRight, right, spill);
			}
			MindArt.Put(sb, body, t, stage == 0 ? R.FrontSkin : R.FrontSteel, at, light);
			MindArt.Put(sb, body, t, R.Gauge + Math.Clamp(look.Gauge, 0, R.GaugeFrames - 1), left, light);
			eye.Draw(sb, at, light, strength: look.Strength);
		}

		/// <summary>A bad picture's colours part (0.88.0): his outline once more in red to one side and in cyan to the other, as light, before he himself is drawn over them.</summary>
		public static void DrawParting(SpriteBatch sb, Vector2 at, in MindLook look, float apart) {
			Texture2D body = MindArt.Body;
			short[] t = R.Body;
			int stage = Math.Clamp(look.Stage, 0, R.HalfStages - 1), front = stage == 0 ? R.FrontSkin : R.FrontSteel;
			apart = MindArt.Snap(apart);
			for (int side = -1; side <= 1; side += 2) {
				Color light = MindArt.Added(side < 0 ? new Color(255, 40, 60) : new Color(40, 220, 255), 0.85f * look.Strength);
				Vector2 p = at + new Vector2(side * apart, 0f);
				MindArt.Put(sb, body, t, R.Back, p, light);
				MindArt.Put(sb, body, t, R.HalfLeft + stage, p, light);
				MindArt.Put(sb, body, t, R.HalfRight + stage, p, light);
				MindArt.Put(sb, body, t, front, p, light);
			}
		}
	}
}

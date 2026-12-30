using System;
using Cogpunk.Content.HellDataCenter.Core;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;

namespace Cogpunk.Content.HellDataCenter.Tiles
{
	/// <summary>What stands and hangs in the Hellish Data Center (<see cref="StructureThing"/>; art/helldatacenter): only its builder sets one down, and there nothing takes it away again. Their lights quicken when the
	/// stone's beat passes them (<see cref="CorePulse"/>).</summary>
	public abstract class CenterThing : StructureThing
	{
		protected override bool Guarded(int i, int j) => CenterSystem.Guards(i, j);

		/// <summary>The part of its light that waits for the beat.</summary>
		protected virtual float Beat => 0f;

		protected override float Brightness(int i, int j) => 1f - Beat + Beat * CorePulse.At(i, j);

		protected static float Flicker(int i, int j, float speed = 9f) => 0.86f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * speed + i * 1.7f + j * 0.9f) * MathF.Sin(Main.GlobalTimeWrappedHourly * speed * 0.43f + i);
	}

	/// <summary>The servers: a cabinet; one open, its cables out; one that runs on a mind in a jar; one burnt out.</summary>
	public class ServerRackTile : CenterThing
	{
		public override int Columns => 3;
		public override int RowsTall => 7;
		protected override int Frames => 6;
		protected override int TicksPerFrame => 9;
		protected override Color MapColor => new(61, 66, 78);
		protected override float Beat => 0.30f;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			int kind = Kind(Main.tile[i, j], out int column, out int row);
			if (kind == 2 && row is >= 3 and <= 4) {
				(r, g, b) = (0.14f, 0.50f, 0.08f);
			}
			else if (kind != 3 && column == 1 && row is >= 1 and <= 5) {
				float k = 0.6f + 0.4f * CorePulse.At(i, j);
				(r, g, b) = (0.12f * k, 0.30f * k, 0.07f * k);
			}
		}
	}

	/// <summary>Tape machines: two reels that turn, or a drum and the strip it writes.</summary>
	public class TapeMainframeTile : CenterThing
	{
		public override int Columns => 5;
		public override int RowsTall => 6;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 5;
		protected override Color MapColor => new(138, 93, 34);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out _, out int row);
			if (row is 2 or 4) {
				(r, g, b) = (0.12f, 0.26f, 0.07f);
			}
		}
	}

	/// <summary>Consoles: green screens over two rows of ivory keys.</summary>
	public class CultConsoleTile : CenterThing
	{
		public override int Columns => 4;
		public override int RowsTall => 3;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 13;
		protected override Color MapColor => new(72, 204, 62);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY < 36) {
				(r, g, b) = (0.13f, 0.44f, 0.09f);
			}
		}
	}

	/// <summary>
	/// The logs: a lectern with a screen in every part of the place, seven of them, each with what one of the cult wrote there (<c>HellDataCenter.Log1</c> to <c>Log7</c>; its kind is which). A right click reads it: in
	/// the reader's own chat.
	/// </summary>
	public class LogTerminalTile : CenterThing
	{
		public const int Logs = 7;

		public override int Columns => 2;
		public override int RowsTall => 3;
		protected override int Frames => 3;
		protected override int TicksPerFrame => 20;
		protected override Color MapColor => new(178, 240, 0);

		/// <summary>They all look the same: the first one's picture.</summary>
		public override void SetDrawPositions(int i, int j, ref int width, ref int offsetY, ref int height, ref short tileFrameX, ref short tileFrameY) => tileFrameX %= 36;

		protected override int GlowShift(int i, int j) => -Main.tile[i, j].TileFrameX / 36 * 36;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 0) {
				(r, g, b) = (0.18f, 0.55f, 0.10f);
			}
		}

		public override bool HasSmartInteract(int i, int j, Terraria.GameContent.ObjectInteractions.SmartInteractScanSettings settings) => true;

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = -1;
			player.cursorItemIconText = Language.GetTextValue("Mods.Cogpunk.HellDataCenter.ReadLog");
		}

		public override bool RightClick(int i, int j) {
			int log = Math.Clamp(Kind(Main.tile[i, j], out _, out _), 0, Logs - 1) + 1;
			SoundEngine.PlaySound(SoundID.MenuTick);
			Main.NewText(Language.GetTextValue("Mods.Cogpunk.HellDataCenter.LogTitle", log, Logs), new Color(178, 240, 0));
			foreach (string line in Language.GetTextValue($"Mods.Cogpunk.HellDataCenter.Log{log}").Split('\n')) {
				Main.NewText(line, new Color(196, 246, 160));
			}
			return true;
		}
	}

	/// <summary>A beam engine that lifts lava through two glasses.</summary>
	public class HeatPumpTile : CenterThing
	{
		public override int Columns => 6;
		public override int RowsTall => 7;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 7;
		protected override Color MapColor => new(236, 113, 40);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (column < 3 && row is >= 3 and <= 5) {
				(r, g, b) = (0.72f, 0.30f, 0.07f);
			}
		}
	}

	/// <summary>Pylons: fel light jumps off the ball on top.</summary>
	public class PowerPylonTile : CenterThing
	{
		public override int Columns => 3;
		public override int RowsTall => 9;
		protected override int Frames => 6;
		protected override int TicksPerFrame => 5;
		protected override Color MapColor => new(223, 185, 78);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (row < 2 && column == 1) {
				float k = Flicker(i, j, 17f);
				(r, g, b) = (0.50f * k, 0.95f * k, 0.18f * k);
			}
		}
	}

	/// <summary>Great fans on the wall, the fire behind their blades.</summary>
	public class GreatFanTile : CenterThing
	{
		public override int Columns => 8;
		public override int RowsTall => 8;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 3;
		protected override Color MapColor => new(126, 30, 36);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (column is >= 2 and <= 5 && row is >= 2 and <= 5) {
				float k = Flicker(i, j, 22f);
				(r, g, b) = (0.60f * k, 0.22f * k, 0.06f * k);
			}
		}
	}

	/// <summary>Brass heads on a belt, their eyes lit under the arch.</summary>
	public class PartsConveyorTile : CenterThing
	{
		public override int Columns => 7;
		public override int RowsTall => 4;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 8;
		protected override Color MapColor => new(184, 138, 51);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (column == 3 && row == 0) {
				(r, g, b) = (0.16f, 0.48f, 0.10f);
			}
		}
	}

	/// <summary>The pods: an arm of brass, half of the body, all of it, and one that broke.</summary>
	public class AscensionPodTile : CenterThing
	{
		public override int Columns => 4;
		public override int RowsTall => 7;
		protected override int Frames => 6;
		protected override int TicksPerFrame => 11;
		protected override Color MapColor => new(62, 214, 2);
		protected override float Beat => 0.18f;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			int kind = Kind(Main.tile[i, j], out _, out int row);
			if (kind < 3 ? row is >= 1 and <= 5 : row == 6) {
				float k = kind < 3 ? 0.80f + 0.20f * CorePulse.At(i, j) : 0.4f;
				(r, g, b) = (0.15f * k, 0.58f * k, 0.09f * k);
			}
		}
	}

	/// <summary>The operating rigs: three arms at work on someone, and one between two.</summary>
	public class OperatingRigTile : CenterThing
	{
		public override int Columns => 8;
		public override int RowsTall => 6;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 9;
		protected override Color MapColor => new(183, 191, 202);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (row == 1 && column is 3 or 4) {
				(r, g, b) = (0.86f, 0.82f, 0.62f);
			}
		}
	}

	/// <summary>Shelves of minds in jars.</summary>
	public class MindShelfTile : CenterThing
	{
		public override int Columns => 5;
		public override int RowsTall => 5;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 16;
		protected override Color MapColor => new(212, 147, 172);
		protected override float Beat => 0.35f;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (row is 1 or 3 && column is >= 1 and <= 3) {
				float k = 0.6f + 0.4f * CorePulse.At(i, j);
				(r, g, b) = (0.14f * k, 0.48f * k, 0.08f * k);
			}
		}
	}

	/// <summary>The first of them to ascend, in brass.</summary>
	public class AscendedIdolTile : CenterThing
	{
		public override int Columns => 6;
		public override int RowsTall => 9;
		protected override Color MapColor => new(246, 231, 161);
		protected override float Beat => 0.45f;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (row is 2 or 3 && column is 0 or 5 || row == 4 && column is 2 or 3) {
				float k = 0.55f + 0.45f * CorePulse.At(i, j);
				(r, g, b) = (0.32f * k, 0.66f * k, 0.16f * k);
			}
		}
	}

	/// <summary>The organ of steam pipes they sang to the stone with.</summary>
	public class SteamOrganTile : CenterThing
	{
		public override int Columns => 14;
		public override int RowsTall => 14;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 14;
		protected override Color MapColor => new(205, 163, 63);
		protected override float Beat => 0.25f;

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Kind(Main.tile[i, j], out int column, out int row);
			if (row == 7 || row == 1 && column is 6 or 7) {
				float k = 0.65f + 0.35f * CorePulse.At(i, j);
				(r, g, b) = (0.22f * k, 0.56f * k, 0.10f * k);
			}
			else if (row is >= 11 and <= 12 && column is 1 or 2 or 11 or 12) {
				float k = Flicker(i, j);
				(r, g, b) = (0.62f * k, 0.25f * k, 0.07f * k);
			}
		}
	}

	/// <summary>The cult's banners: the sigil on red, a verse in cogs on black.</summary>
	public class CultBannerTile : CenterThing
	{
		public override int Columns => 2;
		public override int RowsTall => 7;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 17;
		protected override Color MapColor => new(168, 44, 42);
	}

	/// <summary>Candles that burn green.</summary>
	public class CandleStandTile : CenterThing
	{
		public override int Columns => 2;
		public override int RowsTall => 3;
		protected override int Frames => 4;
		protected override int TicksPerFrame => 7;
		protected override Color MapColor => new(178, 240, 0);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 0) {
				float k = Flicker(i, j);
				(r, g, b) = (0.44f * k, 0.88f * k, 0.18f * k);
			}
		}
	}

	/// <summary>A bench of the choir's.</summary>
	public class CultPewTile : CenterThing
	{
		public override int Columns => 4;
		public override int RowsTall => 2;
		protected override Color MapColor => new(110, 60, 30);
	}

	/// <summary>Cages over the lava: one empty, one not.</summary>
	public class HangingCageTile : CenterThing
	{
		public override int Columns => 3;
		public override int RowsTall => 6;
		protected override Color MapColor => new(124, 84, 90);
	}

	/// <summary>A crate with a cog on it, a drum of cable, a barrel that leaks, spare limbs.</summary>
	public class HellCrateTile : CenterThing
	{
		public override int Columns => 2;
		public override int RowsTall => 2;
		protected override Color MapColor => new(146, 86, 42);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Kind(Main.tile[i, j], out _, out int row) == 2 && row == 1) {
				(r, g, b) = (0.09f, 0.32f, 0.05f);
			}
		}
	}

	/// <summary>Their signs: intake, ascension, silence, fire. Pointed at, one says it in words.</summary>
	public class HellSignTile : CenterThing
	{
		public override int Columns => 3;
		public override int RowsTall => 2;
		protected override Color MapColor => new(223, 185, 78);

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = -1;
			player.cursorItemIconText = Language.GetTextValue($"Mods.Cogpunk.HellDataCenter.Sign{Kind(Main.tile[i, j], out _, out _) + 1}");
		}
	}

	/// <summary>A lantern with fel fire in it, hanging.</summary>
	public class FelLanternTile : CenterThing
	{
		public override int Columns => 1;
		public override int RowsTall => 2;
		protected override Color MapColor => new(118, 228, 0);

		/// <summary>Under a catwalk, up against its thin grating.</summary>
		protected override int Lift(int i, int j) => TileSafety.TryGetTile(i, j - 1 - Main.tile[i, j].TileFrameY / 18, out Tile above) && above.HasTile && TileID.Sets.Platforms[above.TileType] ? 8 : 0;

		protected override float Brightness(int i, int j) => Flicker(i, j, 5f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 0) {
				float k = Flicker(i, j, 5f);
				(r, g, b) = (0.52f * k, 0.98f * k, 0.34f * k);
			}
		}
	}

	/// <summary>An ember behind bars, hanging. A few of them have nearly gone out.</summary>
	public class EmberLampTile : CenterThing
	{
		public override int Columns => 1;
		public override int RowsTall => 2;
		protected override Color MapColor => new(255, 199, 90);

		protected override int Lift(int i, int j) => TileSafety.TryGetTile(i, j - 1 - Main.tile[i, j].TileFrameY / 18, out Tile above) && above.HasTile && TileID.Sets.Platforms[above.TileType] ? 8 : 0;

		protected override float Brightness(int i, int j) => (i * 7 + j * 13) % 6 == 0 ? 0.45f + 0.35f * MathF.Max(0f, MathF.Sin(Main.GlobalTimeWrappedHourly * 2.1f + i)) : Flicker(i, j, 6f);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameY == 0) {
				float k = Brightness(i, j);
				(r, g, b) = (1.02f * k, 0.60f * k, 0.28f * k);
			}
		}
	}

	/// <summary>Chains (0 and 1, 2 its hook) and cables (3 and 4; 5 and 6 their live ends), a tile a piece.</summary>
	public class HellStrandTile : CenterThing
	{
		public override int Columns => 1;
		public override int RowsTall => 1;
		protected override Color MapColor => new(79, 85, 98);

		protected override float Brightness(int i, int j) => 0.35f + 0.65f * CorePulse.At(i, j);

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (Main.tile[i, j].TileFrameX >= 90) {
				float k = Brightness(i, j);
				(r, g, b) = (0.10f * k, 0.34f * k, 0.05f * k);
			}
		}
	}
}

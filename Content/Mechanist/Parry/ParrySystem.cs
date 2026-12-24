using Cogpunk.Content.Bosses.Mechactus.Form;
using Terraria;
using Terraria.GameInput;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Parry
{
	/// <summary>The parry's numbers (docs/balance/research.csv).</summary>
	public static class ParryNumbers
	{
		/// <summary>User, 2026-12-24: "a 0.33 seconds parry window". Also vanilla's shield parry (Brand of the Inferno, decompiled
		/// <c>Player.ItemCheck_ManageRightClickFeatures_ShieldRaise</c>: 20 ticks).</summary>
		public const int WindowTicks = 20;
		/// <summary>User: "30 seconds cooldown", counted from the press.</summary>
		public const int CooldownTicks = 30 * 60;
		/// <summary>User: "a 0.5s invencibility right after a sucessfull parry", in the player's own time (a slow motion stretches it as it
		/// stretches everything else in it).</summary>
		public const int WardTicks = 30;
		/// <summary>User: "very brief slow motion": real ticks, the eases included (<see cref="Core.Systems.SlowMotion"/>).</summary>
		public const int SlowMotionTicks = 24;
		/// <summary>The node's lasting bonus, kept from the steam dash it replaced.</summary>
		public const int NodeSteam = 5;
	}

	/// <summary>
	/// The parry's key (default F) and its press. A press is noted right after the input is read, every frame, and kept <see
	/// cref="BufferFrames"/> frames: a slow motion skips most of the player's updates, and <c>ProcessTriggers</c> with them, so a
	/// key read only there would miss four presses out of five in one.
	/// </summary>
	public sealed class ParrySystem : ModSystem
	{
		public const int BufferFrames = 8;

		public static ModKeybind Key { get; private set; }

		private static string keyName;                       // ModKeybind builds its full name anew each time it is asked
		private static int pressed;

		public override void Load() {
			Key = KeybindLoader.RegisterKeybind(Mod, "Parry", "F");
			keyName = Mod.Name + "/Parry";
			pressed = 0;
		}

		public override void Unload() {
			Key = null;
			keyName = null;
			pressed = 0;
		}

		public override void PostUpdateInput() {
			if (Main.dedServ || keyName == null) {
				return;
			}
			if (pressed > 0) {
				pressed--;
			}
			// the same states vanilla reads no key in (decompiled Player.Update)
			if (Main.gameMenu || !Main.hasFocus || Main.drawingPlayerChat || Main.editSign || Main.editChest || Main.blockInput) {
				pressed = 0;
				return;
			}
			if (PlayerInput.Triggers.JustPressed.KeyStatus.TryGetValue(keyName, out bool down) && down) {
				pressed = BufferFrames;
			}
		}

		/// <summary>The key was pressed; asking uses the press up.</summary>
		internal static bool TakePress() {
			if (pressed <= 0) {
				return false;
			}
			pressed = 0;
			return true;
		}

		/// <summary>The node's line about its key (clients).</summary>
		internal static string KeyHint() {
			string key = MechactusFormSystem.BoundKey(Key);
			return key == null ? Language.GetTextValue("Mods.Cogpunk.Parry.KeyUnbound") : Language.GetTextValue("Mods.Cogpunk.Parry.Key", key);
		}
	}
}

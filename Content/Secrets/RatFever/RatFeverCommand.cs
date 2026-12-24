using Cogpunk.Content.Secrets.RatFever.Boss;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatFever
{
	/// <summary>
	/// <c>/ratfever start | stop | king | win | status</c>: a testing tool for the Rat Fever, whose natural start is a nightfall roll.
	/// Singleplayer, or the dedicated server's console, as <c>/mecharmy</c>. <c>start</c> ignores its gates (and turns the day to dusk);
	/// <c>king</c> counts every kill as in, so the king comes; <c>win</c> finishes it as if he had just died.
	/// </summary>
	public sealed class RatFeverCommand : ModCommand
	{
		public override CommandType Type => CommandType.World | CommandType.Console;

		public override string Command => "ratfever";

		public override string Usage => "/ratfever start | stop | king | win | status";

		public override string Description => Text("Description");

		private static string Text(string key, params object[] args) => Language.GetTextValue("Mods.Cogpunk.Events.RatFeverCommand." + key, args);

		public override void Action(CommandCaller caller, string input, string[] args) {
			if (Main.netMode == NetmodeID.Server && caller.CommandType != CommandType.Console) {
				caller.Reply(Text("ConsoleOnly"), Color.OrangeRed);
				return;
			}
			RatFeverInvasion fever = ModContent.GetInstance<RatFeverInvasion>();
			string verb = args.Length > 0 ? args[0].ToLowerInvariant() : "status";
			if (verb == "start") {
				if (Main.dayTime) {
					Main.dayTime = false;
					Main.time = 0.0;
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.WorldData);
					}
				}
				caller.Reply(fever.TryStart(force: true) ? Text("Started") : Text("CantStart"), Color.LightGreen);
				return;
			}
			if (!fever.Active) {
				caller.Reply(Text("NotRunning"), Color.OrangeRed);
				return;
			}
			switch (verb) {
				case "stop":
					fever.End(won: false);
					caller.Reply(Text("Stopped"), Color.LightGreen);
					break;
				case "king":
					fever.Credit(fever.Size);
					caller.Reply(Text("King"), Color.LightGreen);
					break;
				case "win":
					fever.End(won: true);
					caller.Reply(Text("Won"), Color.LightGreen);
					break;
				default:
					caller.Reply(Text("Status", fever.Size, fever.SizeStart, (int)(fever.Progress * 100f)), Color.LightGreen);
					break;
			}
		}
	}
}

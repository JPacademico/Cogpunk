using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's probes (0.89.0, user: "make so he summons 2 probes every 10% health lost and he also start the fight with 2 probes"): when they come, whom each of them is after, and whose turn it
	/// is to shoot. All of it the server's; what a probe does with it: <see cref="MindProbe"/>.
	/// <para><b>When</b>: two as he roars, two more for every tenth of his life (<see cref="ProbesDue"/>: twenty at the very most, all killed or not). Those he owes while he is changing his skin, upside down, in the
	/// dark or busy with somebody in his tentacles come right after it. With a duplicate one of a pair comes out of either: they are not to say which of the two is he.</para>
	/// <para><b>Whose turn</b>: every player has one clock for all the probes over them, so twenty of them don't shoot twenty times as much as one: a shot every second and three quarters or so, a little more often the
	/// more there are (never two a second), and less often while two of him attack.</para>
	/// </summary>
	public partial class LethalLearningMechanism
	{
		public const int Probes = 2, ProbeSteps = 10, ProbesFrom = IntroRoar + 6;
		private const int BetweenProbes = 9;

		private int probesOut, untilProbe;
		private readonly short[] untilShot = new short[Main.maxPlayers];
		private readonly byte[] over = new byte[Main.maxPlayers];                // how many are after each

		/// <summary>How many have to have come once he has that much of his life left (1: all of it).</summary>
		public static int ProbesDue(float life) => Probes * (1 + Math.Clamp((int)MathF.Floor((1f - life) * ProbeSteps + 0.0005f), 0, ProbeSteps - 1));

		/// <summary>Server: may any of them shoot now? Not before the fight, nor while everybody hangs upside down or sits in the dark, nor while he (or it) changes.</summary>
		internal static bool ProbesMayFire => MindSystem.TryGet(out LethalLearningMechanism mind) && mind.Fighting && mind.CurrentPhase is not (Phase.Invert or Phase.Blackout);

		/// <summary>Server, once a tick, from him alone.</summary>
		private void RunProbes() {
			untilProbe--;
			if (untilProbe <= 0 && ProbesMayCome && probesOut < ProbesDue(NPC.life / (float)Math.Max(1, NPC.lifeMax))) {
				untilProbe = SendProbe(probesOut % 2 == 0 ? -1 : 1) ? BetweenProbes : 30;
			}
			int n = Gather(), all = 0;
			Array.Clear(over);
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.ModNPC is MindProbe) {
					all++;
					if (npc.target is >= 0 and < Main.maxPlayers) {
						over[npc.target]++;
					}
				}
			}
			if (all == 0 || n == 0) {
				return;
			}
			if (Main.GameUpdateCount % 20 == 0) {
				ShareOut(n);
			}
			if (!ProbesMayFire) {
				for (int k = 0; k < n; k++) {
					untilShot[fighters[k]] = Math.Max(untilShot[fighters[k]], (short)40);           // a moment to look round afterwards
				}
				return;
			}
			for (int k = 0; k < n; k++) {
				int who = fighters[k];
				if (untilShot[who] > 0) {
					untilShot[who]--;
				}
				if (untilShot[who] > 0 || over[who] == 0 || GrabAttack.Holds(Main.player[who])) {
					continue;
				}
				untilShot[who] = PickProbe(who) is MindProbe probe && Aims(probe) ? (short)(Math.Max(54, (Last ? 96 : Second ? 106 : 118) - 4 * over[who]) + (AreTwo ? 18 : 0) + Main.rand.Next(-8, 9)) : (short)10;
			}

			static bool Aims(MindProbe probe) {
				probe.TakeAim();
				return true;
			}
		}

		/// <summary>He is there, whole, and has his hands free.</summary>
		private bool ProbesMayCome => CurrentPhase == Phase.Intro ? Timer >= ProbesFrom : Fighting && CurrentPhase is not (Phase.Invert or Phase.Blackout) && !Grabbing && Presence >= 1f;

		/// <summary>Server: one more, out of his left or his right side; of the two of them, the second of a pair out of the other one.</summary>
		private bool SendProbe(int way) {
			LethalLearningMechanism from = way > 0 && Other() is { Fighting: true, Grabbing: false } other && other.Presence >= 1f ? other : this;
			Player at = Least();
			if (at == null) {
				return false;
			}
			Vector2 out_ = new(way * 9.5f, -5.5f), place = from.NPC.Center + new Vector2(way * 88f, -52f);
			if (!SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), (int)place.X, (int)place.Y + 16, ModContent.NPCType<MindProbe>(), out NPC probe, ai2: way < 0 ? MathF.PI * 0.8f : MathF.PI * 0.2f, target: at.whoAmI)) {
				return false;
			}
			probe.velocity = out_;
			probe.netUpdate = true;
			probesOut++;
			return true;
		}

		/// <summary>Server: of those who fight him the one with the fewest probes over them (<see cref="over"/> as of the last tick).</summary>
		private Player Least() {
			int n = Gather(), best = -1;
			for (int k = 0; k < n; k++) {
				if (best < 0 || over[fighters[k]] < over[best]) {
					best = fighters[k];
				}
			}
			if (best < 0) {
				return null;
			}
			over[best]++;
			return Main.player[best];
		}

		/// <summary>Server: nobody has two more of them than somebody else, and nobody who is gone has any: one changes over at a time.</summary>
		private void ShareOut(int n) {
			int least = fighters[0];
			for (int k = 1; k < n; k++) {
				if (over[fighters[k]] < over[least]) {
					least = fighters[k];
				}
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.ModNPC is not MindProbe probe || probe.Now != MindProbe.Doing.Floats || npc.target == least) {
					continue;
				}
				bool gone = npc.target is < 0 or >= Main.maxPlayers || Array.IndexOf(fighters, (byte)npc.target, 0, n) < 0;
				if (gone || over[npc.target] > over[least] + 1) {
					npc.target = least;
					npc.netUpdate = true;
					return;
				}
			}
		}

		/// <summary>Server: any of those over <paramref name="who"/> that are free and see them.</summary>
		private static MindProbe PickProbe(int who) {
			MindProbe pick = null;
			int seen = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.target == who && npc.ModNPC is MindProbe { Free: true } probe && probe.Sees(Main.player[who]) && Main.rand.NextBool(++seen)) {
					pick = probe;
				}
			}
			return pick;
		}
	}
}

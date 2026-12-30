using System;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// What the Lethal Learning Mechanism does next (0.88.0, user: "ensure that the Lethal Learning Mechanism boss is not looping the same attacks or looping the same pattern, to guarantee the players have
	/// an propper dinamic fight"). No list and no bag: every attack has a weight, worked out anew each time (<see cref="Weigh"/>), and the dice decide:
	/// <list type="bullet">
	/// <item>never the last one again; the one before it a third as likely (so two of them don't take turns); the longer one has not been seen, the likelier it gets;</item>
	/// <item>what suits the moment: tentacles need somebody near, the net likes a crowd;</item>
	/// <item>never what the duplicate is doing, nor the other way round; and never both of them something that fills the screen (0.89.0, <see cref="Fills"/>, <see cref="MindFair"/>): they take turns at that, and
	/// while one is at it the other aims at somebody;</item>
	/// <item>most attacks have more than one way of doing them, and not the same twice running (<see cref="PickKind"/>);</item>
	/// <item>a trick attack (Invert, Blackout: "less common than normal atttacks") only after a few others, likelier with each one more, and mostly the other of the two.</item>
	/// </list>
	/// <para>Between two attacks he rests as long as the dice say, now and then not at all. His idle tricks (<see cref="Trick"/>) run on a clock of their own.</para>
	/// </summary>
	public partial class LethalLearningMechanism
	{
		private static readonly Phase[] Normal = { Phase.Sentence, Phase.Grab, Phase.Net, Phase.Beam };

		// the server's own memory
		internal int rest;
		private int attacksDone, sinceSpecial;
		private Phase lastAttack, attackBefore, lastSpecial;
		private readonly int[] seenAt = new int[16];                       // which of his attacks was the last of its kind
		private readonly byte[] lastKind = new byte[16];

		internal void ForgetChoices() {
			attacksDone = sinceSpecial = filled = 0;
			lastAttack = attackBefore = lastSpecial = Phase.Hover;
			Array.Clear(seenAt);
			Array.Fill(lastKind, byte.MaxValue);
			untilTrick = 240;
			untilTrade = 200;
			lastTrick = Trick.None;
			rest = 40;
		}

		internal void RollRest() {
			float straightOn = Last ? 0.34f : Second ? 0.24f : 0.16f;             // no rest at all: the next one at once
			rest = Main.rand.NextFloat() < straightOn ? 5 : Last ? Main.rand.Next(12, 37) : Second ? Main.rand.Next(22, 51) : Main.rand.Next(34, 65);
			if (AreTwo) {
				rest += Main.rand.Next(6, 21);                                 // the other one goes on meanwhile
			}
		}

		/// <summary>What the other of the two is doing now (Hover: nothing, or there is no other).</summary>
		internal virtual Phase Others() => MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) ? copy.CurrentPhase : Phase.Hover;

		/// <summary>He is at something that is everywhere at once: the words, the net, the beam that follows or goes round. (What he aims at somebody, his tentacles and his short shots, is not.)</summary>
		internal bool Fills => CurrentPhase is Phase.Sentence or Phase.Net || CurrentPhase == Phase.Beam && kind != Snipe;

		private int filled;                                              // how many of those since there are two of him

		/// <summary>Server: may he fill the screen now? Alone he may. Of two only one does, and not again before the other has had its turn.</summary>
		private bool MayFill => Other() is not { Fighting: true, Idles: false } other || !other.Fills && filled <= other.filled;

		/// <summary>There are two of him, and both attack.</summary>
		private bool AreTwo => !Idles && Other() is { Fighting: true, Idles: false };

		/// <summary>He doesn't attack at all (the duplicate of somebody alone).</summary>
		internal virtual bool Idles => false;

		/// <summary>May he do a trick attack at all?</summary>
		internal virtual bool HasSpecials => true;

		/// <summary>Server: how likely an attack is now, beside the others.</summary>
		private float Weigh(Phase phase) {
			if (phase == lastAttack || phase is Phase.Sentence or Phase.Net && !MayFill) {
				return 0f;
			}
			if (phase == Others() && !(phase == Phase.Beam && Other() is { Fills: true })) {
				return 0f;                                             // (short shots beside a beam that follows or goes round are something else)
			}
			float weight = phase == attackBefore ? 0.33f : 1f + 0.30f * Math.Clamp(attacksDone - seenAt[(int)phase] - 2, 0, 6);
			switch (phase) {
				case Phase.Grab: {
					int near = Near(GrabRange * 1.15f);
					weight *= near == 0 ? 0.45f : 0.85f + 0.15f * Math.Min(near, 4);        // nobody near: he has to go to them first
					break;
				}
				case Phase.Net:
					weight *= Gather() > 1 ? 1.2f : 1f;
					break;
			}
			return weight;
		}

		/// <summary>Server: how many of those who fight him are within <paramref name="range"/>.</summary>
		private int Near(float range) {
			int n = Gather(), near = 0;
			for (int k = 0; k < n; k++) {
				if (Vector2.DistanceSquared(Main.player[fighters[k]].Center, NPC.Center) < range * range) {
					near++;
				}
			}
			return near;
		}

		private Phase Choose() {
			int least = Second ? 2 : 3;
			if (HasSpecials && sinceSpecial >= least && Others() != Phase.Grab && Main.rand.NextFloat() < 0.23f * (sinceSpecial - least + 1)) {
				Phase other = lastSpecial == Phase.Invert ? Phase.Blackout : Phase.Invert;
				return lastSpecial == Phase.Hover ? Main.rand.NextBool() ? Phase.Invert : Phase.Blackout : Main.rand.NextFloat() < 0.75f ? other : lastSpecial;
			}
			float all = 0f;
			foreach (Phase phase in Normal) {
				all += Weigh(phase);
			}
			if (!(all > 0f)) {
				return !MayFill ? Phase.Hover : lastAttack == Phase.Sentence ? Phase.Net : Phase.Sentence;        // Hover: nothing suits this moment
			}
			float roll = Main.rand.NextFloat() * all;
			foreach (Phase phase in Normal) {
				roll -= Weigh(phase);
				if (roll < 0f) {
					return phase;
				}
			}
			return !MayFill ? Phase.Hover : Normal[^1] == lastAttack ? Normal[0] : Normal[^1];
		}

		/// <summary>Server: one of <paramref name="ways"/> ways of doing this attack, not the one it was done last.</summary>
		private byte PickKind(Phase phase, int ways) {
			int was = lastKind[(int)phase], pick = Main.rand.Next(ways);
			if (pick == was && ways > 1) {
				pick = (pick + 1 + Main.rand.Next(ways - 1)) % ways;
			}
			return lastKind[(int)phase] = (byte)pick;
		}

		internal void StartNext() {
			if (!IsAuthority) {
				return;
			}
			Phase next = Choose();
			if (next == Phase.Hover) {
				rest = (int)Timer + Main.rand.Next(8, 20);
				return;
			}
			attacksDone++;
			seenAt[(int)next] = attacksDone;
			if (next is Phase.Invert or Phase.Blackout) {
				sinceSpecial = 0;
				lastSpecial = next;
			}
			else {
				sinceSpecial++;
			}
			attackBefore = lastAttack;
			lastAttack = next;
			if (Main.rand.NextBool(3)) {
				side = (sbyte)-side;                                          // now and then he goes round to the other side while he is at it
			}
			bool may = MayFill;
			Begin(next);
			Prepare(next, may);
			if (Fills) {
				filled++;
			}
		}

		/// <summary>Server: what has to be settled before an attack's first tick.</summary>
		private void Prepare(Phase phase, bool mayFill = true) {
			switch (phase) {
				case Phase.Beam:
					PrepareBeam(mayFill);
					break;
				case Phase.Grab:
					PrepareGrab();
					break;
				case Phase.Invert:
					MindSystem.StandBy();
					break;
				case Phase.Blackout:
					kind = MindSystem.HuntTogether() ? Together : (byte)0;
					break;
			}
		}
	}
}

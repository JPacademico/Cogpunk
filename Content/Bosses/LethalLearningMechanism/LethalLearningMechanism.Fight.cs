using System;
using System.IO;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's fight: how he floats, his four attacks, his change of skin and his second self, his coming and going. His tricks: .Tricks.cs; which comes when: .Choices.cs.
	/// Every attack is timed by the synced <c>Timer</c> alone; its shots are few and big (a line of words, a net or a gate is one projectile, whatever it is made of).
	/// </summary>
	public partial class LethalLearningMechanism
	{
		// the intro: he comes in as a picture does on a bad screen, wakes, looks round, finds somebody
		public const float IntroHeight = 292f;
		public const int IntroWake = 62, IntroLook = 96, IntroFound = 132, IntroRoar = 148, IntroTicks = 196;

		// the change of skin, and what comes out of it
		public const int TearCrack = 22, TearMore = 44, TearMost = 62, TearBurst = 78, TearTicks = 118;
		public const int SplitApart = 26, SplitFirst = 48, SplitEvery = 13, Shuffles = 5, SplitTicks = SplitFirst + Shuffles * SplitEvery + 26;

		// his end
		public const int DeathPanic = 78, DeathBlue = 156, DeathOut = 184, DeathBlast = 206, DeathTicks = 270;
		public const int LeaveTicks = 84;

		/// <summary>He isn't there any more: blown to bits, or gone.</summary>
		public virtual bool Vanished => CurrentPhase == Phase.Dying && Timer >= DeathBlast || CurrentPhase == Phase.Leaving && Timer >= LeaveTicks - 6;

		// --- the float ---

		/// <summary>Every side: the floaty bosses' hover (<see cref="BossNPC"/>): beside and above his target, swaying; close in to somebody who fights hand to hand. <paramref name="pace"/> 1 at rest.</summary>
		internal void Float(float pace) {
			Player target = CurrentTarget;
			if (target == null) {
				NPC.velocity *= 0.93f;
				return;
			}
			TickDrift();
			TickMeleeBlend(MeleeFocus.Of(target));
			Vector2 focus = FloatFocus(target);
			float off = NPC.Center.X - focus.X;
			if (side != sideWas) {                                           // another side (his own idea, or a word from the server): he flies there, over them
				(sideWas, arrived) = (side, false);
			}
			if (off * side > 40f) {
				arrived = true;
			}
			else if (arrived && off * side < -90f && KeepsSide) {               // they have gone past him: he takes the side he is on now
				side = sideWas = (sbyte)-side;
			}
			Vector2 near = new(focus.X + side * (target.width * 0.5f + MeleeGap + HitboxWidth * 0.5f + DriftSway * MeleeSwayX), focus.Y + target.height * 0.5f - MeleeLift - HitboxHeight * 0.5f + DriftBob * MeleeBobY);
			Vector2 far = focus + new Vector2(side * HoverX + DriftSway * SwayX, -HoverY + DriftBob * BobY);
			Vector2 place = Vector2.Lerp(far, near, MeleeAmount);
			if (IsCopy && Other() is LethalLearningMechanism other) {            // two of him are never in one place: the duplicate gives way, above him upwards
				Vector2 between = place - other.NPC.Center;
				float room = between.Length();
				if (room < KeepApart) {
					Vector2 away = room > 8f ? between / room : Vector2.UnitX;
					away = (away + new Vector2(0f, NPC.Center.Y < other.NPC.Center.Y ? -0.6f : 0.6f)).SafeNormalize(Vector2.UnitX);
					place += away * (KeepApart - room);
				}
			}
			FloatSteer(place, HoverSpeed * pace, HoverApproach, HoverAccel);
		}

		private sbyte sideWas;
		private bool arrived;                                                   // he has been on that side since he took it

		public const float KeepApart = 340f;

		/// <summary>His other self isn't there: neither of the two turns up on top of the other.</summary>
		private bool ClearOfOther(Vector2 at) => Other() is not LethalLearningMechanism other || Vector2.DistanceSquared(other.NPC.Center, at) >= KeepApart * KeepApart;

		/// <summary>The other of the two, if there are two.</summary>
		internal virtual LethalLearningMechanism Other() => MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) ? copy : null;

		/// <summary>Which side he floats on is his to say (the duplicate of somebody alone takes the other one).</summary>
		internal virtual bool KeepsSide => true;

		internal void Settle(float keep = 0.9f) => NPC.velocity *= keep;

		// --- coming, waiting, going ---

		private void RunIntro() {
			NPC.velocity = new Vector2(0f, Timer < IntroWake ? 0.5f : 0f);
			if (IsAuthority && Timer >= IntroTicks) {
				EndAttack();
				rest = 40;
			}
		}

		internal virtual void RunHover() {
			Float(1f);
			if (!IsAuthority) {
				return;
			}
			Player target = CurrentTarget;
			if (target == null || !CanTarget(target)) {
				if (++noTarget >= NoTargetTicks) {
					ChangeState((int)Phase.Leaving);
				}
				return;
			}
			noTarget = 0;
			if (Main.IsItDay()) {                                             // the mechanical bosses go at dawn
				ChangeState((int)Phase.Leaving);
				return;
			}
			if (Second && NPC.life <= NPC.lifeMax * LastAt) {
				SetFlag(FlagLast);
			}
			if (trick is Trick.Blink or Trick.Trade) {
				return;                                                       // first he is somewhere again
			}
			if (!Second && NPC.life <= NPC.lifeMax * SecondAt) {
				if (trick == Trick.None) {
					Begin(Phase.Tear);
				}
				return;
			}
			if (Timer >= rest) {
				StartNext();
			}
		}

		internal virtual void RunLeaving() {
			NPC.velocity = new Vector2(NPC.velocity.X * 0.94f, NPC.velocity.Y * 0.94f - 0.10f);
			if (IsAuthority && Timer >= LeaveTicks) {
				Vanish();
			}
		}

		/// <summary>Server: gone, and nothing left of him.</summary>
		internal void Vanish() {
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		private void RunTear() {
			Settle(0.88f);
			if (!IsAuthority) {
				return;
			}
			if (Timer <= 1f) {
				CallOff();
			}
			if (Timer >= TearBurst && !Second) {
				SetFlag(FlagSecond);
			}
			if (Timer >= TearTicks) {
				Begin(Phase.Split);
				spot -= new Vector2(0f, HoverY);
				dash = NPC.Center;                                            // from where they part
				MindSystem.CallCopy(this);
			}
		}

		protected override void OnDeathStarted() {
			CallOff();
			Array.Fill(pair, Nobody);
			trick = Trick.None;
			LetEverybodyGo();
			NPC.netUpdate = true;
		}

		internal virtual void RunDying() {
			UpdateDeath();
			Settle(0.9f);
			if (Timer > DeathPanic && Timer < DeathBlast) {
				NPC.velocity.Y += 0.05f;                                      // he sinks as the power goes
			}
		}

		// --- one becomes two ---

		/// <summary>
		/// His duplicate comes (user, 0.88.0: "on his second phase (half health) he summons a duplicate"): two pictures of him slide apart, and then, as somebody who shuffles cups, they change places too
		/// fast to follow. Who is where at every step follows from <see cref="seed"/> alone, on every side; he moves them both.
		/// </summary>
		internal virtual void RunSplit() {
			int t = (int)Timer;
			NPC.velocity = Vector2.Zero;
			if (t > 1 && MathSafety.IsFinite(spot)) {
				int step = t < SplitFirst ? 0 : Math.Min(Shuffles, (t - SplitFirst) / SplitEvery + 1);
				float apart = MathHelper.Clamp((t - 6f) / (SplitApart - 6f), 0f, 1f);
				apart = 1f - (1f - apart) * (1f - apart) * (1f - apart);
				Vector2 mine = Station(step, 0), its = Station(step, 1);
				if (step == 0) {
					(mine, its) = (Vector2.Lerp(dash, mine, apart), Vector2.Lerp(dash, its, apart));
				}
				NPC.Center = mine;
				side = (sbyte)(mine.X >= spot.X ? 1 : -1);
				if (MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy)) {
					copy.NPC.Center = its;
					copy.NPC.velocity = Vector2.Zero;
					copy.side = (sbyte)-side;
				}
			}
			if (IsAuthority && t >= SplitTicks) {
				MindSystem.ReleaseCopy();
				EndAttack();
			}
		}

		/// <summary>Where he (0) or his duplicate (1) is after <paramref name="step"/> shuffles: three places round their player, never both at one, and at least one of them has moved.</summary>
		private Vector2 Station(int step, int who) {
			int a = 0, b = 1;                                                   // to the right and to the left at first
			for (int k = 1; k <= step; k++) {
				int roll = (int)(MindArt.Hash(k, seed & 0xFFFF) * 4f);
				(a, b) = roll switch { 0 => (b, a), 1 => (3 - a - b, a), 2 => (b, 3 - a - b), _ => (3 - a - b, b) };
			}
			return spot + ((who == 0 ? a : b) switch { 0 => new Vector2(HoverX + 40f, 10f), 1 => new Vector2(-HoverX - 40f, 10f), _ => new Vector2(0f, -150f) });
		}

		/// <summary>They break up and are whole again at every change of places.</summary>
		internal float SplitPresence {
			get {
				int t = (int)Timer - SplitFirst;
				if (t < -4 || t >= Shuffles * SplitEvery - 4) {
					return 1f;
				}
				int u = (t + 4) % SplitEvery;
				return u < 4 ? 1f - (u + 1) / 4f : Math.Min(1f, (u - 3) / 4f);
			}
		}

		// --- 1: the words ---

		public const int SentenceLead = 14, SentenceTail = 54;
		public const float SentenceHeight = 19f * 16f, SentenceAside = 27f * 16f;
		private int SentenceRows => Last ? 5 : Second ? 4 : 3;
		private int SentenceEvery => (Last ? 50 : Second ? 60 : 72) + 12 * ease;
		private int lastWay = -1, lastText = -1;

		private void RunSentence() {
			Float(0.75f);
			if (!IsAuthority) {
				return;
			}
			int t = (int)Timer - SentenceLead;
			if (t >= 0 && t % SentenceEvery == 0 && t / SentenceEvery < SentenceRows) {
				WriteRow();
			}
			if (t >= SentenceEvery * (SentenceRows - 1) + TypedSentence.LongestWriting + SentenceTail) {
				EndAttack();
			}
		}

		/// <summary>Is there air under them for as far as a line of words comes up from?</summary>
		private static bool Flies(Player player) {
			for (int k = 1; k <= 9; k++) {
				if (Collision.SolidCollision(player.position + new Vector2(0f, k * 16f), player.width, player.height)) {
					return false;
				}
			}
			return true;
		}

		private void WriteRow() {
			Player at = Next();
			if (at == null) {
				return;
			}
			// from above, as wide as the screen; from below at somebody who flies; now and then from a side, where the words stand under each other
			bool flies = Flies(at);
			Span<float> odds = stackalloc float[4];
			odds[TypedSentence.FromAbove] = flies ? 0.8f : 1.5f;
			odds[TypedSentence.FromBelow] = flies ? 1.5f : 0f;
			odds[TypedSentence.FromLeft] = odds[TypedSentence.FromRight] = 0.4f;
			if (lastWay >= 0) {
				odds[lastWay] *= 0.25f;
			}
			float roll = Main.rand.NextFloat() * (odds[0] + odds[1] + odds[2] + odds[3]);
			int way = 0;
			while (way < 3 && (roll -= odds[way]) >= 0f) {
				way++;
			}
			lastWay = way;
			Vector2 middle = at.Center + at.velocity * new Vector2(12f, 6f) + way switch {
				TypedSentence.FromAbove => new Vector2(Main.rand.NextFloat(-70f, 70f), -SentenceHeight),
				TypedSentence.FromBelow => new Vector2(Main.rand.NextFloat(-70f, 70f), SentenceHeight),
				TypedSentence.FromLeft => new Vector2(-SentenceAside, Main.rand.NextFloat(-44f, 44f)),
				_ => new Vector2(SentenceAside, Main.rand.NextFloat(-44f, 44f)),
			};
			int texts = TypedSentence.Texts(way).Length, text = Main.rand.Next(texts);
			if (text == lastText) {
				text = (text + 1) % texts;                                      // never the same one twice running
			}
			lastText = text;
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), middle, Vector2.Zero, ModContent.ProjectileType<TypedSentence>(), ExpertStats.HostileProjectile(NPC, LetterDamage), 0f, out _,
				ai0: text, ai1: way + 4 * Main.rand.Next(TypedSentence.Orders), ai2: at.whoAmI);
		}

		// --- 2: the tentacles take hold ---

		/// <summary>How far a tentacle reaches ("this should not be a global attack as the tentacles stretching too much would look disruptive").</summary>
		public const float GrabRange = 640f;
		public const int GrabLead = 26, GrabAfter = 12, MostHeld = 4;
		/// <summary>From the moment nobody else can be caught: drawn in, the charge building up, the current's <see cref="Jolts"/> blows, thrown.</summary>
		public const int ReelTicks = 26, JoltAt = 56, JoltEvery = 17, Jolts = 3, ThrowAt = JoltAt + Jolts * JoltEvery + 5, HoldTicks = ThrowAt + 22;
		private int Volleys => Last ? 3 : 2;
		private int GrabDelay => (Last ? 26 : Second ? 30 : 34) + 8 * ease;
		private int VolleyTicks => GrabDelay + WireGrab.Strike + GrabAfter;
		/// <summary>Where he is in his present throw: below 0 before it, at 0 it begins.</summary>
		private int GrabClock => (int)Timer - GrabLead - (int)Round * VolleyTicks - wait;

		/// <summary>He holds a throw or a shot back as long as somebody would have no way out (<see cref="MindFair"/>): so many ticks at a time, and at most so many before he leaves it.</summary>
		public const int WaitStep = 6, MostWait = 66;
		private int waited;                                                     // the server's own: for the one he is about to make

		private readonly byte[] held = { Nobody, Nobody, Nobody, Nobody }, heldBy = new byte[MostHeld];      // whom, by which tentacle
		private readonly Vector2[] caughtAt = new Vector2[MostHeld];

		/// <summary>He has somebody, and nobody else can be caught any more: <c>Timer</c> counts from there.</summary>
		internal bool Holding => CurrentPhase == Phase.Grab && kind == 1;

		/// <summary>From the catch to the end of the animation (<see cref="GrabAttack"/>): nothing can hurt him.</summary>
		public override bool Grabbing => CurrentPhase == Phase.Grab && (kind == 1 || HeldCount() > 0);

		private int HeldCount() {
			int n = 0;
			for (int k = 0; k < MostHeld; k++) {
				if (held[k] != Nobody) {
					n++;
				}
			}
			return n;
		}

		/// <summary>One of his tentacles has <paramref name="player"/>.</summary>
		public bool HasHold(int player) => Array.IndexOf(held, (byte)player) >= 0 && player < Main.maxPlayers;

		/// <summary>Is tentacle <paramref name="wire"/> round somebody? Which of the held (-1: none).</summary>
		public int HeldWith(int wire) {
			for (int k = 0; k < MostHeld; k++) {
				if (held[k] != Nobody && heldBy[k] == wire) {
					return k;
				}
			}
			return -1;
		}

		private void WriteHeld(BinaryWriter writer) {
			for (int k = 0; k < MostHeld; k++) {
				writer.Write(held[k]);
				writer.Write(heldBy[k]);
				if (held[k] != Nobody) {
					writer.WriteVector2(caughtAt[k]);
				}
			}
		}

		private void ReadHeld(BinaryReader reader) {
			for (int k = 0; k < MostHeld; k++) {
				byte who = reader.ReadByte();
				held[k] = who < Main.maxPlayers ? who : Nobody;
				heldBy[k] = (byte)(reader.ReadByte() % MindWires.Count);
				if (who != Nobody) {
					Vector2 at = reader.ReadVector2();
					caughtAt[k] = MathSafety.IsFinite(at) ? at : NPC.Center;
				}
			}
		}

		internal void LetEverybodyGo() => Array.Fill(held, Nobody);

		/// <summary>Server: nobody within reach: he turns up by them first.</summary>
		private void PrepareGrab() {
			if (CurrentTarget is Player target && Vector2.DistanceSquared(target.Center, NPC.Center) > 430f * 430f && trick == Trick.None) {
				Play(Trick.Blink);
				for (int k = 0; k < 6; k++) {
					trickTo = target.Center + new Vector2((Main.rand.NextBool() ? 1f : -1f) * Main.rand.NextFloat(240f, 330f), Main.rand.NextFloat(-220f, -60f));
					if (ClearOfOther(trickTo)) {
						break;
					}
				}
			}
		}

		private void RunGrab() {
			if (kind == 1) {
				RunHold();
				return;
			}
			int t = GrabClock;
			if (t < 0) {
				Float(0.8f);
			}
			else {
				Settle(0.86f);
			}
			if (!IsAuthority) {
				return;
			}
			if (t == 0) {
				if (Volley()) {
					waited = 0;
				}
				else if (HoldBack()) {
					return;
				}
				else {
					EndAttack();                                              // no moment for it: something else, then
					return;
				}
			}
			if (t < VolleyTicks - 1) {
				return;
			}
			if (HeldCount() > 0) {
				kind = 1;
				NPC.ai[1] = 0f;
				NPC.netUpdate = true;
			}
			else if (Round + 1 < Volleys) {
				Round++;
				NPC.netUpdate = true;
			}
			else {
				EndAttack();
			}
		}

		/// <summary>Server: a little later, then; false once he has waited long enough.</summary>
		private bool HoldBack() {
			if (waited >= MostWait) {
				waited = 0;
				return false;
			}
			waited += WaitStep;
			wait = (short)Math.Min(wait + WaitStep, 3000);
			NPC.netUpdate = true;
			return true;
		}

		/// <summary>One claw of a throw: which tentacle, from where, which way, when.</summary>
		private struct Claw
		{
			public int Wire, Delay;
			public Vector2 From;
			public float Angle;
		}

		/// <summary>
		/// Server: his tentacles go for up to <see cref="MostHeld"/> of those within reach, the nearest first. <b>One for each of them</b>, at where they stand or, every other time, where they are running to; <b>all he
		/// has at somebody who fights him alone</b>, a third of them each at where they stand, where they run to and in between, one just after the other (user, 0.89.2: "make it so the grab spear tentacle is one for
		/// each player instead of 2 so it does not seem like overkill. if singleplayer them all tentacles target the same"). False, and nothing thrown, when somebody would have no way out, not even with one for each.
		/// </summary>
		private bool Volley() {
			int n = Gather(), chosen = 0;
			Span<byte> at = stackalloc byte[MostHeld];
			for (int k = 0; k < n; k++) {
				Player player = Main.player[fighters[k]];
				float far = Vector2.DistanceSquared(player.Center, NPC.Center);
				if (far > GrabRange * GrabRange || GrabAttack.Holds(player)) {
					continue;
				}
				int place = chosen;
				while (place > 0 && Vector2.DistanceSquared(Main.player[at[place - 1]].Center, NPC.Center) > far) {
					place--;
				}
				if (place >= MostHeld) {
					continue;
				}
				for (int q = Math.Min(chosen, MostHeld - 1); q > place; q--) {
					at[q] = at[q - 1];
				}
				at[place] = fighters[k];
				chosen = Math.Min(chosen + 1, MostHeld);
			}
			Span<Claw> claws = stackalloc Claw[MindWires.Count];
			int used = 0, count = 0;
			if (chosen == 0) {
				if (CurrentTarget is Player far) {                               // out of reach: one tries all the same, so that nobody wonders what he is doing
					Aim(claws, ref count, FreeWire(far.Center.X < NPC.Center.X, 0), far, GrabDelay, 0f, 1f);
				}
				return Throw(claws[..count]);
			}
			bool alone = n == 1 && !IsCopy;                                    // (the duplicate leaves out the one he is after)
			int each = alone ? Claws : 1;
			for (int round = 0; round < each; round++) {
				for (int k = 0; k < chosen; k++) {
					Player player = Main.player[at[k]];
					int wire = FreeWire(player.Center.X < NPC.Center.X, used);
					if (wire < 0) {
						break;
					}
					used |= 1 << wire;
					float ahead = alone ? (round % 3) switch { 0 => 0f, 1 => 0.75f, _ => 0.35f } : Main.rand.NextBool() ? 0.75f : 0f;
					Aim(claws, ref count, wire, player, GrabDelay + round * 3 / 2, GrabDelay * ahead, alone ? 1.7f : 1f);
				}
			}
			for (int many = count; many > chosen; many -= chosen) {                  // alone: as many of them as leave a way out
				if (Throw(claws[..many])) {
					return true;
				}
			}
			return Throw(claws[..Math.Min(count, chosen)]);
		}

		/// <summary>How many tentacles he has.</summary>
		internal virtual int Claws => MindWires.Count;

		/// <summary>This one isn't there (the duplicate has two fewer).</summary>
		public virtual bool Lacks(int wire) => false;

		/// <summary>A tentacle not in <paramref name="used"/>, on that side of him if there is one, any of them; -1: none is left.</summary>
		private int FreeWire(bool left, int used) {
			int pick = -1, seen = 0;
			for (int pass = 0; pass < 2 && pick < 0; pass++) {
				for (int k = 0; k < MindWires.Count; k++) {
					if ((used & (1 << k)) == 0 && !Lacks(k) && (pass > 0 || MindWires.Side(k) < 0f == left) && Main.rand.NextBool(++seen)) {
						pick = k;
					}
				}
			}
			return pick;
		}

		/// <summary>Tentacle <paramref name="wire"/> is to strike at somebody <paramref name="delay"/> ticks from now, <paramref name="lead"/> ticks ahead of them; <paramref name="fan"/>: how far apart those lie
		/// that go for the same one.</summary>
		private void Aim(Span<Claw> claws, ref int count, int wire, Player at, int delay, float lead, float fan) {
			if (at != null && wire >= 0 && count < claws.Length) {
				Vector2 there = at.Center + at.velocity * lead, from = NPC.Center + MindWires.Drawn(wire, there - NPC.Center, fan), to = there - from;
				claws[count++] = new Claw { Wire = wire, Delay = delay, From = from, Angle = MathF.Atan2(to.Y, to.X) };
			}
		}

		/// <summary>Server: they take aim, all of them, unless somebody would have no way out then.</summary>
		private bool Throw(ReadOnlySpan<Claw> claws) {
			Span<MindStrike> strikes = stackalloc MindStrike[MindWires.Count];
			for (int k = 0; k < claws.Length; k++) {
				strikes[k] = WireGrab.Planned(claws[k].From, claws[k].Angle, claws[k].Delay);
			}
			if (!MindFair.Allows(strikes[..claws.Length], GrabReact)) {
				return false;
			}
			foreach (ref readonly Claw claw in claws) {
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), claw.From, Vector2.Zero, ModContent.ProjectileType<WireGrab>(), 0, 0f, out _, ai0: claw.Angle, ai1: claw.Wire + NPC.whoAmI * MindWires.Count,
					ai2: claw.Delay);
			}
			return true;
		}

		/// <summary>How long somebody takes to do something about it: about the tentacles, and about a shot whose line has gone after them before it stands still.</summary>
		private int GrabReact => 12;
		private int SnipeReact => 4 + 5 * ease;

		/// <summary>Server: a player's own client says that tentacle has them (<see cref="MindGrabPacket"/>): true if it all holds: he is striking, they are where it can be, nothing else has them.</summary>
		internal bool TryHold(int who, int wire) {
			if (!IsAuthority || CurrentPhase != Phase.Grab || kind != 0 || IsDying || who < 0 || who >= Main.maxPlayers || wire < 0 || wire >= MindWires.Count || Lacks(wire) || HeldWith(wire) >= 0 || HasHold(who)) {
				return false;
			}
			Player player = Main.player[who];
			int free = Array.IndexOf(held, Nobody);
			if (free < 0 || !CanTarget(player) || GrabAttack.Holds(player) || Vector2.DistanceSquared(player.Center, NPC.Center) > (GrabRange + 420f) * (GrabRange + 420f)) {
				return false;
			}
			held[free] = (byte)who;
			heldBy[free] = (byte)wire;
			caughtAt[free] = player.Center;
			NPC.netUpdate = true;
			return true;
		}

		private void RunHold() {
			Settle(0.80f);
			if (!IsAuthority) {
				return;
			}
			if ((int)Timer == ThrowAt) {
				LetEverybodyGo();
				NPC.netUpdate = true;
			}
			if (Timer >= HoldTicks || Timer < ThrowAt && HeldCount() == 0) {
				EndAttack();
			}
		}

		/// <summary>0..1: how much current runs from him into those he holds.</summary>
		public float Current => !Holding ? 0f : MathHelper.Clamp(Math.Min((Timer - ReelTicks) / (JoltAt - ReelTicks), (ThrowAt - Timer) / 6f), 0f, 1f);

		/// <summary>
		/// Every side: where the one he has is this tick (<paramref name="wire"/>: by which tentacle; <paramref name="ticks"/>: since the reel began, below 0 while others can still be caught). First
		/// where it caught them, then drawn in to a place by him, and there shaken by the current.
		/// </summary>
		public bool TryGetHold(int player, out Vector2 at, out int wire, out int ticks) {
			at = Vector2.Zero;
			wire = ticks = -1;
			int k = player < Main.maxPlayers ? Array.IndexOf(held, (byte)player) : -1;
			if (k < 0 || CurrentPhase != Phase.Grab || kind == 1 && Timer >= ThrowAt) {
				return false;
			}
			wire = heldBy[k];
			Vector2 seat = Seat(wire);
			if (kind == 0) {
				at = caughtAt[k];
				return MathSafety.IsFinite(at);
			}
			ticks = (int)Timer;
			float u = MathHelper.Clamp(ticks / (float)ReelTicks, 0f, 1f);
			u = u * u * (3f - 2f * u);
			at = Vector2.Lerp(caughtAt[k], seat, u);
			if (ticks >= JoltAt) {
				at += new Vector2(ticks % 4 < 2 ? 2f : -2f, ticks % 6 < 3 ? 2f : 0f);
			}
			return MathSafety.IsFinite(at);
		}

		/// <summary>Where a tentacle holds somebody: by him, clear of his body.</summary>
		public Vector2 Seat(int wire) => NPC.Center + MindWires.Cocked(wire) * 1.14f + new Vector2(0f, MathF.Sin(NPC.ai[1] * 0.09f + wire) * 4f);

		/// <summary>Every side, at the end of his tick: those he has are where he has them now, not where they were (the players have moved already).</summary>
		private void CarryHeld() {
			for (int k = 0; k < MostHeld; k++) {
				if (held[k] >= Main.maxPlayers) {
					continue;
				}
				Player player = Main.player[held[k]];
				if (player.active && !player.dead) {
					player.GetModPlayer<MindVictim>().Carry();
				}
				else if (IsAuthority) {
					held[k] = Nobody;
					NPC.netUpdate = true;
				}
			}
		}

		// --- 3: the net ---

		public const int NetLead = 20, NetTail = 8;
		private int NetPasses => Last ? 5 : Second ? 4 : 3;
		private int NetPace => Math.Max(0, (Last ? 2 : Second ? 1 : 0) - ease);

		/// <summary>What he has announced and not thrown yet, over the next ticks (<see cref="MindFair"/>): a shot that is aimed, a beam whose place is known, himself on his way out of the dark.</summary>
		internal void Foresee(ref WayOut room, int from, int to) {
			if (dash == Vector2.Zero) {
				return;
			}
			float angle = MathF.Atan2(dash.Y, dash.X);
			if (CurrentPhase == Phase.Beam && kind == Snipe) {
				int u = SnipeClock < 0 ? -1 : SnipeClock % SnipeTicks, fires = SnipeFire - u;
				if (u >= SnipeLock && fires > 0 && fires < to && fires + AttentionBeam.ShotLife > from) {
					AttentionBeam.Shade(ref room, NPC.Center, angle, AttentionBeam.Stays, 0, 13f, null, 0, 0);
				}
			}
			else if (CurrentPhase == Phase.Beam && Timer < BeamCharge) {
				int fires = BeamCharge - (int)Timer;
				if (to <= fires) {
					return;
				}
				if (kind == Follow) {
					AttentionBeam.Shade(ref room, NPC.Center, angle, AttentionBeam.Follows(FollowPace), 0, 17f, CurrentTarget, Math.Max(0, from - fires), to - fires);
					return;
				}
				for (int k = 0; k < BeamCount; k++) {
					AttentionBeam.Shade(ref room, NPC.Center, angle + MathHelper.TwoPi * k / BeamCount, AttentionBeam.Turns(Math.Sign(spot.X) * SpinPace), 0, 14f, null, Math.Max(0, from - fires),
						to - fires);
				}
			}
			else if (CurrentPhase == Phase.Blackout) {
				int u = RamClock < 0 ? -1 : RamClock % RamTicks;
				if (u < RamLock || u >= RamAim + RamRush) {
					return;
				}
				int goes = Math.Max(0, RamAim - u), a = Math.Max(from, goes), b = Math.Min(to, RamAim + RamRush - u);
				if (a < b) {
					Vector2 start = NPC.Center - dash * (StepBack * goes);
					room.Cover(start + dash * RamSpeed * (a - goes), start + dash * RamSpeed * (b - goes), HitboxWidth * 0.5f, HitboxHeight * 0.5f);
				}
			}
		}

		private void RunNet() {
			Float(0.5f);
			if (!IsAuthority) {
				return;
			}
			int t = (int)Timer - NetLead;
			if (t == 0 && CurrentTarget is Player at) {
				// over as many of them as it can cover, never away from the one it is meant for
				int n = Gather(), near = 0;
				Vector2 sum = Vector2.Zero;
				for (int k = 0; k < n; k++) {
					Vector2 p = Main.player[fighters[k]].Center;
					if (Math.Abs(p.X - at.Center.X) < SynapseNet.HalfWide * 1.8f && Math.Abs(p.Y - at.Center.Y) < SynapseNet.HalfTall * 1.8f) {
						sum += p;
						near++;
					}
				}
				Vector2 off = near > 0 ? sum / near - at.Center : Vector2.Zero;
				off = new Vector2(MathHelper.Clamp(off.X, -SynapseNet.HalfWide * 0.75f, SynapseNet.HalfWide * 0.75f), MathHelper.Clamp(off.Y, -SynapseNet.HalfTall * 0.6f, SynapseNet.HalfTall * 0.6f));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at.Center + at.velocity * 12f + off, Vector2.Zero, ModContent.ProjectileType<SynapseNet>(), ExpertStats.HostileProjectile(NPC, SynapseDamage), 0f,
					out _, ai0: seed % 100000, ai1: NetPasses, ai2: NetPace);
			}
			if (t >= SynapseNet.Ticks(NetPasses, NetPace) + NetTail) {
				EndAttack();
			}
		}

		// --- 4: his whole attention, in any direction ---

		/// <summary>The ways of the beam: after somebody; two or three of it turning round him; short shots from wherever he turns up.</summary>
		public const byte Follow = 0, Lighthouse = 1, Snipe = 2;
		public const int BeamCharge = 58, BeamShown = 32, BeamTail = 22;
		public const float BeamTurn = 0.0145f, BeamTurnLast = 0.0170f, SpinTurn = 0.0165f, SpinTurnLast = 0.0190f;     // rad a tick
		// a shot out of nowhere: he is gone, there again, looks (the line), fires
		public const int SnipeOut = 8, SnipeIn = 8, SnipeAim = 20, SnipeLock = 28;
		public int SnipeFire => SnipeLock + 14 + 8 * ease;
		public int SnipeTicks => SnipeFire + AttentionBeam.ShotLife - 4;
		private int Snipes => Last ? 6 : Second ? 5 : 4;
		public int BeamCount => Last && ease == 0 ? 3 : 2;
		/// <summary>How fast the beam that follows turns, and those that go round, rad a tick.</summary>
		private float FollowPace => (Last ? BeamTurnLast : BeamTurn) * (1f - 0.1f * ease);
		private float SpinPace => (Last ? SpinTurnLast : SpinTurn) * (1f - 0.1f * ease);

		/// <summary>Server: which way, and from where: any place round them.</summary>
		private void PrepareBeam(bool mayFill = true) {
			kind = mayFill ? PickKind(Phase.Beam, 3) : lastKind[(int)Phase.Beam] = Snipe;
			if (kind == Snipe || trick != Trick.None || CurrentTarget is not Player target) {
				return;
			}
			bool under = Flies(target);
			Play(Trick.Blink);
			for (int k = 0; k < 8; k++) {
				float angle = Main.rand.NextFloat(MathHelper.TwoPi);
				if (MathF.Sin(angle) > 0.2f && !under) {
					angle = -angle;                                            // not from under the ground
				}
				trickTo = target.Center + new Vector2(MathF.Cos(angle) * 330f, MathF.Sin(angle) * 270f);
				if (ClearOfOther(trickTo)) {
					break;
				}
			}
		}

		private int SnipeClock => (int)Timer - 12 - wait;

		internal float SnipePresence => kind == Snipe && SnipeClock >= 0 && SnipeClock < Snipes * SnipeTicks && SnipeClock % SnipeTicks < SnipeOut + SnipeIn ? Broken(SnipeClock % SnipeTicks, SnipeOut, SnipeIn) : 1f;

		private void RunBeam() {
			if (kind == Snipe) {
				RunSnipes();
				return;
			}
			Settle(Timer < BeamCharge ? 0.93f : 0.88f);
			if (!IsAuthority) {
				return;
			}
			if ((int)Timer == BeamCharge - BeamShown && CurrentTarget is Player at) {
				Vector2 to = at.Center - NPC.Center;
				float angle = MathF.Atan2(to.Y, to.X);
				if (kind == Follow) {
					// it starts beside them, on the side they are not running to, and comes round; from here on the line shows where
					float cross = to.X * at.velocity.Y - to.Y * at.velocity.X;
					angle -= (cross == 0f ? Main.rand.NextBool() ? 1f : -1f : Math.Sign(cross)) * 0.46f;
				}
				else {
					angle += MathF.PI / BeamCount;                              // they stand between two of them
					spot.X = Main.rand.NextBool() ? 1f : -1f;                      // which way they turn
				}
				dash = new Vector2(MathF.Cos(angle), MathF.Sin(angle));
				NPC.netUpdate = true;
			}
			if ((int)Timer == BeamCharge && dash != Vector2.Zero) {
				float angle = MathF.Atan2(dash.Y, dash.X);
				if (kind == Follow) {
					Fire(angle, AttentionBeam.Follows(FollowPace));
				}
				else {
					for (int k = 0; k < BeamCount; k++) {
						Fire(angle + MathHelper.TwoPi * k / BeamCount, AttentionBeam.Turns(Math.Sign(spot.X) * SpinPace));
					}
				}
			}
			if (Timer >= BeamCharge + (kind == Follow ? AttentionBeam.FollowLife : AttentionBeam.TurnLife) + BeamTail) {
				EndAttack();
			}
		}

		private void Fire(float angle, float how) {
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center, Vector2.Zero, ModContent.ProjectileType<AttentionBeam>(), ExpertStats.HostileProjectile(NPC, BeamDamage), 0f, out _,
				ai0: angle, ai1: NPC.whoAmI, ai2: how);
		}

		private void RunSnipes() {
			int t = SnipeClock;
			Settle(0.80f);
			if (t < 0) {
				return;
			}
			if (t >= Snipes * SnipeTicks) {
				if (IsAuthority && t >= Snipes * SnipeTicks + 14) {
					EndAttack();
				}
				return;
			}
			int u = t % SnipeTicks;
			if (IsAuthority && u == 0) {
				dash = Vector2.Zero;
				if (Next() is Player at) {
					NPC.target = at.whoAmI;
					bool under = Flies(at);
					for (int k = 0; k < 12; k++) {                              // any direction there is
						float angle = Main.rand.NextFloat(MathHelper.TwoPi);
						spot = at.Center + new Vector2(MathF.Cos(angle) * 380f, MathF.Sin(angle) * 300f);
						if ((under || MathF.Sin(angle) < 0.25f) && Vector2.DistanceSquared(spot, NPC.Center) > 260f * 260f && Roomy(spot, 170f) && ClearOfOther(spot)) {
							break;
						}
					}
				}
				NPC.netUpdate = true;
			}
			if (u == SnipeOut) {
				AppearAt(spot);
			}
			if (IsAuthority && u == SnipeLock && CurrentTarget is Player there) {
				dash = Vector2.Zero;
				Vector2 way = (there.Center + there.velocity * 9f - NPC.Center).SafeNormalize(Vector2.UnitX);
				Span<MindStrike> shot = stackalloc MindStrike[1] { MindStrike.Line(NPC.Center, way, AttentionBeam.Length, 11f, SnipeFire - SnipeLock, AttentionBeam.ShotLife) };
				bool fine = MindFair.Allows(shot, SnipeReact);
				if (!fine && HoldBack()) {
					return;                                                       // his line goes on after them
				}
				waited = 0;
				dash = fine ? way : Vector2.Zero;                                  // the moment never came: he lets this one be
				NPC.netUpdate = true;
			}
			if (IsAuthority && u == SnipeFire && dash != Vector2.Zero) {
				Fire(MathF.Atan2(dash.Y, dash.X), AttentionBeam.Stays);
			}
		}
	}
}

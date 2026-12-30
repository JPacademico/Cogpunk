using System;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's tricks: what he does to the players rather than at them.
	/// <para><b>Idle tricks</b> (0.88.0, user: "the position swap and item swap are iddle tricks that the boss can do on the middle off any attack or during down time at random times, so no obligatory
	/// "spears" after swap ... the boss can still use swap and hand swap during blackout or upside down"): one at a time, beside whatever he is doing, on a clock and a sync of their own
	/// (<see cref="trick"/>, <see cref="trickTimer"/>).</para>
	/// <list type="bullet">
	/// <item><b>Blink</b> ("glitch teleport sometimes to catch players off guard"): he breaks up here and is whole again there, mostly behind their back. Not while a beam or a claw of his is out: that
	/// would move it onto somebody unannounced.</item>
	/// <item><b>Swap</b> ("player a to player b and player b to player a, to cause confusion"): the server pairs who is fighting and moves both the way vanilla's teleporters do (its own message 65), or
	/// neither: both places are looked at first. Everybody keeps the speed they had ("swapping should mantain their inertia/movement"). Alone, one changes places with him.</item>
	/// <item><b>Hand</b>: every player's own client does it to its own player (<see cref="MindPlayer"/>).</item>
	/// <item><b>Trade</b> ("while the duplicate is alive the boss should gain a new iddle trick were he quicky glitch swaps places with the duplicate"): place, speed, side and target.</item>
	/// </list>
	/// <para><b>Trick attacks</b>: <b>Invert</b> and <b>Blackout</b>, attacks of their own (.Choices.cs says how often). During the first the duplicate does nothing at all (user, 0.89.0: "the duplicate should not
	/// attack during the upside down attack"); in the dark it hunts with him, each after somebody else (user, 0.89.0: "during black out the duplicate also dashes but at a different player (if available)"): <see
	/// cref="Together"/>.</para>
	/// </summary>
	public partial class LethalLearningMechanism
	{
		public enum Trick : byte { None, Blink, Swap, Hand, Trade }

		public const int BlinkOut = 12, BlinkIn = 12, TradeOut = 9, TradeIn = 10, SwapAfter = 26, HandAfter = 30, GraceTicks = 36, MostTrickTicks = 200;

		// synced
		internal Trick trick;
		internal int trickTimer;
		internal byte trickCast;                                    // counts them: whoever does something once a trick compares it
		internal Vector2 trickTo;                                   // Blink: where he will be
		private byte leapt;                                                 // every side: the trick he has already leapt in (a late word from the server turns a client's clock back a tick or two)
		// the server's own
		internal int untilTrick, untilTrade;
		private Trick lastTrick;

		public Trick TrickNow => trick;
		public int TrickTimer => trickTimer;
		public byte TrickCast => trickCast;
		public Vector2 TrickTo => trickTo;

		public int SwapTell => Last ? 36 : Second ? 42 : 50;
		public int HandTell => Last ? 34 : Second ? 38 : 44;

		private int TrickLength => trick switch {
			Trick.Blink => BlinkOut + BlinkIn,
			Trick.Swap => SwapTell + SwapAfter,
			Trick.Hand => HandTell + HandAfter,
			Trick.Trade => TradeOut + TradeIn,
			_ => 0,
		};

		/// <summary>He is fighting: neither coming nor going, changing his skin or dying.</summary>
		public bool Fighting => CurrentPhase is >= Phase.Hover and <= Phase.Blackout;

		// --- the idle tricks' clock ---

		private void RunTrick() {
			if (trick == Trick.None) {
				if (!IsAuthority || !Fighting) {
					return;
				}
				untilTrade--;
				if (untilTrade <= 0 && !IsCopy && MayTrade) {                       // with a duplicate this one has its turn regularly, whatever the dice say about the others
					untilTrade = Last ? Main.rand.Next(230, 401) : Main.rand.Next(300, 541);
					Play(Trick.Trade);
				}
				else if (--untilTrick <= 0 && !TryTrick()) {
					untilTrick = 25;                                          // nothing suits this moment
				}
				return;
			}
			trickTimer++;
			if (trick == Trick.Blink && trickTimer == BlinkOut && leapt != trickCast) {
				leapt = trickCast;
				AppearAt(trickTo);
			}
			else if (trick == Trick.Swap && trickTimer == SwapTell && IsAuthority) {
				TradeAll();
			}
			else if (trick == Trick.Trade && trickTimer == TradeOut && leapt != trickCast) {
				leapt = trickCast;
				TradePlaces();
			}
			if (trickTimer >= TrickLength || !Fighting) {
				StopTrick();
			}
		}

		internal void StopTrick() {
			trick = Trick.None;
			trickTimer = 0;
			if (IsAuthority) {
				untilTrick = Last ? Main.rand.Next(150, 311) : Second ? Main.rand.Next(210, 401) : Main.rand.Next(290, 521);
				NPC.netUpdate = true;
			}
		}

		private bool MayBlink => CurrentPhase is Phase.Hover or Phase.Sentence or Phase.Net;

		/// <summary>Server: is there somebody to change places, whatever he is doing?</summary>
		private bool MaySwap() {
			int free = 0, n = Gather();
			for (int k = 0; k < n; k++) {
				if (!GrabAttack.Holds(Main.player[fighters[k]]) && !HasHold(fighters[k])) {
					free++;
				}
			}
			return n > 1 ? free > 1 : free > 0 && CurrentPhase is Phase.Hover or Phase.Sentence or Phase.Net or Phase.Invert && NPC.Distance(Main.player[fighters[0]].Center) < 1400f;
		}

		private bool MayTrade => MayBlink && MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy) && copy.CurrentPhase is Phase.Hover or Phase.Sentence or Phase.Net && copy.trick == Trick.None;

		/// <summary>Which idle tricks he has: how likely each is beside the others.</summary>
		internal virtual float TrickWeight(Trick what) => what switch {
			Trick.Blink => MayBlink ? 3f : 0f,
			Trick.Swap => MaySwap() ? 2f : 0f,
			Trick.Hand => 1.5f,
			Trick.Trade => MayTrade ? 1.5f : 0f,
			_ => 0f,
		} * (what == lastTrick ? 0.2f : 1f);

		private bool TryTrick() {
			if (Gather() == 0) {
				return false;
			}
			float all = 0f;
			for (Trick t = Trick.Blink; t <= Trick.Trade; t++) {
				all += TrickWeight(t);
			}
			float roll = Main.rand.NextFloat() * all;
			for (Trick t = Trick.Blink; t <= Trick.Trade; t++) {
				float weight = TrickWeight(t);
				roll -= weight;
				if (weight > 0f && roll < 0f) {
					Play(t);
					return true;
				}
			}
			return false;
		}

		/// <summary>Server: an idle trick from its first tick.</summary>
		internal void Play(Trick what) {
			if (!IsAuthority) {
				return;
			}
			trick = lastTrick = what;
			trickTimer = 0;
			trickCast = (byte)(trickCast % 250 + 1);
			if (what == Trick.Blink) {
				trickTo = BlinkSpot();
				if (!IsCopy && MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy)) {
					copy.Mirror(trickTo);
				}
			}
			else if (what == Trick.Swap) {
				PickPairs();
			}
			NPC.netUpdate = true;
		}

		// --- blink ---

		/// <summary>Server: somewhere by his target where he isn't now, mostly behind their back.</summary>
		private Vector2 BlinkSpot() {
			Player target = CurrentTarget;
			if (target == null) {
				return NPC.Center;
			}
			int to = NPC.Center.X > target.Center.X ? -1 : 1;
			if (Main.rand.NextFloat() < 0.25f) {
				to = -to;
			}
			bool close = MeleeAmount > 0.5f;
			for (int k = 0; k < 10; k++) {
				Vector2 at = target.Center + target.velocity * 6f + new Vector2(to * Main.rand.NextFloat(close ? 150f : 220f, close ? 210f : 350f), Main.rand.NextFloat(-250f, k < 5 ? 30f : 120f));
				if (Vector2.DistanceSquared(at, NPC.Center) > 230f * 230f && Roomy(at, close ? 130f : 180f) && ClearOfOther(at)) {
					return at;
				}
				to = -to;
			}
			return target.Center + new Vector2(to * HoverX, -HoverY);
		}

		/// <summary>Nobody stands there.</summary>
		private static bool Roomy(Vector2 at, float room) {
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && Vector2.DistanceSquared(player.Center, at) < room * room) {
					return false;
				}
			}
			return true;
		}

		/// <summary>Every side, at the same tick: he is there now.</summary>
		internal void AppearAt(Vector2 at) {
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			NPC.Center = at;
			NPC.velocity *= 0.15f;
			NPC.netOffset = Vector2.Zero;
			if (CurrentTarget is Player target && Math.Abs(at.X - target.Center.X) > 20f) {
				side = (sbyte)(at.X > target.Center.X ? 1 : -1);
			}
			if (IsAuthority) {
				NPC.netUpdate = true;
			}
		}

		// --- two change places ---

		/// <summary>Server: who changes places with whom: up to two pairs of those who fight, at random; somebody alone with him.</summary>
		private void PickPairs() {
			Array.Fill(pair, Nobody);
			int all = Gather(), n = 0;
			for (int k = 0; k < all; k++) {                                   // whom a tentacle has stays there
				if (!GrabAttack.Holds(Main.player[fighters[k]]) && !HasHold(fighters[k])) {
					fighters[n++] = fighters[k];
				}
			}
			for (int k = 0; k < Math.Min(4, n); k++) {                       // the first four of a shuffled hand
				int other = Main.rand.Next(k, n);
				(fighters[k], fighters[other]) = (fighters[other], fighters[k]);
			}
			if (n == 1 && all == 1) {
				pair[0] = fighters[0];
				pair[1] = Himself;
			}
			for (int k = 0; k + 1 < Math.Min(4, n); k += 2) {
				pair[k] = fighters[k];
				pair[k + 1] = fighters[k + 1];
			}
		}

		private void TradeAll() {
			for (int k = 0; k + 1 < pair.Length; k += 2) {
				if (pair[k] >= Main.maxPlayers) {
					continue;
				}
				Player a = Main.player[pair[k]];
				if (pair[k + 1] == Himself) {
					Vector2 here = NPC.Center, there = a.Center;
					if (CanTarget(a) && !HasHold(a.whoAmI) && Fit(a, here + new Vector2(0f, a.height * 0.5f), out Vector2 to)) {
						Move(a, to);
						NPC.Center = there;                                    // each goes on at the speed they had
						side = (sbyte)-side;
						NPC.netUpdate = true;
					}
					continue;
				}
				if (pair[k + 1] >= Main.maxPlayers) {
					continue;
				}
				Player b = Main.player[pair[k + 1]];
				if (CanTarget(a) && CanTarget(b) && !HasHold(a.whoAmI) && !HasHold(b.whoAmI) && Fit(a, b.Bottom, out Vector2 toB) && Fit(b, a.Bottom, out Vector2 toA)) {      // both, or neither
					Move(a, toB);
					Move(b, toA);
				}
			}
		}

		/// <summary>Is there room for <paramref name="player"/> (a mount is taller than who stood there) with their feet at <paramref name="feet"/>, or close by? Where their corner goes, then.</summary>
		public static bool Fit(Player player, Vector2 feet, out Vector2 corner) {
			corner = player.position;
			if (!SpawnSpots.TryFindClear(feet, player.width, player.height, 5, out Vector2 clear)) {
				return false;
			}
			corner = new Vector2(clear.X - player.width * 0.5f, clear.Y - player.height);
			return MathSafety.IsFinite(corner);
		}

		/// <summary>
		/// Server: as vanilla's teleporters move a player (decompiled <c>Wiring.Teleport</c>): the tiles there first, then here, then everywhere. <c>Player.Teleport</c> leaves their velocity, their
		/// jump and their flight as they are (decompiled), on their own client, too, so they go on running, falling or flying as they did.
		/// </summary>
		private static void Move(Player player, Vector2 corner) {
			const int style = TeleportationStyleID.DebugTeleport;               // no light and no sound of vanilla's: they are his
			Vector2 speed = player.velocity;
			if (Main.netMode == NetmodeID.Server) {
				RemoteClient.CheckSection(player.whoAmI, corner);
			}
			player.Teleport(corner, style);
			player.velocity = speed;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.TeleportEntity, -1, -1, null, 0, player.whoAmI, corner.X, corner.Y, style);
			}
		}

		/// <summary>Does <paramref name="player"/> change places this time, and with whom (<see cref="Himself"/>: with him)?</summary>
		public bool Partner(int player, out int other) {
			for (int k = 0; k < pair.Length; k++) {
				if (pair[k] == player && player < Main.maxPlayers) {
					other = pair[k ^ 1];
					return other != Nobody;
				}
			}
			other = Nobody;
			return false;
		}

		// --- he and his duplicate ---

		/// <summary>Every side, at the same tick: each is where the other was, goes on as the other did, and has the other's player.</summary>
		private void TradePlaces() {
			if (!MindSystem.TryGetCopy(out LethalLearningMechanismCopy copy)) {
				return;
			}
			NPC it = copy.NPC;
			(NPC.Center, it.Center) = (it.Center, NPC.Center);
			(NPC.velocity, it.velocity) = (it.velocity, NPC.velocity);
			(side, copy.side) = (copy.side, side);
			NPC.netOffset = it.netOffset = Vector2.Zero;
			if (IsAuthority) {
				(NPC.target, it.target) = (it.target, NPC.target);
				NPC.netUpdate = it.netUpdate = true;
			}
		}

		// --- how much of him is there ---

		/// <summary>0 nothing .. 1 all of him, as he breaks up here and is whole again there: a blink, a trade, his duplicate's coming.</summary>
		internal virtual float Presence {
			get {
				if (trick == Trick.Blink) {
					return Broken(trickTimer, BlinkOut, BlinkIn);
				}
				if (trick == Trick.Trade) {
					return Broken(trickTimer, TradeOut, TradeIn);
				}
				return CurrentPhase switch {
					Phase.Beam => SnipePresence,
					Phase.Split => SplitPresence,
					_ => 1f,
				};
			}
		}

		internal static float Broken(int t, int out_, int in_) => t < out_ ? 1f - t / (float)out_ : Math.Min(1f, (t - out_) / (float)in_);

		/// <summary>In between two places: nothing to be seen, nothing to be hit.</summary>
		private bool Hidden => Presence < 0.15f;

		// --- the world upside down ---

		public const int InvertAt = 50, GateLead = 34, InvertBack = 26, Gates = 5;
		public const float GateFrom = 1000f, GateReach = 15f * 16f, GateBand = 26f * 16f;
		private int GateEvery => Last ? 62 : Second ? 68 : 74;
		private float GateSpeed => Last ? 11.5f : 10.5f;
		private int InvertEnd => InvertAt + GateLead + GateEvery * (Gates - 1) + (int)(GateFrom * 1.5f / GateSpeed);

		/// <summary>The players' screens are upside down.</summary>
		public bool Upside => CurrentPhase == Phase.Invert && Timer >= InvertAt && Timer < InvertEnd;

		private void RunInvert() {
			if (Timer < InvertAt) {
				Float(0.5f);
			}
			else {
				TickDrift();
				FloatSteer(spot + new Vector2(DriftSway * 150f, -310f + DriftBob * 20f), HoverSpeed, HoverApproach, HoverAccel);
			}
			if (!IsAuthority) {
				return;
			}
			if ((int)Timer == InvertAt && CurrentTarget is Player at) {
				spot = at.Center;
				dash = Vector2.Zero;                                           // dash.X: how high the last gate's opening was
				CallOff();
				GatherAll(at);
				NPC.netUpdate = true;
			}
			int t = (int)Timer - InvertAt - GateLead;
			if (t >= 0 && t % GateEvery == 0 && t / GateEvery < Gates) {
				float gap = NextGap();
				dash.X = gap;
				int from = Main.rand.NextBool() ? -1 : 1;
				Vector2 middle = Middle();
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), new Vector2(middle.X + from * GateFrom, spot.Y), new Vector2(-from * GateSpeed, 0f), ModContent.ProjectileType<WireGate>(),
					ExpertStats.HostileProjectile(NPC, GateDamage), 0f, out _, ai0: gap);
			}
			if (Timer >= InvertEnd + InvertBack) {
				EndAttack();
			}
		}

		/// <summary>Server: the middle of everybody who fights him.</summary>
		private Vector2 Middle() {
			int n = Gather();
			if (n == 0) {
				return NPC.Center;
			}
			Vector2 sum = Vector2.Zero;
			for (int k = 0; k < n; k++) {
				sum += Main.player[fighters[k]].Center;
			}
			return sum / n;
		}

		/// <summary>Server: everybody to where his target is (user, 0.88.0: "all players get transported to the same position so the attack effects all players on the fight").</summary>
		private void GatherAll(Player at) {
			int n = Gather();
			for (int k = 0; k < n; k++) {
				Player player = Main.player[fighters[k]];
				if (player != at && !GrabAttack.Holds(player) && Fit(player, at.Bottom, out Vector2 corner)) {
					Move(player, corner);
				}
			}
		}

		/// <summary>
		/// Server: how high the next gate's opening is, from <see cref="spot"/> (px, down): anywhere in the open air within <see cref="GateBand"/>, never where the last one was and never further from it than
		/// somebody with wings gets between two gates. Where the players stand on the ground, all of them are above it.
		/// </summary>
		private float NextGap() {
			float last = dash.X, spare = float.NaN;
			for (int k = 0; k < 40; k++) {
				float gap = last + (Main.rand.NextBool() ? 1f : -1f) * Main.rand.NextFloat(0.40f, 1f) * GateReach;
				if (Math.Abs(gap) > GateBand || !Open(gap)) {
					continue;
				}
				if (k < 30 || float.IsNaN(spare)) {
					return gap;
				}
				spare = gap;
			}
			for (float up = 0f; up <= GateBand; up += 32f) {                    // a narrow place: the nearest that is open at all
				if (Open(-up)) {
					return -up;
				}
			}
			return 0f;
		}

		/// <summary>Is there air enough at that height for whoever has to get through, where they are and a little to either side?</summary>
		private bool Open(float gap) {
			for (int k = -1; k <= 1; k++) {
				Vector2 corner = new(spot.X + k * 144f - 20f, spot.Y + gap - WireGate.Gap * 0.5f + 20f);
				if (!TileSafety.InWorld((int)(corner.X / 16f), (int)(corner.Y / 16f), 12) || Collision.SolidCollision(corner, 40, (int)WireGate.Gap - 40)) {
					return false;
				}
			}
			return true;
		}

		// --- the dark ---

		public const int BlackTell = 38, BlackShut = 10, BlackOpen = 18, Rams = 5;
		public const int RamOpen = 6, RamRush = 20;
		/// <summary>He fixes on somebody at the one and starts at the other: 14 ticks between them, 32 where two of him hunt, and 7 to 13 more until he is there. Out of his way it is 118 to 168 px: with 32 ticks somebody
		/// in Lightning Boots (6.7 px a tick) gets there from a stand, whichever way he comes from; with 14 it takes a dash.</summary>
		public int RamLock => 26 - 6 * ease;
		public int RamAim => 40 + 12 * ease;
		public int RamTicks => 66 + 12 * ease;
		public const float RamSpeed = 31f, RamFromX = 420f, RamFromY = 310f, StepBack = 2.4f;
		/// <summary>The dark's <see cref="kind"/> when the duplicate hunts in it as well; how many ticks behind his its comings are: he, then it, then he again, and never the two of them at once.</summary>
		public const byte Together = 1;
		public const int CopyLag = 20;
		public int BlackEnd => BlackTell + BlackShut + Rams * RamTicks + (kind == Together ? CopyLag : 0) + BlackOpen;

		internal virtual int RamLag => 0;

		private int RamClock => (int)Timer - BlackTell - BlackShut - RamLag;

		private bool BlackoutRushing => RamClock >= 0 && RamClock < Rams * RamTicks && RamClock % RamTicks >= RamAim && RamClock % RamTicks < RamAim + RamRush && dash != Vector2.Zero;

		/// <summary>0..1: how black the players' screens are.</summary>
		public float Darkness => CurrentPhase != Phase.Blackout ? 0f : MathHelper.Clamp(Math.Min((Timer - BlackTell) / BlackShut, (BlackEnd - Timer) / BlackOpen), 0f, 1f);

		/// <summary>Server: from where round <paramref name="at"/> he comes: any way.</summary>
		internal virtual Vector2 ComesFrom(Player at) => From(Main.rand.NextFloat(MathHelper.TwoPi));

		internal static Vector2 From(float angle) => new(MathF.Cos(angle) * RamFromX, MathF.Sin(angle) * RamFromY);

		/// <summary>Server: where round <paramref name="at"/> he opens his eye: <paramref name="from"/> there if nobody else stands there, or the next free place to either side of it. He is as big as his brain, and
		/// nobody sees that: he mustn't turn up on top of somebody else.</summary>
		private Vector2 PlaceBy(Player at, Vector2 from) {
			const int places = 16;
			const float enough = 270f;
			Vector2 middle = at.Center + at.velocity * 8f, best = middle + from;
			float start = MathF.Atan2(from.Y / RamFromY, from.X / RamFromX), most = -1f;
			for (int k = 0; k < places; k++) {
				Vector2 place = middle + From(start + ((k & 1) == 0 ? 1f : -1f) * ((k + 1) / 2) * MathHelper.TwoPi / places);
				float room = RoomAt(place, at.whoAmI);
				if (room >= enough) {
					return place;
				}
				if (room > most) {
					(most, best) = (room, place);
				}
			}
			return best;
		}

		/// <summary>How far it is from there to the nearest player but one, and to the other of the two of him, px.</summary>
		private float RoomAt(Vector2 place, int but) {
			float room = 9999f;
			foreach (Player player in Main.ActivePlayers) {
				if (player.whoAmI != but && !player.dead && !player.ghost) {
					room = Math.Min(room, Vector2.Distance(player.Center, place));
				}
			}
			return Other() is { CurrentPhase: Phase.Blackout } other ? Math.Min(room, Vector2.Distance(other.NPC.Center, place)) : room;
		}

		/// <summary>Server, as he fixes on somebody: does he come?</summary>
		internal virtual bool MayCome() => true;

		private void RunBlackout() {
			int t = RamClock;
			if (IsAuthority && (int)Timer == BlackTell && !IsCopy) {
				CallOff();                                                    // nothing that nobody could see
			}
			if (t < 0 || t >= Rams * RamTicks) {
				Settle(0.88f);
				if (IsAuthority && Timer >= BlackEnd) {
					EndAttack();
				}
				return;
			}
			int u = t % RamTicks;
			if (IsAuthority && u == 0) {
				if (Next() is Player at) {                                        // somebody else each time, as long as there is somebody else
					NPC.target = at.whoAmI;
					NPC.Center = PlaceBy(at, ComesFrom(at));
				}
				NPC.velocity = dash = Vector2.Zero;
				NPC.netUpdate = true;
			}
			if (IsAuthority && u == RamLock) {
				Player at = CurrentTarget;
				dash = at != null ? (at.Center + at.velocity * 6f - NPC.Center).SafeNormalize(Vector2.UnitY) : Vector2.UnitY;
				if (!MayCome()) {
					dash = Vector2.Zero;                                          // it looks, and that is all this time
				}
				NPC.netUpdate = true;
			}
			if (u < RamLock) {
				Settle(0.85f);
			}
			else if (u < RamAim) {
				NPC.velocity = dash * -StepBack;                                 // a step back, all the while
			}
			else if (dash == Vector2.Zero) {
				Settle(0.85f);
			}
			else if (u < RamAim + RamRush) {
				NPC.velocity = dash * RamSpeed;
			}
			else {
				Settle(0.80f);
			}
		}
	}
}

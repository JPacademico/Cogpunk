using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers.ReassemblersRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers
{
	/// <summary>
	/// The two arms of one player, clients only: the boss's tentacles (<see cref="MindWires"/>) a size smaller. Each is a line of <see cref="Nodes"/> points from the pack on their back to its claw; along it lie
	/// pieces of cable, each one of 32 drawn directions, counted from the claw: as it goes out, cable comes out of the pack. Nothing is turned by the game.
	/// <para><b>At rest</b> (0.93.0, user: "Chance a bit their idle positioning as right now its a bit silly with one arm smaller the the other and looking backwards"): one rises over its wearer's head and looks
	/// ahead before them, the other swings out behind and looks ahead over their shoulder, as long as each other.</para>
	/// <para><b>They have weight</b> ("the reassemblers claws should react a bit more to player movement (like naga armor tail but not so flacid/cloth like, just a bit less stiff)"): every point is drawn to its
	/// place on the curve by a spring, stiff at the pack and soft at the claw (<see cref="Pull"/>), and keeps some of the speed it has (<see cref="Keeps"/>). So they trail behind who runs, swing past and
	/// settle when they stop, dip as they jump and float up as they fall; but the curve is theirs: they never hang.</para>
	/// <para>A claw that spears is where its projectile is (<see cref="Send"/>); one that works is at the tile. Walls are laid by both, by turns ("when placing wall both claws should place").</para>
	/// </summary>
	public sealed class ReassemblerArms
	{
		public const int Count = 2, Nodes = 12;
		private const int Bends = 4, MostPieces = 120;
		private const float MostTrail = 64f;                         // px: no point is further from its place on the curve than this (a dash)

		private readonly Vector2[] node = new Vector2[Count * Nodes], speed = new Vector2[Count * Nodes];
		private readonly float[] aim = new float[Count], grip = new float[Count];
		private readonly Vector2[] sent = new Vector2[Count], sentWay = new Vector2[Count], work = new Vector2[Count];
		private readonly int[] busy = new int[Count];                // ticks since a claw was sent: 0 not at all
		private readonly bool[] comes = new bool[Count], works = new bool[Count];
		private int clock, turn;
		private Point last = new(-1, -1);
		private bool set, seen;

		public bool Ready => set;

		/// <summary>Whoever hides the accessory still sees an arm that does something.</summary>
		private bool Shows(int arm) => seen || busy[arm] > 0 || works[arm];

		public void Forget() {
			set = false;
			Array.Clear(busy);
			Array.Clear(works);
		}

		public Vector2 Node(int arm, int k) => node[arm * Nodes + k];
		public float Aim(int arm) => aim[arm];
		public float Grip(int arm) => grip[arm];
		public bool Works(int arm) => works[arm];

		/// <summary>How hard a point is drawn to its place, from the pack (0) to the claw (1), and how much of its speed it keeps a tick.</summary>
		private static float Pull(float along) => MathHelper.Lerp(0.42f, 0.036f, MathF.Pow(along, 0.62f));
		private static float Keeps(float along) => MathHelper.Lerp(0.56f, 0.885f, MathF.Pow(along, 0.6f));

		private static Vector2 Turned(Player player, float x, float y) => new(x * player.direction, y * player.gravDir);

		/// <summary>Where an arm leaves the pack.</summary>
		private static Vector2 Socket(Player player, int arm) => player.Center + Turned(player, -11f, arm == 0 ? -9f : -2f);

		/// <summary>Where an arm's claw is when it has nothing to do: 0 ahead over the head, 1 behind the shoulder. The same on every side: what it spears is reckoned from here.</summary>
		public static Vector2 Resting(Player player, int arm) => player.Center + (arm == 0 ? Turned(player, 38f, -46f) : Turned(player, -34f, -58f));

		/// <summary>This tick a claw is at <paramref name="at"/>, pointing along <paramref name="way"/>, on its way out (or back).</summary>
		internal void Send(int arm, Vector2 at, Vector2 way, bool goesOut) {
			if (arm is >= 0 and < Count) {
				(sent[arm], sentWay[arm], busy[arm], comes[arm]) = (at, way, 3, goesOut);
			}
		}

		/// <summary>Which arm goes to which tile: a block or a tool is the arm's on that side; walls, laid faster than one can, are both arms', each new one the other's.</summary>
		private void Share(Player player, Point tile, bool both) {
			if (tile.X < 0) {
				works[0] = works[1] = false;
				last = tile;
				return;
			}
			Vector2 place = new(tile.X * 16f + 8f, tile.Y * 16f + 8f);
			if (!both) {
				int arm = (place.X - player.Center.X) * player.direction < -8f ? 1 : 0;
				if (busy[arm] > 0) {
					arm ^= 1;
				}
				works[arm] = true;
				works[arm ^ 1] = false;
				work[arm] = place;
			}
			else {
				if (tile != last) {
					turn ^= 1;
					work[turn] = place;
					works[turn] = true;
				}
				if (!works[turn ^ 1]) {
					work[turn ^ 1] = place;
					works[turn ^ 1] = true;
				}
			}
			last = tile;
		}

		/// <summary>One tick on, their wearer where they are now; <paramref name="tile"/>: what they mine or build at (-1: nothing), <paramref name="both"/>: with both arms; <paramref name="show"/>: at rest,
		/// too.</summary>
		internal void Tick(Player player, Point tile, bool show = true, bool both = false) {
			clock++;
			seen = show;
			Share(player, tile, both);
			for (int i = 0; i < Count; i++) {
				Vector2 root = Socket(player, i), rest = Resting(player, i), goal, lead, before, way;
				float open, turnBy = 0.22f, firm = 0f;                           // firm: how closely it is held to the curve, whatever it weighs
				if (busy[i] > 0) {
					busy[i]--;
					(goal, way) = (sent[i], sentWay[i]);
					float length = Vector2.Distance(root, goal);
					lead = Vector2.Lerp(root + (rest - root) * 0.8f, root + (goal - root) * 0.33f, MathHelper.Clamp((length - 60f) / 160f, 0f, 0.8f));
					before = goal - way * Math.Min(length * 0.42f, 90f);
					(firm, open, turnBy) = (0.9f, comes[i] ? 0f : 0.8f, 0.8f);
				}
				else if (works[i]) {
					Vector2 place = work[i];
					way = (place - rest).SafeNormalize(Vector2.UnitX);
					float knock = MathF.Abs(MathF.Sin(clock * (both ? 0.3f : 0.42f) + i * MathHelper.PiOver2));              // it hammers away; two of them by turns
					goal = place - way * (13f + 9f * knock);
					float length = Vector2.Distance(root, goal);
					lead = root + (rest - root) * 0.7f;
					before = goal - way * Math.Min(length * 0.4f, 60f);
					(firm, open, turnBy) = (0.5f, 0.35f + 0.65f * knock, 0.5f);
				}
				else {
					// 0 up its wearer's back and over their head; 1 out behind, up and round again: each comes in behind its claw, which looks ahead
					float sway = MathF.Sin(clock / 41f + i * 2.1f), nod = MathF.Sin(clock / 29f + i * 1.3f);
					goal = rest + new Vector2(sway * 5f, nod * 3.5f);
					lead = root + (i == 0 ? Turned(player, -9f, -49f) : Turned(player, -47f, 5f));
					before = goal + (i == 0 ? Turned(player, -23f, -33f) : Turned(player, -34f, -7f)) + new Vector2(0f, MathF.Sin(clock / 53f + i) * 5f);
					way = Turned(player, 1f, (i == 0 ? 0.42f : 0.12f) + 0.12f * nod);
					open = 0.45f + 0.45f * MathF.Sin(clock / 23f + i * 2.4f);
				}
				grip[i] += (open - grip[i]) * 0.3f;
				int first = i * Nodes;
				Vector2 across = new Vector2(root.Y - goal.Y, goal.X - root.X).SafeNormalize(Vector2.UnitY);
				for (int k = 0; k < Nodes; k++) {
					float t = k / (float)(Nodes - 1), s = 1f - t;
					Vector2 want = root * (s * s * s) + lead * (3f * s * s * t) + before * (3f * s * t * t) + goal * (t * t * t);
					if (busy[i] == 0) {
						want += across * (MathF.Sin(t * 6.5f - clock / 12f + i * 1.9f) * 7f * t * s);
					}
					ref Vector2 p = ref node[first + k], v = ref speed[first + k];
					if (!set || !float.IsFinite(p.X + p.Y + v.X + v.Y) || Vector2.DistanceSquared(p, want) > 900f * 900f) {
						(p, v) = (want, Vector2.Zero);                              // the first tick, or they are somewhere else altogether
						continue;
					}
					Vector2 was = p;
					v = (v + (want - p) * Pull(t)) * Keeps(t);
					p += v;
					Vector2 off = p - want;
					float far = off.Length(), most = MostTrail * t + 2f;
					if (far > most) {
						p = want + off * (most / far);
					}
					if (firm > 0f) {
						p = Vector2.Lerp(p, want, busy[i] > 0 ? MathHelper.Lerp(0.85f, 1f, t) : firm);
						v = (p - was) * 0.7f;                                            // it is let go with the speed it has
						float fast = v.Length();
						if (fast > 14f) {
							v *= 14f / fast;
						}
					}
				}
				node[first] = root;
				speed[first] = Vector2.Zero;
				if (busy[i] == 0 && !works[i]) {                                  // its claw looks where its cable swings, too
					Vector2 drawn = speed[first + Nodes - 1] - player.velocity;
					way += new Vector2(0f, MathHelper.Clamp(drawn.Y * 0.05f, -0.5f, 0.5f));
				}
				float facing = MathF.Atan2(way.Y, way.X);
				aim[i] = set && float.IsFinite(aim[i]) ? MathHelper.WrapAngle(aim[i] + MathHelper.WrapAngle(facing - aim[i]) * turnBy) : facing;
			}
			set = true;
		}

		// --- drawn ---

		private static Vector2 Snap(Vector2 v) => new(MathF.Round(v.X * 0.5f) * 2f, MathF.Round(v.Y * 0.5f) * 2f);

		/// <summary>The cable between two of its points, <paramref name="s"/> of <see cref="Bends"/> bits along.</summary>
		private Vector2 Along(int first, int k, int s) =>
			Vector2.CatmullRom(node[first + Math.Max(0, k - 1)], node[first + k], node[first + k + 1], node[first + Math.Min(Nodes - 1, k + 2)], s / (float)Bends);

		/// <summary>
		/// Lays arm <paramref name="i"/> into <paramref name="cache"/>: <paramref name="pivot"/>, their wearer's place in the world, is <paramref name="at"/> on the screen, and the art's 2 px grid goes through
		/// it. <paramref name="shine"/> 0..1: how much of them is to be seen at all.
		/// </summary>
		internal void Lay(List<DrawData> cache, int i, Vector2 at, Vector2 pivot, float shine, int shader, Texture2D cable, Texture2D claw) {
			if (!set || shine <= 0f || !Shows(i)) {
				return;
			}
			int first = i * Nodes, laid = 0;
			Vector2 last = node[first];
			float whole = 0f;
			for (int k = 0; k < Nodes - 1; k++) {
				for (int s = 1; s <= Bends; s++) {
					Vector2 q = Along(first, k, s);
					whole += Vector2.Distance(q, last);
					last = q;
				}
			}
			if (!(whole > 1f) || whole > 3000f) {
				return;
			}
			int pieces = (int)(whole / R.CableStep), hang = R.CablePhases - pieces % R.CablePhases;
			float carried = whole - pieces * R.CableStep;
			last = node[first];
			for (int k = 0; k < Nodes - 1 && laid < MostPieces; k++) {
				Color light = Light(node[first + k], shine);
				for (int s = 1; s <= Bends && laid < MostPieces; s++) {
					Vector2 q = Along(first, k, s), step = q - last;
					float length = step.Length();
					if (!(length > 0.01f)) {
						continue;
					}
					Vector2 way = step / length;
					int turn = (int)MathF.Round(MathF.Atan2(way.Y, way.X) / MathF.PI * R.CableTurns);
					bool back = turn < 0 || turn >= R.CableTurns;
					turn = (turn % R.CableTurns + R.CableTurns) % R.CableTurns;
					while (carried <= length && laid < MostPieces) {
						Vector2 p = at + Snap(last + way * carried - pivot) - new Vector2(R.CableCell * 0.5f);
						int stripe = (laid + hang) % R.CablePhases, phase = back ? (R.CablePhases - stripe) % R.CablePhases : stripe;
						cache.Add(new DrawData(cable, p, new Rectangle(turn * R.CablePitch, phase * R.CablePitch, R.CableCell, R.CableCell), light) { shader = shader });
						laid++;
						carried += R.CableStep;
					}
					carried -= length;
					last = q;
				}
			}
			Vector2 end = node[first + Nodes - 1];
			cache.Add(new DrawData(claw, at + Snap(end - pivot) - new Vector2(R.ClawCell * 0.5f), ClawCellOf(aim[i], grip[i]), Light(end, shine)) { shader = shader });
		}

		private static Color Light(Vector2 at, float shine) {
			if (Main.dedServ) {
				return Color.White * shine;                               // the test bed: a server has no light
			}
			Point tile = at.ToTileCoordinates();
			return (TileSafety.InWorld(tile.X, tile.Y, 0) ? Lighting.GetColor(tile.X, tile.Y) : Color.White) * shine;
		}

		/// <summary>The claw's picture for a direction and how far it is open (0 shut .. 1).</summary>
		public static Rectangle ClawCellOf(float angle, float open) {
			int n = ((int)MathF.Round(angle / MathHelper.TwoPi * R.ClawAims) % R.ClawAims + R.ClawAims) % R.ClawAims;
			int cell = Math.Clamp((int)MathF.Round(open * (R.ClawGrips - 1)), 0, R.ClawGrips - 1) * R.ClawAims + n;
			return new Rectangle(cell % R.ClawColumns * R.ClawPitch, cell / R.ClawColumns * R.ClawPitch, R.ClawCell, R.ClawCell);
		}
	}

	/// <summary>The arms behind whoever wears them, under the pack they come out of (vanilla draws that: the back equip); dyed with it.</summary>
	public sealed class ReassemblersLayer : PlayerDrawLayer
	{
		private const string Folder = "Cogpunk/Content/Bosses/LethalLearningMechanism/Reassemblers/";
		private static Asset<Texture2D> cable, claw;

		public override void Load() {
			cable = DepthLayers.RequestOptional(Folder + "ReassemblerCable");
			claw = DepthLayers.RequestOptional(Folder + "ReassemblerClaw");
		}

		public override void Unload() => cable = claw = null;

		public override Position GetDefaultPosition() => new BeforeParent(PlayerDrawLayers.BackAcc);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && !player.dead && !player.isDisplayDollOrInanimate && player.GetModPlayer<ReassemblersPlayer>().Arms.Ready;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (cable?.IsLoaded != true || claw?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			ReassemblerArms arms = player.GetModPlayer<ReassemblersPlayer>().Arms;
			Vector2 at = drawInfo.Position - Main.screenPosition;
			at = new Vector2(MathF.Floor(at.X), MathF.Floor(at.Y));
			float shine = drawInfo.colorArmorBody.A / 255f;                  // whoever can't be seen: neither can they
			for (int i = 0; i < ReassemblerArms.Count; i++) {
				arms.Lay(drawInfo.DrawDataCache, i, at, player.position, shine, drawInfo.cBack, cable.Value, claw.Value);
			}
		}
	}
}

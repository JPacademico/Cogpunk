using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>
	/// The Lethal Learning Mechanism's net: <see cref="Layers"/> columns of <see cref="Rows"/> neurons, wider than a screen (0.88.0, user: "should cover a bigger area so it has more chance to affet multiple
	/// players and not only the targeted one. Improve effects"; five by three before). A few times a signal runs through it from one side to the other: from every neuron one line to the next column fills for
	/// <see cref="Tell"/> ticks, then lightning burns along it for <see cref="Live"/>. The way through is in the meshes, and every pass has others.
	/// <para>One projectile: <c>ai[0]</c> the number everything about it is worked out from, on every side; <c>ai[1]</c> how many passes; <c>ai[2]</c> 0 to 2, how quick. Of its <see cref="Edges"/> lines only
	/// those by a player are looked at closely for a hit. It is electric: it shocks (<c>Content/Electric</c>).</para>
	/// </summary>
	public sealed class SynapseNet : CogpunkProjectile, IMindShot, IBlastProjectile
	{
		public const int Layers = 9, Rows = 5, Nodes = Layers * Rows, Edges = (Layers - 1) * Rows, MostPasses = 5;
		public const float ApartX = 236f, ApartY = 194f, Stray = 34f, Wide = 18f;
		public const float HalfWide = ApartX * (Layers - 1) * 0.5f, HalfTall = ApartY * (Rows - 1) * 0.5f;
		public const int Wake = 24, Live = 14, After = 4, Fade = 18, Ripple = 3;
		private static readonly Color deep = new(4, 155, 157), light = new(7, 249, 248), pale = new(220, 250, 242), bolt = new(20, 170, 235);

		private readonly Vector2[] node = new Vector2[Nodes];
		private readonly byte[] into = new byte[MostPasses * Edges];                       // the row each line of each pass goes to
		private bool woven;

		public static int Tell(int pace) => pace switch { 0 => 42, 1 => 37, _ => 32 };
		private static int Pass(int pace) => Tell(pace) + Live + After;
		public static int Ticks(int passes, int pace) => Wake + passes * Pass(pace) + Ripple * (Layers - 2) + Fade;

		private int Passes => Math.Clamp((int)Projectile.ai[1], 1, MostPasses);
		private int Pace => (int)Projectile.ai[2];
		private int Age => (int)Projectile.localAI[0];

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricShot[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1700;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 24;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Ticks(MostPasses, 0);
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		private float Roll(int k) => MindArt.Hash(k, (int)Projectile.ai[0]);

		private void Weave() {
			for (int k = 0; k < Nodes; k++) {
				node[k] = new Vector2((k / Rows - (Layers - 1) * 0.5f) * ApartX + (Roll(k * 2) - 0.5f) * 2f * Stray, (k % Rows - (Rows - 1) * 0.5f) * ApartY + (Roll(k * 2 + 1) - 0.5f) * 2f * Stray);
			}
			for (int k = 0; k < into.Length; k++) {
				// to a neighbour's row, now and then two away: a line as steep as that has the widest mesh beside it
				int row = k % Edges % Rows, step = (int)(Roll(300 + k) * 7f) switch { 0 or 1 => -1, 2 or 3 => 1, 4 => -2, 5 => 2, _ => 0 };
				into[k] = (byte)Math.Clamp(row + step, 0, Rows - 1);
			}
			woven = true;
		}

		private bool Back(int pass) => MindArt.Hash(pass + 900, (int)Projectile.ai[0]) > 0.5f;

		/// <summary>Line <paramref name="edge"/> of a pass, from the column the signal comes from.</summary>
		private void Ends(int pass, int edge, out Vector2 a, out Vector2 b) {
			int gap = edge / Rows, row = edge % Rows, to = into[pass * Edges + edge];
			bool back = Back(pass);
			int first = back ? Layers - 1 - gap : gap, next = back ? first - 1 : first + 1;
			a = Projectile.Center + node[first * Rows + row];
			b = Projectile.Center + node[next * Rows + to];
		}

		/// <summary>Ticks into its pass for the lines of one gap (each a little later than the one before): the pass, and the tick; -1 between them.</summary>
		private int Clock(int gap, int age, out int pass) {
			int t = age - Wake - gap * Ripple, one = Pass(Pace);
			pass = t < 0 ? 0 : t / one;
			return t < 0 || pass >= Passes ? -1 : t % one;
		}

		public override void AI() {
			if (!woven) {
				Weave();
			}
			Projectile.velocity = Vector2.Zero;
			if (++Projectile.localAI[0] >= Ticks(Passes, Pace)) {
				Projectile.Kill();
				return;
			}
			if (Main.dedServ) {
				return;
			}
			int age = Age, tell = Tell(Pace), t = Clock(0, age, out _);
			Vector2 ear = Main.LocalPlayer.Center;
			if (age == 2) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.2f, Volume = 0.6f }, ear);
			}
			if (t == 1) {
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = 0.5f, Volume = 0.7f, MaxInstances = 3 }, ear);
			}
			else if (t == tell) {
				SoundEngine.PlaySound(SoundID.Item122 with { Pitch = 0.45f, Volume = 0.7f, MaxInstances = 3 }, ear);
				SoundEngine.PlaySound(SoundID.Thunder with { Pitch = 0.6f, Volume = 0.35f, Type = SoundType.Sound, MaxInstances = 2 }, ear);
			}
			for (int e = 0; e < Edges; e++) {
				int c = Clock(e / Rows, age, out int pass);
				if (c == tell) {
					Ends(pass, e, out _, out Vector2 b);
					MindSparks.Burst(b, 5, 3.6f, light);
				}
				if (c >= tell && c < tell + Live && (e + age) % 3 == 0) {
					Ends(pass, e, out Vector2 a, out Vector2 b);
					Lighting.AddLight(Vector2.Lerp(a, b, 0.5f), 0.1f, 0.75f, 0.9f);
				}
			}
			for (int k = age % 5; k < Nodes; k += 5) {
				Lighting.AddLight(Projectile.Center + node[k], 0.05f, 0.45f, 0.45f);
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (!woven) {
				return false;
			}
			int age = Age, tell = Tell(Pace);
			for (int e = 0; e < Edges; e++) {
				int t = Clock(e / Rows, age, out int pass);
				if (t < tell || t >= tell + Live) {
					continue;
				}
				Ends(pass, e, out Vector2 a, out Vector2 b);
				if (SwingPose.CapsuleHitsRect(a, b, Wide * 0.5f, targetHitbox)) {
					return true;
				}
			}
			return false;
		}

		public void Foresee(ref WayOut room, int from, int to) {
			if (!woven) {
				return;
			}
			int age = Age, tell = Tell(Pace), one = Pass(Pace);
			for (int gap = 0; gap < Layers - 1; gap++) {
				int start = Wake + gap * Ripple + tell;
				for (int pass = Math.Max(0, (age + from - start - Live) / one); pass < Passes; pass++) {
					int burns = start + pass * one;
					if (burns >= age + to) {
						break;
					}
					for (int row = 0; row < Rows && burns + Live > age + from; row++) {
						Ends(pass, gap * Rows + row, out Vector2 a, out Vector2 b);
						room.Cover(a, b, Wide * 0.5f, Wide * 0.5f);
					}
				}
			}
		}

		/// <summary>A signal, not a shove.</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) => modifiers.Knockback *= 0.3f;

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition, Age);
			}
			return false;
		}

		/// <summary>What a neuron does now: the clock of the lines that leave it, and of those that end in it.</summary>
		private void Pulse(int column, int age, out int leaving, out int coming) {
			leaving = coming = -1;
			Clock(0, age, out int pass);
			int from = Back(Math.Min(pass, MostPasses - 1)) ? Layers - 1 - column : column;
			if (from < Layers - 1) {
				leaving = Clock(from, age, out _);
			}
			if (from > 0) {
				coming = Clock(from - 1, age, out _);
			}
		}

		public void Draw(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, Vector2 screen, int age) {
			if (!woven) {
				Weave();
			}
			int tell = Tell(Pace), end = Ticks(Passes, Pace);
			float there = MathHelper.Clamp(Math.Min(age / (float)Wake, (end - age) / (float)Fade), 0f, 1f);
			// the web that is always there: every neuron and its neighbours, thin and asleep
			for (int n = 0; n < Nodes; n++) {
				Vector2 a = Projectile.Center + node[n] - screen;
				if (n % Rows < Rows - 1) {
					MindArt.Line(sb, a, Projectile.Center + node[n + 1] - screen, 2f, MindArt.Added(deep, 0.10f * there), 0.12f, 0.88f);
				}
				if (n / Rows < Layers - 1) {
					MindArt.Line(sb, a, Projectile.Center + node[n + Rows] - screen, 2f, MindArt.Added(deep, 0.10f * there), 0.10f, 0.90f);
				}
			}
			bool live = false;
			for (int e = 0; e < Edges; e++) {
				int t = Clock(e / Rows, age, out int pass);
				if (t < 0) {
					continue;
				}
				live |= t >= tell - 1 && t < tell + Live;
				if (t >= tell) {
					continue;
				}
				Ends(pass, e, out Vector2 a, out Vector2 b);
				a -= screen;
				b -= screen;
				float k = t / (float)tell, front = Math.Min(1f, k * 1.12f);
				MindArt.Line(sb, a, b, 2f, MindArt.Added(deep, 0.75f * there), 0f, 1f, 6f, 8f, age * 0.6f);                    // the way it will take, from the first tick
				MindArt.Line(sb, a, b, t > tell - 9 ? 6f : 4f, MindArt.Added(deep, 0.75f * there), 0f, front);                  // and the signal running along it
				MindArt.Line(sb, a, b, 2f, MindArt.Added(t > tell - 9 && t % 4 < 2 ? pale : light, 0.95f * there), 0f, front);
				Vector2 head = Vector2.Lerp(a, b, front);
				if (front < 1f) {
					MindArt.Halo(sb, head, 54f, light, 0.55f * there);
					Vector2 h = MindArt.Snap(head);
					MindArt.Fill(sb, h.X - 3f, h.Y - 3f, 6f, 6f, MindArt.Added(pale, there));
				}
			}
			if (live && LightningFx.Open(sb)) {
				try {
					for (int e = 0; e < Edges; e++) {
						int t = Clock(e / Rows, age, out int pass);
						if (t < tell || t >= tell + Live) {
							continue;
						}
						Ends(pass, e, out Vector2 a, out Vector2 b);
						float k = 1f - (t - tell) / (float)Live;
						ArcLook look = ArcLook.Of(bolt, 0.70f + 0.75f * k, e * 7 + pass * 61 + 3);
						look.Sway = 13f;
						look.Wide = 1.4f + k;
						look.Glow = 11f + 12f * k;
						look.Forks = 0.8f * k;
						LightningFx.Arc(sb, a - screen, b - screen, look);
					}
				}
				finally {
					LightningFx.Shut(sb);
				}
			}
			else if (live) {
				for (int e = 0; e < Edges; e++) {                                   // no shader: plain lines
					int t = Clock(e / Rows, age, out int pass);
					if (t >= tell && t < tell + Live) {
						Ends(pass, e, out Vector2 a, out Vector2 b);
						MindArt.Line(sb, a - screen, b - screen, 12f, MindArt.Added(deep, 0.7f));
						MindArt.Line(sb, a - screen, b - screen, 6f, MindArt.Added(light, 0.9f));
						MindArt.Line(sb, a - screen, b - screen, 2f, MindArt.Added(pale, 1f), 0f, 1f, 22f, 4f, age * 9f);
					}
				}
			}
			for (int n = 0; n < Nodes; n++) {
				if (age < Wake && MindArt.Hash(n, 5) * Wake > age) {
					continue;                                                // they come one by one
				}
				Pulse(n / Rows, age, out int leaving, out int coming);
				bool fires = leaving >= tell && leaving < tell + Live || coming >= tell && coming < tell + Live;
				float charge = leaving < 0 || leaving >= tell ? 0f : leaving / (float)tell;
				int frame = fires ? 3 : charge > 0.5f ? 2 : charge > 0f ? 1 : coming >= 0 && coming < tell ? 1 : 0;
				Vector2 at = Projectile.Center + node[n] - screen, p = MindArt.Snap(at) - new Vector2(R.NodeCell * 0.5f);
				MindArt.Halo(sb, at, fires ? 150f : 70f + 40f * charge, fires ? bolt : light, (fires ? 0.75f : 0.16f + 0.34f * charge) * there);
				sb.Draw(MindArt.Node, p, new Rectangle(frame * R.NodePitch, 0, R.NodeCell, R.NodeCell), Color.White * there);
			}
		}
	}
}

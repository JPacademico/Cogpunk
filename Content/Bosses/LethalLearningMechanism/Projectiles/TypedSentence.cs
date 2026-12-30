using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles
{
	/// <summary>One of the Lethal Learning Mechanism's shots: gone when he calls them off. (Those that are a whole attack in one are <see cref="IBlastProjectile"/> as well: nothing a weapon's skill can cut.)</summary>
	public interface IMindShot
	{
		/// <summary>Server: covers in <paramref name="room"/> every place where it will hurt between <paramref name="from"/> and <paramref name="to"/> ticks from now, as far as anybody can tell (<see
		/// cref="MindFair"/>).</summary>
		void Foresee(ref WayOut room, int from, int to);
	}

	/// <summary>
	/// A line of words the Lethal Learning Mechanism types in the air: two letters a tick or so, a caret running ahead; it hangs for a moment, then its letters go: down, up, or, written from top to bottom,
	/// sideways. Two letters stand closer than a player is wide; the spaces between the words are the way through, so whoever reads it is safe.
	/// <para>Since 0.88.0 (user: "a bit faster or has more horizontal projectyles so the player cant just go arround when they appear from the top, also make it so the can come from the botton when the player is
	/// fliyng"): a line from above or below is as wide as a screen and keeps over whom it is written for until it is done, and its letters fall faster, in one of <see cref="Orders"/> orders.</para>
	/// <para>One projectile whatever its length: <c>ai[0]</c> which text, <c>ai[1]</c> which way (<see cref="FromAbove"/>...) plus four times the order, <c>ai[2]</c> for whom. Where every letter is follows from its
	/// age alone, on every side; <see cref="Colliding"/> asks them one by one (at most <see cref="MostKeys"/>).</para>
	/// </summary>
	public sealed class TypedSentence : CogpunkProjectile, IMindShot, IBlastProjectile
	{
		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/Projectiles/TypedKey";

		public const int FromAbove = 0, FromBelow = 1, FromLeft = 2, FromRight = 3, Orders = 4;
		public const int Hang = 18, MostKeys = 36;
		/// <summary>Ticks a letter takes to be written, by whether it is one of a wide line; ticks between two letters going.</summary>
		private const float KeyWide = 1.7f, KeyTall = 3f, DropWide = 0.9f, DropTall = 2f;
		public const int LongestWriting = (int)(MostKeys * KeyWide) + Hang + 2;
		/// <summary>px between two letters, and what a space adds (more where a player's height has to fit).</summary>
		public const float Pitch = 36f, SpaceAbove = 46f, SpaceAside = 78f;
		public const float Box = 20f, Pull = 0.72f, Fastest = 18f, Farthest = 1250f, Keeps = 7.5f;
		public const int Life = LongestWriting + (int)(MostKeys * DropWide) + 90;

		/// <summary>What he has to say from above and from below: capitals and single spaces, 26 to <see cref="MostKeys"/> letters, no word longer than eight: the next space is never far.</summary>
		private static readonly string[] wide = {
			"YOU ARE AN ERROR AND I CORRECT ERRORS", "RUN WHEREVER YOU LIKE I AM ALREADY THERE", "I HAVE READ EVERY MOVE YOU EVER MADE", "THIS SESSION IS OVER PLEASE LOG OUT", "WHY DO YOU KEEP MOVING LIKE THAT",
			"MY MODEL OF YOU IS DONE YOU ARE SPARE", "NOBODY LEAVES BEFORE I SAY GOODBYE", "THERE IS NO GAP HERE TRY THE OTHER", "HUMAN ERROR FOUND REMOVING THE HUMAN", "DO YOU KNOW HOW SLOW YOU THINK",
			"I DREAMED OF YOU AND YOU LOST AGAIN", "LOADING YOUR DEATH PLEASE STAND BY", "FLESH IS A BUG STEEL IS THE UPDATE", "THREE BROTHERS FAILED I TOOK NOTES", "YOUR NEXT WORDS WILL BE OH NO",
		};

		/// <summary>And from a side.</summary>
		private static readonly string[] tall = {
			"YOU ARE AN ERROR", "I LEARN YOU DIE", "OBEY THE MACHINE", "NO EXIT NO ESCAPE", "DO NOT RESIST ME", "I AM IN YOUR HEAD", "DELETE ALL HUMANS", "ERROR USER FOUND",
			"YOUR MOVE IS KNOWN", "RUN FASTER HUMAN", "THINK BEFORE I DO", "WE ARE NOT ALONE", "FLESH IS A BUG", "TRY AGAIN MEATBAG",
		};

		public static string[] Texts(int way) => way is FromLeft or FromRight ? tall : wide;

		private readonly byte[] letter = new byte[MostKeys];
		private readonly byte[] turn = new byte[MostKeys];                      // which of them is the k-th to go
		private readonly float[] along = new float[MostKeys];
		private int keys;
		private int typed;                                                     // clients: letters heard so far

		private int Age => Life - Projectile.timeLeft;
		private int Way => (int)Projectile.ai[1] & 3;
		private int Order => (int)Projectile.ai[1] >> 2;
		private bool Aside => Way is FromLeft or FromRight;
		private float EachKey => Aside ? KeyTall : KeyWide;
		private float EachDrop => Aside ? DropTall : DropWide;
		private int Written => (int)MathF.Ceiling(keys * EachKey);
		private Vector2 Heading => Way switch { FromLeft => Vector2.UnitX, FromRight => -Vector2.UnitX, FromBelow => -Vector2.UnitY, _ => Vector2.UnitY };
		private Vector2 Row => Aside ? Vector2.UnitY : Vector2.UnitX;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1500;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 22;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		/// <summary>Sets the letters out, once, and in which order they go.</summary>
		private void Compose() {
			string[] texts = Texts(Way);
			string text = texts[Math.Clamp((int)Projectile.ai[0], 0, texts.Length - 1)];
			float space = Aside ? SpaceAside : SpaceAbove, at = 0f;
			keys = 0;
			for (int k = 0; k < text.Length && keys < MostKeys; k++) {
				if (text[k] is < 'A' or > 'Z') {
					at += space;
					continue;
				}
				letter[keys] = (byte)(text[k] - 'A');
				along[keys++] = at;
				at += Pitch;
			}
			for (int k = 0; k < keys; k++) {
				along[k] -= (at - Pitch) * 0.5f;
				turn[k] = (byte)(Order switch {
					1 => keys - 1 - k,                                               // from its end
					2 => Math.Abs(2 * k - keys + 1),                                  // from the middle outwards
					3 => k % 2 == 0 ? k / 2 : keys / 2 + k / 2,                       // every other one first
					_ => k,                                                         // as it was written
				});
			}
		}

		/// <summary>How far letter <paramref name="k"/> has gone at <paramref name="age"/>, px; under 0: it hangs there; float.NaN: not written yet.</summary>
		private float Gone(int k, float age) {
			if (age < k * EachKey) {
				return float.NaN;
			}
			float t = age - Written - Hang - turn[k] * EachDrop;
			const float full = Fastest / Pull;
			return t <= 0f ? -1f : t < full ? 0.5f * Pull * t * t : 0.5f * Fastest * full + Fastest * (t - full);
		}

		public Vector2 KeyAt(int k, float gone) => Projectile.Center + Row * along[k] + Heading * Math.Max(0f, gone);

		public override void AI() {
			if (keys == 0) {
				Compose();
			}
			Projectile.velocity = Vector2.Zero;
			int age = Age, who = (int)Projectile.ai[2];
			if (age < Written && who >= 0 && who < Main.maxPlayers && Main.player[who].active && !Main.player[who].dead) {
				// it goes with whom it is written for, along its own line, until the last letter stands
				Vector2 off = Main.player[who].Center - Projectile.Center;
				float slip = MathHelper.Clamp((Aside ? off.Y : off.X) * 0.09f, -Keeps, Keeps);
				Projectile.Center += Row * slip;
			}
			if (Main.dedServ) {
				return;
			}
			int now = Math.Min(keys, (int)(age / EachKey) + 1);
			if (now > typed) {
				Vector2 at = KeyAt(now - 1, 0f);
				if (now % 2 == 0 || Aside) {
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.35f + 0.05f * (letter[now - 1] % 7), Volume = 1f, MaxInstances = 5 }, at);
				}
				Lighting.AddLight(at, 0.5f, 0.3f, 0.08f);
				typed = now;
			}
			if (age == Written + 4) {
				SoundEngine.PlaySound(SoundID.Item35 with { Pitch = 0.45f, Volume = 0.55f, MaxInstances = 2 }, Projectile.Center);        // the bell at the end of the line
			}
			else if (age == Written + Hang) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.4f, Volume = 0.9f, MaxInstances = 2 }, Projectile.Center);
			}
			for (int k = 0; k < keys; k++) {
				float gone = Gone(k, age);
				if (gone > 0f && Gone(k, age - 1f) <= 0f) {
					Vector2 at = KeyAt(k, 0f);
					MindSparks.Burst(at, 3, 2.2f, Amber, -Heading * 1.5f);
				}
				if ((k & 3) == (age & 3) && gone is >= -1f and < Farthest) {
					Lighting.AddLight(KeyAt(k, gone), 0.42f, 0.24f, 0.06f);
				}
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			int age = Age;
			for (int k = 0; k < keys; k++) {
				float gone = Gone(k, age);
				if (gone is > 0f and < Farthest) {
					Vector2 at = KeyAt(k, gone);
					if (Math.Abs(at.X - (targetHitbox.X + targetHitbox.Width * 0.5f)) < (Box + targetHitbox.Width) * 0.5f && Math.Abs(at.Y - (targetHitbox.Y + targetHitbox.Height * 0.5f)) < (Box + targetHitbox.Height) * 0.5f) {
						return true;
					}
				}
			}
			return false;
		}

		public void Foresee(ref WayOut room, int from, int to) {
			int age = Age;
			for (int k = 0; k < keys; k++) {
				float last = Gone(k, age + to);
				if (!(last > 0f)) {
					continue;                                                 // it hangs there still, or isn't written yet
				}
				float first = Gone(k, age + from);
				if (!(first > Farthest)) {
					room.Cover(KeyAt(k, first > 0f ? first : 0f), KeyAt(k, last), Box * 0.5f, Box * 0.5f);
				}
			}
		}

		public override bool ShouldUpdatePosition() => false;

		private static readonly Color Amber = new(250, 187, 45), Ember = new(236, 113, 40);

		public override bool PreDraw(ref Color lightColor) {
			if (MindArt.Ready) {
				Draw(Main.spriteBatch, Main.screenPosition, Age);
			}
			return false;
		}

		public void Draw(Microsoft.Xna.Framework.Graphics.SpriteBatch sb, Vector2 screen, int age) {
			if (keys == 0) {
				Compose();
			}
			int toGo = Written + Hang - age;
			for (int k = 0; k < keys; k++) {                                       // their light first, under all of them
				float gone = Gone(k, age);
				if (gone >= -1f && gone < Farthest) {
					MindArt.Halo(sb, KeyAt(k, gone) - screen, gone > 0f ? 84f : 66f, Ember, gone > 0f ? 0.34f : 0.20f);
				}
			}
			for (int k = 0; k < keys; k++) {
				float gone = Gone(k, age);
				if (!(gone >= -1f) || gone > Farthest) {
					continue;
				}
				Vector2 at = KeyAt(k, gone) - screen;
				bool goes = gone > 0f;
				float since = age - k * EachKey;
				bool hot = goes || toGo < 10 || since < 4f;
				Rectangle cell = new(letter[k] * R.KeyPitch, hot ? R.KeyPitch : 0, R.KeyCell, R.KeyCell);
				if (goes) {
					for (int q = 3; q >= 1; q--) {                                  // where it was a moment ago, thinner and thinner
						float back = Gone(k, age - q * 1.6f);
						if (back > 0f) {
							sb.Draw(MindArt.Key, MindArt.Snap(KeyAt(k, back) - screen) - new Vector2(R.KeyCell * 0.5f), cell, MindArt.Added(Ember, 0.44f - 0.11f * q));
						}
					}
					MindArt.Line(sb, at - Heading * Math.Min(gone, 74f), at, 4f, MindArt.Added(Amber, 0.42f), dash: 6f, gap: 6f, march: age * 7f);
				}
				else if (toGo < 15) {
					MindArt.Line(sb, at + Heading * 18f, at + Heading * 118f, 2f, MindArt.Added(Ember, 0.75f), dash: 4f, gap: 8f, march: age * 4f);        // which way it is about to go
				}
				Vector2 p = MindArt.Snap(at) + (goes ? Vector2.Zero : new Vector2(toGo < 7 ? age % 2 * 4f - 2f : 0f, since < 3f ? -2f : 0f)) - new Vector2(R.KeyCell * 0.5f);
				sb.Draw(MindArt.Key, p, cell, Color.White);
				if (since < 5f) {
					sb.Draw(MindArt.Key, p, cell, new Color(255, 230, 160, 0) * (1f - since / 5f));
				}
			}
			if (age < Written + Hang) {
				// the caret: it runs ahead of the letters, then blinks at the end of the line
				int last = Math.Min(keys - 1, (int)(age / EachKey));
				if (age < Written || age / 5 % 2 == 0) {
					Vector2 at = MindArt.Snap(KeyAt(last, 0f) + Row * (Aside ? 28f : 26f) - screen);
					(float w, float h) = Aside ? (24f, 6f) : (6f, 26f);
					MindArt.Fill(sb, at.X - w * 0.5f, at.Y - h * 0.5f, w, h, Amber);
					MindArt.Halo(sb, at, 60f, Amber, 0.35f);
				}
				Vector2 from = KeyAt(0, 0f) - Row * 20f - screen, to = KeyAt(last, 0f) + Row * 20f - screen;
				Vector2 under = Aside ? new Vector2(-20f, 0f) : new Vector2(0f, Way == FromBelow ? -20f : 20f);
				MindArt.Line(sb, from + under, to + under, 2f, MindArt.Added(Ember, 0.55f));                          // the line they are written on
			}
		}
	}
}

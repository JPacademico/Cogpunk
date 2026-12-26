using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using R = Cogpunk.Content.DisposalFacility.Boss.SalamancerRigData;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's back plates, what they pay for, and her last charge (0.77.0, user: "salamancer should have a new iddle mechanic: during the fight the scale
	/// plates on her back should light up one at a time every second, once all light up she gains 5% of her max health as shield and perform one of the two
	/// attacks (laser or shout bullet hell waves)" ... "at 50% health her iddle scales should light faster (one every 0.6s)").
	/// <para><b>The meter</b> (<see cref="lit"/>, <see cref="litClock"/>): fourteen plates, from her tail's end to her nape. It fills through everything she does but
	/// the two attacks it pays for, the turn at half her life and her last charge (<see cref="Filling"/>); every side counts, the server's count goes with
	/// every message about her. Full, she has a shield at once (<see cref="GainShield"/>) and, as soon as she stands on both feet, one of the two (<see
	/// cref="Unleash"/>), which spends it plate by plate (<see cref="Burning"/>).</para>
	/// <para><b>The last charge</b> (user: "she should start to charge a devastating concentrated atomic laser for 8 seconds if not killed
	/// she should let out the laser upwards killing intantly any players on the fight ... during this attack her back scales should slowly activate to
	/// demonstrate charge level (disable the other idle light up effects during this, as it is a final special attack)"): <see cref="CriticalTicks"/> ticks, from <see
	/// cref="CriticalAt"/> of her life on (0.78.0, user: "make so she uses at 5% max health instead"; 0.77.0: at a tenth, open to half as much damage again). She takes
	/// what she always takes. Whoever is in the hall when it goes off dies by their own client's hand (<see cref="SalamancerVictim"/>). Whoever is left, or comes
	/// back, has <see cref="CriticalAgain"/> ticks of her ordinary self before she tries once more. As her sun falls in on itself time all but stops for everybody in the hall
	/// (0.79.0, user: "add a brief slom mo before the omega laser comes out"; <see cref="HoldBreath"/>).</para>
	/// </summary>
	public partial class Salamancer
	{
		public const int PlateTicks = 60, PlateTicksMeltdown = 36, PlateCome = 10;      // user: "one at a time every second"; "one every 0.6s"
		public const float ShieldShare = 0.05f, ShieldCapShare = 0.10f;
		public const int CriticalTicks = 8 * 60, CriticalBeam = 156, CriticalRest = 76, CriticalLast = 44;
		public const int CriticalAgain = 10 * 60;
		public const float CriticalWave = 120f;

		private int PlateLen => meltdown ? PlateTicksMeltdown : PlateTicks;

		/// <summary>What her shield may come to: two fillings of it.</summary>
		public int ShieldCap => Math.Max(1, (int)(NPC.lifeMax * ShieldCapShare));

		public int Shield => shield;

		/// <summary>Her plates fill as she goes on with whatever she does.</summary>
		private bool Filling => CurrentPhase is Phase.Walk or Phase.Sweep or Phase.Bite or Phase.Burp or Phase.Dive;

		/// <summary>Every side, once a tick.</summary>
		private void FillPlates() {
			if (!Filling || lit >= R.Plates || ++litClock < PlateLen) {
				return;
			}
			litClock = 0;
			lit++;
			if (!Main.dedServ) {
				PlateMoment(lit);
			}
			if (IsAuthority && lit >= R.Plates) {
				GainShield();
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server: a twentieth of all her life, over what she has left of the last one.</summary>
		private void GainShield() {
			shield = Math.Min(ShieldCap, shield + Math.Max(1, (int)(NPC.lifeMax * ShieldShare)));
			NPC.netUpdate = true;
		}

		/// <summary>Every side, after a hit took its life: her shield takes it first (the life goes back on every side alike, as Bezorro's and Horacio's: vanilla
		/// asks before it looks whether she is dead, decompiled <c>NPC.StrikeNPC</c>). True when none of it reached her.</summary>
		private bool ShieldTakes(NPC.HitInfo hit) {
			if (shield <= 0 || hit.Damage <= 0 || hit.InstantKill) {
				return false;
			}
			int taken = Math.Min(hit.Damage, shield);
			shield -= taken;
			NPC.life = Math.Min(NPC.lifeMax, NPC.life + taken);
			if (!Main.dedServ) {
				ShieldStruck(shield <= 0);
			}
			if (IsAuthority) {
				NPC.netUpdate = true;
			}
			return taken >= hit.Damage;
		}

		/// <summary>Server: one of the two her plates pay for; the other one than last time, three times in four.</summary>
		private void Unleash() {
			bool other = !Main.rand.NextBool(4);
			Phase next = lastSpecial == (byte)Phase.Breath ? other ? Phase.Shout : Phase.Breath : lastSpecial == (byte)Phase.Shout ? other ? Phase.Breath : Phase.Shout
				: Main.rand.NextBool() ? Phase.Breath : Phase.Shout;
			lastSpecial = (byte)next;
			upward = Main.rand.NextBool();
			Begin(next);
		}

		/// <summary>How many of her plates burn now, from the tail's end up; what is over a whole number is how far the next one has come (0 to <see
		/// cref="SalamancerRigData.Plates"/>). The same on every side: it is what is drawn.</summary>
		public float Burning {
			get {
				if (NPC.IsABestiaryIconDummy) {
					return R.Plates;
				}
				float t = Timer;
				switch (CurrentPhase) {
					case Phase.Breath: {
						float fire = t - ChargeTicks;
						return R.Plates * MathHelper.Clamp(1f - fire / FireTicks, 0f, 1f);
					}
					case Phase.Shout:
						return R.Plates * MathHelper.Clamp(1f - (t - ShoutWarn) / (ShoutParts * ShoutPart), 0f, 1f);
					case Phase.Intro:
						return Flare(t - IntroRoar - RoarOut, IntroTicks - t);
					case Phase.Shift:
						return Math.Max(Filled, Flare(t - StaggerTicks - RoarOut, ShiftTicks - t));
					case Phase.Critical:
						return t < CriticalTicks ? R.Plates * Math.Max(0f, t) / CriticalTicks : R.Plates * MathHelper.Clamp((CriticalTicks + CriticalBeam - t) / 40f, 0f, 1f);
					case Phase.Leave:
						return 0f;
					case Phase.Dying: {
						int f = Part(DyingLens, (int)t, out _);
						return f < R.MeltFrame ? DyingPlates[Math.Min(f, DyingPlates.Length - 1)] * R.Plates : 0f;
					}
					default:
						return hidden || Sunk ? 0f : Filled;
				}
			}
		}

		private static readonly float[] DyingPlates = { 1f, 0f, 0.7f, 0f, 0.45f, 1f, 1f, 1f, 1f };

		private float Filled => lit <= 0 ? 0f : lit - 1f + Math.Min(1f, (litClock + 1f) / PlateCome);

		/// <summary>All of them in a rush from the tail up, and out again as it ends.</summary>
		private static float Flare(float since, float left) => since < 0f ? 0f : R.Plates * MathHelper.Clamp(Math.Min(since / 12f, left / 30f), 0f, 1f);

		// --- the last charge ---

		/// <summary>Server, once a tick: a twentieth of her life is left: whatever she is at, she drops it (from the air or out of the sludge she comes down first).</summary>
		private void WatchLife() {
			if (critRest > 0) {
				critRest--;
				return;
			}
			if (NPC.life > NPC.lifeMax * CriticalAt || NPC.life <= 0 || Grabbing || InLeap || CurrentPhase is not (Phase.Walk or Phase.Sweep or Phase.Bite or Phase.Breath or Phase.Burp or Phase.Shout)) {
				return;
			}
			meltdown = true;
			shield = 0;
			Begin(Phase.Critical);
		}

		private int critRest;                                      // server: she has just let it go, and somebody is still there

		/// <summary>Whether <paramref name="player"/> is in this fight: in her hall, or, away from it, near her.</summary>
		private bool InFight(Player player) => FacilitySystem.InHall(NPC.Center, 8) ? FacilitySystem.InHall(player.Center, 6) : Vector2.DistanceSquared(player.Center, NPC.Center) <= 120f * 16f * 120f * 16f;

		/// <summary>Her last light has reached this player (every side; their own client acts on it).</summary>
		public bool Consumes(Player player) {
			float since = CurrentPhase == Phase.Critical ? Timer - CriticalTicks : -1f;
			return since >= 0f && since < CriticalBeam && InFight(player) && Vector2.Distance(player.Center, NPC.Center) <= (since + 1f) * CriticalWave;
		}

		private void RunCritical() {
			NPC.velocity.X *= 0.7f;
			Settle();
			int left = CriticalTicks - (int)Timer;                   // 0.79.0 (user: "add a brief slom mo before the omega laser comes out"): as before her breath
			if (left > SlowLead) {
				heldBreath = false;
			}
			else if (left > 0 && !heldBreath) {
				heldBreath = true;
				HoldBreath();
			}
			if (!IsAuthority) {
				return;
			}
			if (Timer == CriticalTicks) {
				NPC.netUpdate = true;
			}
			if (Timer >= CriticalTicks + CriticalBeam + CriticalRest) {
				critRest = CriticalAgain;
				Begin(Phase.Walk);
			}
		}

		/// <summary>How she moves through it (0.80.0, user: "improve smoothness for the salamancer charging frames for the omega laser (for her movements, the laser is already
		/// perfect)"): she sags as everything goes out; heaves her head up in <see cref="HeaveTicks"/>; stands under her sun for <see cref="HoldBreaths"/> breaths, each quicker
		/// than the one before; swells with the last of it, a new picture every two ticks once time stands still; is slammed down by the light, holds on under it, and slumps.</summary>
		private int CriticalFrame(int t) {
			if (t < SagTicks) {
				return R.Sink + Part(SagLens, t, out _);
			}
			if (t < SagTicks + HeaveTicks) {
				return R.Rise + (t - SagTicks) * R.RiseFrames / HeaveTicks;
			}
			if (t < CriticalTicks - CriticalLast) {
				float p = (t - SagTicks - HeaveTicks) / (float)(CriticalTicks - CriticalLast - SagTicks - HeaveTicks);
				return R.Hold + (int)(HoldBreaths * R.HoldFrames * p * (2f + p) / 3f) % R.HoldFrames;
			}
			if (t < CriticalTicks) {
				return R.Gather + Part(GatherLens, t - CriticalTicks + CriticalLast, out _);
			}
			t -= CriticalTicks;
			if (t < CriticalBeam) {
				return t < SlamTicks ? R.Burst + Part(SlamLens, t, out _) : R.Fire + (t - SlamTicks) / 3 % R.FireFrames;
			}
			return R.Slump + Part(SlumpLens, t - CriticalBeam, out _);
		}

		private const int SagTicks = 30, HeaveTicks = 96, HoldBreaths = 6, SlamTicks = 7;
		// the last length of each never ends
		private static readonly int[] SagLens = { 3, 3, 4, 4, 5, 5, 100000 }, GatherLens = { 5, 5, 4, 4, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2, 100000 }, SlamLens = { 2, 2, 100000 },
			SlumpLens = { 3, 3, 3, 3, 3, 3, 3, 3, 3, 9, 9, 8, 5, 5, 5, 4, 100000 };
	}
}

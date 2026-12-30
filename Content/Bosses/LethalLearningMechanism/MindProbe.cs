using System;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// One of the Lethal Learning Mechanism's probes (0.89.0, user: "make so he summons 2 probes every 10% health lost and he also start the fight with 2 probes"): the Destroyer's Probe as he builds it, with its life,
	/// its armor, its laser's damage and its heart (decompiled 1.4.4, NPC 139), and with manners of its own: it hurts nobody by touching them, as he doesn't, and it asks before it shoots.
	/// <para>It floats over one player (<see cref="NPC.target"/>, shared out by him: .Probes.cs), at a place that goes slowly round, clear of the others. When he says so it stops, a line goes from it to whom it means
	/// and after them, stands still for a moment, and a shot follows (<see cref="MindProbeShot"/>). Whether there is room for one more shot is <see cref="MindFair"/>'s to say; until there is, the line goes on after
	/// them. While everybody hangs upside down, and in the dark, it only floats. Without him the light in it goes out and it falls.</para>
	/// <para>Sides: the server picks players, moments and lines; the rest follows from <c>ai[]</c> everywhere: state, timer, its place round its player (rad), the way its line stands (rad).</para>
	/// </summary>
	public sealed class MindProbe : StateMachineNPC
	{
		public enum Doing { Comes, Floats, Aims, Falls }

		// docs/balance/bosses.csv: the vanilla Probe's own numbers in Expert (200 life in Classic, 20 defense; its laser is written 22 and lands at 88)
		public const int ExpertLife = 400, Armor = 20, ShotDamage = 44;
		public const int ComeTicks = 34, AimTicks = 46, FixedAt = 30, FallTicks = 54, MostHeldBack = 36;
		public const float ShotSpeed = 13f, Nearest = 110f, Farthest = 660f;
		private const float Lead = 10f, SeatX = 285f, SeatY = 165f, SeatUp = 85f, Personal = 74f;

		private int heldBack;                                                    // the server's own
		private int clock;                                                       // clients
		private float lean;

		public Doing Now => (Doing)State;

		/// <summary>It has nothing better to do.</summary>
		internal bool Free => Now == Doing.Floats && Timer > 30f;

		private ref float Seat => ref NPC.ai[2];
		private ref float Way => ref NPC.ai[3];

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			CogpunkSets.Mechanical[Type] = true;
			CogpunkSets.NeverElite[Type] = true;
			NPCID.Sets.DontDoHardmodeScaling[Type] = true;
			NPCID.Sets.NeedsExpertScaling[Type] = true;                          // vanilla scales nobody who does no contact damage (decompiled NPC.ScaleStats)
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() {
				CustomTexturePath = "Cogpunk/Content/Bosses/LethalLearningMechanism/MindProbe_Bestiary",
			});
		}

		public override void SetDefaults() {
			NPC.width = NPC.height = 32;
			SetExpertStats(ExpertLife, 0, Armor);
			NPC.knockBackResist = 0.6f;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.lavaImmune = true;
			NPC.aiStyle = -1;
			NPC.npcSlots = 0.5f;
			NPC.value = 0f;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Times.NightTime,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		/// <summary>A heart every other time, as the Destroyer's (decompiled <c>NPC.NPCLoot_DropHeals</c>).</summary>
		public override void ModifyNPCLoot(NPCLoot npcLoot) => npcLoot.Add(ItemDropRule.Common(ItemID.Heart, 2));

		public override bool CheckActive() => false;                           // it goes when he does

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		// --- what it does ---

		protected override void UpdateState() {
			if (IsAuthority) {
				NPC.netSpam = Math.Min(NPC.netSpam, LethalLearningMechanismCopy.SoonEnough);
			}
			if (IsAuthority && Now != Doing.Falls && (!MindSystem.TryGet(out LethalLearningMechanism mind) || mind.IsDying || mind.CurrentPhase == LethalLearningMechanism.Phase.Leaving)) {
				ChangeState((int)Doing.Falls);
			}
			Player at = NPC.target is >= 0 and < Main.maxPlayers && Main.player[NPC.target] is { active: true, dead: false } player ? player : null;
			switch (Now) {
				case Doing.Comes:
					NPC.velocity *= 0.93f;
					if (IsAuthority && Timer >= ComeTicks) {
						ChangeState((int)Doing.Floats);
					}
					break;
				case Doing.Floats:
					Float(at, 1f);
					break;
				case Doing.Aims:
					Aim(at);
					break;
				default:
					NPC.velocity = new Vector2(NPC.velocity.X * 0.98f, Math.Min(12f, NPC.velocity.Y + 0.28f));
					if (IsAuthority && Timer >= FallTicks) {
						NPC.StrikeInstantKill();
					}
					break;
			}
			if (!Main.dedServ) {
				Look();
			}
		}

		/// <summary>Every side: over its player, slowly round, clear of the others.</summary>
		private void Float(Player at, float pace) {
			if (at == null) {
				NPC.velocity *= 0.95f;
				return;
			}
			Seat += NPC.whoAmI % 2 == 0 ? 0.011f : -0.011f;
			if (Math.Abs(Seat) > MathHelper.TwoPi) {
				Seat -= Math.Sign(Seat) * MathHelper.TwoPi;
			}
			float bob = MathF.Sin(Timer * 0.06f + NPC.whoAmI) * 9f;
			Vector2 place = at.Center + new Vector2(MathF.Cos(Seat) * SeatX, -SeatUp - Math.Abs(MathF.Sin(Seat)) * SeatY + bob), away = Vector2.Zero;
			foreach (NPC other in Main.ActiveNPCs) {                              // there are twenty at most in a whole fight
				if (other.type == Type && other.whoAmI != NPC.whoAmI) {
					Vector2 off = NPC.Center - other.Center;
					float far = off.Length();
					if (far < Personal) {
						away += far > 1f ? off * ((Personal - far) / far) : new Vector2(NPC.whoAmI > other.whoAmI ? 6f : -6f, 0f);
					}
				}
			}
			Vector2 to = (place - NPC.Center) * 0.055f;
			float most = 9.5f * pace;
			if (to.LengthSquared() > most * most) {
				to = to.SafeNormalize(Vector2.Zero) * most;
			}
			NPC.velocity += (to + away * 0.06f - NPC.velocity) * 0.09f;
		}

		/// <summary>Server: the next shot is its.</summary>
		internal void TakeAim() {
			if (Free) {
				heldBack = 0;
				ChangeState((int)Doing.Aims);
			}
		}

		/// <summary>Server: no shot now (the lights go out, the world turns over).</summary>
		internal void LetBe() {
			if (Now == Doing.Aims) {
				ChangeState((int)Doing.Floats);
			}
		}

		private void Aim(Player at) {
			NPC.velocity *= 0.90f;
			if (!IsAuthority) {
				return;
			}
			if (at == null || !LethalLearningMechanism.ProbesMayFire) {
				LetBe();
				return;
			}
			if ((int)Timer == FixedAt) {
				Vector2 way = (at.Center + at.velocity * Lead - NPC.Center).SafeNormalize(Vector2.UnitY);
				Span<MindStrike> shot = stackalloc MindStrike[1] { MindStrike.Flying(NPC.Center, way * ShotSpeed, MindProbeShot.Half, MindProbeShot.Half, AimTicks - FixedAt, 64) };
				if (!Sees(at) || !MindFair.Allows(shot, 8)) {
					if ((heldBack += 6) > MostHeldBack) {
						LetBe();                                                  // there is no room for it: another time
						return;
					}
					Timer -= 6f;
					NPC.netUpdate = true;
					return;
				}
				Way = MathF.Atan2(way.Y, way.X);
				NPC.netUpdate = true;
			}
			if (Timer >= AimTicks) {
				Vector2 way = new(MathF.Cos(Way), MathF.Sin(Way));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center + way * 14f, way * ShotSpeed, ModContent.ProjectileType<MindProbeShot>(), ExpertStats.HostileProjectile(NPC, ShotDamage), 0f, out _);
				NPC.velocity -= way * 4f;
				ChangeState((int)Doing.Floats);
			}
		}

		/// <summary>Server: nothing solid between them, and neither too near nor too far.</summary>
		internal bool Sees(Player at) {
			float far = Vector2.Distance(at.Center, NPC.Center);
			return far is > Nearest and < Farthest && Collision.CanHitLine(NPC.Center - new Vector2(4f), 8, 8, at.position, at.width, at.height);
		}

		// --- its looks (clients) ---

		private static readonly Color Red = new(232, 60, 80);
		private static readonly string[] Shards = { "Mind_ProbeCrown", "Mind_ProbeBowl", "Mind_ProbeRing" };

		private void Look() {
			clock++;
			lean += (MathHelper.Clamp(NPC.velocity.X * 0.42f, -2f, 2f) - lean) * 0.18f;
			int t = (int)Timer;
			Lighting.AddLight(NPC.Center, new Vector3(0.85f, 0.18f, 0.24f) * (Now == Doing.Falls ? 0.15f : Now == Doing.Aims ? 0.9f : 0.5f));
			switch (Now) {
				case Doing.Comes:
					if (t == 2) {
						SoundEngine.PlaySound(SoundID.Item61 with { Pitch = 0.35f, Volume = 0.55f, MaxInstances = 4 }, NPC.Center);
						MindSparks.Burst(NPC.Center, 12, 4.5f, new Color(255, 200, 100), NPC.velocity * 0.4f);
					}
					else if (t == 20) {
						SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.7f, Volume = 0.35f, MaxInstances = 4 }, NPC.Center);
					}
					break;
				case Doing.Aims:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Item15 with { Pitch = 0.8f, Volume = 0.45f, MaxInstances = 4 }, NPC.Center);
					}
					else if (t == FixedAt + 1) {
						SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.5f, Volume = 0.6f, MaxInstances = 4 }, NPC.Center);
					}
					break;
				case Doing.Falls:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Item94 with { Pitch = -0.3f, Volume = 0.4f, MaxInstances = 4 }, NPC.Center);
					}
					if (t % 7 == 0) {
						MindSparks.Burst(NPC.Center, 3, 2.5f, Red);
					}
					break;
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			MindSparks.Burst(NPC.Center, 4, 3f, new Color(255, 200, 100), new Vector2(hit.HitDirection * 1.5f, -1f));
			if (NPC.life > 0) {
				return;
			}
			MindSparks.Burst(NPC.Center, 26, 6.5f, Red);
			foreach (string name in Shards) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center - new Vector2(12f), NPC.velocity * 0.4f + Main.rand.NextVector2Circular(4.5f, 3.5f) - new Vector2(0f, 1.5f), gore.Type, out _);
				}
			}
		}

		/// <summary>Which way it looks: at whom it is after; along its line once that stands.</summary>
		private int LookNow() {
			if (Now is Doing.Falls || Now == Doing.Comes && Timer < 18f) {
				return R.ProbeLooks;
			}
			float angle = Now == Doing.Aims && Timer > FixedAt ? Way : NPC.target is >= 0 and < Main.maxPlayers ? MathF.Atan2(Main.player[NPC.target].Center.Y - NPC.Center.Y, Main.player[NPC.target].Center.X - NPC.Center.X) : MathHelper.PiOver2;
			int look = (int)MathF.Round(angle / MathHelper.TwoPi * R.ProbeLooks);
			return (look % R.ProbeLooks + R.ProbeLooks) % R.ProbeLooks;
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (!NPC.IsABestiaryIconDummy && MindArt.Ready) {
				Draw(spriteBatch, screenPos, drawColor);
			}
			return false;
		}

		public void Draw(SpriteBatch sb, Vector2 screenPos, Color light) {
			int t = (int)Timer, look = LookNow();
			bool wakes = Now == Doing.Comes && (t < 18 || t < 26 && t % 4 < 2), aims = Now == Doing.Aims, still = aims && t > FixedAt;
			int state = wakes || Now == Doing.Falls ? 3 : still && t % 6 < 3 ? 2 : aims && t > 6 ? 1 : 0;
			Vector2 at = MindArt.Snap(NPC.Center - screenPos);
			Color body = Color.Lerp(light, Color.White, 0.38f);
			if (aims) {
				DrawLine(sb, screenPos, at, t, still);
			}
			if (state != 3) {
				MindArt.Halo(sb, at, aims ? 96f : 74f, Red, aims ? 0.5f : 0.26f);
			}
			int trail = Math.Clamp((int)MathF.Round(lean) + R.ProbeLeans / 2, 0, R.ProbeLeans - 1), sway = (clock / 8 + NPC.whoAmI) % R.ProbeSways;
			sb.Draw(MindArt.ProbeWires, at + new Vector2(-R.ProbeWireAtX, 18f - R.ProbeWireAtY), new Rectangle(trail * R.ProbeWirePitchX, sway * R.ProbeWirePitchY, R.ProbeWireWide, R.ProbeWireTall), body);
			Vector2 corner = at - new Vector2(R.ProbeMiddleX, R.ProbeMiddleY);
			Rectangle cell = new(look * R.ProbePitchX, state * R.ProbePitchY, R.ProbeCellWide, R.ProbeCellTall);
			sb.Draw(MindArt.Probe, corner, cell, body);
			if (state < 3) {
				sb.Draw(MindArt.ProbeGlow, corner, cell, Color.White);
			}
		}

		/// <summary>What it is about to do: a thin line that goes after somebody, and then stands.</summary>
		private void DrawLine(SpriteBatch sb, Vector2 screenPos, Vector2 at, int t, bool still) {
			Vector2 way;
			if (still) {
				way = new Vector2(MathF.Cos(Way), MathF.Sin(Way));
			}
			else if (NPC.target is >= 0 and < Main.maxPlayers) {
				Player player = Main.player[NPC.target];
				way = (player.Center + player.velocity * Lead - NPC.Center).SafeNormalize(Vector2.UnitY);
			}
			else {
				return;
			}
			float k = MathHelper.Clamp(t / (float)FixedAt, 0f, 1f);
			Vector2 from = at + way * 22f;
			if (!still) {
				MindArt.Line(sb, from, from + way * 720f, 2f, MindArt.Added(Red, 0.15f + 0.35f * k), 0f, 1f, 6f, 12f, clock * 3f);
				return;
			}
			float now = (t - FixedAt) / (float)(AimTicks - FixedAt);
			MindArt.Line(sb, from, from + way * 900f, 4f, MindArt.Added(Red, 0.35f + 0.35f * now), 0f, 1f);
			MindArt.Line(sb, from, from + way * 900f, 2f, MindArt.Added(new Color(255, 214, 214), 0.45f + 0.5f * now), 0f, 1f, 22f, 6f, clock * 9f);
		}
	}
}

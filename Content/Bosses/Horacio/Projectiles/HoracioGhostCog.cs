using System;
using System.IO;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Horacio.Projectiles
{
	/// <summary>
	/// Horacio's ghost cog (0.58.0, user: "summoning a ghost cog (like the cultists cog that appears when they worship), this
	/// ghost cog float and charges spining for 2 seconds then it fires itself targeting a player and bouncing once then it
	/// repeats through the whole fight"): the cultists' ritual cog in his soul fire, translucent. It takes shape over his raised
	/// hand, glides to its station round him (<see cref="Slot"/>), spins up for <see cref="ChargeTicks"/> (the last
	/// <see cref="AimTicks"/> with a line to the player it picked: the telegraph), throws itself at that player, bounces once off
	/// the first wall or floor it meets, then drifts back to its station and begins again, for as long as he fights. It hurts
	/// only while thrown. The server picks the targets (by turns among the players in range, so co-op shares them) and decides
	/// each launch; <c>ai[0]</c> is Horacio's index, <c>ai[1]</c> the state's timer, <c>ai[2]</c> the target; the state, the
	/// slot and the bounce sync through <see cref="SendExtraAI"/>.
	/// <para>0.62.0 (user: "update his ghost cogs as they should never focus the same target that horacio is currently
	/// focusing"): a cog goes for a player Horacio isn't targeting (<see cref="IsBossTarget"/>, checked again at the launch: he may
	/// have turned to its pick during the aim). 0.63.0 (user: "the ghost cogs should target the same target on single player but only
	/// when it is more than 20 blocks from the boss. also make the ghost cogs smaller"): with nobody else in range (singleplayer, or
	/// the others dead or away) it may go for Horacio's own target, but only while that player is more than <see cref="SoloTiles"/>
	/// tiles from him; otherwise it keeps spinning at its station and looks again. Drawn at three quarters of its old size (42 px).</para>
	/// <para>0.64.1 (user: "a single ghost cog that shoots at enemies ... boucing once then charge spin for 2 seconds to shoot again (if
	/// theres no enemies it returns to the player). make this the new behavior for the horacio boss ghost cogs aswell (instead of
	/// allways returning to the boss)"): its one bounce is off the first wall or floor or off a player it hits (the server sees the
	/// touch: the hit itself stays the hit player's client's, as vanilla's); after it, harmless, it settles (<see
	/// cref="SettleTicks"/>) and spins up again where it stopped, aiming from there; with no player to pick it glides back to its
	/// station round Horacio, and spins up there. The Cog Cultist set's cog (<c>CogCultistGhostCog</c>) runs the same cycle.</para>
	/// </summary>
	public class HoracioGhostCog : CogpunkProjectile
	{
		public const int Frames = 16, Cell = 42, Stride = 44;               // 16 frames across 90 degrees (54 px before 0.63.0)
		public const int Size = 30;                                           // the ring and the teeth's roots (40 before)
		public const int SoloTiles = 20;                                      // alone, Horacio's target is fair game past this
		public const int AppearTicks = 30, ChargeTicks = 120, AimTicks = 36, FlyMax = 60, SettleTicks = 24, ReturnMax = 120, FadeTicks = 30;
		public const float LaunchSpeed = 15f, BounceKeep = 0.85f, SettleDrag = 0.88f, GlideSpeed = 9f, ReturnSpeed = 10f, CogRange = 100f * 16f;
		public const int TrailLength = 4;

		private enum State : byte
		{
			Appear,
			Charge,
			Fly,
			Settle,
			Return,
			Fade,
		}

		/// <summary>Its station round Horacio (game px from his centre), by slot.</summary>
		private static readonly Vector2[] Stations = {
			new(0f, -140f), new(-120f, -110f), new(120f, -110f), new(-190f, -40f), new(190f, -40f),
		};

		// synced (SendExtraAI)
		private State state;
		private bool bounced, anchored;                                      // anchored: it spins up where it stopped, not at its station
		private byte launches;
		public int Slot;

		// clients: the spin
		private float spin;

		public bool Fading => state == State.Fade;

		private ref float Clock => ref Projectile.ai[1];

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = TrailLength;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Size;
			Projectile.height = Size;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 10;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write((byte)state);
			writer.Write((byte)Slot);
			writer.Write((byte)((bounced ? 1 : 0) | (anchored ? 2 : 0)));
			writer.Write(launches);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			byte s = reader.ReadByte();
			state = s <= (byte)State.Fade ? (State)s : State.Charge;
			Slot = Math.Clamp((int)reader.ReadByte(), 0, Stations.Length - 1);
			byte flags = reader.ReadByte();
			bounced = (flags & 1) != 0;
			anchored = (flags & 2) != 0;
			launches = reader.ReadByte();
		}

		/// <summary>Its Horacio, while he fights (not dying, not leaving).</summary>
		private NPC Boss() {
			int i = (int)Projectile.ai[0];
			if (i < 0 || i >= Main.maxNPCs) {
				return null;
			}
			NPC npc = Main.npc[i];
			return npc.active && npc.ModNPC is Horacio h && h.FightsOn ? npc : null;
		}

		private static bool Authority => Main.netMode != NetmodeID.MultiplayerClient;

		private void Switch(State next) {
			state = next;
			Clock = 0f;
			if (Authority) {
				Projectile.netUpdate = true;
			}
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			NPC boss = Boss();
			if (boss == null && state != State.Fade) {
				Switch(State.Fade);
			}
			if (state != State.Fade) {
				Projectile.timeLeft = 10;                                     // alive for as long as he fights
			}
			Clock++;
			Projectile.tileCollide = state is State.Fly or State.Settle;
			switch (state) {
				case State.Appear:
					Projectile.velocity *= 0.9f;
					Projectile.velocity.Y -= 0.02f;
					if (Clock >= AppearTicks) {
						Switch(State.Charge);
					}
					break;
				case State.Charge:
					if (anchored) {
						Projectile.velocity *= 0.85f;                             // after a throw: it spins up where it stopped
					}
					else {
						Glide(boss, GlideSpeed, 0.2f);
					}
					if (Authority) {
						if (Clock == ChargeTicks - AimTicks) {
							PickTarget(boss);
						}
						if (Clock >= ChargeTicks) {
							Launch();
						}
					}
					break;
				case State.Fly:
					if (Authority) {
						if (!bounced) {
							BounceOffPlayers();
						}
						if (state == State.Fly && Clock >= FlyMax) {
							Switch(State.Settle);                                   // no bounce in its reach: it settles all the same
						}
					}
					break;
				case State.Settle:
					Projectile.velocity *= SettleDrag;
					if (Authority && Clock >= SettleTicks) {
						if (AnyEligible(boss) || SoloTarget(boss) != null) {
							anchored = true;
							Switch(State.Charge);
						}
						else {
							anchored = false;
							Switch(State.Return);                                   // nobody to throw at from here: back to its station
						}
					}
					break;
				case State.Return:
					Glide(boss, ReturnSpeed, 0.12f);
					if (boss != null && Authority && (Vector2.DistanceSquared(Projectile.Center, Station(boss)) < 24f * 24f || Clock >= ReturnMax)) {
						Switch(State.Charge);
					}
					break;
				default:
					Projectile.velocity *= 0.92f;
					if (Clock >= FadeTicks) {
						Projectile.Kill();
						return;
					}
					break;
			}
			if (!Main.dedServ) {
				ClientEffects();
			}
		}

		private Vector2 Station(NPC boss) {
			float bob = MathF.Sin((Main.GameUpdateCount + Slot * 37) * 0.05f) * 6f;
			return boss.Center + Stations[Math.Clamp(Slot, 0, Stations.Length - 1)] + new Vector2(0f, bob);
		}

		/// <summary>Every side: eased towards its station (no boss: it holds still).</summary>
		private void Glide(NPC boss, float speed, float ease) {
			if (boss == null) {
				Projectile.velocity *= 0.9f;
				return;
			}
			Vector2 want = (Station(boss) - Projectile.Center) * 0.1f;
			if (want.LengthSquared() > speed * speed) {
				want = want.SafeNormalize(Vector2.Zero) * speed;
			}
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, ease);
		}

		/// <summary>Whether <paramref name="p"/> is the player Horacio targets now (his synced <c>NPC.target</c>).</summary>
		private static bool IsBossTarget(NPC boss, Player p) => boss != null && p != null && boss.target == p.whoAmI;

		/// <summary>A player the cog may go for: alive, in range of Horacio, and not the one he targets.</summary>
		private static bool Eligible(NPC boss, Player p) {
			return !p.dead && !IsBossTarget(boss, p) && (boss == null || Vector2.DistanceSquared(p.Center, boss.Center) < CogRange * CogRange);
		}

		/// <summary>Whether <paramref name="p"/> stands more than <see cref="SoloTiles"/> tiles from Horacio.</summary>
		private static bool FarFromBoss(NPC boss, Player p) {
			float r = SoloTiles * 16f;
			return boss != null && p != null && Vector2.DistanceSquared(p.Center, boss.Center) > r * r;
		}

		/// <summary>Horacio's own target, when nobody else may be picked and that player is far from him (the solo rule).</summary>
		private static Player SoloTarget(NPC boss) {
			if (boss == null || boss.target < 0 || boss.target >= Main.maxPlayers) {
				return null;
			}
			Player p = Main.player[boss.target];
			bool inRange = Vector2.DistanceSquared(p.Center, boss.Center) < CogRange * CogRange;
			return p.active && !p.dead && inRange && FarFromBoss(boss, p) ? p : null;
		}

		private static bool AnyEligible(NPC boss) {
			foreach (Player p in Main.ActivePlayers) {
				if (Eligible(boss, p)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Server: the next player it goes for, by turns among the living players in range that Horacio doesn't target
		/// (co-op: each cog cycles through them, starting from its slot); with none of them, Horacio's own target when it is far
		/// from him; then a sync so every side draws the aim line.</summary>
		private void PickTarget(NPC boss) {
			int count = 0;
			foreach (Player p in Main.ActivePlayers) {
				if (Eligible(boss, p)) {
					count++;
				}
			}
			if (count == 0 && SoloTarget(boss) is Player solo) {
				Projectile.ai[2] = solo.whoAmI;
				Projectile.netUpdate = true;
				return;
			}
			if (count == 0) {
				NoTarget();
				return;
			}
			int want = (Slot + launches) % count;
			int k = 0;
			foreach (Player p in Main.ActivePlayers) {
				if (Eligible(boss, p)) {
					if (k++ == want) {
						Projectile.ai[2] = p.whoAmI;
						break;
					}
				}
			}
			Projectile.netUpdate = true;
		}

		private Player Target() {
			int who = (int)Projectile.ai[2];
			if (who < 0 || who >= Main.maxPlayers) {
				return null;
			}
			Player p = Main.player[who];
			return p.active && !p.dead ? p : null;
		}

		/// <summary>Server: it throws itself at where the target is now (no lead: the aim line told the truth); at Horacio's own
		/// target only by the solo rule (nobody else to pick, and that player far from him), else it looks again.</summary>
		private void Launch() {
			Player target = Target();
			NPC boss = Boss();
			bool allowed = target != null && (!IsBossTarget(boss, target) || !AnyEligible(boss) && FarFromBoss(boss, target));
			if (!allowed) {
				NoTarget();
				return;
			}
			Projectile.velocity = (target.Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * LaunchSpeed;
			bounced = false;
			launches++;
			Switch(State.Fly);
		}

		/// <summary>Server: nobody to throw at. Out in the field (after a throw) it glides back to its station; at its station it
		/// keeps spinning and looks again.</summary>
		private void NoTarget() {
			Projectile.ai[2] = -1f;
			if (anchored) {
				anchored = false;
				Switch(State.Return);
				return;
			}
			Clock = ChargeTicks - AimTicks - 30;
			Projectile.netUpdate = true;
		}

		/// <summary>Server: its one bounce off a player it touches in flight (straight back, <see cref="BounceKeep"/> of its speed);
		/// the hit itself is the hit player's client's, as for every hostile projectile.</summary>
		private void BounceOffPlayers() {
			Rectangle box = Projectile.Hitbox;
			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && box.Intersects(p.Hitbox)) {
					Projectile.velocity = -Projectile.velocity * BounceKeep;
					bounced = true;
					Switch(State.Settle);
					return;
				}
			}
		}

		/// <summary>Its one bounce off the first wall or floor instead (the reflected side keeps <see cref="BounceKeep"/> of its
		/// speed), then it settles; settling, a wall just stops it.</summary>
		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (state == State.Fly && !bounced) {
				if (Math.Abs(Projectile.velocity.X - oldVelocity.X) > 0.01f) {
					Projectile.velocity.X = -oldVelocity.X * BounceKeep;
				}
				if (Math.Abs(Projectile.velocity.Y - oldVelocity.Y) > 0.01f) {
					Projectile.velocity.Y = -oldVelocity.Y * BounceKeep;
				}
				bounced = true;
				if (Authority) {
					Switch(State.Settle);
				}
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item10 with { Pitch = -0.3f, Volume = 0.7f, MaxInstances = 4 }, Projectile.Center);
					Collision.HitTiles(Projectile.position, oldVelocity, Projectile.width, Projectile.height);
				}
				return false;
			}
			Projectile.velocity = Vector2.Zero;
			return false;
		}

		/// <summary>Only thrown and before its bounce.</summary>
		public override bool CanHitPlayer(Player target) => state == State.Fly && !bounced;

		private float ChargeProgress => state == State.Charge ? MathHelper.Clamp(Clock / ChargeTicks, 0f, 1f) : 0f;

		private void ClientEffects() {
			float speed = state switch {
				State.Appear => 0.15f,
				State.Charge => 0.15f + 1.45f * ChargeProgress * ChargeProgress,
				State.Fly => 1.4f,
				State.Settle => 0.7f,
				State.Return => 0.45f,
				_ => 0.2f,
			};
			spin = (spin + speed) % (Frames * 64f);
			float a = Alpha();
			Lighting.AddLight(Projectile.Center, 0.1f * a, 0.4f * a, 0.12f * a);
			if (state == State.Charge && Clock > ChargeTicks - AimTicks && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				Vector2 from = Projectile.Center + Main.rand.NextVector2CircularEdge(36f, 36f);
				if (SafeSpawn.TryNewDust(from - new Vector2(4f), 8, 8, DustID.CursedTorch, out Dust d)) {
					d.velocity = (Projectile.Center - from) * 0.1f;
					d.noGravity = true;
				}
			}
			if (state == State.Charge && Clock == ChargeTicks - AimTicks) {
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.4f, Volume = 0.6f, MaxInstances = 5 }, Projectile.Center);
			}
			if (state == State.Fly && Clock == 1f) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.8f, Volume = 0.9f, MaxInstances = 5 }, Projectile.Center);
			}
		}

		private float Alpha() {
			return state switch {
				State.Appear => MathHelper.Clamp(Clock / AppearTicks, 0f, 1f),
				State.Fade => MathHelper.Clamp(1f - Clock / FadeTicks, 0f, 1f),
				State.Return => 0.6f,
				_ => 1f,
			};
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 12 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d)) {
					d.velocity *= 1.6f;
					d.noGravity = true;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frame = (int)spin % Frames;
			Rectangle source = new(0, frame * Stride, Cell, Cell);
			if (source.Bottom > texture.Height) {
				return false;                                            // the fallback texture: draw nothing rather than garbage
			}
			float a = Alpha();
			Vector2 half = new(Cell * 0.5f);
			if (state == State.Fly) {
				for (int k = TrailLength - 1; k >= 1; k--) {
					Vector2 old = Projectile.oldPos[k];
					if (old == Vector2.Zero) {
						continue;
					}
					Vector2 at = (old + Projectile.Size * 0.5f - Main.screenPosition - half).Floor();
					Main.EntitySpriteDraw(texture, at, source, new Color(90, 255, 110, 0) * (0.35f * a * (TrailLength - k) / TrailLength), 0f,
						Vector2.Zero, 1f, SpriteEffects.None);
				}
			}
			if (state == State.Charge && Clock > ChargeTicks - AimTicks) {
				DrawAimLine();
			}
			Vector2 pos = (Projectile.Center - Main.screenPosition - half).Floor();
			// translucent like the cultists' ritual cog (premultiplied: the colour carries the alpha), with its soul fire glowing
			// harder as it spins up and while it flies (an alpha-0 colour adds light)
			Main.EntitySpriteDraw(texture, pos, source, Color.White * (0.72f * a), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			float glow = state == State.Fly ? 0.45f : ChargeProgress * ChargeProgress * 0.7f;
			if (glow > 0.02f) {
				Main.EntitySpriteDraw(texture, pos, source, new Color(110, 255, 120, 0) * (glow * a), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}

		/// <summary>The telegraph: a marching line of fel dashes from the cog to the player it is about to throw itself at.</summary>
		private void DrawAimLine() {
			Player target = Target();
			if (target == null) {
				return;
			}
			Vector2 from = Projectile.Center, to = target.Center;
			float length = Vector2.Distance(from, to);
			if (length < 8f) {
				return;
			}
			Vector2 dir = (to - from) / length;
			float k = MathHelper.Clamp((Clock - (ChargeTicks - AimTicks)) / AimTicks, 0f, 1f);
			Color c = new Color(120, 255, 90, 0) * (0.2f + 0.5f * k);
			Texture2D px = TextureAssets.MagicPixel.Value;
			int count = Math.Min(120, (int)(length / 12f));
			int march = (int)(Main.GameUpdateCount / 2) % 3;
			for (int i = 1; i < count; i++) {
				if ((i + march) % 3 == 0) {
					continue;
				}
				Vector2 p = from + dir * (i * 12f) - Main.screenPosition;
				Main.spriteBatch.Draw(px, new Rectangle((int)p.X & ~1, (int)p.Y & ~1, 4, 4), c);   // on the 2x2 grid
			}
		}
	}
}

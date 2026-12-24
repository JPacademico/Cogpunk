using System;
using System.IO;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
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

namespace Cogpunk.Content.CogCultists.Armor
{
	/// <summary>
	/// The Cog Cultist set's ghost cog (0.64.1, user: "now it should give the player a single ghost cog that shoots at enemies (like
	/// horacio ghost cog, green but smaller) dealing 120 mechanist damage boucing once then charge spin for 2 seconds to shoot again
	/// (if theres no enemies it returns to the player)"): one per wearer (<see cref="CogCultistArmorPlayer"/>), Horacio's ghost cog in
	/// his green soul fire, smaller. It floats by the wearer's shoulder; with an enemy in reach (<see cref="HuntRange"/> of the
	/// wearer, in its sight) it spins up for <see cref="ChargeTicks"/> (the last <see cref="AimTicks"/> with Horacio's aim line),
	/// throws itself at that enemy (<see cref="LaunchSpeed"/>, no lead), bounces once, off the enemy it hits or the first wall, and
	/// settles where it stopped; there it spins up again for the next throw. Nothing left to throw at, it flies back to the wearer.
	/// <see cref="CogCultistArmorPlayer.CogDamage"/> base Mechanist damage a throw, scaled by the wearer's Mechanist damage and crit
	/// as it launches; it hurts only while thrown, before its bounce (one hit a throw), and gives its wearer <see cref="HealShare"/> of what the
	/// hit dealt as life (0.70.0, user: "the ghost cog should heal the player for 5% the damage it causes").
	/// <para>Horacio's cogs run the same cycle against players (<c>HoracioGhostCog</c>). The owner's client decides (player
	/// projectiles are owner-only, D2) and syncs on change: <c>ai[0]</c> the state, <c>ai[1]</c> its clock, <c>ai[2]</c> the target;
	/// the bounce and whether it charges in place go through <see cref="SendExtraAI"/>.</para>
	/// </summary>
	public class CogCultistGhostCog : CogpunkProjectile
	{
		public const int Frames = 16, Cell = 30, Stride = 32;                // 16 frames across 90 degrees (Horacio's: 42 px)
		public const int Size = 22;
		public const int AppearTicks = 20, ChargeTicks = 120, AimTicks = 36, FlyMax = 60, SettleTicks = 24, ReturnMax = 150, FadeTicks = 20;
		public const float LaunchSpeed = 15f, BounceKeep = 0.85f, SettleDrag = 0.88f, HoverSpeed = 9f, ReturnSpeed = 11f;
		public const float HuntRange = 40f * 16f, LeashRange = 80f * 16f;
		public const int ScanTicks = 10, TrailLength = 4;
		public const float HealShare = 0.05f;

		private enum State : byte
		{
			Appear,
			Idle,
			Charge,
			Fly,
			Settle,
			Return,
			Fade,
		}

		// synced: ai[0..2] and SendExtraAI
		private bool bounced, anchored;

		// clients: the spin
		private float spin;

		private State Phase {
			get {
				int s = (int)Projectile.ai[0];
				return s >= 0 && s <= (int)State.Fade ? (State)s : State.Idle;
			}
			set => Projectile.ai[0] = (float)value;
		}

		private ref float Clock => ref Projectile.ai[1];

		private bool Mine => Projectile.owner == Main.myPlayer;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = TrailLength;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Size;
			Projectile.height = Size;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = ModContent.GetInstance<MechanistDamage>();
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 10;
			Projectile.netImportant = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = 20;
			Projectile.ai[2] = -1f;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write((byte)((bounced ? 1 : 0) | (anchored ? 2 : 0)));
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			byte flags = reader.ReadByte();
			bounced = (flags & 1) != 0;
			anchored = (flags & 2) != 0;
		}

		private void Switch(State next) {
			Phase = next;
			Clock = 0f;
			if (Mine) {
				Projectile.netUpdate = true;
			}
		}

		/// <summary>Hurts only while thrown and before its bounce.</summary>
		public override bool? CanDamage() => Phase == State.Fly && !bounced ? null : false;

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers) {
				Projectile.Kill();
				return;
			}
			Player owner = Main.player[Projectile.owner];
			bool worn = owner.active && !owner.dead && owner.GetModPlayer<CogCultistArmorPlayer>().SetBonus;
			if (!worn && Phase != State.Fade) {
				Switch(State.Fade);
			}
			if (Phase != State.Fade) {
				Projectile.timeLeft = 10;                                    // alive for as long as the set is worn
				if (Mine && Phase is not (State.Return or State.Appear)
					&& Vector2.DistanceSquared(Projectile.Center, owner.Center) > LeashRange * LeashRange) {
					anchored = false;
					Switch(State.Return);                                     // left too far behind: back to the wearer
				}
			}
			Clock++;
			Projectile.tileCollide = Phase is State.Fly or State.Settle;
			switch (Phase) {
				case State.Appear:
					Glide(owner, HoverSpeed, 0.2f);
					if (Clock >= AppearTicks) {
						Switch(State.Idle);
					}
					break;
				case State.Idle:
					Glide(owner, HoverSpeed, 0.2f);
					if (Mine && (Main.GameUpdateCount + (uint)Projectile.whoAmI) % ScanTicks == 0 && Nearest(owner) != null) {
						anchored = false;
						Switch(State.Charge);
					}
					break;
				case State.Charge:
					if (anchored) {
						Projectile.velocity *= 0.85f;                             // after a throw: it spins up where it stopped
					}
					else {
						Glide(owner, HoverSpeed, 0.2f);                            // from the shoulder: it keeps up with the wearer
					}
					if (Mine) {
						if (Clock == ChargeTicks - AimTicks) {
							NPC pick = Nearest(owner);
							Projectile.ai[2] = pick?.whoAmI ?? -1;
							Projectile.netUpdate = true;
							if (pick == null) {
								GiveUp();
								break;
							}
						}
						if (Clock >= ChargeTicks) {
							Launch(owner);
						}
					}
					break;
				case State.Fly:
					if (Mine && Clock >= FlyMax) {
						Switch(State.Settle);                                       // no bounce in its reach: it settles all the same
					}
					break;
				case State.Settle:
					Projectile.velocity *= SettleDrag;
					if (Mine && Clock >= SettleTicks) {
						if (Nearest(owner) != null) {
							anchored = true;
							Switch(State.Charge);
						}
						else {
							GiveUp();
						}
					}
					break;
				case State.Return:
					Glide(owner, ReturnSpeed, 0.12f);
					if (Mine && (Vector2.DistanceSquared(Projectile.Center, HoverPoint(owner)) < 24f * 24f || Clock >= ReturnMax)) {
						Switch(State.Idle);
					}
					break;
				default:
					Projectile.velocity *= 0.9f;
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

		/// <summary>The owner: nothing to throw at. Away from the wearer it flies back; at the shoulder it just floats.</summary>
		private void GiveUp() {
			Projectile.ai[2] = -1f;
			Switch(anchored ? State.Return : State.Idle);
			anchored = false;
		}

		/// <summary>The owner: thrown at the target where it stands now (no lead: the aim line told the truth), hitting for the
		/// wearer's Mechanist damage and crit of this moment.</summary>
		private void Launch(Player owner) {
			NPC target = TargetNPC();
			if (target == null || !InReach(owner, target)) {
				GiveUp();
				return;
			}
			Projectile.damage = (int)owner.GetTotalDamage<MechanistDamage>().ApplyTo(CogCultistArmorPlayer.CogDamage);
			Projectile.CritChance = (int)owner.GetTotalCritChance<MechanistDamage>();
			Projectile.knockBack = CogCultistArmorPlayer.CogKnockback;
			Projectile.velocity = (target.Center - Projectile.Center).SafeNormalize(-Vector2.UnitY) * LaunchSpeed;
			bounced = false;
			Switch(State.Fly);
		}

		/// <summary>Off the enemy it hit, straight back (its one bounce), then it settles; the wearer drinks their share of the hit.</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Phase != State.Fly || bounced) {
				return;
			}
			HealWearer(target, damageDone);
			Projectile.velocity = -Projectile.velocity * BounceKeep;
			bounced = true;
			Switch(State.Settle);
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item10 with { Pitch = -0.1f, Volume = 0.6f, MaxInstances = 3 }, Projectile.Center);
			}
		}

		/// <summary>The owner (vanilla calls a player's projectile hits there): <see cref="HealShare"/> of the damage dealt, at least 1 life, never
		/// past the wearer's maximum. Nothing from what can't be hurt (a Target Dummy).</summary>
		private void HealWearer(NPC target, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			if (!Mine || damageDone <= 0 || target.immortal || target.lifeMax <= 5 || owner.dead) {
				return;
			}
			int life = Math.Min(Math.Max(1, (int)Math.Round(damageDone * HealShare)), owner.statLifeMax2 - owner.statLife);
			if (life > 0 && !HealBlock.IsBlocked(owner)) {
				owner.Heal(life);
			}
		}

		/// <summary>Off the first wall or floor instead, if it meets one first (the blocked side reversed at <see cref="BounceKeep"/>);
		/// settling, a wall just stops it.</summary>
		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Phase == State.Fly && !bounced) {
				if (Math.Abs(Projectile.velocity.X - oldVelocity.X) > 0.01f) {
					Projectile.velocity.X = -oldVelocity.X * BounceKeep;
				}
				if (Math.Abs(Projectile.velocity.Y - oldVelocity.Y) > 0.01f) {
					Projectile.velocity.Y = -oldVelocity.Y * BounceKeep;
				}
				bounced = true;
				Switch(State.Settle);
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item10 with { Pitch = -0.3f, Volume = 0.6f, MaxInstances = 3 }, Projectile.Center);
					Collision.HitTiles(Projectile.position, oldVelocity, Projectile.width, Projectile.height);
				}
				return false;
			}
			Projectile.velocity = Vector2.Zero;
			return false;
		}

		/// <summary>Over the wearer's back shoulder, bobbing.</summary>
		private Vector2 HoverPoint(Player owner) {
			float bob = MathF.Sin((Main.GameUpdateCount + Projectile.whoAmI * 29) * 0.05f) * 4f;
			return owner.Center + new Vector2(-owner.direction * 34f, -40f + bob);
		}

		private void Glide(Player owner, float speed, float ease) {
			Vector2 want = (HoverPoint(owner) - Projectile.Center) * 0.1f;
			if (want.LengthSquared() > speed * speed) {
				want = want.SafeNormalize(Vector2.Zero) * speed;
			}
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, ease);
		}

		private NPC TargetNPC() {
			int t = (int)Projectile.ai[2];
			if (t < 0 || t >= Main.maxNPCs) {
				return null;
			}
			NPC npc = Main.npc[t];
			return npc.active && npc.CanBeChasedBy(Projectile) ? npc : null;
		}

		/// <summary>In reach: within <see cref="HuntRange"/> of the wearer and in the cog's sight (it bounces off walls).</summary>
		private bool InReach(Player owner, NPC npc) {
			return Vector2.DistanceSquared(owner.Center, npc.Center) < HuntRange * HuntRange
				&& Collision.CanHitLine(Projectile.Center - new Vector2(2f), 4, 4, npc.position, npc.width, npc.height);
		}

		/// <summary>The wearer's marked target (a summon weapon's right click) when it is in reach, else the nearest enemy in reach.</summary>
		private NPC Nearest(Player owner) {
			if (owner.HasMinionAttackTargetNPC) {
				NPC marked = Main.npc[owner.MinionAttackTargetNPC];
				if (marked.CanBeChasedBy(Projectile) && InReach(owner, marked)) {
					return marked;
				}
			}
			NPC best = null;
			float bestD = HuntRange * HuntRange;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy(Projectile)) {
					continue;
				}
				float d = Vector2.DistanceSquared(Projectile.Center, npc.Center);
				if (d < bestD && InReach(owner, npc)) {
					bestD = d;
					best = npc;
				}
			}
			return best;
		}

		private float ChargeProgress => Phase == State.Charge ? MathHelper.Clamp(Clock / ChargeTicks, 0f, 1f) : 0f;

		private void ClientEffects() {
			float speed = Phase switch {
				State.Appear => 0.15f,
				State.Charge => 0.15f + 1.45f * ChargeProgress * ChargeProgress,
				State.Fly => 1.4f,
				State.Settle => 0.7f,
				State.Return => 0.45f,
				_ => 0.2f,
			};
			spin = (spin + speed) % (Frames * 64f);
			float a = Alpha();
			Lighting.AddLight(Projectile.Center, 0.07f * a, 0.28f * a, 0.09f * a);
			if (Phase == State.Charge && Clock > ChargeTicks - AimTicks && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
				Vector2 from = Projectile.Center + Main.rand.NextVector2CircularEdge(24f, 24f);
				if (SafeSpawn.TryNewDust(from - new Vector2(4f), 8, 8, DustID.CursedTorch, out Dust d)) {
					d.velocity = (Projectile.Center - from) * 0.1f;
					d.noGravity = true;
					d.scale = 0.8f;
				}
			}
			if (Phase == State.Fly && Clock == 1f) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.6f, Volume = 0.6f, MaxInstances = 3 }, Projectile.Center);
			}
		}

		private float Alpha() {
			return Phase switch {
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
			for (int i = 0; i < 8 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d)) {
					d.velocity *= 1.2f;
					d.noGravity = true;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frame = (int)spin % Frames;
			Rectangle source = new(0, frame * Stride, Cell, Cell);
			if (source.Bottom > texture.Height) {
				return false;                                                // the fallback texture: draw nothing rather than garbage
			}
			float a = Alpha();
			Vector2 half = new(Cell * 0.5f);
			if (Phase == State.Fly) {
				for (int k = TrailLength - 1; k >= 1; k--) {
					Vector2 old = Projectile.oldPos[k];
					if (old == Vector2.Zero) {
						continue;
					}
					Vector2 at = (old + Projectile.Size * 0.5f - Main.screenPosition - half).Floor();
					Main.EntitySpriteDraw(texture, at, source, new Color(90, 255, 110, 0) * (0.3f * a * (TrailLength - k) / TrailLength), 0f,
						Vector2.Zero, 1f, SpriteEffects.None);
				}
			}
			if (Phase == State.Charge && Clock > ChargeTicks - AimTicks) {
				DrawAimLine();
			}
			Vector2 pos = (Projectile.Center - Main.screenPosition - half).Floor();
			// translucent like Horacio's (premultiplied: the colour carries the alpha), its soul fire brighter as it spins up and
			// while it flies (an alpha-0 colour adds light)
			Main.EntitySpriteDraw(texture, pos, source, Color.White * (0.72f * a), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			float glow = Phase == State.Fly ? 0.45f : ChargeProgress * ChargeProgress * 0.7f;
			if (glow > 0.02f) {
				Main.EntitySpriteDraw(texture, pos, source, new Color(110, 255, 120, 0) * (glow * a), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}

		/// <summary>The aim, as Horacio's cogs show theirs: a marching line of green dashes to the enemy it is about to hit, fainter.</summary>
		private void DrawAimLine() {
			NPC target = TargetNPC();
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
			Color c = new Color(120, 255, 90, 0) * (0.12f + 0.3f * k);
			Texture2D px = TextureAssets.MagicPixel.Value;
			int count = Math.Min(60, (int)(length / 12f));
			int march = (int)(Main.GameUpdateCount / 2) % 3;
			for (int i = 1; i < count; i++) {
				if ((i + march) % 3 == 0) {
					continue;
				}
				Vector2 p = from + dir * (i * 12f) - Main.screenPosition;
				Main.spriteBatch.Draw(px, new Rectangle((int)p.X & ~1, (int)p.Y & ~1, 2, 2), c);   // on the 2x2 grid
			}
		}
	}
}

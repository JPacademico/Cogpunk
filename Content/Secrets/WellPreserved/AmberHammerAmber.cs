using System;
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
using A = Cogpunk.Content.Secrets.WellPreserved.AmberArtData;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// The Amber Hammer's thrown amber (the right click; user: "it should shoot the amber from the hammer dealing a bit more damage
	/// when hitting a enemy and then returning (like a mace)"): the slab and its fossil fly off the hammer at the cursor, spinning,
	/// for up to <see cref="OutTicks"/> ticks or <see cref="RangeTiles"/> tiles; the first enemy or wall it strikes turns it back,
	/// and it flies home to the hammer through everything, striking enemies on the way (each enemy once a throw: no repeated hits).
	/// It deals the hammer's damage x <see cref="AmberHammer.ThrowDamageMult"/>.
	/// <para><b>Caught in Amber</b> (0.93.0, user: "right click attacks shatter on impact dealing bonus area damage (the skull should still return)"): where it strikes, the stone bursts (<see
	/// cref="AmberShatter"/>), and only its skull comes home.</para>
	/// <para><b>Full Circle</b> ("the player has to grab the skull and not the full amber now (because it now shatters) make it so it has a little homming so its easier to catch it back but not baby easy"):
	/// the skull is thrown up out of the burst and comes down some way short of whoever threw it (<see cref="ShortLeast"/> to <see cref="ShortMost"/> px, by how far off it is; from close by, over their head and
	/// as far behind them), drawn to them by a little (<see cref="Homing"/>: a third of that). They have to be there, within <see cref="GrabReach"/> px of it, before it touches the ground: a step or three,
	/// in three quarters of a second. Then the next slam is charged (<see cref="AmberHammerPlayer.Caught"/>). Missed, it flies home as ever, and that is all.</para>
	/// The owner decides (synced: <c>ai[0]</c> <see cref="Out"/>, <see cref="Back"/> or <see cref="Loose"/>; <c>ai[1]</c> its timer; <c>ai[2]</c> flags); on its way back it is caught (gone) within <see
	/// cref="CatchRange"/> px of its thrower.
	/// </summary>
	public class AmberHammerAmber : CogpunkProjectile
	{
		public const int OutTicks = 26, RangeTiles = 22, Life = 600, Trail = 4;
		public const float ReturnSpeed = 18f, ReturnEase = 0.16f, CatchRange = 30f, Spin = 0.32f;
		public const float Out = 0f, Back = 1f, Loose = 2f;
		/// <summary>Flags in <c>ai[2]</c>: only the skull is left; it was thrown as a charged attack.</summary>
		public const int SkullFlag = 1, ChargedFlag = 2;
		// the skull in the air: up and over in about UpTicks, so far short of the thrower, bent towards them this much a tick
		public const int UpTicks = 46, LooseTicks = 150;
		public const float Gravity = 0.36f, FallMost = 11f, ShortShare = 0.38f, ShortLeast = 88f, ShortMost = 128f, Homing = 0.032f, GrabReach = 20f;

		private readonly Vector2[] trail = new Vector2[Trail];
		private readonly float[] trailRot = new float[Trail];
		private int trailCount;

		private ref float State => ref Projectile.ai[0];
		private bool Skull => ((int)Projectile.ai[2] & SkullFlag) != 0;
		private bool Charged => ((int)Projectile.ai[2] & ChargedFlag) != 0;

		public override void SetDefaults() {
			Projectile.width = 46;
			Projectile.height = 30;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                    // each enemy once a throw
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			Projectile.manualDirectionChange = true;
		}

		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			if (Skull) {
				width = 30;
				height = 24;
			}
			fallThrough = true;
			return true;
		}

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			if (!owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			bool mine = Projectile.owner == Main.myPlayer;
			Projectile.ai[1]++;
			if (State == Loose) {
				Projectile.tileCollide = true;
				Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Gravity, FallMost);
				Projectile.velocity.X += MathHelper.Clamp((owner.Center.X - Projectile.Center.X) * 0.004f, -Homing, Homing);
				if (mine) {
					Rectangle hands = owner.Hitbox;
					hands.Inflate((int)GrabReach, (int)GrabReach / 2);
					if (Projectile.ai[1] > 8f && hands.Intersects(Utils.CenteredRectangle(Projectile.Center, new Vector2(30f, 24f)))) {
						Projectile.Kill();                                 // grabbed: while it is loose, nothing else ends it (OnKill)
						return;
					}
					if (Projectile.ai[1] >= LooseTicks) {
						TurnBack();
					}
				}
			}
			else if (State == Out) {
				float range = RangeTiles * 16f;
				if (mine && (Projectile.ai[1] >= OutTicks || Vector2.DistanceSquared(Projectile.Center, owner.Center) > range * range)) {
					TurnBack();
				}
			}
			else {
				Projectile.tileCollide = false;
				Vector2 home = owner.MountedCenter;
				Vector2 want = (home - Projectile.Center).SafeNormalize(Vector2.Zero) * ReturnSpeed;
				Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, ReturnEase);
				if (mine && Vector2.DistanceSquared(Projectile.Center, home) < CatchRange * CatchRange) {
					Projectile.Kill();                                     // the hammer has its head again
					return;
				}
			}
			if (Projectile.velocity.X != 0f) {
				Projectile.direction = Projectile.velocity.X > 0f ? 1 : -1;
			}
			Projectile.rotation += (State == Loose ? 0.2f : Spin) * Projectile.direction;
			if (!Main.dedServ) {
				Seen(owner);
			}
		}

		private void Seen(Player owner) {
			HammerForm form = AmberHammerChain.FormOf(owner);
			Lighting.AddLight(Projectile.Center, AmberHammerChain.LightOf(form) * (Skull ? 0.6f : 1f));
			for (int k = Trail - 1; k > 0; k--) {
				trail[k] = trail[k - 1];
				trailRot[k] = trailRot[k - 1];
			}
			trail[0] = Projectile.Center;
			trailRot[0] = Projectile.rotation;
			trailCount = Math.Min(Trail, trailCount + 1);
			if (CogpunkClientConfig.RollEffect() && Main.rand.NextBool(State == Loose ? 2 : 3)
				&& SafeSpawn.TryNewDust(Projectile.Center + Main.rand.NextVector2Circular(14f, 9f), 0, 0, AmberHammerChain.DustOf(form), out Dust d)) {
				d.velocity *= 0.3f;
				d.noGravity = true;
			}
		}

		/// <summary>The owner: home to the hammer (a sync).</summary>
		private void TurnBack() {
			if (State == Back) {
				return;
			}
			State = Back;
			Projectile.ai[1] = 0f;
			Projectile.netUpdate = true;
		}

		/// <summary>The owner: it has struck <paramref name="struck"/>, or a wall. Whole it turns back; with Caught in Amber its stone bursts here, and its skull goes home, with Full Circle by way of the air.</summary>
		private void Strike(NPC struck) {
			if (State != Out) {
				return;
			}
			Player owner = Main.player[Projectile.owner];
			bool charged = Charged;
			int damage = Math.Max(1, (int)MathF.Round(Projectile.damage / (AmberHammer.ThrowDamageMult * (charged ? AmberHammer.MaxDamageMult : 1f))));      // the hammer's own
			if (charged) {
				AmberHammerChain.Meteor(owner, Projectile.GetSource_FromThis(), damage, Projectile.knockBack, Projectile.Center, struck);
			}
			if (!AmberHammerChain.Has(owner, AmberHammerChain.CaughtNode)) {
				TurnBack();
				return;
			}
			if (SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Vector2.Zero, ModContent.ProjectileType<AmberShatter>(),
				AmberHammerChain.Share(damage, AmberHammerChain.ShatterPercent(owner) * (charged ? 2f : 1f)), Projectile.knockBack * 0.6f, out Projectile burst, Projectile.owner, charged ? 1f : 0f)) {
				AmberHammerChain.Bless(owner, burst);
			}
			Projectile.ai[2] = (int)Projectile.ai[2] | SkullFlag;
			if (AmberHammerChain.Has(owner, AmberHammerChain.CircleNode)) {
				Vector2 off = owner.Center - Projectile.Center;
				float far = MathF.Abs(off.X), side = off.X < 0f ? -1f : 1f, miss = MathHelper.Clamp(far * ShortShare, ShortLeast, ShortMost), land = side * (far < ShortLeast * 1.4f ? far + miss : far - miss);
				Projectile.velocity = new Vector2(MathHelper.Clamp(land / UpTicks, -9f, 9f), MathHelper.Clamp(off.Y / UpTicks - Gravity * UpTicks * 0.5f, -12f, -5.5f));
				State = Loose;
			}
			else {
				Projectile.velocity = (owner.MountedCenter - Projectile.Center).SafeNormalize(-Vector2.UnitY) * 7f - Vector2.UnitY * 3f;
				State = Back;
			}
			Projectile.ai[1] = 0f;
			Projectile.netUpdate = true;
		}

		/// <summary>The skull in the air hurts nobody: it is there to be caught.</summary>
		public override bool? CanDamage() => State == Loose ? false : null;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => AmberHammerChain.Modify(Main.player[Projectile.owner], target, Charged, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			AmberHammerChain.OnHit(Main.player[Projectile.owner], target);
			if (Projectile.owner == Main.myPlayer) {
				Strike(target);
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.2f, Volume = 0.7f }, Projectile.Center);
			}
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (State == Loose) {
				if (Projectile.velocity.X != oldVelocity.X) {               // off a wall
					Projectile.velocity.X = -oldVelocity.X * 0.5f;
				}
				if (Projectile.velocity.Y != oldVelocity.Y) {
					Projectile.velocity.Y = oldVelocity.Y < 0f ? 0.5f : -oldVelocity.Y * 0.35f;
					if (oldVelocity.Y > 0f) {                                 // it has come down: nobody was there
						if (!Main.dedServ) {
							SoundEngine.PlaySound(SoundID.NPCHit2 with { Pitch = -0.4f, Volume = 0.6f }, Projectile.Center);
							Collision.HitTiles(Projectile.position, oldVelocity, Projectile.width, Projectile.height);
						}
						if (Projectile.owner == Main.myPlayer) {
							TurnBack();
						}
					}
				}
				return false;
			}
			if (!Main.dedServ) {
				Collision.HitTiles(Projectile.position, oldVelocity, Projectile.width, Projectile.height);
				SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.3f }, Projectile.Center);
			}
			Projectile.velocity = -oldVelocity * 0.4f;
			if (Projectile.owner == Main.myPlayer) {
				Strike(null);
			}
			return false;
		}

		public override void OnKill(int timeLeft) {
			Player owner = Main.player[Projectile.owner];
			if (State == Loose && timeLeft > 0 && owner.active && !owner.dead) {
				owner.GetModPlayer<AmberHammerPlayer>().Caught();
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.4f, Volume = 0.6f }, Projectile.Center);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			HammerForm form = AmberHammerChain.FormOf(Main.player[Projectile.owner]);
			Vector2 at = Projectile.Center - Main.screenPosition;
			Color light = form switch { HammerForm.Jade => new Color(150, 240, 190, 0), HammerForm.Reliquary => new Color(255, 240, 190, 0), _ => new Color(255, 200, 120, 0) };
			if (Skull) {
				if (AmberHammerArt.Skull is not Texture2D skull) {
					return false;
				}
				Rectangle bone = new(0, (int)form * (A.SkullHigh + 2), A.SkullWide, A.SkullHigh);
				SpriteEffects side = Projectile.direction > 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
				for (int k = trailCount - 1; k >= 1; k--) {
					Main.EntitySpriteDraw(skull, trail[k] - Main.screenPosition, bone, light * (0.32f * (1f - k / (float)Trail)), trailRot[k], bone.Size() * 0.5f, 1f, side);
				}
				if (State == Loose) {                                              // to be caught: its light beats
					float beat = 0.45f + 0.25f * MathF.Sin(Projectile.ai[1] * 0.35f);
					for (int k = 0; k < 4; k++) {
						Main.EntitySpriteDraw(skull, at + (MathHelper.PiOver2 * k).ToRotationVector2() * 4f, bone, light * beat, Projectile.rotation, bone.Size() * 0.5f, 1f, side);
					}
				}
				Main.EntitySpriteDraw(skull, at, bone, Projectile.GetAlpha(Color.Lerp(lightColor, Color.White, 0.3f)), Projectile.rotation, bone.Size() * 0.5f, 1f, side);
				return false;
			}
			Texture2D tex = form == HammerForm.Amber ? TextureAssets.Projectile[Type].Value : AmberHammerArt.Thrown(form);
			if (tex == null) {
				return false;
			}
			Vector2 origin = tex.Size() * 0.5f;
			for (int k = trailCount - 1; k >= 1; k--) {
				Main.EntitySpriteDraw(tex, trail[k] - Main.screenPosition, null, light * (0.35f * (1f - k / (float)Trail)), trailRot[k], origin, 1f, SpriteEffects.None);
			}
			if (form == HammerForm.Reliquary && AmberHammerArt.Aura is Texture2D aura) {
				Main.EntitySpriteDraw(aura, at, AmberHammerArt.AuraFrame, new Color(255, 255, 255, 0) * 0.55f, Projectile.rotation, origin + new Vector2(A.SlabX + A.AuraPad, A.SlabY + A.AuraPad), 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(tex, at, null, Projectile.GetAlpha(lightColor), Projectile.rotation, origin, 1f, SpriteEffects.None);
			if (AmberHammerArt.ThrownGlow(form) is Texture2D shine) {
				Main.EntitySpriteDraw(shine, at, null, light * 0.7f, Projectile.rotation, origin, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}

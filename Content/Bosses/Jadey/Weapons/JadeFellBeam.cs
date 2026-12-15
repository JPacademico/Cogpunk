using System;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Mechanist.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Jadey.Weapons.JadeGlaiveFormRigData;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// The Fellflame Glaive's skill (0.36.0, user, 2026-12-10: "change the trhow skill into a quick jade energy laser beam (pierces
	/// one, 0.75x screen range) that recharges a bit faster than the throw and deals 3x damage to jade petrified enemies but can be
	/// only used when the blade is infused"; 0.36.1: without infusion the Fellflame Glaive throws like the others).
	/// <para>A hitscan line, the Diamond Cutter's way (<see cref="DiamondCutterBeam"/>): the owner measures it as it fires (to the
	/// first solid block, <see cref="DiamondCutterBeam.WallDistance"/>, at most <see cref="Range"/>: three quarters of a screen,
	/// the Jade Behemoth's 60-tile "one screen"; cut short inside the <see cref="MaxTargets"/>th enemy it crosses, so it pierces
	/// one), and it strikes in the tick it is fired only, each enemy once. Its hits are the throw's: Throw Proficiency counts,
	/// the jade curse at the glaives' half rate, Cursed Inferno (the Fellflame's every hit), and x<see cref="PetrifiedMultiplier"/>
	/// on an enemy turned to jade. It recharges in <see cref="RechargeTicks"/> (a throw comes back in about 46 ticks).</para>
	/// <para>The owner's projectile; the length is <c>ai[0]</c> (sent with the spawn), the direction its velocity (which never
	/// moves it), so every client draws the same line: jade segments (full, thinning, sparks), a star at each end, the shared
	/// laser bloom (<see cref="LaserShaderSystem"/>) and light along it.</para>
	/// </summary>
	public sealed class JadeFellBeam : CogpunkProjectile
	{
		public const float Range = 45f * 16f;                    // "0.75x screen range": 0.75 x 60 tiles
		public const int MaxTargets = 2;                          // "pierces one"
		public const float PetrifiedMultiplier = 3f;              // "deals 3x damage to jade petrified enemies"
		public const int RechargeTicks = 36;                      // "recharges a bit faster than the throw" (~46 ticks out and back)
		public const float HitRadius = 5f;
		public const float MuzzleDistance = 22f;
		public const int Lifetime = 14, FadeFrameTicks = 4, SparkFrameTicks = 3;
		public const int MaxBeamDust = 8;

		private static Asset<Texture2D> spark;

		private float Length => MathHelper.Clamp(Projectile.ai[0], 0f, Range);
		private ref float Age => ref Projectile.localAI[0];
		private ref float Hits => ref Projectile.localAI[1];

		public override void SetStaticDefaults() {
			if (!Main.dedServ && ModContent.HasAsset(Texture + "Spark")) {
				spark = ModContent.Request<Texture2D>(Texture + "Spark");
			}
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)Range + 64;
		}

		public override void Unload() {
			spark = null;
		}

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;                            // the hits are counted in CanHitNPC
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Lifetime;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.aiStyle = -1;
		}

		/// <summary>The owner, from the glaives' alt use while infused: measure, fire, start the recharge.</summary>
		internal static bool Fire(Player player, IEntitySource source, Vector2 aim, int damage, float knockback) {
			Vector2 start = player.MountedCenter;
			Vector2 muzzle = aim * MuzzleDistance;
			if (Collision.CanHit(start, 0, 0, start + muzzle, 0, 0)) {
				start += muzzle;                                  // from the hand, unless that is inside a wall
			}
			float length = Measure(start, aim);
			if (!SafeSpawn.TryNewProjectile(source, start, aim, ModContent.ProjectileType<JadeFellBeam>(), damage, knockback, out _,
				player.whoAmI, length)) {
				return false;
			}
			player.GetModPlayer<JadeGlavePlayer>().BeamRecharge = RechargeTicks;
			SoundEngine.PlaySound(SoundID.Item72 with { Pitch = 0.35f, Volume = 0.8f }, start);
			return true;
		}

		/// <summary>The line's length from <paramref name="start"/> along the unit <paramref name="dir"/>: to the first solid block,
		/// cut short in the middle of the <see cref="MaxTargets"/>th enemy it crosses (one pass over the NPCs, the two nearest kept).</summary>
		public static float Measure(Vector2 start, Vector2 dir) {
			if (!MathSafety.IsFinite(start) || !MathSafety.IsFinite(dir) || dir == Vector2.Zero) {
				return 0f;
			}
			float wall = DiamondCutterBeam.WallDistance(start, dir, Range);
			float in1 = float.MaxValue, out1 = 0f, in2 = float.MaxValue, out2 = 0f;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.friendly || npc.dontTakeDamage || NPCID.Sets.CountsAsCritter[npc.type]
					|| !Crosses(start, dir, npc.Hitbox, HitRadius, out float tIn, out float tOut) || tIn > wall) {
					continue;
				}
				tIn = Math.Max(tIn, 0f);
				if (tIn < in1) {
					(in2, out2) = (in1, out1);
					(in1, out1) = (tIn, tOut);
				}
				else if (tIn < in2) {
					(in2, out2) = (tIn, tOut);
				}
			}
			if (in2 == float.MaxValue) {
				return wall;
			}
			return MathHelper.Clamp((in2 + Math.Min(out2, wall)) * 0.5f, 0f, wall);
		}

		/// <summary>The slab test: where the ray enters and leaves <paramref name="box"/> grown by <paramref name="pad"/>.</summary>
		private static bool Crosses(Vector2 s, Vector2 d, Rectangle box, float pad, out float tIn, out float tOut) {
			tIn = float.MinValue;
			tOut = float.MaxValue;
			if (!Slab(s.X, d.X, box.Left - pad, box.Right + pad, ref tIn, ref tOut)
				|| !Slab(s.Y, d.Y, box.Top - pad, box.Bottom + pad, ref tIn, ref tOut)) {
				return false;
			}
			return tOut >= Math.Max(tIn, 0f);
		}

		private static bool Slab(float s, float d, float lo, float hi, ref float tIn, ref float tOut) {
			if (Math.Abs(d) < 1e-5f) {
				return s >= lo && s <= hi;
			}
			float a = (lo - s) / d, b = (hi - s) / d;
			if (a > b) {
				(a, b) = (b, a);
			}
			tIn = Math.Max(tIn, a);
			tOut = Math.Min(tOut, b);
			return tIn <= tOut;
		}

		public override bool ShouldUpdatePosition() => false;

		public override void AI() {
			Age++;
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Projectile.velocity == Vector2.Zero) {
				Projectile.velocity = Vector2.UnitX;
			}
			Projectile.rotation = Projectile.velocity.ToRotation();
			if (Main.dedServ) {
				return;
			}
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			float fade = MathHelper.Clamp(1f - (Age - 1f) / Lifetime, 0.15f, 1f);
			LaserShaderSystem.AddBeamLight(Projectile.Center, dir, Length, new Vector3(0.3f, 0.85f, 0.35f) * fade, 12);
			if (Age != 1f || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 end = Projectile.Center + dir * Length;
			Sparkle(end, 6);
			int count = Math.Min(MaxBeamDust, (int)(Length / 96f));
			for (int k = 1; k <= count; k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center + dir * (Length * k / (count + 1)) - new Vector2(2f), 4, 4, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = dir * 0.6f;
					d.scale = 0.8f;
				}
			}
		}

		private static void Sparkle(Vector2 at, int count) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(2.4f, 2.4f);
					d.scale = 1f;
				}
			}
		}

		/// <summary>Only in the tick it is fired: the hit is instant.</summary>
		public override bool? CanDamage() => Age <= 1f ? null : false;

		public override bool? CanHitNPC(NPC target) => Hits >= MaxTargets || NPCID.Sets.CountsAsCritter[target.type] ? false : null;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			return SwingPose.CapsuleHitsRect(Projectile.Center, Projectile.Center + dir * Length, HitRadius, targetHitbox);
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = Projectile.velocity.X < 0f ? -1 : 1;
			if (JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= PetrifiedMultiplier;
			}
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: true, ref modifiers);   // the throw's skill: Throw Proficiency
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Hits++;
			bool petrified = JadeCurseNPC.Petrified(target), cursed = JadeCurseNPC.Cursed(target);
			JadeCurseNPC.HalfHit(target);
			JadeGlaiveResearch.OnHit(Main.player[Projectile.owner], target, hit, damageDone, petrified, cursed, Projectile);
			if (!Main.dedServ) {
				Sparkle(target.Center, petrified ? 8 : 4);
			}
		}

		/// <summary>The line in <see cref="F.BeamSegment"/> px pieces of the frame for its age (the last cut to fit), the stars at
		/// both ends, all added (alpha 0 in vanilla's premultiplied batch), fading in the last frame; the shared bloom over it.</summary>
		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			float length = Length;
			int frame = Math.Min(F.BeamFrames - 1, (int)((Math.Max(Age, 1f) - 1f) / FadeFrameTicks));
			float fade = frame < F.BeamFrames - 1 ? 1f : MathHelper.Clamp((Lifetime - Age + 1f) / FadeFrameTicks, 0f, 1f);
			Color colour = new Color(255, 255, 255, 0) * fade;
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			Vector2 start = Projectile.Center - Main.screenPosition;
			Vector2 origin = new(0f, F.BeamHeight / 2f);
			int stride = F.BeamHeight + 2;
			if (tex.Height >= F.BeamFrames * stride - 2) {
				for (float t = 0f; t < length; t += F.BeamSegment) {
					int w = (int)Math.Min(F.BeamSegment, length - t);
					if (w <= 0) {
						break;
					}
					Rectangle source = new(0, frame * stride, w, F.BeamHeight);
					Main.EntitySpriteDraw(tex, start + dir * t, source, colour, Projectile.rotation, origin, 1f, SpriteEffects.None);
				}
			}
			if (spark?.IsLoaded == true) {
				int sf = Math.Min(F.SparkFrames - 1, (int)((Math.Max(Age, 1f) - 1f) / SparkFrameTicks));
				Rectangle source = new(0, sf * (F.SparkSize + 2), F.SparkSize, F.SparkSize);
				if (source.Bottom <= spark.Value.Height) {
					Vector2 o = new(F.SparkSize / 2f);
					Main.EntitySpriteDraw(spark.Value, start, source, colour, 0f, o, 1f, SpriteEffects.None);
					Main.EntitySpriteDraw(spark.Value, start + dir * length, source, colour, 0f, o, 1f, SpriteEffects.None);
				}
			}
			if (length > 1f) {
				LaserShaderSystem.QueueBeam(Projectile.Center, Projectile.Center + dir * length, new Color(120, 255, 90),
					30f * Math.Max(0.4f, fade), fade * 0.9f);
			}
			return false;
		}
	}
}

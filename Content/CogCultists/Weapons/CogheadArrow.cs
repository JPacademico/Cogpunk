using System;
using System.IO;
using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// Every arrow off the <see cref="RunespringBow"/> is a coghead arrow (0.85.0, user: "Runespring bow should fire coghead arrows while consuming normal arrows and keeping their added damage and
	/// arrow effects (example: firing this bow with a fire arrow will still shoot an coghead arrow but it will get the fire arrow added damage and fire effect)"). So it still is the arrow that was
	/// spent, of vanilla or of any mod, with its flight, its pierce, its fire and its dust; it only wears a cog for a head, which this draws in its place, and does what a coghead does: Tetanus, and
	/// off each enemy it strikes, once for each it goes through, a cog leaps at another for <see cref="CogShare"/> of its damage, or back at the same one if there is nobody else ("coghead arrows
	/// shoot a cog (deals 70% of the damage) from the enemy onto another enemy on hit (if it pierces it should proc on all pierced targets on hit)").
	/// <para>D2: marked where it is made (the shooter's client, from the bow it came out of), sent as one bit; hits and leaps are the shooter's.</para>
	/// </summary>
	public sealed class CogheadArrow : GlobalProjectile
	{
		public const float CogShare = 0.70f;
		private const float Spin = 0.42f;
		private const int SharedImmunity = 10;                               // vanilla's ticks between two hits of what pierces (decompiled Projectile.Damage: npc.immune[owner] = 10)
		/// <summary>Drawn with its point this far before the arrow's own middle (px), and the cog's middle this far behind the point.</summary>
		private const float Point = 9f, CogAt = 19f;

		private static Asset<Texture2D> shaft, shaftGlow;

		private bool coghead;
		private ulong struckA, struckB, struckC, struckD;                    // who it has struck, a bit each of the 200 enemies there can be

		public override bool InstancePerEntity => true;

		/// <summary>Whatever a bow can shoot: vanilla's and the mods' arrows, and what else counts as a ranged shot.</summary>
		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) {
			return lateInstantiation && entity.friendly && !entity.hostile && (entity.arrow || entity.aiStyle == ProjAIStyleID.Arrow || entity.DamageType.CountsAsClass(DamageClass.Ranged));
		}

		public static bool Is(Projectile projectile) => projectile.TryGetGlobalProjectile(out CogheadArrow arrow) && arrow.coghead;

		public override void Load() {
			shaft = DepthLayers.RequestOptional("Cogpunk/Content/CogCultists/Weapons/CogheadArrow");
			shaftGlow = DepthLayers.RequestOptional("Cogpunk/Content/CogCultists/Weapons/CogheadArrow_Glow");
		}

		public override void Unload() {
			shaft = shaftGlow = null;
		}

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			coghead = source is EntitySource_ItemUse_WithAmmo use && use.Item?.ModItem is RunespringBow;
			if (coghead && projectile.penetrate != 1 && !projectile.usesLocalNPCImmunity && !projectile.usesIDStaticNPCImmunity) {
				projectile.usesLocalNPCImmunity = true;                            // each arrow of a burst strikes on its own count: on vanilla's shared one the second goes through whom the first struck
				projectile.localNPCHitCooldown = SharedImmunity;
			}
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter binaryWriter) => bitWriter.WriteBit(coghead);

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader binaryReader) => coghead = bitReader.ReadBit();

		/// <summary>True the first time for each enemy.</summary>
		private bool First(int npc) {
			ulong bit = 1ul << (npc & 63);
			ref ulong word = ref struckA;
			switch (npc >> 6) {
				case 1:
					word = ref struckB;
					break;
				case 2:
					word = ref struckC;
					break;
				case 3:
					word = ref struckD;
					break;
			}
			if ((word & bit) != 0) {
				return false;
			}
			word |= bit;
			return true;
		}

		/// <summary>The shooter's client. An arrow that strikes the same enemy again (Hellfire's blast after its point, a Luminite arrow's return) throws nothing the second time.</summary>
		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			if (!coghead || projectile.owner != Main.myPlayer || !First(target.whoAmI)) {
				return;
			}
			if (target.active) {
				target.AddBuff(ModContent.BuffType<TetanusDebuff>(), RustedCogTetanus.EnemyTicks);
			}
			if (LeapingRuneCog.Leap(projectile.GetSource_OnHit(target), target, ModContent.ProjectileType<RunespringCog>(), Math.Max(1, (int)MathF.Round(projectile.damage * CogShare)),
				projectile.knockBack, projectile.owner)) {
				RuneCogs.Sparks(target.Center, 6, 3f);
				SoundEngine.PlaySound(SoundID.Item37 with { Volume = 0.35f, Pitch = 0.7f, PitchVariance = 0.15f, MaxInstances = 4 }, target.Center);
			}
		}

		public override void PostAI(Projectile projectile) {
			if (coghead && !Main.dedServ) {
				Lighting.AddLight(projectile.Center, 0.36f, 0.22f, 0.06f);
				if (Main.rand.NextBool(4)) {
					RuneCogs.Sparks(projectile.Center, 1, 0.5f, projectile.velocity * -0.06f, 0.75f);
				}
			}
		}

		/// <summary>The arrow along its flight, and the cog on it, spinning (drawn pictures: it is never turned).</summary>
		public override bool PreDraw(Projectile projectile, ref Color lightColor) {
			if (!coghead || shaft?.IsLoaded != true) {
				return true;
			}
			float show = projectile.Opacity;
			if (show <= 0f) {
				return false;
			}
			Vector2 way = projectile.velocity.SafeNormalize(-Vector2.UnitY), at = projectile.Center + way * (Point - CogAt);
			float turn = way.ToRotation() + MathHelper.PiOver2;                 // its point is up on the picture
			Vector2 origin = new(shaft.Width() * 0.5f, CogAt), screen = at - Main.screenPosition;
			RuneCogs.Halo(at, 48f, 0.30f * show);
			for (int k = 1; k <= 3; k++) {                                       // where it was, as light
				Main.EntitySpriteDraw(shaft.Value, screen - projectile.velocity * (0.55f * k), null, new Color(255, 170, 66, 0) * (show * (0.26f - 0.07f * k)), turn, origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(shaft.Value, screen, null, Color.Lerp(lightColor, Color.White, 0.25f) * show, turn, origin, 1f, SpriteEffects.None);
			if (shaftGlow?.IsLoaded == true) {
				Main.EntitySpriteDraw(shaftGlow.Value, screen, null, Color.White * show, turn, origin, 1f, SpriteEffects.None);
			}
			RuneCogs.Draw(at, (Main.GameUpdateCount + projectile.whoAmI * 7) * Spin * (projectile.velocity.X >= 0f ? 1f : -1f), RuneCogs.Size.Head, show);
			return false;
		}
	}

	/// <summary>What leaps off whoever a <see cref="CogheadArrow"/> strikes.</summary>
	public class RunespringCog : LeapingRuneCog
	{
		protected override DamageClass Kind => DamageClass.Ranged;
	}
}

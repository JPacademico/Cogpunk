using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist
{
	/// <summary>
	/// A gun with a blade whose right click is a quick slash (the Bandit's Dream's, 2026-11-19; the Hellsparkler's,
	/// 2026-12-08: "perform a slash with the right click (just like bandit's dream)"): <see cref="GunbladeSlashPlayer"/>
	/// pays <see cref="SlashSteamCost"/> steam (none when it is 0: the Bandit's Dream, not a Mechanist weapon, since 0.36.0) and throws <see cref="SlashProjectile"/> (a <see cref="GunbladeSlash"/>) at the
	/// cursor for <see cref="SlashMultiplier"/>x the weapon's damage; the gun waits out the slash and <see
	/// cref="SlashPauseTicks"/> more. Both blades share the slash cooldown.
	/// </summary>
	public interface IGunbladeSlash
	{
		int SlashSteamCost { get; }

		float SlashMultiplier { get; }

		int SlashPauseTicks { get; }

		int SlashProjectile { get; }
	}

	/// <summary>
	/// The gunblades' right click (the Metal Wrench's pattern: caught just before the item check, where vanilla takes its
	/// own right clicks, so it is no item use and needs no ammo or use time). The owner's; the slash projectile carries
	/// the aim (<c>ai[0]</c>) and the side (<c>ai[1]</c>) to everyone. Moved here from the Bandit's Dream (0.27.0).
	/// </summary>
	public sealed class GunbladeSlashPlayer : ModPlayer
	{
		public const int SlashCooldownTicks = 5 * 60;
		private uint? lastSlashTick;

		/// <summary>Owner: the short firing lock during the sweep and its recovery.</summary>
		public int SlashTicks;

		public override void PostUpdate() {
			if (SlashTicks > 0) {
				SlashTicks--;
			}
		}

		public override void UpdateDead() {
			SlashTicks = 0;
		}

		public override bool PreItemCheck() {
			if (Player.whoAmI != Main.myPlayer || SlashTicks > 0 || Player.HeldItem?.ModItem is not IGunbladeSlash blade) {
				return true;
			}
			bool rightClick = Player.controlUseTile && Main.mouseRightRelease && !Player.tileInteractionHappened && Player.releaseUseItem
				&& !Player.controlUseItem && !Player.mouseInterface && !Main.HoveringOverAnNPC && !Main.SmartInteractShowingGenuine;
			if (!rightClick || Player.itemAnimation > 0 || Player.CCed || Player.noItems || Player.dead) {
				return true;
			}
			Main.mouseRightRelease = false;                 // the click is used up, as vanilla does with its own
			if (lastSlashTick is uint lastSlash && unchecked(Main.GameUpdateCount - lastSlash) < SlashCooldownTicks) {
				return true;
			}
			if (blade.SlashSteamCost > 0 && !Player.GetModPlayer<SteamPlayer>().TryPayAttack(blade.SlashSteamCost, blade as MechanistWeapon)) {
				return true;
			}
			Vector2 aim = (Main.MouseWorld - Player.MountedCenter).SafeNormalize(Vector2.UnitX * Player.direction);
			Player.direction = aim.X >= 0f ? 1 : -1;
			int damage = (int)Math.Round(Player.GetWeaponDamage(Player.HeldItem) * blade.SlashMultiplier);
			float knockback = Player.GetWeaponKnockback(Player.HeldItem) * 1.5f;
			if (SafeSpawn.TryNewProjectile(Player.GetSource_ItemUse(Player.HeldItem), Player.MountedCenter, aim, blade.SlashProjectile,
				damage, knockback, out Projectile slash, Player.whoAmI, aim.ToRotation(), Player.direction)) {
				GunbladeSlash sweep = slash.ModProjectile as GunbladeSlash;
				lastSlashTick = Main.GameUpdateCount;
				SlashTicks = (sweep?.SweepTicks ?? GunbladeSlash.DefaultSweepTicks) + Math.Max(0, blade.SlashPauseTicks);
				SoundEngine.PlaySound(sweep?.SwingSound ?? SoundID.Item71, Player.Center);
			}
			return true;
		}
	}

	/// <summary>
	/// A gunblade's slash: the whole weapon swept through <see cref="SweepArc"/> radians round the aim in <see
	/// cref="SweepTicks"/> ticks, blade first, out to <see cref="SweepReach"/> px, eased in and out so it whips through the
	/// middle. Each enemy is hit once; every enemy projectile its blade crosses is cut down by <see cref="SkillCut"/>'s rule
	/// (a cut explosive still blows up; the server's copy of this player projectile cuts, authoritative in multiplayer, and
	/// the owner's copy too, so a cut shows at once). A phantom slash follows the blade: a crescent over the sweep's last
	/// <see cref="TrailSweepTicks"/> ticks, added. The Bandit's Dream's slash (2026-11-19, 0.10.0), made a base for every
	/// gunblade in 0.27.0 with the Bandit's Dream's numbers as its defaults.
	/// </summary>
	public abstract class GunbladeSlash : CogpunkProjectile
	{
		public const int DefaultSweepTicks = 8;
		/// <summary>At most this many projectiles cut a tick; found first, then cut, so whatever a cut releases (a blast, a
		/// nuke's spikes) is never cut the same tick.</summary>
		public const int MaxCutsPerTick = 24;

		private static readonly int[] cutBuffer = new int[MaxCutsPerTick];

		/// <summary>The blade met an explosive: it stops cutting for the rest of its sweep, so it never cuts what the blast
		/// releases (a nuke's spikes). Set on the server and on the owner's client alike (the client leaves the explosive itself
		/// to the server but stops cutting too), so both copies cut the same projectiles. Not synced: each copy sees it.</summary>
		private bool metExplosive;

		public virtual int SweepTicks => DefaultSweepTicks;
		protected virtual float SweepArc => 2.4f;
		protected virtual float SweepReach => 80f;
		protected virtual float CutWidth => 16f;
		/// <summary>Blade lines tested across a tick's sweep (0.15 rad apart at most).</summary>
		protected virtual int CutSamples => 4;

		/// <summary>The weapon's texture (drawn turned along the blade, held items turn in vanilla) and its hand hold (game px).</summary>
		protected abstract string WeaponTexture { get; }
		protected abstract float HoldX { get; }
		protected abstract float HoldY { get; }
		/// <summary>How far the drawn blade's tip sits above the line from the hand (radians; below: negative): the drawing
		/// turns by it so the drawn tip lies on the cutting line.</summary>
		protected abstract float DrawTilt { get; }

		/// <summary>The phantom slash's sheet: frame k spans (k + 1) * <see cref="TrailStepRadians"/> behind a blade along +x
		/// from its pivot (the hand).</summary>
		protected abstract Asset<Texture2D> TrailSheet { get; }
		protected virtual int TrailSheetFrames => 8;
		protected virtual int TrailSheetGap => 2;
		protected abstract int TrailFrameW { get; }
		protected abstract int TrailFrameH { get; }
		protected abstract int TrailPivotXPx { get; }
		protected abstract int TrailPivotYPx { get; }
		protected virtual float TrailStepRadians => 12f * MathHelper.Pi / 180f;
		protected virtual int TrailSweepTicks => 3;
		protected virtual float TrailMinSpan => 0.1f;
		protected virtual float TrailFullSpan => 0.9f;
		protected virtual float TrailAlpha => 0.7f;

		protected abstract DamageClass SlashClass { get; }
		protected virtual int SweepDust => DustID.GoldFlame;
		public virtual SoundStyle SwingSound => SoundID.Item71 with { Pitch = 0.2f, Volume = 0.8f };

		public override string Texture => WeaponTexture;

		private float Aim => Projectile.ai[0];
		private int Side => Projectile.ai[1] < 0f ? -1 : 1;
		/// <summary>Ticks of the sweep done (1 on its first, <see cref="SweepTicks"/> on its last); written by AI, read by the
		/// hit test and the drawing, so all three use the same blade. Local, and worked out the same on every side.</summary>
		private int Elapsed => (int)Projectile.localAI[0];

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = SlashClass;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ownerHitCheck = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.timeLeft = SweepTicks;
			Projectile.aiStyle = -1;
			Projectile.hide = true;
		}

		/// <summary>The blade's angle after <paramref name="elapsed"/> ticks of the sweep: from behind the aim to past it, over
		/// the facing side, eased in and out (smoothstep).</summary>
		private float AngleAt(int elapsed) {
			float t = Math.Clamp(elapsed / (float)SweepTicks, 0f, 1f);
			return Aim - Side * SweepArc * 0.5f + Side * SweepArc * (t * t * (3f - 2f * t));
		}

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers || !Main.player[Projectile.owner].active || Main.player[Projectile.owner].dead) {
				Projectile.Kill();
				return;
			}
			Projectile.localAI[0] = Math.Clamp(SweepTicks - Projectile.timeLeft + 1, 1, SweepTicks);   // timeLeft drops after AI
			Player owner = Main.player[Projectile.owner];
			Projectile.Center = owner.MountedCenter;
			float angle = AngleAt(Elapsed);
			Projectile.rotation = angle;
			owner.heldProj = Projectile.whoAmI;
			owner.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, angle - MathHelper.PiOver2);
			if (!metExplosive && (Main.netMode != NetmodeID.MultiplayerClient || Projectile.owner == Main.myPlayer)) {
				CutProjectiles();
			}
			if (!Main.dedServ && Main.rand.NextBool(2)) {
				Vector2 at = Projectile.Center + angle.ToRotationVector2() * Main.rand.NextFloat(SweepReach * 0.5f, SweepReach);
				if (SafeSpawn.TryNewDust(at - new Vector2(2f), 4, 4, SweepDust, out Dust d)) {
					d.noGravity = true;
					d.velocity = (angle + Side * MathHelper.PiOver2).ToRotationVector2() * 2f;
					d.scale = 0.9f;
				}
			}
		}

		/// <summary>Every enemy projectile the blade crosses this tick, found first and then cut (<see cref="SkillCut"/>).</summary>
		private void CutProjectiles() {
			int found = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (found >= cutBuffer.Length) {
					break;
				}
				if (SkillCut.CanCut(p) && SweptBladeHits(SkillCut.CutBox(p))) {
					cutBuffer[found++] = p.whoAmI;
				}
			}
			for (int k = 0; k < found; k++) {
				Projectile p = Main.projectile[cutBuffer[k]];
				if (!p.active) {
					continue;
				}
				if (SkillCut.IsExplosive(p)) {
					metExplosive = true;
				}
				if (SkillCut.Cut(p, Main.player[Projectile.owner]) && !Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.8f, Volume = 0.5f, MaxInstances = 3 }, p.Center);
				}
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => SweptBladeHits(targetHitbox);

		/// <summary>The blade's lines over this tick's sweep (from the last tick's angle to this one's) against a box.</summary>
		private bool SweptBladeHits(Rectangle target) {
			float now = AngleAt(Elapsed);
			float before = AngleAt(Elapsed - 1);
			int samples = Math.Max(2, CutSamples);
			for (int step = 0; step < samples; step++) {
				float point = 0f;
				Vector2 tip = Projectile.Center + MathHelper.Lerp(before, now, step / (float)(samples - 1)).ToRotationVector2() * SweepReach;
				if (Collision.CheckAABBvLineCollision(target.TopLeft(), target.Size(), Projectile.Center, tip, CutWidth, ref point)) {
					return true;
				}
			}
			return false;
		}

		// The phantom slash, then the weapon itself, turned along the blade (held items turn in vanilla), its grip at the hand.
		// Drawn once, by the owner's held-projectile layer (heldProj; hide keeps vanilla's projectile pass from drawing it again).
		public override bool PreDraw(ref Color lightColor) {
			float angle = AngleAt(Elapsed);
			Vector2 hand = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			Asset<Texture2D> trail = TrailSheet;
			if (trail is { IsLoaded: true } && Elapsed > 0) {
				float span = MathF.Abs(angle - AngleAt(Elapsed - TrailSweepTicks));
				if (span >= TrailMinSpan) {
					int frame = Math.Clamp((int)(span / TrailStepRadians + 0.5f), 1, TrailSheetFrames) - 1;
					Rectangle source = new(0, frame * (TrailFrameH + TrailSheetGap), TrailFrameW, TrailFrameH);
					if (source.Bottom <= trail.Value.Height) {
						bool clockwise = Side > 0;                // the angle grows: clockwise on screen
						Vector2 pivot = new(TrailPivotXPx, clockwise ? TrailPivotYPx : TrailFrameH - TrailPivotYPx);
						float opacity = TrailAlpha * MathHelper.Clamp(span / TrailFullSpan, 0.35f, 1f);
						Main.EntitySpriteDraw(trail.Value, hand, source, new Color(255, 255, 255, 0) * opacity, angle, pivot, 1f,
							clockwise ? SpriteEffects.None : SpriteEffects.FlipVertically);   // alpha 0: added onto what is behind it
					}
				}
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			bool left = Math.Cos(angle) < 0;
			SpriteEffects fx = left ? SpriteEffects.FlipVertically : SpriteEffects.None;
			Vector2 origin = new(HoldX, left ? texture.Height - HoldY : HoldY);
			float rotation = angle + (left ? -DrawTilt : DrawTilt);
			Main.EntitySpriteDraw(texture, hand, null, lightColor, rotation, origin, 1f, fx);
			PostDrawWeapon(texture, hand, rotation, origin, fx);
			return false;
		}

		/// <summary>After the weapon is drawn (its glowing parts, for one that has them).</summary>
		protected virtual void PostDrawWeapon(Texture2D texture, Vector2 hand, float rotation, Vector2 origin, SpriteEffects fx) {
		}
	}
}

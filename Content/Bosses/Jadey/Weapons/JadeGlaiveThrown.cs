using System;
using Cogpunk.Content.Gems;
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
using R = Cogpunk.Content.Bosses.Jadey.Weapons.JadeGlaiveRigData;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>
	/// A thrown <see cref="JadeCursedGlaives"/> glaive. It flies straight out at <see cref="ThrowSpeed"/> until it
	/// has gone <see cref="RangeTiles"/> tiles or meets a wall, then turns and flies back through everything to its
	/// thrower's hand (<see cref="ReturnSpeed"/>, turning <see cref="ReturnTurn"/> of the way a tick), where it is
	/// caught. Going out it passes through the first enemy it meets and hits nothing else; coming back the same
	/// (<c>ai[1]</c> counts the phase's hit; the local immunities are cleared as it turns, so the same enemy can be
	/// hit both ways). Its hits lay the jade curse at the glaives' half rate (<see cref="JadeCurseNPC.HalfHit"/>; 0.18.0,
	/// when the x1.5 on enemies turned to jade went).
	/// <para>Boxes: it meets enemies with a <see cref="HitSize"/> px box (the spinning blades' disc) but walls only
	/// with its <see cref="TileSize"/> px middle (<see cref="TileCollideStyle"/>); thrown level from the hand, its
	/// old 60 px box reached under the wielder's feet and bounced off the floor at once.</para>
	/// <para>The owner's projectile: the owner turns it (wall, range) and counts its hits (<c>ai[0]</c> phase,
	/// <c>ai[1]</c> hits, synced with <c>netUpdate</c>); every side flies it home the same way.</para>
	/// <para>0.36.0: free (it cost 10 steam); the Jade Demon Glaive's flies through terrain both ways (<see
	/// cref="ThroughTerrain"/>), and each form spins its own sheet (<see cref="JadeGlaiveArt.SpinSheet"/>), glowing while
	/// infused. The Fellflame Glaive fires <see cref="JadeFellBeam"/> instead while infused (0.36.1), and throws otherwise.</para>
	/// </summary>
	public class JadeGlaiveThrown : CogpunkProjectile
	{
		public const int RangeTiles = 22;
		public const float RangePx = RangeTiles * 16f;
		public const float ThrowSpeed = 16f;
		public const float ReturnSpeed = 18f;
		public const float ReturnTurn = 0.2f;
		public const float CatchDistance = 24f;
		public const int SpinFramesPerTick = 2;
		public const int BlurFrames = 3;                   // the turns just passed, drawn fainter and fainter behind it
		public const int WhooshTicks = 8;
		public const int HitSize = 96;
		public const int TileSize = 20;

		private bool spawnedFellAura;
		private int auraRetryTicks;

		internal bool FellAuraActive => Projectile.ai[2] == 2f;

		private ref float Phase => ref Projectile.ai[0];
		private ref float PhaseHits => ref Projectile.ai[1];
		private ref float Travelled => ref Projectile.localAI[0];
		private ref float Spin => ref Projectile.localAI[1];

		public override void SetStaticDefaults() {
			ProjectileID.Sets.NeedsUUID[Type] = true;
			ProjectileID.Sets.TrailCacheLength[Type] = 6;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = HitSize;                          // enemies: the spinning blades (TileCollideStyle shrinks it for tiles)
			Projectile.height = HitSize;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.timeLeft = 300;
		}

		/// <summary>The Jade Demon Glaive's throw goes through terrain (0.36.0, user: "it should also make so the throw can go
		/// trhough terrain now"): every side reads the owner's synced research, so every side flies it the same way.</summary>
		internal bool ThroughTerrain => JadeGlaiveResearch.FormOf(Main.player[Projectile.owner]) == GlaiveForm.Demon;

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			if (!owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			if (Projectile.owner == Main.myPlayer) {
				UpdateFellAura(owner);
			}
			if (Phase < 0.5f) {
				Projectile.tileCollide = !ThroughTerrain;
			}
			// 0.36.1: the longer forms' spinning blades reach farther: their box grows with the sprite (every side: the form is
			// the owner's synced research), round its centre; walls still meet only TileSize
			int size = JadeGlaiveArt.ThrowHitSize(JadeGlaiveResearch.FormOf(owner));
			if (Projectile.width != size) {
				Projectile.Resize(size, size);
			}
			Spin++;
			if (!Main.dedServ && (int)Spin % WhooshTicks == 1) {
				SoundEngine.PlaySound(SoundID.Item7 with { Pitch = 0.2f, Volume = 0.6f }, Projectile.Center);
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.25f, 0.6f, Projectile.ai[2] != 0f ? 0.12f : 0.4f);
			}
			if (Phase < 0.5f) {
				Travelled += Projectile.velocity.Length();
				if (Projectile.owner == Main.myPlayer && Travelled >= RangePx) {
					TurnBack();
				}
				return;
			}
			Projectile.tileCollide = false;
			Vector2 home = owner.MountedCenter - Projectile.Center;
			float distance = home.Length();
			if (distance < CatchDistance || !float.IsFinite(distance)) {
				Projectile.Kill();
				return;
			}
			Vector2 want = home / distance * ReturnSpeed;
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, ReturnTurn);
		}

		private void UpdateFellAura(Player owner) {
			bool active = JadeGlaiveResearch.HasFellEnergy(owner);
			float fellState = active ? 2f : JadeGlaiveResearch.IsInfused(owner) ? 1f : 0f;
			if (fellState != Projectile.ai[2]) {
				Projectile.ai[2] = fellState;
				Projectile.netUpdate = true;
			}
			if (active && !spawnedFellAura && --auraRetryTicks <= 0) {
				spawnedFellAura = SafeSpawn.TryNewProjectile(Projectile.GetSource_FromAI(), Projectile.Center, Vector2.Zero,
					ModContent.ProjectileType<JadeFellThrowAura>(), JadeGlaiveResearch.ScaleDamage(Projectile.damage, JadeFellThrowAura.DamageScale),
					0f, out _, Projectile.owner, Projectile.projUUID);
				auraRetryTicks = 10;
			}
		}

		/// <summary>The owner: it turns for home; the enemies hit going out may be hit again coming back.</summary>
		private void TurnBack() {
			if (Phase >= 0.5f) {
				return;
			}
			Phase = 1f;
			PhaseHits = 0f;
			Array.Clear(Projectile.localNPCImmunity);
			Projectile.tileCollide = false;
			Projectile.netUpdate = true;
		}

		/// <summary>Walls and floors stop only its middle (<see cref="TileSize"/>), centred; enemies meet the whole box.</summary>
		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			width = TileSize;
			height = TileSize;
			hitboxCenterFrac = new Vector2(0.5f, 0.5f);
			return true;
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Projectile.owner == Main.myPlayer) {
				TurnBack();
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.4f, Volume = 0.6f }, Projectile.Center);
			}
			Projectile.velocity = -oldVelocity * 0.5f;
			return false;
		}

		public override bool? CanHitNPC(NPC target) => PhaseHits >= 1f ? false : null;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = Projectile.velocity.X < 0f ? -1 : 1;
			JadeGlaiveResearch.Modify(Main.player[Projectile.owner], target, thrown: true, ref modifiers);    // the artifact's chain (0.18.0)
		}

		/// <summary>0.18.0 (user: "make so the right click throw also aply jade curse"): the throw curses too, at the glaives'
		/// half rate (<see cref="JadeCurseNPC.HalfHit"/>).</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			PhaseHits = 1f;
			Projectile.netUpdate = true;
			bool petrified = JadeCurseNPC.Petrified(target), cursed = JadeCurseNPC.Cursed(target);
			JadeCurseNPC.HalfHit(target);
			JadeGlaiveResearch.OnHit(Main.player[Projectile.owner], target, hit, damageDone, petrified, cursed, Projectile);
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			bool shattered = JadeCurseNPC.Petrified(target);
			for (int i = 0; i < (shattered ? 12 : 5); i++) {
				if (SafeSpawn.TryNewDust(target.position, target.width, target.height, DustID.GemEmerald, out Dust shard)) {
					shard.velocity = Main.rand.NextVector2Circular(shattered ? 4f : 2.5f, shattered ? 4f : 2.5f);
					shard.noGravity = true;
					shard.scale = shattered ? 1.3f : 1f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Player owner = Main.player[Projectile.owner];
			GlaiveForm form = JadeGlaiveResearch.FormOf(owner);
			Texture2D sheet = JadeGlaiveArt.SpinSheet(form, out int cell);   // 0.36.0: the form's own spin, its own cell
			int frames = Math.Max(1, R.SpinFrames);
			int spin = Projectile.velocity.X < 0f ? -1 : 1;       // it spins the way it flies
			int f = SpinFrame((int)Spin * SpinFramesPerTick * spin, frames);
			Rectangle frame = SpinRect(f, cell);
			if (frame.Bottom > sheet.Height || frame.Right > sheet.Width) {
				return false;
			}
			Vector2 origin = new(cell / 2f);
			Color highlight = Projectile.ai[2] != 0f ? new Color(196, 246, 48) : Color.White;
			Color lit = Color.Lerp(Lighting.GetColor(Projectile.Center.ToTileCoordinates()), highlight, 0.35f);
			for (int k = 2; k >= 1; k--) {
				Vector2 old = Projectile.oldPos[Math.Min(k * 2, Projectile.oldPos.Length - 1)];
				if (old == Vector2.Zero) {
					continue;
				}
				Vector2 trailAt = old + Projectile.Size / 2f - Main.screenPosition;
				Main.EntitySpriteDraw(sheet, new Vector2(MathF.Round(trailAt.X), MathF.Round(trailAt.Y)), frame, lit * (0.3f / k), 0f, origin, 1f, SpriteEffects.None);
			}
			Vector2 at = Projectile.Center - Main.screenPosition;
			Vector2 snapped = new(MathF.Round(at.X), MathF.Round(at.Y));
			// the fan: the turns it passed through this tick and the last, fainter the further back (a blurred disc of blades)
			for (int k = BlurFrames; k >= 1; k--) {
				Rectangle blur = SpinRect(SpinFrame(f - spin * k, frames), cell);
				if (blur.Bottom <= sheet.Height) {
					Main.EntitySpriteDraw(sheet, snapped, blur, lit * (0.5f / (k + 1)), 0f, origin, 1f, SpriteEffects.None);
				}
			}
			Main.EntitySpriteDraw(sheet, snapped, frame, lit, 0f, origin, 1f, SpriteEffects.None);
			if (JadeGlaiveResearch.IsInfused(owner)) {
				JadeGlaiveArt.DrawGlow(sheet, snapped, frame, 0f, origin, SpriteEffects.None, form, JadeGlaiveArt.InfusedStrength());
			}
			return false;
		}

		private static int SpinFrame(int f, int frames) => (f % frames + frames) % frames;

		/// <summary>A turn's cell: the sheet is in columns of <see cref="R.SpinRows"/>; <paramref name="cell"/> is the form's.</summary>
		private static Rectangle SpinRect(int f, int cell) {
			int rows = Math.Max(1, R.SpinRows);
			return new Rectangle(f / rows * (cell + R.Gap), f % rows * (cell + R.Gap), cell, cell);
		}
	}
}

using System;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.Weapons.TheShitgunRigData;

namespace Cogpunk.Content.Secrets.RatFever.Weapons
{
	/// <summary>
	/// The Shitgun, a ranged artifact: the Rat King's own gun (0.67.0, user: "he drops a new artifact ranged weapon called "The Shitgun" (a
	/// playword on shotgun) that should look like a double barrel shotgun"). It takes bullets and makes droppings of them (<see
	/// cref="RatDropping"/>): each barrel throws <see cref="Pellets"/> in a cone and gives whatever they hit the Bubonic Plague.
	/// <para><b>Two barrels</b>: one blast a barrel, <see cref="BlastTicks"/> ticks apart; after the second the gun is broken open, the
	/// empties fly out, two new shells go in and it snaps shut, <see cref="ReloadTicks"/> ticks more. All of it is the use itself: the
	/// second blast's use is longer (<see cref="UseTimeMultiplier"/>, <see cref="UseAnimationMultiplier"/>), so attack speed quickens the
	/// reload too and every side plays it from the use vanilla syncs. Which barrel is next is each side's own count (<see
	/// cref="ShitgunPlayer"/>, set as a use starts: decompiled <c>Player.ApplyItemAnimation</c> calls <c>UseAnimation</c> before it works
	/// out the length); after <see cref="TopUpTicks"/> ticks at rest both barrels are loaded again.</para>
	/// </summary>
	public class TheShitgun : CogpunkItem
	{
		public const int Damage = 32, Pellets = 7;
		public const int BlastTicks = 22, ReloadTicks = 40, TopUpTicks = 110;
		public const float Knockback = 5f, ShotSpeed = 13f, Spread = 0.17f, SpeedVary = 0.16f;

		// the use in nominal ticks (TimeOf): the kick, then, after the second barrel, the reload
		public const float KickPeak = 3f, KickEnd = 15f, KickAngle = 0.34f, KickBack = 9f;
		public const float TipFrom = 15f, OpenAt = 21f, LoadAt = 35f, CloseAt = 45f, ShutAt = 49f, BackAt = 60f;
		public const float ReloadAngle = 0.62f;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 62;
			Item.height = 32;
			Item.DamageType = DamageClass.Ranged;
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = BlastTicks;
			Item.useAnimation = BlastTicks;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                                  // TheShitgunLayer draws it
			Item.UseSound = null;                                      // Blast, on every side
			Item.useAmmo = AmmoID.Bullet;
			Item.shoot = ModContent.ProjectileType<RatDropping>();
			Item.shootSpeed = ShotSpeed;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		// ---- the two barrels -------------------------------------------------------------------------------------------------------

		/// <summary>Every side, as a use starts and before its length is worked out: the next barrel.</summary>
		public override void UseAnimation(Player player) => player.GetModPlayer<ShitgunPlayer>().NextBarrel();

		private static float Length(Player player) => player.GetModPlayer<ShitgunPlayer>().Second ? (BlastTicks + ReloadTicks) / (float)BlastTicks : 1f;

		public override float UseTimeMultiplier(Player player) => Length(player);

		public override float UseAnimationMultiplier(Player player) => Length(player);

		/// <summary>The owner: one barrel's droppings. They start by the player's chest, on the line of the barrels, not at the muzzles 60 px
		/// further on, so whatever stands against the player is hit too; they show once they are out of the gun (ai[0]: the px until then).
		/// </summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			float aim = velocity.ToRotation();
			if (!float.IsFinite(aim)) {
				return false;
			}
			Vector2 way = aim.ToRotationVector2(), centre = player.MountedCenter;
			float inside = 0f;
			Vector2 muzzle = MuzzleAt(player, player.gravDir == -1f ? -aim : aim);
			if (MathSafety.IsFinite(muzzle)) {
				inside = MathHelper.Clamp(Vector2.Dot(muzzle - centre, way), 0f, 80f);
				Vector2 chest = muzzle - way * inside;
				position = Collision.CanHitLine(centre - new Vector2(2f), 4, 4, chest - new Vector2(4f), 8, 8) ? chest : centre;
			}
			int pellet = ModContent.ProjectileType<RatDropping>();             // whatever the bullet was, it is a dropping now
			for (int k = 0; k < Pellets; k++) {
				float turn = ((k + Main.rand.NextFloat(0.1f, 0.9f)) / Pellets * 2f - 1f) * Spread;     // one a slice of the cone: no holes in it
				Vector2 v = velocity.RotatedBy(turn) * Main.rand.NextFloat(1f - SpeedVary, 1f + SpeedVary);
				SafeSpawn.TryNewProjectile(source, position, v, pellet, damage, knockback, out _, player.whoAmI, inside);
			}
			return false;
		}

		// ---- the pose --------------------------------------------------------------------------------------------------------------------

		/// <summary>How far the use is, in ticks at normal attack speed: 0 to <see cref="BlastTicks"/>, or on to the end of the reload.</summary>
		public static float TimeOf(Player player) {
			int total = BlastTicks + (player.GetModPlayer<ShitgunPlayer>().Second ? ReloadTicks : 0);
			return player.itemAnimationMax > 0 ? MathHelper.Clamp(1f - player.itemAnimation / (float)player.itemAnimationMax, 0f, 1f) * total : total;
		}

		private static bool Reloads(Player player) => player.GetModPlayer<ShitgunPlayer>().Second;

		/// <summary>The kick, 0 to 1: up in <see cref="KickPeak"/> ticks, down by <see cref="KickEnd"/>.</summary>
		private static float Kick(float t) => t < KickPeak ? SwingPose.EaseOutCubic(t / KickPeak)
			: t < KickEnd ? 1f - MathHelper.SmoothStep(0f, 1f, (t - KickPeak) / (KickEnd - KickPeak)) : 0f;

		/// <summary>The gun's frame in the hand.</summary>
		public static int FrameAt(Player player) {
			float t = TimeOf(player);
			if (!Reloads(player) || t < OpenAt - 3f || t >= ShutAt) {
				return R.Shut;
			}
			return t < OpenAt ? R.Dropping : t < LoadAt ? R.Open : t < CloseAt ? R.Loaded : R.Closing;
		}

		/// <summary>The way it points, radians, as if the player stood upright: the aim, its kick, and tipped down while it is loaded.</summary>
		public static float Upright(Player player) {
			float aim = player.itemRotation + (player.direction == -1 ? MathHelper.Pi : 0f);
			aim = player.gravDir == -1f ? -aim : aim;
			int side = player.direction == -1 ? -1 : 1;
			float t = TimeOf(player), turned = -side * KickAngle * Kick(t);
			if (Reloads(player) && t > TipFrom) {
				float level = side == 1 ? 0f : MathHelper.Pi;
				float down = MathHelper.WrapAngle(level + side * ReloadAngle - aim);
				float tip = t < OpenAt ? MathHelper.SmoothStep(0f, 1f, (t - TipFrom) / (OpenAt - TipFrom))
					: t < CloseAt ? 1f : 1f - MathHelper.SmoothStep(0f, 1f, (t - CloseAt) / (BackAt - CloseAt));
				turned += down * MathHelper.Clamp(tip, 0f, 1f);
				turned -= side * 0.16f * Bump(t, CloseAt, ShutAt + 4f);       // flicked shut
			}
			return aim + turned;
		}

		private static float Bump(float t, float from, float to) => t <= from || t >= to ? 0f : MathF.Sin((t - from) / (to - from) * MathHelper.Pi);

		private static Player.CompositeArmStretchAmount Stretch(Player player) => Kick(TimeOf(player)) > 0.45f
			? Player.CompositeArmStretchAmount.Quarter : Player.CompositeArmStretchAmount.ThreeQuarters;

		/// <summary>The fist's place in the world with the arm along <paramref name="upright"/>.</summary>
		public static Vector2 Hand(Player player, float upright) {
			Vector2 hand = player.GetFrontHandPosition(Stretch(player), upright - MathHelper.PiOver2);
			if (player.gravDir == -1f) {
				hand.Y = player.position.Y + player.height + (player.position.Y - hand.Y);
			}
			return hand;
		}

		/// <summary>A point of the gun (px from the fist, pointing right) in the world for a gun held along <paramref name="upright"/>.</summary>
		private static Vector2 PointAt(Player player, float upright, float x, float y) {
			float real = player.gravDir == -1f ? -upright : upright;
			float up = (player.direction == -1 ? -1f : 1f) * player.gravDir;     // the side its top is on
			return Hand(player, upright) + new Vector2(x, y * up).RotatedBy(real);
		}

		public static Vector2 MuzzleAt(Player player, float upright) => PointAt(player, upright, R.MuzzleX, R.MuzzleY);

		public static Vector2 BreechAt(Player player, float upright) => PointAt(player, upright, R.BreechX, R.BreechY);

		public override void UseItemFrame(Player player) {
			float upright = Upright(player);
			player.SetCompositeArmFront(true, Stretch(player), upright - MathHelper.PiOver2);
			float t = TimeOf(player);
			if (Reloads(player) && t > OpenAt && t < CloseAt) {              // the other hand brings the shells up to the breech
				float reach = t < LoadAt - 6f ? 0.9f : 0.35f;
				int side = player.direction == -1 ? -1 : 1;
				player.SetCompositeArmBack(true, t < LoadAt - 6f ? Player.CompositeArmStretchAmount.Quarter : Player.CompositeArmStretchAmount.ThreeQuarters,
					upright - MathHelper.PiOver2 + side * reach);
			}
		}

		// ---- the bang (clients; the Rat King's too) ---------------------------------------------------------------------------------------

		private static readonly SoundStyle Bang = SoundID.Item36 with { Pitch = -0.25f, PitchVariance = 0.1f, Volume = 1f, MaxInstances = 4 };
		private static readonly SoundStyle Raspberry = SoundID.Item16 with { Pitch = -0.2f, PitchVariance = 0.25f, Volume = 0.55f, MaxInstances = 4 };

		/// <summary>One barrel going off at <paramref name="muzzle"/>: the bang and what it sounds like, the flash, its smoke, crumbs.</summary>
		public static void Blast(Vector2 muzzle, Vector2 way, float volume = 1f) {
			if (Main.dedServ || !MathSafety.IsFinite(muzzle) || !MathSafety.IsFinite(way)) {
				return;
			}
			SoundEngine.PlaySound(Bang with { Volume = MathHelper.Clamp(volume, 0f, 1.3f) }, muzzle);
			SoundEngine.PlaySound(Raspberry, muzzle);
			FrameBurst.TryPlay<ShitgunFlash>(muzzle + way * 16f);
			for (int k = 0; k < 9; k++) {
				if (SafeSpawn.TryNewDust(muzzle - new Vector2(5f), 10, 10, k % 3 == 1 ? DustID.Poop : DustID.Smoke, out Dust d, 0f, 0f, 60,
					k % 3 == 0 ? RatDropping.Stink : default)) {
					d.velocity = way.RotatedByRandom(0.5) * Main.rand.NextFloat(1.5f, 6f);
					d.noGravity = k % 3 != 1;
					d.scale = Main.rand.NextFloat(0.9f, 1.3f);
				}
			}
		}

		/// <summary>An empty shell out of the breech.</summary>
		public static void EjectShell(Entity from, Vector2 at, Vector2 velocity) {
			if (!Main.dedServ && ModContent.TryFind("Cogpunk/Shitgun_GoreShell", out ModGore shell)) {
				SafeSpawn.TryNewGore(from.GetSource_Misc("Cogpunk:Shell"), at - new Vector2(8f, 4f), velocity, shell.Type, out _);
			}
		}
	}

	/// <summary>Which barrel a player fires next (each side counts for itself, from the synced uses), and, on clients, the gun's noises at
	/// their marks in the use.</summary>
	public sealed class ShitgunPlayer : ModPlayer
	{
		/// <summary>The use running now is the second barrel's: a reload follows it.</summary>
		public bool Second { get; private set; }

		private uint started;
		private float lastTime = -1f;

		internal void NextBarrel() {
			uint now = Main.GameUpdateCount;
			Second = !Second && started != 0 && now - started < TheShitgun.TopUpTicks;
			started = now;
			lastTime = -1f;
		}

		public override void UpdateDead() {
			Second = false;
			started = 0;
		}

		public override void PostUpdate() {
			if (Main.dedServ) {
				return;
			}
			if (Player.itemAnimation <= 0 || Player.HeldItem?.ModItem is not TheShitgun) {
				lastTime = -1f;
				return;
			}
			float t = TheShitgun.TimeOf(Player), before = lastTime;
			lastTime = t;
			if (before >= t) {
				return;
			}
			float upright = TheShitgun.Upright(Player);
			if (before < 0.5f && t >= 0.5f) {
				float aim = Player.itemRotation + (Player.direction == -1 ? MathHelper.Pi : 0f);
				TheShitgun.Blast(TheShitgun.MuzzleAt(Player, Player.gravDir == -1f ? -aim : aim), aim.ToRotationVector2());
			}
			if (!Second) {
				return;
			}
			if (Passed(before, t, TheShitgun.OpenAt)) {
				SoundEngine.PlaySound(SoundID.Unlock with { Pitch = -0.4f, Volume = 0.8f }, Player.Center);
				for (int k = 0; k < 2; k++) {
					TheShitgun.EjectShell(Player, TheShitgun.BreechAt(Player, upright), Player.velocity * 0.4f
						+ new Vector2(-Player.direction * (1.6f + k * 0.9f), (-3.2f - k * 0.7f) * Player.gravDir));
				}
			}
			if (Passed(before, t, TheShitgun.LoadAt)) {
				SoundEngine.PlaySound(SoundID.Unlock with { Pitch = 0.5f, Volume = 0.45f }, Player.Center);
			}
			if (Passed(before, t, TheShitgun.ShutAt)) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.45f, Volume = 0.4f }, Player.Center);
			}
		}

		private static bool Passed(float before, float now, float mark) => before < mark && now >= mark;
	}

	/// <summary>The gun in the hand while it is used: its frame for the moment (shut, broken open, loaded), turned about the fist along the
	/// arm, mirrored facing left (and upside down) so its lit side stays up; between the body and the front arm, as vanilla's held items.
	/// </summary>
	public sealed class TheShitgunLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> held;
		private static int type = -1;                                  // resolved on first use, after loading

		public override void Load() {
			held = DepthLayers.RequestOptional("Cogpunk/Content/Secrets/RatFever/Weapons/TheShitgun_Held");
		}

		public override void Unload() {
			held = null;
			type = -1;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (type < 0) {
				type = ModContent.ItemType<TheShitgun>();
			}
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && player.HeldItem.type == type && !player.dead && !player.frozen && !player.JustDroppedAnItem;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (held?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			float upright = TheShitgun.Upright(player);
			Rectangle source = new(0, TheShitgun.FrameAt(player) * (R.CellHeight + 2), R.CellWidth, R.CellHeight);
			Vector2 back = upright.ToRotationVector2() * -KickPx(player);
			back.Y *= player.gravDir;
			Vector2 hand = TheShitgun.Hand(player, upright) + back + drawInfo.Position - player.position - Main.screenPosition;
			if (!float.IsFinite(upright) || !MathSafety.IsFinite(hand) || source.Bottom > held.Value.Height) {
				return;
			}
			bool left = player.direction == -1, upsideDown = player.gravDir == -1f;
			float drawn = left ? MathHelper.Pi : 0f;                    // the sheet points right; its mirrored copy left
			float rotation = upsideDown ? -(upright - drawn) : upright - drawn;
			Vector2 origin = new(left ? R.CellWidth - R.GripX : R.GripX, upsideDown ? R.CellHeight - R.GripY : R.GripY);
			SpriteEffects effects = (left ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (upsideDown ? SpriteEffects.FlipVertically : SpriteEffects.None);
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			drawInfo.DrawDataCache.Add(new DrawData(held.Value, new Vector2((int)hand.X, (int)hand.Y), source, player.HeldItem.GetAlpha(light), rotation, origin,
				1f, effects));
		}

		private static float KickPx(Player player) {
			float t = TheShitgun.TimeOf(player);
			return t < TheShitgun.KickPeak ? TheShitgun.KickBack * t / TheShitgun.KickPeak
				: t < TheShitgun.KickEnd ? TheShitgun.KickBack * (1f - (t - TheShitgun.KickPeak) / (TheShitgun.KickEnd - TheShitgun.KickPeak)) : 0f;
		}
	}

	/// <summary>The blast at the muzzles: fire, then a brown puff with something green in it.</summary>
	public sealed class ShitgunFlash : FrameBurst
	{
		protected override int Cell => R.FlashCell;
		protected override int Frames => R.FlashFrames;
		protected override int TicksPerFrame => 3;
		protected override Vector3 Light => new(1f, 0.65f, 0.25f);
	}

	/// <summary>What a dropping leaves where it lands.</summary>
	public sealed class DroppingSplat : FrameBurst
	{
		protected override int Cell => R.SplatCell;
		protected override int Frames => R.SplatFrames;
		protected override int TicksPerFrame => 3;

		public override Color? GetAlpha(Dust dust, Color lightColor) => lightColor;
	}
}

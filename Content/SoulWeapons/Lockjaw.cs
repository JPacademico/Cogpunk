using System;
using System.IO;
using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Content.Bosses.TrashTr0m.Weapons;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Content.Mechanist.Buffs;
using Cogpunk.Core.Combat;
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
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.SoulWeapons
{
	/// <summary>
	/// Lockjaw (0.96.0, user, 2026-12-30: "add a new hardmode lance with big range crafted using the tetanus and the scorpion sting lance and souls of might"; what tetanus is called when it has got one by the jaw): a
	/// scorpion's tail of iron rings that slide out of each other, a claw at its end and the sting in it. The two lances' moves (<see cref="ChargedLanceProjectile"/>) at twice their reach: thrusts of <see cref="ReachTiles"/>
	/// tiles that strike out and back, a charge of five steps, whose lunge goes a tile further for each.
	/// <para>It gives tetanus (<see cref="TetanusDebuff"/>) and, in place of the Stingspear's poison, venom; the point still bites <see cref="TipBonusPercent"/>% harder; and a lunge at full charge shuts its jaws on whoever it
	/// strikes: they can't move for <see cref="LockTicks"/> ticks (<see cref="StunnedNPC"/>: no boss).</para>
	/// <para>0.97.0 (user: "lockjaw lance should be a bis smaller (not in range) right now is covers much of the player. Also add some phanton frames so the motion looks cooler"): two thirds as big as it was, its butt by the
	/// hand instead of behind the back, the same reach.</para>
	/// <para>Anchor: Excalibur, the sword of the same bars and souls' stage (docs/balance/weapons.csv), measured beside it; the reach is its strength, the narrow line it strikes along its price.</para>
	/// </summary>
	public class Lockjaw : CogpunkItem, IHeldGlow
	{
		public const int Damage = 44, UseTime = 30, Souls = 20;
		public const float ReachTiles = 17f, LungeTilesEach = 1f;
		public const int ChargeStepTicks = 15, ChargeStepPercent = 50, MaxChargeSteps = 5;             // the Tetanus's time, for less of it: x3.5
		public const int TipBonusPercent = 50, TetanusTicks = 120, VenomTicks = 150, LockTicks = 60;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(TipBonusPercent, ChargeStepPercent * MaxChargeSteps, TetanusDebuff.DamageTakenPercent);

		public override void SetStaticDefaults() {
			ItemID.Sets.Spears[Type] = true;
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 6f;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;                       // hold to keep thrusting, re-aimed every time
			Item.noMelee = true;                         // the lance does the hitting
			Item.noUseGraphic = true;
			Item.shoot = ModContent.ProjectileType<LockjawProjectile>();
			Item.shootSpeed = 1f;                        // only the direction is used
			Item.width = 44;
			Item.height = 44;
			Item.value = Item.sellPrice(gold: 6);
			Item.rare = ItemRarityID.Pink;
		}

		public override bool AltFunctionUse(Player player) => true;

		public override bool CanUseItem(Player player) => player.ownedProjectileCounts[Item.shoot] < 1;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			float mode = player.altFunctionUse == 2 ? ChargedLanceProjectile.Charging : ChargedLanceProjectile.Quick;
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI, ai0: mode);
			return false;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Tetanus>()
				.AddIngredient<Stingspear>()
				.AddIngredient(ItemID.SoulofMight, Souls)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>
	/// Lockjaw in the hand (<see cref="ChargedLanceProjectile"/>): its grip stays by the hand while the rings slide out along the rod (<see cref="Length"/>), so it strikes along all of it. The jaws open as it is charged and as
	/// it goes out, and shut on what they strike.
	/// <para>Phantom frames (0.97.0): it leaves its own earlier poses behind, in the light of its souls: where its claw and its rings were on each of the last <see cref="Phantoms"/> ticks, dimmer the older; a lunge's are
	/// brighter for each step stored.</para>
	/// </summary>
	public class LockjawProjectile : ChargedLanceProjectile
	{
		// the sheet: pictures side by side, pointing right, the rod's line in the middle (art/soulweapons/make_lockjaw_art.py)
		private const int High = 44, Rings = 6, GripWide = 36, RingWide = 16, RodAt = 92, RodWide = 16, HeadAt = 110, HeadStride = 52, HeadWide = 50, HeadPoint = 48;
		private static readonly int[] ringAt = { 38, 38, 56, 56, 74, 74 };
		private const float GripLong = 31f, HeadLong = 45f, ButtBehind = 12f, ButtAhead = 12f;
		private const int SnapTicks = 5, Phantoms = 7;

		private static Asset<Texture2D> glow, flash;

		private int snapped = -1;                          // ticks since the jaws shut (its owner: a hit, or the way back; the others hear of a bite)
		private bool bit;                                  // they shut on somebody (sent: 0.98.0, until then the others saw them shut only on the way back)
		private readonly (Vector2 way, float tip, int jaws)[] was = new (Vector2, float, int)[Phantoms];             // its last poses, the newest first (clients)
		private int seen;

		protected override int LanceItemType => ModContent.ItemType<Lockjaw>();
		protected override float ReachTiles => Lockjaw.ReachTiles;
		protected override float LungeTiles => Lockjaw.ReachTiles + Lockjaw.LungeTilesEach * ChargeSteps;
		protected override float RestReach => 92f;
		protected override int ChargeStepTicks => Lockjaw.ChargeStepTicks;
		protected override int ChargeStepPercent => Lockjaw.ChargeStepPercent;
		protected override int MaxChargeSteps => Lockjaw.MaxChargeSteps;
		protected override Asset<Texture2D> Glow => null;              // drawn with its parts
		protected override Asset<Texture2D> Flash => flash;
		protected override float ShaftWidth => 14f;
		protected override float TipLength => 32f;
		protected override int StepDust => DustID.BlueTorch;
		protected override int FullDust => DustID.BlueTorch;
		protected override int HitDustA => DustID.GemEmerald;

		/// <summary>From the butt, which stays by the hand and comes forward a little as it reaches out, to the point.</summary>
		protected override float Length {
			get {
				float out_ = MathHelper.Clamp((TipDistance - RestReach) / (Lockjaw.ReachTiles * 16f - RestReach), 0f, 1f);
				return Math.Max(GripLong + HeadLong + 14f, TipDistance - MathHelper.Lerp(-ButtBehind, ButtAhead, out_));
			}
		}

		public override string Texture => "Cogpunk/Content/SoulWeapons/LockjawParts";

		public override void SetStaticDefaults() {
			glow = TryRequest("Cogpunk/Content/SoulWeapons/LockjawParts_Glow");
			flash = TryRequest("Cogpunk/Content/Bosses/TrashTr0m/Weapons/TetanusFlash");
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 600;
		}

		public override void Unload() => glow = flash = null;

		public override void AI() {
			if (!Main.dedServ && TipDistance > 0f) {                                         // where it was, before it moves on
				Array.Copy(was, 0, was, 1, Phantoms - 1);
				was[0] = (Projectile.velocity, TipDistance, Jaws);
				seen = Math.Min(seen + 1, Phantoms);
			}
			base.AI();
			if (snapped >= 0) {
				snapped++;
			}
			else if (!Charges && ComesBack) {
				Snap(false);
			}
		}

		public override void SendExtraAI(BinaryWriter writer) => writer.Write(bit);

		public override void ReceiveExtraAI(BinaryReader reader) {
			if (reader.ReadBoolean()) {
				Snap(true);
			}
		}

		private void Snap(bool bites) {
			if (snapped >= 0) {
				return;
			}
			snapped = 0;
			bit = bites;
			if (bites && Projectile.owner == Main.myPlayer) {
				Projectile.netUpdate = true;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = bites ? -0.35f : 0.35f, Volume = bites ? 0.75f : 0.25f, MaxInstances = 3 }, TipWorld);
			}
		}

		protected override void ModifyLanceHit(NPC target, ref NPC.HitModifiers modifiers) {
			if (TipHit(target)) {
				modifiers.SourceDamage *= 1f + Lockjaw.TipBonusPercent / 100f;
				for (int k = 0; k < 6 && !Main.dedServ; k++) {
					if (SafeSpawn.TryNewDust(TipWorld - new Vector2(3f), 6, 6, DustID.GemEmerald, out Dust d)) {
						d.velocity = Main.rand.NextVector2CircularEdge(2.4f, 2.4f);
						d.noGravity = true;
					}
				}
			}
		}

		protected override void OnLanceHit(NPC target, NPC.HitInfo hit, int damageDone) {
			target.AddBuff(ModContent.BuffType<TetanusDebuff>(), Lockjaw.TetanusTicks);
			target.AddBuff(BuffID.Venom, Lockjaw.VenomTicks);
			Snap(true);
			if (Lunges && ChargeSteps >= Lockjaw.MaxChargeSteps) {
				StunnedNPC.TryStun(target, Lockjaw.LockTicks, through: true);
			}
		}

		// --- drawing: the parts along the aim, the outer ones over the inner; the lamps come on one by one with the charge ---

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Vector2 way = Projectile.velocity, middle = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			float length = Length, charge = ChargeSteps / (float)Lockjaw.MaxChargeSteps;
			Vector2 hand = middle - way * (TipDistance - length * 0.5f);
			if (Charges && charge > 0.5f && !Main.gamePaused) {
				middle += new Vector2(0f, Main.rand.Next(-1, 2) * (charge >= 1f ? 2f : 1f)).RotatedBy(Projectile.rotation);
			}
			Vector2 butt = middle - way * (length * 0.5f), point = middle + way * (length * 0.5f);
			Color color = Projectile.GetAlpha(lightColor);
			SpriteEffects flip = Projectile.direction < 0 ? SpriteEffects.FlipVertically : SpriteEffects.None;
			Rectangle head = new(HeadAt + Jaws * HeadStride, 0, HeadWide, High);
			if (!Charges) {
				for (int k = seen - 1; k >= 0; k--) {                    // its phantoms, under it
					Phantom(sheet, hand, k, flip, Lunges ? 0.70f + 0.08f * ChargeSteps : 0.75f);
				}
			}
			float from = GripLong, to = length - HeadLong;
			for (float at = from - 6f; at < to + 6f; at += RodWide) {
				int wide = (int)Math.Min(RodWide, to + 6f - at);
				Part(sheet, butt + way * at, new Rectangle(RodAt, 0, wide, High), color, flip, 0f, 0f);
			}
			Part(sheet, point, head, color, flip, HeadPoint, 1f);
			for (int k = Rings - 1; k >= 0; k--) {
				float lit = Charges || Lunges ? MathHelper.Clamp(ChargeSteps - k, 0f, 1f) : 0f;
				Part(sheet, butt + way * MathHelper.Lerp(from, to, (k + 0.5f) / Rings), new Rectangle(ringAt[k], 0, RingWide, High), color, flip, RingWide * 0.5f, 0.35f + 0.65f * lit);
			}
			Part(sheet, butt, new Rectangle(0, 0, GripWide, High), color, flip, 0f, 0.6f);
			if (Lunges && ChargeSteps > 0 && flash?.IsLoaded == true) {
				DrawFlash(flash.Value, middle);
			}
			return false;
		}

		/// <summary>How far the jaws are open now: shut, half, wide.</summary>
		private int Jaws => snapped >= 0 ? snapped < SnapTicks ? 1 : 0 : Charges ? ChargeSteps > 3 ? 2 : ChargeSteps > 0 ? 1 : 0 : Lunges ? 2 : 1;

		/// <summary>One of its last poses, from the hand as it is now: added light, no solid colour. One that has hardly moved since isn't drawn, or a lance held out would burn.</summary>
		private void Phantom(Texture2D sheet, Vector2 hand, int k, SpriteEffects flip, float strength) {
			(Vector2 way, float tip, int jaws) = was[k];
			if (Vector2.DistanceSquared(way * tip, Projectile.velocity * TipDistance) < 100f) {
				return;
			}
			float fade = strength * (1f - (k + 1f) / (Phantoms + 1f)), rotation = way.ToRotation(), from = Math.Min(GripLong, tip - HeadLong - 1f), to = tip - HeadLong;
			Color light = Color.Lerp(new Color(150, 214, 255, 0), new Color(74, 110, 244, 0), k / (float)Phantoms) * fade;
			Vector2 origin = new(0f, High * 0.5f);
			Main.EntitySpriteDraw(sheet, hand + way * from, new Rectangle(RodAt, 0, RodWide, High), light, rotation, origin, new Vector2((to - from + 4f) / RodWide, 1f), flip);
			for (int n = 0; n < Rings; n++) {
				Main.EntitySpriteDraw(sheet, hand + way * MathHelper.Lerp(from, to, (n + 0.5f) / Rings), new Rectangle(ringAt[n], 0, RingWide, High), light * 0.7f, rotation, new Vector2(RingWide * 0.5f, High * 0.5f), 1f, flip);
			}
			Main.EntitySpriteDraw(sheet, hand + way * tip, new Rectangle(HeadAt + jaws * HeadStride, 0, HeadWide, High), light, rotation, new Vector2(HeadPoint, High * 0.5f), 1f, flip);
		}

		private void Part(Texture2D sheet, Vector2 at, Rectangle source, Color color, SpriteEffects flip, float x, float lit) {
			Vector2 origin = new(x, High * 0.5f);
			Main.EntitySpriteDraw(sheet, at, source, color, Projectile.rotation, origin, 1f, flip);
			if (lit > 0f && glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, source, Color.White * lit, Projectile.rotation, origin, 1f, flip);
			}
		}
	}
}

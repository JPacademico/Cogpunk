using System;
using System.Collections.Generic;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Scrap.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// Runespring Whip, the summoner's weapon of the Enchanted Cog (0.83.0, <see cref="RuneCogs"/>): the Cogspring Whip in gilt links, an Enchanted Cog at its tip. Whoever it
	/// strikes is marked (<see cref="RunespringMark"/>): summons hit them harder, and each time one does a cog springs out of them at somebody else (0.85.0, user: "when a summon procs its tag
	/// effect on a enemy it launches a cog that leaps to another enemy instead of this circling cog effect"; <see cref="RunespringTagCog"/>).
	/// <para>Anchor: adamantite and titanium make no whip, so the whips of their time, the Cool Whip (decompiled 1.4.4 <c>Item.SetDefaults</c> 4911: 45 damage, 30 ticks) and the Firecracker
	/// (4912: 37), measured with the same summons out.</para>
	/// </summary>
	public class RunespringWhip : CogpunkItem, IHeldGlow
	{
		public const int Damage = 38;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RunespringMark.TagDamage);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<RunespringWhipLash>(), Damage, 2.5f, 5f);
			Item.width = 56;
			Item.height = 50;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		public override bool MeleePrefix() => true;

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<CogspringWhip>()
				.AddIngredient<EnchantedCog>(RuneCogs.Cost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>The whip's tag: minions and sentries deal <see cref="TagDamage"/> more to a marked enemy (as <c>TarWhipDebuff</c>, ExampleMod 1.4.4's <c>ExampleWhipDebuff</c>).</summary>
	public class RunespringMark : CogpunkBuff
	{
		public const int TagDamage = 9, TagTicks = 240;

		public override void SetStaticDefaults() {
			BuffID.Sets.IsATagBuff[Type] = true;
		}
	}

	/// <summary>What the mark does to a hit of a summon's: more damage and, no oftener than every <see cref="CogEvery"/> ticks for each enemy, a cog. Any player's summon does it, as with vanilla's
	/// tags; the cog is that player's, and the count is kept where their hits are worked out, their own client.</summary>
	public sealed class RunespringMarkNPC : GlobalNPC
	{
		public const int CogDamage = 20, CogEvery = 20;
		public const float CogKnockback = 3f;

		private static readonly uint[] rested = new uint[Main.maxNPCs + 1];

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => true;          // anybody can be marked

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (!projectile.npcProj && !projectile.trap && projectile.IsMinionOrSentryRelated && npc.HasBuff<RunespringMark>()) {
				modifiers.FlatBonusDamage += RunespringMark.TagDamage * ProjectileID.Sets.SummonTagDamageMultiplier[projectile.type];
			}
		}

		public override void OnHitByProjectile(NPC npc, Projectile projectile, NPC.HitInfo hit, int damageDone) {
			if (projectile.owner != Main.myPlayer || projectile.npcProj || projectile.trap || !projectile.IsMinionOrSentryRelated || !npc.HasBuff<RunespringMark>()) {
				return;
			}
			uint now = Main.GameUpdateCount;
			ref uint ready = ref rested[npc.whoAmI];
			if (now < ready && ready - now <= CogEvery) {
				return;
			}
			int damage = Math.Max(1, (int)Main.player[projectile.owner].GetTotalDamage(DamageClass.Summon).ApplyTo(CogDamage));
			if (LeapingRuneCog.Leap(projectile.GetSource_OnHit(npc), npc, ModContent.ProjectileType<RunespringTagCog>(), damage, CogKnockback, projectile.owner)) {
				ready = now + CogEvery;
				RuneCogs.Sparks(npc.Center, 5, 2.8f);
				SoundEngine.PlaySound(SoundID.Item37 with { Volume = 0.30f, Pitch = 0.8f, PitchVariance = 0.15f, MaxInstances = 3 }, npc.Center);
			}
		}
	}

	/// <summary>The lash (<see cref="LashProjectile"/>): gilt links, a collar every so many, its cog spinning at the tip.</summary>
	public class RunespringWhipLash : LashProjectile
	{
		private const int Width = 16, Height = 28, Collar = 5;
		private const float LinkStep = 8f;
		private static Asset<Texture2D> glow;

		protected override float Range => 1.1f;
		protected override Color Sheen => new(255, 176, 76);
		protected override float TipLong => 0f;
		protected override int SparkDust => DustID.GoldFlame;

		public override void Load() {
			glow = DepthLayers.RequestOptional("Cogpunk/Content/CogCultists/Weapons/RunespringWhipLash_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<RunespringMark>(), RunespringMark.TagTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * 0.8f);
			RuneCogs.Sparks(target.Center, 6, 3f);
		}

		protected override void LashSeen(float done) {
			Lighting.AddLight(Points[^1], 0.45f, 0.28f, 0.08f);
			if (Main.rand.NextBool(3)) {
				RuneCogs.Sparks(Points[^1], 1, 0.7f, scale: 0.8f);
			}
		}

		protected override void DrawLash(Texture2D sheet, List<Vector2> on, float done, float seen, float from) {
			float whole = LashRibbon.Measure(on);
			int links = Math.Min(200, (int)(whole / LinkStep));
			for (int k = 0; k < links; k++) {                                  // counted from the tip, as all of them: they come out of the hand
				float along = whole - k * LinkStep;
				if (along < Math.Max(14f, whole * from)) {
					break;
				}
				Vector2 at = LashRibbon.At(along, out float way);
				Part(sheet, at, way - MathHelper.PiOver2, 1, 5f, seen);
				if (k % Collar == Collar - 1) {
					Part(sheet, at, way - MathHelper.PiOver2, 2, 6f, seen);
				}
			}
			if (from <= 0f) {
				Part(sheet, on[0], (on[1] - on[0]).ToRotation() - MathHelper.PiOver2, 0, 8f, 1f);
				RuneCogs.Halo(on[^1], 56f, 0.38f);
				RuneCogs.Draw(on[^1], (float)Main.timeForVisualEffects * 0.42f * Projectile.spriteDirection, RuneCogs.Size.Small);
			}
		}

		private static void Part(Texture2D sheet, Vector2 at, float turn, int kind, float middle, float seen) {
			Rectangle source = new(0, kind * Height, Width, Height);
			Vector2 screen = at - Main.screenPosition, origin = new(Width * 0.5f, middle);
			Main.EntitySpriteDraw(sheet, screen, source, Color.Lerp(Lighting.GetColor(at.ToTileCoordinates()), Color.White, 0.25f) * seen, turn, origin, 1f, SpriteEffects.None);
			if (kind != 1 && glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, screen, source, Color.White * seen, turn, origin, 1f, SpriteEffects.None);
			}
		}
	}

	/// <summary>What springs out of a marked enemy when a summon strikes them.</summary>
	public class RunespringTagCog : LeapingRuneCog
	{
		protected override DamageClass Kind => DamageClass.Summon;
	}
}

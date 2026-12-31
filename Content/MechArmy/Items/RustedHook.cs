using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.MechArmy.Items
{
	/// <summary>
	/// The Rusted Hook (0.99.0, user, 2026-12-30: "add a pre hardmode hook called rusted hook that can rarely drop from enemies on the mech invasion"): a crane's grab on a chain, one claw at a time. It reaches a little less far than the
	/// best of the gem hooks and flies and hauls faster than any of them; the Bat Hook reaches further and hauls harder still (<see cref="RustedHookProjectile"/>).
	/// </summary>
	public class RustedHook : CogpunkItem
	{
		/// <summary>Any of the army's soldiers while it is on the march (the Goblin Army's Harpoon: 1 in 200), and the Jaeger.</summary>
		public const int SoldierOdds = 200, JaegerOdds = 20;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RustedHookProjectile.ReachTiles);

		public override void SetDefaults() {
			Item.CloneDefaults(ItemID.AmethystHook);
			Item.shoot = ModContent.ProjectileType<RustedHookProjectile>();
			Item.shootSpeed = RustedHookProjectile.LaunchSpeed;
			Item.width = 36;
			Item.height = 42;
			Item.rare = ItemRarityID.Orange;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
		}

		/// <summary>For the army's enemies' loot: the Trapper and the Boombat live elsewhere too, and leave none there.</summary>
		internal static IItemDropRule Drop(int odds = SoldierOdds) => ItemDropRule.ByCondition(new OnTheMarch(), ModContent.ItemType<RustedHook>(), odds);

		private sealed class OnTheMarch : IItemDropRuleCondition
		{
			private static LocalizedText text;

			public bool CanDrop(DropAttemptInfo info) => ModContent.GetInstance<MechArmyInvasion>().Active && !info.IsInSimulation;

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => (text ??= Language.GetOrRegister("Mods.Cogpunk.DropConditions.MechArmy")).Value;
		}
	}

	/// <summary>
	/// The claw: vanilla's grappling hook (aiStyle 7) with numbers of its own. Decompiled 1.4.4 for comparison (reach px, launch, pull): Diamond Hook 450, 12.5, 11; Fish Hook 400, 13, 11; Ivy Whip 400, 13, 11 (three claws); Bat Hook
	/// 500, 13.5, 14. It flies open and shuts on what it bites; the chain is drawn link by link, broad side and edge in turn.
	/// </summary>
	public class RustedHookProjectile : CogpunkProjectile
	{
		public const int ReachTiles = 27;
		public const float LaunchSpeed = 13.5f, Return = 15f, Pull = 13f;
		private const int FrameH = 36, Frames = 2, LinkW = 12, LinkH = 14, LinkStep = 10;

		private static Asset<Texture2D> chain;

		private ref float State => ref Projectile.ai[0];                 // vanilla's: 0 flying, 1 coming back, 2 holding

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.SingleGrappleHook[Type] = true;
			chain = DepthLayers.RequestOptional("Cogpunk/Content/MechArmy/Items/RustedHookChain");
		}

		public override void Unload() => chain = null;

		public override void SetDefaults() => Projectile.CloneDefaults(ProjectileID.GemHookAmethyst);

		public override float GrappleRange() => ReachTiles * 16f;

		public override void NumGrappleHooks(Player player, ref int numHooks) => numHooks = 1;

		public override void GrappleRetreatSpeed(Player player, ref float speed) => speed = Return;

		public override void GrapplePullSpeed(Player player, ref float speed) => speed = Pull;

		/// <summary>After vanilla's: the claws shut as it takes hold.</summary>
		public override void PostAI() {
			int frame = State == 2f ? 1 : 0;
			if (frame == 1 && Projectile.frame == 0 && !Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.35f, Volume = 0.45f }, Projectile.Center);
				for (int k = 0; k < 6 && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, k % 2 == 0 ? DustID.Iron : DustID.Copper, out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(2.6f, 2.6f);
						d.scale = Main.rand.NextFloat(0.7f, 1.1f);
					}
				}
			}
			Projectile.frame = frame;
		}

		/// <summary>The chain, from the grab's ring to its owner's hand; vanilla's own isn't drawn.</summary>
		public override bool PreDrawExtras() {
			if (chain?.IsLoaded != true) {
				return true;
			}
			Vector2 hand = Main.player[Projectile.owner].MountedCenter, way = hand - Projectile.Center;
			float length = way.Length();
			if (length < 1f || !float.IsFinite(length)) {
				return false;
			}
			way /= length;
			float turn = way.ToRotation() - MathHelper.PiOver2;
			int links = Math.Min(64, (int)((length - 14f) / LinkStep));      // never more than its reach and what a fast fall adds
			for (int k = 0; k <= links; k++) {
				Vector2 at = Projectile.Center + way * (16f + k * LinkStep);
				Main.EntitySpriteDraw(chain.Value, at - Main.screenPosition, new Rectangle(k % 2 * (LinkW + 2), 0, LinkW, LinkH), Lighting.GetColor(at.ToTileCoordinates()), turn, new Vector2(LinkW, LinkH) * 0.5f, 1f, SpriteEffects.None);
			}
			return false;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, Frames - 1) * (FrameH + 2), sheet.Width, FrameH);
			Main.EntitySpriteDraw(sheet, Projectile.Center - Main.screenPosition, source, lightColor, Projectile.rotation, source.Size() * 0.5f, Projectile.scale, SpriteEffects.None);
			return false;
		}
	}
}

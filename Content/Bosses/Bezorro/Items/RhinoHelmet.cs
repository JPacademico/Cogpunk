using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>
	/// The Rhino Helmet, Bezorro's own, the first artifact worn as armor (0.70.0, user: "make so defeating bezorro rewards a new melee artifact
	/// head armor piece called "Rhino Helmet""): <see cref="Defense"/> defense, +<see cref="MeleeDamage"/>% melee damage and +<see
	/// cref="MeleeCrit"/>% melee critical strike chance, +<see cref="MeleeSpeed"/>% melee speed (0.98.0, user: "keep the melee speed to the rhino helmet but make it 10% now instead of 12%"; 0.97.0 had taken it away), and it completes any set that a melee
	/// or a classless helmet would (<see cref="ArtifactArmorSets"/>). Its horns bounce shots back (<see cref="RhinoHelmetPlayer"/>). Its node chain: <see cref="RhinoHelmetChain"/> (0.96.0).
	/// <para>Anchor: the Chlorophyte Mask, the melee helmet of the stage after all four mechanical bosses, where his hall opens since 0.94.0 (decompiled 1.4.4: 25 defense, 16% melee damage, 6% melee critical
	/// strike chance), and it bounces what strikes it; the Hallowed Mask until then. The horns are taller than a head's frame, so <see cref="RhinoHornsLayer"/> draws them. It looks the same whatever its chain has become
	/// (0.98.0, user: "Keep the previous design and make it so it does not change independent on what bifurcation the player chooses"; two forms of their own in 0.97.0).</para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class RhinoHelmet : CogpunkItem, IArtifactArmor
	{
		public const int Defense = 20, MeleeDamage = 12, MeleeCrit = 12, MeleeSpeed = 10;      // 0.72.0 (user; 28, 15 and 15 before); the speed: 0.98.0 (user; 12, and none in 0.97.0)
		public const int BounceChance = 15;                        // 0.80.0 (user): percent
		public const float BounceShare = 0.5f;                     // of its damage the bounced shot deals; with Thick Skinned, of the hit its wearer still takes

		public ArmorClasses SetClass => ArmorClasses.Melee;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(MeleeDamage, MeleeCrit, MeleeSpeed, BounceChance, (int)(BounceShare * 100f));

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
			Terraria.ID.ArmorIDs.Head.Sets.DrawHead[Item.headSlot] = false;     // it covers the whole head
		}

		public override void SetDefaults() {
			Item.width = 34;
			Item.height = 34;
			Item.defense = Defense;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Melee) += MeleeDamage / 100f;
			player.GetCritChance(DamageClass.Melee) += MeleeCrit;
			player.GetAttackSpeed(DamageClass.Melee) += MeleeSpeed / 100f;
			player.GetModPlayer<RhinoHelmetPlayer>().Worn = true;
		}

		public override void ModifyTooltips(System.Collections.Generic.List<TooltipLine> tooltips) => RhinoHelmetChain.Tell(tooltips, Mod, Main.LocalPlayer);
	}

	/// <summary>The helmet's horns (<c>RhinoHelmet_Horns.png</c>, facing right), over the head: placed and turned as vanilla places the head
	/// (decompiled <c>PlayerDrawLayers.DrawPlayer_21_Head</c>), moved up with it as it bobs (<c>Main.OffsetsPlayerHeadgear</c>), dyed with it.</summary>
	public sealed class RhinoHornsLayer : PlayerDrawLayer
	{
		/// <summary>Where the head's 40 x 56 frame starts in the horns' cell.</summary>
		public const int FrameX = 16, FrameY = 34;

		private static Asset<Texture2D> horns;
		private static int slot = -1;

		public override void Load() {
			horns = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Bezorro/Items/RhinoHelmet_Horns");
		}

		public override void Unload() {
			horns = null;
			slot = -1;
		}

		public override bool IsHeadLayer => true;

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.Head);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (slot < 0) {
				slot = EquipLoader.GetEquipSlot(Mod, nameof(RhinoHelmet), EquipType.Head);
			}
			return drawInfo.drawPlayer.head == slot && slot > 0;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (horns?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			int frame = player.bodyFrame.Height > 0 ? player.bodyFrame.Y / player.bodyFrame.Height : 0;
			float bob = frame >= 0 && frame < Main.OffsetsPlayerHeadgear.Length ? Main.OffsetsPlayerHeadgear[frame].Y - 2f : 0f;      // 0, or -2 on a step
			Vector2 at = new Vector2((int)(drawInfo.Position.X - Main.screenPosition.X - player.bodyFrame.Width / 2 + player.width / 2),
				(int)(drawInfo.Position.Y - Main.screenPosition.Y + player.height - player.bodyFrame.Height + 4f))
				+ player.headPosition + drawInfo.headVect + new Vector2(0f, bob * player.gravDir);
			Texture2D texture = horns.Value;
			bool left = (drawInfo.playerEffect & SpriteEffects.FlipHorizontally) != 0, down = (drawInfo.playerEffect & SpriteEffects.FlipVertically) != 0;
			Vector2 origin = new(left ? texture.Width - FrameX - player.bodyFrame.Width + drawInfo.headVect.X : FrameX + drawInfo.headVect.X,
				down ? texture.Height - FrameY - player.bodyFrame.Height + drawInfo.headVect.Y : FrameY + drawInfo.headVect.Y);
			drawInfo.DrawDataCache.Add(new DrawData(texture, at, null, drawInfo.colorArmorHead, player.headRotation, origin, 1f, drawInfo.playerEffect) {
				shader = drawInfo.cHead,
			});
		}
	}
}

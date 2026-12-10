using System;
using System.IO;
using Cogpunk.Content.Junkyard.NPCs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.DataStructures;
using Terraria.Enums;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;

namespace Cogpunk.Content.Jungle.Accessories
{
	public sealed class HoneyGelly : CogpunkItem
	{
		// The same NPC types as Royal Gel in Player.ApplyEquipFunctional. Variants share the base NPC type.
		private static readonly int[] RoyalGelSlimes = {
			NPCID.BlueSlime, NPCID.MotherSlime, NPCID.LavaSlime, NPCID.DungeonSlime, NPCID.CorruptSlime,
			NPCID.IlluminantSlime, NPCID.Slimer, NPCID.Gastropod, NPCID.ToxicSludge, NPCID.IceSlime,
			NPCID.Crimslime, NPCID.SpikedIceSlime, NPCID.SpikedJungleSlime, NPCID.UmbrellaSlime, NPCID.RainbowSlime,
			NPCID.SlimeMasked, NPCID.SlimeRibbonWhite, NPCID.SlimeRibbonGreen, NPCID.SlimeRibbonYellow,
			NPCID.SlimeRibbonRed, NPCID.SandSlime, NPCID.ShimmerSlime, NPCID.GoldenSlime,
		};
		private static readonly int[] Bees = {
			NPCID.Bee, NPCID.BeeSmall, NPCID.Hornet, NPCID.MossHornet, NPCID.HornetFatty, NPCID.HornetHoney,
			NPCID.HornetLeafy, NPCID.HornetSpikey, NPCID.HornetStingy,
		};

		internal static bool IsBee(int type) => Array.IndexOf(Bees, type) >= 0;

		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 1;

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 26;
			Item.accessory = true;
			Item.expert = true;
			Item.rare = ItemRarityID.Expert;
			Item.value = Item.sellPrice(gold: 4);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.strongBees = true;
			player.GetModPlayer<HoneyGellyPlayer>().Equipped = true;
			foreach (int type in RoyalGelSlimes) {
				player.npcTypeNoAggro[type] = true;
			}
			foreach (int type in Bees) {
				player.npcTypeNoAggro[type] = true;
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient(ItemID.RoyalGel)
				.AddIngredient(ItemID.HiveBackpack)
				.AddTile(TileID.TinkerersWorkbench)
				.Register();
		}
	}

	internal sealed class LivingTarGelProtection : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) =>
			entity.type == ItemID.RoyalGel || entity.type == ModContent.ItemType<HoneyGelly>();

		public override void UpdateAccessory(Item item, Player player, bool hideVisual) =>
			player.npcTypeNoAggro[ModContent.NPCType<LivingTar>()] = true;
	}

	internal sealed class HoneyGellyPlayer : ModPlayer
	{
		internal bool Equipped;

		internal static bool IsWearing(Player player) => player.GetModPlayer<HoneyGellyPlayer>().Equipped;

		public override void ResetEffects() => Equipped = false;
	}

	internal sealed class HoneyGellyTargeting : ModSystem
	{
		public override void Load() {
			try {
				On_NPC.GetTargetData += RetargetBees;
			}
			catch (Exception e) {
				SafeLog.Error("HoneyGelly.Targeting", e);
			}
		}

		private static NPCAimedTarget RetargetBees(On_NPC.orig_GetTargetData orig, NPC npc, bool ignorePlayerTankPets) {
			NPCAimedTarget target = orig(npc, ignorePlayerTankPets);
			if (target.Type is not (NPCTargetType.Player or NPCTargetType.PlayerTankPet) || !HoneyGelly.IsBee(npc.type)
				|| (uint)npc.target >= Main.maxPlayers || !HoneyGellyPlayer.IsWearing(Main.player[npc.target])) {
				return target;
			}

			// Ordinary bees also naturally attack nearby non-bee NPCs. Keep those targets eligible.
			bool ordinaryBee = npc.type is NPCID.Bee or NPCID.BeeSmall;
			NPCUtils.TargetSearchResults alternative = NPCUtils.SearchForTarget(npc,
				ordinaryBee ? NPCUtils.TargetSearchFlag.All : NPCUtils.TargetSearchFlag.Players,
				static player => !HoneyGellyPlayer.IsWearing(player), ordinaryBee ? NPCUtils.SearchFilters.NonBeeNPCs : null);
			if (alternative.FoundTarget) {
				npc.target = alternative.NearestTargetIndex;
				npc.targetRect = alternative.NearestTargetHitbox;
			if (npc.ShouldFaceTarget(ref alternative)) {
				npc.FaceTarget();
			}
				return orig(npc, ignorePlayerTankPets);
			}

			// The flight AI still reads the aim position when no target is valid. Give it its own center to idle in place.
			return new NPCAimedTarget(npc) { Type = NPCTargetType.None };
		}
	}

	internal sealed class HoneyGellyStinger : GlobalProjectile
	{
		private bool fromHornet;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => entity.type == ProjectileID.Stinger;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			fromHornet = source is EntitySource_Parent { Entity: NPC npc } && HoneyGelly.IsBee(npc.type);
		}

		public override bool CanHitPlayer(Projectile projectile, Player target) => !fromHornet || !HoneyGellyPlayer.IsWearing(target);

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter writer) => bitWriter.WriteBit(fromHornet);

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader reader) => fromHornet = bitReader.ReadBit();
	}
}

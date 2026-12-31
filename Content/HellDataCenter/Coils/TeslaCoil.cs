using Cogpunk.Content.Artifacts;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Coils
{
	/// <summary>The Tesla coil as an item (0.99.0, user, 2026-12-30: "the top chest should contain one for the player to place were he wants"): one a world, in the data center's highest locker. It is the same coil as the ones that
	/// stand there (<see cref="PowerPylonTile"/>), and strikes its owner as gladly as anybody else.
	/// <para>An artifact since 0.102.0 (user, 2026-12-31: "make so the tesla coil of the data center chest is now an artifact placeable item ... I will give the artifact node chain later"): its room opens once the building's own six have fed
	/// (<see cref="Vault.CoilVault"/>).</para></summary>
	public class TeslaCoil : CogpunkItem, IHeldGlow
	{
		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(TeslaCoilEntity.ChargeTicks / 60, TeslaCoilEntity.ReachTiles);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                            // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<PowerPylonTile>());
			Item.width = 32;
			Item.height = 44;
			Item.rare = ModContent.RarityType<ArtifactRarity>();
			Item.maxStack = 1;
			Item.value = Item.sellPrice(gold: 5);
		}
	}
}

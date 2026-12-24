using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Umbuzeiro
{
	/// <summary>
	/// Muda do Umbuzeiro (0.63.0, user: "rewarding a 'Muda do Umbuzeiro' a artifact decoration/structure (no artifact chain node)
	/// that plants another brazilian plum tree were the player plants it (same effects and appearance of the other plum tree,
	/// without menu/interactability)"): the Umbuzeiro Sagrado quest's reward, once per world (an artifact, without a record node).
	/// It plants a <see cref="BrazilianPlumTreeTile"/> where it is placed: the same unbreakable tree, guarding its columns to the
	/// world's spawn against the evil, without the quest's menu (only the world's first tree has one).
	/// </summary>
	public class MudaDoUmbuzeiro : CogpunkItem
	{
		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                        // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.DefaultToPlaceableTile(ModContent.TileType<BrazilianPlumTreeTile>());
			Item.width = 30;
			Item.height = 48;
			Item.maxStack = 1;
			Item.value = Item.sellPrice(gold: 5);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}
	}
}

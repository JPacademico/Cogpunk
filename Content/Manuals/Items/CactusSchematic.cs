using Microsoft.Xna.Framework;
using Terraria.ID;

namespace Cogpunk.Content.Manuals.Items
{
	/// <summary>
	/// The Cactus Schematic, Mechactus's crafting manual: its first defeat in a world leaves one for every player
	/// who fought (<see cref="ManualDrop"/>). See <see cref="CraftingManual"/>.
	/// </summary>
	public class CactusSchematic : CraftingManual
	{
		protected override Vector3 GlowLight => new(0.45f, 0.80f, 0.30f);

		protected override int SparkDust => DustID.Meteorite;

		protected override int Rarity => ItemRarityID.LightRed;
	}
}

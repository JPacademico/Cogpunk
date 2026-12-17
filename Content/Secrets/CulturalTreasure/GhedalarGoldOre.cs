using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	public sealed class GhedalarGoldOre : CogpunkItem
	{
		private Guid sourceWorld;

		internal bool BelongsHere => sourceWorld != Guid.Empty && sourceWorld == Main.ActiveWorldFileData?.UniqueId;

		internal static Item CreateForWorld() {
			Item item = new(ModContent.ItemType<GhedalarGoldOre>());
			((GhedalarGoldOre)item.ModItem).sourceWorld = Main.ActiveWorldFileData.UniqueId;
			return item;
		}

		public override void SetStaticDefaults() => Item.ResearchUnlockCount = 0;

		public override void SetDefaults() {
			Item.width = 26;
			Item.height = 24;
			Item.maxStack = 1;
			Item.rare = ItemRarityID.Orange;
		}

		public override void SaveData(TagCompound tag) => tag["World"] = sourceWorld.ToString("N");

		public override void LoadData(TagCompound tag) => Guid.TryParse(tag.GetString("World"), out sourceWorld);

		public override void NetSend(BinaryWriter writer) => writer.Write(sourceWorld.ToByteArray());

		public override void NetReceive(BinaryReader reader) => sourceWorld = new Guid(reader.ReadBytes(16));
	}

	public sealed class GhedalarGoldOreTile : CogpunkTile
	{
		public override void SetStaticDefaults() {
			Main.tileSolid[Type] = true;
			Main.tileBlockLight[Type] = true;
			Main.tileFrameImportant[Type] = true;
			Main.tileMergeDirt[Type] = true;
			Main.tileSpelunker[Type] = true;
			TileID.Sets.Ore[Type] = true;
			MineResist = 1.5f;
			DustType = DustID.Gold;
			HitSound = SoundID.Tink;
			AddMapEntry(new Color(223, 185, 78), CreateMapEntryName());
		}

		public override bool CanExplode(int i, int j) => false;

		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) => false;

		public override IEnumerable<Item> GetItemDrops(int i, int j) {
			if (CulturalTreasureSystem.TryUnbury(i, j)) {
				yield return GhedalarGoldOre.CreateForWorld();
			}
		}
	}
}

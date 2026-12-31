using System.Collections.Generic;
using System.IO;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Ascension.Items
{
	/// <summary>
	/// A Hollow Orb with an improved stat in it (user, 2026-12-31: "tooltip of the hollow orb should say whitch stat is there. filled hollow orbs cant stack on the inventory"): an item of its own, so that neither a split stack nor a
	/// merged one can ever double or lose what it holds. The light in it has the colour of its stat.
	/// </summary>
	public class FilledHollowOrb : CogpunkItem
	{
		private static Asset<Texture2D> core;
		private TagCompound kept;                                   // a stat this version doesn't know: saved again as it came

		public StatLine Line { get; private set; }
		public bool Holds => Line.Value != 0f;

		public static Item With(StatLine line) {
			Item orb = new(ModContent.ItemType<FilledHollowOrb>());
			if (orb.ModItem is FilledHollowOrb filled) {
				filled.Line = line;
			}
			return orb;
		}

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;
			ItemID.Sets.ItemNoGravity[Type] = true;
			core = DepthLayers.RequestOptional(Texture + "_Core");
		}

		public override void Unload() => core = null;

		public override void SetDefaults() {
			Item.width = Item.height = 28;
			Item.maxStack = 1;
			Item.rare = ItemRarityID.LightPurple;
			Item.value = 0;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			if (Holds) {
				int at = tooltips.FindIndex(static l => l.Mod == "Terraria" && l.Name == "Tooltip0");
				tooltips.Insert(at < 0 ? tooltips.Count : at, new TooltipLine(Mod, "HeldStat", AscendedItem.ImprovedText(Line)) { OverrideColor = AscendedItem.ImprovedColor });
			}
		}

		/// <summary>One colour a stat, an accessory's twin of it the same.</summary>
		internal static Color ColorOf(StatKind kind) => kind switch {
			StatKind.Damage or StatKind.AllDamage => new Color(236, 84, 60),
			StatKind.Speed or StatKind.MeleeSpeed => new Color(255, 214, 90),
			StatKind.Crit or StatKind.AllCrit => new Color(255, 138, 40),
			StatKind.Size => new Color(150, 210, 90),
			StatKind.Knockback => new Color(196, 150, 104),
			StatKind.Velocity or StatKind.MoveSpeed => new Color(110, 224, 208),
			StatKind.Mana or StatKind.MaxMana => new Color(92, 140, 255),
			StatKind.Steam => new Color(222, 230, 236),
			_ => new Color(176, 190, 214),
		};

		private void Core(SpriteBatch sb, Vector2 at, Rectangle? frame, Color light, float turn, Vector2 origin, float scale) {
			if (Holds && core?.IsLoaded == true) {
				sb.Draw(core.Value, at, frame, ColorOf(Line.Kind).MultiplyRGBA(light), turn, origin, scale, SpriteEffects.None, 0f);
			}
		}

		public override void PostDrawInInventory(SpriteBatch spriteBatch, Vector2 position, Rectangle frame, Color drawColor, Color itemColor, Vector2 origin, float scale) =>
			Core(spriteBatch, position, frame, drawColor, 0f, origin, scale);

		public override void PostDrawInWorld(SpriteBatch spriteBatch, Color lightColor, Color alphaColor, float rotation, float scale, int whoAmI) {
			if (core?.IsLoaded == true) {
				Vector2 half = core.Size() * 0.5f;
				Core(spriteBatch, Item.Bottom - Main.screenPosition - new Vector2(0f, half.Y), null, Color.White, rotation, half, scale);
			}
		}

		// ---- kept and sent ----------------------------------------------------------------------------------------------------------------------------------------

		public override void SaveData(TagCompound tag) {
			if (kept != null || Holds) {
				tag["stat"] = kept ?? AscendedItem.Pack(Line);
			}
		}

		public override void LoadData(TagCompound tag) {
			TagCompound saved = tag.GetCompound("stat");
			Line = AscendedItem.Unpack(saved, out StatLine line) ? line : default;
			kept = Holds || saved.Count == 0 ? null : saved;
		}

		public override void NetSend(BinaryWriter writer) {
			AscendedItem.Send(writer, Line);
			writer.Write(kept != null);
			if (kept != null) {
				TagIO.Write(kept, writer);
			}
		}

		public override void NetReceive(BinaryReader reader) {
			Line = AscendedItem.Receive(reader);
			kept = reader.ReadBoolean() ? TagIO.Read(reader) : null;
		}
	}
}

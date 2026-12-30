using System;
using System.Collections.Generic;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>What an attack is made of, where that matters to who it hits.</summary>
	public enum HitElement : byte { None, Electric, Holy, Fire }

	/// <summary>A blade in one of the element sets that is of its element only at times (the Firesaw burns only while its fire runs).</summary>
	public interface IElementAtTimes
	{
		bool HasElementNow(Player wielder);
	}

	/// <summary>
	/// Who is weak to what (0.85.0: machines to electricity, the undead to the holy, a fifth more; 0.88.0, user: "mech enemies and bosses should take 10% more electric damage ... change the other
	/// situational damage weakness to 10% aswell instead of 20%"): the enemies by their group (<see cref="CogpunkSets.Mechanical"/>, <see cref="CogpunkSets.IsUndead"/>), the attacks by the sets of
	/// what they are made of (<see cref="CogpunkSets.ElectricShot"/>, <see cref="CogpunkSets.HolyShot"/> and the blades'), or by being of the <see cref="HolyDamageClass"/>. Vanilla's weapons are in
	/// the sets too; an item that is either says so in its tooltip (<see cref="ElementTooltip"/>). Electricity also counts how charged its victim is (<see cref="ElectricCharge"/>), added to the
	/// weakness, and what hurts a player can be electric, too (<see cref="OfHurt"/>).
	/// <para><b>Water</b> (0.90.0, user: "make so enemies on water or with the wet effect recieve 10% extra electric damage and -10% fire damage"): an enemy that is <see cref="Wet"/> takes <see
	/// cref="WetPercent"/>% more from electricity, added to the rest, and as much less from <see cref="HitElement.Fire"/>: the blows of whatever is flame itself (<see cref="CogpunkSets.FireShot"/>)
	/// and the burning after it (<see cref="Burns"/>). Whatever is water (<see cref="CogpunkSets.WaterShot"/>) leaves an enemy wet for <see cref="WetTicks"/> ticks (0.91.0, user: "yes water weapons
	/// should make enemies wet"; <see cref="Drench"/>).</para>
	/// </summary>
	public static class Elements
	{
		public const int WeaknessPercent = 10, WetPercent = 10;
		public const float Weakness = 1f + WeaknessPercent / 100f;

		/// <summary>How long a hit of water leaves an enemy wet: long enough to put one weapon away and take out the other. The Water Gun, which does nothing else, has vanilla's own 25 s.</summary>
		public const int WetTicks = 10 * 60, WaterGunTicks = 1500;

		public static HitElement OfShot(int type, DamageClass kind = null) {
			if (kind is HolyDamageClass) {
				return HitElement.Holy;
			}
			if (type <= ProjectileID.None || type >= CogpunkSets.ElectricShot.Length) {
				return HitElement.None;
			}
			return CogpunkSets.ElectricShot[type] ? HitElement.Electric : CogpunkSets.HolyShot[type] ? HitElement.Holy : CogpunkSets.FireShot[type] ? HitElement.Fire : HitElement.None;
		}

		public static HitElement Of(Projectile projectile) => OfShot(projectile.type, projectile.DamageType);

		/// <summary>The item's own swing, in <paramref name="wielder"/>'s hand if somebody swings it now.</summary>
		public static HitElement OfBlade(Item item, Player wielder = null) {
			int type = item.type;
			if (item.DamageType is HolyDamageClass) {
				return HitElement.Holy;
			}
			if (type <= ItemID.None || type >= CogpunkSets.ElectricBlade.Length) {
				return HitElement.None;
			}
			HitElement element = CogpunkSets.ElectricBlade[type] ? HitElement.Electric : CogpunkSets.HolyBlade[type] ? HitElement.Holy : CogpunkSets.FireBlade[type] ? HitElement.Fire : HitElement.None;
			return element != HitElement.None && wielder != null && item.ModItem is IElementAtTimes blade && !blade.HasElementNow(wielder) ? HitElement.None : element;
		}

		/// <summary>What an item attacks with, by its swing or by what it shoots.</summary>
		public static HitElement Of(Item item) {
			if (item.damage <= 0) {
				return HitElement.None;
			}
			HitElement blade = OfBlade(item);
			return blade != HitElement.None ? blade : OfShot(item.shoot);
		}

		/// <summary>What a blow that no projectile, item or touch explains is made of, while it lands (a grab attack's: <see cref="Templates.GrabAttack.Strike"/>).</summary>
		internal static HitElement Striking;

		/// <summary>What has just hurt a player: a shot, a touch (<see cref="ElectricCharge.Touch"/>), another player's blade, or <see cref="Striking"/>.</summary>
		public static HitElement OfHurt(PlayerDeathReason source) {
			if (Striking != HitElement.None) {
				return Striking;
			}
			if (source == null) {
				return HitElement.None;
			}
			if (source.SourceProjectileType > ProjectileID.None) {
				return OfShot(source.SourceProjectileType);
			}
			int npc = source.SourceNPCIndex;
			if (npc >= 0 && npc < Main.maxNPCs && Main.npc[npc].active) {
				return ElectricCharge.Touch(Main.npc[npc]) ? HitElement.Electric : HitElement.None;
			}
			return source.SourceItem != null ? OfBlade(source.SourceItem) : HitElement.None;
		}

		/// <summary>In water, or with the Wet effect on it or on the whole it is a part of (<see cref="Drench"/>). Lava, honey and shimmer are no water. What passes through walls never notices the water
		/// it is in (decompiled <c>NPC.UpdateNPC_Inner</c>: no collision, no <c>wet</c>), so there the tiles are asked.</summary>
		public static bool Wet(NPC npc) => npc.HasBuff(BuffID.Wet) || npc.realLife >= 0 && ElectricCharge.Bearer(npc).HasBuff(BuffID.Wet)
			|| (npc.noTileCollide ? InWater(npc) : npc.wet && !npc.lavaWet && !npc.honeyWet && !npc.shimmerWet);

		/// <summary>Does what this item throws, casts or shoots leave enemies wet? (A rocket's own shot hangs on what fires it: the item has none.)</summary>
		public static bool Drenches(Item item) => item.type == ItemID.WetRocket || item.shoot > ProjectileID.None && item.shoot < CogpunkSets.WaterShot.Length && CogpunkSets.WaterShot[item.shoot];

		/// <summary>The striking client: water has hit <paramref name="npc"/>. What it hit drips (vanilla's own look), and if that is a part of something bigger, the whole counts as wet.</summary>
		internal static void Drench(NPC npc) {
			Soak(npc);
			NPC whole = ElectricCharge.Bearer(npc);
			if (whole.whoAmI != npc.whoAmI) {
				Soak(whole);
			}
		}

		/// <summary>At most one message a second for a stream of hits (vanilla sends every debuff given, new or not).</summary>
		private static void Soak(NPC npc) {
			if (!npc.active || npc.life <= 0) {
				return;
			}
			int at = npc.FindBuffIndex(BuffID.Wet);
			if (at < 0 || npc.buffTime[at] < WetTicks - 60) {
				npc.AddBuff(BuffID.Wet, WetTicks);
			}
		}

		/// <summary>Vanilla's own test (decompiled <c>Collision.WetCollision</c>: a strip 10 px wide and half as tall as they are, in the middle of them), for water alone.</summary>
		private static bool InWater(NPC npc) {
			if (!MathSafety.IsFinite(npc.position)) {
				return false;
			}
			int wide = Math.Min(10, npc.width), tall = npc.height / 2;
			float left = npc.Center.X - wide / 2, top = npc.Center.Y - tall / 2;
			int x0 = (int)(left / 16f), x1 = (int)((left + wide) / 16f), y0 = (int)(top / 16f), y1 = Math.Min(y0 + 40, (int)((top + tall) / 16f));
			for (int x = x0; x <= x1; x++) {
				for (int y = y0; y <= y1; y++) {
					if (TileSafety.TryGetTile(x, y, out Tile tile) && tile.LiquidAmount > 0 && tile.LiquidType == LiquidID.Water && top + tall > y * 16 + 16 - tile.LiquidAmount / 16f) {
						return true;                                       // its surface is over their feet
					}
				}
			}
			return false;
		}

		/// <summary>How many times its damage this enemy takes from it: 1, or <see cref="Weakness"/>, and what its charge and the water on it add or take away.</summary>
		public static float Factor(NPC npc, HitElement element) => element switch {
			HitElement.Electric => Conducts(npc) + ElectricCharge.Of(npc) * ElectricCharge.PercentEach / 100f,
			HitElement.Holy => CogpunkSets.IsUndead(npc) ? Weakness : 1f,
			HitElement.Fire => Wet(npc) ? 1f - WetPercent / 100f : 1f,
			_ => 1f,
		};

		/// <summary>How many times over electricity hurts this enemy, without the charge it has: a machine, a wet one, both.</summary>
		public static float Conducts(NPC npc) => (CogpunkSets.IsMechanical(npc) ? Weakness : 1f) + (Wet(npc) ? WetPercent / 100f : 0f);

		/// <summary>The weakness on a hit that vanilla works out. A holy-class hit is its source damage and nothing else (<see cref="HolyDamageClass"/>), so there it is that which grows.</summary>
		internal static void Apply(NPC npc, HitElement element, ref NPC.HitModifiers modifiers) {
			float more = Factor(npc, element);
			if (more == 1f) {
				return;
			}
			if (modifiers.DamageType is HolyDamageClass) {
				modifiers.SourceDamage *= more;
			}
			else {
				modifiers.FinalDamage *= more;
			}
		}

		/// <summary>The striking client: the machine and the water arc, the dead one's rot burns off in white light, and fire on something wet goes up in steam.</summary>
		internal static void Show(NPC npc, HitElement element) {
			if (Main.dedServ || Factor(npc, element) == 1f) {
				return;
			}
			if (element == HitElement.Fire) {
				Steam(npc);
				return;
			}
			int kind = element == HitElement.Electric ? DustID.Electric : DustID.AncientLight;
			for (int k = 0; k < 5 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, kind, out Dust d, 0f, 0f, 60)) {
					d.velocity = Main.rand.NextVector2Circular(3.2f, 3.2f);
					d.noGravity = true;
					d.scale = element == HitElement.Electric ? 0.75f : 0.9f;
				}
			}
		}

		private static void Steam(NPC npc) {
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.Smoke, out Dust d, 0f, 0f, 120, new Color(226, 234, 238), 1.1f)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-0.7f, 0.7f), -Main.rand.NextFloat(0.8f, 2f));
					d.noGravity = true;
				}
			}
		}
	}

	/// <summary>On every enemy: any of them can be charged (0.88.0; the machines and the undead alone before).</summary>
	public sealed class ElementalWeakness : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		public override void ModifyHitByItem(NPC npc, Player player, Item item, ref NPC.HitModifiers modifiers) => Elements.Apply(npc, Elements.OfBlade(item, player), ref modifiers);

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) => Elements.Apply(npc, Elements.Of(projectile), ref modifiers);

		public override void OnHitByItem(NPC npc, Player player, Item item, NPC.HitInfo hit, int damageDone) => Elements.Show(npc, Elements.OfBlade(item, player));

		public override void OnHitByProjectile(NPC npc, Projectile projectile, NPC.HitInfo hit, int damageDone) {
			Elements.Show(npc, Elements.Of(projectile));
			if (CogpunkSets.WaterShot[projectile.type]) {
				Elements.Drench(npc);
			}
		}
	}

	/// <summary>A line on every electric, holy, fiery and watery weapon, arrow and vial: what it is, and who takes more or less from it. Holy Water has two.</summary>
	public sealed class ElementTooltip : GlobalItem
	{
		private static readonly Color electric = new(140, 226, 255), fire = new(255, 176, 96), water = new(120, 170, 255);
		internal static readonly Color Holy = HolyCombatText.DamageColor;
		private static LocalizedText electricLine, holyLine, fireLine, waterLine;

		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => lateInstantiation && (Elements.Of(entity) != HitElement.None || Elements.Drenches(entity));

		public override void SetStaticDefaults() {
			electricLine = Language.GetOrRegister("Mods.Cogpunk.Elements.Electric");
			holyLine = Language.GetOrRegister("Mods.Cogpunk.Elements.Holy");
			fireLine = Language.GetOrRegister("Mods.Cogpunk.Elements.Fire");
			waterLine = Language.GetOrRegister("Mods.Cogpunk.Elements.Water");
		}

		public override void Unload() => electricLine = holyLine = fireLine = waterLine = null;

		public override void ModifyTooltips(Item item, List<TooltipLine> tooltips) {
			HitElement element = Elements.Of(item);
			(string text, Color ink) = element switch {
				HitElement.Electric => (electricLine?.Format(Elements.WeaknessPercent, ElectricCharge.PercentEach, ElectricCharge.DischargePercent), electric),
				HitElement.Holy => (holyLine?.Format(Elements.WeaknessPercent), Holy),
				HitElement.Fire => (fireLine?.Format(Elements.WetPercent, Burns.WeaknessPercent), fire),
				_ => (null, Color.White),
			};
			if (Elements.Drenches(item)) {
				Add(tooltips, Mod, "Water", waterLine?.Format((item.shoot == ProjectileID.WaterGun ? Elements.WaterGunTicks : Elements.WetTicks) / 60, Elements.WetPercent), water);
			}
			Add(tooltips, Mod, "Element", text, ink);
		}

		/// <summary>Under what vanilla or the item itself says about it.</summary>
		internal static void Add(List<TooltipLine> tooltips, Mod mod, string name, string text, Color ink) {
			if (string.IsNullOrEmpty(text)) {
				return;
			}
			int at = tooltips.FindLastIndex(static l => l.Mod == "Terraria" && l.Name.StartsWith("Tooltip"));
			if (at < 0) {
				at = tooltips.FindLastIndex(static l => l.Mod == "Terraria" && l.Name is "ItemName" or "Damage" or "CritChance" or "Speed" or "Knockback" or "UseMana" or "Consumable" or "Ammo");
			}
			tooltips.Insert(at + 1, new TooltipLine(mod, name, text) { OverrideColor = ink });
		}
	}
}

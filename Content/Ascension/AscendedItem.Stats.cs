using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ascension
{
	// What an item's lines come to in play, and in words.
	public sealed partial class AscendedItem
	{
		// ---- how two of a kind add up ----------------------------------------------------------------------------------------------------------------------------

		/// <summary>
		/// Two stats of one kind together, as vanilla would write them. Most just add up. A speed is a share of the use time that is gone, so ten of 12% can't be 120%: what adds up is how much faster each makes the weapon. A cost
		/// falls by its share of what is left of it. One alone stays exactly what it is, so ascending an item changes nothing about it.
		/// </summary>
		internal static float Join(StatKind kind, float a, float b) => kind switch {
			StatKind.Speed => Speed(Pace(a) + Pace(b)),
			StatKind.Mana or StatKind.Steam => ((1f + a / 100f) * (1f + b / 100f) - 1f) * 100f,
			_ => a + b,
		};

		/// <summary>How much faster (0.25: a quarter) a weapon is whose use time is so many per cent shorter; and the other way round.</summary>
		private static float Pace(float speed) => 1f / Math.Max(0.02f, 1f - speed / 100f) - 1f;
		private static float Speed(float pace) => (1f - 1f / (1f + Math.Max(-0.8f, pace))) * 100f;

		// ---- reckoned once, until the lines or the modifier change ------------------------------------------------------------------------------------------------

		private int reckoned = -1;                                  // the modifier it was done for
		private float damage = 1f, speed = 1f, size = 1f, knockback = 1f, velocity = 1f, mana = 1f, steam = 1f;
		private float crit, allCrit, allDamage, moveSpeed, meleeSpeed;
		private int defense, maxMana;

		private void Reckon(Item item) {
			reckoned = item.prefix;
			StatLine[] own = TierStats.Of(item.prefix);
			(float was, float now) = Both(own, StatKind.Damage);
			damage = Factor(now, 0.1f) / Factor(was, 0.1f) + 0.00001f;                       // the field holds the modifier's own already; vanilla cuts off what is behind the point
			(was, now) = Both(own, StatKind.Speed);
			speed = (1f + Pace(now)) / (1f + Pace(was));
			(was, now) = Both(own, StatKind.Size);
			size = Math.Clamp(1f + now / 100f, 0.3f, 2.5f) / Factor(was, 0.3f);
			(was, now) = Both(own, StatKind.Knockback);
			knockback = Factor(now, 0f) / Factor(was, 0.1f);
			(was, now) = Both(own, StatKind.Velocity);
			velocity = Factor(now, 0.1f) / Factor(was, 0.1f);
			(was, now) = Both(own, StatKind.Mana);
			mana = Factor(now, 0.05f) / Factor(was, 0.05f);
			(was, now) = Both(own, StatKind.Steam);
			steam = Factor(now, 0.05f) / Factor(was, 0.05f);
			crit = More(own, StatKind.Crit);
			allCrit = More(own, StatKind.AllCrit);
			allDamage = More(own, StatKind.AllDamage) / 100f;
			moveSpeed = More(own, StatKind.MoveSpeed) / 100f;
			meleeSpeed = More(own, StatKind.MeleeSpeed) / 100f;
			defense = (int)MathF.Round(More(own, StatKind.Defense));
			maxMana = (int)MathF.Round(More(own, StatKind.MaxMana));
		}

		private static float Factor(float percent, float least) => Math.Max(least, 1f + percent / 100f);

		/// <summary>What the modifier alone gives of a stat, and what the item has of it with everything.</summary>
		private (float Was, float Now) Both(StatLine[] own, StatKind kind) {
			float was = TierStats.TryGet(own, kind, out StatLine line) ? line.Value : 0f;
			float now = TierStats.TryGet(improved, kind, out line) ? line.Value : was;
			if (TierStats.TryGet(permanent, kind, out line)) {
				now = Join(kind, now, line.Value);
			}
			if (corrupted && corruption.Kind == kind) {
				now = Join(kind, now, corruption.Value);
			}
			return (was, now);
		}

		private float More(StatLine[] own, StatKind kind) {
			(float was, float now) = Both(own, kind);
			return now - was;
		}

		private bool Idle(Item item) {
			if (Blank) {
				return true;
			}
			if (reckoned != item.prefix) {
				Reckon(item);
			}
			return false;
		}

		// ---- a weapon ---------------------------------------------------------------------------------------------------------------------------------------------

		public override void ModifyWeaponDamage(Item item, Player player, ref StatModifier modifier) {
			if (!Idle(item)) {
				modifier *= damage;
			}
		}

		public override void ModifyWeaponCrit(Item item, Player player, ref float chance) {
			if (!Idle(item)) {
				chance += crit;
			}
		}

		public override void ModifyWeaponKnockback(Item item, Player player, ref StatModifier modifier) {
			if (!Idle(item)) {
				modifier *= knockback;
			}
		}

		public override float UseSpeedMultiplier(Item item, Player player) => Idle(item) ? 1f : speed;

		/// <summary>A modifier's speed is on both of a weapon's times. Where attack speed is on the swing alone (swords that shoot: decompiled <c>CombinedHooks.TotalUseTimeMultiplier</c>) the shots have to be told.</summary>
		public override float UseTimeMultiplier(Item item, Player player) => !item.attackSpeedOnlyAffectsWeaponAnimation || Idle(item) ? 1f : 1f / speed;

		public override void ModifyItemScale(Item item, Player player, ref float scale) {
			if (!Idle(item)) {
				scale *= size;
			}
		}

		public override void ModifyManaCost(Item item, Player player, ref float reduce, ref float mult) {
			if (!Idle(item)) {
				mult *= mana;
			}
		}

		/// <summary>The weapon's own share of a shot's speed: its ammunition adds some that no modifier touches.</summary>
		public override void ModifyShootStats(Item item, Player player, ref Vector2 position, ref Vector2 way, ref int type, ref int hurt, ref float push) {
			if (Idle(item) || velocity == 1f || item.shootSpeed <= 0f) {
				return;
			}
			float fast = way.Length();
			if (fast > 0.01f && float.IsFinite(fast)) {
				way *= Math.Max(0.1f, (fast + item.shootSpeed * (velocity - 1f)) / fast);
			}
		}

		/// <summary>What a Mechanist weapon's steam cost is multiplied by on top of its modifier's own.</summary>
		internal static float SteamOf(Item item) => TryGet(item, out AscendedItem data) && !data.Idle(item) ? data.steam : 1f;

		/// <summary>What a minion's or a sentry's staff does more than its field says (they remember that, not what it was cast with: decompiled <c>Projectile.ApplyStatsFromSource</c>).</summary>
		internal static bool ForMinions(Item item, out float more, out int sharper) {
			more = 1f;
			sharper = 0;
			if (!TryGet(item, out AscendedItem data) || data.Idle(item)) {
				return false;
			}
			more = data.damage;
			sharper = (int)MathF.Round(data.crit);
			return true;
		}

		// ---- what is worn -----------------------------------------------------------------------------------------------------------------------------------------

		public override void UpdateAccessory(Item item, Player player, bool hideVisual) => Wear(item, player);

		public override void UpdateEquip(Item item, Player player) {
			if (!item.accessory) {
				Wear(item, player);                                     // armor (an accessory has just had it)
			}
		}

		/// <summary>On every side, as vanilla gives an accessory's modifier.</summary>
		internal void Wear(Item item, Player player) {
			if (Idle(item)) {
				return;
			}
			player.statDefense += defense;
			player.statManaMax2 += maxMana;
			player.GetCritChance(DamageClass.Generic) += allCrit;
			player.GetDamage(DamageClass.Generic) += allDamage;
			player.moveSpeed += moveSpeed;
			player.GetAttackSpeed(DamageClass.Melee) += meleeSpeed;
		}

		// ---- in words ---------------------------------------------------------------------------------------------------------------------------------------------

		public static readonly Color ImprovedColor = new(255, 200, 84), CorruptedColor = new(150, 236, 52), AscendedColor = new(150, 208, 255), LockedColor = new(190, 150, 140);

		private static readonly string[] Roman = { "", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X" };

		private static string Say(string key, params object[] with) => Language.GetTextValue("Mods.Cogpunk.Ascension." + key, with);

		/// <summary>"+19.1% damage (+27%)": a stat and what it was improved by.</summary>
		internal static string ImprovedText(StatLine line) => line.Roll > 0 ? Say("ImprovedLine", TierStats.Text(line.Kind, line.Value), line.Roll) : TierStats.Text(line.Kind, line.Value);

		/// <summary>"the improved tier stat gets a different color": gold, in the place of the modifier's own line; the corrupted one after them in fel green; what is its own for good last, in blue, under its ascensions.</summary>
		public override void ModifyTooltips(Item item, List<TooltipLine> tooltips) {
			if (Blank) {
				return;
			}
			int at = After(tooltips);
			foreach (StatLine line in improved) {
				string name = TierStats.LineName(line.Kind);
				TooltipLine own = tooltips.Find(l => l.Name == name);
				if (own != null) {
					own.Text = ImprovedText(line);
					own.OverrideColor = ImprovedColor;
				}
				else {
					tooltips.Insert(at++, new TooltipLine(Mod, name, ImprovedText(line)) { OverrideColor = ImprovedColor });
				}
			}
			if (corrupted) {
				tooltips.Insert(at++, new TooltipLine(Mod, "Corruption", Say("CorruptedLine", TierStats.Text(corruption.Kind, corruption.Value))) { OverrideColor = CorruptedColor });
			}
			if (ascensions > 0) {
				tooltips.Insert(at++, new TooltipLine(Mod, "Ascended", Say("AscendedLine", Roman[Math.Clamp((int)ascensions, 0, MostAscensions)])) { OverrideColor = AscendedColor });
				foreach (StatLine line in permanent) {
					tooltips.Insert(at++, new TooltipLine(Mod, "Ascended" + line.Kind, "  " + TierStats.Text(line.Kind, line.Value)) { OverrideColor = AscendedColor });
				}
			}
			tooltips.Insert(at, new TooltipLine(Mod, "AscensionLock", Say(Locked ? "LockedLine" : "UnsellableLine")) { OverrideColor = LockedColor });
		}

		/// <summary>Where they go: after the modifier's lines, else after what the item says of itself.</summary>
		private static int After(List<TooltipLine> tooltips) {
			int last = tooltips.FindLastIndex(static l => l.IsModifier || l.Name.StartsWith("Prefix", StringComparison.Ordinal));
			if (last < 0) {
				last = tooltips.FindLastIndex(static l => l.Mod == "Terraria" && l.Name is not ("Price" or "SpecialPrice" or "JourneyResearch" or "ModifiedByMods" or "SetBonus" or "Expert" or "Master"));
			}
			return last < 0 ? tooltips.Count : last + 1;
		}
	}

	/// <summary>
	/// Minions, sentries and whatever else works its damage out anew every tick start from the plain damage and critical chance of the item that called them (decompiled <c>Projectile.ApplyStatsFromSource</c>), and most staffs set it once
	/// more themselves right after the call. So what the staff has gained is put on that with the first tick of theirs. Their owner's client alone works with it.
	/// </summary>
	public sealed class AscendedMinions : GlobalProjectile
	{
		private float more = 1f;
		private int sharper;
		private bool due;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && (entity.minion || entity.sentry || entity.ContinuouslyUpdateDamageStats);

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (projectile.owner == Main.myPlayer && source is IEntitySource_WithStatsFromItem { Item: Item staff }) {
				due = AscendedItem.ForMinions(staff, out more, out sharper);
			}
		}

		public override bool PreAI(Projectile projectile) {
			if (due) {
				due = false;
				if (float.IsFinite(more)) {
					projectile.originalDamage = Math.Max(0, (int)MathF.Round(projectile.originalDamage * more));
					projectile.OriginalCritChance += sharper;
				}
			}
			return true;
		}
	}
}

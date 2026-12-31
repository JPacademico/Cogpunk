using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist
{
	/// <summary>
	/// The Mechanist's damage class (ExampleMod 1.4.4 <c>ExampleDamageClass</c>). It takes every Generic bonus in
	/// full and nothing from the other classes, so "+x% damage" armor and potions count and melee/ranged/magic
	/// bonuses don't. Its base crit is the player's Generic 4% (decompiled <c>GenericDamageClass.SetDefaultStats</c>
	/// sets 4, inherited in full); the weapon's own share comes from its rarity like every other Cogpunk weapon's
	/// (<see cref="Core.Combat.RarityCrit"/>: no weapon sets <c>Item.crit</c>).
	/// Mechanist weapons spend Steam (<see cref="SteamPlayer"/>, <see cref="MechanistWeapon"/>).
	/// </summary>
	public class MechanistDamage : DamageClass
	{
		public override StatInheritanceData GetModifierInheritance(DamageClass damageClass) {
			return damageClass == Generic ? StatInheritanceData.Full : StatInheritanceData.None;
		}

		public override bool GetEffectInheritance(DamageClass damageClass) => false;

		/// <summary>The modifiers every weapon can have, and with them its own set (<see cref="MechanistPrefix"/>). By default a class takes as few prefixes as it does effects: until 0.101.0 no Mechanist weapon could be reforged at
		/// all, nor ever came with a modifier (found by the test server: <c>--only batch101</c>, part <c>table</c>).</summary>
		public override bool GetPrefixInheritance(DamageClass damageClass) => damageClass == Generic;

		public override bool UseStandardCritCalcs => true;
	}
}

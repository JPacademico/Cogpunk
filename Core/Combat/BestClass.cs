using System;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>What a player's own bonuses are best at: for what isn't a weapon's, and is to be as strong for every class (the Usurper's bee, the Omega Ray).</summary>
	public static class BestClass
	{
		/// <summary>The damage class that makes the most of <paramref name="baseDamage"/> for <paramref name="player"/> (every loaded class but the classless default; the generic class when none beats it), and what it makes of it.</summary>
		public static DamageClass Of(Player player, int baseDamage, out int damage) {
			DamageClass best = DamageClass.Generic;
			float most = player.GetTotalDamage(DamageClass.Generic).ApplyTo(baseDamage);
			for (int i = 0; i < DamageClassLoader.DamageClassCount; i++) {
				DamageClass c = DamageClassLoader.GetDamageClass(i);
				if (c == null || c == DamageClass.Default) {
					continue;
				}
				float value = player.GetTotalDamage(c).ApplyTo(baseDamage);
				if (float.IsFinite(value) && value > most) {
					most = value;
					best = c;
				}
			}
			damage = float.IsFinite(most) ? Math.Max(1, (int)most) : baseDamage;
			return best;
		}
	}
}

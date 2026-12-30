using System;
using System.Collections.Generic;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Whether a debuff on a player is somebody's doing, or the place's, the world's or their own (0.83.0, user, of the Naga Scale armor: "the next debuff aplyed to the player
	/// in nullified ... and not work for area global debuffs"). What is left out:
	/// <list type="bullet">
	/// <item>what a cleanse leaves too (<see cref="Cleanse.Takes"/>: candles, campfires, hunger, recharge timers);</item>
	/// <item><see cref="CogpunkSets.NoAttack"/>: what only a place, an event, a drink or one's own item gives (the sandstorm's wind, the Wall of Flesh's horror, hot stones,
	/// Mana Sickness, Chaos State...);</item>
	/// <item>anything shorter than <see cref="Least"/>: a debuff that a place holds up from tick to tick (vanilla gives those 1 to 59 ticks, the tar 40);</item>
	/// <item>the few that come from attacks and from places alike, while their holder is in such a place: On Fire! in lava, Chilled in the snow's cold water (decompiled
	/// <c>Player.Update</c>), and what a slice adds (<see cref="From"/>).</item>
	/// </list>
	/// </summary>
	public sealed class DebuffOrigin : ModSystem
	{
		public const int Least = 60;

		private static readonly Dictionary<int, Func<Player, bool>> places = new();

		public override void Unload() => places.Clear();

		/// <summary>From a buff's <c>SetStaticDefaults</c>: while <paramref name="place"/> holds, this debuff is the place's.</summary>
		public static void From(int type, Func<Player, bool> place) => places[type] = place;

		/// <summary>The debuff in <paramref name="slot"/> of the player's list was done to them by somebody.</summary>
		public static bool IsAttack(Player player, int slot) {
			int type = player.buffType[slot];
			if (player.buffTime[slot] < Least || !Cleanse.Takes(type) || CogpunkSets.NoAttack[type]) {
				return false;
			}
			return type switch {
				BuffID.OnFire => !player.lavaWet,
				BuffID.Chilled => !(player.ZoneSnow && player.wet),
				_ => !places.TryGetValue(type, out Func<Player, bool> place) || !place(player),
			};
		}
	}
}

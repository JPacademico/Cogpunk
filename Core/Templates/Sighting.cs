using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Templates
{
	/// <summary>
	/// Where an NPC that others ask about is (a boss, a wanted man, a witch): it says so itself from its own update, on every side (<see cref="Note"/>), so whoever
	/// asks finds it without a search (<see cref="TryGet"/>).
	/// <para>It is there for as long as its slot holds a living NPC of its kind. Never ask instead whether it updated "in the last tick or two" (every tracker did
	/// until 0.79.0): in a slow motion an NPC updates once in five ticks (<see cref="Systems.SlowMotion.ZoneSpeed"/>), so for the others it was taken for gone, and
	/// whoever it had hold of fell out of its grip (user: "fix the slow motion grab bug"; Trash-Tr0m's jaws, Horacio's slam).</para>
	/// </summary>
	public struct Sighting<T> where T : ModNPC
	{
		private int slot;                                          // its place in Main.npc plus one; 0: never seen

		/// <summary>From its own update, on every side.</summary>
		public void Note(NPC npc) => slot = npc.whoAmI + 1;

		/// <summary>With the world it was in.</summary>
		public void Forget() => slot = 0;

		public readonly bool TryGet(out T who) {
			who = null;
			if (slot <= 0 || slot > Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[slot - 1];
			if (npc.active) {
				who = npc.ModNPC as T;
			}
			return who != null;
		}

		public readonly bool Any => TryGet(out _);
	}
}

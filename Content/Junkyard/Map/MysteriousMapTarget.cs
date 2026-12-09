using Cogpunk.Content.Secrets;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Content.Junkyard.Map
{
	/// <summary>
	/// Where the Mysterious Map's arrow leads (0.29.0, user: "make so the misterious map now points to the fundamental ruins
	/// instead of westworld"). It reads the Fundamental Ruins themselves (<see cref="FundamentalRuinsSystem.Area"/>, saved and
	/// sent with the world) instead of the saved map target, which pointed at a placeholder in the caverns (a fraction of the
	/// world's width, often Westworld's spot) whenever a world had no saved target:
	/// <list type="bullet">
	/// <item>Outside the ruins: the nearer of their two entrances (<see cref="FundamentalRuinsWards.TryGetEntrance"/>), so the
	/// way leads to a door and not into their unbreakable walls.</item>
	/// <item>Inside: the sealed gate over the arena (the third Fundamental Stone's hall), or the arena once there is no gate.</item>
	/// <item>A world without the ruins: no target (the arrow spins, lost).</item>
	/// </list>
	/// Called every frame the map is drawn: plain arithmetic, no allocation.
	/// </summary>
	public static class MysteriousMapTarget
	{
		public static bool TryGet(Player player, out Vector2 world) {
			world = default;
			if (player == null || !FundamentalRuinsSystem.Exists) {
				return false;
			}
			if (FundamentalRuinsSystem.Contains(player.Center)) {
				world = FundamentalRuinsSystem.HasGate ? FundamentalRuinsSystem.GateWorldCenter
					: FundamentalRuinsSystem.Arena.Width > 0 ? FundamentalRuinsSystem.Arena.Center.ToWorldCoordinates()
					: FundamentalRuinsSystem.Area.Center.ToWorldCoordinates();
				return true;
			}
			float best = float.MaxValue;
			bool any = false;
			for (int k = 0; k < FundamentalRuinsWards.Count; k++) {
				if (!FundamentalRuinsWards.TryGetEntrance(k, out Vector2 at)) {
					continue;
				}
				float d = Vector2.DistanceSquared(player.Center, at);
				if (d < best) {
					best = d;
					world = at;
					any = true;
				}
			}
			if (!any) {
				world = FundamentalRuinsSystem.Area.Center.ToWorldCoordinates();
			}
			return true;
		}
	}
}

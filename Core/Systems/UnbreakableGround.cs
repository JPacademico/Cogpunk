using Cogpunk.Core.Safety;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>
	/// The block right under an unbreakable object stays (user, 2026-12-22, 0.63.1: "like all unbreakable objects blocks right
	/// under it should not be able to be destroyed aswell"). An object joins in its <c>SetStaticDefaults</c> through <see
	/// cref="Register"/>, which sets vanilla's four sets for the block under it (decompiled <c>WorldGen</c>):
	/// <list type="bullet">
	/// <item><c>PreventsTileRemovalIfOnTopOfIt</c>: <c>KillTile</c> refuses the block in <c>CheckTileBreakability</c>, whatever
	/// mines or blows it up (a solid or solid-top block; a non-solid one is never refused there).</item>
	/// <item><c>PreventsTileReplaceIfOnTopOfIt</c>: no block swap (<c>IsTileReplacable</c>).</item>
	/// <item><c>PreventsTileHammeringIfOnTopOfIt</c>: no hammer, so no slope or half block (<c>CanPoundTile</c>).</item>
	/// <item><c>PreventsSandfall</c>: sand under it never falls (<c>AllowsSandfall</c>).</item>
	/// </list>
	/// This global covers what the sets leave: <c>WorldGen.CanKillTile</c> asks only about chests, trees and a few vanilla
	/// objects above a block, so a pickaxe still cracked the block for nothing (<c>Player.PickTile</c>) and an actuator could
	/// switch it off (<c>Wiring.DeActive</c> asks <c>CanKillTile</c> for a block with something on it; <see cref="ActuatorGuard"/> for the rest). Read on every <c>CanKillTile</c>: one tile above, one array.
	/// </summary>
	public sealed class UnbreakableGround : GlobalTile
	{
		/// <summary>Makes <paramref name="type"/> an unbreakable object: the block under it can't be destroyed.</summary>
		public static void Register(int type) {
			CogpunkSets.UnbreakableObject[type] = true;
			TileID.Sets.PreventsTileRemovalIfOnTopOfIt[type] = true;
			TileID.Sets.PreventsTileReplaceIfOnTopOfIt[type] = true;
			TileID.Sets.PreventsTileHammeringIfOnTopOfIt[type] = true;
			TileID.Sets.PreventsSandfall[type] = true;
			TileID.Sets.AvoidedByMeteorLanding[type] = true;
		}

		/// <summary>Whether the tile at (<paramref name="i"/>, <paramref name="j"/>), of <paramref name="type"/>, lies right under an
		/// unbreakable object (the object's own tiles are not "under" it).</summary>
		public static bool Under(int i, int j, int type) {
			if (!TileSafety.TryGetTile(i, j - 1, out Tile above) || !above.HasTile) {
				return false;
			}
			int t = above.TileType;
			return t != type && CogpunkSets.IsUnbreakableObject(t);
		}

		public override bool CanKillTile(int i, int j, int type, ref bool blockDamaged) => !Under(i, j, type);

		public override bool CanExplode(int i, int j, int type) => !Under(i, j, type);

		public override bool Slope(int i, int j, int type) => !Under(i, j, type);

		public override bool CanReplace(int i, int j, int type, int tileTypeBeingPlaced) => !Under(i, j, type);
	}
}

using System;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// How much lower each frame of a walker is drawn so its feet bite into the ground like vanilla's (user, 2026-12-22, 0.63.1:
	/// "verify if the mod sprites are properly toutching the ground and not have that "floaty" feel"). Vanilla's walkers all end
	/// 2 px under their hitbox (decompiled <c>Main.DrawNPCDirect</c> draws a frame's bottom 4 px under it, and every vanilla walker
	/// sheet leaves its last two rows empty: Zombie, Skeleton, Guide, Merchant, Blue Slime, Bunny): one art pixel into the block.
	/// <para>The px per frame come from the art: <c>tools/check_grounding.py --write</c> measures every walker's frames (a planted
	/// frame lands its lowest pixel 2 px into the ground; a frame of a jump, a hop or a flight keeps its lift, moved by the walker's
	/// usual amount) and writes <c>Content/Visuals/GroundContactData.cs</c>, which registers them here by class name; the check
	/// fails when a sheet changes and the table doesn't. A layered walker lowers its anchor by the px and passes them as
	/// <c>DepthLayers.DrawCell</c>'s or <c>DrawFrame</c>'s <c>sink</c> (the art moves down, the ground cut-off stays on the true
	/// ground line: <see cref="DepthLayers.GroundOverlap"/>); a walker vanilla draws gets them as <c>ModNPC.DrawOffsetY</c> (<see
	/// cref="GroundContactNPC"/>); a walking minion, pet or sentry adds <see cref="ProjectileSink"/> where its own PreDraw places
	/// the frame.</para>
	/// </summary>
	public static class GroundContact
	{
		private static sbyte[][] byType = Array.Empty<sbyte[]>();
		private static bool[] vanillaDrawn = Array.Empty<bool>();
		private static sbyte[][] byProjectile = Array.Empty<sbyte[]>();      // walking minions, pets and sentries

		/// <summary>Content's table: <paramref name="sinks"/> per frame for the NPC <paramref name="type"/>.</summary>
		public static void Set(int type, sbyte[] sinks, bool drawnByVanilla) {
			if (type <= 0 || sinks == null) {
				return;
			}
			if (byType.Length < NPCLoader.NPCCount) {
				Array.Resize(ref byType, NPCLoader.NPCCount);
				Array.Resize(ref vanillaDrawn, NPCLoader.NPCCount);
			}
			if (type < byType.Length) {
				byType[type] = sinks;
				vanillaDrawn[type] = drawnByVanilla;
			}
		}

		/// <summary>Content's table for a projectile that walks (a minion, a pet, a sentry): px per frame.</summary>
		public static void SetProjectile(int type, sbyte[] sinks) {
			if (type <= 0 || sinks == null) {
				return;
			}
			if (byProjectile.Length < ProjectileLoader.ProjectileCount) {
				Array.Resize(ref byProjectile, ProjectileLoader.ProjectileCount);
			}
			if (type < byProjectile.Length) {
				byProjectile[type] = sinks;
			}
		}

		public static void Clear() {
			byType = Array.Empty<sbyte[]>();
			vanillaDrawn = Array.Empty<bool>();
			byProjectile = Array.Empty<sbyte[]>();
		}

		/// <summary>Px to draw <paramref name="frame"/> of the walking projectile <paramref name="type"/> lower (0 without a table).</summary>
		public static int ProjectileSink(int type, int frame) {
			if (type <= 0 || type >= byProjectile.Length) {
				return 0;
			}
			sbyte[] s = byProjectile[type];
			return s == null || frame < 0 || frame >= s.Length ? 0 : s[frame];
		}

		/// <summary>Px to draw <paramref name="frame"/> of NPC <paramref name="type"/> lower (0 for a walker without a table).</summary>
		public static int Sink(int type, int frame) {
			if (type <= 0 || type >= byType.Length) {
				return 0;
			}
			sbyte[] s = byType[type];
			return s == null || frame < 0 || frame >= s.Length ? 0 : s[frame];
		}

		public static bool DrawnByVanilla(int type) => type > 0 && type < vanillaDrawn.Length && vanillaDrawn[type];
	}

	/// <summary>The walkers vanilla draws (town NPCs, plain sheets): the frame's px go into <c>ModNPC.DrawOffsetY</c> after the
	/// frame is picked (vanilla adds it to the drawing, decompiled <c>Main.NPCAddHeight</c>). Clients only; one array read a frame.</summary>
	public sealed class GroundContactNPC : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) =>
			lateInstantiation && entity.ModNPC != null && GroundContact.DrawnByVanilla(entity.type);

		public override void FindFrame(NPC npc, int frameHeight) {
			if (Main.dedServ || frameHeight <= 0 || npc.ModNPC == null) {
				return;
			}
			npc.ModNPC.DrawOffsetY = GroundContact.Sink(npc.type, npc.frame.Y / frameHeight);
		}
	}
}

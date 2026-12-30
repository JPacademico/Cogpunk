using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// The burst a slow-motion kill throws (<see cref="CritKillSlowMotion"/>, the non-boss kills): a spray of the enemy's
	/// own stuff thrown along the blow, from the killer towards the enemy and on past it (<see cref="Cone"/> either side), and a
	/// handful of bits (<c>Assets/Gores/KillBit*</c>) flung the same way. What it bleeds follows what it is:
	/// <list type="bullet">
	/// <item>machines (<see cref="CogpunkSets.IsMechanical"/>) never bleed: sparks, black oil and smoke, and nuts, plate and
	/// springs;</item>
	/// <item>slimes (vanilla's slime AI): gel in their own colour;</item>
	/// <item>skeletons (vanilla's <c>NPCID.Sets.Skeletons</c>): bone dust and bone splinters;</item>
	/// <item>since 0.85.0 the other groups that have no red blood (<see cref="CogpunkSets.GroupsOf"/>): ghosts a cold light that rises, constructs rubble and dust, plants leaves and
	/// splinters, insects green blood;</item>
	/// <item>everything else: blood and flesh, a splinter of bone among it.</item>
	/// </list>
	/// The bits float when they land in water (<see cref="Hooks.GoreFloatHooks"/>).
	/// <para>Clients only, from the slow motion's own packet (the server picks the kill and the blow's direction). At
	/// most <see cref="Sprays"/> dust and <see cref="MaxBits"/> gore a kill, and a kill's slow motion runs once every 12 seconds
	/// a world; dust through <see cref="SafeSpawn"/> (refused when the arrays are full), behind the Reduce Effects option.</para>
	/// </summary>
	public static class KillSplatter
	{
		public const int Sprays = 38, MaxBits = 9;
		public const float Cone = 0.6f;                              // radians either side of the blow
		/// <summary>The gel of a slime that has no colour of its own (<c>npc.color</c> unset, as Living Tar's: vanilla's slimes all
		/// set one), which would otherwise spray invisible: a dark, tar-like gel.</summary>
		public static readonly Color GelFallback = new(52, 48, 58, 255);

		public enum Kind : byte { Flesh, Slime, Bone, Machine, Spirit, Stone, Plant, Insect }

		public const Kind LastKind = Kind.Insect;

		/// <summary>What <paramref name="npc"/> bleeds.</summary>
		public static Kind KindOf(NPC npc) {
			if (CogpunkSets.IsMechanical(npc)) {
				return Kind.Machine;
			}
			EnemyGroup groups = CogpunkSets.GroupsOf(npc.type);
			if (npc.aiStyle == NPCAIStyleID.Slime || (groups & EnemyGroup.Slime) != 0) {
				return Kind.Slime;
			}
			if ((groups & EnemyGroup.Spirit) != 0) {
				return Kind.Spirit;
			}
			int type = npc.type;
			if (type > NPCID.None && type < NPCID.Sets.Skeletons.Length && NPCID.Sets.Skeletons[type]) {
				return Kind.Bone;
			}
			return (groups & EnemyGroup.Construct) != 0 ? Kind.Stone : (groups & EnemyGroup.Plant) != 0 && (groups & EnemyGroup.Undead) == 0 ? Kind.Plant
				: (groups & EnemyGroup.Insect) != 0 ? Kind.Insect : Kind.Flesh;
		}

		/// <summary>Clients: the burst at <paramref name="at"/>, along <paramref name="direction"/> (any length), for an enemy of
		/// <paramref name="kind"/> about <paramref name="size"/> px across, its colour <paramref name="tint"/> (slimes).</summary>
		public static void Burst(Vector2 at, Vector2 direction, Kind kind, float size, Color tint) {
			if (Main.dedServ || !MathSafety.IsFinite(at) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 dir = MathSafety.IsFinite(direction) ? direction.SafeNormalize(Vector2.UnitX) : Vector2.UnitX;
			if (kind == Kind.Slime && tint.A == 0) {
				tint = GelFallback;
			}
			if (dir == Vector2.Zero) {
				dir = Vector2.UnitX;
			}
			float spread = MathHelper.Clamp(size, 16f, 96f);
			Vector2 box = new(spread * 0.5f);
			for (int i = 0; i < Sprays; i++) {
				Vector2 v = dir.RotatedBy(Main.rand.NextFloat(-Cone, Cone)) * Main.rand.NextFloat(2.5f, 9f) - Vector2.UnitY * Main.rand.NextFloat(0.5f, 2f);
				Vector2 from = at - box * 0.5f + new Vector2(Main.rand.NextFloat(box.X), Main.rand.NextFloat(box.Y));
				Spray(kind, from, v, tint, i);
			}
			if (kind == Kind.Flesh) {
				BloodGushSystem.TriggerGush(at, dir, spread);
			}
			int bits = kind == Kind.Flesh
				? Math.Clamp(5 + (int)(spread / 16f), 6, MaxBits)
				: Math.Clamp(2 + (int)(spread / 24f), 3, 6);
			for (int i = 0; i < bits; i++) {
				Vector2 v = dir.RotatedBy(Main.rand.NextFloat(-Cone, Cone)) * Main.rand.NextFloat(3f, 8.5f) - Vector2.UnitY * Main.rand.NextFloat(1.5f, 3.8f);
				int gore = BitFor(kind, i, out bool bleeds);
				if (gore > 0 && SafeSpawn.TryNewGore(new EntitySource_Misc("Cogpunk:KillSplatter"), at - new Vector2(6f), v, gore, out Gore spawnedGore) && bleeds) {
					BloodGushSystem.TrackBleedingGore(spawnedGore);
				}
			}
		}

		private static void Spray(Kind kind, Vector2 from, Vector2 v, Color tint, int i) {
			switch (kind) {
				case Kind.Machine:
					if (i % 3 == 0) {
						Make(from, DustID.Torch, v * 1.2f, 1.2f, noGravity: false);                 // sparks off the wreck
					}
					else if (i % 3 == 1) {
						Make(from, DustID.Asphalt, v * 0.8f, 1.1f, noGravity: false);              // black oil
					}
					else {
						Make(from, DustID.Smoke, v * 0.35f, 1.3f, noGravity: true, alpha: 120);   // a puff of smoke
					}
					break;
				case Kind.Slime:
					Make(from, DustID.TintableDust, v, 1.2f, noGravity: false, alpha: 120, color: tint);
					break;
				case Kind.Bone:
					Make(from, DustID.Bone, v, 1.1f, noGravity: false);
					break;
				case Kind.Spirit:
					Make(from, DustID.DungeonSpirit, v * 0.6f - Vector2.UnitY * 1.5f, 1.3f, noGravity: true);
					break;
				case Kind.Stone:
					Make(from, i % 3 == 2 ? DustID.Smoke : DustID.Stone, i % 3 == 2 ? v * 0.35f : v, i % 3 == 2 ? 1.3f : 1.2f, noGravity: i % 3 == 2, alpha: i % 3 == 2 ? 120 : 0);
					break;
				case Kind.Plant:
					Make(from, i % 3 == 2 ? DustID.WoodFurniture : DustID.GrassBlades, v, 1.2f, noGravity: false);
					break;
				case Kind.Insect:
					Make(from, DustID.GreenBlood, v, i % 4 == 0 ? 1.4f : 1.1f, noGravity: false);
					break;
				default:
					Make(from, DustID.Blood, v, i % 4 == 0 ? 1.5f : 1.15f, noGravity: false);
					break;
			}
		}

		private static void Make(Vector2 at, int type, Vector2 velocity, float scale, bool noGravity, int alpha = 0, Color color = default) {
			if (SafeSpawn.TryNewDust(at, 4, 4, type, out Dust d, 0f, 0f, alpha, color, scale)) {
				d.velocity = velocity;
				d.noGravity = noGravity;
			}
		}

		/// <summary>The <paramref name="i"/>th bit for <paramref name="kind"/> (0 when the texture is missing).</summary>
		private static int BitFor(Kind kind, int i, out bool bleeds) {
			bleeds = false;
			string name = kind switch {
				Kind.Machine => (i % 3) switch { 0 => "KillBitNut", 1 => "KillBitPlate", _ => "KillBitSpring" },
				Kind.Bone => "KillBitBone",
				Kind.Slime or Kind.Spirit or Kind.Stone or Kind.Plant or Kind.Insect => null,                                     // the spray alone
				_ => i % 4 == 3 ? "KillBitBone" : (i % 2 == 0 ? "KillBitFlesh0" : "KillBitFlesh1"),
			};
			bleeds = kind == Kind.Flesh && name != "KillBitBone";
			return name != null && ModContent.TryFind("Cogpunk", name, out ModGore gore) ? gore.Type : 0;   // autoloaded by file name
		}
	}
}

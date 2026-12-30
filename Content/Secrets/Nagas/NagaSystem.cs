using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// The Nagas' shared rules (0.37.0): their types (they are the ruins' own: <see cref="FundamentalRuinsSpawnRules"/> keeps
	/// them in the spawn pool), their debuff immunities ("resist most debuffs (except tar and tetanus)": every debuff of every
	/// mod, set once all buffs exist; whip tags are not debuffs of theirs and still land), and the storm shader their orbs and
	/// shields draw with (<c>Assets/Effects/NagaStorm</c>, clients only).
	/// </summary>
	public sealed class NagaSystem : ModSystem
	{
		internal static Asset<Effect> Storm { get; private set; }

		/// <summary>A Naga (the ruins' own enemies, kept in the ruins' spawn pool).</summary>
		public static bool IsNaga(int type) => type > NPCID.None && type < CogpunkSets.Naga.Length && CogpunkSets.Naga[type];

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/NagaStorm")) {
				Storm = ModContent.Request<Effect>("Cogpunk/Assets/Effects/NagaStorm");
			}
		}

		public override void Unload() {
			Storm = null;
		}

		public override void PostSetupContent() {
			int tar = ModContent.BuffType<TarPlague>(), tetanus = ModContent.BuffType<TetanusDebuff>();
			for (int type = 1; type < NPCLoader.NPCCount; type++) {
				for (int k = 1; CogpunkSets.Naga[type] && k < BuffLoader.BuffCount; k++) {
					if (Main.debuff[k] && !BuffID.Sets.IsATagBuff[k] && k != tar && k != tetanus) {
						NPCID.Sets.SpecificDebuffImmunity[type][k] = true;
					}
				}
			}
		}
	}

	/// <summary>The Nagas' small effects (clients only): arriving and leaving through the stones' time distortion, lightning
	/// sparks.</summary>
	internal static class NagaEffects
	{
		public static readonly Color Jade = new(123, 217, 167), Storm = new(150, 240, 225);

		/// <summary>It steps out of the distortion: a ring of jade and aether light closing on it, a low chime.</summary>
		public static void Arrival(Vector2 centre, int width, int height) {
			SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.4f, Volume = 0.55f, MaxInstances = 3 }, centre);
			for (int i = 0; i < 16 && CogpunkClientConfig.RollEffect(); i++) {
				float a = i * MathHelper.TwoPi / 16f;
				Vector2 r = new(System.MathF.Cos(a) * width, System.MathF.Sin(a) * height * 0.6f);
				if (SafeSpawn.TryNewDust(centre + r - new Vector2(4f), 8, 8, i % 2 == 0 ? DustID.GemEmerald : DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = -r * 0.06f;
					d.scale = 1.2f;
				}
			}
		}

		/// <summary>It falls back into its own time: the light leaves outwards.</summary>
		public static void Departure(Vector2 centre, int width, int height) {
			for (int i = 0; i < 14 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(centre - new Vector2(width / 2f, height / 2f), width, height, i % 2 == 0 ? DustID.GemEmerald : DustID.PurpleTorch,
					out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(3.5f, 3.5f);
					d.scale = 1.3f;
				}
			}
		}

		/// <summary>A few electric sparks (vanilla's 226, the Storm Spear's).</summary>
		public static void Sparks(Vector2 at, int count, float speed) {
			for (int i = 0; i < count && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, DustID.Electric, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(speed, speed);
					d.scale = 0.8f;
				}
			}
		}
	}
}

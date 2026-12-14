using System.Collections.Generic;
using Cogpunk.Content.Bosses.TrashTr0m;
using Cogpunk.Content.Jungle.NPCs;
using Cogpunk.Content.MechArmy.NPCs;
using Cogpunk.Content.Underground.NPCs;
using Cogpunk.Core.Events;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ModLoader;
using TrashTr0mBoss = Cogpunk.Content.Bosses.TrashTr0m.TrashTr0m;

namespace Cogpunk.Content.MechArmy
{
	/// <summary>
	/// The Mech Army: an invasion like the goblin army, run by <see cref="CogpunkInvasion"/> with vanilla's rules
	/// (size 80 + 40 per player with 5 Life Crystals, approach from a world edge, warnings, surface spawns near it
	/// at invasion rates, kill count, "defeated" and a downed flag, one invasion at a time).
	/// </summary>
	public sealed class MechArmyInvasion : CogpunkInvasion
	{
		public const float MiceWeight = 0.40f, TrapperWeight = 0.25f, BoombotWeight = 0.22f, AnnoyWeight = 0.13f, BoombatWeight = 0.15f;
		public const int MaxAnnoyOTrons = 2;
		public const float JaegerFrom = 0.5f;
		public const int JaegerOdds = 30;
		public const int JaegerKillValue = 10;
		public const int FirstOdds = 3, LaterOdds = 30, HardmodeOdds = 60;

		public override string FlagName => "DownedMechArmy";

		public override bool CanHappen => TrashTr0mSystem.Downed;

		public override int NaturalChanceDenominator => !Downed ? FirstOdds : (Main.hardMode ? HardmodeOdds : LaterOdds);

		public override string IconPath => "Cogpunk/Content/MechArmy/MechArmyIcon";

		public override Color BarColor => new Color(71, 145, 126) * 0.5f;     // verdigris: the Jaeger's paint

		public override int KillValue(int type) {
			if (type == ModContent.NPCType<Jaeger>()) {
				return JaegerKillValue;
			}
			return type == ModContent.NPCType<RogueMiceBot>() || type == ModContent.NPCType<Boombot>()
				|| type == ModContent.NPCType<AnnoyOTron>() || type == ModContent.NPCType<Trapper>() || type == ModContent.NPCType<Boombat>() ? 1 : 0;
		}

		public override void FillPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			pool[ModContent.NPCType<RogueMiceBot>()] = MiceWeight;
			pool[ModContent.NPCType<Trapper>()] = TrapperWeight;
			pool[ModContent.NPCType<Boombot>()] = BoombotWeight;
			pool[ModContent.NPCType<Boombat>()] = BoombatWeight;
			float total = MiceWeight + TrapperWeight + BoombotWeight + BoombatWeight;
			int annoy = ModContent.NPCType<AnnoyOTron>();
			if (NPC.CountNPCS(annoy) < MaxAnnoyOTrons) {
				pool[annoy] = AnnoyWeight;
				total += AnnoyWeight;
			}
			int jaeger = ModContent.NPCType<Jaeger>();
			if (Progress >= JaegerFrom && !NPC.AnyNPCs(jaeger)) {
				pool[jaeger] = total / (JaegerOdds - 1);       // 1 spawn in JaegerOdds
			}
		}
	}

	[Autoload(Side = ModSide.Client)]
	public sealed class MechArmyMusic : ModSceneEffect
	{
		public override int Music => MusicLoader.GetMusicSlot(Mod, TrashTr0mBoss.MusicPath);

		public override SceneEffectPriority Priority => SceneEffectPriority.Event;

		public override bool IsSceneEffectActive(Player player) {
			if (Main.gameMenu || !player.active || (!Main.remixWorld && player.position.Y >= Main.worldSurface * 16.0 + NPC.sHeight)) {
				return false;
			}
			MechArmyInvasion invasion = ModContent.GetInstance<MechArmyInvasion>();
			return invasion.Active && invasion.HasNearbyRoster();
		}
	}

	/// <summary>The Mech Army's sounds (client-side; tModLoader loads the.wav files; nothing plays on a server).</summary>
	public static class MechArmySounds
	{
		/// <summary>The Annoy-o-tron's hi-lo siren, 0.96 s, played once a second; two at a time at most.</summary>
		public static readonly SoundStyle Alarm = new("Cogpunk/Assets/Sounds/MechArmy/AlarmSiren") {
			Volume = 0.5f,
			MaxInstances = 2,
			SoundLimitBehavior = SoundLimitBehavior.IgnoreNew,
		};

		/// <summary>The Boombot's proximity beep.</summary>
		public static readonly SoundStyle Beep = new("Cogpunk/Assets/Sounds/MechArmy/BoombotBeep") {
			Volume = 0.45f,
			MaxInstances = 4,
			SoundLimitBehavior = SoundLimitBehavior.ReplaceOldest,
		};
	}
}

using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Jungle.NPCs;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.NPCs
{
	/// <summary>
	/// Jade Beetle, one of Jadey's coin minions: the <see cref="RhinoBeetle"/>'s body, AI and frames (its brace,
	/// charge, toss, flight), carved in jade over bronze with a gilt vein, and pre-Hardmode numbers: Coghaven's
	/// tier, T4. Its ram and touch lay a stack of the jade curse. It spawns naturally in Coghaven and also hatches
	/// from Jadey's coins (<see cref="JadeyMinion"/>).
	/// </summary>
	public class JadeBeetle : RhinoBeetle
	{
		public const int JadeLife = 238, JadeContact = 60, JadeDefense = 18;
		public const float JadeRam = 1.5f, JadeTouch = 1.2f, JadeToss = 7f, JadeResist = 0.4f;
		public const float CoghavenSpawnWeight = 1f;
		private static readonly string[] JadeGores = { "JadeBeetle_GoreHorn", "JadeBeetle_GoreShell", "JadeBeetle_GoreLeg" };

		private static Asset<Texture2D> jadeFar, jadeNear, jadeGlow;

		protected override int ExpertLife => JadeLife;
		protected override int ExpertContact => JadeContact;
		protected override int ExpertDefense => JadeDefense;
		protected override float Resist => JadeResist;
		protected override float RamPush => JadeRam;
		protected override float TouchPush => JadeTouch;
		protected override float Toss => JadeToss;
		protected override int CoinValue => 0;
		protected override string[] Gores => JadeGores;
		protected override int BloodDust => DustID.GemEmerald;
		protected override Asset<Texture2D> FarSheet => jadeFar;
		protected override Asset<Texture2D> NearSheet => jadeNear;
		protected override Asset<Texture2D> GlowSheet => jadeGlow;
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<CoghavenBiome>().ModBiomeBestiaryInfoElement;
		protected override bool HuntsNagas => false;                // Jadey's minion stays on the players

		protected override void LoadSheets() {
			jadeFar = DepthLayers.RequestOptional(Texture + "_Far");
			jadeNear = DepthLayers.RequestOptional(Texture + "_Near");
			jadeGlow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			jadeFar = jadeNear = jadeGlow = null;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			SpawnModBiomes = new[] { ModContent.GetInstance<CoghavenBiome>().Type };
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => CoghavenSpawnRules.SpawnWeight(spawnInfo, CoghavenSpawnWeight);

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<CoghavenBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		protected override void OnBeetleHit(Player target) {
			JadeCursePlayer.Hit(target);
		}
	}
}

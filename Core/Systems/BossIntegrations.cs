using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Cogpunk.Content.BloodMoon.NPCs;
using Cogpunk.Content.Bosses.Bezorro;
using Cogpunk.Content.Bosses.CursedConductor;
using Cogpunk.Content.Bosses.CursedConductor.Items;
using Cogpunk.Content.Bosses.Fungimancer;
using Cogpunk.Content.Bosses.Horacio;
using Cogpunk.Content.Bosses.Horacio.Items;
using Cogpunk.Content.Bosses.Jadey;
using Cogpunk.Content.Bosses.Jadey.Items;
using Cogpunk.Content.Bosses.LethalLearningMechanism;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Items;
using Cogpunk.Content.Bosses.Mechactus;
using Cogpunk.Content.Bosses.TarTyrant;
using Cogpunk.Content.Bosses.TarTyrant.Summon;
using Cogpunk.Content.Bosses.TrashTr0m;
using Cogpunk.Content.DisposalFacility.Boss;
using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.MechArmy;
using Cogpunk.Content.MechArmy.NPCs;
using Cogpunk.Content.OldBrassTown.NPCs;
using Cogpunk.Content.Research;
using Cogpunk.Content.Secrets.RatFever;
using Cogpunk.Content.Secrets.RatFever.Boss;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Core.Systems
{
	/// <summary>Registers Cogpunk encounters with optional boss tracking mods.</summary>
	public sealed class BossIntegrations : ModSystem
	{
		private const string Checklist = "BossChecklist", Cursor = "BossCursor";
		private const string Boss = "LogBoss", Miniboss = "LogMiniBoss", Event = "LogEvent";
		private const string JaegerIcon = "Cogpunk/Content/MechArmy/Armor/JaegerHelmet";
		private const string SheriffIcon = "Cogpunk/Content/OldBrassTown/Accessories/StarOfHonor";
		private const string MechromancerIcon = "Cogpunk/Content/BloodMoon/Weapons/PossessedCog";
		private const string UnknownHeadIcon = "Cogpunk/Content/Research/UI/ResearchQuestion";
		private const string UnknownName = "???";

		private sealed record SecretEntry(LocalizedText ChecklistName, LocalizedText BossName, Func<ResearchPlayer, bool> Discovered);

		private readonly List<SecretEntry> secrets = new();
		private Action<LocalizedText, string> setChecklistName;

		public override void PostSetupContent() {
			RegisterChecklist();
			RegisterMinibossCursors();
		}

		private void RegisterChecklist() {
			if (!ModLoader.TryGetMod(Checklist, out Mod checklist) || checklist.Version < new Version(1, 6)) {
				return;
			}
			if (!Main.dedServ) {
				BindChecklistLabels();
			}

			// Boss Checklist's vanilla anchors: King Slime 1, Eye 2, evil boss 3, Skeletron 5, Deerclops 6,
			// Wall of Flesh 7 (Hardmode entries are above 7), Queen Slime 8, mechanical bosses 9–11, Duke Fishron 14.
			RegisterNpc<TrashTr0m>(Boss, 1.8f, static () => TrashTr0mSystem.Downed, ModContent.ItemType<Junkbait>());
			RegisterMechArmy();
			RegisterNpc<Jaeger>(Miniboss, 2.25f, static () => ResearchWorld.JaegerDefeated,
				icon: JaegerIcon);
			RegisterNpc<Sheriff>(Miniboss, 3.7f, static () => ResearchWorld.SheriffDefeated,
				icon: SheriffIcon);
			RegisterNpc<TarTyrant>(Boss, 5.5f, static () => TarTyrantSystem.Downed, ModContent.ItemType<Scrapworm>());
			RegisterNpc<Jadey>(Boss, 6.4f, static () => JadeySystem.Downed, ModContent.ItemType<JadeIncense>());
			RegisterNpc<Mechactus>(Boss, 6.6f, static () => MechactusSystem.Downed, discovery: static r => r.Has(ResearchNodes.ThatsPunk));
			RegisterNpc<CursedConductor>(Boss, 6.8f, static () => CursedConductorSystem.Downed, ModContent.ItemType<CursedWhistle>());
			RegisterNpc<Mechromancer>(Miniboss, 7.2f, static () => ResearchWorld.MechromancerDefeated,
				icon: MechromancerIcon);
			RegisterNpc<Horacio>(Boss, 8.3f, static () => HoracioSystem.Downed, ModContent.ItemType<CultistFlyer>());
			RegisterRatFever();
			RegisterNpc<RatKing>(Boss, 9.6f, static () => RatFeverInvasion.Won, discovery: static r => r.Has(ResearchNodes.TheKing));
			RegisterNpc<LethalLearningMechanism>(Boss, 11.5f, static () => MindSystem.Downed, ModContent.ItemType<MechanicalBrain>());          // the fourth of them, before Plantera (12)
			RegisterNpc<Bezorro>(Boss, 11.7f, static () => BezorroSystem.Downed, discovery: static r => r.TouchedRuinsStone);          // the ruins open after all four of them (0.94.0)
			RegisterNpc<Salamancer>(Boss, 12.5f, static () => SalamancerSystem.Downed);          // after Plantera (12), before Golem (13)
			RegisterNpc<Fungimancer>(Boss, 14.1f, static () => FungimancerSystem.Downed, discovery: static r => r.FoundRainbowMushroom);
		}

		private void RegisterNpc<T>(string category, float progression, Func<bool> defeated,
			int spawnItem = ItemID.None, string icon = null, Func<ResearchPlayer, bool> discovery = null)
			where T : ModNPC {
			T npc = ModContent.GetInstance<T>();
			string portrait = icon ?? npc.Texture + "_Head_Boss";
			bool secret = discovery != null;
			var data = EntryData(npc.Name, npc.DisplayName, portrait, secret);
			if (secret) {
				string victory = KnowledgeTasks.Boss(npc.Type);
				var entry = new SecretEntry(Mod.GetLocalization($"BossChecklistIntegration.{npc.Name}.MaskedName"),
					npc.DisplayName, r => discovery(r) || r.Earned(victory));
				data["displayName"] = entry.ChecklistName;
				if (!Main.dedServ) {
					secrets.Add(entry);
					AddSecretPortrait(data, entry, portrait);
				}
			}
			else if (spawnItem != ItemID.None) {
				data["spawnItems"] = spawnItem;
			}
			Register(category, npc.Name, progression, defeated, npc.Type, data);
		}

		private void RegisterMechArmy() {
			var invasion = ModContent.GetInstance<MechArmyInvasion>();
			List<int> roster = Mod.GetContent<ModNPC>().Select(npc => npc.Type).Where(type => invasion.KillValue(type) > 0).ToList();
			const string name = "MechArmy";
			Register(Event, name, 2.2f, () => invasion.Downed, roster, EntryData(name, invasion.DisplayName, invasion.IconPath));
		}

		/// <summary>The Rat Fever (0.67.0): a secret event, masked as the secret bosses are until the rat thief was caught.</summary>
		private void RegisterRatFever() {
			var invasion = ModContent.GetInstance<RatFeverInvasion>();
			List<int> roster = Mod.GetContent<ModNPC>().Select(npc => npc.Type).Where(type => invasion.KillValue(type) > 0).ToList();
			const string name = "RatFever";
			var data = EntryData(name, invasion.DisplayName, invasion.IconPath, secret: true);
			var entry = new SecretEntry(Mod.GetLocalization($"BossChecklistIntegration.{name}.MaskedName"), invasion.DisplayName,
				static r => r.Has(ResearchNodes.TheKing));
			data["displayName"] = entry.ChecklistName;
			if (!Main.dedServ) {
				secrets.Add(entry);
				AddSecretPortrait(data, entry, invasion.IconPath);
			}
			Register(Event, name, 9.5f, () => invasion.Downed, roster, data);
		}

		private Dictionary<string, object> EntryData(string name, LocalizedText displayName, string icon, bool secret = false) {
			string spawnInfoKey = secret ? "BossChecklistIntegration.SecretQuest" : $"BossChecklistIntegration.{name}.SpawnInfo";
			var data = new Dictionary<string, object> {
				["displayName"] = displayName,
				["spawnInfo"] = Mod.GetLocalization(spawnInfoKey),
			};
			// Layered NPCs use sprite atlases. Reuse the encounter icons instead of displaying whole animation sheets.
			if (!secret && !Main.dedServ && ModContent.HasAsset(icon)) {
				var portrait = ModContent.Request<Texture2D>(icon);
				data["overrideHeadTextures"] = icon;
				data["customPortrait"] = (Action<SpriteBatch, Rectangle, Color>)((batch, area, tint) => DrawPortrait(batch, area, tint, portrait));
			}
			return data;
		}

		private static void AddSecretPortrait(Dictionary<string, object> data, SecretEntry entry, string icon) {
			// The small icon is a question mark even in tooltips that cache head textures.
			data["overrideHeadTextures"] = UnknownHeadIcon;
			Asset<Texture2D> portrait = ModContent.HasAsset(icon) ? ModContent.Request<Texture2D>(icon) : null;
			data["customPortrait"] = (Action<SpriteBatch, Rectangle, Color>)((batch, area, tint) => {
				if (portrait != null && LocalResearch() is ResearchPlayer research && entry.Discovered(research)) {
					DrawPortrait(batch, area, tint, portrait);
				}
			});
		}

		private static ResearchPlayer LocalResearch() => !Main.gameMenu && Main.LocalPlayer.active
			? Main.LocalPlayer.GetModPlayer<ResearchPlayer>() : null;

		public override void UpdateUI(GameTime gameTime) {
			if (secrets.Count > 0) {
				UpdateSecretNames(LocalResearch());
			}
		}

		public override void OnWorldUnload() => UpdateSecretNames(null);

		public override void Unload() {
			secrets.Clear();
			setChecklistName = null;
		}

		private void UpdateSecretNames(ResearchPlayer research) {
			if (setChecklistName == null) {
				return;
			}
			foreach (SecretEntry entry in secrets) {
				string name = research != null && entry.Discovered(research) ? entry.BossName.Value : UnknownName;
				if (entry.ChecklistName.Value != name) {
					setChecklistName(entry.ChecklistName, name);
				}
			}
		}

		private void BindChecklistLabels() {
			const BindingFlags instance = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
			try {
				// Boss Checklist reads this LocalizedText when it builds its list. Only this entry's own label is updated.
				setChecklistName = typeof(LocalizedText).GetMethod("SetValue", instance, null, new[] { typeof(string) }, null)
					?.CreateDelegate<Action<LocalizedText, string>>();
				if (setChecklistName == null) {
					SafeLog.Warn("BossChecklist.SecretNames", "Secret checklist names cannot be refreshed on this tModLoader version.");
				}
			}
			catch (Exception e) {
				SafeLog.Error("BossChecklist.SecretDisplay", e);
			}
		}

		private static void DrawPortrait(SpriteBatch batch, Rectangle area, Color tint, Asset<Texture2D> portrait) {
			Texture2D texture = portrait.Value;
			float scale = Math.Min(3f, Math.Min((float)area.Width / texture.Width, (float)area.Height / texture.Height));
			int width = (int)(texture.Width * scale), height = (int)(texture.Height * scale);
			batch.Draw(texture, new Rectangle(area.Center.X - width / 2, area.Center.Y - height / 2, width, height), tint);
		}

		private void Register(string category, string name, float progression, Func<bool> defeated, object npcTypes, Dictionary<string, object> data) {
			if (CrossMod.TryCall(Checklist, out object result, category, Mod, name, progression, defeated, npcTypes, data) && result is not "Success") {
				SafeLog.Warn($"BossChecklist.{name}", $"Boss Checklist did not accept the entry for {name}.");
			}
		}

		private static void RegisterMinibossCursors() {
			if (Main.dedServ || !CrossMod.IsLoaded(Cursor)) {
				return;
			}

			// Full bosses already have map head icons. Boss Cursor's AddNpc call handles the extra targets.
			RegisterCursor<Jaeger>(JaegerIcon);
			RegisterCursor<Sheriff>(SheriffIcon);
			RegisterCursor<Mechromancer>(MechromancerIcon);
		}

		private static void RegisterCursor<T>(string icon) where T : ModNPC {
			if (ModContent.HasAsset(icon)) {
				Texture2D texture = ModContent.Request<Texture2D>(icon, AssetRequestMode.ImmediateLoad).Value;
				CrossMod.TryCall(Cursor, out _, "AddNpc", ModContent.NPCType<T>(), texture);
			}
		}
	}
}

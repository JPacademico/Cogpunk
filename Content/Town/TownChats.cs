using System.Collections.Generic;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent.UI;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Town
{
	/// <summary>
	/// The emote bubbles Cogpunk's townsfolk trade with vanilla's (0.61.1, user: "Add new talking balloons sunny interactions
	/// beetween the mod town npcs and other town npcs").
	/// <para>Vanilla's townsfolk stop now and then to "talk": each shows an emote bubble picked on the server from a list of
	/// what is around them (decompiled <c>EmoteBubble.PickNPCEmote</c>: the townsfolk present by their face emotes, the biome,
	/// critters, items, the weather...; its <c>ProbeExceptions</c> already gives some pairs their own reactions, such as the Arms
	/// Dealer's anger at the Guide), and tModLoader lets a mod add to that list (<c>ModNPC.PickEmote</c> for the speaker,
	/// <c>GlobalNPC.PickEmote</c> for everyone; returning null keeps vanilla's random pick). The picks here only add entries,
	/// several times over for weight, so vanilla's own topics still come up. The server picks and sends the bubble (message
	/// 91), so every client sees the same chat.</para>
	/// <para>The Broker: stonks for everyone; fear and a silver bullet with the Arms Dealer; love, gold and stonks with the Tax
	/// Collector; gold and a wink with the Merchant; a scowl and a run from the Nurse (she wants his blood); gold piles at the
	/// Last Ghedalari's gold; confusion at the Dryad's nature talk; a full moon on a full-moon night. Talking about him, others
	/// show his face (<see cref="BrokerEmote"/>, <c>NPCID.Sets.FaceEmote</c>); the Arms Dealer laughs and waves a silver
	/// bullet; the Tax Collector and the Merchant talk money; the Nurse wants a blood sample; the town dog growls and the town cat
	/// flees; on a full-moon night everyone is afraid of him.</para>
	/// <para>The Last Ghedalari (who speaks only Ghedalari): half the time he explains a word of his to them, the rune and what it means (0.78.0, <see
	/// cref="GhedalariLesson"/>); else love for the Witch Doctor's masks and the Dryad's trees, a scowl at
	/// the Arms Dealer's loud guns and at the Broker eyeing his gold; others are confused by him, save the Witch Doctor (love)
	/// and the Dryad.</para>
	/// </summary>
	public static class TownChats
	{
		/// <summary>A full moon tonight (vanilla's moon phase 0, at night).</summary>
		public static bool FullMoonNight => !Main.dayTime && Main.moonPhase == 0;

		private static void Add(List<int> list, int emote, int times) {
			for (int k = 0; k < times; k++) {
				list.Add(emote);
			}
		}

		/// <summary>The Broker talks to <paramref name="other"/>.</summary>
		public static void BrokerSays(List<int> list, WorldUIAnchor other) {
			int stonks = ModContent.EmoteBubbleType<StonksEmote>();
			if (FullMoonNight) {
				Add(list, ModContent.EmoteBubbleType<FullMoonEmote>(), 4);
			}
			if (other?.entity is Player) {
				Add(list, stonks, 3);                            // invest with him
				Add(list, EmoteID.ItemGoldpile, 1);
				return;
			}
			if (other?.entity is not NPC npc) {
				return;
			}
			switch (npc.type) {
				case NPCID.ArmsDealer:
					Add(list, EmoteID.EmoteFear, 3);                 // silver bullets
					Add(list, ModContent.EmoteBubbleType<SilverBulletEmote>(), 2);
					break;
				case NPCID.TaxCollector:
					Add(list, EmoteID.EmotionLove, 2);
					Add(list, EmoteID.ItemGoldpile, 2);
					Add(list, stonks, 2);
					break;
				case NPCID.Merchant:
					Add(list, EmoteID.ItemGoldpile, 2);
					Add(list, EmoteID.EmoteWink, 1);
					Add(list, stonks, 1);
					break;
				case NPCID.Nurse:
					Add(list, EmoteID.EmoteScowl, 2);                // she keeps asking about his blood
					Add(list, EmoteID.EmoteRun, 1);
					break;
				case NPCID.GoblinTinkerer:
					Add(list, EmoteID.ItemGoldpile, 2);              // reforging fees
					Add(list, EmoteID.EmoteLaugh, 1);
					break;
				case NPCID.Dryad:
					Add(list, EmoteID.EmoteConfused, 2);             // nature talk
					break;
				default:
					if (npc.type == ModContent.NPCType<Friendobo>()) {
						Add(list, EmoteID.ItemGoldpile, 3);          // all that Ghedalar gold
						Add(list, EmoteID.EmoteWink, 1);
					}
					else {
						Add(list, stonks, 2);
					}
					break;
			}
		}

		/// <summary>The Last Ghedalari talks to <paramref name="other"/>.</summary>
		public static void GhedalariSays(List<int> list, WorldUIAnchor other) {
			if (other?.entity is not NPC npc) {
				return;
			}
			switch (npc.type) {
				case NPCID.WitchDoctor:
					Add(list, EmoteID.EmotionLove, 3);               // masks like the faces his people carved
					break;
				case NPCID.Dryad:
					Add(list, EmoteID.MiscTree, 2);
					Add(list, EmoteID.EmotionLove, 1);
					break;
				case NPCID.ArmsDealer:
					Add(list, EmoteID.EmoteScowl, 2);                // loud weapons
					break;
				case NPCID.Guide:
					Add(list, EmoteID.EmoteNote, 1);                 // he talks on; nobody understands
					Add(list, EmoteID.EmoteConfused, 1);
					break;
				default:
					if (npc.type == ModContent.NPCType<Broker>()) {
						Add(list, EmoteID.EmoteScowl, 2);            // the wolf is eyeing his gold
						Add(list, EmoteID.EmotionAnger, 1);
					}
					break;
			}
			int lesson = GhedalariLesson.Any();
			if (lesson > 0) {
				Add(list, lesson, System.Math.Max(3, list.Count));       // as many as everything else he might say
			}
		}

		/// <summary>The Banned Cultist talks to <paramref name="other"/>.</summary>
		public static void CultistSays(List<int> list, WorldUIAnchor other) {
			if (other?.entity is not NPC npc) {
				return;
			}
			switch (npc.type) {
				case NPCID.GoblinTinkerer:
					Add(list, EmoteID.EmotionLove, 2);               // shop talk
					Add(list, EmoteID.ItemGoldpile, 1);
					break;
				case NPCID.Clothier:
					Add(list, EmoteID.EmoteWink, 2);                 // they both got away
					Add(list, EmoteID.BossSkeletron, 1);
					break;
				case NPCID.Cyborg:
				case NPCID.WitchDoctor:
					Add(list, EmoteID.EmoteScowl, 3);
					break;
				default:
					Add(list, EmoteID.BossCultist, 1);               // do not listen to them
					Add(list, EmoteID.EmoteNote, 1);
					break;
			}
		}

		/// <summary>A vanilla (or another mod's) townsperson <paramref name="npc"/> talks to one of ours.</summary>
		public static void OthersSay(NPC npc, List<int> list, NPC ours) {
			if (ours.type == ModContent.NPCType<BannedCultist>()) {
				Add(list, npc.type is NPCID.GoblinTinkerer or NPCID.Clothier ? EmoteID.EmotionLove : EmoteID.EmoteConfused, 1);      // isn't he one of them?
				return;
			}
			if (ours.type == ModContent.NPCType<Broker>()) {
				if (FullMoonNight) {
					Add(list, EmoteID.EmoteFear, 3);                 // a werewolf, under a full moon
					Add(list, EmoteID.EmoteRun, 1);
				}
				switch (npc.type) {
					case NPCID.ArmsDealer:
						Add(list, ModContent.EmoteBubbleType<SilverBulletEmote>(), 3);
						Add(list, EmoteID.EmoteLaugh, 2);
						break;
					case NPCID.TaxCollector:
						Add(list, EmoteID.ItemGoldpile, 2);
						Add(list, ModContent.EmoteBubbleType<StonksEmote>(), 2);
						Add(list, EmoteID.EmotionLove, 1);
						break;
					case NPCID.Merchant:
						Add(list, EmoteID.ItemGoldpile, 2);
						Add(list, ModContent.EmoteBubbleType<StonksEmote>(), 1);
						break;
					case NPCID.Nurse:
						Add(list, EmoteID.ItemLifePotion, 1);            // a blood sample, please
						Add(list, EmoteID.EmoteSilly, 1);
						break;
					case NPCID.TownDog:
						Add(list, EmoteID.EmotionAnger, 2);
						break;
					case NPCID.TownCat:
						Add(list, EmoteID.EmoteFear, 2);
						break;
				}
				return;
			}
			if (ours.type == ModContent.NPCType<Friendobo>()) {
				switch (npc.type) {
					case NPCID.WitchDoctor:
						Add(list, EmoteID.EmotionLove, 2);
						break;
					case NPCID.Dryad:
						Add(list, EmoteID.EmotionLove, 1);
						Add(list, EmoteID.MiscTree, 1);
						break;
					default:
						Add(list, EmoteID.EmoteConfused, 2);             // nobody here speaks Ghedalari
						break;
				}
			}
		}
	}

	/// <summary>Vanilla's (and other mods') townsfolk talking to Cogpunk's: they add their reactions (<see cref="TownChats"/>).
	/// Cogpunk's own speakers pick in their <c>ModNPC.PickEmote</c>.</summary>
	public sealed class TownChatter : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && entity.townNPC;

		public override int? PickEmote(NPC npc, Player closestPlayer, List<int> emoteList, WorldUIAnchor otherAnchor) {
			if (npc.ModNPC is Broker or Friendobo or BannedCultist || otherAnchor?.entity is not NPC other || !other.active) {
				return null;
			}
			if (other.ModNPC is Broker or Friendobo or BannedCultist) {
				TownChats.OthersSay(npc, emoteList, other);
			}
			return null;                                         // vanilla picks one from the list
		}
	}

	/// <summary>The Broker's face: the bubble other townsfolk show when they talk about him (<c>NPCID.Sets.FaceEmote</c>), and his
	/// entry in the emote menu's Town category. Two frames side by side in vanilla's 34x28 cell, his head and his head
	/// blinking (art/town/make_broker_art.py).</summary>
	public class BrokerEmote : ModEmoteBubble
	{
		private string texture;

		public override string Texture => texture ??= TextureFallback.Resolve(base.Texture);

		public override void SetStaticDefaults() {
			AddToCategory(EmoteID.Category.Town);
		}
	}

	/// <summary>"Stonks": a green chart jumping up off a stack of gold. The Broker's favourite topic.
	/// <para>Vanilla flips a bubble and the emote in it when the speaker faces right (decompiled <c>EmoteBubble.GetPosition</c>:
	/// the effect is <c>direction != -1</c>; <c>Draw</c> draws the emote with it; only the "?" and "z" emotes are spared), which
	/// would turn the rising chart into a falling one. The sheet holds its two frames and then the same two mirrored
	/// (art/town/make_broker_art.py <c>with_mirrored</c>), and a flipped bubble takes the mirrored pair, so the flip puts the chart
	/// back. No allocation: a frame is a struct.</para></summary>
	public class StonksEmote : ModEmoteBubble
	{
		private const int FrameWidth = 34, FrameHeight = 28;

		private string texture;

		public override string Texture => texture ??= TextureFallback.Resolve(base.Texture);

		public override void SetStaticDefaults() {
			AddToCategory(EmoteID.Category.Items);
		}

		public override Rectangle? GetFrame() {
			EmoteBubble bubble = EmoteBubble;                    // each bubble's own instance (EmoteBubbleLoader: NewInstance(bubble))
			WorldUIAnchor anchor = bubble?.anchor;
			bool flipped = anchor != null && anchor.type == WorldUIAnchor.AnchorType.Entity && anchor.entity != null && anchor.entity.direction != -1;
			int frame = ((bubble?.frame ?? 0) & 1) + (flipped ? 2 : 0);
			return new Rectangle(frame * FrameWidth, 0, FrameWidth, FrameHeight);
		}

		public override Rectangle? GetFrameInEmoteMenu(int frame, int frameCounter) => new Rectangle((frame & 1) * FrameWidth, 0, FrameWidth, FrameHeight);
	}

	/// <summary>A silver bullet with a running glint: the Arms Dealer's joke and the Broker's fear.</summary>
	public class SilverBulletEmote : ModEmoteBubble
	{
		private string texture;

		public override string Texture => texture ??= TextureFallback.Resolve(base.Texture);

		public override void SetStaticDefaults() {
			AddToCategory(EmoteID.Category.Items);
		}
	}

	/// <summary>A full moon flaring: the Broker on a full-moon night.</summary>
	public class FullMoonEmote : ModEmoteBubble
	{
		private string texture;

		public override string Texture => texture ??= TextureFallback.Resolve(base.Texture);

		public override void SetStaticDefaults() {
			AddToCategory(EmoteID.Category.NatureAndWeather);
		}
	}
}

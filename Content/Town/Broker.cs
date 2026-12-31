using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.Personalities;
using Terraria.GameContent.UI;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.Utilities;

namespace Cogpunk.Content.Town
{
	/// <summary>
	/// The Broker, a werewolf in a business suit (0.61.0, user: "add a new node to the economic node chain after free market called
	/// "werewolf of wallstreet" that should cost 1 paltinum coin and unlocks a new town NPC. This town npc should look like a
	/// werewolf business man (base game werewolf with a suitcase and suit and tie). This new npc has to have a option were the player
	/// can give any amount of money (stacks) and after every 3 in game days the player gets 10% of that value passively directly
	/// into his piggy bank, the player can also withdraw to get the money back but with a -10% penalty").
	/// <para>He moves into a free house once someone in the world has researched Werewolf of Wallstreet (<see
	/// cref="Research.ResearchWorld.BrokerInvited"/>). His first button opens the investment window (<see cref="BrokerUISystem"/>:
	/// coins put in are invested), his second withdraws everything for 90% after a confirming second press. The fund itself is
	/// each character's (<see cref="BrokerPlayer"/>).</para>
	/// <para>Vanilla's townsfolk in every respect (ExampleMod 1.4.4's <c>ExamplePerson</c>, as <see cref="Friendobo"/>): vanilla's
	/// town AI and the Guide's frame rules over a 25-frame sheet (<c>art/town/make_broker_art.py</c>); he throws gold coins at
	/// danger (vanilla's Coin Gun shot, projectile 160: dust on its death and nothing else, decompiled <c>Projectile.Kill</c>);
	/// the vanilla Werewolf's hurt sound; a party hat on his crown; a shimmered form (a white wolf in a navy suit) with its own
	/// map head; happiness.</para>
	/// </summary>
	[AutoloadHead]
	public class Broker : CogpunkNPC
	{
		/// <summary>The party hat sits on his crown, between his ears: vanilla puts it at the hitbox's top plus this (down); they rise over his
		/// hitbox as the Ghedalari's crest does.</summary>
		public const int PartyHatOffsetY = -4;
		public const int DialogueLines = 6;
		private static readonly string[] GoreNames = { "Broker_GoreHead", "Broker_GoreArm", "Broker_GoreLeg" };

		private static int shimmerHead = -1;
		private static bool hasShimmer;
		private static ITownNPCProfile profile;

		/// <summary>The shimmered form's map and housing head (clients, when the texture exists: ExampleMod's
		/// <c>Mod.AddNPCHeadTexture</c> in <c>Load</c>).</summary>
		public override void Load() {
			string head = Texture + "_Shimmer_Head";
			if (!Main.dedServ && ModContent.HasAsset(head)) {
				shimmerHead = Mod.AddNPCHeadTexture(Type, head);
			}
		}

		public override void Unload() {
			profile = null;
			shimmerHead = -1;
		}

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 25;
			NPCID.Sets.ExtraFramesCount[Type] = 9;
			NPCID.Sets.AttackFrameCount[Type] = 4;
			NPCID.Sets.DangerDetectRange[Type] = 600;
			NPCID.Sets.AttackType[Type] = 0;            // throwing
			NPCID.Sets.AttackTime[Type] = 50;
			NPCID.Sets.AttackAverageChance[Type] = 30;
			NPCID.Sets.HatOffsetY[Type] = PartyHatOffsetY;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Velocity = 1f, Direction = -1 });
			hasShimmer = Main.dedServ || ModContent.HasAsset(Texture + "_Shimmer");
			NPCID.Sets.ShimmerTownTransform[Type] = true;
			NPCID.Sets.FaceEmote[Type] = ModContent.EmoteBubbleType<BrokerEmote>();   // others' bubbles when they talk about him

			NPC.Happiness
				.SetBiomeAffection<ForestBiome>(AffectionLevel.Like)         // a wolf's woods, a short walk from the market
				.SetBiomeAffection<HallowBiome>(AffectionLevel.Dislike)      // too bright to count money in
				.SetNPCAffection(NPCID.TaxCollector, AffectionLevel.Love)    // a fellow professional
				.SetNPCAffection(NPCID.Merchant, AffectionLevel.Like)        // a reliable client
				.SetNPCAffection(NPCID.Nurse, AffectionLevel.Dislike)        // she keeps asking about his blood
				.SetNPCAffection(NPCID.ArmsDealer, AffectionLevel.Hate);     // silver bullets
		}

		public override void SetDefaults() {
			NPC.townNPC = true;
			NPC.friendly = true;
			NPC.width = 18;
			NPC.height = 40;
			NPC.aiStyle = NPCAIStyleID.Passive;
			NPC.damage = 10;
			NPC.defense = 15;
			NPC.lifeMax = 250;
			NPC.HitSound = SoundID.NPCHit6;             // the vanilla Werewolf's
			NPC.DeathSound = SoundID.NPCDeath1;
			NPC.knockBackResist = 0.5f;
			AnimationType = NPCID.Guide;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Surface,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		/// <summary>He comes only once someone in the world has researched Werewolf of Wallstreet.</summary>
		public override bool CanTownNPCSpawn(int numTownNPCs) => Research.ResearchWorld.BrokerInvited;

		/// <summary>His two looks (vanilla picks by the synced <c>townNpcVariationIndex</c>: 1 once shimmered); no party texture
		/// (vanilla then draws the party hat on the plain one). Built once; a client without the shimmered sheet keeps the plain
		/// look.</summary>
		public override ITownNPCProfile TownNPCProfile() {
			if (profile == null) {
				int head = NPCHeadLoader.GetHeadSlot(HeadTexture);
				Profiles.DefaultNPCProfile plain = new(Texture, head, null);
				profile = hasShimmer
					? new Profiles.StackedNPCProfile(plain, new Profiles.DefaultNPCProfile(Texture + "_Shimmer", shimmerHead >= 0 ? shimmerHead : head, null))
					: plain;
			}
			return profile;
		}

		public override List<string> SetNPCNameList() => new() {
			"Wolfgang", "Lowell", "Remus", "Fenwick", "Conrad", "Ulric", "Lupo", "Vargas",
		};

		public override string GetChat() {
			WeightedRandom<string> chat = new();
			for (int k = 1; k <= DialogueLines; k++) {
				chat.Add(this.GetLocalization("Dialogue." + k).Value);
			}
			BrokerPlayer fund = Main.LocalPlayer.GetModPlayer<BrokerPlayer>();
			if (fund.Invested > 0) {
				chat.Add(this.GetLocalization("Dialogue.Invested").Format(BrokerBank.CoinText(fund.Invested)), 2.0);
			}
			if (Main.moonPhase == 0 && !Main.dayTime) {
				chat.Add(this.GetLocalization("Dialogue.FullMoon").Value, 2.0);
			}
			int armsDealer = NPC.FindFirstNPC(NPCID.ArmsDealer);
			if (armsDealer >= 0) {
				chat.Add(this.GetLocalization("Dialogue.ArmsDealer").Format(Main.npc[armsDealer].GivenName), 0.8);
			}
			return chat;
		}

		/// <summary>His emote bubbles when he stops to talk (<see cref="TownChats.BrokerSays"/>; the server picks).</summary>
		public override int? PickEmote(Player closestPlayer, List<int> emoteList, WorldUIAnchor otherAnchor) {
			TownChats.BrokerSays(emoteList, otherAnchor);
			return null;
		}

		public override void SetChatButtons(ref string button, ref string button2) {
			button = Language.GetTextValue("Mods.Cogpunk.Town.Broker.InvestButton");
			button2 = Language.GetTextValue("Mods.Cogpunk.Town.Broker.WithdrawButton");
		}

		public override void OnChatButtonClicked(bool firstButton, ref string shop) {
			if (firstButton) {
				BrokerUISystem.Open(NPC.whoAmI);
			}
			else {
				Main.npcChatText = Main.LocalPlayer.GetModPlayer<BrokerPlayer>().WithdrawPressed();
			}
		}

		public override void TownNPCAttackStrength(ref int damage, ref float knockback) {
			damage = 20;
			knockback = 4f;
		}

		public override void TownNPCAttackCooldown(ref int cooldown, ref int randExtraCooldown) {
			cooldown = 60;
			randExtraCooldown = 30;
		}

		public override void TownNPCAttackProj(ref int projType, ref int attackDelay) {
			projType = ProjectileID.GoldCoin;           // he throws money at the problem
			attackDelay = 8;
		}

		public override void TownNPCAttackProjSpeed(ref float multiplier, ref float gravityCorrection, ref float randomOffset) {
			multiplier = 10f;
			gravityCorrection = 0f;
			randomOffset = 0.4f;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 12;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.Blood, out _);
			}
			if (NPC.life <= 0) {
				foreach (string name in GoreNames) {
					if (Mod.TryFind(name, out ModGore gore)) {
						SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
							NPC.velocity * 0.5f + Main.rand.NextVector2Circular(2f, 2f), gore.Type, out _);
					}
				}
			}
		}
	}
}

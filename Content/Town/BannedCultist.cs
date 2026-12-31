using System.Collections.Generic;
using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Ascension.UI;
using Cogpunk.Content.Bosses.Horacio;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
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
	/// The Banned Cultist (0.101.0, user, 2026-12-31: "add a new town npc to our mod called "Banned cultist" it can appear after horacio is defeated and is suposed to be a cultist that was banned because it was against forced ascention
	/// experiments. Ensure cool design so it does not look identical to the cultist enemy. Normal town npc size. He should sell an Ascention Table and should also be able to disenchant reforge tiered equipment").
	/// <para>An old engraver of the cult's. They took his arm for a brass one before he had been asked, and when he stood up for the others they broke his mask and threw him out: the cowl is down for good, half of the mask is still
	/// on, and their sign on his chest is crossed out in red paint, by his own hand.</para>
	/// <para>He moves into a free house once Horacio has fallen in this world (<see cref="HoracioSystem.Downed"/>). Vanilla's townsfolk in every respect, as the <see cref="Broker"/>: the Guide's frame rules over a 25-frame sheet
	/// (<c>art/town/make_banned_cultist_art.py</c>), a shimmered look with its own map head, happiness, his face in the others' bubbles. In danger he throws a cog orb that hasn't quite set (<see cref="RawCogOrb"/>).</para>
	/// </summary>
	[AutoloadHead]
	public class BannedCultist : CogpunkNPC
	{
		public const string ShopName = "Shop";
		public const int PartyHatOffsetY = -6, DialogueLines = 8;
		private static readonly string[] GoreNames = { "BannedCultist_GoreHead", "BannedCultist_GoreArm", "BannedCultist_GoreLeg" };

		private static int shimmerHead = -1;
		private static bool hasShimmer;
		private static ITownNPCProfile profile;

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
			NPCID.Sets.DangerDetectRange[Type] = 700;
			NPCID.Sets.AttackType[Type] = 0;            // throwing
			NPCID.Sets.AttackTime[Type] = 60;
			NPCID.Sets.AttackAverageChance[Type] = 30;
			NPCID.Sets.HatOffsetY[Type] = PartyHatOffsetY;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Velocity = 1f, Direction = -1 });
			hasShimmer = Main.dedServ || ModContent.HasAsset(Texture + "_Shimmer");
			NPCID.Sets.ShimmerTownTransform[Type] = true;
			NPCID.Sets.FaceEmote[Type] = ModContent.EmoteBubbleType<BannedCultistEmote>();

			NPC.Happiness
				.SetBiomeAffection<UndergroundBiome>(AffectionLevel.Like)       // quiet, dry, and no choir
				.SetBiomeAffection<HallowBiome>(AffectionLevel.Dislike)         // he has had enough of blinding lights
				.SetNPCAffection(NPCID.GoblinTinkerer, AffectionLevel.Love)     // somebody else who works on things, not on people
				.SetNPCAffection(NPCID.Clothier, AffectionLevel.Like)           // cursed once, and free of it
				.SetNPCAffection(NPCID.Cyborg, AffectionLevel.Dislike)          // that arm of his brings it all back
				.SetNPCAffection(NPCID.WitchDoctor, AffectionLevel.Hate);       // rites
		}

		public override void SetDefaults() {
			NPC.townNPC = true;
			NPC.friendly = true;
			NPC.width = 18;
			NPC.height = 40;
			NPC.aiStyle = NPCAIStyleID.Passive;
			NPC.damage = 10;
			NPC.defense = 25;                           // half of him is brass
			NPC.lifeMax = 250;
			NPC.HitSound = SoundID.NPCHit1;
			NPC.DeathSound = SoundID.NPCDeath1;
			NPC.knockBackResist = 0.5f;
			AnimationType = NPCID.Guide;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) => bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
			BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Underground,
			new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
		});

		/// <summary>"it can appear after horacio is defeated".</summary>
		public override bool CanTownNPCSpawn(int numTownNPCs) => HoracioSystem.Downed;

		public override ITownNPCProfile TownNPCProfile() {
			if (profile == null) {
				int head = NPCHeadLoader.GetHeadSlot(HeadTexture);
				Profiles.DefaultNPCProfile plain = new(Texture, head, null);
				profile = hasShimmer ? new Profiles.StackedNPCProfile(plain, new Profiles.DefaultNPCProfile(Texture + "_Shimmer", shimmerHead >= 0 ? shimmerHead : head, null)) : plain;
			}
			return profile;
		}

		public override List<string> SetNPCNameList() => new() { "Anselm", "Emeric", "Ignatz", "Matthias", "Osric", "Tobias", "Cassian", "Bertram" };

		public override string GetChat() {
			WeightedRandom<string> chat = new();
			for (int k = 1; k <= DialogueLines; k++) {
				chat.Add(this.GetLocalization("Dialogue." + k).Value);
			}
			int tinkerer = NPC.FindFirstNPC(NPCID.GoblinTinkerer);
			if (tinkerer >= 0) {
				chat.Add(this.GetLocalization("Dialogue.GoblinTinkerer").Format(Main.npc[tinkerer].GivenName), 0.8);
			}
			if (NPC.downedGolemBoss) {
				chat.Add(this.GetLocalization("Dialogue.DataCenter").Value, 1.5);
			}
			return chat;
		}

		public override int? PickEmote(Player closestPlayer, List<int> emoteList, WorldUIAnchor otherAnchor) {
			TownChats.CultistSays(emoteList, otherAnchor);
			return null;
		}

		public override void SetChatButtons(ref string button, ref string button2) {
			button = Language.GetTextValue("LegacyInterface.28");                        // vanilla's "Shop"
			button2 = Language.GetTextValue("Mods.Cogpunk.Ascension.Disenchant.Button");
		}

		public override void OnChatButtonClicked(bool firstButton, ref string shop) {
			if (firstButton) {
				shop = ShopName;
			}
			else {
				DisenchantUISystem.Open(NPC.whoAmI);
			}
		}

		public override void AddShops() => new NPCShop(Type, ShopName).Add<AscensionTable>().Register();

		public override void TownNPCAttackStrength(ref int damage, ref float knockback) {
			damage = 30;
			knockback = 5f;
		}

		public override void TownNPCAttackCooldown(ref int cooldown, ref int randExtraCooldown) {
			cooldown = 45;
			randExtraCooldown = 30;
		}

		public override void TownNPCAttackProj(ref int projType, ref int attackDelay) {
			projType = ModContent.ProjectileType<RawCogOrb>();
			attackDelay = 8;
		}

		public override void TownNPCAttackProjSpeed(ref float multiplier, ref float gravityCorrection, ref float randomOffset) {
			multiplier = 9f;
			gravityCorrection = 6f;
			randomOffset = 0.3f;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 12;
			for (int k = 0; k < count; k++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 3 == 0 ? DustID.Copper : DustID.Blood, out _);
			}
			if (NPC.life > 0) {
				return;
			}
			foreach (string name in GoreNames) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)), NPC.velocity * 0.5f + Main.rand.NextVector2Circular(2f, 2f), gore.Type, out _);
				}
			}
		}
	}

	/// <summary>What he throws: a cog orb that hasn't set, which goes to pieces against whatever it meets.</summary>
	public class RawCogOrb : CogpunkProjectile
	{
		public override void SetDefaults() {
			Projectile.width = Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = 1;
			Projectile.timeLeft = 240;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.velocity.Y = MathHelper.Min(12f, Projectile.velocity.Y + 0.18f);
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.36f, 0.26f, 0.08f);
			if (Main.rand.NextBool(3) && SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.GoldFlame, out Dust d)) {
				d.noGravity = true;
				d.velocity *= 0.3f;
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Volume = 0.6f, Pitch = 0.2f }, Projectile.Center);
			for (int k = 0; k < 10; k++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, k % 2 == 0 ? DustID.GoldFlame : DustID.Copper, out Dust d)) {
					d.noGravity = k % 2 == 0;
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
				}
			}
		}
	}

	/// <summary>His face in the others' bubbles (two frames in vanilla's cell, the second blinking: art/town/make_banned_cultist_art.py).</summary>
	public class BannedCultistEmote : ModEmoteBubble
	{
		private string texture;

		public override string Texture => texture ??= TextureFallback.Resolve(base.Texture);

		public override void SetStaticDefaults() => AddToCategory(EmoteID.Category.Town);
	}
}

using System;
using System.Collections.Generic;
using System.IO;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// The Orbullom, a mage's artifact worn as a head (0.80.0, user: "add a new artifact mage head armor piece called "Orbullom" it should look like an astral orb (like
	/// mysterio helmet, ensure cool effect) and it has a 1% chance to fall from the sky in the place of a fallen star. ... It should give 8 armor +10% mage damage and
	/// makes so every fifth attack restores mana instead of consuming it. I will give its node chain later"): a globe of glass with a piece of another sky turning in it,
	/// a thin gold ring round its foot. Nothing of it hangs lower than the globe (0.83.0, user: "the pieces under the orb are cropping into chest piece area and does not
	/// look great with other robes or mage armors"), so whatever is worn under it shows whole.
	/// <para><see cref="OrbullomPlayer"/> counts the attacks; <see cref="OrbullomLayer"/> draws it, with the four little stars that go round it: each attack lights one,
	/// and with all four lit the next one gives its mana back. It completes any set a mage's or a classless helmet would (<see cref="ArtifactArmorSets"/>). How it comes
	/// into a world: <see cref="OrbullomStar"/>.</para>
	/// <para>Its node chain: <see cref="OrbullomChain"/> (0.94.0, the user's own since 0.95.0). While its skill lasts the sky in it is another one (<see cref="OrbForm"/>), on its wearer; the item stays what it is.</para>
	/// </summary>
	[AutoloadEquip(EquipType.Head)]
	public class Orbullom : CogpunkItem, IArtifactArmor
	{
		public const int Defense = 8, MagicDamage = 10, Every = 5;
		public const int Frames = 48, FrameTicks = 4;

		public ArmorClasses SetClass => ArmorClasses.Magic;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(MagicDamage);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
			ArmorIDs.Head.Sets.DrawHead[Item.headSlot] = false;        // there is no head in there
			Main.RegisterItemAnimation(Type, new DrawAnimationVertical(FrameTicks, Frames));
			ItemID.Sets.AnimatesAsSoul[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 28;
			Item.defense = Defense;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Magic) += MagicDamage / 100f;
			player.GetModPlayer<OrbullomPlayer>().Worn = true;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) => OrbullomChain.Tell(tooltips, Mod, Main.LocalPlayer);
	}

	/// <summary>
	/// Every fifth magic attack gives back the mana it would have cost. An attack is a payment of mana by a magic weapon (decompiled <c>Player.CheckMana</c>: one a use; a
	/// weapon that is held down pays again and again, and each of those counts). The fifth costs nothing (<see cref="ModifyManaCost"/>, so it can be made with no mana left)
	/// and vanilla then says it was paid, with 0 (<see cref="OnConsumeMana"/>): there the mana comes in. Counted on the wearer's own client, which owns their mana; the others
	/// hear of each gift, and of the count itself as it changes, a few times a second at most (<see cref="OrbullomPacket"/>), to show it (the count: 0.98.0; until then its stars never lit up on their screens).
	/// <para>By its research (<see cref="OrbullomChain"/>) an attack counts as the fifth, too, when a floating star was caught before it (<see cref="Wishes"/>: one attack each, between the others, whose count goes on after
	/// it) and as long as a <see cref="CosmicRevelation"/> lasts.</para>
	/// </summary>
	public sealed class OrbullomPlayer : ModPlayer
	{
		public const int FlashTicks = 34;

		public bool Worn;
		private bool measuring;

		/// <summary>Attacks paid for since the last gift (0 to 4).</summary>
		public int Lit { get; private set; }

		/// <summary>Owner: floating stars caught: so many of the next attacks count as the fifth.</summary>
		public int Wishes { get; private set; }

		/// <summary>Owner: so many of the next volleys are one big star (<see cref="OrbSun"/>).</summary>
		public int Suns { get; internal set; }

		private int revealed;                                      // owner: how long the revelation under way lasts in all
		private bool fifth;                                        // owner: the attack under way, until the next one is paid for, is a fifth one
		private (byte lit, byte wishes, byte suns) told;           // owner: what the others last heard, and how long until they may hear again
		private int tellIn;
		private const int TellTicks = 8;

		/// <summary>Every side: after the skill every attack counts as the fifth for a while.</summary>
		public bool Revealing => Player.HasBuff(ModContent.BuffType<CosmicRevelation>());

		/// <summary>Every side: what the skill has made of the sky, as long as it lasts.</summary>
		public OrbForm Form { get; private set; }

		/// <summary>Ticks left of the light of a gift.</summary>
		public int Flash { get; private set; }

		public override void ResetEffects() => Worn = false;

		public override void UpdateDead() => Forget();

		private void Forget() {
			Lit = Wishes = Suns = Flash = 0;
			fifth = false;
			Form = OrbForm.Sky;
		}

		private bool Gift => Worn && (Lit >= Orbullom.Every - 1 || Wishes > 0 || Revealing);

		internal static bool Counts(Item item) => item != null && item.mana > 0 && item.CountsAsClass(DamageClass.Magic);

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (OrbullomSkill.Key?.JustPressed == true) {
				OrbullomSkill.TryUse(Player, this);
			}
		}

		public override void ModifyManaCost(Item item, ref float reduce, ref float mult) {
			if (!measuring && Player.whoAmI == Main.myPlayer && Gift && Counts(item)) {
				mult = 0f;
			}
		}

		public override void OnConsumeMana(Item item, int manaConsumed) {
			if (!Worn || Player.whoAmI != Main.myPlayer || !Counts(item)) {
				return;
			}
			fifth = false;
			measuring = true;
			int cost = Player.GetModPlayer<SteamPlayer>().ManaCostWithoutSteam(item);
			measuring = false;
			if (cost <= 0) {
				return;                                               // it is free anyway (the Meteor set's Space Gun)
			}
			if (!Gift) {
				Lit++;
				return;
			}
			fifth = true;
			if (!Revealing) {
				if (Lit >= Orbullom.Every - 1) {
					Lit = 0;
				}
				else {
					Wishes--;
				}
			}
			Player.statMana = Math.Min(Player.statManaMax2, Player.statMana + cost);
			Player.ManaEffect(cost);
			OrbullomChain.Gift(Player, item, this);
			Shine();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				Tell(shine: true);
			}
		}

		private (byte, byte, byte) Count => ((byte)Lit, (byte)Wishes, (byte)Suns);

		private void Tell(bool shine) {
			told = Count;
			tellIn = TellTicks;
			ModContent.GetInstance<OrbullomPacket>().Send(Player.whoAmI, told, shine);
		}

		/// <summary>Every side but the wearer's own: their count, for its stars.</summary>
		internal void Hear((byte lit, byte wishes, byte suns) count, bool shine) {
			(Lit, Wishes, Suns) = (Math.Min((int)count.lit, Orbullom.Every - 1), Math.Min((int)count.wishes, OrbullomChain.MostWishes), Math.Min((int)count.suns, OrbullomChain.MostSuns));
			told = Count;
			if (shine) {
				Shine();
			}
		}

		// --- Constellation: the fifth attack does more, and so does whatever hits where stars have ---

		/// <summary>The owner's client: what a fifth attack shoots. A weapon that is held down shoots once and pays on: its hits are asked as they land (<see cref="ModifyHitNPCWithProj"/>).</summary>
		public override void ModifyShootStats(Item item, ref Vector2 position, ref Vector2 velocity, ref int type, ref int damage, ref float knockback) {
			if (fifth && Worn && !item.channel && Counts(item)) {
				damage = (int)MathF.Round(damage * (1f + OrbullomChain.FifthOf(Player) / 100f));
			}
		}

		public override void ModifyHitNPCWithProj(Projectile proj, NPC target, ref NPC.HitModifiers modifiers) {
			if (!Weapon(proj)) {
				return;
			}
			if (fifth && Worn && Player.HeldItem.channel && Counts(Player.HeldItem) && proj.CountsAsClass(DamageClass.Magic)) {
				modifiers.SourceDamage *= 1f + OrbullomChain.FifthOf(Player) / 100f;
			}
			Heed(target, ref modifiers);
		}

		public override void ModifyHitNPCWithItem(Item item, NPC target, ref NPC.HitModifiers modifiers) => Heed(target, ref modifiers);

		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Weapon(proj)) {
				OrbFoe.Spend(target);
			}
		}

		public override void OnHitNPCWithItem(Item item, NPC target, NPC.HitInfo hit, int damageDone) => OrbFoe.Spend(target);

		/// <summary>A shot of the player's own weapon: not what the orb calls, and nobody who fights by themself.</summary>
		private static bool Weapon(Projectile proj) => proj.ModProjectile is not OrbCall && !proj.minion && !proj.sentry && !ProjectileID.Sets.MinionShot[proj.type] && !ProjectileID.Sets.SentryShot[proj.type];

		private static void Heed(NPC target, ref NPC.HitModifiers modifiers) {
			int marks = OrbFoe.Of(target);
			if (marks > 0) {
				modifiers.TargetDamageMultiplier *= 1f + marks * OrbullomChain.MarkPercent / 100f;
			}
		}

		/// <summary>Owner: a star has struck <paramref name="npc"/>: it leaves <paramref name="marks"/> (Constellation), and in <paramref name="chance"/> of 100 a star that floats (Wishing Star).</summary>
		internal void StarStruck(Projectile star, NPC npc, int marks, int chance) {
			if (OrbullomChain.Has(Player, OrbullomChain.MarkNode)) {
				OrbFoe.Mark(npc, marks);
			}
			if (Main.rand.Next(100) < chance && OrbullomChain.Has(Player, OrbullomChain.WishNode)) {
				OrbWish.Drop(Player, star.GetSource_FromThis(), npc.Center);
			}
		}

		/// <summary>Owner: a floating star was caught. One more fifth attack, or, in a revelation, three seconds more of it, as long as it can grow; and in a revelation of the second sun's the next volley is one big star, too
		/// (0.96.0, user: "collecting stars while the cosmic revelation effect lasts makes so the next voley is also a second sun star").</summary>
		internal void Wished() {
			int at = Player.FindBuffIndex(ModContent.BuffType<CosmicRevelation>());
			if (at >= 0 && OrbullomChain.Fork(Player) == OrbForm.Radiant) {
				Suns = Math.Min(OrbullomChain.MostSuns, Suns + 1);
			}
			if (at >= 0 && revealed + OrbullomChain.RevealMore <= OrbullomChain.RevealMost) {
				revealed += OrbullomChain.RevealMore;
				Player.buffTime[at] += OrbullomChain.RevealMore;
			}
			else {
				Wishes = Math.Min(OrbullomChain.MostWishes, Wishes + 1);
			}
		}

		/// <summary>Owner: the skill was used, with the last node: from now on every attack counts as the fifth.</summary>
		internal void Reveal() {
			revealed = OrbullomChain.RevealTicks;
			Player.AddBuff(ModContent.BuffType<CosmicRevelation>(), revealed);
		}

		/// <summary>Every side that sees it: the globe flares and its stars fall into it.</summary>
		internal void Shine() {
			Flash = FlashTicks;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = 0.25f, Volume = 0.8f, MaxInstances = 3 }, Player.Center);
			for (int k = 0; k < 12 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 way = (MathHelper.TwoPi * k / 12f).ToRotationVector2();
				if (SafeSpawn.TryNewDust(Globe + way * 34f, 0, 0, OrbullomChain.DustOf(Form), out Dust d)) {
					d.velocity = way * -2.6f + Player.velocity;
					d.noGravity = true;
					d.scale = 1.1f;
				}
			}
		}

		/// <summary>The middle of the globe on their shoulders (world).</summary>
		public Vector2 Globe => Player.MountedCenter + new Vector2(0f, -19f * Player.gravDir);

		public override void PostUpdate() {
			if (Flash > 0) {
				Flash--;
			}
			if (!Worn) {
				Lit = Wishes = Suns = 0;
				fifth = false;
			}
			tellIn = Math.Max(0, tellIn - 1);
			if (Main.netMode == NetmodeID.MultiplayerClient && Player.whoAmI == Main.myPlayer && tellIn == 0 && told != Count) {
				Tell(shine: false);
			}
			if (Suns > 0 && Player.whoAmI == Main.myPlayer) {
				Player.AddBuff(ModContent.BuffType<SecondSunRisen>(), 2);        // the others see by it that it is up
			}
			OrbForm was = Form;
			Form = !Worn ? OrbForm.Sky : Player.ownedProjectileCounts[ModContent.ProjectileType<OrbHole>()] > 0 ? OrbForm.Hollow : Player.HasBuff(ModContent.BuffType<SecondSunRisen>()) ? OrbForm.Radiant
				: Revealing ? OrbullomChain.Fork(Player) : OrbForm.Sky;
			if (was != Form) {
				Flash = Math.Max(Flash, FlashTicks);                             // the sky turns in a flash, there and back
			}
			if (Main.dedServ || Player.head != OrbullomLayer.Slot || OrbullomLayer.Slot <= 0) {
				return;
			}
			float k = 0.7f + 0.3f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.7f) + 1.2f * Flash / FlashTicks;
			OrbForm form = Form;
			Lighting.AddLight(Globe, OrbullomChain.LightOf(form) * (0.46f * k));
			if (Main.rand.NextBool(Revealing ? 4 : 18) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Globe - new Vector2(12f), 24, 24, OrbullomChain.DustOf(form), out Dust d)) {
				d.velocity = new Vector2(0f, -0.4f);
				d.noGravity = true;
				d.scale = Main.rand.NextFloat(0.5f, 0.8f);
			}
		}
	}

	/// <summary>
	/// The globe on a player's shoulders (<c>Orbullom.png</c>, <see cref="Orbullom.Frames"/> pictures of one turn): placed, turned and dyed as vanilla does with a head
	/// (decompiled <c>PlayerDrawLayers.DrawPlayer_21_Head</c>), up with it as it bobs; its glow and its four stars round it, the far ones behind it.
	/// </summary>
	public sealed class OrbullomLayer : PlayerDrawLayer
	{
		/// <summary>Where the picture starts in a player's 40 x 56 frame (px).</summary>
		public const int FrameX = 4, PictureHeight = 28;
		private const int Mote = 10;

		internal static int Slot { get; private set; } = -1;

		public override void Unload() => Slot = -1;

		public override bool IsHeadLayer => true;

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.Head);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (Slot < 0) {
				Slot = EquipLoader.GetEquipSlot(Mod, nameof(Orbullom), EquipType.Head);
			}
			return Slot > 0 && drawInfo.drawPlayer.head == Slot;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			int type = ModContent.ItemType<Orbullom>();
			Main.instance.LoadItem(type);
			OrbForm form = player.GetModPlayer<OrbullomPlayer>().Form;
			Texture2D texture = OrbullomArt.Globe(form) ?? TextureAssets.Item[type].Value;
			int frame = player.bodyFrame.Height > 0 ? player.bodyFrame.Y / player.bodyFrame.Height : 0;
			float bob = frame >= 0 && frame < Main.OffsetsPlayerHeadgear.Length ? Main.OffsetsPlayerHeadgear[frame].Y - 2f : 0f;      // 0, or -2 on a step
			Vector2 at = new Vector2((int)(drawInfo.Position.X - Main.screenPosition.X - player.bodyFrame.Width / 2 + player.width / 2),
				(int)(drawInfo.Position.Y - Main.screenPosition.Y + player.height - player.bodyFrame.Height + 4f))
				+ player.headPosition + drawInfo.headVect + new Vector2(0f, bob * player.gravDir);
			bool down = (drawInfo.playerEffect & SpriteEffects.FlipVertically) != 0;
			Vector2 origin = new(drawInfo.headVect.X - FrameX, drawInfo.headVect.Y - (down ? player.bodyFrame.Height - PictureHeight : 0f));
			float time = Main.GlobalTimeWrappedHourly;
			int high = texture.Height / Orbullom.Frames;
			Rectangle source = new(0, (int)(time * 60f / Orbullom.FrameTicks) % Orbullom.Frames * high, texture.Width, high - 2);
			OrbullomPlayer orb = player.GetModPlayer<OrbullomPlayer>();
			bool whole = drawInfo.shadow == 0f && !drawInfo.headOnlyRender && !player.isDisplayDollOrInanimate;
			float flash = whole ? orb.Flash / (float)OrbullomPlayer.FlashTicks : 0f;
			if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				flash *= 0.4f;
			}
			Vector2 middle = at + (new Vector2(player.bodyFrame.Width * 0.5f, down ? player.bodyFrame.Height - 14f : 14f) - drawInfo.headVect).RotatedBy(player.headRotation);
			if (whole) {
				if (drawInfo.cHead == 0) {                                // its light on the air
					float beat = 0.85f + 0.15f * MathF.Sin(time * 1.7f), more = orb.Revealing ? 0.35f : 0f;
					Glow(ref drawInfo, middle, OrbullomChain.GlowOf(form) * (0.42f * beat + 0.55f * flash + more), 62f + 54f * flash + 30f * more);
					Glow(ref drawInfo, middle, OrbullomChain.HemOf(form) * (0.24f * beat + 0.5f * more), 96f);
				}
				Stars(ref drawInfo, middle, orb, form, time, flash, front: false);
			}
			drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, Color.Lerp(drawInfo.colorArmorHead, Color.White * (drawInfo.colorArmorHead.A / 255f), 0.75f), player.headRotation, origin, 1f, drawInfo.playerEffect) {
				shader = drawInfo.cHead,
			});
			if (!whole) {
				return;
			}
			if (flash > 0f) {
				drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, OrbullomChain.PaleOf(form) * flash, player.headRotation, origin, 1f, drawInfo.playerEffect));
			}
			Stars(ref drawInfo, middle, orb, form, time, flash, front: true);
		}

		private static void Glow(ref PlayerDrawSet drawInfo, Vector2 at, Color colour, float size) {
			if (OrbullomArt.Halo is Texture2D halo) {
				drawInfo.DrawDataCache.Add(new DrawData(halo, at, null, colour, 0f, halo.Size() * 0.5f, size / halo.Width, SpriteEffects.None));
			}
		}

		/// <summary>Four stars on a leaning ring round it, lit one by one as the attacks are counted; at a gift they fall into the globe and come out again. One of them is gold for each floating star that was caught, or, while
		/// a second sun is up, for each volley it will still take.</summary>
		private static void Stars(ref PlayerDrawSet drawInfo, Vector2 middle, OrbullomPlayer orb, OrbForm form, float time, float flash, bool front) {
			if (!orb.Worn || OrbullomArt.Motes is not Texture2D motes) {
				return;
			}
			float wide = 25f * (1f - MathF.Sin(MathHelper.Clamp(flash, 0f, 1f) * MathHelper.Pi) * 0.75f);
			for (int k = 0; k < Orbullom.Every - 1; k++) {
				float a = time * 1.35f + k * MathHelper.PiOver2;
				if (MathF.Sin(a) > 0f != front) {
					continue;
				}
				Vector2 off = new Vector2(MathF.Cos(a) * wide, MathF.Sin(a) * wide * 0.30f).RotatedBy(-0.30f * drawInfo.drawPlayer.direction);
				bool gold = k < (orb.Suns > 0 ? orb.Suns : orb.Wishes), lit = gold || k < orb.Lit || flash > 0f || orb.Revealing;
				Vector2 at = new(MathF.Round((middle.X + off.X) * 0.5f) * 2f, MathF.Round((middle.Y + off.Y) * 0.5f) * 2f);
				if (lit) {
					Glow(ref drawInfo, at, (gold ? new Color(230, 190, 90, 0) : OrbullomChain.PaleOf(form)) * 0.55f, 26f);
				}
				drawInfo.DrawDataCache.Add(new DrawData(motes, at, new Rectangle((gold ? 2 : lit ? 1 : 0) * (Mote + 2), (int)form * (Mote + 2), Mote, Mote), Color.White * (lit ? 1f : 0.8f), 0f, new Vector2(Mote * 0.5f), 1f, SpriteEffects.None));
			}
		}
	}

	/// <summary>Owner's client -> server -> the others: a gift, for its light (one byte).</summary>
	public sealed class OrbullomPacket : CogpunkPacket
	{
		public void Send(int player, (byte lit, byte wishes, byte suns) count, bool shine, int toClient = -1, int ignoreClient = -1) {
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write(count.lit);
			packet.Write(count.wishes);
			packet.Write(count.suns);
			packet.Write(shine);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			(byte, byte, byte) count = (reader.ReadByte(), reader.ReadByte(), reader.ReadByte());
			bool shine = reader.ReadBoolean();
			if (!PlayerStateSync.TryAccept(player, sender, out Player p)) {
				return;
			}
			p.GetModPlayer<OrbullomPlayer>().Hear(count, shine);
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, count, shine, -1, sender);
			}
		}
	}
}

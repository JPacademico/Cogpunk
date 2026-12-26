using System;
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
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// The Orbullom, a mage's artifact worn as a head (0.80.0, user: "add a new artifact mage head armor piece called "Orbullom" it should look like an astral orb (like
	/// mysterio helmet, ensure cool effect) and it has a 1% chance to fall from the sky in the place of a fallen star. ... It should give 8 armor +10% mage damage and
	/// makes so every fifth attack restores mana instead of consuming it. I will give its node chain later"): a globe of glass with a piece of another sky turning in it.
	/// <para><see cref="OrbullomPlayer"/> counts the attacks; <see cref="OrbullomLayer"/> draws it, with the four little stars that go round it: each attack lights one,
	/// and with all four lit the next one gives its mana back. It completes any set a mage's or a classless helmet would (<see cref="ArtifactArmorSets"/>). How it comes
	/// into a world: <see cref="OrbullomStar"/>.</para>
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
			Item.width = 28;
			Item.height = 36;
			Item.defense = Defense;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override void UpdateEquip(Player player) {
			player.GetDamage(DamageClass.Magic) += MagicDamage / 100f;
			player.GetModPlayer<OrbullomPlayer>().Worn = true;
		}
	}

	/// <summary>
	/// Every fifth magic attack gives back the mana it would have cost. An attack is a payment of mana by a magic weapon (decompiled <c>Player.CheckMana</c>: one a use; a
	/// weapon that is held down pays again and again, and each of those counts). The fifth costs nothing (<see cref="ModifyManaCost"/>, so it can be made with no mana left)
	/// and vanilla then says it was paid, with 0 (<see cref="OnConsumeMana"/>): there the mana comes in. Counted on the wearer's own client, which owns their mana; the others
	/// hear of each gift (<see cref="OrbullomPacket"/>) to show it.
	/// </summary>
	public sealed class OrbullomPlayer : ModPlayer
	{
		public const int FlashTicks = 34;

		public bool Worn;
		private bool measuring;

		/// <summary>Attacks paid for since the last gift (0 to 4).</summary>
		public int Lit { get; private set; }

		/// <summary>Ticks left of the light of a gift.</summary>
		public int Flash { get; private set; }

		public override void ResetEffects() => Worn = false;

		public override void UpdateDead() {
			Lit = 0;
			Flash = 0;
		}

		private bool Gift => Worn && Lit >= Orbullom.Every - 1;

		private static bool Counts(Item item) => item != null && item.mana > 0 && item.CountsAsClass(DamageClass.Magic);

		public override void ModifyManaCost(Item item, ref float reduce, ref float mult) {
			if (!measuring && Player.whoAmI == Main.myPlayer && Gift && Counts(item)) {
				mult = 0f;
			}
		}

		public override void OnConsumeMana(Item item, int manaConsumed) {
			if (!Worn || Player.whoAmI != Main.myPlayer || !Counts(item)) {
				return;
			}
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
			Lit = 0;
			Player.statMana = Math.Min(Player.statManaMax2, Player.statMana + cost);
			Player.ManaEffect(cost);
			Shine();
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<OrbullomPacket>().Send(Player.whoAmI);
			}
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
				if (SafeSpawn.TryNewDust(Globe + way * 34f, 0, 0, DustID.GemEmerald, out Dust d)) {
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
				Lit = 0;
			}
			if (Main.dedServ || Player.head != OrbullomLayer.Slot || OrbullomLayer.Slot <= 0) {
				return;
			}
			float k = 0.7f + 0.3f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.7f) + 1.2f * Flash / FlashTicks;
			Lighting.AddLight(Globe, 0.10f * k, 0.42f * k, 0.30f * k);
			if (Main.rand.NextBool(18) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Globe - new Vector2(12f), 24, 24, DustID.GemEmerald, out Dust d)) {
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
		public const int FrameX = 6, PictureHeight = 36;
		private const int Mote = 10;

		private static Asset<Texture2D> motes, halo;

		internal static int Slot { get; private set; } = -1;

		public override void Load() {
			motes = DepthLayers.RequestOptional("Cogpunk/Content/Artifacts/Orbullom/OrbullomMote");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			motes = halo = null;
			Slot = -1;
		}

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
			Texture2D texture = TextureAssets.Item[type].Value;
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
				if (halo?.IsLoaded == true && drawInfo.cHead == 0) {     // its light on the air
					float beat = 0.85f + 0.15f * MathF.Sin(time * 1.7f);
					Glow(ref drawInfo, middle, new Color(30, 170, 120, 0) * (0.42f * beat + 0.55f * flash), 62f + 54f * flash);
					Glow(ref drawInfo, middle, new Color(90, 40, 170, 0) * (0.24f * beat), 96f);
				}
				Stars(ref drawInfo, middle, orb, time, flash, front: false);
			}
			drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, Color.Lerp(drawInfo.colorArmorHead, Color.White * (drawInfo.colorArmorHead.A / 255f), 0.75f), player.headRotation, origin, 1f, drawInfo.playerEffect) {
				shader = drawInfo.cHead,
			});
			if (!whole) {
				return;
			}
			if (flash > 0f) {
				drawInfo.DrawDataCache.Add(new DrawData(texture, at, source, new Color(150, 255, 210, 0) * flash, player.headRotation, origin, 1f, drawInfo.playerEffect));
			}
			Stars(ref drawInfo, middle, orb, time, flash, front: true);
		}

		private static void Glow(ref PlayerDrawSet drawInfo, Vector2 at, Color colour, float size) {
			drawInfo.DrawDataCache.Add(new DrawData(halo.Value, at, null, colour, 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None));
		}

		/// <summary>Four stars on a leaning ring round it, lit one by one as the attacks are counted; at a gift they fall into the globe and come out again.</summary>
		private static void Stars(ref PlayerDrawSet drawInfo, Vector2 middle, OrbullomPlayer orb, float time, float flash, bool front) {
			if (!orb.Worn || motes?.IsLoaded != true) {
				return;
			}
			float wide = 25f * (1f - MathF.Sin(MathHelper.Clamp(flash, 0f, 1f) * MathHelper.Pi) * 0.75f);
			for (int k = 0; k < Orbullom.Every - 1; k++) {
				float a = time * 1.35f + k * MathHelper.PiOver2;
				if (MathF.Sin(a) > 0f != front) {
					continue;
				}
				Vector2 off = new Vector2(MathF.Cos(a) * wide, MathF.Sin(a) * wide * 0.30f).RotatedBy(-0.30f * drawInfo.drawPlayer.direction);
				bool lit = k < orb.Lit || flash > 0f;
				Vector2 at = new(MathF.Round((middle.X + off.X) * 0.5f) * 2f, MathF.Round((middle.Y + off.Y) * 0.5f) * 2f);
				if (lit && halo?.IsLoaded == true) {
					Glow(ref drawInfo, at, new Color(90, 230, 180, 0) * 0.55f, 26f);
				}
				drawInfo.DrawDataCache.Add(new DrawData(motes.Value, at, new Rectangle(lit ? Mote + 2 : 0, 0, Mote, Mote), Color.White * (lit ? 1f : 0.8f), 0f, new Vector2(Mote * 0.5f), 1f, SpriteEffects.None));
			}
		}
	}

	/// <summary>Owner's client -> server -> the others: a gift, for its light (one byte).</summary>
	public sealed class OrbullomPacket : CogpunkPacket
	{
		public void Send(int player, int toClient = -1, int ignoreClient = -1) {
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			if (!PlayerStateSync.TryAccept(player, sender, out Player p)) {
				return;
			}
			p.GetModPlayer<OrbullomPlayer>().Shine();
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, -1, sender);
			}
		}
	}
}

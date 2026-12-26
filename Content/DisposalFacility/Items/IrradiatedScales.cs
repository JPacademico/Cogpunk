using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.DisposalFacility.Sludge;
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
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Items
{
	/// <summary>
	/// The Irradiated Scales, the Salamancer's own, an artifact (0.78.0, user: "salamancer drop should be a new artifact accessory called "Irradiated Scales" that gives
	/// her back scales (way smaller to accomodate for player model, ensure cool look) that slowly light up while in combat and when fully activated gives the player
	/// +10% damage, crit, movespeed and damage resistance for 15 seconds. it should take 10 seconds to fully light up and after the buff ends it should take 2 seconds
	/// before starting to charge again. i will give its artifact node chain on the future"). Falls the first time she dies in a world (<see cref="Boss.Salamancer"/>).
	/// <para><see cref="IrradiatedScalesPlayer"/> counts; <see cref="IrradiatedScalesBuff"/> is what it gives; <see cref="IrradiatedScalesLayer"/> draws them.</para>
	/// </summary>
	[AutoloadEquip(EquipType.Back)]
	public class IrradiatedScales : CogpunkItem
	{
		// user, 2026-12-26
		public const int Bonus = 10;                                // % damage, critical strike chance, movement speed and damage resistance
		public const int LightTicks = 10 * 60, PowerTicks = 15 * 60, RestTicks = 2 * 60;
		/// <summary>In combat: a hit dealt or taken this lately (my call: long enough to outlast a boss's jump or dive).</summary>
		public const int CombatTicks = 5 * 60;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(LightTicks / 60, Bonus, PowerTicks / 60, RestTicks / 60);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 38;
			Item.height = 36;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 12);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override void UpdateAccessory(Player player, bool hideVisual) => player.GetModPlayer<IrradiatedScalesPlayer>().Worn = true;
	}

	/// <summary>All five of them burn.</summary>
	public class IrradiatedScalesBuff : CogpunkBuff
	{
		public override LocalizedText Description => base.Description.WithFormatArgs(IrradiatedScales.Bonus);

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			const float Share = IrradiatedScales.Bonus / 100f;
			player.GetDamage(DamageClass.Generic) += Share;
			player.GetCritChance(DamageClass.Generic) += IrradiatedScales.Bonus;
			player.moveSpeed += Share;
			player.endurance += Share;
		}
	}

	/// <summary>
	/// The scales on one player: they light one after another while the player fights, burn for as long as the buff lasts, and are cold for a moment before they start
	/// again. Out of combat they go out as slowly as they lit.
	/// <para>Every side counts the same way (<see cref="Charge"/>); only the owner knows of the fight (their client works out the hits they deal and take) and tells the
	/// others when it starts and stops, with the charge at that moment (<see cref="IrradiatedScalesPacket"/>). The owner gives the buff, whose list vanilla sends to
	/// everyone; whoever sees it end counts the rest.</para>
	/// </summary>
	public sealed class IrradiatedScalesPlayer : ModPlayer
	{
		/// <summary>How many there are, and where each stands (px from the top left of a player's 40 x 56 frame, facing right), from the hips to the nape.</summary>
		public const int Scales = 5;
		internal static readonly Vector2[] At = { new(10f, 44f), new(8f, 38f), new(6f, 29f), new(6f, 18f), new(9f, 9f) };
		private const int FlashTicks = 18, GutterTicks = 90;

		internal bool Worn;                                        // this tick (reset with everything else)
		private bool fighting, burning;
		private int combat, rest, clock, flash;
		private float charge;                                      // 0 to 1

		/// <summary>0 to 1: how far they have come (1 while they burn).</summary>
		public float Charge => burning ? 1f : charge;
		public bool Burning => burning;
		/// <summary>1 as they catch, fading over a third of a second.</summary>
		public float Flash => flash / (float)FlashTicks;
		/// <summary>Ticks since they caught.</summary>
		internal int Clock => clock;

		/// <summary>How bright scale <paramref name="k"/> is now, 0 to 1; near the end of the buff they gutter.</summary>
		public float Lit(int k) {
			if (!burning) {
				return MathHelper.Clamp(charge * Scales - k, 0f, 1f);
			}
			int left = IrradiatedScales.PowerTicks - clock;
			if (left > GutterTicks || CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				return 1f;
			}
			float gone = 1f - Math.Max(0, left) / (float)GutterTicks;
			return MathHelper.Clamp(1f - gone * 0.75f + 0.25f * MathF.Sin(clock * 0.55f + k * 1.9f), 0f, 1f);
		}

		public override void ResetEffects() => Worn = false;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (target != null && !target.friendly && !target.CountsAsACritter && !target.SpawnedFromStatue && (target.lifeMax > 5 || target.immortal)) {
				Fight();                                            // a target dummy too: how else to try them on
			}
		}

		public override void OnHurt(Player.HurtInfo info) {
			PlayerDeathReason source = info.DamageSource;
			if (source != null && (source.SourceNPCIndex >= 0 || source.SourceProjectileLocalIndex >= 0 || source.SourcePlayerIndex >= 0)) {
				Fight();
			}
		}

		private void Fight() {
			if (Player.whoAmI == Main.myPlayer) {                     // never on a server: it is nobody's (255)
				combat = IrradiatedScales.CombatTicks;
			}
		}

		public override void UpdateDead() => GoCold();

		private void GoCold() {
			charge = 0f;
			fighting = burning = false;
			combat = rest = clock = flash = 0;
		}

		public override void PostUpdateEquips() {
			int buff = ModContent.BuffType<IrradiatedScalesBuff>();
			bool mine = Player.whoAmI == Main.myPlayer;
			if (!Worn) {
				if (charge > 0f || burning || rest > 0) {
					GoCold();
				}
				if (mine) {
					fighting = false;
					combat = Math.Max(0, combat - 1);
					if (Player.HasBuff(buff)) {
						Player.ClearBuff(buff);                      // taken off: gone with them
					}
				}
				return;
			}
			if (mine) {
				combat = Math.Max(0, combat - 1);
				fighting = combat > 0;
			}
			flash = Math.Max(0, flash - 1);
			bool was = burning;
			burning = Player.HasBuff(buff);
			if (burning) {
				clock = was ? clock + 1 : 0;
				charge = 1f;
				if (!was) {
					Catch();
				}
				return;
			}
			if (was) {
				charge = 0f;
				rest = IrradiatedScales.RestTicks;
				GoOut();
				return;
			}
			if (rest > 0) {
				rest--;
				return;
			}
			int before = (int)(charge * Scales + 0.0001f);
			charge = MathHelper.Clamp(charge + (fighting ? 1f : -1f) / IrradiatedScales.LightTicks, 0f, 1f);
			int now = (int)(charge * Scales + 0.0001f);
			if (now > before) {
				OneMore(now);
			}
			if (mine && charge >= 1f) {
				Player.AddBuff(buff, IrradiatedScales.PowerTicks);
			}
		}

		// --- seen and heard (clients) ---

		/// <summary>The middle of scale <paramref name="k"/> in the world.</summary>
		private Vector2 Place(int k) {
			Vector2 at = At[k] - new Vector2(20f, 56f);
			return Player.gravDir < 0f ? Player.Top + new Vector2(at.X * Player.direction, -at.Y) : Player.Bottom + new Vector2(at.X * Player.direction, at.Y);
		}

		private void OneMore(int count) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.35f + 0.18f * count, Volume = 0.28f, MaxInstances = 2 }, Player.Center);
			Specks(count - 1, 4, 1.6f);
		}

		private void Catch() {
			flash = FlashTicks;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.DD2_EtherianPortalSpawnEnemy with { Pitch = 0.35f, Volume = 0.55f }, Player.Center);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.1f, Volume = 0.6f }, Player.Center);
			for (int k = 0; k < Scales; k++) {
				Specks(k, 6, 3.6f);
			}
		}

		private void GoOut() {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.LiquidsWaterLava with { Pitch = 0.4f, Volume = 0.4f }, Player.Center);
			for (int k = 0; k < Scales; k++) {
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Place(k) - new Vector2(4f), 8, 8, DustID.Smoke, out Dust d)) {
					d.velocity = new Vector2(-Player.direction * 0.4f, -Main.rand.NextFloat(0.5f, 1.4f));
					d.scale = 1.1f;
					d.noGravity = true;
				}
			}
		}

		private void Specks(int k, int count, float speed) {
			if (k < 0 || k >= Scales) {
				return;
			}
			Vector2 at = Place(k);
			for (int n = 0; n < count && CogpunkClientConfig.RollEffect(); n++) {
				SludgeSystem.Mote(at + Main.rand.NextVector2Circular(3f, 3f), new Vector2(-Player.direction * Main.rand.NextFloat(0.2f, 1f), 0f) * speed + Main.rand.NextVector2Circular(speed, speed) * 0.6f);
			}
		}

		public override void PostUpdate() {
			if (Main.dedServ || !Worn || Charge <= 0f) {
				return;
			}
			float k = Charge;
			Lighting.AddLight(Player.Center - new Vector2(Player.direction * 10f, 0f), (burning ? 0.30f : 0.14f * k) + 0.4f * Flash, (burning ? 0.80f : 0.42f * k) + 0.6f * Flash, 0.08f * k);
			if (burning && Player.back == IrradiatedScalesLayer.Slot && Main.rand.NextBool(4) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(Place(Main.rand.Next(Scales)), new Vector2(Player.velocity.X * 0.15f - Player.direction * 0.3f, -Main.rand.NextFloat(0.4f, 1.5f)));
			}
		}

		// --- the others' copies ---

		public override void SyncPlayer(int toWho, int fromWho, bool newPlayer) =>
			ModContent.GetInstance<IrradiatedScalesPacket>().Send(Player.whoAmI, fighting, charge, toWho, fromWho);

		public override void CopyClientState(ModPlayer targetCopy) {
			((IrradiatedScalesPlayer)targetCopy).fighting = fighting;
		}

		public override void SendClientChanges(ModPlayer clientPlayer) {
			if (((IrradiatedScalesPlayer)clientPlayer).fighting != fighting) {
				SyncPlayer(-1, Main.myPlayer, false);
			}
		}

		internal void Hear(bool inFight, float at) {
			fighting = inFight;
			charge = MathHelper.Clamp(at, 0f, 1f);
		}
	}

	/// <summary>A player's scales: whether they fight, and how far they have come; client -> server (its own player only) -> the other clients.</summary>
	public sealed class IrradiatedScalesPacket : CogpunkPacket
	{
		public void Send(int player, bool fighting, float charge, int toClient = -1, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write(fighting);
			packet.Write((byte)(MathHelper.Clamp(charge, 0f, 1f) * 255f));
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			bool fighting = reader.ReadBoolean();
			float charge = reader.ReadByte() / 255f;
			if (!PlayerStateSync.TryAccept(player, sender, out Player p)) {
				return;
			}
			p.GetModPlayer<IrradiatedScalesPlayer>().Hear(fighting, charge);
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, fighting, charge, -1, sender);
			}
		}
	}

	/// <summary>
	/// The scales on a player's back (<c>IrradiatedScales_Worn.png</c>, facing right; art/artifacts/irradiated_scales): the cold ones in the light of the place, each lit one
	/// over them in its own. Drawn just after vanilla's back accessories, where vanilla would place one (decompiled <c>PlayerDrawLayers.DrawPlayer_10_BackAcc</c>), from a
	/// cell with room round a player's frame; dyed with the slot. The equip texture vanilla draws for the slot is empty.
	/// </summary>
	public sealed class IrradiatedScalesLayer : PlayerDrawLayer
	{
		/// <summary>The sheet's cells, their gap, and where a player's 40 x 56 frame starts in one (px).</summary>
		public const int CellW = 52, CellH = 64, Gap = 2, FrameX = 12, FrameY = 8;

		private static Asset<Texture2D> sheet, halo;

		internal static int Slot { get; private set; } = -1;

		public override void Load() {
			sheet = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Items/IrradiatedScales_Worn");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			sheet = halo = null;
			Slot = -1;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.BackAcc);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (Slot < 0) {
				Slot = EquipLoader.GetEquipSlot(Mod, nameof(IrradiatedScales), EquipType.Back);
			}
			return Slot > 0 && drawInfo.drawPlayer.back == Slot && !drawInfo.drawPlayer.dead;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			IrradiatedScalesPlayer scales = player.GetModPlayer<IrradiatedScalesPlayer>();
			int frame = player.bodyFrame.Height > 0 ? player.bodyFrame.Y / player.bodyFrame.Height : 0;
			bool step = frame is >= 7 and <= 9 or >= 14 and <= 16;                // the walk's bob, which vanilla's back textures carry in their frames
			int pose = scales.Burning || frame == 5 ? 2 : frame >= 6 && frame / 2 % 2 == 1 ? 1 : 0;
			bool left = (drawInfo.playerEffect & SpriteEffects.FlipHorizontally) != 0, down = (drawInfo.playerEffect & SpriteEffects.FlipVertically) != 0;
			Vector2 at = drawInfo.Position - Main.screenPosition + player.bodyPosition
				+ new Vector2(player.width / 2, player.height - player.bodyFrame.Height / 2) + new Vector2(0f, 4f);
			at = at.Floor() + new Vector2(0f, step ? -2f * player.gravDir : 0f);
			Vector2 origin = new(left ? CellW - FrameX - player.bodyFrame.Width + drawInfo.bodyVect.X : FrameX + drawInfo.bodyVect.X,
				down ? CellH - FrameY - player.bodyFrame.Height + drawInfo.bodyVect.Y : FrameY + drawInfo.bodyVect.Y);
			int top = pose * (CellH + Gap);
			drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, at, new Rectangle(0, top, CellW, CellH), drawInfo.colorArmorBody, player.bodyRotation, origin, 1f, drawInfo.playerEffect) {
				shader = drawInfo.cBack,
			});
			float seen = drawInfo.colorArmorBody.A / 255f;
			bool glows = halo?.IsLoaded == true && drawInfo.shadow == 0f && drawInfo.cBack == 0 && !player.isDisplayDollOrInanimate;
			for (int k = 0; k < IrradiatedScalesPlayer.Scales; k++) {
				float a = scales.Lit(k) * seen;
				if (a <= 0f) {
					continue;
				}
				if (glows) {                                          // its light on the air
					Vector2 off = IrradiatedScalesPlayer.At[k] - drawInfo.bodyVect;
					off = new Vector2(left ? -off.X : off.X, down ? -off.Y : off.Y).RotatedBy(player.bodyRotation);
					float size = (scales.Burning ? 46f : 34f) + 46f * scales.Flash;
					drawInfo.DrawDataCache.Add(new DrawData(halo.Value, at + off, null, new Color(80, 210, 10, 0) * (a * (scales.Burning ? 0.42f : 0.30f)), 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None));
				}
				drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, at, new Rectangle((k + 1) * (CellW + Gap), top, CellW, CellH), Color.White * a, player.bodyRotation, origin, 1f, drawInfo.playerEffect) {
					shader = drawInfo.cBack,
				});
			}
		}
	}
}

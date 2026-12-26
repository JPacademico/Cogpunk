using System;
using System.IO;
using Cogpunk.Content.Bosses.Bezorro;
using Cogpunk.Content.DisposalFacility.Sludge;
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
using Terraria.Chat;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using L = Cogpunk.Content.DisposalFacility.Generation.FacilityLayout;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// The Salamancer's world state and its hall: its kill (a world flag, saved by name, sent with the world data), the fight now (it reports itself every tick
	/// on every side), the great vessel behind the hall's lever, whole with it asleep inside or broken (<see cref="DrawVessel"/>), and the leaves that close
	/// the hatch while it is out.
	/// </summary>
	public sealed class SalamancerSystem : ModSystem
	{
		public const string DownedFlagName = "DownedSalamancer";
		public const int RegrowTicks = 12 * 60;                    // after a fight, until the next one is grown
		private const int VesselLeft = 70, VesselRight = 81, VesselTop = 80;     // on the facility's map
		private const int ShutTicks = 26;

		private static int downedFlag = -1;
		private static Sighting<Salamancer> sighting;
		private static uint brokenAt;
		private static bool intro, dying, everSeen;
		private static Asset<Texture2D> vessel, vesselGlow, broken, brokenGlow, shutter;
		private static int shut;

		public static bool Downed => WorldFlagSystem.Get(downedFlag);
		public static ref bool DownedFlag => ref WorldFlagSystem.Flag(downedFlag);

		public override void Load() {
			downedFlag = WorldFlagSystem.Register(DownedFlagName);
			const string tiles = "Cogpunk/Content/DisposalFacility/Tiles/ContainmentVessel";
			vessel = DepthLayers.RequestOptional(tiles);
			vesselGlow = DepthLayers.RequestOptional(tiles + "_Glow");
			broken = DepthLayers.RequestOptional(tiles + "_Broken");
			brokenGlow = DepthLayers.RequestOptional(tiles + "_Broken_Glow");
			shutter = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/Boss/HatchShutter");
		}

		public override void Unload() {
			downedFlag = -1;
			sighting.Forget();
			vessel = vesselGlow = broken = brokenGlow = shutter = null;
		}

		public override void ClearWorld() {
			sighting.Forget();
			everSeen = intro = dying = false;
			shut = 0;
			SalamancerSummon.Reset();
		}

		internal static void Track(int whoAmI, bool inIntro, bool isDying) {
			sighting.Note(Main.npc[whoAmI]);
			intro = inIntro;
			dying = isDying;
			if (!inIntro || Main.npc[whoAmI].ai[1] >= Salamancer.IntroBreak) {
				everSeen = true;
				brokenAt = Main.GameUpdateCount;
			}
		}

		/// <summary>The boss, while it lives (in a slow motion too: whoever she holds stays held, the hall stays shut).</summary>
		public static bool TryGetBoss(out Salamancer boss) => sighting.TryGet(out boss);

		/// <summary>It is out and not in its last throes.</summary>
		public static bool FightActive => TryGetBoss(out _) && !dying;

		public static bool IntroActive => TryGetBoss(out _) && intro;

		/// <summary>The vessel lies open: a fight is on, or was a moment ago.</summary>
		public static bool VesselBroken => everSeen && Main.GameUpdateCount - brokenAt < RegrowTicks;

		/// <summary>The vessel's box (tiles), its foot on the hall's floor.</summary>
		public static Rectangle Vessel => FacilitySystem.Box(VesselLeft, VesselTop, VesselRight, L.HallFloor - 1);

		/// <summary>One cell of the vessel over the hall's wall (<see cref="Walls.ContainmentWallTile"/>'s drawing: behind every block, thing and body).</summary>
		public static void DrawVessel(int i, int j, SpriteBatch spriteBatch) {
			Rectangle box = Vessel;
			bool open = VesselBroken;
			Asset<Texture2D> sheet = open ? broken : vessel, light = open ? brokenGlow : vesselGlow;
			if (!box.Contains(i, j) || sheet?.IsLoaded != true) {
				return;
			}
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange);
			Vector2 at = new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + zero;
			if (!open && TryGetBoss(out Salamancer boss)) {
				at.X += boss.Rattle;                                  // it is waking
			}
			Rectangle source = new((i - box.X) * 16, (j - box.Y) * 16, 16, 16);
			spriteBatch.Draw(sheet.Value, at, source, Lighting.GetColor(i, j), 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			if (light?.IsLoaded == true) {
				float k = open ? 0.8f : 0.72f + 0.10f * MathF.Sin(Main.GlobalTimeWrappedHourly * 1.1f);
				spriteBatch.Draw(light.Value, at, source, Color.White * k, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			}
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || !FacilitySystem.Exists) {
				return;
			}
			int before = shut;
			shut = Math.Clamp(shut + (FightActive ? 1 : -1), 0, ShutTicks);
			if (before != shut && (shut == ShutTicks || shut == ShutTicks - 1 && before == ShutTicks) && FacilitySystem.InHall(Main.LocalPlayer.Center, 20)) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.7f, Volume = 0.8f }, FacilitySystem.Hatch.Center.ToWorldCoordinates());
			}
			if (!FacilitySystem.InHall(Main.LocalPlayer.Center, 60)) {
				return;
			}
			Rectangle box = Vessel;
			if (!VesselBroken) {
				Lighting.AddLight(box.Center.ToWorldCoordinates(), 0.20f, 0.66f, 0.12f);
				if (Main.rand.NextBool(7)) {
					SludgeSystem.Mote(new Vector2(box.X * 16f + 40f + Main.rand.Next(112), box.Bottom * 16f - 60f - Main.rand.Next(60)), new Vector2(0f, -Main.rand.NextFloat(0.5f, 1.1f)));
				}
			}
		}

		/// <summary>The two leaves over the hatch, after the tiles.</summary>
		public override void PostDrawTiles() {
			if (Main.dedServ || shut <= 0 || !FacilitySystem.Exists || shutter?.IsLoaded != true) {
				return;
			}
			Rectangle hatch = FacilitySystem.Hatch;
			Vector2 low = new(hatch.X * 16f, hatch.Bottom * 16f - shutter.Height());
			if (!new Rectangle((int)Main.screenPosition.X - 300, (int)Main.screenPosition.Y - 300, Main.screenWidth + 600, Main.screenHeight + 600).Contains(low.ToPoint())) {
				return;
			}
			int wide = shutter.Width(), show = (int)(wide * (float)shut / ShutTicks) / 2 * 2;
			Color light = Color.Lerp(Lighting.GetColor(hatch.Center.X, hatch.Bottom - 1), Color.White, 0.3f);
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				sb.Draw(shutter.Value, low - Main.screenPosition, new Rectangle(wide - show, 0, show, shutter.Height()), light);
				sb.Draw(shutter.Value, low + new Vector2(hatch.Width * 16f - show, 0f) - Main.screenPosition, new Rectangle(wide - show, 0, show, shutter.Height()), light, 0f, Vector2.Zero, 1f, SpriteEffects.FlipHorizontally, 0f);
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>
	/// The lever: it lets the Salamancer out, whoever throws it, as often as they like. The client asks; the server checks (the asker alive and at the lever, Plantera
	/// dead, none out, the vessel grown again) and wakes it.
	/// </summary>
	public static class SalamancerSummon
	{
		public const float Reach = 12f * 16f;
		private static readonly Color AwokenColor = new(175, 75, 255);   // vanilla's "has awoken!" colour
		private static uint asked;

		internal static void Reset() => asked = 0;

		private static Vector2 Lever => FacilitySystem.Box(L.LeverX, L.LeverY - 2, L.LeverX + 3, L.LeverY).Center.ToWorldCoordinates();

		/// <summary>The local player pulled the lever.</summary>
		public static void Request(Player player) {
			if (!FacilitySystem.Exists || asked != 0 && Main.GameUpdateCount - asked < 40) {
				return;
			}
			asked = Main.GameUpdateCount;
			if (NPC.AnyNPCs(ModContent.NPCType<Salamancer>())) {
				return;
			}
			if (SalamancerSystem.VesselBroken) {
				CombatText.NewText(player.Hitbox, new Color(178, 240, 0), Language.GetTextValue("Mods.Cogpunk.DisposalFacility.VesselFilling"));
				return;
			}
			SoundEngine.PlaySound(SoundID.Mech, Lever);
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TryWake(player.whoAmI);
			}
			else {
				ModContent.GetInstance<SalamancerPacket>().Send();
			}
		}

		/// <summary>Server or singleplayer.</summary>
		internal static bool TryWake(int who) {
			if (Main.netMode == NetmodeID.MultiplayerClient || who < 0 || who >= Main.maxPlayers || !FacilitySystem.Exists || !FacilitySystem.Unlocked || SalamancerSystem.VesselBroken) {
				return false;
			}
			Player player = Main.player[who];
			int type = ModContent.NPCType<Salamancer>();
			if (!player.active || player.dead || NPC.AnyNPCs(type) || Vector2.DistanceSquared(player.Center, Lever) > Reach * Reach) {
				return false;
			}
			Rectangle vessel = SalamancerSystem.Vessel;
			if (!SafeSpawn.TryNewNPC(new EntitySource_TileInteraction(player, vessel.X, vessel.Bottom - 1), vessel.X * 16 + vessel.Width * 8, vessel.Bottom * 16, type, out NPC boss, target: who, critical: true)) {
				return false;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				Main.NewText(Language.GetTextValue("Announcement.HasAwoken", boss.TypeName), AwokenColor);
			}
			else {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey("Announcement.HasAwoken", boss.GetTypeNetName()), AwokenColor);
			}
			return true;
		}
	}

	/// <summary>Client -> server: the lever is thrown (no data: the server knows who sent it and where they stand).</summary>
	public sealed class SalamancerPacket : CogpunkPacket
	{
		public void Send() => Begin().Send();

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.Server) {
				SalamancerSummon.TryWake(sender);
			}
		}
	}

	/// <summary>
	/// Irradiated (user: "during the boss fight all players get an effect called "irradiated" that reduces speed and flight time by 20% and healing effects by 50%"):
	/// every player in the facility or near the Salamancer has it for as long as the fight lasts (<see cref="IrradiatedPlayer"/>).
	/// </summary>
	public class Irradiated : CogpunkBuff
	{
		public const float SpeedLost = 0.20f, FlightLost = 0.20f, HealingLost = 0.50f;
		public const float Range = 150f * 16f;

		public override string Texture => "Cogpunk/Content/DisposalFacility/Sludge/Irradiated";

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) => player.GetModPlayer<IrradiatedPlayer>().On = true;
	}

	public sealed class IrradiatedPlayer : ModPlayer
	{
		internal bool On;
		internal int Drunk;                                       // what a potion gave this tick, halved already (GetHealLife)
		private int lastLife = -1, owed;

		public override void ResetEffects() {
			On = false;
		}

		public override void UpdateDead() {
			lastLife = -1;
			Drunk = 0;
		}

		public override void PreUpdateBuffs() {
			if (Player.whoAmI == Main.myPlayer && SalamancerSystem.FightActive && SalamancerSystem.TryGetBoss(out Salamancer boss)
				&& (FacilitySystem.Contains(Player.Center) || Vector2.DistanceSquared(Player.Center, boss.NPC.Center) < Irradiated.Range * Irradiated.Range)) {
				Player.AddBuff(ModContent.BuffType<Irradiated>(), 20);
			}
		}

		public override void PostUpdateEquips() {
			if (On) {
				Player.wingTimeMax = (int)(Player.wingTimeMax * (1f - Irradiated.FlightLost));
				Player.rocketTimeMax = (int)(Player.rocketTimeMax * (1f - Irradiated.FlightLost));
				Player.wingTime = Math.Min(Player.wingTime, Player.wingTimeMax);
			}
		}

		public override void PostUpdateRunSpeeds() {
			if (On) {
				Player.maxRunSpeed *= 1f - Irradiated.SpeedLost;
				Player.accRunSpeed *= 1f - Irradiated.SpeedLost;
				Player.runAcceleration *= 1f - Irradiated.SpeedLost;
			}
		}

		public override void GetHealLife(Item item, bool quickHeal, ref int healValue) {
			if (On) {
				healValue = (int)Math.Ceiling(healValue * (1f - Irradiated.HealingLost));
			}
		}

		/// <summary>The player's own client: whatever else gave life since the last tick (life steal, hearts, regeneration, a heal from any mod) gave half; a potion
		/// was halved where it is drunk, so its text is true.</summary>
		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (On && lastLife >= 0 && !Player.dead) {
				int gained = Math.Max(0, Player.statLife - lastLife - Drunk);
				owed += gained;                                      // odd points are carried, so slow regeneration is halved too
				int back = (int)(owed * Irradiated.HealingLost);
				Player.statLife = Math.Max(1, Player.statLife - Math.Min(back, gained));
				owed -= back * 2;
			}
			else {
				owed = 0;
			}
			lastLife = Player.dead ? -1 : Player.statLife;
			Drunk = 0;
		}
	}

	/// <summary>Potions drunk while irradiated: what they gave isn't halved a second time.</summary>
	public sealed class IrradiatedPotions : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => lateInstantiation && entity.healLife > 0;

		public override void OnConsumeItem(Item item, Player player) {
			IrradiatedPlayer p = player.GetModPlayer<IrradiatedPlayer>();
			if (p.On) {
				p.Drunk += player.GetHealLife(item);
			}
		}
	}

	/// <summary>
	/// Holds whoever is in the containment hall while the Salamancer is out, as the ruins' arena does for Bezorro: up through the hatch its leaves throw them back
	/// down, and any other way out (a mirror, a potion, a rod: refused, <see cref="HallWaysOut"/>) pulls them back to where they last stood. Death lets go, and
	/// whoever comes down through the hatch is in. The owner's client, where vanilla moves players. Nobody is hurt while its intro runs.
	/// </summary>
	public sealed class HallHold : ModPlayer
	{
		private Vector2 inside;
		private uint saidAt;

		public bool Held { get; private set; }

		public override void UpdateDead() => Held = false;

		public override void OnRespawn() => Held = false;

		/// <summary>Its intro runs and they are there for it.</summary>
		private bool Spared => SalamancerSystem.IntroActive && FacilitySystem.Contains(Player.Center);

		public override void PostUpdateEquips() {
			if (Spared) {
				Player.immune = true;
				Player.immuneTime = Math.Max(Player.immuneTime, 6);
				Player.immuneNoBlink = true;
			}
		}

		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) => !Spared;

		public override bool CanBeHitByProjectile(Projectile proj) => !Spared;

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Player.dead || !SalamancerSystem.FightActive || !FacilitySystem.Exists) {
				Held = false;
				return;
			}
			if (FacilitySystem.InHall(Player.Center)) {
				Held = true;
				if (!Collision.SolidCollision(Player.position, Player.width, Player.height)) {
					inside = Player.position;
				}
				return;
			}
			if (!Held) {
				return;
			}
			float top = FacilitySystem.Hall.Top * 16f;
			if (FacilitySystem.Hatch.Contains(Player.Center.ToTileCoordinates()) && Player.Center.Y > top - 60f) {
				Player.position.Y = top + 2f;                         // the leaves of the hatch
				Player.velocity.Y = 5f;
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.3f, Volume = 0.7f }, Player.Center);
			}
			else {
				Player.position = inside;
				Player.velocity = Vector2.Zero;
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.5f }, Player.Center);
			}
			Player.RemoveAllGrapplingHooks();
			Player.fallStart = (int)(Player.position.Y / 16f);
			Say();
		}

		internal void Say() {
			if (Main.GameUpdateCount - saidAt >= 120) {
				saidAt = Main.GameUpdateCount;
				CombatText.NewText(Player.Hitbox, new Color(178, 240, 0), Language.GetTextValue("Mods.Cogpunk.DisposalFacility.HallSealed"));
			}
		}
	}

	/// <summary>The ways out vanilla leaves open during a boss fight, refused to whoever the hall holds (the rods still work inside it).</summary>
	public sealed class HallWaysOut : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => BezorroArenaItems.IsWayOut(entity.type);

		public override bool CanUseItem(Item item, Player player) {
			if (player.whoAmI != Main.myPlayer || !player.GetModPlayer<HallHold>().Held
				|| item.type is ItemID.RodofDiscord or ItemID.RodOfHarmony && FacilitySystem.InHall(Main.MouseWorld)) {
				return true;
			}
			player.GetModPlayer<HallHold>().Say();
			return false;
		}
	}

	/// <summary>No solid block can be placed in the containment hall (platforms and anything else that isn't a block can), as in the ruins' arena.</summary>
	public sealed class HallBlocks : GlobalTile
	{
		public override bool CanPlace(int i, int j, int type) =>
			type < 0 || type >= TileLoader.TileCount || !Main.tileSolid[type] || Main.tileSolidTop[type] || !FacilitySystem.InHall(new Vector2(i * 16f + 8f, j * 16f + 8f));
	}
}

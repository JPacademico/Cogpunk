using System;
using System.IO;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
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
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Mechactus.Form.MechactusFormRigData;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>The Mechactus Core's key (user: "The button to activate has to be defined by the player on config"): a
	/// mod keybind with no default ("None" is never pressed, tModLoader 1.4.4: <c>KeyConfiguration.Processkey</c> matches
	/// pressed key names), so it does nothing until the player binds it in Settings &gt; Controls.</summary>
	public sealed class MechactusFormSystem : ModSystem
	{
		public const string Unbound = "None";

		public static ModKeybind Transform { get; private set; }

		public override void Load() {
			Transform = KeybindLoader.RegisterKeybind(Mod, "MechactusTransform", Unbound);
		}

		public override void Unload() {
			Transform = null;
		}

		/// <summary>The first key bound to the transformation, or null when none is (clients only).</summary>
		public static string BoundKey() {
			if (Main.dedServ || Transform == null) {
				return null;
			}
			try {
				foreach (string key in Transform.GetAssignedKeys()) {
					if (!string.IsNullOrWhiteSpace(key) && key != Unbound) {
						return key;
					}
				}
			}
			catch (Exception) {
				// the input profile isn't ready (the main menu): no key to show
			}
			return null;
		}
	}

	/// <summary>Transformed: the player is a Mechactus (<see cref="MechactusFormPlayer"/>). Right-clicking it ends the form.</summary>
	public class MechactusFormBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetModPlayer<MechactusFormPlayer>().Form = true;
		}

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			Player p = Main.LocalPlayer;
			if (p != null && p.active) {
				tip = Mod.GetLocalization("Buffs.MechactusFormBuff.Plating").Format(Math.Max(0, p.GetModPlayer<MechactusFormPlayer>().MechLife), MechactusCore.MechLife)
					+ "\n" + tip;
			}
		}
	}

	/// <summary>The Mechactus Core recharging: kept through death (vanilla clears other buffs on death).</summary>
	public class MechactusCooldownBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// The Mechactus form (0.24.0). The state other players must see rides the buff (vanilla syncs the local player's
	/// buffs) and the aim packet (<see cref="MechactusFormAimPacket"/>: the guns' aim and whether they fire); the plating's
	/// life, the clicks and the shots are the owner's (player projectiles are owner-only, D2).
	/// <list type="bullet">
	/// <item><b>Into it</b>: the bound key (<see cref="ProcessTriggers"/>, owner) with the Core worn, not dead, not already
	/// one and not recharging: the buff for <see cref="MechactusCore.FormTicks"/>, the plating at <see cref="MechactusCore.MechLife"/>.</item>
	/// <item><b>Hits</b> (<see cref="FreeDodge"/>, the hurt player's own client, after vanilla worked out the final damage:
	/// decompiled <c>Player.Hurt</c>): a dodgeable hit's damage goes to the plating instead, with vanilla's hurt immunity
	/// and half its knockback (the mech is heavy); at 0 the mech breaks (<see cref="MechactusFormBurst"/> shows it to
	/// everyone). Undodgeable hits reach the player as usual.</item>
	/// <item><b>Weapons</b> (owner): the clicks are taken in <see cref="SetControls"/> (no items, no tiles, no hooks or
	/// mounts in the form); left click fires the twin Cak-ti miniguns at the cursor (<see cref="MechactusCoreSpike"/>, a
	/// spike every <see cref="MechactusCore.SpikeInterval"/> ticks, the guns in turn), right click a cactus nuke
	/// (<see cref="MechactusCoreNuke"/>, every <see cref="MechactusCore.NukeCooldownTicks"/> ticks).</item>
	/// <item><b>Out of it</b> (the time runs out, the plating breaks, the buff is cancelled, death): the recharge
	/// (<see cref="MechactusCooldownBuff"/>, <see cref="MechactusCore.CooldownTicks"/>).</item>
	/// </list>
	/// </summary>
	public sealed class MechactusFormPlayer : ModPlayer
	{
		public const float RestAim = 10f;
		public const int SyncTicks = 3;
		public const float SyncStep = 1.5f;
		public const int FaceHoldTicks = 12;

		/// <summary>The Core is worn this tick (reset each tick).</summary>
		public bool Worn;
		/// <summary>The form's buff is up this tick (every side).</summary>
		public bool Form;
		/// <summary>The plating's life (owner).</summary>
		public int MechLife;
		/// <summary>The guns' aim, pitch-down degrees in the facing frame (owner: the cursor; others: the packet).</summary>
		public float Aim = RestAim;
		/// <summary>The guns are firing (owner: the left click; others: the packet).</summary>
		public bool Firing;

		private bool launching, wasForm, sentFiring;
		private float sentAim = float.NaN;
		private int syncTimer, fireClock, nukeClock, faceHold, gunTurn;
		internal float WalkClock;
		internal int SpinPhase, FlashTicks;

		public override void ResetEffects() {
			Worn = false;
			Form = false;
		}

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (MechactusFormSystem.Transform?.JustPressed != true) {
				return;
			}
			TryTransform();
		}

		private void TryTransform() {
			if (!Worn || Player.dead || Player.HasBuff(ModContent.BuffType<MechactusFormBuff>())) {
				return;
			}
			if (Player.HasBuff(ModContent.BuffType<MechactusCooldownBuff>())) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.4f }, Player.Center);
				return;
			}
			Player.AddBuff(ModContent.BuffType<MechactusFormBuff>(), MechactusCore.FormTicks);
			MechLife = MechactusCore.MechLife;
			nukeClock = 0;
			fireClock = MechactusCore.SpikeInterval;
		}

		public override void SetControls() {
			if (!Form) {
				launching = false;
				return;
			}
			bool free = !Player.mouseInterface && !Main.drawingPlayerChat && !Main.mapFullscreen;
			Firing = free && Player.controlUseItem;
			launching = free && Player.controlUseTile;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = false;
			Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
		}

		public override void PostUpdateEquips() {
			if (!Form) {
				return;
			}
			Player.noItems = true;
			Player.noBuilding = true;
		}

		public override void PreUpdate() {
			if (Form && Player.whoAmI == Main.myPlayer) {
				if (Player.mount.Active) {
					Player.mount.Dismount(Player);
				}
				Player.RemoveAllGrapplingHooks();
			}
		}

		public override void PostUpdate() {
			bool mine = Player.whoAmI == Main.myPlayer;
			if (Form != wasForm) {
				wasForm = Form;
				Transition(Form);
				if (!Form && mine) {
					Player.AddBuff(ModContent.BuffType<MechactusCooldownBuff>(), MechactusCore.CooldownTicks);
					MechLife = 0;
					Firing = launching = false;
				}
			}
			if (!Form) {
				return;
			}
			if (Player.velocity.Y == 0f) {
				WalkClock += Math.Abs(Player.velocity.X) * 0.32f;
			}
			if (Firing && Main.GameUpdateCount % 2 == 0) {
				SpinPhase = (SpinPhase + 1) % F.Spins;
			}
			if (FlashTicks > 0) {
				FlashTicks--;
			}
			if (mine) {
				OwnerTick();
			}
			else if (Firing && Main.GameUpdateCount % (uint)MechactusCore.SpikeInterval == 0) {
				FlashTicks = 4;                                   // others see the muzzles flash with the shots
			}
		}

		private void OwnerTick() {
			Vector2 origin = Player.Center + new Vector2(0f, -6f);
			if (Firing || launching) {
				Player.ChangeDir(Main.MouseWorld.X >= Player.Center.X ? 1 : -1);
				faceHold = FaceHoldTicks;
			}
			else if (faceHold > 0) {
				faceHold--;
			}
			float want = RestAim;
			if (Firing || launching || faceHold > 0) {
				Vector2 to = Main.MouseWorld - origin;
				float dx = Math.Max(1f, to.X * Player.direction);
				want = MathHelper.Clamp(MathHelper.ToDegrees(MathF.Atan2(to.Y * Player.gravDir, dx)), F.AimMin, F.AimMax);
			}
			Aim = float.IsFinite(want) ? want : RestAim;

			if (syncTimer > 0) {
				syncTimer--;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient && syncTimer <= 0
				&& (float.IsNaN(sentAim) || MathF.Abs(Aim - sentAim) >= SyncStep * 2f || Firing != sentFiring)) {
				ModContent.GetInstance<MechactusFormAimPacket>().Send(Player.whoAmI, Aim, Firing);
				sentAim = Aim;
				sentFiring = Firing;
				syncTimer = SyncTicks;
			}

			fireClock++;
			if (Firing && fireClock >= MechactusCore.SpikeInterval) {
				fireClock = 0;
				gunTurn ^= 1;
				FireSpike(gunTurn == 0);
			}
			if (nukeClock > 0) {
				nukeClock--;
			}
			if (launching && nukeClock <= 0) {
				nukeClock = MechactusCore.NukeCooldownTicks;
				LaunchNuke();
			}
		}

		/// <summary>A gun's drawn muzzle in the world (every side: the facing, the aim and the frame are known everywhere).</summary>
		public Vector2 MuzzleWorld(bool near) {
			int i = AimIndex(Aim);
			float mx = near ? F.NearMuzzleX[i] : F.FarMuzzleX[i];
			float my = near ? F.NearMuzzleY[i] : F.FarMuzzleY[i];
			return Feet + new Vector2(mx * -Player.direction, my * Player.gravDir + F.GunDY[FormFrame()]);
		}

		public Vector2 Feet => new(Player.Center.X, Player.gravDir > 0f ? Player.Bottom.Y : Player.Top.Y);

		public static int AimIndex(float aim) => Math.Clamp((int)MathF.Round((aim - F.AimMin) / F.AimStep), 0, F.Aims - 1);

		private void FireSpike(bool near) {
			Vector2 muzzle = MuzzleWorld(near);
			float rad = MathHelper.ToRadians(Aim + Main.rand.NextFloat(-2f, 2f));
			Vector2 velocity = new Vector2(Player.direction * MathF.Cos(rad), MathF.Sin(rad) * Player.gravDir) * MechactusCore.SpikeSpeed;
			int damage = Math.Max(1, (int)Player.GetTotalDamage(DamageClass.Generic).ApplyTo(MechactusCore.SpikeDamage));
			if (SafeSpawn.TryNewProjectile(Player.GetSource_Misc("MechactusCore"), muzzle, velocity, ModContent.ProjectileType<MechactusCoreSpike>(),
				damage, 1.5f, out Projectile spike, Player.whoAmI)) {
				spike.CritChance = (int)Player.GetTotalCritChance(DamageClass.Generic) + MechactusCore.ArtifactCritBonus;
			}
			FlashTicks = 4;
			SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.35f, Volume = 0.45f, MaxInstances = 4 }, muzzle);
		}

		private void LaunchNuke() {
			Vector2 from = Feet + new Vector2(10f * -Player.direction, -46f * Player.gravDir);
			Vector2 target = Main.MouseWorld;
			if (!MathSafety.IsFinite(target)) {
				return;
			}
			float distance = Vector2.Distance(from, target);
			float flight = MathHelper.Clamp(distance / 9f, 24f, 72f);
			int damage = Math.Max(1, (int)Player.GetTotalDamage(DamageClass.Generic).ApplyTo(MechactusCore.NukeDamage));
			if (SafeSpawn.TryNewProjectile(Player.GetSource_Misc("MechactusCore"), from, from - target, ModContent.ProjectileType<MechactusCoreNuke>(),
				damage, 5f, out Projectile nuke, Player.whoAmI, target.X, target.Y, flight)) {
				nuke.CritChance = (int)Player.GetTotalCritChance(DamageClass.Generic) + MechactusCore.ArtifactCritBonus;
			}
			SoundEngine.PlaySound(SoundID.Item61 with { Pitch = -0.1f, Volume = 0.7f }, from);
		}

		/// <summary>Into or out of the form (every side, from the synced buff): a clank, a burst of steam and sand.</summary>
		private void Transition(bool into) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound((into ? SoundID.Item113 : SoundID.Item14) with { Pitch = into ? -0.3f : 0.1f, Volume = 0.8f }, Player.Center);
			int count = CogpunkClientConfig.RollEffect() ? 24 : 8;
			for (int i = 0; i < count; i++) {
				int type = i % 3 == 0 ? DustID.PinkTorch : (i % 3 == 1 ? DustID.Smoke : DustID.OasisCactus);
				if (SafeSpawn.TryNewDust(Player.position - new Vector2(10f, 14f), Player.width + 20, Player.height + 14, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3.5f, 3.5f) - new Vector2(0f, 1.2f);
					d.noGravity = type != DustID.OasisCactus;
				}
			}
		}

		public override bool FreeDodge(Player.HurtInfo info) {
			if (!Form || Player.whoAmI != Main.myPlayer || MechLife <= 0) {
				return false;
			}
			int absorbed = Math.Max(1, info.Damage);
			MechLife -= absorbed;
			CombatText.NewText(Player.Hitbox, new Color(250, 150, 178), absorbed);
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Volume = 0.8f }, Player.Center);
			Player.SetImmuneTimeForAllTypes(Player.longInvince ? 80 : 40);
			if (info.Knockback > 0f && info.HitDirection != 0 && !(Player.mount.Active && Player.mount.Cart)) {
				Player.velocity.X = info.Knockback * 0.5f * info.HitDirection;
				Player.velocity.Y = Math.Min(Player.velocity.Y, -info.Knockback * 0.35f);
				if (Main.netMode == NetmodeID.MultiplayerClient) {
					NetMessage.SendData(MessageID.PlayerControls, -1, -1, null, Player.whoAmI);
				}
			}
			if (MechLife <= 0) {
				Break();
			}
			return true;
		}

		/// <summary>The owner: the plating is gone. The form ends (the recharge starts in <see cref="PostUpdate"/>) and a
		/// harmless burst shows the wreck flying apart on every client.</summary>
		private void Break() {
			MechLife = 0;
			int form = ModContent.BuffType<MechactusFormBuff>();
			int index = Player.FindBuffIndex(form);
			if (index >= 0) {
				Player.DelBuff(index);
			}
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("MechactusCore"), Player.Center, Vector2.Zero, ModContent.ProjectileType<MechactusFormBurst>(),
				0, 0f, out _, Player.whoAmI);
		}

		public override void Kill(double damage, int hitDirection, bool pvp, PlayerDeathReason damageSource) {
			if (Form && Player.whoAmI == Main.myPlayer) {
				MechLife = 0;
				Player.AddBuff(ModContent.BuffType<MechactusCooldownBuff>(), MechactusCore.CooldownTicks);
			}
		}

		/// <summary>The form hides the player's own look (every layer but its own), as the Fungimancer's polymorph does.</summary>
		public override void HideDrawLayers(PlayerDrawSet drawInfo) {
			if (!Form) {
				return;
			}
			PlayerDrawLayer own = ModContent.GetInstance<MechactusFormLayer>();
			foreach (PlayerDrawLayer layer in PlayerDrawLayerLoader.Layers) {
				if (layer != own) {
					layer.Hide();
				}
			}
		}

		/// <summary>The form's body frame from the player's motion: idle, the shuffle walk, jump, fall.</summary>
		public int FormFrame() {
			if (Player.velocity.Y != 0f) {
				return Player.velocity.Y * Player.gravDir < 0f ? F.Jump : F.Fall;
			}
			if (Math.Abs(Player.velocity.X) > 0.4f) {
				return F.Walk + (int)(WalkClock % F.WalkFrames);
			}
			return F.Idle + (int)(Main.GameUpdateCount / 24 % F.IdleFrames);
		}

		/// <summary>The aim another client was told.</summary>
		internal void Receive(float aim, bool firing) {
			Aim = MathHelper.Clamp(aim, F.AimMin, F.AimMax);
			Firing = firing;
		}
	}

	/// <summary>Draws a transformed player as the half-size Mechactus: body, glow, the two Cak-ti guns at the aim, a muzzle
	/// flash, and for the owner a plating bar under the feet. Nothing is turned at runtime (every aim is a frame).</summary>
	public sealed class MechactusFormLayer : PlayerDrawLayer
	{
		private const string Path = "Cogpunk/Content/Bosses/Mechactus/Form/MechactusForm";
		private static Asset<Texture2D> body, glow, guns, gunsGlow, flash;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			body = DepthLayers.RequestOptional(Path);
			glow = DepthLayers.RequestOptional(Path + "_Glow");
			guns = DepthLayers.RequestOptional(Path + "_Guns");
			gunsGlow = DepthLayers.RequestOptional(Path + "_GunsGlow");
			flash = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Mechactus/Mechactus_Flash");
		}

		public override void Unload() {
			body = glow = guns = gunsGlow = flash = null;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.LastVanillaLayer);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.drawPlayer.GetModPlayer<MechactusFormPlayer>().Form;

		private static Rectangle Cell(int frame, int cols, int cw, int ch) => new((frame % cols) * (cw + 2), (frame / cols) * (ch + 2), cw, ch);

		private static void Add(ref PlayerDrawSet drawInfo, Asset<Texture2D> sheet, int frame, int cols, int cw, int ch, int ox, int oy,
			Vector2 anchor, Color color, bool flip, bool upsideDown) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			Texture2D tex = sheet.Value;
			Rectangle src = Cell(frame, cols, cw, ch);
			if (src.Right > tex.Width || src.Bottom > tex.Height) {
				return;
			}
			float left = flip ? anchor.X - (cw - ox) : anchor.X - ox;
			float top = upsideDown ? anchor.Y - (ch - oy) : anchor.Y - oy;
			SpriteEffects fx = (flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (upsideDown ? SpriteEffects.FlipVertically : SpriteEffects.None);
			drawInfo.DrawDataCache.Add(new DrawData(tex, new Vector2(left, top), src, color, 0f, Vector2.Zero, 1f, fx));
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player p = drawInfo.drawPlayer;
			if (drawInfo.shadow != 0f) {
				return;                                              // no afterimages
			}
			MechactusFormPlayer form = p.GetModPlayer<MechactusFormPlayer>();
			bool flip = p.direction == 1;                            // the sheets face left
			bool upsideDown = p.gravDir < 0f;
			Vector2 feet = form.Feet - Main.screenPosition + new Vector2(0f, p.gfxOffY);
			Vector2 at = new(DepthLayers.Snap(feet.X), DepthLayers.Snap(feet.Y));
			Color light = Lighting.GetColor((int)(p.Center.X / 16f), (int)(p.Center.Y / 16f));
			int frame = form.FormFrame();
			Add(ref drawInfo, body, frame, F.Columns, F.CellWidth, F.CellHeight, F.OriginX, F.OriginY, at, light, flip, upsideDown);
			Add(ref drawInfo, glow, frame, F.Columns, F.CellWidth, F.CellHeight, F.OriginX, F.OriginY, at, Color.White, flip, upsideDown);
			int gun = MechactusFormPlayer.AimIndex(form.Aim) * F.Spins + form.SpinPhase;
			Vector2 gunAt = at + new Vector2(0f, F.GunDY[frame] * p.gravDir);
			Add(ref drawInfo, guns, gun, F.GunColumns, F.GunCellW, F.GunCellH, F.GunOriginX, F.GunOriginY, gunAt, light, flip, upsideDown);
			Add(ref drawInfo, gunsGlow, gun, F.GunColumns, F.GunCellW, F.GunCellH, F.GunOriginX, F.GunOriginY, gunAt, Color.White, flip, upsideDown);
			if (form.FlashTicks > 0 && flash?.IsLoaded == true) {
				Texture2D tex = flash.Value;
				int fh = (tex.Height - 4) / 3;
				int f = Math.Clamp(2 - (form.FlashTicks - 1) / 2, 0, 2);
				Rectangle src = new(0, f * (fh + 2), tex.Width, fh);
				for (int g = 0; g < 2; g++) {
					Vector2 m = form.MuzzleWorld(g == 0) - Main.screenPosition + new Vector2(0f, p.gfxOffY);
					drawInfo.DrawDataCache.Add(new DrawData(tex, new Vector2(DepthLayers.Snap(m.X), DepthLayers.Snap(m.Y)), src,
						new Color(255, 255, 255, 0), 0f, new Vector2(tex.Width * 0.5f, fh * 0.5f), 1f, SpriteEffects.None));
				}
			}
			if (p.whoAmI == Main.myPlayer && form.MechLife > 0) {
				// the plating, under the feet: pink over wine, 2 px tall
				Texture2D pixel = TextureAssets.MagicPixel.Value;
				int width = 40;
				int filled = (int)MathF.Round(width * Math.Clamp(form.MechLife / (float)MechactusCore.MechLife, 0f, 1f) / 2f) * 2;
				Vector2 bar = at + new Vector2(-width / 2, upsideDown ? -60f : 6f);
				drawInfo.DrawDataCache.Add(new DrawData(pixel, bar, new Rectangle(0, 0, width, 4), new Color(42, 14, 36), 0f, Vector2.Zero, 1f, SpriteEffects.None));
				drawInfo.DrawDataCache.Add(new DrawData(pixel, bar, new Rectangle(0, 0, filled, 4), new Color(234, 76, 140), 0f, Vector2.Zero, 1f, SpriteEffects.None));
			}
		}
	}

	/// <summary>Owner -&gt; server -&gt; everyone else: a transformed player's gun aim (1.5 degree steps) and whether they fire.</summary>
	public sealed class MechactusFormAimPacket : CogpunkPacket
	{
		public void Send(int player, float aim, bool firing, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((sbyte)Math.Clamp((int)MathF.Round(aim / MechactusFormPlayer.SyncStep), sbyte.MinValue, sbyte.MaxValue));
			packet.Write(firing);
			packet.Send(-1, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			float aim = reader.ReadSByte() * MechactusFormPlayer.SyncStep;
			bool firing = reader.ReadBoolean();
			if (player < 0 || player >= Main.maxPlayers || (Main.netMode == NetmodeID.Server && player != sender)) {
				return;
			}
			Player p = Main.player[player];
			if (p == null || !p.active || player == Main.myPlayer) {
				return;
			}
			p.GetModPlayer<MechactusFormPlayer>().Receive(aim, firing);
			if (Main.netMode == NetmodeID.Server) {
				Send(player, aim, firing, sender);
			}
		}
	}
}

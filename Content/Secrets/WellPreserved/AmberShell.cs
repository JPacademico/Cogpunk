using System;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Mechanist.Parry;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameInput;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using A = Cogpunk.Content.Secrets.WellPreserved.AmberArtData;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>Preserved's key: no default, as every skill's but the parry's; the player binds it in Settings &gt; Controls (user: "a skill (player defined key/button)").</summary>
	public sealed class AmberShellSystem : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		public override void Load() => Key = KeybindLoader.RegisterKeybind(Mod, "Preserved", MechactusFormSystem.Unbound);

		public override void Unload() => Key = null;

		/// <summary>Clients: the key it is on, or null.</summary>
		internal static string BoundKey() => MechactusFormSystem.BoundKey(Key);
	}

	/// <summary>Inside the amber (<see cref="AmberShellPlayer"/>).</summary>
	public sealed class AmberEncased : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Secrets/WellPreserved/Node_Preserved";

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>The amber has shattered under a blow: every attack of the hammer's counts as charged.</summary>
	public sealed class AmberWrath : CogpunkBuff
	{
		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;
	}

	/// <summary>The resin hasn't set again. It outlives its wearer.</summary>
	public sealed class AmberRest : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// Preserved, the last node of the Amber Hammer's chain (0.93.0, user: "gives a skill (player defined key/button) that encases the player in amber for 1 second (unable to moove or attack, keeps momentum and
	/// slides on the ground), if hit by an enemy during this it shatters (the attack is nullifyed like a parry) and for the next 10 seconds all attacks count as charged attacks, it should have a 3 minute
	/// cooldown").
	/// <para>With the hammer in hand, <see cref="ShellTicks"/> ticks. They keep the speed they had: in the air all of it, on the ground nearly (<see cref="Slides"/>), and gravity goes on. The first blow of an
	/// enemy (<see cref="FreeDodge"/>, which vanilla asks on the hurt player's own client before every dodge; as with the parry, what can't be dodged isn't asked, and burns and drowning are no blows) does
	/// nothing but break it: <see cref="WrathTicks"/> ticks of <see cref="AmberWrath"/>, and <see cref="WardTicks"/> of vanilla's own immunity, so that the same touch doesn't land a tick later.</para>
	/// <para><b>Co-op</b>: the three states are buffs, which vanilla sends as the owner's list changes; every side holds them still, slides them and draws the amber from those.</para>
	/// </summary>
	public sealed class AmberShellPlayer : ModPlayer
	{
		public const int ShellTicks = 60, WrathTicks = 10 * 60, RestTicks = 3 * 60 * 60, WardTicks = 40;
		public const float Slides = 0.988f;

		/// <summary>Every side: ticks since the amber closed round them, and since it broke; -1 not at all.</summary>
		internal int Closed { get; private set; } = -1;
		internal int Wrath { get; private set; } = -1;
		private float slide;
		private bool ground;
		private Rectangle legs, body;
		private int clicks;

		public bool Encased => Player.HasBuff(ModContent.BuffType<AmberEncased>());

		// --- the owner's side ---

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (AmberShellSystem.Key?.JustPressed == true) {
				TryEncase();
			}
		}

		/// <summary>The owner: the key was pressed.</summary>
		internal bool TryEncase() {
			if (Player.whoAmI != Main.myPlayer || Encased || Player.HeldItem.ModItem is not AmberHammer || !AmberHammerChain.Has(Player, AmberHammerChain.PreservedNode) || !Player.GetModPlayer<ParryPlayer>().Able()) {
				return false;
			}
			if (Player.HasBuff(ModContent.BuffType<AmberRest>())) {
				if (clicks <= 0) {
					clicks = 20;
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, Player.Center);
				}
				return false;
			}
			Player.RemoveAllGrapplingHooks();
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.AddBuff(ModContent.BuffType<AmberEncased>(), ShellTicks);
			Player.AddBuff(ModContent.BuffType<AmberRest>(), RestTicks);
			return true;
		}

		public override void SetControls() {
			if (!Encased) {
				return;
			}
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = false;
			Player.controlJump = Player.controlUseItem = Player.controlUseTile = Player.controlThrow = false;
			Player.controlHook = Player.controlMount = Player.controlQuickHeal = Player.controlQuickMana = false;
			Player.controlSmart = false;
		}

		public override bool CanUseItem(Item item) => !Encased;

		/// <summary>The hurt player's own client.</summary>
		public override bool FreeDodge(Player.HurtInfo info) {
			PlayerDeathReason by = info.DamageSource;
			if (Player.whoAmI != Main.myPlayer || !Encased || by == null || by.SourcePlayerIndex == Player.whoAmI || by.SourceNPCIndex < 0 && by.SourceProjectileLocalIndex < 0 && by.SourcePlayerIndex < 0) {
				return false;
			}
			Player.ClearBuff(ModContent.BuffType<AmberEncased>());
			Player.AddBuff(ModContent.BuffType<AmberWrath>(), WrathTicks);
			Player.SetImmuneTimeForAllTypes(WardTicks);
			return true;
		}

		/// <summary>Another player's client, where a hostile blow of its own is worked out (vanilla never asks the victim's): the amber takes it.</summary>
		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) =>
			dodgeable && Main.netMode == NetmodeID.MultiplayerClient && Player.whoAmI != Main.myPlayer && damageSource != null && damageSource.SourcePlayerIndex == Main.myPlayer && Encased;

		// --- every side ---

		public override void PostUpdateBuffs() {
			clicks = Math.Max(0, clicks - 1);
			bool encased = Encased && !Player.dead;
			if (encased && Closed < 0) {
				Closed = 0;
				slide = MathSafety.IsFinite(Player.velocity) ? Player.velocity.X : 0f;
				(legs, body) = (Player.legFrame, Player.bodyFrame);
				Player.channel = false;                                    // whatever was in use is let go
				Player.itemAnimation = Player.itemTime = 0;
				Sound(SoundID.Item50 with { Pitch = -0.45f, Volume = 0.9f, MaxInstances = 2 });
			}
			else if (!encased && Closed >= 0) {
				Break(Player.HasBuff(ModContent.BuffType<AmberWrath>()));
				Closed = -1;
			}
			else if (encased) {
				Closed++;
			}
			Wrath = Player.HasBuff(ModContent.BuffType<AmberWrath>()) && !Player.dead ? Wrath + 1 : -1;
		}

		/// <summary>After vanilla has slowed whoever presses nothing, before they are moved.</summary>
		public override void PreUpdateMovement() {
			if (Closed < 0) {
				return;
			}
			if (ground) {
				slide *= Slides;
			}
			Player.velocity.X = slide;
			Player.fallStart = (int)(Player.position.Y / 16f);           // the amber lands, not they
		}

		public override void PostUpdate() {
			ground = Player.velocity.Y == 0f;
			if (Closed >= 0) {
				slide = Player.velocity.X;                                   // stopped by a wall, or carried on
			}
			if (Main.dedServ) {
				return;
			}
			HammerForm form = AmberHammerChain.FormOf(Player);
			if (Closed >= 0) {
				Lighting.AddLight(Player.Center, AmberHammerChain.LightOf(form) * 0.8f);
				if (ground && Math.Abs(slide) > 1.5f && Closed % 2 == 0 && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Player.BottomLeft - new Vector2(4f, 4f), Player.width + 8, 4, Closed % 4 == 0 ? DustID.Smoke : AmberHammerChain.DustOf(form), out Dust d)) {
					d.velocity = new Vector2(-slide * 0.25f, -Main.rand.NextFloat(0.3f, 1.6f));      // it grinds along
					d.noGravity = true;
				}
			}
			else if (Wrath >= 0) {
				Lighting.AddLight(Player.Center, AmberHammerChain.LightOf(form) * 0.6f);
				if (Wrath % 5 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Player.BottomLeft - new Vector2(4f, 10f), Player.width + 8, 10, AmberHammerChain.DustOf(form), out Dust d)) {
					d.velocity = new Vector2(Player.velocity.X * 0.3f, -Main.rand.NextFloat(1f, 2.6f));
					d.noGravity = true;
				}
			}
		}

		public override void UpdateDead() => Closed = Wrath = -1;

		/// <summary>In the amber they hold the pose it closed on (vanilla has worked out their frames by now).</summary>
		public override void ModifyDrawInfo(ref PlayerDrawSet drawInfo) {
			if (Closed >= 0 && legs.Height > 0) {
				(drawInfo.drawPlayer.legFrame, drawInfo.drawPlayer.bodyFrame) = (legs, body);
			}
		}

		private void Sound(in SoundStyle style) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(style, Player.Center);
			}
		}

		/// <summary>Clients: it comes apart, quietly when its second is over, with a crash under a blow.</summary>
		private void Break(bool struck) {
			if (Main.dedServ) {
				return;
			}
			HammerForm form = AmberHammerChain.FormOf(Player);
			Sound(SoundID.Item27 with { Pitch = struck ? -0.45f : 0.1f, Volume = struck ? 1f : 0.7f, MaxInstances = 2 });
			int count = struck ? 34 : 14, dust = AmberHammerChain.DustOf(form);
			for (int k = 0; k < count && (k < 8 || CogpunkClientConfig.RollEffect()); k++) {
				if (SafeSpawn.TryNewDust(Player.position - new Vector2(10f, 6f), Player.width + 20, Player.height + 8, dust, out Dust d)) {
					Vector2 away = (d.position - Player.Center).SafeNormalize(-Vector2.UnitY);
					d.velocity = away * Main.rand.NextFloat(1f, struck ? 8f : 2.5f) - new Vector2(0f, struck ? 1.5f : 0.4f);
					d.scale = Main.rand.NextFloat(0.9f, struck ? 1.8f : 1.2f);
					d.noGravity = struck && k % 2 == 0;
				}
			}
			if (!struck) {
				return;
			}
			Sound(SoundID.Item14 with { Pitch = 0.05f, Volume = 0.6f, MaxInstances = 2 });
			Sound(SoundID.Item29 with { Pitch = -0.35f, Volume = 0.7f, MaxInstances = 2 });
			if (Player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Player.Center, -Vector2.UnitY, 7f, 9f, 14, 900f, "Cogpunk:AmberShell"));
			}
		}
	}

	/// <summary>
	/// The amber round whoever is in it (clients): it grows up out of the ground in a few ticks, stands, and cracks before its second is over; its skin as it is drawn, its body thin enough to see them through. And
	/// while it is out, after a blow, five shards of it circle them, one fewer every two seconds: the time that is left.
	/// </summary>
	public sealed class AmberShellLayer : PlayerDrawLayer
	{
		private const int CrackAt = 44, CrackMore = 52, BurstTicks = 24;
		private static Asset<Texture2D> shell, burst;

		public override void Load() {
			shell = DepthLayers.RequestOptional("Cogpunk/Content/Secrets/WellPreserved/AmberShell");
			burst = DepthLayers.RequestOptional("Cogpunk/Content/Secrets/WellPreserved/AmberShatter");
		}

		public override void Unload() => shell = burst = null;

		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && !player.dead && !player.isDisplayDollOrInanimate && (player.GetModPlayer<AmberShellPlayer>() is { Closed: >= 0 } or { Wrath: >= 0 });
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			AmberShellPlayer state = player.GetModPlayer<AmberShellPlayer>();
			HammerForm form = AmberHammerChain.FormOf(player);
			if (state.Closed < 0) {
				Shards(ref drawInfo, state.Wrath, form, front: true);
				if (state.Wrath < BurstTicks && burst?.IsLoaded == true) {               // the crash
					int cell = A.Shatter + 2, frame = Math.Min(state.Wrath * A.ShatterFrames / BurstTicks, A.ShatterFrames - 1);
					Vector2 centre = Middle(ref drawInfo);
					drawInfo.DrawDataCache.Add(new DrawData(burst.Value, centre - new Vector2(A.Shatter * 0.5f), new Rectangle((int)form * cell, frame * cell, A.Shatter, A.Shatter), Color.White));
				}
				return;
			}
			if (shell?.IsLoaded != true) {
				return;
			}
			int age = state.Closed, picture = age < A.ShellGrow * 2 ? age / 2 : age >= CrackMore ? A.ShellFrames - 1 : age >= CrackAt ? A.ShellFrames - 2 : A.ShellGrow;
			int column = form == HammerForm.Jade ? 2 : 0;
			bool down = player.gravDir == -1f;
			Vector2 foot = drawInfo.Position + new Vector2(player.width * 0.5f, down ? 0f : player.height) - Main.screenPosition;
			Vector2 at = new(MathF.Floor(foot.X) - A.ShellWide * 0.5f, MathF.Floor(foot.Y) + (down ? -2f : 2f - A.ShellHigh));
			SpriteEffects flip = down ? SpriteEffects.FlipVertically : SpriteEffects.None;
			Color light = Color.Lerp(Lighting.GetColor((int)(player.Center.X / 16f), (int)(player.Center.Y / 16f)), Color.White, 0.55f);
			Rectangle Cell(int part) => new((column + part) * (A.ShellWide + 2), picture * (A.ShellHigh + 2), A.ShellWide, A.ShellHigh);
			drawInfo.DrawDataCache.Add(new DrawData(shell.Value, at, Cell(1), light * 0.44f, 0f, Vector2.Zero, 1f, flip));
			drawInfo.DrawDataCache.Add(new DrawData(shell.Value, at, Cell(1), new Color(255, 255, 255, 0) * (form == HammerForm.Reliquary ? 0.26f : 0.14f), 0f, Vector2.Zero, 1f, flip));
			drawInfo.DrawDataCache.Add(new DrawData(shell.Value, at, Cell(0), light, 0f, Vector2.Zero, 1f, flip));
		}

		private static Vector2 Middle(ref PlayerDrawSet drawInfo) {
			Vector2 at = drawInfo.Position + drawInfo.drawPlayer.Size * 0.5f - Main.screenPosition;
			return new Vector2(MathF.Floor(at.X), MathF.Floor(at.Y));
		}

		/// <summary>The shards that circle them: the half of the ring before them, or behind.</summary>
		internal static void Shards(ref PlayerDrawSet drawInfo, int age, HammerForm form, bool front) {
			if (AmberHammerArt.Shard is not Texture2D sheet || age < 0) {
				return;
			}
			const int Most = 5;
			int left = Math.Clamp((int)MathF.Ceiling((AmberShellPlayer.WrathTicks - age) * Most / (float)AmberShellPlayer.WrathTicks), 0, Most);
			Vector2 centre = Middle(ref drawInfo);
			float out_ = Math.Min(1f, age / 14f);
			for (int k = 0; k < left; k++) {
				float turn = age * 0.055f + k * MathHelper.TwoPi / Most, depth = MathF.Sin(turn);
				if (depth >= 0f != front) {
					continue;
				}
				Vector2 at = centre + new Vector2(MathF.Cos(turn) * 34f, depth * 9f - 2f + MathF.Sin(age * 0.08f + k * 1.9f) * 3f) * out_;
				at = new Vector2(MathF.Round(at.X * 0.5f) * 2f, MathF.Round(at.Y * 0.5f) * 2f);
				Rectangle source = new((int)form * (A.Shard + 2), k % A.Shards * (A.Shard + 2), A.Shard, A.Shard);
				Color light = Color.White * (front ? 1f : 0.7f);
				light.A = 255;
				drawInfo.DrawDataCache.Add(new DrawData(sheet, at, source, light, 0f, new Vector2(A.Shard * 0.5f), 1f, SpriteEffects.None));
				drawInfo.DrawDataCache.Add(new DrawData(sheet, at, source, new Color(255, 255, 255, 0) * (0.25f + 0.2f * MathF.Sin(age * 0.2f + k)), 0f, new Vector2(A.Shard * 0.5f), 1f, SpriteEffects.None));
			}
		}
	}

	/// <summary>The shards on the far half of their ring, behind the player.</summary>
	public sealed class AmberShardsBehindLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.BeforeFirstVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && !player.dead && !player.isDisplayDollOrInanimate && player.GetModPlayer<AmberShellPlayer>().Wrath >= 0;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			AmberShellLayer.Shards(ref drawInfo, player.GetModPlayer<AmberShellPlayer>().Wrath, AmberHammerChain.FormOf(player), front: false);
		}
	}
}

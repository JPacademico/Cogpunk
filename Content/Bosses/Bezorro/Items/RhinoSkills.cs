using System;
using System.IO;
using Cogpunk.Content.Mechanist.Parry;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameInput;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using C = Cogpunk.Content.Bosses.Bezorro.Items.RhinoHelmetChain;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>
	/// The fork's two skills (<see cref="RhinoHelmetChain"/>; user, 2026-12-30), on one key, <see cref="C.SkillRest"/> ticks apart (<see cref="HornsWinded"/> shows them):
	/// <list type="bullet">
	/// <item><b>Kabuto</b>: a beetle's shell of light closes round the wearer for <see cref="C.GuardTicks"/> ticks (<see cref="KabutoGuard"/>), and every attack that lands on them bounces (<see cref="RhinoHelmetPlayer"/>).</item>
	/// <item><b>Juggernaut</b>: the ram. Horns down, <see cref="C.RamSpeed"/> px a tick for <see cref="C.RamTicks"/> ticks, on the ground or through the air, until a wall stops it: whoever is in the way is struck and thrown up
	/// (<see cref="HornGore"/>) and gets their own blow back, every shot is bounced, and none of it hurts the wearer.</item>
	/// </list>
	/// <para><b>Co-op</b>: the wearer's own client runs both, as everything a player does. The shell is a buff, which vanilla tells everybody of; the ram is told (<see cref="RhinoRamPacket"/>), and the others show it: their copy
	/// of the player follows by vanilla's own messages.</para>
	/// </summary>
	public sealed class RhinoSkillPlayer : ModPlayer
	{
		private const int MostBouncedATick = 6, ButtTicks = 9, RemindTicks = 60;

		private int left, whole, way, rest, stuck, butt, buttWay, click;
		private float lean;

		public bool Ramming => left > 0;
		internal int Way => way;
		/// <summary>0 as it starts, 1 as it ends.</summary>
		internal float Done => whole > 0 ? 1f - left / (float)whole : 1f;
		/// <summary>Ticks until the next skill (the owner's).</summary>
		internal int Rest => rest;

		private bool Worn => Player.GetModPlayer<RhinoHelmetPlayer>().Worn;

		// --- the start: the wearer's own client ---

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (RhinoSkillSystem.Key?.JustPressed == true) {
				TryUse(Player.controlLeft ? -1 : Player.controlRight ? 1 : Player.direction);
			}
		}

		/// <summary>The wearer's own client: the skill of the form the helm has, if it is ready.</summary>
		internal bool TryUse(int to) {
			RhinoForm form = C.FormOf(Player);
			if (!Worn || form == RhinoForm.Horned || Ramming || Player.dead || Player.CCed || !Player.GetModPlayer<ParryPlayer>().Able()) {
				return false;
			}
			if (rest > 0) {
				if (click <= 0) {
					click = 20;
					SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, Player.Center);
				}
				return false;
			}
			rest = C.SkillRest;
			Player.AddBuff(ModContent.BuffType<HornsWinded>(), C.SkillRest);
			if (form == RhinoForm.Kabuto) {
				Player.AddBuff(ModContent.BuffType<KabutoGuard>(), C.GuardTicks);
				return true;
			}
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.RemoveAllGrapplingHooks();
			Begin(to, C.RamTicks);
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("RhinoHelmet"), Player.Center, new Vector2(way, 0f), ModContent.ProjectileType<HornGore>(), C.Share(C.Strength(Player), C.RamPercent), 15f, out _, Player.whoAmI,
				critical: true);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RhinoRamPacket>().Send(Player.whoAmI, way, whole);
			}
			return true;
		}

		/// <summary>Every side that sees it: the ram begins.</summary>
		internal void Begin(int to, int ticks) {
			way = Math.Sign(to) is int side && side != 0 ? side : 1;
			left = whole = Math.Clamp(ticks, 1, 60);
			stuck = 0;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.DD2_WyvernDiveDown with { Pitch = -0.35f, Volume = 0.8f, MaxInstances = 2 }, Player.Center);
			SoundEngine.PlaySound(SoundID.NPCDeath5 with { Pitch = 0.2f, Volume = 0.45f, MaxInstances = 2 }, Player.Center);
			if (Player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Player.Center, new Vector2(way, 0f), 6f, 8f, 14, 800f, "Cogpunk:HornGore"));
			}
			for (int k = 0; k < 22 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Player.Bottom - new Vector2(10f, 6f), 20, 6, k % 3 == 0 ? DustID.Torch : DustID.Smoke, out Dust d)) {
					d.velocity = new Vector2(-way * Main.rand.NextFloat(2f, 9f), -Main.rand.NextFloat(0f, 3.5f));
					d.noGravity = k % 3 == 0;
					d.scale = Main.rand.NextFloat(1.1f, 1.9f);
				}
			}
		}

		/// <summary>Clients: the wearer's head goes into whatever has just met the horns (<see cref="HornClash"/>).</summary>
		internal void Butt(int to) => (butt, buttWay) = (ButtTicks, Math.Sign(to));

		// --- while it lasts ---

		public override void PreUpdateMovement() {
			if (!Ramming) {
				return;
			}
			if (Player.dead || Player.CCed || Player.mount.Active || !Worn) {
				left = 0;
				return;
			}
			float speed = C.RamSpeed * (Done > 0.8f ? 1f - (Done - 0.8f) * 2f : 1f);
			Player.velocity.X = way * speed;
			Player.velocity.Y = Player.velocity.Y > 0f ? Math.Min(Player.velocity.Y, 0.8f) : Player.velocity.Y * 0.6f;
			Player.direction = way;
			Player.fallStart = (int)(Player.position.Y / 16f);
			Player.armorEffectDrawShadow = Player.armorEffectDrawOutlines = true;
			if (Player.whoAmI == Main.myPlayer) {
				BounceRound();
			}
		}

		public override void PostUpdate() {
			click = Math.Max(0, click - 1);
			if (rest > 0) {
				rest--;
				if (Player.whoAmI == Main.myPlayer && rest % RemindTicks == 0 && rest > 0 && !Player.dead && !Player.HasBuff(ModContent.BuffType<HornsWinded>())) {
					Player.AddBuff(ModContent.BuffType<HornsWinded>(), rest);       // death took the icon, not the rest
				}
			}
			if (Ramming) {
				float went = Math.Abs(Player.position.X - Player.oldPosition.X);
				stuck = went < C.RamSpeed * 0.35f && whole - left > 1 ? stuck + 1 : 0;
				if (--left <= 0 || stuck >= 2) {
					left = 0;
					if (Player.whoAmI == Main.myPlayer) {
						Player.velocity.X *= 0.5f;
					}
				}
			}
			float want = Ramming ? way * 0.46f : butt > 0 ? buttWay * 0.34f * MathF.Sin(MathHelper.Pi * butt / ButtTicks) : 0f;
			butt = Math.Max(0, butt - 1);
			lean = MathHelper.Lerp(lean, want, Ramming ? 0.35f : 0.6f);
			if (Math.Abs(lean) > 0.01f) {
				Player.fullRotation = lean * Player.gravDir;
				Player.fullRotationOrigin = new Vector2(Player.width * 0.5f, Player.height * 0.75f);
			}
			else if (lean != 0f) {
				lean = Player.fullRotation = 0f;
			}
			if (!Main.dedServ && Ramming) {
				Lighting.AddLight(Player.Center + new Vector2(way * 26f, -10f), 1.1f, 0.6f, 0.25f);
				for (int k = 0; k < 2 && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(Player.BottomLeft - new Vector2(0f, 6f), Player.width, 6, k == 0 ? DustID.Smoke : DustID.Torch, out Dust d)) {
						d.velocity = new Vector2(-way * 3f, -Main.rand.NextFloat(0.4f, 2.6f));
						d.noGravity = k == 1;
						d.scale = 1.4f;
					}
				}
			}
		}

		public override void UpdateDead() {
			left = butt = 0;
			lean = 0f;
			rest = Math.Max(0, rest - 1);
		}

		/// <summary>The wearer's own client: every shot that touches them on the way goes back.</summary>
		private void BounceRound() {
			Rectangle round = Player.Hitbox;
			round.Inflate(16, 10);
			round.Width += 26;
			round.X -= way > 0 ? 0 : 26;
			int bounced = 0;
			foreach (Projectile shot in Main.ActiveProjectiles) {
				if (bounced >= MostBouncedATick) {
					break;
				}
				if (BouncedShot.CanBounce(shot) && shot.Hitbox.Intersects(round)) {
					bounced++;
					Player.GetModPlayer<RhinoHelmetPlayer>().Bounced(BouncedShot.Bounce(Player, shot, (int)(shot.damage * 2f * Main.GameModeInfo.EnemyDamageMultiplier)));       // as vanilla would have worked it out (BouncedShot.Bounce)
				}
			}
		}

		public override bool CanBeHitByNPC(NPC npc, ref int cooldownSlot) => !Ramming;
	}

	/// <summary>Payback (owner): what the next melee hit does more; it stays until there is one.</summary>
	public sealed class HornPayback : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/Items/Node_HeadFirst";

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
		}

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) => tip = this.GetLocalization("Now").Format(Main.LocalPlayer.GetModPlayer<RhinoHelmetPlayer>().Payback * C.PaybackPercent);
	}

	/// <summary>Beetlemania's anger; how much of it: <see cref="RhinoHelmetPlayer.Anger"/>.</summary>
	public sealed class BeetleAnger : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/Items/Node_Beetlemania";

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			int anger = Main.LocalPlayer.GetModPlayer<RhinoHelmetPlayer>().Anger;
			tip = this.GetLocalization("Now").Format(anger * C.AngerDefense, anger * C.AngerSpeed);
		}
	}

	/// <summary>Kabuto: every attack that lands bounces (<see cref="RhinoHelmetPlayer"/>). Drawn by <see cref="KabutoShellLayer"/>.</summary>
	public sealed class KabutoGuard : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/Items/Node_Kabuto";

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;

		public override void Update(Player player, ref int buffIndex) {
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(player.Center, 0.8f, 0.66f, 0.38f);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(player.Center + Main.rand.NextVector2CircularEdge(38f, 46f), 0, 0, DustID.GoldFlame, out Dust d)) {
				d.velocity = new Vector2(0f, -1.2f);
				d.noGravity = true;
				d.scale = 0.9f;
			}
		}
	}

	/// <summary>The next skill isn't ready.</summary>
	public sealed class HornsWinded : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// The Kabuto's shell (<c>KabutoShell.png</c>: a beetle's two wing cases and the plate behind its head, of light, 3 cells): it closes round the wearer as the skill is used, breathes, flares where something bounces off it (<see
	/// cref="Flare"/>), and opens as it ends. Over the player, added to what is behind it.
	/// </summary>
	public sealed class KabutoShellLayer : PlayerDrawLayer
	{
		private const int Cell = 104, Stride = 106;
		private static readonly int[] flare = new int[Main.maxPlayers + 1], open = new int[Main.maxPlayers + 1];
		private static readonly uint[] seenAt = new uint[Main.maxPlayers + 1];

		/// <summary>Clients: something has just bounced off <paramref name="player"/>.</summary>
		internal static void Flare(Player player) => flare[player.whoAmI] = 12;

		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && drawInfo.drawPlayer.HasBuff(ModContent.BuffType<KabutoGuard>());

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (RhinoSkillSystem.Shell is not Texture2D sheet) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			int me = player.whoAmI, at = player.FindBuffIndex(ModContent.BuffType<KabutoGuard>());
			uint now = Main.GameUpdateCount;
			if (now != seenAt[me]) {
				open[me] = now - seenAt[me] > 3 ? 0 : open[me] + (int)(now - seenAt[me]);
				flare[me] = Math.Max(0, flare[me] - 1);
				seenAt[me] = now;
			}
			int left = me != Main.myPlayer ? C.GuardTicks - open[me] : at >= 0 ? player.buffTime[at] : 0;      // others' buffs have no time of their own here (vanilla sends only which they are): counted from its start
			float shut = MathHelper.SmoothStep(0f, 1f, Math.Min(1f, open[me] / 12f)) * MathHelper.SmoothStep(0f, 1f, Math.Min(1f, left / 14f)), breath = MathF.Sin(now * 0.09f), hot = flare[me] / 12f;
			Vector2 middle = drawInfo.Position + player.Size * 0.5f - Main.screenPosition + new Vector2(0f, -4f);
			Color light = new Color(255, 186, 74, 0) * ((0.55f + 0.06f * breath + 0.5f * hot) * shut), hem = new Color(150, 60, 170, 0) * ((0.24f + 0.4f * hot) * shut);
			for (int side = -1; side <= 1; side += 2) {                       // the wing cases, one on each side: they swing in from above
				float turn = side * (1f - shut) * 0.9f + side * 0.02f * breath;
				Vector2 off = new(side * (10f * (1f - shut) + breath), -14f * (1f - shut));
				Piece(ref drawInfo, sheet, middle + off, 0, turn, side < 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally, light, hem);
			}
			Piece(ref drawInfo, sheet, middle + new Vector2(0f, -10f * (1f - shut)), 1, 0f, SpriteEffects.None, light, hem);
			if (hot > 0f) {
				Piece(ref drawInfo, sheet, middle, 2, 0f, SpriteEffects.None, new Color(255, 250, 230, 0) * (hot * shut), Color.Transparent);
			}
		}

		private static void Piece(ref PlayerDrawSet drawInfo, Texture2D sheet, Vector2 at, int cell, float turn, SpriteEffects flip, Color light, Color hem) {
			Rectangle source = new(0, cell * Stride, Cell, Cell);
			Vector2 origin = new(Cell * 0.5f), spot = new(MathF.Round(at.X), MathF.Round(at.Y));
			if (hem.R > 0) {
				drawInfo.DrawDataCache.Add(new DrawData(sheet, spot, source, hem, turn, origin, 1.06f, flip));
			}
			drawInfo.DrawDataCache.Add(new DrawData(sheet, spot, source, light, turn, origin, 1f, flip));
		}
	}

	/// <summary>The bow wave in front of the horns while they ram (<c>HornCharge.png</c>: a sheet of light, coloured by what the helm has become).</summary>
	public sealed class RhinoRamLayer : PlayerDrawLayer
	{
		private const int Wide = 72, High = 88, Pictures = 4;

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && drawInfo.drawPlayer.GetModPlayer<RhinoSkillPlayer>().Ramming;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (RhinoSkillSystem.Bow is not Texture2D sheet) {
				return;
			}
			Player player = drawInfo.drawPlayer;
			RhinoSkillPlayer ram = player.GetModPlayer<RhinoSkillPlayer>();
			RhinoForm form = C.FormOf(player);
			float seen = MathHelper.Clamp(Math.Min(ram.Done * 6f, (1f - ram.Done) * 5f), 0f, 1f);
			Vector2 at = drawInfo.Position + player.Size * 0.5f + new Vector2(ram.Way * 34f, -4f) - Main.screenPosition;
			Vector2 origin = new(ram.Way > 0 ? Wide - 14f : 14f, High * 0.5f);
			SpriteEffects flip = ram.Way > 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally;
			for (int k = 2; k >= 0; k--) {                                       // three of them, one behind the other
				Rectangle source = new(0, (int)((Main.GameUpdateCount / 2 + k) % Pictures) * (High + 2), Wide, High);
				Vector2 spot = new((int)at.X - ram.Way * 14 * k, (int)at.Y);
				drawInfo.DrawDataCache.Add(new DrawData(sheet, spot, source, (k == 0 ? C.GlowOf(form) : C.HemOf(form)) * (seen * (1f - 0.28f * k)), 0f, origin, 1f + 0.10f * k, flip));
			}
		}
	}

	/// <summary>Owner's client -> server -> the others: a ram begins (who, which way, how long).</summary>
	public sealed class RhinoRamPacket : CogpunkPacket
	{
		public void Send(int player, int way, int ticks, int toClient = -1, int ignoreClient = -1) {
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((sbyte)way);
			packet.Write((byte)ticks);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte(), way = reader.ReadSByte(), ticks = reader.ReadByte();
			if (way is not (1 or -1) || ticks is < 1 or > 60 || !PlayerStateSync.TryAccept(player, sender, out Player p)) {
				return;
			}
			p.GetModPlayer<RhinoSkillPlayer>().Begin(way, ticks);
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, way, ticks, -1, sender);
			}
		}
	}

	/// <summary>What the horns meet on the ram: it goes with the wearer as long as that lasts, strikes everybody once (a worm is one, however many of its segments are in the way), throws whom it can up into the air, and each
	/// counts as an attack that bounced: their own blow goes back into them.</summary>
	public sealed class HornGore : CogpunkProjectile
	{
		private const float Lift = 11f;                            // px a tick, up
		private const byte LiftAfter = 3;

		private readonly int[] worms = new int[8];                 // the owner's: whose segments it has struck (their head's index)
		private readonly byte[] lifted = new byte[Main.maxNPCs];   // the server's (alone, the player's): how long ago it met whom, until it throws them up
		private int known;

		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/Items/BouncedShot";

		public override bool? CanHitNPC(NPC target) => target.realLife >= 0 && (known == worms.Length || Array.IndexOf(worms, target.realLife, 0, known) >= 0) ? false : null;

		public override void SetDefaults() {
			Projectile.width = 60;
			Projectile.height = 60;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.timeLeft = 70;
			Projectile.hide = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			RhinoSkillPlayer ram = owner.GetModPlayer<RhinoSkillPlayer>();
			if (!owner.active || owner.dead || !ram.Ramming && Projectile.localAI[0]++ > (Projectile.owner == Main.myPlayer ? 0 : 20)) {
				Projectile.Kill();
				return;
			}
			Projectile.Center = owner.Center + new Vector2(Math.Sign(Projectile.velocity.X) * 16f, 0f);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			foreach (NPC npc in Main.ActiveNPCs) {                  // where enemies fly is the server's to say
				ref byte since = ref lifted[npc.whoAmI];
				if (since is > 0 and < LiftAfter) {
					if (++since == LiftAfter) {
						Up(npc);
					}
				}
				else if (since == 0 && npc.knockBackResist > 0f && npc.realLife < 0 && npc.CanBeChasedBy(Projectile) && npc.Hitbox.Intersects(Projectile.Hitbox)) {
					since = 1;
				}
			}
		}

		/// <summary>A moment after the strike: a strike throws whoever has much life left hardly at all, and sets their speed as it does (decompiled <c>NPC.StrikeNPC</c>).</summary>
		private void Up(NPC npc) {
			npc.velocity = new Vector2(Math.Sign(Projectile.velocity.X) * 5f, -Lift) * MathHelper.Clamp(npc.knockBackResist * 1.3f, 0.45f, 1f);
			npc.netUpdate = true;
		}

		public override void OnKill(int timeLeft) {
			for (int k = 0; k < lifted.Length && Main.netMode != NetmodeID.MultiplayerClient; k++) {
				if (lifted[k] is > 0 and < LiftAfter && Main.npc[k].active) {
					Up(Main.npc[k]);
				}
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => modifiers.HitDirectionOverride = Math.Sign(Projectile.velocity.X);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			if (target.realLife >= 0 && known < worms.Length) {
				worms[known++] = target.realLife;
			}
			RhinoHelmetPlayer helm = Main.player[Projectile.owner].GetModPlayer<RhinoHelmetPlayer>();
			if (target.damage > 0 && target.active && target.life > 0) {
				helm.Clash(target, target.damage, 0f);                // the ram has thrown them already
			}
			else {
				helm.Bounced(new Vector2(Math.Sign(Projectile.velocity.X), 0f));
			}
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}
}

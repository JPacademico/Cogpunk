using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.DisposalFacility.NPCs.RoubaBrisaFaceRigData;

namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>
	/// A player with a <see cref="RoubaBrisa"/> on their face is not their own (the owner's client, whose controls the others and the server follow): it runs them at the
	/// nearest other player, or, when there is none, at the nearest enemy, over walls and through the air, and swings or fires whatever weapon they carry at them. They
	/// can't drink, mount, hook or use anything else; the menus, the map and the chat stay theirs. When it is over they have their own weapon in hand again, and
	/// nothing can take them for <see cref="SafeTicks"/> ticks.
	/// </summary>
	public sealed class BreathStolen : ModPlayer
	{
		public const int SafeTicks = 10 * 60, AskTicks = 45;
		public const float PreyRange = 100f * 16f, FoeRange = 60f * 16f, StrikeRange = 34f * 16f;

		private int safe, asked, clock, ownSlot = -1, wander = 1, mouseX, mouseY;
		private bool held, aimed;
		private Entity prey;

		public bool CanBeTaken => safe <= 0 && asked <= 0 && !held && !Player.GetModPlayer<BlobVictim>().Held;

		internal void Asked() => asked = AskTicks;

		public override void UpdateDead() {
			held = false;
			ownSlot = -1;
		}

		public override void PreUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (safe > 0) {
				safe--;
			}
			if (asked > 0) {
				asked--;
			}
			bool now = RoubaBrisa.Holding(Player.whoAmI, out _);
			if (held && !now) {
				safe = SafeTicks;
			}
			held = now;
			if (!held && ownSlot >= 0 && Player.itemAnimation == 0) {
				Player.selectedItem = ownSlot;
				ownSlot = -1;
			}
		}

		public override void SetControls() {
			if (!held || Player.whoAmI != Main.myPlayer) {
				return;
			}
			clock++;
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = Player.controlJump = false;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
			Player.controlQuickHeal = Player.controlQuickMana = false;
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			if (clock % 15 == 1 || prey is not { active: true }) {
				prey = Nearest();
			}
			if (clock % 90 == 0 && prey == null) {
				wander = -wander;                                    // nobody about: it paces them up and down
			}
			Vector2 to = prey != null ? prey.Center - Player.Center : new Vector2(wander * 300f, 0f);
			if (Math.Abs(to.X) > 30f) {
				Player.controlRight = to.X > 0f;
				Player.controlLeft = !Player.controlRight;
			}
			bool blocked = Math.Abs(Player.velocity.X) < 0.5f && Math.Abs(to.X) > 30f, up = to.Y < -70f;
			Player.controlJump = (blocked || up || clock / 40 % 4 == 0) && clock % 26 > 3;       // held a while, let go, again
			Player.controlDown = to.Y > 90f && Player.velocity.Y == 0f && clock % 20 < 6;
			if (prey == null || to.LengthSquared() > StrikeRange * StrikeRange) {
				return;
			}
			if (Player.itemAnimation == 0 && !Weapon(Player.HeldItem)) {
				for (int k = 0; k < 10; k++) {
					if (Weapon(Player.inventory[k])) {
						if (ownSlot < 0) {
							ownSlot = Player.selectedItem;
						}
						Player.selectedItem = k;
						break;
					}
				}
			}
			if (Weapon(Player.HeldItem)) {
				Player.controlUseItem = Player.HeldItem.autoReuse || Player.HeldItem.channel || Player.itemAnimation > 0 || clock % 4 < 2;
				Player.releaseUseItem |= clock % 4 >= 2;
			}
		}

		private static bool Weapon(Item item) => item != null && !item.IsAir && item.damage > 0 && item.useStyle != ItemUseStyleID.None && !item.consumable && item.ammo == AmmoID.None
			&& item.pick == 0 && item.axe == 0 && item.hammer == 0;

		/// <summary>The nearest other player it can reach; without one, the nearest enemy.</summary>
		private Entity Nearest() {
			Entity best = null;
			float near = PreyRange * PreyRange;
			foreach (Player other in Main.ActivePlayers) {
				float d = Vector2.DistanceSquared(other.Center, Player.Center);
				if (other.whoAmI != Player.whoAmI && !other.dead && !other.ghost && d < near) {
					near = d;
					best = other;
				}
			}
			if (best != null) {
				return best;
			}
			near = FoeRange * FoeRange;
			foreach (NPC npc in Main.ActiveNPCs) {
				float d = Vector2.DistanceSquared(npc.Center, Player.Center);
				if (npc.CanBeChasedBy() && npc.ModNPC is not RoubaBrisa && d < near) {
					near = d;
					best = npc;
				}
			}
			return best;
		}

		/// <summary>While an item is worked out the cursor is on the prey; right after, it is the player's again (the menus never see it moved).</summary>
		public override bool PreItemCheck() {
			if (held && prey is { active: true } && Player.whoAmI == Main.myPlayer && MathSafety.IsFinite(prey.Center)) {
				mouseX = Main.mouseX;
				mouseY = Main.mouseY;
				Vector2 at = prey.Center - Main.screenPosition;
				Main.mouseX = (int)MathHelper.Clamp(at.X, -4000f, 8000f);
				Main.mouseY = (int)MathHelper.Clamp(Player.gravDir >= 0f ? at.Y : Main.screenHeight - at.Y, -4000f, 8000f);
				aimed = true;
			}
			return true;
		}

		public override void PostItemCheck() {
			if (aimed) {
				Main.mouseX = mouseX;
				Main.mouseY = mouseY;
				aimed = false;
			}
		}

		// what is on a face takes the blow that lands on it: a shot or a swing that touches it never goes through to the player under it

		public override bool CanHitPvpWithProj(Projectile proj, Player target) => !(RoubaBrisa.Holding(target.whoAmI, out NPC brisa) && proj.Colliding(proj.Hitbox, brisa.Hitbox));

		public override bool CanHitPvp(Item item, Player target) => !(RoubaBrisa.Holding(target.whoAmI, out NPC brisa) && StolenPvp.Swing.Intersects(brisa.Hitbox));
	}

	/// <summary>
	/// Who can hurt whom while a <see cref="RoubaBrisa"/> has somebody (user: "during this time the player can damage and be damaged by other players"): that player and
	/// everyone else, both ways, whatever their teams and their PvP switches say; everyone else among themselves as before. Vanilla asks for two players' <c>hostile</c>
	/// flags and teams in three places (decompiled): where a client works out its own shots' hits (<c>Projectile.Damage</c>), its own swings' (<c>Player.ItemCheck_MeleeHitPVP</c>)
	/// and where the server lets a blow through (message 117). Each is given the flags it needs for the length of the call and they are put back at once, so
	/// nobody's switch, name colour or team ever changes. If one of these can't be hooked, only that way of being hurt is lost.
	/// </summary>
	public sealed class StolenPvp : ModSystem
	{
		private const int HurtMessage = 117;
		private static readonly bool[] hostile = new bool[Main.maxPlayers + 1];
		private static readonly int[] team = new int[Main.maxPlayers + 1];

		/// <summary>The swing being worked out now (<see cref="BreathStolen.CanHitPvp"/>).</summary>
		internal static Rectangle Swing { get; private set; }

		public override void Load() {
			try {
				On_Projectile.Damage += ShotHits;
				On_Player.ItemCheck_MeleeHitPVP += SwingHits;
				On_MessageBuffer.GetData += Message;
			}
			catch (Exception e) {
				SafeLog.Error("StolenPvp.Hooks", e);
			}
		}

		/// <summary>Sets the flags as <paramref name="me"/>'s hits need them; false when nobody is held (nothing changed).</summary>
		private static bool Open(int me) {
			if (!RoubaBrisa.AnyHeld || me < 0 || me >= Main.maxPlayers) {
				return false;
			}
			bool mine = RoubaBrisa.Holding(me, out _), own = Main.player[me].hostile, any = mine;
			int side = Main.player[me].team;
			for (int k = 0; k < Main.maxPlayers; k++) {
				Player p = Main.player[k];
				hostile[k] = p.hostile;
				team[k] = p.team;
				if (k == me || !p.active) {
					continue;
				}
				bool held = RoubaBrisa.Holding(k, out _);
				any |= held;
				p.hostile = mine || held || own && p.hostile && (side == 0 || side != p.team);
				p.team = 0;
			}
			Main.player[me].hostile = any || own;
			Main.player[me].team = 0;
			return true;
		}

		private static void Close() {
			for (int k = 0; k < Main.maxPlayers; k++) {
				Main.player[k].hostile = hostile[k];
				Main.player[k].team = team[k];
			}
		}

		private static void ShotHits(On_Projectile.orig_Damage orig, Projectile self) {
			if (!RoubaBrisa.AnyHeld || self.owner != Main.myPlayer || !self.friendly || !Open(self.owner)) {
				orig(self);
				return;
			}
			try {
				orig(self);
			}
			finally {
				Close();
			}
		}

		private static void SwingHits(On_Player.orig_ItemCheck_MeleeHitPVP orig, Player self, Item sItem, Rectangle itemRectangle, int damage, float knockBack) {
			if (!RoubaBrisa.AnyHeld || self.whoAmI != Main.myPlayer || !Open(self.whoAmI)) {
				orig(self, sItem, itemRectangle, damage, knockBack);
				return;
			}
			Swing = itemRectangle;
			try {
				orig(self, sItem, itemRectangle, damage, knockBack);
			}
			finally {
				Swing = Rectangle.Empty;
				Close();
			}
		}

		/// <summary>The server: a blow between two players of whom one is held goes through (the message's first byte is its kind, the next whom it hits, or 255 and then
		/// whom).</summary>
		private static void Message(On_MessageBuffer.orig_GetData orig, MessageBuffer self, int start, int length, out int messageType) {
			int from = self.whoAmI, to = -1;
			if (Main.netMode == NetmodeID.Server && RoubaBrisa.AnyHeld && length > 2 && start >= 0 && start + 2 < self.readBuffer.Length && self.readBuffer[start] == HurtMessage) {
				to = self.readBuffer[start + 1] == byte.MaxValue ? self.readBuffer[start + 2] : self.readBuffer[start + 1];
			}
			if (to < 0 || to >= Main.maxPlayers || from < 0 || from >= Main.maxPlayers || !RoubaBrisa.Holding(from, out _) && !RoubaBrisa.Holding(to, out _)) {
				orig(self, start, length, out messageType);
				return;
			}
			bool a = Main.player[from].hostile, b = Main.player[to].hostile;
			Main.player[from].hostile = Main.player[to].hostile = true;
			try {
				orig(self, start, length, out messageType);
			}
			finally {
				Main.player[from].hostile = a;
				Main.player[to].hostile = b;
			}
		}
	}

	/// <summary>It, on the face it holds: over the head and what is worn on it, moving with the head's bob.</summary>
	public sealed class RoubaBrisaFaceLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> sheet, glow;

		public override void Load() {
			sheet = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/NPCs/RoubaBrisa_Face");
			glow = DepthLayers.RequestOptional("Cogpunk/Content/DisposalFacility/NPCs/RoubaBrisa_Face_Glow");
		}

		public override void Unload() => sheet = glow = null;

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.FinchNest);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.drawPlayer.dead && RoubaBrisa.Holding(drawInfo.drawPlayer.whoAmI, out _);

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (sheet?.IsLoaded != true || !RoubaBrisa.Holding(player.whoAmI, out NPC brisa)) {
				return;
			}
			int beat = (int)brisa.ai[1] / 5 % R.HoldFrames, bob = Math.Clamp(player.bodyFrame.Y / Math.Max(1, player.bodyFrame.Height), 0, Main.OffsetsPlayerHeadgear.Length - 1);
			bool flip = player.direction > 0, under = player.gravDir < 0f;
			Vector2 face = drawInfo.Position + new Vector2(player.width * 0.5f, under ? player.height - RoubaBrisa.HeadDrop : RoubaBrisa.HeadDrop);
			face.Y += (Main.OffsetsPlayerHeadgear[bob].Y - 2f) * (under ? -1f : 1f);
			face += player.headPosition - Main.screenPosition;
			Rectangle source = new(0, beat * (R.CellHeight + 2), R.CellWidth, R.CellHeight);
			Vector2 origin = new(flip ? R.CellWidth - R.OriginX : R.OriginX, under ? R.CellHeight - R.OriginY : R.OriginY);
			SpriteEffects effects = (flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (under ? SpriteEffects.FlipVertically : SpriteEffects.None);
			Vector2 at = new((int)face.X, (int)face.Y);
			drawInfo.DrawDataCache.Add(new DrawData(sheet.Value, at, source, Color.Lerp(drawInfo.colorArmorHead, Color.White, 0.2f), player.headRotation, origin, 1f, effects));
			if (glow?.IsLoaded == true) {
				drawInfo.DrawDataCache.Add(new DrawData(glow.Value, at, source, Color.White, player.headRotation, origin, 1f, effects));
			}
		}
	}
}

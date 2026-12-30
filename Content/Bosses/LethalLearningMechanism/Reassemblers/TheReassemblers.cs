using System;
using System.IO;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers
{
	/// <summary>
	/// The Reassemblers, an artifact accessory (0.92.0, user: "add a new artifact accessory called "The Reassemblers" that should have a 50% chance to drop from the Lethal Learning Mechanism duplicate (if
	/// players manage to kill the duplicate before the actual boss). This accessory should give the equiped player 2 mechanical arms (exactly like the boss tentacles) that extend block placing and mining
	/// range and also attack enemies spearing them (scales with all damage classes). i will give the artifact node chain on future updates. Ensure cool design and animations like the boss tentacles wire
	/// claws").
	/// <para><see cref="ReassemblersPlayer"/> finds them something to do; <see cref="ReassemblerSpear"/> is what a claw does to an enemy; <see cref="ReassemblerArms"/> moves and draws them. The duplicate
	/// drops it (<see cref="LethalLearningMechanismCopy.ModifyNPCLoot"/>).</para>
	/// </summary>
	[AutoloadEquip(EquipType.Back)]
	public class TheReassemblers : CogpunkItem
	{
		/// <summary>Tiles further to place, mine and reach, each way (vanilla's Extendo Grip: 3 and 2; they add up).</summary>
		public const int Tiles = 5;
		/// <summary>D3 rule 11 (docs/balance/accessories.csv): held against the Volatile Gelatin, 65 damage every 41 ticks. 0.93.0 (user: "reduce the damage to 55 and make so they cant crit"): 55, it was 60 and
		/// 8%.</summary>
		public const int Damage = 55, Every = 24;
		public const float Knockback = 4f;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(Tiles, Damage);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 38;
			Item.height = 34;
			Item.accessory = true;
			Item.value = Item.sellPrice(gold: 12);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			ReassemblersPlayer arms = player.GetModPlayer<ReassemblersPlayer>();
			arms.Worn = true;
			arms.Seen |= !hideVisual;
			if (player.whoAmI == Main.myPlayer) {                      // vanilla's reach is the local player's alone (decompiled Player.ResetEffects)
				Player.tileRangeX += Tiles;
				Player.tileRangeY += Tiles;
			}
		}

		public override void UpdateVanity(Player player) => player.GetModPlayer<ReassemblersPlayer>().Seen = true;

		/// <summary>A strike's damage: every damage bonus its wearer has, of whatever class, each counted once (user: "scales with all damage classes").</summary>
		public static int DamageOf(Player player) {
			StatModifier all = StatModifier.Default;
			for (int k = 0; k < DamageClassLoader.DamageClassCount; k++) {
				DamageClass kind = DamageClassLoader.GetDamageClass(k);
				if (kind != null) {
					all = all.CombineWith(player.GetDamage(kind));         // the class's own bonus, without what it inherits: that is counted where it is from
				}
			}
			float damage = all.ApplyTo(Damage);
			return float.IsFinite(damage) ? (int)Math.Clamp(damage, 1f, 1_000_000f) : Damage;
		}
	}

	/// <summary>
	/// The arms on one player. Only the owner's client decides: every <see cref="TheReassemblers.Every"/> ticks one of the two, by turns, goes for the nearest enemy as far off as they can place a block
	/// (<see cref="Reach"/>; 0.93.0, user: "Reduce the attacking range to match the block placing range so it soes not look like its stretching too much") that they see (a projectile, so everybody has it).
	/// And while they mine or build further than their own hands reach (<see cref="Work"/>; "make so their building and mining animation only is used when the extra range it gives is being used"), an arm is
	/// at that tile, which the others are told (<see cref="ReassemblerWorkPacket"/>).
	/// </summary>
	public sealed class ReassemblersPlayer : ModPlayer
	{
		private const int LookTicks = 6;                             // nobody there: how soon they look again
		private const int TellTicks = 8;                             // a new tile is told at most this often

		/// <summary>Worn where it works; to be seen (there or as vanity). This tick's.</summary>
		internal bool Worn, Seen;
		internal readonly ReassemblerArms Arms = new();
		private int wait, next, tell;
		private Point tile = new(-1, -1), told = new(-1, -1);

		/// <summary>The tile an arm is at now, or (-1, -1).</summary>
		internal Point Tile => tile;

		/// <summary>The owner's client: how many tiles off they place a block, each way (vanilla's own numbers, whatever else adds to them).</summary>
		internal static Point Reach(Player player) => new(Math.Clamp(Player.tileRangeX + player.blockRange, 1, 60), Math.Clamp(Player.tileRangeY + player.blockRange, 1, 60));

		/// <summary>Where a tile must lie for them to reach it from here with <paramref name="x"/> and <paramref name="y"/> tiles (decompiled <c>Player.IsInTileInteractionRange</c>'s sums), in px.</summary>
		internal static Rectangle Around(Player player, int x, int y) => new((int)player.position.X - x * 16, (int)player.position.Y - y * 16, player.width + 2 * x * 16, player.height + (2 * y - 1) * 16);

		public override void ResetEffects() => Worn = Seen = false;

		public override void UpdateDead() {
			wait = 0;
			Arms.Forget();
		}

		public override void PostUpdate() {
			if (Player.whoAmI == Main.myPlayer && !Main.dedServ) {
				Work();
				if (Worn) {
					Attack();
				}
			}
			if (Main.dedServ) {
				return;
			}
			if (Seen || Worn) {
				Arms.Tick(Player, Working ? tile : new Point(-1, -1), Seen, Player.HeldItem.createWall > WallID.None);
			}
			else {
				Arms.Forget();
			}
		}

		/// <summary>On every client: they are using something that mines or builds (their item and its use are synced by the game).</summary>
		private bool Working => Worn && tile.X >= 0 && Player.itemAnimation > 0 && Builds(Player.HeldItem);

		private static bool Builds(Item item) => item is { IsAir: false } && (item.pick > 0 || item.axe > 0 || item.hammer > 0 || item.createTile >= TileID.Dirt || item.createWall > WallID.None);

		/// <summary>Owner: which tile it is that they work on, if it is one that only the arms reach: within their reach, and not within what it would be without these.</summary>
		private void Work() {
			tell = Math.Max(0, tell - 1);
			Point at = new(-1, -1);
			if (Worn && Player.itemAnimation > 0 && Builds(Player.HeldItem)) {
				Point aim = new(Player.tileTargetX, Player.tileTargetY), reach = Reach(Player), place = new(aim.X * 16 + 8, aim.Y * 16 + 8);
				int more = Player.HeldItem.tileBoost;
				if (TileSafety.InWorld(aim.X, aim.Y, 1) && Around(Player, reach.X + more, reach.Y + more).Contains(place)
					&& !Around(Player, reach.X + more - TheReassemblers.Tiles, reach.Y + more - TheReassemblers.Tiles).Contains(place)) {
					at = aim;
				}
			}
			tile = at;
			if (tile != told && tell == 0) {
				told = tile;
				tell = TellTicks;
				ModContent.GetInstance<ReassemblerWorkPacket>().Send(Player.whoAmI, tile);
			}
		}

		internal void Hear(Point at) => tile = at;

		/// <summary>Owner: is there somebody to spear, and an arm free?</summary>
		internal void Attack() {
			if (--wait > 0 || Player.dead || Player.CCed || Player.ghost) {
				return;
			}
			Point reach = Reach(Player);
			NPC target = Nearest(Around(Player, reach.X, reach.Y));
			if (target == null) {
				wait = LookTicks;
				return;
			}
			int type = ModContent.ProjectileType<ReassemblerSpear>();
			next ^= 1;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.owner == Player.whoAmI && p.type == type && (int)p.ai[1] == next) {
					wait = 1;                                              // that arm isn't back yet
					next ^= 1;
					return;
				}
			}
			wait = TheReassemblers.Every;
			Vector2 from = ReassemblerArms.Resting(Player, next);
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("Cogpunk:TheReassemblers"), from, Vector2.Zero, type, TheReassemblers.DamageOf(Player), TheReassemblers.Knockback, out _, Player.whoAmI, target.whoAmI, next,
				ReassemblerSpear.Pack(reach));
		}

		private NPC Nearest(Rectangle within) {
			NPC best = null;
			float near = float.MaxValue;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy() || !within.Intersects(npc.Hitbox)) {
					continue;
				}
				float far = Vector2.DistanceSquared(Vector2.Clamp(Player.Center, npc.TopLeft, npc.BottomRight), Player.Center);
				if (far < near && Collision.CanHitLine(Player.position, Player.width, Player.height, npc.position, npc.width, npc.height)) {
					near = far;
					best = npc;
				}
			}
			return best;
		}
	}

	/// <summary>The tile a player's arm works at, or (-1, -1) none; client -> server (its own player only) -> the other clients. Only a look hangs on it.</summary>
	public sealed class ReassemblerWorkPacket : CogpunkPacket
	{
		public void Send(int player, Point tile, int toClient = -1, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((short)tile.X);
			packet.Write((short)tile.Y);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			Point tile = new(reader.ReadInt16(), reader.ReadInt16());
			if (!PlayerStateSync.TryAccept(player, sender, out Player p) || tile != new Point(-1, -1) && !TileSafety.InWorld(tile.X, tile.Y, 1)) {
				return;
			}
			p.GetModPlayer<ReassemblersPlayer>().Hear(tile);
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, tile, -1, sender);
			}
		}
	}
}

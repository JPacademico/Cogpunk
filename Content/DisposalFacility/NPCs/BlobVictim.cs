using System;
using Cogpunk.Content.Bosses.Bezorro;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>
	/// A player in the <see cref="Blob"/> (0.79.0, user: "traps the player inside him on contact (grab attack) dealing continuous damage, the player can still attack and
	/// damage him from the inside"): they hang where it has them (<see cref="Blob.Seat"/>, on every side from its synced state), can't walk, jump, hook, mount or leave by any
	/// mirror, but whatever they hold works, and so do their potions. It eats them bite by bite (<see cref="Blob.Digest"/>), armor or no armor, and stains them (<see
	/// cref="CorrosiveStain"/>); their own client works that out, which owns their life, and nothing else reaches them. When it throws them out nothing hurts them for a second and it
	/// can't take them again for <see cref="SafeTicks"/>.
	/// </summary>
	public sealed class BlobVictim : ModPlayer
	{
		public const int SafeTicks = 4 * 60, AskTicks = 45, ImmuneTicks = 60, PullTicks = 12;
		public const float ThrowSide = 5.5f, ThrowUp = 10.5f;

		private int safe, asked, inside;
		private float owed;

		/// <summary>It has them (every side).</summary>
		public bool Held { get; private set; }

		/// <summary>The player's own client: it may take them now.</summary>
		public bool CanBeTaken => safe <= 0 && asked <= 0 && !Held;

		/// <summary>The player's own client: it has let go of them not long ago, and its touch only burns.</summary>
		public bool Spared => safe > 0;

		internal void Asked() => asked = AskTicks;

		public override void UpdateDead() => Forget();

		public override void OnRespawn() {
			Forget();
			safe = asked = 0;
		}

		private void Forget() {
			if (Held) {
				Player.fullRotation = 0f;
			}
			Held = false;
			inside = 0;
			owed = 0f;
		}

		public override void PreUpdate() {
			if (safe > 0) {
				safe--;
			}
			if (asked > 0) {
				asked--;
			}
		}

		/// <summary>Everything but their hands and their potions.</summary>
		public override void SetControls() {
			if (Held) {
				Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = Player.controlJump = false;
				Player.controlUseTile = Player.controlHook = Player.controlMount = false;
			}
		}

		public override void PreUpdateMovement() {
			if (Held) {
				Player.velocity = Vector2.Zero;
			}
		}

		public override void PostUpdate() {
			Carry();
			if (Held) {
				inside++;
				Eaten();
			}
		}

		/// <summary>Every side, in the player's tick and again at the end of its own.</summary>
		internal void Carry() {
			if (Player.dead || !Blob.Holding(Player.whoAmI, out Blob blob)) {
				if (Held) {
					LetGo();
				}
				return;
			}
			Held = true;
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.RemoveAllGrapplingHooks();
			Player.gravDir = 1f;
			Vector2 seat = blob.Seat;
			Player.Center = inside < PullTicks ? Vector2.Lerp(Player.Center, seat, 0.22f) : seat;      // drawn in, then held
			Player.velocity = Vector2.Zero;
			Player.fallStart = Player.fallStart2 = (int)(Player.position.Y / 16f);
			Player.gfxOffY = 0f;
			Player.fullRotationOrigin = Player.Size * 0.5f;
			Player.fullRotation = 0.12f * MathF.Sin(inside * 0.07f);
		}

		/// <summary>Out of the top of it, to the side where there is room; dead under them, they just fall.</summary>
		private void LetGo() {
			Forget();
			if (Player.dead || Player.whoAmI != Main.myPlayer) {
				return;
			}
			for (int k = 0; k < 30 && Collision.SolidCollision(Player.position, Player.width, Player.height); k++) {
				Player.position.Y -= 8f;
			}
			float side = Player.direction;
			if (!Collision.CanHit(Player.position, Player.width, Player.height, Player.position + new Vector2(side * 90f, -50f), Player.width, Player.height)) {
				side = -side;
			}
			Player.velocity = new Vector2(side * ThrowSide, -ThrowUp);
			Player.fallStart = (int)(Player.position.Y / 16f);
			Player.immune = true;
			Player.immuneTime = Math.Max(Player.immuneTime, ImmuneTicks);
			safe = SafeTicks;
			asked = 0;
		}

		/// <summary>One bite every <see cref="Blob.DigestEvery"/> ticks, as hard as the world is (its touch says how hard: <c>defDamage</c>). Everybody sees the number; only their own
		/// client takes the life.</summary>
		private void Eaten() {
			bool mine = Player.whoAmI == Main.myPlayer;
			if (mine && inside % 20 == 1) {
				CorrosiveStain.Give(Player);
			}
			if (inside % Blob.DigestEvery != 0 || !Blob.Holding(Player.whoAmI, out Blob blob)) {
				return;
			}
			owed += Blob.Digest * (blob.NPC.defDamage / (float)Blob.ContactDamage);
			int bite = (int)owed;
			owed -= bite;
			if (bite <= 0) {
				return;
			}
			if (!Main.dedServ) {
				CombatText.NewText(Player.Hitbox, CombatText.LifeRegen, bite, dramatic: false, dot: true);
				if (inside % (Blob.DigestEvery * 2) == 0) {
					SoundEngine.PlaySound(SoundID.LiquidsWaterLava with { Pitch = 0.4f, Volume = 0.35f, MaxInstances = 2 }, Player.Center);
				}
			}
			if (!mine || Player.creativeGodMode) {
				return;
			}
			Player.statLife -= bite;
			Player.lifeRegenTime = 0f;
			if (Player.statLife <= 0) {
				Player.statLife = 0;
				Player.KillMe(PlayerDeathReason.ByCustomReason(NetworkText.FromKey("Mods.Cogpunk.DisposalFacility.DeathBlob", Player.name)), 10.0, 0);
			}
		}

		/// <summary>In it, nothing but it reaches them.</summary>
		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) => Held;

		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (Held && drawInfo.shadow == 0f && Main.rand.NextBool(7) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(Player.Top + new Vector2(Main.rand.NextFloat(-6f, 6f), 8f), new Vector2(Main.rand.NextFloat(-0.2f, 0.2f), -0.7f));      // their breath
			}
		}
	}

	/// <summary>No mirror, potion, conch or rod takes anybody out of it.</summary>
	public sealed class BlobWaysOut : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => BezorroArenaItems.IsWayOut(entity.type);

		public override bool CanUseItem(Item item, Player player) => !player.GetModPlayer<BlobVictim>().Held;
	}
}

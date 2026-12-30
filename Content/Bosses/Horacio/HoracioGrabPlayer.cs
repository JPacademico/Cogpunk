using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Horacio
{
	/// <summary>
	/// Horacio's side of each player (0.58.0).
	/// <para><b>The grab</b> (user: "jumps to grab them in the air sometimes (if a player is grabbed he should slam the player on
	/// the ground doing heavy damage)"): the server catches a player in his reaching hands and syncs who (<c>Horacio.grabbed</c>);
	/// that player's own client, which owns its position (vanilla syncs it from there), pins itself to his hands every tick from
	/// the synced fight state (<see cref="Horacio.TryGetHold"/>: overhead as he falls, then the ground before him at the slam's
	/// impact), with its controls held (no items, hooks or mounts: no escape mid-slam) and its fall forgotten; the slam's hit
	/// is struck on that client too (<c>Horacio.SlamHeld</c>). Nobody else is ever moved.</para>
	/// <para><b>The shield</b> (user: "he should gain 500 shield every time he hits an player"): every hit a player takes is
	/// replayed on the server (decompiled <c>MessageBuffer</c> case 117 calls <c>Player.Hurt(info, quiet: true)</c>, which runs
	/// <c>OnHurt</c>), so the server (or singleplayer) sees each of his hits once, from its source (his body, the slam, or one of
	/// his projectiles), and gives him the shield there.</para>
	/// </summary>
	public sealed class HoracioGrabPlayer : ModPlayer
	{
		private bool held;

		private bool Held(out Vector2 at, out bool ground) {
			at = Vector2.Zero;
			ground = false;
			return Player.whoAmI == Main.myPlayer && Horacio.HoldFor(Player.whoAmI, out at, out ground);
		}

		public override void SetControls() {
			held = Held(out _, out _);
			if (!held) {
				return;
			}
			GrabAttack.Hold(Player);                                        // nothing but the slam hurts them (0.88.0: until then his own shockwaves and fel fire did)
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = false;
			Player.controlJump = Player.controlUseItem = Player.controlUseTile = Player.controlHook = false;
			Player.controlMount = Player.controlThrow = Player.controlSmart = false;
		}

		public override void PreUpdateMovement() {
			if (held) {
				Player.velocity = Vector2.Zero;
			}
		}

		public override void PostUpdate() {
			if (!Held(out Vector2 at, out bool ground)) {
				held = false;
				return;
			}
			held = true;
			GrabAttack.Hold(Player);
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.RemoveAllGrapplingHooks();
			if (ground) {
				Player.Bottom = at;
			}
			else {
				Player.Center = at;
			}
			Player.velocity = Vector2.Zero;
			Player.fallStart = (int)(Player.position.Y / 16f);           // carried, not falling: no fall damage after
			Player.gfxOffY = 0f;
		}

		public override void OnHurt(Player.HurtInfo info) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				Horacio.CreditHit(info.DamageSource);
			}
		}
	}
}

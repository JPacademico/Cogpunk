using System;
using Cogpunk.Content.Secrets.Nagas;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>
	/// Bezorro's cinematics (the server decides; every client plays them from the synced phase and timer):
	/// <list type="bullet">
	/// <item><b>The intro</b> (user: "his intro should be two nagas comming from a rift portal (cool effect) to attack the player
	/// but then bezorro comes with a very quick anime slash (cool effect) that kills both nagas then the battle starts"): a rift
	/// tears open on the far side of the arena; a Naga Raider and then a Naga Mage come through it (real Nagas, their own AI,
	/// marked as heralds: no loot, no banner count) and go for the intruder; the rift flares, and Bezorro is through both in
	/// one stroke, standing past them with his blade out while the world slows; he sheathes, the click, and they fall apart.
	/// Then the rift closes and his name is shown. Nobody can be hurt meanwhile (<see cref="BezorroIntroPlayer"/>).</item>
	/// <item><b>Leaving</b>: nobody left to fight in the arena, he sheathes and steps back into a rift.</item>
	/// <item><b>The death</b> (0.70.0): he totters, raises one last guard that his arms can't hold, plants the sword and kneels on it, bows his head;
	/// the ruins' light cracks his armor from inside, plate after plate lifts off and burns away, and his helmet drops to the floor (the first time in
	/// a world it stays: <see cref="Items.RhinoHelmet"/>).</item>
	/// </list>
	/// </summary>
	public partial class Bezorro
	{
		private void RunIntro() {
			int t = (int)Timer;
			NPC.velocity = Vector2.Zero;
			NPC.noGravity = true;
			if (IsAuthority) {
				if (t == IntroNaga1) {
					SpawnHerald(0, ModContent.NPCType<NagaRaider>());
				}
				else if (t == IntroNaga2) {
					SpawnHerald(1, ModContent.NPCType<NagaMage>());
				}
				else if (t == IntroSlash) {
					IntroCut();
				}
				else if (t == IntroKill) {
					KillHeralds();
				}
				if (t >= IntroTicks) {
					hidden = false;
					KillHeralds();
					Settle();
					NPC.netUpdate = true;
					ChangeState((int)Phase.Idle);
					return;
				}
			}
			if (!hidden && t >= IntroKill && TargetPlayer != null) {
				Face(TargetPlayer.Center);
			}
		}

		/// <summary>Server: a Naga through the rift, marked as a herald (it drops nothing: <see cref="NagaBase.Herald"/>).</summary>
		private void SpawnHerald(int slot, int type) {
			int x = (int)riftPos.X + (slot == 0 ? 0 : NPC.direction * -12);
			if (!SafeSpawn.TryNewNPC(NPC.GetSource_FromAI(), x, (int)riftPos.Y, type, out NPC naga, target: NPC.target)) {
				heralds[slot] = -1;
				return;
			}
			if (naga.ModNPC is NagaBase herald) {
				herald.Herald = true;
			}
			heralds[slot] = naga.whoAmI;
		}

		private NPC Herald(int slot) {
			int i = heralds[slot];
			if (i < 0 || i >= Main.maxNPCs) {
				return null;
			}
			NPC n = Main.npc[i];
			return n.active && n.ModNPC is NagaBase { Herald: true } ? n : null;
		}

		/// <summary>Server: the stroke: from the rift through both Nagas (the nearer first) and on towards the intruder; he stands at
		/// its end, on the floor, his back to them (synced; the stroke is the path every client draws).</summary>
		private void IntroCut() {
			Vector2 start = riftPos - new Vector2(0f, NPC.height * 0.5f + 8f);
			NPC a = Herald(0), b = Herald(1);
			if (a != null && b != null && Vector2.DistanceSquared(start, b.Center) < Vector2.DistanceSquared(start, a.Center)) {
				(a, b) = (b, a);
			}
			pathCount = 0;
			path[pathCount++] = start;
			if (a != null) {
				path[pathCount++] = a.Center;
			}
			if (b != null) {
				path[pathCount++] = b.Center;
			}
			Vector2 last = path[pathCount - 1];
			Player target = TargetPlayer;
			float toward = target != null ? Math.Sign(target.Center.X - last.X) : -NPC.direction;
			if (toward == 0f) {
				toward = 1f;
			}
			float reach = 6f * 16f;
			if (target != null) {
				reach = Math.Clamp(Math.Abs(target.Center.X - last.X) - 4f * 16f, 2f * 16f, 7f * 16f);
			}
			Vector2 end = Clip(last, last + new Vector2(toward * reach, 0f));
			end = FloorBelow(end);
			path[pathCount++] = end;
			NPC.Center = end;
			NPC.velocity = Vector2.Zero;
			NPC.direction = NPC.spriteDirection = (int)toward;
			hidden = false;
			NPC.netUpdate = true;
		}

		/// <summary>Server: <paramref name="at"/> dropped onto the floor under it (his body standing on it; a bounded march).</summary>
		private Vector2 FloorBelow(Vector2 at) {
			Vector2 half = new(NPC.width * 0.5f, NPC.height * 0.5f);
			Vector2 p = at;
			for (int k = 0; k < 60; k++) {
				Vector2 next = p + new Vector2(0f, 4f);
				if (Collision.SolidCollision(next - half, NPC.width, NPC.height) || next.Y > (Main.maxTilesY - 42) * 16f) {
					return p;
				}
				p = next;
			}
			return at;
		}

		/// <summary>Server: the heralds are dismembered by his cut (sent to every client so HitEffect spawns their gores; no loot: PreKill).</summary>
		private void KillHeralds() {
			for (int slot = 0; slot < heralds.Length; slot++) {
				NPC n = Herald(slot);
				heralds[slot] = -1;
				if (n == null) {
					continue;
				}
				NPC.HitInfo hit = new() {
					Damage = 99999,
					Knockback = 7f,
					HitDirection = NPC.direction,
					InstantKill = true,
				};
				n.StrikeNPC(hit, noPlayerInteraction: true);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendStrikeNPC(n, hit);
				}
			}
		}

		// --- leaving ---

		private void StartLeave() {
			if (!IsAuthority) {
				return;
			}
			riftPos = NPC.Bottom;
			NPC.netUpdate = true;
			ChangeState((int)Phase.Leave);
		}

		private void RunLeave() {
			HoldStill();
			if (IsAuthority && Timer >= LeaveTicks) {
				NPC.active = false;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
				}
			}
		}

		// --- the death ---

		/// <summary>How much of his slide is left each tick; how far he may slide; how far to each side of him the floor must hold: all of his kneel
		/// (the planted sword, the back foot), or his body, or on a stair the middle of it.</summary>
		private const float DeathSlide = 0.85f;
		private const int FootSearch = 64;
		private static readonly int[] FootSpans = { 32, 16, 8 };
		private bool footed;                                            // server: he has been thrown onto firm floor

		private void RunDying() {
			UpdateDeath();
			flying = false;
			shieldLife = 0;
			NPC.noGravity = false;
			NPC.velocity.X *= DeathSlide;
			if (IsAuthority && !footed && NPC.velocity.Y == 0f) {
				footed = true;
				NPC.velocity.X = FirmFloor() * (1f - DeathSlide);      // it adds up to the whole way
				NPC.netUpdate = true;
			}
			else if (IsAuthority && footed && NPC.velocity.X != 0f && Math.Abs(NPC.velocity.X) < 0.05f) {
				NPC.velocity.X = 0f;                                  // stopped: every client puts him where the server has him
				NPC.netUpdate = true;
			}
		}

		/// <summary>Server: how far from him the nearest floor is that holds the most of his kneel, so that he doesn't end half over a dip of
		/// his hall's floor; 0 where he stands on it already.</summary>
		private float FirmFloor() {
			int row = (int)((NPC.Bottom.Y + 4f) / 16f);
			for (int s = 0; s < FootSpans.Length; s++) {
				for (int k = 0; k <= FootSearch / 2; k++) {
					float shift = (k + 1) / 2 * (k % 2 == 0 ? 4f : -4f);      // 0, -4, 4, -8 ...
					if (Holds(NPC.Bottom.X + shift, FootSpans[s], row) && !Collision.SolidCollision(NPC.position + new Vector2(shift, -2f), NPC.width, NPC.height)) {
						return shift;
					}
				}
			}
			return 0f;
		}

		private static bool Holds(float x, int span, int row) {
			int last = (int)((x + span) / 16f);
			for (int column = (int)((x - span) / 16f); column <= last; column++) {
				if (!TileSafety.TryGetTile(column, row, out Tile tile) || !tile.HasUnactuatedTile || !Main.tileSolid[tile.TileType]) {
					return false;
				}
			}
			return true;
		}
	}
}

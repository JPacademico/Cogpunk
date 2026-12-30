using System;
using System.IO;
using Cogpunk.Content.Electric;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.LethalLearningMechanism.MindRigData;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// A player in one of the Lethal Learning Mechanism's tentacles (0.88.0, user: "Grabed players are dragged closer to the boss then he sends a electric current that goes through the tentacles and electrocute the
	/// players. Players should not be able to do nothing when grabbed by this attack (different from blob grab were they can still attack)").
	/// <para>Their own client sees the claw reach them (<see cref="Caught"/>) and keeps them there at once; the server looks at it and says whom he has (<see cref="LethalLearningMechanism.TryHold"/>); from then on
	/// every side puts them where the fight's state says (<see cref="LethalLearningMechanism.TryGetHold"/>). No walking, no weapon, no potion, no hook; nothing but the current hurts them (<see
	/// cref="GrabAttack.Hold"/>). It comes in <see cref="LethalLearningMechanism.Jolts"/> blows, struck by their own client, one grab attack's hit together, and <see cref="Electrocuted"/> shows it. Then they are
	/// thrown, and have a moment's grace.</para>
	/// </summary>
	public sealed class MindVictim : ModPlayer
	{
		/// <summary>How long a client keeps its player where the claw met them while the server is asked.</summary>
		public const int AskTicks = 30, GraceTicks = 60;

		private bool had;
		private int asked, jolts;
		private Vector2 askedAt, from;

		/// <summary>He has them (every side), and by which tentacle.</summary>
		public bool Had => had;
		public int Wire { get; private set; }

		/// <summary>Ticks since the reel began (below 0: not yet).</summary>
		public int Ticks { get; private set; }

		public override void Initialize() => Forget();

		public override void UpdateDead() => Forget();

		public override void OnRespawn() => Forget();

		private void Forget() {
			if (had) {
				Player.fullRotation = 0f;
			}
			had = false;
			asked = jolts = 0;
			Ticks = -1;
		}

		/// <summary>Their own client: the claw of <paramref name="wire"/> has met them. Whoever a dash or a moment's grace makes untouchable slips through it.</summary>
		internal void Caught(LethalLearningMechanism mind, int wire, Projectile claw) {
			if (Player.whoAmI != Main.myPlayer || had || asked > 0 || Player.dead || Player.ghost || Player.creativeGodMode || Player.immune && Player.immuneTime > 0 || Player.shimmering
				|| GrabAttack.Holds(Player) || !PlayerLoader.CanBeHitByProjectile(Player, claw)) {
				return;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				asked = AskTicks;
				askedAt = Player.Center;
				ModContent.GetInstance<MindGrabPacket>().Send(mind.NPC.whoAmI, wire);
			}
			else if (!mind.TryHold(Player.whoAmI, wire)) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.2f, Volume = 0.9f }, Player.Center);
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.3f, Volume = 0.8f }, Player.Center);
			MindSparks.Burst(Player.Center, 16, 4.5f, new Color(255, 200, 100));
		}

		private bool Kept => had || asked > 0;

		public override void SetControls() {
			if (!Kept) {
				return;
			}
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = Player.controlJump = false;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
			Player.controlQuickHeal = Player.controlQuickMana = false;
		}

		public override void PostUpdateEquips() {
			if (Kept) {
				Player.noItems = true;
			}
		}

		public override void PreUpdateMovement() {
			if (Kept) {
				Player.velocity = Vector2.Zero;
			}
		}

		public override void PostUpdate() {
			if (asked > 0) {
				asked--;
			}
			Carry();
			if (had || asked <= 0 || Player.whoAmI != Main.myPlayer) {
				return;
			}
			GrabAttack.Hold(Player);                                          // the server is still being asked
			Keep(askedAt);
		}

		private void Keep(Vector2 at) {
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.RemoveAllGrapplingHooks();
			Player.gravDir = 1f;
			Player.Center = at;
			Player.velocity = Vector2.Zero;
			Player.fallStart = Player.fallStart2 = (int)(Player.position.Y / 16f);
			Player.gfxOffY = 0f;
		}

		/// <summary>Every side, in the player's tick and again at the end of his.</summary>
		internal void Carry() {
			if (Player.dead || !MindSystem.TryGetHolder(Player.whoAmI, out LethalLearningMechanism mind) || !mind.TryGetHold(Player.whoAmI, out Vector2 at, out int wire, out int ticks)) {
				if (had) {
					LetGo();
				}
				return;
			}
			if (!had) {
				had = true;
				jolts = 0;
			}
			asked = 0;
			(Wire, Ticks, from) = (wire, ticks, mind.NPC.Center);
			GrabAttack.Hold(Player);
			Keep(at);
			Player.direction = at.X < from.X ? 1 : -1;                            // they look at him
			Player.fullRotationOrigin = Player.Size * 0.5f;
			Player.fullRotation = ticks >= LethalLearningMechanism.JoltAt ? (ticks % 6 < 3 ? 0.10f : -0.10f) : 0.16f * MathF.Sin(ticks * 0.21f) * Player.direction;
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			int due = ticks < LethalLearningMechanism.JoltAt ? 0 : Math.Min(LethalLearningMechanism.Jolts, (ticks - LethalLearningMechanism.JoltAt) / LethalLearningMechanism.JoltEvery + 1);
			while (jolts < due && !Player.dead) {
				jolts++;
				GrabAttack.Strike(mind.NPC, Player.whoAmI, LethalLearningMechanism.CurrentDamage, LethalLearningMechanism.RushDamage, 0, 0f, HitElement.Electric, 1f / LethalLearningMechanism.Jolts);
				if (jolts == 1) {
					Electrocuted.Give(Player, Math.Max(2, LethalLearningMechanism.ThrowAt - ticks));      // bones and arcs, and their charge goes with it
				}
			}
		}

		/// <summary>Thrown away from him, or, when he is gone, simply let fall.</summary>
		private void LetGo() {
			bool shocked = Ticks >= LethalLearningMechanism.JoltAt;
			Forget();
			if (Player.dead || Player.whoAmI != Main.myPlayer) {
				return;
			}
			for (int k = 0; k < 30 && Collision.SolidCollision(Player.position, Player.width, Player.height); k++) {
				Player.position.Y -= 8f;
			}
			Player.velocity = shocked ? new Vector2(Player.Center.X < from.X ? -9f : 9f, -6.5f) : new Vector2(0f, -2f);
			Player.fallStart = (int)(Player.position.Y / 16f);
			Player.immune = true;
			Player.immuneTime = Math.Max(Player.immuneTime, GraceTicks);
			Player.hurtCooldowns[ImmunityCooldownID.Bosses] = Math.Max(Player.hurtCooldowns[ImmunityCooldownID.Bosses], GraceTicks);
		}
	}

	/// <summary>The claw round whoever he has, before them (what is behind them is drawn with him).</summary>
	public sealed class MindClawLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.drawPlayer.dead && drawInfo.drawPlayer.GetModPlayer<MindVictim>().Had;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			MindVictim it = player.GetModPlayer<MindVictim>();
			if (!MindArt.Ready || !MindSystem.TryGetHolder(player.whoAmI, out LethalLearningMechanism mind)) {
				return;
			}
			Vector2 at = MindArt.Snap(drawInfo.Position + player.Size * 0.5f - Main.screenPosition);
			drawInfo.DrawDataCache.Add(new DrawData(MindArt.Claw, at - new Vector2(R.ClawCell * 0.5f), MindWires.ClawCellOf(mind.ClawAim(it.Wire), 0.5f), Color.White) { ignorePlayerRotation = true });
		}
	}

	/// <summary>Client to server: that tentacle of his has me (his index, the tentacle; the server knows who I am and looks at the rest).</summary>
	public sealed class MindGrabPacket : CogpunkPacket
	{
		public void Send(int npc, int wire) {
			ModPacket packet = Begin();
			packet.Write((byte)npc);
			packet.Write((byte)wire);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int npc = reader.ReadByte(), wire = reader.ReadByte();
			if (Main.netMode == NetmodeID.Server && npc < Main.maxNPCs && Main.npc[npc].active && Main.npc[npc].ModNPC is LethalLearningMechanism mind) {
				mind.TryHold(sender, wire);
			}
		}
	}
}

using System;
using Cogpunk.Content.DisposalFacility.Sludge;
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
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// What the Salamancer does to a player herself (0.77.0).
	/// <list type="bullet">
	/// <item><b>Her bite</b> (user: "bites, quickly shakes then throw into a pool"): whoever she has is where her jaws are, their legs between her teeth, and then
	/// flies the arc she threw them on, head over heels, into the sludge (<see cref="Salamancer.TryGetHold"/>: every side works it out from her synced state and
	/// puts them there; what counts is their own client's word, as for every hold of ours). They can do nothing meanwhile, and nothing but her teeth can hurt
	/// them: the hit is struck once, by their own client (<see cref="GrabAttack.Strike"/>).</item>
	/// <item><b>Her last light</b> (user: "killing intantly any players on the fight"): their own client, as soon as it has reached them (<see
	/// cref="Salamancer.Consumes"/>), kills them, whatever they have on; what is left is light.</item>
	/// </list>
	/// </summary>
	public sealed class SalamancerVictim : ModPlayer
	{
		private bool had, biting, struck, dropped;
		private int consumed;

		/// <summary>She has them, or has just thrown them.</summary>
		public bool Had => had;

		/// <summary>In her jaws, not in the air.</summary>
		public bool InJaws { get; private set; }

		private bool Hold(out Vector2 at, out Vector2 head, out float fly) {
			at = head = Vector2.Zero;
			fly = 0f;
			return !Player.dead && SalamancerSystem.TryGetBoss(out Salamancer boss) && boss.TryGetHold(Player.whoAmI, out at, out head, out fly);
		}

		public override void UpdateDead() => Forget();

		public override void OnRespawn() {
			Forget();
			dropped = false;
			consumed = 0;
		}

		private void Forget() {
			if (had) {
				Player.fullRotation = 0f;
			}
			had = InJaws = struck = false;
		}

		public override void SetControls() {
			if (!had) {
				return;
			}
			Player.controlLeft = Player.controlRight = Player.controlUp = Player.controlDown = Player.controlJump = false;
			Player.controlUseItem = Player.controlUseTile = Player.controlHook = Player.controlMount = Player.controlThrow = Player.controlSmart = Player.controlTorch = false;
			Player.controlQuickHeal = Player.controlQuickMana = false;
		}

		public override void PreUpdateMovement() {
			if (had) {
				Player.velocity = Vector2.Zero;
			}
		}

		public override void PostUpdate() {
			Carry();
			if (Player.whoAmI == Main.myPlayer) {
				MeetTheLight();
			}
		}

		/// <summary>Every side, in the player's tick and again at the end of hers (<c>Salamancer.CarryVictims</c>).</summary>
		internal void Carry() {
			if (!Hold(out Vector2 at, out Vector2 head, out float fly)) {
				dropped = false;
				if (had) {
					LetGo(new Vector2(0f, 5f));                      // she died, or lost them
				}
				return;
			}
			if (dropped) {
				return;                                              // over the sludge already
			}
			had = true;
			InJaws = fly <= 0f;
			if (Player.mount.Active) {
				Player.mount.Dismount(Player);
			}
			Player.RemoveAllGrapplingHooks();
			Player.gravDir = 1f;
			Player.Center = at;
			Player.velocity = Vector2.Zero;
			Player.fallStart = Player.fallStart2 = (int)(Player.position.Y / 16f);
			Player.gfxOffY = 0f;
			Player.fullRotationOrigin = Player.Size * 0.5f;
			Player.fullRotation = MathHelper.WrapAngle(head.ToRotation() + MathHelper.PiOver2);
			SalamancerSystem.TryGetBoss(out Salamancer boss);
			if (fly >= 1f) {
				dropped = true;
				LetGo(new Vector2(boss.FlungSpeed(Salamancer.FlyTicks).X * 0.3f, 7f));      // down into it
				if (!Main.dedServ) {
					boss.SplashFrom(at);
				}
				return;
			}
			if (InJaws) {
				Player.direction = -boss.NPC.direction;                // they look back at her
				if (Player.whoAmI == Main.myPlayer && !struck && boss.Bites(Player.whoAmI)) {
					struck = true;
					biting = true;
					try {
						GrabAttack.Strike(boss.NPC, Player.whoAmI, Salamancer.BiteDamage, Salamancer.ContactDamage, boss.NPC.direction, 0f);
					}
					finally {
						biting = false;
					}
				}
			}
		}

		private void LetGo(Vector2 velocity) {
			Forget();
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			for (int k = 0; k < 30 && Collision.SolidCollision(Player.position, Player.width, Player.height); k++) {
				Player.position.Y -= 8f;
			}
			Player.velocity = velocity;
			Player.fallStart = (int)(Player.position.Y / 16f);
			Player.immune = true;                                      // a breath's time to find out which way is up; the sludge itself asks nobody's leave
			Player.immuneTime = Math.Max(Player.immuneTime, 40);
		}

		/// <summary>Held or in the air, nothing reaches them but her teeth.</summary>
		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) => had && !biting;

		/// <summary>The owner's client: her last light is on them. Again every few ticks as long as it burns, should something have kept them alive.</summary>
		private void MeetTheLight() {
			if (Player.dead || !SalamancerSystem.TryGetBoss(out Salamancer boss) || !boss.Consumes(Player)) {
				consumed = 0;
				return;
			}
			if (consumed++ % 12 != 0) {
				return;
			}
			Forget();
			Player.immune = false;
			Player.KillMe(PlayerDeathReason.ByCustomReason(NetworkText.FromKey("Mods.Cogpunk.DisposalFacility.DeathCritical", Player.name)), 9999.0, 0);
		}

		/// <summary>Whoever goes in it leaves no body: they are light, then nothing.</summary>
		public override bool PreKill(double damage, int hitDirection, bool pvp, ref bool playSound, ref bool genDust, ref PlayerDeathReason damageSource) {
			if (SalamancerSystem.TryGetBoss(out Salamancer boss) && boss.Consumes(Player)) {
				playSound = genDust = false;
				if (!Main.dedServ) {
					Vaporise(Player);
				}
			}
			return true;
		}

		private static void Vaporise(Player player) {
			SoundEngine.PlaySound(SoundID.Item74 with { Pitch = -0.3f, Volume = 0.8f }, player.Center);
			for (int k = 0; k < 46 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 at = player.position + new Vector2(Main.rand.NextFloat(player.width), Main.rand.NextFloat(player.height));
				if (k % 3 == 0) {
					if (SafeSpawn.TryNewDust(at, 2, 2, DustID.Ash, out Dust ash)) {
						ash.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), -Main.rand.NextFloat(1f, 4f));
						ash.scale = Main.rand.NextFloat(0.9f, 1.5f);
						ash.noGravity = true;
					}
				}
				else {
					SludgeSystem.Mote(at, new Vector2(Main.rand.NextFloat(-1.5f, 1.5f), -Main.rand.NextFloat(1.5f, 6f)));
				}
			}
		}

		/// <summary>In the instant before, and dead in it, they are drawn as nothing.</summary>
		public override void HideDrawLayers(PlayerDrawSet drawInfo) {
			if (!Player.dead || !SalamancerSystem.TryGetBoss(out Salamancer boss) || !boss.Consumes(Player)) {
				return;
			}
			var layers = PlayerDrawLayerLoader.Layers;
			for (int k = 0; k < layers.Count; k++) {
				layers[k].Hide();
			}
		}
	}

	/// <summary>Over whoever she has between her teeth: her snout and the teeth in it, so that they are in her mouth and not before it.</summary>
	public sealed class SalamancerJawLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D>[] jaw;

		public override void Load() => jaw = DepthLayers.RequestPages("Cogpunk/Content/DisposalFacility/Boss/Salamancer_Jaw", SalamancerRigData.JawPages);

		public override void Unload() => jaw = null;

		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && drawInfo.drawPlayer.GetModPlayer<SalamancerVictim>().InJaws;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			if (jaw == null || jaw.Length == 0 || jaw[0]?.IsLoaded != true || !SalamancerSystem.TryGetBoss(out Salamancer boss)) {
				return;
			}
			int frame = boss.Frame;
			if (frame < 0 || frame + 1 >= SalamancerRigData.JawAt.Length) {
				return;
			}
			bool flip = boss.NPC.direction > 0;
			Vector2 anchor = boss.NPC.Bottom - Main.screenPosition;
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			Color light = boss.SkinLight;
			short[] table = SalamancerRigData.JawParts;
			for (int k = SalamancerRigData.JawAt[frame]; k < SalamancerRigData.JawAt[frame + 1]; k++) {
				int i = k * DepthLayers.FrameFields;
				if (i + DepthLayers.FrameFields > table.Length || table[i] != 0) {
					continue;
				}
				Rectangle source = new(table[i + 1], table[i + 2], table[i + 3], table[i + 4]);
				Vector2 at = new(flip ? anchor.X - (source.Width - table[i + 5]) : anchor.X - table[i + 5], anchor.Y - table[i + 6]);
				drawInfo.DrawDataCache.Add(new DrawData(jaw[0].Value, at, source, light, 0f, Vector2.Zero, 1f, flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) { ignorePlayerRotation = true });
			}
		}
	}
}

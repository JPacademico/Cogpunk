using System;
using System.IO;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Projectiles
{
	/// <summary>
	/// Mechactus's needles in a player (0.65.0, user, 2026-12-23: "the spike projectile behavior of stacking on the struck entity
	/// and then bursting seems to not be affecting our mechactus boss and artifact projectiles (they should stick like cak-ti)").
	/// A spike of his that hits stays in the player; the <see cref="NeedlesToBurst"/>th makes them all burst: that hit is worth
	/// <see cref="BurstMultiplier"/> (one hit, not two: vanilla's hurt immunity would swallow a second one in the same tick) and
	/// the needles are thrown outward, a danger to the other players near. They come out when the player dies or turns into a mech
	/// themselves, and when Mechactus is gone. A hit that is dodged, blocked or taken by a mech's plating leaves nothing.
	/// <para>D2: the struck player's own client decides (vanilla resolves hostile hits there) and tells the server, which takes the
	/// needle out of the air for everyone, throws the burst and passes the player's needles on. Clients draw them (<see
	/// cref="MechactusNeedleLayer"/>).</para>
	/// </summary>
	public sealed class MechactusNeedlePlayer : ModPlayer
	{
		public const int NeedlesToBurst = CaktiSpike.BurstCount;
		/// <summary>The bursting hit, as a multiple of a spike's: 96 on Expert, under his missile's blast (104).</summary>
		public const float BurstMultiplier = 3f;
		private const int CheckEvery = 30;

		/// <summary>One needle: its place from the player's middle, in the facing and gravity frame, and its heading (<see
		/// cref="StickingNeedle.Headings"/>).</summary>
		internal struct Needle
		{
			public sbyte X, Y;
			public byte Heading;
		}

		private readonly Needle[] needles = new Needle[NeedlesToBurst];

		internal int Count { get; private set; }

		/// <summary>The next needle makes them burst.</summary>
		internal bool NextBursts => Count >= NeedlesToBurst - 1;

		internal ref readonly Needle At(int k) => ref needles[k];

		/// <summary>The struck player's own client: <paramref name="spike"/> hit and stays.</summary>
		internal void Stick(Projectile spike) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool burst = NextBursts;
			int identity = spike.identity;
			if (burst) {
				Burst();
			}
			else {
				Vector2 offset = (spike.Center - Player.Center) * StickingNeedle.Embed;
				needles[Count++] = new Needle {
					X = (sbyte)Math.Clamp((int)MathF.Round(offset.X * Player.direction), -40, 40),
					Y = (sbyte)Math.Clamp((int)MathF.Round(offset.Y * Player.gravDir), -40, 40),
					Heading = (byte)Turn(HeadingSprite.RowOf(spike.velocity, StickingNeedle.Headings), Player.direction, Player.gravDir),
				};
			}
			ModContent.GetInstance<MechactusNeedlePacket>().Send(this, identity, burst);
			// In singleplayer this is the needle; on a client, the copy it sees (the server's own Kill reaches everyone).
			spike.Kill();
		}

		/// <summary>A heading between the world and the player's facing and gravity frame (its own inverse).</summary>
		internal static int Turn(int row, int direction, float gravDir) {
			const int n = StickingNeedle.Headings;
			if (direction < 0) {
				row = (n / 2 - row + n) % n;
			}
			if (gravDir < 0f) {
				row = (n - row) % n;
			}
			return row;
		}

		/// <summary>Every side: all of them out with a pop; the server (or singleplayer) throws them.</summary>
		private void Burst() {
			Count = 0;
			StickingNeedle.BurstEffects(Player.Center);
			if (Main.netMode == NetmodeID.MultiplayerClient || !MechactusSystem.TryGetBoss(out Mechactus boss)) {
				return;
			}
			int type = ModContent.ProjectileType<MechactusSpike>();
			int damage = ExpertStats.HostileProjectile(boss.NPC, Mechactus.SpikeDamage);
			float start = Main.rand.NextFloat(MathHelper.TwoPi);
			for (int i = 0; i < NeedlesToBurst; i++) {
				float angle = start + i * MathHelper.TwoPi / NeedlesToBurst + Main.rand.NextFloat(-0.22f, 0.22f);
				SafeSpawn.TryNewProjectile(boss.NPC.GetSource_FromAI(), Player.Center, angle.ToRotationVector2() * StickingNeedle.FlingSpeed, type,
					damage, 1.5f, out _, ai0: MechactusSpike.Thrown, ai1: Player.whoAmI + 1);
			}
		}

		/// <summary>Every side: the needles fall out harmlessly.</summary>
		internal void Drop() {
			if (Count <= 0) {
				return;
			}
			Count = 0;
			for (int i = 0; i < 4; i++) {
				if (SafeSpawn.TryNewDust(Player.position, Player.width, Player.height, DustID.JunglePlants, out Dust d)) {
					d.velocity *= 0.5f;
					d.scale = 0.7f;
				}
			}
		}

		public override void UpdateDead() {
			Count = 0;
		}

		public override void PostUpdate() {
			if (Count > 0 && Main.GameUpdateCount % CheckEvery == 0 && !MechactusSystem.TryGetBoss(out _)) {
				Drop();
			}
		}

		public override void OnEnterWorld() {
			Count = 0;
		}

		public override void SyncPlayer(int toWho, int fromWho, bool newPlayer) {
			if (Count > 0) {
				ModContent.GetInstance<MechactusNeedlePacket>().Send(this, -1, false, toWho, fromWho);
			}
		}

		internal void Write(BinaryWriter writer) {
			writer.Write((byte)Count);
			for (int i = 0; i < Count; i++) {
				writer.Write(needles[i].X);
				writer.Write(needles[i].Y);
				writer.Write(needles[i].Heading);
			}
		}

		/// <summary>Reads what <see cref="Write"/> wrote into <paramref name="into"/> (null: read and dropped); never more than fit.</summary>
		internal static void Read(BinaryReader reader, MechactusNeedlePlayer into) {
			int count = Math.Min((int)reader.ReadByte(), NeedlesToBurst - 1);
			for (int i = 0; i < count; i++) {
				Needle needle = new() { X = reader.ReadSByte(), Y = reader.ReadSByte(), Heading = (byte)(reader.ReadByte() % StickingNeedle.Headings) };
				if (into != null) {
					into.needles[i] = needle;
				}
			}
			if (into != null) {
				into.Count = count;
			}
		}

		/// <summary>The sides told of it: a burst is played, the server throws it.</summary>
		internal void Told(bool burst) {
			if (burst) {
				Burst();
			}
		}
	}

	/// <summary>The struck player -&gt; server -&gt; everyone else: the needles they carry now, the needle that just hit (the server takes
	/// it out of the air) and whether they burst.</summary>
	public sealed class MechactusNeedlePacket : CogpunkPacket
	{
		internal void Send(MechactusNeedlePlayer state, int identity, bool burst, int toClient = -1, int ignoreClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)state.Player.whoAmI);
			packet.Write((short)Math.Clamp(identity, -1, short.MaxValue));
			packet.Write(burst);
			state.Write(packet);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte();
			int identity = reader.ReadInt16();
			bool burst = reader.ReadBoolean();
			bool known = PlayerStateSync.TryAccept(player, sender, out Player target) && player != Main.myPlayer;
			MechactusNeedlePlayer state = known ? target.GetModPlayer<MechactusNeedlePlayer>() : null;
			MechactusNeedlePlayer.Read(reader, state);
			if (state == null) {
				return;
			}
			if (Main.netMode == NetmodeID.Server && identity >= 0) {
				TakeOut(identity);
			}
			state.Told(burst);
			if (PlayerStateSync.ShouldRelay(target)) {
				Send(state, -1, burst, -1, sender);
			}
		}

		private static void TakeOut(int identity) {
			int type = ModContent.ProjectileType<MechactusSpike>();
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.identity == identity && p.type == type && p.owner == Main.myPlayer) {
					p.Kill();
					return;
				}
			}
		}
	}

	/// <summary>Draws the needles stuck in a player, on the 2 px grid of the rest of its sprites, turned with it.</summary>
	public sealed class MechactusNeedleLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.LastVanillaLayer);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.drawPlayer.dead
			&& drawInfo.drawPlayer.GetModPlayer<MechactusNeedlePlayer>().Count > 0;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player p = drawInfo.drawPlayer;
			MechactusNeedlePlayer state = p.GetModPlayer<MechactusNeedlePlayer>();
			Texture2D strip = TextureAssets.Projectile[ModContent.ProjectileType<MechactusSpike>()].Value;
			Color light = p.GetImmuneAlpha(Lighting.GetColor((int)(p.Center.X / 16f), (int)(p.Center.Y / 16f)), 0f);
			Vector2 middle = drawInfo.Position + new Vector2(p.width, p.height) * 0.5f - Main.screenPosition + new Vector2(0f, p.gfxOffY);
			for (int k = 0; k < state.Count; k++) {
				ref readonly MechactusNeedlePlayer.Needle needle = ref state.At(k);
				int row = MechactusNeedlePlayer.Turn(needle.Heading, p.direction, p.gravDir);
				if (HeadingSprite.TryFrame(strip, row, StickingNeedle.Cell, StickingNeedle.Gap, out Rectangle frame)) {
					Vector2 at = middle + new Vector2(needle.X * p.direction, needle.Y * p.gravDir);
					drawInfo.DrawDataCache.Add(new DrawData(strip, new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), frame, light, 0f,
						new Vector2(StickingNeedle.Cell / 2f), 1f, SpriteEffects.None));
				}
			}
		}
	}
}

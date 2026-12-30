using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// A Naga Mage's barrier (0.37.0, user: "conjures barriers (can be destroied with damage, or vanish after 8 seconds) to block
	/// players when they get close"; "the bariers should look like the ruin barriers (that blocks the player to enter), but
	/// destroiable with 500 health. they should go from the ground to the cealing were it was conjured").
	/// <para>An NPC so weapons break it: <see cref="Life"/> life (Expert; a projectile-like NPC, so vanilla doesn't scale it:
	/// Classic half and Master 1.5x are done here), no defense, no contact, no knockback, no spawn slot, no loot, never elite or in
	/// the bestiary. It stands from the floor under the spot to the first ceiling above (at most <see cref="MaxTiles"/>): its tiles
	/// in <c>ai[0]</c> (top) and <c>ai[1]</c> (floor), its Mage in <c>ai[2]</c>, its age in <c>ai[3]</c>, all synced, and every side fits its box to them
	/// each tick. It falls after <see cref="LifeTicks"/>.</para>
	/// <para><b>Blocking</b>: a player reaching its plane from either side is put back on their side and pushed off (<see
	/// cref="NagaBarrierPlayer"/>, the owner's client, where vanilla moves players), as the ruins' entrance wards do one way. A
	/// non-piercing shot that meets it spends itself on it, as on any enemy.</para>
	/// <para><b>Drawing</b>: the ruins' own ward curtain (<c>Assets/Effects/RuinsWard</c>, <see cref="FundamentalRuinsWards"/>'s
	/// look), one additive batch for every barrier after the tiles; it fades in, flickers as its life goes, a hit or a touch
	/// rings it, and it fades out at the end.</para>
	/// </summary>
	public sealed class NagaBarrier : CogpunkNPC
	{
		public const int Life = 650;                       // Expert: "destroiable with 500 health"; 0.94.0: grown with the nagas (NagaMage.Life)
		public const int LifeTicks = 8 * 60;               // "or vanish after 8 seconds"
		public const int Width = 24;
		public const int MaxTiles = 30, MinTiles = 4, FloorSearch = 14, ColumnSearch = 4;
		public const float HalfThick = 6f;                 // px either side of its plane that a player can't enter
		public const float RepelSpeed = 6f, RepelLift = 2f;
		public const int FadeInTicks = 12, FadeOutTicks = 30, RippleTicks = 32;

		public override string Texture => "Terraria/Images/MagicPixel";

		private ref float TopTile => ref NPC.ai[0];
		private ref float FloorTile => ref NPC.ai[1];
		private ref float Owner => ref NPC.ai[2];
		internal ref float Age => ref NPC.ai[3];                 // every side counts it; a sync corrects it
		private ref float Broken => ref NPC.localAI[0];

		public override void SetStaticDefaults() {
			NPCID.Sets.ProjectileNPC[Type] = true;
			NPCID.Sets.ImmuneToAllBuffs[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = MinTiles * 16;
			NPC.lifeMax = ScaledLife(Life);
			NPC.life = NPC.lifeMax;
			NPC.damage = 0;
			NPC.defense = 0;
			NPC.knockBackResist = 0f;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.aiStyle = -1;
			NPC.value = 0f;
			NPC.npcSlots = 0f;
			NPC.HitSound = SoundID.NPCHit5 with { Pitch = 0.3f };
			NPC.DeathSound = SoundID.Shatter;
		}

		/// <summary>An Expert life for a projectile-like NPC (vanilla leaves those unscaled): half in Classic, 1.5x in Master.</summary>
		internal static int ScaledLife(int expert) => Math.Max(1, (int)Math.Round(expert * Main.GameModeInfo.EnemyMaxLifeMultiplier / 2f));

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		public override bool CheckActive() => false;

		/// <summary>Barrier <paramref name="index"/> is up and <paramref name="owner"/>'s.</summary>
		public static bool Alive(int index, int owner) {
			if (index < 0 || index >= Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[index];
			return npc.active && npc.type == ModContent.NPCType<NagaBarrier>() && (int)npc.ai[2] == owner;
		}

		/// <summary>Server: a barrier at <paramref name="worldX"/> (slid towards the Mage up to <see cref="ColumnSearch"/> tiles if
		/// that column is in rock), from the floor under the Mage's feet line to the ceiling.</summary>
		public static bool TryRaise(NPC mage, float worldX, out int index) {
			index = -1;
			int x = (int)(worldX / 16f);
			int y = (int)((mage.Bottom.Y - 8f) / 16f);
			int back = worldX > mage.Center.X ? -1 : 1;
			for (int k = 0; k <= ColumnSearch; k++) {
				int cx = x + back * k;
				if (!FindSpan(cx, y, out int top, out int floor)) {
					continue;
				}
				if (SafeSpawn.TryNewNPC(mage.GetSource_FromAI(), cx * 16 + 8, floor * 16, ModContent.NPCType<NagaBarrier>(), out NPC barrier, 0, top,
					floor, mage.whoAmI)) {
					index = barrier.whoAmI;
					return true;
				}
				return false;
			}
			return false;
		}

		/// <summary>The open column at tile x from row y: the floor (the first solid tile below, within <see cref="FloorSearch"/>) and
		/// the ceiling's underside (the first solid above the floor, within <see cref="MaxTiles"/>; none: that many tiles up).</summary>
		private static bool FindSpan(int x, int y, out int top, out int floor) {
			top = floor = 0;
			if (!TileSafety.InWorld(x, y) || NagaGround.Solid(x, y)) {
				return false;
			}
			floor = -1;
			for (int d = 0; d < FloorSearch; d++) {
				if (NagaGround.Solid(x, y + d)) {
					floor = y + d;
					break;
				}
			}
			if (floor < 0) {
				return false;
			}
			top = floor - MaxTiles;
			for (int d = 1; d <= MaxTiles; d++) {
				if (!TileSafety.InWorld(x, floor - d) || NagaGround.Solid(x, floor - d)) {
					top = floor - d + 1;
					break;
				}
			}
			return floor - top >= MinTiles;
		}

		public override void AI() {
			if (FloorTile - TopTile < 1f) {
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					NPC.active = false;
				}
				return;
			}
			float centreX = NPC.Center.X;
			NPC.width = Width;
			NPC.height = (int)(FloorTile - TopTile) * 16;
			NPC.position = new Vector2(centreX - Width / 2f, TopTile * 16f);
			NPC.velocity = Vector2.Zero;
			Age++;
			if (Age == 1f && !Main.dedServ) {
				NagaBarrierDraw.Ring(NPC, NPC.Bottom.Y - 8f);         // it rises from the floor
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.35f, Volume = 0.6f, MaxInstances = 3 }, NPC.Bottom);
			}
			if (Main.netMode != NetmodeID.MultiplayerClient && Age >= LifeTicks) {
				NPC.active = false;                                 // it vanishes (clients fade it from their own clock)
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
				}
				return;
			}
			if (Main.dedServ) {
				return;
			}
			if (Age >= LifeTicks - 4 && Broken == 0f) {
				Broken = 1f;
				NagaBarrierDraw.Break(NPC, quiet: true);
			}
			float strength = NagaBarrierDraw.Fade(NPC);
			for (int y = (int)TopTile; y < (int)FloorTile; y += 2) {
				Lighting.AddLight(new Vector2(centreX, y * 16f + 8f), 0.3f * strength, 0.26f * strength, 0.62f * strength);
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) => false;   // NagaBarrierDraw

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			NagaBarrierDraw.Ring(NPC, NPC.Center.Y + Main.rand.NextFloat(-NPC.height * 0.3f, NPC.height * 0.3f));
			if (NPC.life <= 0 && Broken == 0f) {
				Broken = 1f;
				NagaBarrierDraw.Break(NPC, quiet: false);
			}
		}
	}

	/// <summary>Puts a player who reaches a barrier's plane back on their own side (the owner's client, after vanilla moved them).</summary>
	public sealed class NagaBarrierPlayer : ModPlayer
	{
		private int touchCooldown;

		public override void PostUpdate() {
			if (touchCooldown > 0) {
				touchCooldown--;
			}
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.ghost) {
				return;
			}
			int type = ModContent.NPCType<NagaBarrier>();
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.type != type || Player.position.Y + Player.height <= npc.position.Y || Player.position.Y >= npc.position.Y + npc.height) {
					continue;
				}
				float plane = npc.Center.X;
				float before = Player.oldPosition.X + Player.width * 0.5f;
				int side = before < plane ? -1 : 1;                 // the side the player was on
				bool reached = side < 0 ? Player.position.X + Player.width > plane - NagaBarrier.HalfThick
					: Player.position.X < plane + NagaBarrier.HalfThick;
				if (!reached) {
					continue;
				}
				Player.position.X = side < 0 ? plane - NagaBarrier.HalfThick - Player.width - 1f : plane + NagaBarrier.HalfThick + 1f;
				Player.velocity.X = side * NagaBarrier.RepelSpeed;
				Player.velocity.Y = Math.Min(Player.velocity.Y, -NagaBarrier.RepelLift);
				Player.RemoveAllGrapplingHooks();
				Player.fallStart = (int)(Player.position.Y / 16f);
				if (touchCooldown <= 0) {
					touchCooldown = 12;
					NagaBarrierDraw.Ring(npc, Player.Center.Y);
					SoundEngine.PlaySound(FundamentalRuinsWards.Zap, new Vector2(plane, Player.Center.Y));
				}
			}
		}
	}

	/// <summary>The barriers' curtains (clients): the ruins' ward shader, one additive batch after the tiles; rings and breaks.</summary>
	public sealed class NagaBarrierDraw : ModSystem
	{
		private static Asset<Effect> ward;
		private static readonly float[] ringY = new float[Main.maxNPCs];
		private static readonly int[] ringAge = new int[Main.maxNPCs];

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/RuinsWard")) {
				ward = ModContent.Request<Effect>("Cogpunk/Assets/Effects/RuinsWard");
			}
		}

		public override void Unload() {
			ward = null;
		}

		public override void ClearWorld() {
			Array.Fill(ringAge, NagaBarrier.RippleTicks);
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < ringAge.Length; i++) {
				if (ringAge[i] < NagaBarrier.RippleTicks) {
					ringAge[i]++;
				}
			}
		}

		/// <summary>The curtain's strength: in over its first ticks, out over its last, flickering lower as its life goes.</summary>
		internal static float Fade(NPC npc) {
			float age = npc.ai[3];
			float fade = Math.Min(1f, age / NagaBarrier.FadeInTicks) * Math.Min(1f, (NagaBarrier.LifeTicks - age) / NagaBarrier.FadeOutTicks);
			float health = npc.lifeMax > 0 ? npc.life / (float)npc.lifeMax : 1f;
			return MathHelper.Clamp(fade * (0.55f + 0.45f * health), 0f, 1f);
		}

		internal static void Ring(NPC npc, float y) {
			if (npc.whoAmI < 0 || npc.whoAmI >= ringAge.Length) {
				return;
			}
			ringY[npc.whoAmI] = y;
			ringAge[npc.whoAmI] = 0;
		}

		/// <summary>It breaks (or vanishes, quietly): shards of its light down its height.</summary>
		internal static void Break(NPC npc, bool quiet) {
			if (!quiet) {
				SoundEngine.PlaySound(SoundID.Shatter with { Pitch = -0.1f }, npc.Center);
			}
			for (int i = 0; i < (quiet ? 12 : 30) && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(new Vector2(npc.Center.X - 8f, npc.position.Y), 16, npc.height, DustID.PurificationPowder, out Dust shard)) {
					shard.noGravity = true;
					shard.velocity = new Vector2(Main.rand.NextFloat(-3f, 3f), Main.rand.NextFloat(-2f, 2f));
					shard.scale = 1.2f;
				}
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ) {
				return;
			}
			int type = ModContent.NPCType<NagaBarrier>();
			Rectangle screen = new((int)Main.screenPosition.X - 64, (int)Main.screenPosition.Y - 64, Main.screenWidth + 128, Main.screenHeight + 128);
			bool any = false;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.type == type && screen.Intersects(Quad(npc))) {
					any = true;
					break;
				}
			}
			if (!any) {
				return;
			}
			Effect fx = ward?.IsLoaded == true ? ward.Value : null;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				foreach (NPC npc in Main.ActiveNPCs) {
					if (npc.type == type && screen.Intersects(Quad(npc))) {
						Draw(sb, fx, npc, calm);
					}
				}
			}
			finally {
				sb.End();
			}
		}

		private static Rectangle Quad(NPC npc) {
			float margin = FundamentalRuinsWards.QuadMargin;
			return new Rectangle((int)(npc.Center.X - FundamentalRuinsWards.QuadHalfWidth), (int)(npc.position.Y - margin),
				(int)(FundamentalRuinsWards.QuadHalfWidth * 2f), (int)(npc.height + margin * 2f));
		}

		private static void Draw(SpriteBatch sb, Effect fx, NPC npc, bool calm) {
			Rectangle q = Quad(npc);
			Rectangle dest = new(q.X - (int)Main.screenPosition.X, q.Y - (int)Main.screenPosition.Y, q.Width, q.Height);
			int i = npc.whoAmI;
			float ripple = ringAge[i] < NagaBarrier.RippleTicks ? 1f - ringAge[i] / (float)NagaBarrier.RippleTicks : 0f;
			float fade = Fade(npc);
			if (fx != null) {
				fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly + i * 3.1f);
				fx.Parameters["uQuad"]?.SetValue(new Vector2(q.Width, q.Height));
				fx.Parameters["uHalfOpen"]?.SetValue(npc.height * 0.5f);
				fx.Parameters["uRipple"]?.SetValue(new Vector4(0f, ringY[i] - (q.Y + q.Height * 0.5f), ripple, 0f));
				fx.Parameters["uFade"]?.SetValue(fade);
				fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
				sb.Draw(TextureAssets.MagicPixel.Value, dest, new Color(198, 189, 255));
				return;
			}
			float pulse = fade * (0.8f + 0.2f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)) + ripple * 0.4f;
			int mid = dest.X + dest.Width / 2;
			int top = dest.Y + (int)FundamentalRuinsWards.QuadMargin, height = dest.Height - (int)FundamentalRuinsWards.QuadMargin * 2;
			Texture2D px = TextureAssets.MagicPixel.Value;
			sb.Draw(px, new Rectangle(mid - 12, top, 24, height), new Color(34, 26, 69) * pulse);
			sb.Draw(px, new Rectangle(mid - 6, top, 12, height), new Color(70, 58, 147) * pulse);
			sb.Draw(px, new Rectangle(mid - 2, top, 4, height), new Color(198, 189, 255) * pulse);
		}
	}
}

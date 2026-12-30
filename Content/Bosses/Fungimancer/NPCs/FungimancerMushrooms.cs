using System;
using Cogpunk.Content.Bosses.Fungimancer.Projectiles;
using Cogpunk.Content.Elites;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using A = Cogpunk.Content.Bosses.Fungimancer.MushroomArtData;

namespace Cogpunk.Content.Bosses.Fungimancer.NPCs
{
	/// <summary>
	/// Shared rules of the Fungimancer's mushrooms (NPCs because players can hit them, as vanilla's Detonating Bubbles): they
	/// belong to the boss in <c>ai[0]</c> and pop when it is gone; they never count as kills (no banners, no tally, no crit slow
	/// motion: vanilla's <c>PositiveNPCTypesExcludedFromDeathTally</c>), are never elites (<see cref="CogpunkSets.NeverElite"/>, 0.82.0), take no
	/// natural-spawn room, drop nothing, hide from the bestiary; the server decides their bursts and sends them.
	/// </summary>
	public abstract class FungimancerMushroom : CogpunkNPC
	{
		public override void SetStaticDefaults() {
			NPCID.Sets.PositiveNPCTypesExcludedFromDeathTally[Type] = true;
			CogpunkSets.NeverElite[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
		}

		protected void Common() {
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.knockBackResist = 0f;
			NPC.npcSlots = 0f;
			NPC.value = 0f;
			NPC.aiStyle = -1;
			NPC.lavaImmune = true;
		}

		/// <summary>The boss this belongs to, alive and still the Fungimancer; null otherwise.</summary>
		protected NPC Boss {
			get {
				int i = (int)NPC.ai[0];
				return i >= 0 && i < Main.maxNPCs && Main.npc[i].active && Main.npc[i].ModNPC is Fungimancer ? Main.npc[i] : null;
			}
		}

		/// <summary>The server: gone at once (no death, no loot), the removal sent.</summary>
		protected void Vanish() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			NPC.life = 0;
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		/// <summary>Draws a cell of one of their sheets (<see cref="MushroomArtData"/>: equal cells, 2 px between them) with what glows on it, its foot at
		/// <paramref name="foot"/> (in the world; on the 2 px grid). Nothing when the sheet is another one (a missing picture).</summary>
		protected static void DrawCell(SpriteBatch sb, Texture2D tex, Texture2D glow, int column, int row, int wide, int high, int footX, int footY, Vector2 foot, Color light) {
			Rectangle src = new(column * (wide + 2), row * (high + 2), wide, high);
			if (src.X < 0 || src.Y < 0 || src.Right > tex.Width || src.Bottom > tex.Height) {
				return;
			}
			Vector2 at = foot - Main.screenPosition - new Vector2(footX, footY);
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			sb.Draw(tex, at, src, light);
			if (glow != null) {
				sb.Draw(glow, at, src, Color.White);
			}
		}
	}

	/// <summary>
	/// The mushrooms he rains: it drifts down at <see cref="FallSpeed"/> swaying side to side; its touch hurts and
	/// confuses; shot down or landing (on a block, in a liquid, or after <see cref="MaxAge"/>) it bursts into a <see
	/// cref="SporeCloud"/>. It only appears where the air is open all the way down to its fighter (<see
	/// cref="Fungimancer.OpenFall"/>, 0.16.0) and can't burst on the ground for its first <see cref="Grace"/> ticks.
	/// <para>0.82.0: drawn anew, a glowing cap that opens and closes like a jellyfish as it sinks (<see cref="PulseTicks"/>), leaning into its sway, its gills full of
	/// the spores it carries; its hitbox is its cap and stalk (<see cref="Wide"/> x <see cref="High"/>, 20 x 20 before; the threads under it are left out).</para>
	/// </summary>
	public class FloatyMushroom : FungimancerMushroom
	{
		public const int Life = 40, ContactDamage = Fungimancer.RainDamage, CloudDamage = Fungimancer.CloudDamage, ConfusionTicks = 120, Grace = 20, MaxAge = 900;
		public const float FallSpeed = 1.5f, SwayX = 1.1f, SwayRate = 0.05f;
		public const int Wide = 30, High = 28, PulseTicks = 48;

		private static Asset<Texture2D> glow;

		private ref float Age => ref NPC.ai[2];

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			if (!Main.dedServ) {
				glow = ModContent.Request<Texture2D>(Texture + "_Glow");
			}
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			NPC.width = Wide;
			NPC.height = High;
			SetExpertStats(Life, ContactDamage, 0);
			Common();
			NPC.HitSound = SoundID.NPCHit1;
			NPC.DeathSound = SoundID.Item16 with { Pitch = 0.3f };
		}

		public override void AI() {
			Age++;
			float sway = MathF.Cos(Age * SwayRate + NPC.ai[1]);
			NPC.velocity = new Vector2(sway * SwayX, FallSpeed);
			NPC.spriteDirection = 1;
			if (!Main.dedServ) {
				Lighting.AddLight(NPC.Center + new Vector2(0f, 6f), 0.24f, 0.20f, 0.36f);
				if (Main.rand.NextBool(9)) {                                  // it leaks
					SporeArt.Spore(NPC.Bottom + new Vector2(Main.rand.NextFloat(-9f, 9f), -8f), new Vector2(NPC.velocity.X * 0.3f, Main.rand.NextFloat(0.2f, 0.7f)), Main.rand.Next(26, 54), SporeArt.Orchid);
				}
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (Boss == null) {
				Vanish();
				return;
			}
			bool landed = Age > Grace && (NPC.wet || Collision.SolidCollision(NPC.BottomLeft - new Vector2(0f, 6f), NPC.width, 8));
			if (landed || Age >= MaxAge) {
				Burst();
				Vanish();
			}
			if ((int)Age % 60 == 0) {
				NPC.netUpdate = true;
			}
		}

		/// <summary>The server: its spore cloud.</summary>
		private void Burst() {
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center, Vector2.Zero, ModContent.ProjectileType<SporeCloud>(),
				ExpertStats.HostileProjectile(NPC, CloudDamage), 0f, out _);
		}

		public override void OnKill() {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				Burst();                                             // shot down: it bursts as well
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			target.AddBuff(BuffID.Confused, ConfusionTicks);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			SporeArt.Shatter(NPC.Center, NPC.life > 0 ? 2 : 10, NPC.life > 0 ? 1.6f : 3f, new Color(4, 155, 157), new Color(196, 250, 214));
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			int step = (int)((Age + NPC.ai[1] * 8f) * A.DriftSteps / PulseTicks) % A.DriftSteps, half = A.DriftLeans / 2;
			int lean = half + (int)MathF.Round(MathHelper.Clamp(NPC.velocity.X / SwayX, -1f, 1f) * half);
			SporeArt.Glow(spriteBatch, NPC.Bottom - new Vector2(0f, 12f), 58f, SporeArt.Orchid, 0.24f);      // the light of its gills
			DrawCell(spriteBatch, TextureAssets.Npc[Type].Value, glow?.IsLoaded == true ? glow.Value : null, Math.Clamp(step, 0, A.DriftSteps - 1), Math.Clamp(lean, 0, A.DriftLeans - 1),
				A.DriftWidth, A.DriftHeight, A.DriftX, A.DriftY, NPC.Bottom, NPC.GetAlpha(drawColor));
			return false;
		}
	}

	/// <summary>
	/// The orbiting toadstools: six red caps circling him at <see cref="Radius"/> (their slot in <c>ai[1]</c>, their
	/// age in <c>ai[2]</c>), hurting what they touch; in their last second they swell; at <see cref="Hatch"/> (6 s)
	/// the server turns each into 1-2 <see cref="Toadstool"/>s (the boss's own: no loot; never more than <see
	/// cref="MaxToads"/> of his alive).
	/// <para>0.82.0: drawn anew; they spin, lean into their ring, and in that last second something in them throbs and opens its eyes. Their hitbox follows (<see cref="Wide"/> x <see
	/// cref="High"/>, 28 x 28 before).</para>
	/// </summary>
	public class OrbitMushroom : FungimancerMushroom
	{
		public const int Life = 250, ContactDamage = Fungimancer.OrbitDamage, Defense = 10, Hatch = 360, SwellAt = 300, MaxToads = 8;
		public const float Radius = 7f * 16f, Spin = 0.035f;
		public const int Wide = 34, High = 34;
		/// <summary>The toadstool's hitbox (its rig data's body box), the room each hatched toad needs.</summary>
		public const int ToadWidth = ToadstoolRigData.BodyRight - ToadstoolRigData.BodyLeft, ToadHeight = -ToadstoolRigData.BodyTop;

		private static Asset<Texture2D> glow;

		private ref float Age => ref NPC.ai[2];

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			if (!Main.dedServ) {
				glow = ModContent.Request<Texture2D>(Texture + "_Glow");
			}
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			NPC.width = Wide;
			NPC.height = High;
			SetExpertStats(Life, ContactDamage, Defense);
			Common();
			NPC.HitSound = SoundID.NPCHit1;
			NPC.DeathSound = SoundID.NPCDeath1 with { Pitch = 0.4f };
		}

		public override void AI() {
			Age++;
			NPC boss = Boss;
			if (boss == null) {
				Vanish();
				return;
			}
			float a = NPC.ai[1] + Age * Spin;
			Vector2 spot = boss.Center + a.ToRotationVector2() * Radius;
			NPC.velocity = spot - NPC.Center;                        // it rides the ring (its next position is the spot)
			if (!Main.dedServ) {
				Lighting.AddLight(NPC.Center, 0.42f, 0.20f, 0.18f);           // they hurt: seen in the dark as well
			}
			if (!Main.dedServ && Main.rand.NextBool(Age < SwellAt ? 14 : 4)) {
				SporeArt.Spore(NPC.Center + new Vector2(Main.rand.NextFloat(-14f, 14f), 4f), new Vector2(0f, 0.5f), Main.rand.Next(24, 48), Age < SwellAt ? SporeArt.Pink : new Color(140, 228, 88));
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			if (Age >= Hatch) {
				HatchToads(boss);
				Vanish();
			}
			else if ((int)Age % 60 == 0) {
				NPC.netUpdate = true;
			}
		}

		/// <summary>
		/// The server: 1-2 toadstools where it is (fewer when he already has many), a puff of spores. The ring passes through
		/// the rock (the caps ignore tiles), so each toad is set down in the nearest open air round its spot (0.16.0, user:
		/// "spawned frogs are getting stuck inside blocks when spawning to close to terrains": <see cref="SpawnSpots"/>, a
		/// capped search), else round the boss, else not at all.
		/// </summary>
		private void HatchToads(NPC boss) {
			int mine = 0;
			int toad = ModContent.NPCType<Toadstool>();
			foreach (NPC n in Main.ActiveNPCs) {
				if (n.type == toad && n.ai[3] == 1f) {
					mine++;
				}
			}
			int count = Math.Min(Main.rand.Next(1, 3), MaxToads - mine);
			for (int k = 0; k < count; k++) {
				Vector2 want = new(NPC.Center.X + k * 20 - 10, NPC.Bottom.Y);
				if (!SpawnSpots.TryFindClear(want, ToadWidth, ToadHeight, SpawnSpots.MaxRadius, out Vector2 at)
					&& !SpawnSpots.TryFindClear(boss.Center, ToadWidth, ToadHeight, SpawnSpots.MaxRadius, out at)) {
					continue;                                            // buried on every side: no toad rather than a stuck one
				}
				if (SafeSpawn.TryNewNPC(new EliteEscortSource(NPC), (int)at.X, (int)at.Y, toad, out NPC t, ai3: 1f)) {   // his own: never an elite
					t.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), -3f);
					t.netUpdate = true;
				}
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			SporeArt.Shatter(NPC.Center, NPC.life > 0 ? 2 : 14, NPC.life > 0 ? 1.8f : 3.6f, CapRed, CapSpot);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			int age = (int)Age, picture;
			if (age < SwellAt) {
				int lean = NPC.velocity.X < -1.3f ? 0 : NPC.velocity.X > 1.3f ? 2 : 1;
				picture = lean * A.CapTurns + (age / 2 + (int)(NPC.ai[1] * 9f)) % A.CapTurns;
			}
			else {
				picture = A.CapLeans * A.CapTurns + Math.Clamp((age - SwellAt) * A.CapSwell / (Hatch - SwellAt), 0, A.CapSwell - 1);
			}
			DrawCell(spriteBatch, TextureAssets.Npc[Type].Value, glow?.IsLoaded == true ? glow.Value : null, picture % A.CapTurns, picture / A.CapTurns, A.CapWidth, A.CapHeight, A.CapX, A.CapY,
				NPC.Bottom, Color.Lerp(NPC.GetAlpha(drawColor), Color.White, 0.35f));
			return false;
		}

		internal static readonly Color CapRed = new(206, 74, 56), CapSpot = new(250, 246, 230);

		/// <summary>Clients: a toad has burst out of one: pieces of its cap, a little cloud (it hurts nobody).</summary>
		internal static void HatchLook(Vector2 at) {
			SporeArt.Shatter(at, 16, 4.2f, CapRed, CapSpot);
			SporeArt.Burst(at, 10, 3f);
			SporeArt.AddPuff(at, new Vector2(20f, 17f), 34, 0.55f);
		}
	}

	/// <summary>
	/// The rainbow mushroom he channels: it grows over his raised hands in 6 stages; its death stuns him (<see
	/// cref="Fungimancer.MushroomDestroyed"/>); if it still stands when his channel ends, he blows it up himself.
	/// Harmless to touch. Its life (<see cref="Life"/>, Expert) is a damage race for the 5 s.
	/// <para>0.82.0: drawn anew, its whole growth in <see cref="MushroomArtData.RainPictures"/> pictures: a spurt for every stage of its hitbox, its colours running down over it
	/// faster and faster, cracks with the light in them at the end; rays behind it (<see cref="SporeArt.DrawHalo"/>), spores drawn into it.</para>
	/// </summary>
	public class ChannelMushroom : FungimancerMushroom
	{
		public const int Life = 3600, Stages = 6, ShakeTicks = 60;

		/// <summary>
		/// Each growth stage's sprite, game px: the hitbox grows with it, so a sprout is not hit through the air where
		/// the full cap will be.
		/// </summary>
		private static readonly Point[] StageSize = { new(32, 22), new(40, 30), new(52, 36), new(60, 44), new(72, 52), new(84, 58) };

		private static Asset<Texture2D> glow;

		private ref float Age => ref NPC.ai[1];

		/// <summary>The growth stage (every side derives it from the synced age).</summary>
		private int Stage => Math.Clamp((int)(Age * Stages / Fungimancer.ChannelTicks), 0, Stages - 1);

		/// <summary>The hitbox to the stage's size, its bottom kept where it was (it grows up from his hands).</summary>
		private void FitStage() {
			Point size = StageSize[Stage];
			if (NPC.width == size.X && NPC.height == size.Y) {
				return;
			}
			Vector2 bottom = NPC.Bottom;
			NPC.width = size.X;
			NPC.height = size.Y;
			NPC.Bottom = bottom;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			if (!Main.dedServ) {
				glow = ModContent.Request<Texture2D>(Texture + "_Glow");
			}
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			NPC.width = StageSize[0].X;
			NPC.height = StageSize[0].Y;
			SetExpertStats(Life, 0, 0);
			NPC.damage = 0;
			Common();
			NPC.HitSound = SoundID.NPCHit13;
			NPC.DeathSound = SoundID.Item27 with { Pitch = -0.3f };
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		public override void AI() {
			Age++;
			NPC boss = Boss;
			if (boss == null || boss.ModNPC is not Fungimancer f || !f.Channeling) {
				Vanish();
				return;
			}
			FitStage();
			Vector2 spot = f.ChannelPoint - new Vector2(0f, NPC.height * 0.5f);
			NPC.velocity = spot - NPC.Center;
			if (!Main.dedServ) {
				float fed = Age / Fungimancer.ChannelTicks;
				Lighting.AddLight(NPC.Center, Vector3.Lerp(new Vector3(0.6f, 0.4f, 0.6f), Spectrum.At((int)Age / 9).ToVector3(), 0.45f) * (0.7f + 0.7f * fed));
				for (int k = 0; k < 1 + (int)(fed * 2.2f); k++) {                // drawn in from all round, a colour each
					Vector2 way = Main.rand.NextVector2CircularEdge(1f, 1f);
					float far = Main.rand.NextFloat(80f, 150f);
					int life = Main.rand.Next(20, 30);
					SporeArt.Spark(NPC.Center + way * far, -way * (far * 1.9f / life), life, Spectrum.At((int)Age / 3 + k));
				}
			}
		}

		public override void OnKill() {
			if (Main.netMode != NetmodeID.MultiplayerClient && Boss?.ModNPC is Fungimancer f) {
				f.MushroomDestroyed();
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			bool gone = NPC.life <= 0;
			for (int i = 0; i < (gone ? 44 : 2); i++) {
				Vector2 at = NPC.Center + Main.rand.NextVector2Circular(NPC.width * 0.45f, NPC.height * 0.45f), speed = Main.rand.NextVector2Circular(gone ? 6f : 2f, gone ? 6f : 2f);
				if (gone && i % 3 == 0) {
					SporeArt.Chip(at, speed - Vector2.UnitY * 2f, Main.rand.Next(34, 60), Spectrum.At(i));
				}
				else {
					SporeArt.Spore(at, speed, Main.rand.Next(24, 60), Spectrum.At(i));
				}
			}
			if (gone) {
				SporeArt.AddPuff(NPC.Center, new Vector2(NPC.width * 0.62f, NPC.height * 0.66f), 46, 0.62f);     // all he fed it, let go
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			float fed = MathHelper.Clamp(Age / Fungimancer.ChannelTicks, 0f, 1f);
			SporeArt.DrawHalo(spriteBatch, NPC.Center - new Vector2(0f, NPC.height * 0.16f), NPC.width, fed, (int)Age);
			int picture = Math.Clamp((int)(fed * A.RainPictures), 0, A.RainPictures - 1);
			Vector2 foot = NPC.Bottom;
			if (Age > Fungimancer.ChannelTicks - ShakeTicks && (int)Age / 2 % 2 == 0) {
				foot.X += 2f;                                                 // it can hold no more
			}
			DrawCell(spriteBatch, TextureAssets.Npc[Type].Value, glow?.IsLoaded == true ? glow.Value : null, picture % A.RainColumns, picture / A.RainColumns, A.RainWidth, A.RainHeight, A.RainX, A.RainY,
				foot, Color.Lerp(NPC.GetAlpha(drawColor), Color.White, 0.6f));
			return false;
		}
	}
}

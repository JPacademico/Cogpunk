using System;
using Cogpunk.Content.DisposalFacility.Boss.Projectiles;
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
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>
	/// What the Salamancer burps up (0.77.0, user: "She should burp a big radioactive bubble that floats randomly and bursts sending projectyles arround after 4
	/// seconds, it can be bursted early with damage (still sends projectyles)"). It blows up at her lips for <see cref="Salamancer.BurpGrow"/> ticks, floats off
	/// wherever it likes for <see cref="DriftTicks"/>, brighter and shakier in its last second, and bursts into <see cref="Shots"/> lights. Shot down before
	/// that it bursts all the same, there and then: the players choose where.
	/// <para>An enemy, not a projectile: only those can be hit by weapons. Nobody's kill (no loot, no hearts, no elites, no bestiary page). The server says where it
	/// drifts (<c>ai[2]</c>, <c>ai[3]</c>) and makes the lights; <c>ai[0]</c>: whose it is; <c>ai[1]</c>: its clock.</para>
	/// </summary>
	public class RadiationBubble : CogpunkNPC, IFacilityNative
	{
		public const int Life = 500, TouchDamage = 80;              // Expert: about a second of one player's fire
		public const int DriftTicks = 4 * 60, LastTicks = 60, TurnTicks = 42, Shots = 12;
		public const float ShotSpeed = 5.6f, DriftLeast = 1.1f, DriftMost = 2.3f, Follow = 0.035f;
		public const int Box = 76;                                 // of the 92 px it is across: a square that doesn't reach out of the round of it
		private const int Cell = 104, GrowFrames = 5, FloatFrames = 8, Columns = 2, SheetRows = 7;
		private static Asset<Texture2D> inside, halo;

		private ref float Clock => ref NPC.ai[1];
		private int Whose => (int)NPC.ai[0];

		/// <summary>How far it has swollen at her lips (0 to 1).</summary>
		private float Grown => MathHelper.Clamp(Clock / Salamancer.BurpGrow, 0f, 1f);

		private int Left => Salamancer.BurpGrow + DriftTicks - (int)Clock;

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = 1;
			NPCID.Sets.ProjectileNPC[Type] = true;                  // no elites, no kill to credit (decompiled NPC, EliteNPC.IsHostileBody)
			NPCID.Sets.ImmuneToAllBuffs[Type] = true;
			NPCID.Sets.DontDoHardmodeScaling[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
			inside = DepthLayers.RequestOptional(Texture + "_Inside");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() => inside = halo = null;

		public override void SetDefaults() {
			NPC.width = NPC.height = Box;
			SetExpertStats(Life, TouchDamage, 0);
			NPC.lifeMax = Main.masterMode ? Life * 3 / 2 : Main.expertMode ? Life : Life / 2;      // vanilla scales the touch of such an NPC with the mode, never its life (decompiled NPC.ScaleStats_ApplyGameMode)
			NPC.knockBackResist = 0.35f;
			NPC.noGravity = true;
			NPC.HitSound = SoundID.NPCHit25 with { Pitch = -0.6f, Volume = 0.6f };
			NPC.DeathSound = null;
			NPC.aiStyle = -1;
			NPC.npcSlots = 0f;
			NPC.value = 0f;
			NPC.lavaImmune = true;
		}

		/// <summary>How many of <paramref name="whose"/> are about.</summary>
		public static int Count(int whose) {
			int n = 0, type = ModContent.NPCType<RadiationBubble>();
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.type == type && (int)npc.ai[0] == whose) {
					n++;
				}
			}
			return n;
		}

		private bool TryBoss(out Salamancer boss) {
			int k = Whose;
			boss = k >= 0 && k < Main.maxNPCs && Main.npc[k].active ? Main.npc[k].ModNPC as Salamancer : null;
			return boss != null;
		}

		public override bool CheckActive() => false;                 // it has its own clock

		public override bool? CanFallThroughPlatforms() => true;

		public override bool PreKill() => false;                     // no coins, no hearts (decompiled NPC.NPCLoot)

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return Grown >= 1f;
		}

		public override void AI() {
			Clock++;
			bool server = Main.netMode != NetmodeID.MultiplayerClient, alive = TryBoss(out Salamancer boss);
			if (server && (!alive || boss.IsDying)) {                 // nothing of her outlives her
				Vanish();
				return;
			}
			if (Clock <= Salamancer.BurpGrow) {
				if (alive && boss.Burping) {
					NPC.Center = boss.Lips(24f + 68f * Grown);
					NPC.velocity = Vector2.Zero;
				}
				else {
					Clock = Salamancer.BurpGrow;
				}
				if (server && Clock >= Salamancer.BurpGrow) {
					NPC.ai[2] = (alive ? boss.NPC.direction : 1) * DriftMost;
					NPC.ai[3] = -0.7f;
					NPC.velocity = new Vector2(NPC.ai[2], NPC.ai[3]);
					NPC.netUpdate = true;
				}
			}
			else {
				Float(server);
				if (server && Left <= 0) {
					NPC.StrikeInstantKill();                         // every side hears of it as of any other death (HitEffect)
					return;
				}
			}
			MathSafety.Sanitize(ref NPC.velocity);
			if (Main.dedServ) {
				return;
			}
			float last = Left < LastTicks ? 1f - Left / (float)LastTicks : 0f;
			Lighting.AddLight(NPC.Center, 0.22f + 0.4f * last, 0.72f + 0.5f * last, 0.10f + 0.1f * last);
			if (Main.rand.NextBool(last > 0f ? 2 : 6) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(NPC.Center + Main.rand.NextVector2CircularEdge(44f, 44f), new Vector2(0f, 0.8f));
			}
			if (last > 0f && Left % Math.Max(5, 16 - (int)(12f * last)) == 0) {
				SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.4f + 1.1f * last, Volume = 0.35f + 0.4f * last, MaxInstances = 3 }, NPC.Center);
			}
		}

		/// <summary>Wherever it likes: the server gives it another way every so often, away from walls, floor and ceiling; every side eases it that way.</summary>
		private void Float(bool server) {
			if (server && ((int)Clock - Salamancer.BurpGrow) % TurnTicks == 0) {
				float a = Main.rand.NextFloat(MathHelper.TwoPi), v = Main.rand.NextFloat(DriftLeast, DriftMost);
				Vector2 want = new Vector2(MathF.Cos(a), MathF.Sin(a) * 0.8f) * v;
				Vector2 c = NPC.Center;
				if (Blocked(c + new Vector2(0f, 110f))) {
					want.Y = -Math.Abs(want.Y) - 0.4f;
				}
				else if (Blocked(c - new Vector2(0f, 90f))) {
					want.Y = Math.Abs(want.Y);
				}
				if (Blocked(c + new Vector2(Math.Sign(want.X) * 130f, 0f))) {
					want.X = -want.X;
				}
				NPC.ai[2] = want.X;
				NPC.ai[3] = want.Y;
				NPC.netUpdate = true;
			}
			if (NPC.collideX) {
				NPC.velocity.X = -NPC.oldVelocity.X * 0.7f;
				NPC.ai[2] = Math.Abs(NPC.ai[2]) * Math.Sign(NPC.velocity.X == 0f ? 1f : NPC.velocity.X);
			}
			if (NPC.collideY) {
				NPC.velocity.Y = -NPC.oldVelocity.Y * 0.7f;
				NPC.ai[3] = Math.Abs(NPC.ai[3]) * Math.Sign(NPC.velocity.Y == 0f ? -1f : NPC.velocity.Y);
			}
			Vector2 way = new(NPC.ai[2], NPC.ai[3] + 0.35f * MathF.Sin(Clock * 0.08f));
			NPC.velocity += (way - NPC.velocity) * Follow;
		}

		private static bool Blocked(Vector2 at) {
			Point t = at.ToTileCoordinates();
			return !TileSafety.InWorld(t.X, t.Y, 10) || WorldGen.SolidTile(t.X, t.Y) || Main.tile[t.X, t.Y].LiquidAmount > 60;
		}

		private void Vanish() {
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		/// <summary>Every side: a hit makes it shiver; the last one, a player's or its own, bursts it: the server throws the lights, everybody sees it.</summary>
		public override void HitEffect(NPC.HitInfo hit) {
			if (NPC.life > 0) {
				if (!Main.dedServ) {
					for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
						SludgeSystem.Mote(NPC.Center + Main.rand.NextVector2Circular(40f, 40f), Main.rand.NextVector2Circular(2f, 2f));
					}
				}
				return;
			}
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				float off = Main.rand.NextFloat(MathHelper.TwoPi);
				for (int k = 0; k < Shots; k++) {
					Vector2 way = (off + MathHelper.TwoPi * k / Shots).ToRotationVector2();
					SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Center + way * 34f, way * ShotSpeed, ModContent.ProjectileType<FissionOrb>(), ExpertStats.HostileProjectile(NPC, Salamancer.OrbDamage), 2f, out _);
				}
			}
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.3f, Volume = 1f }, NPC.Center);
			SoundEngine.PlaySound(SoundID.Item54 with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
			FrameBurst.TryPlay<BubbleBurst>(NPC.Center);
			for (int k = 0; k < 30 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 way = Main.rand.NextVector2CircularEdge(1f, 1f);
				SludgeSystem.Mote(NPC.Center + way * 40f, way * Main.rand.NextFloat(1f, 6f));
			}
		}

		/// <summary>The rim, what floats in it and its glints are pixels; the light it is full of is laid on what is behind it, so one sees through.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			int frame = Clock < Salamancer.BurpGrow ? Math.Clamp((int)(Grown * GrowFrames), 0, GrowFrames - 1) : GrowFrames + (int)Clock / 6 % FloatFrames;
			Rectangle source = new(frame / SheetRows * (Cell + 2), frame % SheetRows * (Cell + 2), Cell, Cell);
			float last = Left < LastTicks ? 1f - Math.Max(0, Left) / (float)LastTicks : 0f;
			Vector2 at = NPC.Center - screenPos;
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			if (last > 0f && (int)Clock / 2 % 2 == 0) {
				at.X += 2f;
			}
			float pulse = 0.5f + 0.5f * MathF.Sin(Clock * (0.12f + 0.35f * last));
			if (halo?.IsLoaded == true) {
				spriteBatch.Draw(halo.Value, at, null, new Color(80, 210, 10, 0) * (0.35f + 0.4f * last * pulse), 0f, halo.Size() * 0.5f, (60f + 130f * Grown + 50f * last) / halo.Width(), SpriteEffects.None, 0f);
			}
			Vector2 origin = new(Cell * 0.5f);
			if (inside?.IsLoaded == true) {
				spriteBatch.Draw(inside.Value, at, source, new Color(255, 255, 255, 0) * (0.55f + 0.45f * last * pulse), 0f, origin, 1f, SpriteEffects.None, 0f);
			}
			spriteBatch.Draw(TextureAssets.Npc[Type].Value, at, source, Color.Lerp(drawColor, Color.White, 0.7f), 0f, origin, 1f, SpriteEffects.None, 0f);
			return false;
		}
	}

	/// <summary>The skin of it, torn open.</summary>
	public class BubbleBurst : FrameBurst
	{
		protected override int Cell => 144;
		protected override int Frames => 6;
		protected override int TicksPerFrame => 3;
		protected override Vector3 Light => new(0.7f, 1.4f, 0.2f);
	}
}

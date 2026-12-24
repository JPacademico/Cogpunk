using System;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Witch.MockingWitchRigData;

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>
	/// The witch of "Shes Mocking You!" (<see cref="MockingWitchSystem"/>, which sends her): she crosses the night sky on her broom at
	/// the Lightning Boots' speed (<see cref="FlySpeed"/>, decompiled 1.4.4 <c>Player.accRunSpeed</c> 6.75), lobs explosive pumpkins
	/// (<see cref="WitchPumpkin"/>) at whoever is under her and laughs. A race and a DPS check: <see cref="Life"/> to get through while
	/// she is in reach, little damage back.
	/// <list type="bullet">
	/// <item><b>Course</b>: straight on, <see cref="ClearAbove"/> tiles over the highest ground ahead of her, never more than <see
	/// cref="MaxAbove"/> tiles over the ground under the nearest player unless a hill stands in the way; nothing stops her (she passes
	/// through blocks, takes no knockback).</item>
	/// <item><b>Throw</b>: a pumpkin comes out and is held over her hat for <see cref="HoldTicks"/> ticks (the warning), then flies in an
	/// arc at a player's place, a little off.</item>
	/// <item><b>Laugh</b>: when she is first seen, when a pumpkin catches somebody, and before she goes.</item>
	/// <item><b>She goes</b> after <see cref="FlightTicks"/> ticks in a puff of magic (or at the world's edge), or quietly once no living
	/// player has had her on the screen for <see cref="LostTicks"/> ticks.</item>
	/// </list>
	/// The server decides (ai[0] what she does, ai[1] its clock, ai[2] her course -1/1, ai[3] the height she makes for); every side flies
	/// and draws her from that. No contact damage; hidden from the bestiary (a secret); a miniboss for the effects that ask (no elite
	/// form, no stun-locks, town NPCs safe while she is about).
	/// </summary>
	public class MockingWitch : GridWalkerNPC
	{
		private enum Act { Fly, Throw, Laugh, Vanish }

		public const int Life = 36000, Defense = 10;                   // 0.70.0, user: "reduce health for the flying witch to 36k" (42,000 before)
		public const int Width = 52, Height = 64;
		public const float FlySpeed = 6.75f;
		public const int FlightTicks = 30 * 60, LostTicks = 90, UnseenTicks = 600;
		public const float ClimbSpeed = 3f, ClimbAccel = 0.12f;
		public const float BobHeight = 7f;
		public const int BobTicks = 110;
		// heights and scans, in tiles
		public const int ClearAbove = 17, FeetAbove = 13, MaxAbove = 26, HillClear = 6, SkyMargin = 45;
		public const int ScanAbove = 45, ScanDepth = 90, ScanColumns = 20, ScanStep = 2, FootDepth = 45, HeightEvery = 12;
		public const float HeightStep = 16f;                           // px the height must change by before it is sent
		// what a 1920 x 1200 view shows (vanilla's widest), and a wider one she may not vanish inside of
		public const float SeenX = 960f, SeenY = 600f, LostX = 1344f, LostY = 784f;
		// the throw
		public const int HoldTicks = 26, ReleaseTick = 41, ThrowEnd = 54;
		public const int FirstThrow = 20, ThrowGapMin = 24, ThrowGapMax = 48;
		public const float ThrowRangeX = 760f, ThrowRangeY = 900f, ThrowSpread = 56f;
		public const int PumpkinDamage = 24;                           // Expert; user: "She should not deal much damage"
		public const float PumpkinKnockback = 4f;
		// the laugh and the puff
		public const int LaughFrameTicks = 5, LaughTicks = LaughFrameTicks * R.LaughFrames, LaughEvery = 240;
		public const int VanishTicks = 24, HiddenAfter = 8;
		public const int FlyFrameTicks = 5;

		/// <summary>The throw's frames end at these ticks of it: out it comes, over the hat (the hold), the swing, away, back on the
		/// stick.</summary>
		private static readonly byte[] ThrowFrameEnds = { 4, 8, 12, 38, ReleaseTick, 45, 49, ThrowEnd };

		private static readonly SoundStyle Cackle = SoundID.Zombie105 with { Pitch = 0.55f, PitchVariance = 0.08f, Volume = 0.9f, MaxInstances = 1 };
		private static readonly SoundStyle ThrowSound = SoundID.Item1 with { Pitch = -0.2f, Volume = 0.9f };
		private static readonly SoundStyle LightSound = SoundID.Item20 with { Pitch = 0.3f, Volume = 0.6f };
		private static readonly string[] GoreNames = { "MockingWitch_GoreHat", "MockingWitch_GoreCape", "MockingWitch_GoreHandle",
			"MockingWitch_GoreBrush", "MockingWitch_GoreBoot", "MockingWitch_GoreBoot", "MockingWitch_GoreGourd" };

		private static Asset<Texture2D> far, near, glow;
		private static int trackedIndex = -1;
		private static uint trackedSeen;

		// server
		private int flight, unseen, nextThrow = FirstThrow, sinceLaugh = LaughEvery;
		private bool seen, gloat, leaving;
		// clients: what was last played
		private int lastAct = -1;

		private Act Doing => (Act)State;
		private int Course => NPC.ai[2] < 0f ? -1 : 1;
		private ref float Goal => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int Columns => R.Columns;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;

		/// <summary>She is about: updated this tick or the last, on this side.</summary>
		public static bool Alive => trackedIndex >= 0 && trackedIndex < Main.maxNPCs && Main.GameUpdateCount - trackedSeen <= 2
			&& Main.npc[trackedIndex].active && Main.npc[trackedIndex].ModNPC is MockingWitch;

		/// <summary>Server or singleplayer: a pumpkin caught somebody; she has to laugh.</summary>
		internal static void Gloat() {
			if (Alive && Main.npc[trackedIndex].ModNPC is MockingWitch witch) {
				witch.gloat = true;
			}
		}

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			far = near = glow = null;
			trackedIndex = -1;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true };   // a secret
			NPCID.Sets.NeedsExpertScaling[Type] = true;                // no contact damage: vanilla would skip her life's mode scaling
			NPCID.Sets.CantTakeLunchMoney[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			CogpunkSets.Miniboss[Type] = true;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, 0, Defense);
			NPC.knockBackResist = 0f;
			NPC.aiStyle = -1;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.lavaImmune = true;
			NPC.dontTakeDamageFromHostiles = true;
			NPC.npcSlots = 0f;                                         // she takes no natural spawn's place
			NPC.value = 0f;
			NPC.rarity = 4;                                            // the Lifeform Analyzer calls her out
			NPC.HitSound = SoundID.NPCHit1 with { Pitch = 0.3f };
			NPC.DeathSound = SoundID.NPCDeath59 with { Pitch = 0.5f };
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => 0f;   // only MockingWitchSystem sends her

		public override bool CheckActive() => false;                       // she leaves by her own rules (Leave)

		/// <summary>Spawned by anything but the quest's clock (a testing tool): a course and a height all the same.</summary>
		public override void OnSpawn(IEntitySource source) {
			if (NPC.ai[2] == 0f) {
				NPC.ai[2] = Main.rand.NextBool() ? 1f : -1f;
			}
			if (Goal <= 0f) {
				Goal = NPC.Bottom.Y;
			}
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<ElderWand>(), 1));
		}

		public override void OnKill() {
			MockingWitchSystem.Slain();
		}

		// ---- flying -------------------------------------------------------------------------------------------------------------

		protected override void UpdateState() {
			trackedIndex = NPC.whoAmI;
			trackedSeen = Main.GameUpdateCount;
			if (IsAuthority) {
				Decide();
				if (!NPC.active) {
					return;
				}
			}
			NPC.direction = NPC.spriteDirection = Course;
			NPC.dontTakeDamage = Doing == Act.Vanish;
			if (Doing == Act.Vanish) {
				NPC.velocity *= 0.82f;                                 // she pulls up into her own puff
			}
			else {
				Glide();
			}
			if (!Main.dedServ) {
				Effects();
			}
		}

		private void Glide() {
			NPC.velocity.X = Course * FlySpeed;
			NPC.localAI[0]++;
			float bob = BobHeight * MathF.Sin(NPC.localAI[0] * MathHelper.TwoPi / BobTicks);
			float want = MathHelper.Clamp((Goal + bob - NPC.Bottom.Y) * 0.06f, -ClimbSpeed, ClimbSpeed);
			NPC.velocity.Y += MathHelper.Clamp(want - NPC.velocity.Y, -ClimbAccel, ClimbAccel);
		}

		/// <summary>Server or singleplayer: is she seen, is it over, what next.</summary>
		private void Decide() {
			flight++;
			sinceLaugh++;
			Player closest = Watch(out bool inView, out bool nearView);
			if (closest != null && flight % HeightEvery == 1) {
				float height = CruiseHeight(NPC.Center.X, Course, closest);
				if (Math.Abs(height - Goal) >= HeightStep) {
					Goal = height;
					NPC.netUpdate = true;
				}
			}
			if (Doing == Act.Vanish) {
				if (Timer >= VanishTicks) {
					Leave();
				}
				return;
			}
			if (inView && !seen) {
				seen = true;
				MockingWitchSystem.CameIntoView();
				StartLaugh();
				return;
			}
			unseen = nearView ? 0 : unseen + 1;
			if (seen ? unseen >= LostTicks : flight >= UnseenTicks) {
				Leave();                                               // nobody is looking: no puff to show
				return;
			}
			bool atEdge = Course > 0 ? NPC.Right.X >= (Main.maxTilesX - SkyMargin) * 16f : NPC.Left.X <= SkyMargin * 16f;
			if (atEdge) {
				ChangeState((int)Act.Vanish);
				return;
			}
			switch (Doing) {
				case Act.Fly:
					if (flight >= FlightTicks) {
						leaving = true;                                // the last laugh, then the puff
						StartLaugh();
					}
					else if (gloat && sinceLaugh >= LaughEvery) {
						StartLaugh();
					}
					else if (Timer >= nextThrow) {
						TryThrow();
					}
					break;
				case Act.Throw:
					if (Timer == ReleaseTick) {
						Release();
					}
					if (Timer >= ThrowEnd) {
						nextThrow = Main.rand.Next(ThrowGapMin, ThrowGapMax + 1);
						ChangeState((int)Act.Fly);
					}
					break;
				case Act.Laugh:
					if (Timer >= LaughTicks) {
						nextThrow = FirstThrow;
						ChangeState((int)(leaving ? Act.Vanish : Act.Fly));
					}
					break;
			}
		}

		private void StartLaugh() {
			sinceLaugh = 0;
			gloat = false;
			ChangeState((int)Act.Laugh);
		}

		/// <summary>The living player closest to her, whether any has her in view (<paramref name="inView"/>), and whether any might on a
		/// wider screen (<paramref name="nearView"/>).</summary>
		private Player Watch(out bool inView, out bool nearView) {
			inView = nearView = false;
			Player closest = null;
			float best = float.MaxValue;
			Vector2 me = NPC.Center;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost) {
					continue;
				}
				float dx = Math.Abs(player.Center.X - me.X), dy = Math.Abs(player.Center.Y - me.Y);
				inView |= dx <= SeenX && dy <= SeenY;
				nearView |= dx <= LostX && dy <= LostY;
				if (dx + dy < best) {
					best = dx + dy;
					closest = player;
				}
			}
			return closest;
		}

		/// <summary>Server: gone, quietly, as vanilla despawns (decompiled <c>NPC.CheckActive</c>): no loot, no death.</summary>
		private void Leave() {
			MockingWitchSystem.GotAway(seen);
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NPC.netSkip = -1;
				NPC.life = 0;
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		/// <summary>The height (world px, for her hitbox's bottom) to fly at over <paramref name="x"/> heading <paramref name="course"/>, with
		/// <paramref name="near"/> the player closest to her: over the highest ground on her way, and over that player's ground, but low
		/// enough to stay on their screen when no hill is in the way. Capped scans, no allocation.</summary>
		internal static float CruiseHeight(float x, int course, Player near) {
			float foot = FootLine(near);
			int from = (int)(foot / 16f) - ScanAbove;
			int column = (int)(x / 16f);
			int top = from + ScanDepth;
			for (int k = -2; k < ScanColumns; k++) {
				top = Math.Min(top, GroundTop(column + course * k * ScanStep, from, ScanDepth));
			}
			float ground = top * 16f;
			float height = Math.Min(ground - ClearAbove * 16f, foot - FeetAbove * 16f);
			height = Math.Max(height, foot - MaxAbove * 16f);
			height = Math.Min(height, ground - HillClear * 16f);
			return Math.Max(height, SkyMargin * 16f);
		}

		/// <summary>The top row of the first ground (a solid block or a liquid; not platforms) in a column, from row <paramref name="from"/>
		/// down; <paramref name="from"/> + <paramref name="depth"/> when there is none.</summary>
		private static int GroundTop(int i, int from, int depth) {
			for (int j = Math.Max(from, 0); j < from + depth; j++) {
				if (!TileSafety.TryGetTile(i, j, out Tile tile)) {
					break;
				}
				if (tile.LiquidAmount > 0 || tile.HasUnactuatedTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType]) {
					return j;
				}
			}
			return from + depth;
		}

		/// <summary>The ground (or the platform) under a player, world px; their own feet when they are far up in the air.</summary>
		private static float FootLine(Player player) {
			int i = (int)(player.Center.X / 16f), from = (int)(player.Bottom.Y / 16f);
			for (int j = from; j < from + FootDepth; j++) {
				if (!TileSafety.TryGetTile(i, j, out Tile tile)) {
					break;
				}
				if (tile.LiquidAmount > 0 || tile.HasUnactuatedTile && Main.tileSolid[tile.TileType]) {
					return j * 16f;
				}
			}
			return player.Bottom.Y;
		}

		// ---- throwing -----------------------------------------------------------------------------------------------------------

		/// <summary>A point of the rig (<see cref="R"/>, given facing left) in the world.</summary>
		private Vector2 At(float x, float y) => NPC.Bottom + new Vector2(-x * Course, y);

		/// <summary>Server: a random living player under her within reach becomes the target of a throw.</summary>
		private void TryThrow() {
			Player pick = null;
			int count = 0;
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost) {
					continue;
				}
				Vector2 d = player.Center - NPC.Center;
				if (Math.Abs(d.X) <= ThrowRangeX && d.Y > 0f && d.Y <= ThrowRangeY && Main.rand.NextBool(++count)) {
					pick = player;
				}
			}
			if (pick == null) {
				Timer = nextThrow - 10f;                               // looks again in a moment
				return;
			}
			NPC.target = pick.whoAmI;
			ChangeState((int)Act.Throw);
		}

		/// <summary>Server: the pumpkin leaves her hand on an arc that comes down round the target (where they will be if they run on for
		/// half its flight, give or take <see cref="ThrowSpread"/> px).</summary>
		private void Release() {
			if (NPC.target < 0 || NPC.target >= Main.maxPlayers || !Main.player[NPC.target].active || Main.player[NPC.target].dead) {
				return;
			}
			Player player = Main.player[NPC.target];
			Vector2 from = At(R.ReleaseX, R.ReleaseY);
			Vector2 to = player.Center;
			float time = MathHelper.Clamp(34f + Vector2.Distance(from, to) * 0.05f, 40f, 78f);
			to.X += player.velocity.X * time * 0.5f + Main.rand.NextFloat(-ThrowSpread, ThrowSpread);
			Vector2 velocity = new(MathHelper.Clamp((to.X - from.X) / time, -12f, 12f),
				MathHelper.Clamp((to.Y - from.Y) / time - 0.5f * WitchPumpkin.Gravity * time, -7f, 9f));
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, velocity, ModContent.ProjectileType<WitchPumpkin>(),
				ExpertStats.HostileProjectile(NPC, PumpkinDamage), PumpkinKnockback, out _);
		}

		// ---- what the players see and hear --------------------------------------------------------------------------------------

		protected override int PickFrame() {
			switch (Doing) {
				case Act.Throw:
					int k = 0;
					while (k < ThrowFrameEnds.Length - 1 && Timer > ThrowFrameEnds[k]) {
						k++;
					}
					return R.Throw + k;
				case Act.Laugh:
					return R.Laugh + Math.Clamp((int)Timer / LaughFrameTicks, 0, R.LaughFrames - 1);
				default:
					return R.Fly + (int)NPC.localAI[0] / FlyFrameTicks % R.FlyFrames;
			}
		}

		/// <summary>Moonlight and her lantern: never lost against the night; gone once the puff covers her.</summary>
		public override Color? GetAlpha(Color drawColor) {
			if (Doing == Act.Vanish && Timer > HiddenAfter) {
				return Color.Transparent;
			}
			return new Color(Math.Max(drawColor.R, (byte)150), Math.Max(drawColor.G, (byte)146), Math.Max(drawColor.B, (byte)170));
		}

		protected override float GlowStrength => Doing == Act.Vanish && Timer > HiddenAfter ? 0f : 1f;

		private void Effects() {
			Lighting.AddLight(At(R.LanternX, R.LanternY), 0.85f, 0.5f, 0.14f);
			if (State != lastAct) {
				lastAct = State;
				switch (Doing) {
					case Act.Laugh:
						SoundEngine.PlaySound(Cackle, NPC.Center);
						break;
					case Act.Vanish:
						WitchPuff.Burst(NPC.Center);
						break;
				}
			}
			if (Doing == Act.Vanish) {
				return;
			}
			if (Doing == Act.Throw) {
				if (Timer == ThrowFrameEnds[2]) {
					SoundEngine.PlaySound(LightSound, NPC.Center);         // the pumpkin's face lights up: the warning
				}
				if (Timer == ReleaseTick) {
					SoundEngine.PlaySound(ThrowSound, NPC.Center);
				}
				if (Timer > ThrowFrameEnds[1] && Timer <= ThrowFrameEnds[3]) {
					Vector2 held = At(R.HeldX, R.HeldY);
					Lighting.AddLight(held, 0.9f, 0.45f, 0.1f);
					if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
						&& SafeSpawn.TryNewDust(held - new Vector2(8f), 16, 16, DustID.Torch, out Dust ember)) {
						ember.noGravity = true;
						ember.velocity = NPC.velocity * 0.6f + new Vector2(0f, -1.2f);
					}
				}
			}
			// magic falls off the twigs behind her
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(At(R.BrushX, R.BrushY) - new Vector2(6f, 8f), 12, 16, Main.rand.NextBool(3) ? DustID.Enchanted_Gold : DustID.PurpleTorch,
					out Dust spark)) {
				spark.noGravity = true;
				spark.velocity = new Vector2(NPC.velocity.X * 0.25f, Main.rand.NextFloat(-0.6f, 0.8f));
				spark.scale = Main.rand.NextFloat(0.9f, 1.4f);
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 26;
			for (int k = 0; k < count; k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 3 == 0 ? DustID.PurpleTorch : DustID.Blood, out Dust d, hit.HitDirection * 2f, -1f)) {
					d.noGravity = k % 3 == 0;
				}
			}
			if (NPC.life > 0) {
				return;
			}
			WitchPuff.Burst(NPC.Center);
			foreach (string name in GoreNames) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center + Main.rand.NextVector2Circular(18f, 20f),
						new Vector2(Course * 2.5f, -2f) + Main.rand.NextVector2Circular(3.5f, 3f), gore.Type, out _);
				}
			}
		}
	}
}

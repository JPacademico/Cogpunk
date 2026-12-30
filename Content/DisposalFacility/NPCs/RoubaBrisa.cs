using System;
using System.IO;
using Cogpunk.Content.Banners;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using H = Cogpunk.Content.DisposalFacility.NPCs.RoubaBrisaHangRigData;
using R = Cogpunk.Content.DisposalFacility.NPCs.RoubaBrisaRigData;
using T = Cogpunk.Content.DisposalFacility.NPCs.RoubaBrisaTopRigData;

namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>
	/// Rouba-brisa (0.75.0, user: ""rouba-brisa" a face hugger like small creature that try to jump at the player and controlls the player for 8 seconds if it gets
	/// in contact (sticks on the player face), during this time the player can damage and be damaged by other players, it gets out early if another player kills the
	/// creature on the face of the player (build precise hitboxes)"; redrawn in 0.76.0, user: "the face hugger alien should be smaller so it propperly fits in
	/// player face and look more like a head crafb from half life 2"): a plump thing on four claws, no bigger than a head. It crawls at whoever it is after,
	/// gathers itself (<see cref="WindTicks"/> ticks, its blisters brightening, its front claws off the ground) and leaps underside first; it hurts nobody by
	/// touch.
	/// <list type="bullet">
	/// <item><b>Up the walls</b> (0.77.0, user: "Make so the rouba-brisa can walk on the ceiling and background walls"): three crawls in four it hunts from
	/// above: up the background wall (<see cref="Grip.Wall"/>: any way it likes, seen from its back), onto the ceiling where there is one near (<see
	/// cref="Grip.Ceiling"/>), to a spot over whoever it is after (<see cref="FindPerch"/>), and leaps from there. Where the wall ends it falls. The server
	/// says what it holds on to and where it is going (synced); every side moves it there.</item>
	/// <item><b>On a face</b>: the player it reaches sees it on their own client, as they see every hit on them, and says so (<see cref="RoubaBrisaPacket"/>); the server
	/// checks and holds it there for <see cref="HoldTicks"/> ticks. Every side puts it on the face it holds every tick (<see cref="FacePoint"/>), its box no
	/// bigger than what is drawn there (<see cref="FaceWidth"/> x <see cref="FaceHeight"/>), and it is drawn on the player (<see cref="RoubaBrisaFaceLayer"/>).
	/// What the player does meanwhile is <see cref="BreathStolen"/>'s, who can hurt whom <see cref="StolenPvp"/>'s.</item>
	/// <item><b>Off it</b>: another player's weapon kills it there (its victim's own can't reach it); or its time is up, and it leaps away; nobody can be taken
	/// again for <see cref="BreathStolen.SafeTicks"/> ticks.</item>
	/// </list>
	/// <c>ai[2]</c>: whom it holds, plus one; <c>ai[3]</c>: ticks until it may leap again.
	/// </summary>
	public class RoubaBrisa : GridWalkerNPC, IFacilityNative
	{
		public enum Phase { Crawl, Wind, Leap, Face, Drop }

		/// <summary>What its claws are in while it crawls and gathers itself.</summary>
		public enum Grip : byte { Floor, Wall, Ceiling }

		public const int Life = 300, Defense = 18;                 // Expert; small and quick to die: it does no damage of its own
		public const int BodyWidth = 28, BodyHeight = 18, FaceWidth = 26, FaceHeight = 26;      // on a head: the cap it makes and its claws down to the jaw
		public const int WallBox = 24;                             // on a wall, whichever way it looks: its body from its back
		public const float CrawlSpeed = 3.3f, CrawlAccel = 0.13f, JumpSpeed = 6.8f, LeapSpeed = 12.5f, NpcGravity = 0.3f;
		public const float LeapMin = 3f * 16f, LeapMax = 18f * 16f, LeapHigh = 12f * 16f, DropHigh = 15f * 16f, LandSlide = 0.3f;      // up at somebody, down on somebody
		public const int WindTicks = 34, LeapCooldown = 90, HoldCooldown = 300, MaxLeapTicks = 90, DropTicks = 50, EdgeDepth = 5;
		public const int HoldTicks = 8 * 60;
		public const float SpawnWeight = 0.35f;
		public const int MaxAlive = 2;

		// --- on walls and ceilings ---
		public const float LurkChance = 0.75f, WallTurn = 0.16f;
		public const int PerchHigh = 14, PerchLow = 4, PerchTicks = 24, HuntTicks = 260;

		private static Asset<Texture2D> glow, hang, hangGlow, top, topGlow;
		private static readonly int[] holder = new int[Main.maxPlayers + 1];
		private static uint anyAt;
		private float stride;

		// synced (SendExtraAI)
		private Grip grip;
		private Vector2 perch;                                     // where it is going, off the floor (Zero: at whoever it is after)
		// server
		private bool lurks = true;
		private int stuck;
		private Vector2 was;
		// every side
		private float heading = -MathHelper.PiOver2;

		public Phase CurrentPhase => (Phase)State;
		private ref float Cooldown => ref NPC.ai[3];

		/// <summary>Whom it holds (-1: nobody).</summary>
		public int Victim => CurrentPhase == Phase.Face ? (int)NPC.ai[2] - 1 : -1;

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => null;
		protected override Asset<Texture2D> NearSheet => null;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<FacilityBiome>().ModBiomeBestiaryInfoElement;

		protected override void LoadSheets() {
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			hang = DepthLayers.RequestOptional(Texture + "_Hang");
			hangGlow = DepthLayers.RequestOptional(Texture + "_Hang_Glow");
			top = DepthLayers.RequestOptional(Texture + "_Top");
			topGlow = DepthLayers.RequestOptional(Texture + "_Top_Glow");
		}

		public override void Unload() => glow = hang = hangGlow = top = topGlow = null;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Beast[Type] = true;
			NPCID.Sets.NeedsExpertScaling[Type] = true;             // it does no damage, and vanilla scales no such NPC unless told (decompiled NPC.ScaleStats)
			NPCID.Sets.DontDoHardmodeScaling[Type] = true;          // or vanilla gives a small one a tenth more life than is written (NPC.ScaleStats_ApplyExpertTweaks)
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<CorrosiveStain>()] = true;
		}

		public override void SetDefaults() {
			NPC.width = BodyWidth;
			NPC.height = BodyHeight;
			SetExpertStats(Life, 0, Defense);
			NPC.knockBackResist = 0.6f;
			NPC.HitSound = SoundID.NPCHit25 with { Pitch = 0.3f };
			NPC.DeathSound = SoundID.NPCDeath16 with { Pitch = 0.5f };
			NPC.value = Item.buyPrice(silver: 15);
			NPC.aiStyle = -1;
			SpawnModBiomes = new[] { ModContent.GetInstance<FacilityBiome>().Type };
			EnemyBanners.SetBanner(this);
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => NPC.CountNPCS(Type) < MaxAlive ? FacilitySpawnRules.Weight(spawnInfo, SpawnWeight) : 0f;

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ItemID.Ectoplasm, 5));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.GlowingResidue>(), 2, 1, 3));
			npcLoot.Add(ItemDropRule.Common(ItemID.LifeFruit, 40));
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		public override bool? CanFallThroughPlatforms() => CurrentPhase == Phase.Leap || Clings || Target is Player t && t.Top.Y > NPC.Bottom.Y;

		/// <summary>It is on a wall or a ceiling.</summary>
		public bool Clings => grip != Grip.Floor && CurrentPhase is Phase.Crawl or Phase.Wind;

		public Grip Holds => grip;

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write((byte)grip);
			writer.WriteVector2(perch);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			grip = (Grip)Math.Min(reader.ReadByte(), (byte)Grip.Ceiling);
			Vector2 to = reader.ReadVector2();
			perch = MathSafety.IsFinite(to) ? to : Vector2.Zero;
			if (CurrentPhase != Phase.Face) {
				(NPC.width, NPC.height) = Box;                     // the place sent with this is this box's own corner
			}
		}

		public override bool CheckActive() => CurrentPhase != Phase.Face;

		// ---- who is held -------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Somebody is held somewhere, as this side sees it (cheap: asked for every hit).</summary>
		public static bool AnyHeld => anyAt != 0 && SlowMotion.Lately(anyAt, 2);

		/// <summary>The one on <paramref name="player"/>'s face, if any.</summary>
		public static bool Holding(int player, out NPC npc) {
			npc = null;
			if (!AnyHeld || player < 0 || player >= Main.maxPlayers) {
				return false;
			}
			int k = holder[player];
			if (k < 0 || k >= Main.maxNPCs || !Main.npc[k].active || Main.npc[k].ModNPC is not RoubaBrisa brisa || brisa.Victim != player) {
				return false;
			}
			npc = Main.npc[k];
			return true;
		}

		/// <summary>From the top of a player to the middle of their head (px).</summary>
		public const float HeadDrop = 10f;

		/// <summary>The middle of what sits on a player's head: a pixel or two over the head's own.</summary>
		public static Vector2 FacePoint(Player player) {
			float y = player.gravDir >= 0f ? HeadDrop - 2f : player.height - HeadDrop + 2f;
			return player.position + new Vector2(player.width * 0.5f, y + player.gfxOffY);
		}

		/// <summary>The server: it has <paramref name="who"/>, if all of it holds: it is leaping (or only just came down), they are by it, alive, and nothing holds
		/// them.</summary>
		internal static bool TryHold(int index, int who) {
			if (Main.netMode == NetmodeID.MultiplayerClient || index < 0 || index >= Main.maxNPCs || who < 0 || who >= Main.maxPlayers) {
				return false;
			}
			NPC npc = Main.npc[index];
			Player player = Main.player[who];
			if (!npc.active || npc.ModNPC is not RoubaBrisa brisa || !player.active || player.dead || Holding(who, out _) || Blob.Holding(who, out _)
				|| brisa.CurrentPhase != Phase.Leap && !(brisa.CurrentPhase == Phase.Crawl && brisa.Timer < 20f) || Vector2.DistanceSquared(player.Center, npc.Center) > 220f * 220f) {
				return false;
			}
			npc.ai[2] = who + 1;
			brisa.LetGoOfWall();
			brisa.ChangeState((int)Phase.Face);
			return true;
		}

		// ---- its life ------------------------------------------------------------------------------------------------------------------------------------

		private void Fit(int width, int height) {
			if (NPC.width != width || NPC.height != height) {
				Vector2 centre = NPC.Center;
				NPC.width = width;
				NPC.height = height;
				NPC.Center = centre;
			}
		}

		/// <summary>Its box for what it holds on to.</summary>
		private (int, int) Box => Clings && grip == Grip.Wall ? (WallBox, WallBox) : (BodyWidth, BodyHeight);

		/// <summary>Server: it lets go of one thing and takes hold of another, its box with it: the side it leans on stays where it is, and it is never left in a
		/// block (a few px to one side at most).</summary>
		private void Take(Grip next) {
			if (next == grip) {
				return;
			}
			float keep = next == Grip.Ceiling || grip == Grip.Ceiling ? 0f : 1f;      // its top against a ceiling, its feet otherwise
			Vector2 hold = new(NPC.Center.X, NPC.position.Y + NPC.height * keep);
			grip = next;
			(NPC.width, NPC.height) = Box;
			Vector2 at = new(hold.X - NPC.width * 0.5f, hold.Y - NPC.height * keep);
			for (int k = 0; k < 15 && Collision.SolidCollision(at, NPC.width, NPC.height); k++) {
				Vector2 off = new((k % 5 - 2) * 3f, (k / 5) * (keep > 0f ? -3f : 3f));
				at = new Vector2(hold.X - NPC.width * 0.5f, hold.Y - NPC.height * keep) + off;
			}
			NPC.position = at;
			NPC.netUpdate = true;
		}

		private static bool Wall(Vector2 at) => TileSafety.TryGetTile((int)(at.X / 16f), (int)(at.Y / 16f), out Tile t) && t.WallType != WallID.None;

		private bool Under() => Collision.SolidCollision(NPC.position + new Vector2(4f, -5f), NPC.width - 8, 4);

		/// <summary>
		/// Server: a spot over <paramref name="target"/> it can hunt from: up from a few tiles to one side of their head as far as there is wall to walk on, to the
		/// ceiling if that is less than <see cref="PerchHigh"/> tiles away (pressed to it, then), else that high. On the side it is on, if it can be.
		/// </summary>
		private bool FindPerch(Player target, out Vector2 at) {
			at = Vector2.Zero;
			int x0 = (int)(target.Center.X / 16f), y0 = (int)(target.Top.Y / 16f), side = NPC.Center.X >= target.Center.X ? 1 : -1;
			for (int k = 0; k < 6; k++) {
				int x = x0 + (k < 3 ? side : -side) * (5 + (k % 3 == 1 ? 3 : k % 3 == 2 ? -2 : 0)), y = y0, high = -1;
				bool roof = false;
				for (int n = 0; n < PerchHigh; n++, y--) {
					if (!TileSafety.TryGetTile(x, y, out Tile t) || t.WallType == WallID.None) {
						break;
					}
					if (t.HasUnactuatedTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
						roof = true;
						break;
					}
					high = y;
				}
				if (high >= 0 && y0 - high >= PerchLow) {
					at = new Vector2(x * 16f + 8f, high * 16f + (roof ? BodyHeight * 0.5f : 8f));
					return true;
				}
			}
			return false;
		}

		/// <summary>Server, once a tick of a crawl: where it wants to be, and what it holds on to there.</summary>
		private void Climb(Player target) {
			if (target == null) {
				return;
			}
			if (lurks && Timer % PerchTicks == 1f) {
				Vector2 old = perch;
				if (!FindPerch(target, out perch)) {
					perch = Vector2.Zero;
				}
				if (Vector2.DistanceSquared(old, perch) > 20f * 20f) {
					NPC.netUpdate = true;
				}
			}
			if (Timer % 30f == 0f) {                                  // it gets nowhere: along the floor, this time
				bool still = Vector2.DistanceSquared(was, NPC.Center) < 12f * 12f && perch != Vector2.Zero && Vector2.DistanceSquared(perch, NPC.Center) > 56f * 56f;
				stuck = still ? stuck + 1 : 0;
				was = NPC.Center;
				if (stuck >= 3) {
					lurks = false;
					stuck = 0;
				}
			}
			if (!lurks || perch == Vector2.Zero) {
				Take(Grip.Floor);
				return;
			}
			switch (grip) {
				case Grip.Floor:
					if (Grounded && Timer > 8f && perch.Y < NPC.Center.Y - 24f && Wall(NPC.Center) && Wall(NPC.Center - new Vector2(0f, 22f))) {
						Take(Grip.Wall);
					}
					break;
				case Grip.Wall:
					if (!Wall(NPC.Center)) {
						Take(Grip.Floor);
					}
					else if (Under() && perch.Y < NPC.Center.Y + 10f) {
						Take(Grip.Ceiling);
					}
					else if (NPC.collideY && NPC.oldVelocity.Y > 0f && perch.Y > NPC.Center.Y + 10f) {
						Take(Grip.Floor);
					}
					break;
				default:
					if (!Under() && Timer > 2f) {
						Take(Wall(NPC.Center) ? Grip.Wall : Grip.Floor);
					}
					else if (perch.Y > NPC.Center.Y + 40f && Wall(NPC.Center + new Vector2(0f, 20f))) {
						Take(Grip.Wall);
					}
					break;
			}
		}

		/// <summary>Every side: over the background wall, at its perch; never off the edge of it.</summary>
		private void CrawlWall(bool still) {
			Vector2 to = perch != Vector2.Zero ? perch - NPC.Center : Vector2.Zero;
			float d = to.Length();
			Vector2 want = still || d < 5f ? Vector2.Zero : to / d * Math.Min(CrawlSpeed, d * 0.14f + 0.4f);
			if (want.X != 0f && !Wall(NPC.Center + new Vector2(Math.Sign(want.X) * 16f, 0f))) {
				want.X = 0f;
			}
			if (want.Y != 0f && !Wall(NPC.Center + new Vector2(0f, Math.Sign(want.Y) * 16f))) {
				want.Y = 0f;
			}
			NPC.velocity += (want - NPC.velocity) * (still ? 0.4f : WallTurn);
			if (NPC.velocity.LengthSquared() < 0.01f) {
				NPC.velocity = Vector2.Zero;
			}
		}

		/// <summary>Every side: under the ceiling, pressed to it, to over its perch.</summary>
		private void CrawlCeiling(bool still) {
			float dx = perch != Vector2.Zero ? perch.X - NPC.Center.X : 0f, want = still || Math.Abs(dx) < 6f ? 0f : Math.Sign(dx) * Math.Min(CrawlSpeed, Math.Abs(dx) * 0.14f + 0.4f);
			NPC.velocity.X = MathHelper.Clamp(want, NPC.velocity.X - CrawlAccel * 2f, NPC.velocity.X + CrawlAccel * 2f);
			NPC.velocity.Y = -2f;
		}

		/// <summary>Every side: which way it looks on a wall: where it goes, or at whoever it is after; round by a little a tick.</summary>
		private void Look(Player target) {
			Vector2 way = CurrentPhase == Phase.Crawl && NPC.velocity.LengthSquared() > 0.5f ? NPC.velocity : target != null ? target.Center - NPC.Center : Vector2.Zero;
			if (way.LengthSquared() > 1f) {
				heading = MathHelper.WrapAngle(heading + MathHelper.Clamp(MathHelper.WrapAngle(way.ToRotation() - heading), -0.24f, 0.24f));
			}
		}

		protected override void UpdateState() {
			bool on = CurrentPhase == Phase.Face;
			NPC.noTileCollide = on;
			NPC.noGravity = on || Clings;
			NPC.knockBackResist = on ? 0f : 0.6f;
			if (Cooldown > 0f) {
				Cooldown--;
			}
			if (on) {
				Hold();
				return;
			}
			(int wide, int high) = Box;
			Fit(wide, high);
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = Math.Abs(dx) < 8f ? NPC.direction : Math.Sign(dx);
			switch (CurrentPhase) {
				case Phase.Wind:
					if (grip == Grip.Wall) {
						CrawlWall(still: true);
						Look(target);
					}
					else if (grip == Grip.Ceiling) {
						CrawlCeiling(still: true);
					}
					else {
						Run(0, 0f, 0.4f, 0f);
					}
					NPC.direction = NPC.spriteDirection = dir;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.NPCHit25 with { Pitch = -0.4f, Volume = 0.8f }, NPC.Center);        // a wet rattle
					}
					if (IsAuthority && Timer >= WindTicks) {
						Launch(target);
					}
					break;
				case Phase.Leap:
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Zombie96 with { Pitch = 0.4f, Volume = 0.9f }, NPC.Center);
					}
					if (Math.Abs(NPC.velocity.X) > 0.3f) {
						NPC.direction = NPC.spriteDirection = Math.Sign(NPC.velocity.X);
					}
					Reach();
					if (IsAuthority && (Timer > 6f && Grounded || Timer >= MaxLeapTicks)) {
						Cooldown = LeapCooldown;
						NPC.velocity.X *= LandSlide;                 // it catches itself on its fingers: no long slide past whoever it missed
						ChangeState((int)Phase.Crawl);
					}
					break;
				case Phase.Drop:
					if (IsAuthority && (Timer > 6f && Grounded || Timer >= DropTicks)) {
						Cooldown = HoldCooldown;
						NPC.velocity.X *= LandSlide;
						ChangeState((int)Phase.Crawl);
					}
					break;
				default:
					if (IsAuthority) {
						Climb(target);
						NPC.noGravity = Clings;
					}
					if (grip == Grip.Wall) {
						CrawlWall(still: target == null);
						Look(target);
						stride += NPC.velocity.Length();
					}
					else if (grip == Grip.Ceiling) {
						CrawlCeiling(still: target == null);
						FaceMotion(dir);
						stride += Math.Abs(NPC.velocity.X);
					}
					else {
						bool away = Cooldown > 40f && Math.Abs(dx) < 9f * 16f;                                       // after a leap it backs off first, never over an edge
						Run(target == null || away && Edge(-dir) ? 0 : away ? -dir : dir, CrawlSpeed, CrawlAccel, JumpSpeed);
						FaceMotion(dir);
						stride += Math.Abs(NPC.velocity.X);
					}
					if (IsAuthority && target != null && Cooldown <= 0f && Timer > 20f && Ready(target, dx)) {
						ChangeState((int)Phase.Wind);
					}
					break;
			}
			if (!Main.dedServ) {
				float light = CurrentPhase is Phase.Wind or Phase.Leap ? 0.7f : 0.35f;
				Lighting.AddLight(NPC.Center, 0.2f * light, 0.75f * light, 0.1f * light);
			}
		}

		/// <summary>Server: it can leap at them from here, and here is where it wants to leap from.</summary>
		private bool Ready(Player target, float dx) {
			float dy = target.Center.Y - NPC.Center.Y;
			Vector2 from = NPC.position + new Vector2(0f, Clings && Under() ? 20f : 0f);      // vanilla's line needs a free tile over where it begins (decompiled Collision.CanHitLine)
			if (Math.Abs(dx) > LeapMax || dy < -LeapHigh || dy > DropHigh || dx * dx + dy * dy < LeapMin * LeapMin || !Collision.CanHitLine(from, NPC.width, NPC.height, target.position, target.width, 20)) {
				return false;
			}
			if (grip == Grip.Floor) {
				return Grounded && Math.Abs(dx) > LeapMin && (!lurks || perch == Vector2.Zero || Timer > HuntTicks);
			}
			return Vector2.DistanceSquared(perch, NPC.Center) < 30f * 30f || Timer > HuntTicks;
		}

		/// <summary>No floor for <see cref="EdgeDepth"/> tiles down, a step ahead of it on this side.</summary>
		private bool Edge(int dir) {
			int x = (int)((NPC.Center.X + dir * (NPC.width * 0.5f + 14f)) / 16f), y = (int)(NPC.Bottom.Y / 16f);
			for (int k = 0; k < EdgeDepth; k++) {
				if (!TileSafety.TryGetTile(x, y + k, out Tile t) || t.HasUnactuatedTile && (Main.tileSolid[t.TileType] || Main.tileSolidTop[t.TileType])) {
					return false;
				}
			}
			return true;
		}

		/// <summary>The server: at where the target's face will be, on an arc.</summary>
		private void Launch(Player target) {
			Vector2 to = (target != null ? FacePoint(target) : NPC.Center + new Vector2(NPC.direction * 160f, 0f)) - NPC.Center;
			float ticks = MathHelper.Clamp(Math.Max(to.Length() / LeapSpeed, to.Y / 9f), 16f, 34f);      // nothing falls faster than 10 px a tick (decompiled NPC.UpdateNPC)
			if (target != null) {
				to += target.velocity * ticks * 0.6f;
			}
			NPC.velocity = new Vector2(to.X / ticks, MathHelper.Clamp(to.Y / ticks - 0.5f * NpcGravity * ticks, -13f, 9f));
			LetGoOfWall();
			ChangeState((int)Phase.Leap);
		}

		/// <summary>Server: it is in the air, or on somebody; the next time it crawls it may hunt from above again.</summary>
		private void LetGoOfWall() {
			Vector2 v = NPC.velocity;
			Take(Grip.Floor);
			NPC.velocity = v;
			NPC.noGravity = false;
			perch = Vector2.Zero;
			stuck = 0;
			lurks = Main.rand.NextFloat() < LurkChance;
		}

		/// <summary>Every client, for its own player alone: it has reached them.</summary>
		private void Reach() {
			if (Main.dedServ) {
				return;
			}
			Player me = Main.LocalPlayer;
			Rectangle open = NPC.Hitbox;
			open.Inflate(2, 3);                                     // its body and the roots of its claws, not their tips
			if (!me.active || me.dead || me.ghost || me.immune || me.creativeGodMode || !open.Intersects(me.Hitbox) || !me.GetModPlayer<BreathStolen>().CanBeTaken) {
				return;
			}
			me.GetModPlayer<BreathStolen>().Asked();
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TryHold(NPC.whoAmI, me.whoAmI);
			}
			else {
				ModContent.GetInstance<RoubaBrisaPacket>().Send(NPC.whoAmI);
			}
		}

		/// <summary>On a face, every side: it is where the face is.</summary>
		private void Hold() {
			int who = (int)NPC.ai[2] - 1;
			Player player = who >= 0 && who < Main.maxPlayers ? Main.player[who] : null;
			if (player == null || !player.active || player.dead) {
				if (IsAuthority) {
					LetGo(NPC.direction);
				}
				return;
			}
			Fit(FaceWidth, FaceHeight);
			NPC.velocity = Vector2.Zero;
			NPC.Center = FacePoint(player);
			NPC.direction = NPC.spriteDirection = player.direction;
			holder[who] = NPC.whoAmI;
			anyAt = Main.GameUpdateCount;
			if (IsAuthority && Timer >= HoldTicks) {
				LetGo(player.direction);
				return;
			}
			if (Main.dedServ) {
				return;
			}
			if (Timer <= 1f) {
				SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = 0.5f, Volume = 0.8f }, NPC.Center);
			}
			else if (Timer % 48f == 0f) {
				SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.5f, Volume = 0.6f, MaxInstances = 2 }, NPC.Center);        // it breathes for two
			}
			Lighting.AddLight(NPC.Center, 0.16f, 0.6f, 0.08f);
			if (Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(NPC.Center + Main.rand.NextVector2Circular(8f, 8f), new Vector2(0f, -0.6f));
			}
		}

		private void LetGo(int facing) {
			NPC.ai[2] = 0f;
			NPC.noTileCollide = NPC.noGravity = false;
			NPC.velocity = new Vector2(facing * 5.5f, -6f);
			ChangeState((int)Phase.Drop);
		}

		// ---- hits ------------------------------------------------------------------------------------------------------------------------------------------

		/// <summary>Whoever it holds can't reach it: only the others can.</summary>
		public override bool? CanBeHitByItem(Player player, Item item) => player.whoAmI == Victim ? false : null;

		public override bool? CanBeHitByProjectile(Projectile projectile) => projectile.friendly && !projectile.npcProj && !projectile.trap && projectile.owner == Victim ? false : null;

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < (NPC.life <= 0 ? 22 : 4) && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.GreenBlood, out Dust d)) {
					d.velocity = new Vector2(hit.HitDirection * Main.rand.NextFloat(0.5f, 3f), Main.rand.NextFloat(-3f, 0.5f));
				}
			}
			if (NPC.life <= 0) {
				for (int k = 1; k <= 3; k++) {
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position, new Vector2(hit.HitDirection * Main.rand.NextFloat(1f, 3f), -Main.rand.NextFloat(1f, 4f)), Mod.Find<ModGore>("RoubaBrisa_Gore" + k).Type, out _);
				}
			}
		}

		// ---- drawing -----------------------------------------------------------------------------------------------------------------------------------------

		protected override int PickFrame() => CurrentPhase switch {
			Phase.Wind => R.Wind + Math.Min(R.WindFrames - 1, (int)Timer * R.WindFrames / WindTicks),
			Phase.Leap => R.Leap + (Timer < 5f ? 0 : 1 + (int)Timer / 5 % 2),
			Phase.Drop => R.Leap,
			_ => Math.Abs(NPC.velocity.X) > 0.4f ? R.Crawl + (int)(stride / 8f) % R.CrawlFrames : R.Idle + (int)Timer / 11 % R.IdleFrames,
		};

		/// <summary>On a wall: the row of the way it moves and the column of the way it looks (<see cref="RoubaBrisaTopRigData"/>).</summary>
		public int WallFrame {
			get {
				int row = CurrentPhase == Phase.Wind ? T.Wind + Math.Min(T.WindFrames - 1, (int)Timer * T.WindFrames / WindTicks) : T.Crawl + (int)(stride / 7f) % T.CrawlFrames;
				return row * Ways + HeadingSprite.RowOf(heading.ToRotationVector2(), Ways);
			}
		}

		public const int Ways = 16;

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (NPC.IsABestiaryIconDummy) {
				return base.PreDraw(spriteBatch, screenPos, drawColor);
			}
			if (CurrentPhase == Phase.Face) {
				return false;                                        // drawn on the player it holds
			}
			if (Clings) {
				DrawClinging(spriteBatch, screenPos, NPC.GetAlpha(drawColor));
				return false;
			}
			if (CurrentPhase is not (Phase.Leap or Phase.Drop)) {
				return base.PreDraw(spriteBatch, screenPos, drawColor);
			}
			Vector2 anchor = NPC.Bottom - screenPos;                 // in the air its fingers reach below its middle's ground
			bool flip = NPC.spriteDirection == 1;
			DepthLayers.DrawCell(spriteBatch, TextureAssets.Npc[Type].Value, Frame, 1, CellWidth, CellHeight, CellPadding, OriginX, OriginY, anchor, 0, NPC.GetAlpha(drawColor), flip, whole: true);
			if (glow?.IsLoaded == true) {
				DepthLayers.DrawCell(spriteBatch, glow.Value, Frame, 1, CellWidth, CellHeight, CellPadding, OriginX, OriginY, anchor, 0, Color.White, flip, whole: true);
			}
			return false;
		}

		/// <summary>On a wall, from its back; under a ceiling, its claws a pixel into it.</summary>
		private void DrawClinging(SpriteBatch spriteBatch, Vector2 screenPos, Color light) {
			bool wall = grip == Grip.Wall;
			Asset<Texture2D> sheet = wall ? top : hang, lamp = wall ? topGlow : hangGlow;
			if (sheet?.IsLoaded != true) {
				return;
			}
			Vector2 anchor = (wall ? NPC.Center : NPC.Top - new Vector2(0f, 2f)) - screenPos;
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			int frame = wall ? WallFrame : Math.Min(Frame, H.Frames - 1), columns = wall ? Ways : 1, w = wall ? T.CellWidth : H.CellWidth, h = wall ? T.CellHeight : H.CellHeight, ox = wall ? T.OriginX : H.OriginX, oy = wall ? T.OriginY : H.OriginY;
			bool flip = !wall && NPC.spriteDirection == 1;
			DepthLayers.DrawCell(spriteBatch, sheet.Value, frame, columns, w, h, CellPadding, ox, oy, anchor, 0, light, flip, whole: true);
			if (lamp?.IsLoaded == true) {
				DepthLayers.DrawCell(spriteBatch, lamp.Value, frame, columns, w, h, CellPadding, ox, oy, anchor, 0, Color.White, flip, whole: true);
			}
		}
	}

	/// <summary>Client -> server: the rouba-brisa in this slot has reached me (one byte; the server knows who I am and checks the rest).</summary>
	public sealed class RoubaBrisaPacket : CogpunkPacket
	{
		public void Send(int npc) {
			ModPacket packet = Begin();
			packet.Write((byte)npc);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int npc = reader.ReadByte();
			if (Main.netMode == NetmodeID.Server) {
				RoubaBrisa.TryHold(npc, sender);
			}
		}
	}
}

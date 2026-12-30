using System;
using System.IO;
using Cogpunk.Content.DisposalFacility.Boss;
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
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.DisposalFacility.NPCs.BlobRigData;

namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>
	/// The Blob (0.79.0, user: "add a new rare mini boss enemy that can spawn on this area called "Blob" a caustic slime creature that traps the player inside him on
	/// contact (grab attack) dealing continuous damage, the player can still attack and damage him from the inside but he takes reduced damage from the trapped
	/// player. blob should be able to teleport sometimes (quickly melting and reconstructing predicting player movement)"): caustic gel with what is left of a keeper in it,
	/// a coal for a heart in his ribs. It is what the facility's sludge becomes once it has eaten.
	/// <list type="bullet">
	/// <item><b>It creeps</b> at whoever it is after, slower than they walk, and <b>leaps</b>: down on itself (<see cref="WindTicks"/>), over them in an arc, flat on the floor with
	/// drops thrown up all round.</item>
	/// <item><b>It melts</b> now and then, and always when it can't get at them: a puddle, a stream of drops, and there, where they will be if they go on as they go
	/// (<see cref="Foresee"/>), it draws itself together again, in the air if they are in the air. It is harmless until it is whole.</item>
	/// <item><b>Who touches it is in it</b>: their own client sees it, as they see every hit on them (<see cref="Reach"/>, <see cref="BlobPacket"/>); the server checks. They hang in its
	/// middle, can do nothing but use what is in their hand, and are eaten: <see cref="GrabAttack.DamageScale"/> times its touch over the whole of <see
	/// cref="HoldTicks"/> (D3 rule 14), the stain included, whatever their armor (<see cref="BlobVictim"/>). <b>Not invincible meanwhile</b>, the user's word over the rule: what
	/// they do to it from inside counts <see cref="InsideShare"/>, what anybody else does counts whole, and <see cref="FreeShare"/> of its life taken in all makes it
	/// throw them out.</item>
	/// <item>While it is full, and for whoever it has just let go of, its touch is only a touch: <see cref="ContactDamage"/>.</item>
	/// </list>
	/// <para>The server decides; <c>ai[2]</c> is whom it has, plus one. Most of its gel is drawn behind the players and the rest of it over them (<see cref="DrawBehind"/>), so that they
	/// are in it, and can be seen in it.</para>
	/// </summary>
	public class Blob : StateMachineNPC, IFacilityNative
	{
		public enum Phase { Creep, Wind, Leap, Splat, Melt, Flow, Form, Hold, Spit, Dying }

		// --- Expert numbers (D3 rule 0): anchor the Paladin (decompiled NPC 290: 5000 life, 50 defense, 100 contact in Classic = 10,000 / 50 / 200 in Expert), the Dungeon's rare heavyweight after Plantera ---
		public const int Life = 12000, Defense = 24, ContactDamage = 120, DropDamage = 76;
		public const int HoldTicks = 4 * 60, DigestEvery = 12;
		/// <summary>What it takes of whoever is in it, every <see cref="DigestEvery"/> ticks: with the stain's own bites it comes to a grab attack's hit over the whole hold.</summary>
		public static readonly int Digest = (GrabAttack.Damage(ContactDamage) - HoldTicks / CorrosiveStain.Every * CorrosiveStain.Bite) * DigestEvery / HoldTicks;
		public const float InsideShare = 0.5f, FreeShare = 0.05f;
		public const float SpawnWeight = 0.03f;                     // about one spawn in fifty in there; one at a time

		public const int Width = 96, Height = 80;                  // what the walls and the shots meet; who touches it is asked of its shape (Meets)
		public const float CreepSpeed = 2.4f, CreepAccel = 0.12f, Weight = 0.40f, FallMost = 12f, StrideFrame = 7f;
		// --- pacing (ticks) ---
		public const int WindTicks = 28, WindLock = 7, MeltTicks = 18, FlowTicks = 12, BallTicks = 20, FormTicks = 30, GulpTicks = 16, SpitAt = 6, DyingTicks = 88;
		/// <summary>How much of what is behind its gel is lost in it; and how much of that is the film over whoever stands in front of the rest, or hangs in it.</summary>
		private const float Thick = 0.62f, Film = 0.24f, FilmHeld = 0.10f;
		public const float LeapFar = 24f * 16f, LeapHigh = 11f * 16f, LeapNear = 5f * 16f, FlightSpeed = 6f;
		public const float FlightLeast = 38f, FlightMost = 50f;    // ticks of a leap: high enough to run under in the middle of it
		public const int Drops = 6;
		private static readonly int[] SplatLens = { 4, 4, 4, 5, 5, 4 }, FormLens = { 3, 3, 3, 4, 4, 4, 3, 3, 3 }, SpitLens = { 6, 5, 6, 7, 6 }, DyingLens = { 5, 5, 5, 5, 5, 5, 5, 4, 4, 5, 6, 8, 10, 16 };

		private static readonly int[] holder = new int[Main.maxPlayers + 1];
		private static Asset<Texture2D>[] gel, inner, skin, glow;
		private static Asset<Texture2D> drop, halo;

		// synced (SendExtraAI)
		private Vector2 left;                                      // where it melted
		// server
		private int nextMelt = 200, nextLeap = 60, lost, hurt;
		private Vector2 pace;                                      // how whoever it is after has been moving
		private bool finishing;
		// every side
		private float stride;
		private int lastTick = -1, lastState = -1;
		private bool under;                                        // the next drawing of it is the one behind the players

		public Phase CurrentPhase => (Phase)State;

		/// <summary>Whom it has in it (-1: nobody).</summary>
		public int Victim => CurrentPhase == Phase.Hold || CurrentPhase == Phase.Spit && Timer < SpitAt ? (int)NPC.ai[2] - 1 : -1;

		/// <summary>It is whole: whoever touches it is in it, or burnt.</summary>
		private bool Solid => CurrentPhase is Phase.Creep or Phase.Wind or Phase.Leap or Phase.Splat or Phase.Hold or Phase.Spit;

		private bool Hungry => CurrentPhase is Phase.Creep or Phase.Wind or Phase.Leap or Phase.Splat;

		/// <summary>Where whoever is in it hangs.</summary>
		public Vector2 Seat => NPC.Bottom + new Vector2(0f, -56f + MathF.Round(1.5f * MathF.Sin(Timer * 0.105f)) * 2f);

		private Player Target => NPC.HasValidTarget ? Main.player[NPC.target] : null;

		public override void SetStaticDefaults() {
			CogpunkSets.Slime[Type] = true;
			Main.npcFrameCount[Type] = 1;
			CogpunkSets.Miniboss[Type] = true;
			NPCID.Sets.DontDoHardmodeScaling[Type] = true;          // the life written is the life it has
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Venom] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<CorrosiveStain>()] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Position = new Vector2(0f, 26f), PortraitPositionYOverride = 34f, Scale = 0.75f, PortraitScale = 1f });
			const string path = "Cogpunk/Content/DisposalFacility/NPCs/Blob";
			gel = DepthLayers.RequestPages(path + "_Gel", R.GelPages);
			inner = DepthLayers.RequestPages(path, R.BodyPages);
			skin = DepthLayers.RequestPages(path + "_Skin", R.SkinPages);
			glow = DepthLayers.RequestPages(path + "_Glow", R.GlowPages);
			drop = DepthLayers.RequestOptional(path + "Drop");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			gel = inner = skin = glow = null;
			drop = halo = null;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.noGravity = true;                                  // its own weight (Fall)
			NPC.hide = true;                                       // drawn round the players (DrawBehind)
			NPC.HitSound = SoundID.NPCHit1 with { Pitch = -0.5f };
			NPC.DeathSound = null;
			NPC.value = Item.buyPrice(gold: 5);
			NPC.rarity = 4;                                        // the Lifeform Analyzer calls it out
			NPC.npcSlots = 3f;
			NPC.lavaImmune = true;
			NPC.aiStyle = -1;
			SpawnModBiomes = new[] { ModContent.GetInstance<FacilityBiome>().Type };
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => NPC.AnyNPCs(Type) ? 0f : FacilitySpawnRules.Weight(spawnInfo, SpawnWeight);

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<FacilityBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ItemID.Ectoplasm, 1, 5, 9));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Items.GlowingResidue>(), 1, 6, 10));
			npcLoot.Add(ItemDropRule.Common(ItemID.ChlorophyteOre, 1, 20, 35));
			npcLoot.Add(ItemDropRule.Common(ItemID.LifeFruit, 4));
			npcLoot.Add(ItemDropRule.Common(ItemID.Gel, 1, 20, 40));
		}

		/// <summary>The game sets an enemy down wherever three tiles are free: it takes the nearest place it fits into, or isn't there.</summary>
		public override void OnSpawn(IEntitySource source) {
			if (!IsAuthority) {
				return;
			}
			if (SpawnSpots.TryFindClear(NPC.Bottom, Width, Height, SpawnSpots.MaxRadius, out Vector2 bottom)) {
				NPC.Bottom = bottom;
			}
			else {
				nextMelt = 0;                                       // no room: it runs out of there
			}
			left = NPC.Bottom;
			nextMelt += Main.rand.Next(120);
		}

		// --- sync ---

		public override void SendExtraAI(BinaryWriter writer) => writer.WriteVector2(left);

		public override void ReceiveExtraAI(BinaryReader reader) {
			Vector2 at = reader.ReadVector2();
			left = MathSafety.IsFinite(at) ? at : NPC.Bottom;
		}

		// --- who is in it ---

		/// <summary>The one that has <paramref name="player"/> in it, if any (every side; no search).</summary>
		public static bool Holding(int player, out Blob blob) {
			blob = null;
			if (player < 0 || player >= Main.maxPlayers) {
				return false;
			}
			int k = holder[player];
			if (k < 0 || k >= Main.maxNPCs || !Main.npc[k].active || Main.npc[k].ModNPC is not Blob b || b.Victim != player) {
				return false;
			}
			blob = b;
			return true;
		}

		/// <summary>The server: it has <paramref name="who"/>, if all of it holds: it is whole and empty, they are by it, alive, and nothing else has them.</summary>
		internal static bool TryHold(int index, int who) {
			if (Main.netMode == NetmodeID.MultiplayerClient || index < 0 || index >= Main.maxNPCs || who < 0 || who >= Main.maxPlayers) {
				return false;
			}
			NPC npc = Main.npc[index];
			Player player = Main.player[who];
			if (!npc.active || npc.ModNPC is not Blob blob || !blob.Hungry || !player.active || player.dead || player.ghost || Holding(who, out _) || RoubaBrisa.Holding(who, out _)
				|| player.GetModPlayer<SalamancerVictim>().Had || Vector2.DistanceSquared(player.Center, npc.Center) > 260f * 260f) {
				return false;
			}
			npc.ai[2] = who + 1;
			holder[who] = index;
			blob.hurt = 0;
			blob.ChangeState((int)Phase.Hold);
			return true;
		}

		/// <summary>Every client, for its own player alone: they are touching it.</summary>
		private void Reach() {
			if (Main.dedServ || !Hungry) {
				return;
			}
			Player me = Main.LocalPlayer;
			Rectangle body = me.Hitbox;
			body.Inflate(-5, -6);                                   // a good part of them, not the hem of a cloak
			int slot = ImmunityCooldownID.General;
			if (!me.active || me.dead || me.ghost || me.creativeGodMode || me.immune && me.immuneTime > 0 || !me.GetModPlayer<BlobVictim>().CanBeTaken || !Meets(body, out _)
				|| !PlayerLoader.CanBeHitByNPC(me, NPC, ref slot)) {      // whoever dashes through bodies dashes through it
				return;
			}
			me.GetModPlayer<BlobVictim>().Asked();
			if (Main.netMode == NetmodeID.SinglePlayer) {
				TryHold(NPC.whoAmI, me.whoAmI);
			}
			else {
				ModContent.GetInstance<BlobPacket>().Send(NPC.whoAmI);
			}
		}

		// --- its shape ---

		private static int Part(int[] lens, int t, out int into) {
			for (int k = 0; k < lens.Length; k++) {
				if (t < lens[k]) {
					into = t;
					return k;
				}
				t -= lens[k];
			}
			into = lens[^1];
			return lens.Length - 1;
		}

		private static int Total(int[] lens) {
			int sum = 0;
			foreach (int n in lens) {
				sum += n;
			}
			return sum;
		}

		/// <summary>The frame of its sheets now, on every side: what is drawn is what is touched.</summary>
		public int Frame {
			get {
				if (NPC.IsABestiaryIconDummy) {
					return R.Idle + (int)(Main.GlobalTimeWrappedHourly * 9f) % R.IdleFrames;
				}
				int t = Math.Max(0, (int)Timer);
				switch (CurrentPhase) {
					case Phase.Wind:
						return R.Wind + Math.Min(R.WindFrames - 1, t * R.WindFrames / (WindTicks - 8));
					case Phase.Leap: {
						float v = NPC.velocity.Y;
						return R.Leap + (v < -6f ? 0 : v < -2f ? 1 : v < 2.5f ? 2 : v < 8f ? 3 : 4);
					}
					case Phase.Splat:
						return R.Splat + Part(SplatLens, t, out _);
					case Phase.Melt:
					case Phase.Flow:
						return R.Melt + (CurrentPhase == Phase.Flow ? R.MeltFrames - 1 : Math.Min(R.MeltFrames - 1, t * R.MeltFrames / MeltTicks));
					case Phase.Form:
						return R.Form + Part(FormLens, t, out _);
					case Phase.Hold:
						return t < GulpTicks ? R.Gulp + t * R.GulpFrames / GulpTicks : R.Hold + (t - GulpTicks) / 5 % R.HoldFrames;
					case Phase.Spit:
						return R.Spit + Part(SpitLens, t, out _);
					case Phase.Dying:
						return R.Dying + Part(DyingLens, t, out _);
					default:
						return Math.Abs(NPC.velocity.X) > 0.4f ? R.Creep + (int)(stride / StrideFrame) % R.CreepFrames : R.Idle + t / 6 % R.IdleFrames;
				}
			}
		}

		/// <summary>Whether <paramref name="what"/> (or a shot's own shape) meets it as it is drawn, and where.</summary>
		public bool Meets(Rectangle what, out Rectangle where, Projectile shot = null, Vector2 offset = default) {
			int frame = Frame;
			for (int band = 0; band < R.HitBands; band++) {
				int k = (frame * R.HitBands + band) * 2;
				if (k + 1 >= R.Hit.Length || R.Hit[k] == R.Hit[k + 1]) {
					continue;
				}
				int from = R.Hit[k], to = R.Hit[k + 1];
				if (NPC.direction > 0) {
					(from, to) = (-to, -from);
				}
				Rectangle here = new((int)(NPC.Center.X + offset.X) + from, (int)(NPC.Bottom.Y + offset.Y) - (band + 1) * R.HitBandHeight, to - from, R.HitBandHeight);
				if (shot != null ? shot.Colliding(what, here) : what.Intersects(here)) {
					where = here;
					return true;
				}
			}
			where = Rectangle.Empty;
			return false;
		}

		// --- moving ---

		private bool Landed => NPC.collideY && NPC.oldVelocity.Y > 0f;

		public override bool? CanFallThroughPlatforms() => CurrentPhase == Phase.Leap ? NPC.velocity.Y < 0f || Target is Player t && t.Bottom.Y > NPC.Bottom.Y + 24f
			: CurrentPhase == Phase.Creep && Target is Player p && p.Top.Y > NPC.Bottom.Y;

		private void Fall() => NPC.velocity.Y = Math.Min(NPC.velocity.Y + Weight, FallMost);

		private void Brake(float keep) {
			NPC.velocity.X *= keep;
			if (Math.Abs(NPC.velocity.X) < 0.05f) {
				NPC.velocity.X = 0f;
			}
			Fall();
		}

		/// <summary>Every side: along the floor towards <paramref name="dir"/>, in surges, as it is drawn; up over a single step.</summary>
		private void Creep(int dir) {
			float surge = 0.75f + 0.45f * MathF.Max(0f, MathF.Sin(stride / (StrideFrame * R.CreepFrames) * MathHelper.TwoPi)), want = dir * CreepSpeed * surge;
			NPC.velocity.X = MathHelper.Clamp(want, NPC.velocity.X - CreepAccel, NPC.velocity.X + CreepAccel);
			Collision.StepUp(ref NPC.position, ref NPC.velocity, NPC.width, NPC.height, ref NPC.stepSpeed, ref NPC.gfxOffY);
			stride = (stride + Math.Abs(NPC.velocity.X)) % (StrideFrame * R.CreepFrames);
			Fall();
		}

		private void Face(Player target) {
			if (target != null && Math.Abs(target.Center.X - NPC.Center.X) > 10f) {
				NPC.direction = NPC.spriteDirection = target.Center.X > NPC.Center.X ? 1 : -1;
			}
		}

		private bool Sees(Vector2 from, Player target) => Collision.CanHitLine(from - new Vector2(8f), 16, 16, target.position, target.width, target.height);

		/// <summary>Server, once a tick: whom it is after, how they move, and whether it can get at them at all.</summary>
		private void Watch() {
			if (Timer % 20f == 1f && CurrentPhase == Phase.Creep || !NPC.HasValidTarget) {
				int old = NPC.target;
				NPC.TargetClosest(false);
				NPC.netUpdate |= NPC.target != old;
			}
			Player target = Target;
			if (target == null) {
				return;
			}
			pace = Vector2.Lerp(pace, target.velocity, 0.16f);
			if (CurrentPhase != Phase.Creep) {
				return;
			}
			nextLeap = Math.Max(0, nextLeap - 1);
			nextMelt = Math.Max(0, nextMelt - 1);
			Vector2 to = target.Center - NPC.Center;
			bool away = Math.Abs(to.X) > LeapFar || Math.Abs(to.Y) > LeapHigh || NPC.collideX && Math.Abs(to.X) > Width || !Sees(NPC.Center, target);
			lost = away ? lost + 1 : Math.Max(0, lost - 2);
			if (lost > 70) {                                        // it won't get to them on its foot
				nextMelt = 0;
			}
		}

		/// <summary>Server: it can leap at them from here.</summary>
		private bool CanLeap(Player target) {
			Vector2 to = target.Center - NPC.Center;
			return Math.Abs(to.X) is > LeapNear and < LeapFar && Math.Abs(to.Y) < LeapHigh && Sees(NPC.Center, target);
		}

		/// <summary>Server: over them in an arc, to where they will be about halfway through it.</summary>
		private void Launch(Player target) {
			Vector2 to = target != null ? target.Center - NPC.Center : new Vector2(NPC.direction * 200f, 0f);
			float ticks = MathHelper.Clamp(to.Length() / FlightSpeed, FlightLeast, FlightMost);
			if (target != null) {
				to += pace * ticks * 0.5f;
			}
			NPC.velocity = new Vector2(MathHelper.Clamp(to.X / ticks, -11f, 11f), MathHelper.Clamp(to.Y / ticks - 0.5f * Weight * ticks, -13.5f, 3f));
		}

		/// <summary>
		/// Server: where it will draw itself together: its middle where theirs will be by then if they go on as they go; if there is no room for it there, or a wall
		/// between, less far ahead, and at the last where they are. On the floor when that is a step below. Never in the containment hall, in sludge or out of the facility's
		/// rooms (as long as it is in them itself).
		/// </summary>
		private bool Foresee(Player target, out Vector2 bottom) {
			bottom = NPC.Bottom;
			if (target == null) {
				return false;
			}
			const float Ahead = FlowTicks + BallTicks + 4f;
			Vector2 way = new(MathHelper.Clamp(pace.X * Ahead, -26f * 16f, 26f * 16f), MathHelper.Clamp(pace.Y * Ahead * 0.6f, -9f * 16f, 9f * 16f));
			bool rooms = FacilitySystem.Within(NPC.Center);
			for (int k = 0; k < 4; k++) {
				Vector2 want = target.Center + way * (1f - k / 3f) + new Vector2(0f, Height * 0.5f);
				if (!SpawnSpots.TryFindClear(want, Width, Height, 5, out Vector2 at)) {
					continue;
				}
				Vector2 corner = at - new Vector2(Width * 0.5f, Height), down = new(0f, 40f), to = Collision.TileCollision(corner, down, Width, Height);
				if (to.Y < down.Y) {
					at.Y += to.Y;
				}
				Vector2 middle = at - new Vector2(0f, Height * 0.5f);
				if (Collision.WetCollision(at - new Vector2(Width * 0.5f, Height), Width, Height) || rooms && (!FacilitySystem.Within(middle) || FacilitySystem.InHall(middle, 2)) || !Sees(middle, target)) {
					continue;
				}
				bottom = at;
				return true;
			}
			return false;
		}

		/// <summary>Something to stand on right under it.</summary>
		private bool Stands() => Collision.TileCollision(NPC.position, new Vector2(0f, 8f), NPC.width, NPC.height).Y < 8f;

		// --- what it does ---

		protected override void UpdateState() {
			NPC.dontTakeDamage = CurrentPhase is Phase.Flow or Phase.Dying;
			NPC.noTileCollide = CurrentPhase is Phase.Flow or Phase.Form;
			if (IsAuthority && CurrentPhase != Phase.Dying) {
				Watch();
			}
			Player target = Target;
			switch (CurrentPhase) {
				case Phase.Creep:
					RunCreep(target);
					break;
				case Phase.Wind:
					Brake(0.8f);
					if (Timer < WindTicks - WindLock) {
						Face(target);
					}
					if (IsAuthority && Timer >= WindTicks) {
						Launch(target);
						ChangeState((int)Phase.Leap);
					}
					break;
				case Phase.Leap:
					Fall();
					if (IsAuthority && (Timer > 2f && Landed || Timer > 180f)) {
						ChangeState((int)Phase.Splat);
						Spatter();
					}
					break;
				case Phase.Splat:
					Brake(0.6f);
					if (IsAuthority && Timer >= Total(SplatLens)) {
						nextLeap = Main.rand.Next(70, 121);
						ChangeState((int)Phase.Creep);
					}
					break;
				case Phase.Melt:
					Brake(0.7f);
					if (IsAuthority && Timer >= MeltTicks) {
						left = NPC.Bottom;
						Foresee(target, out Vector2 bottom);
						NPC.Bottom = bottom;
						NPC.velocity = Vector2.Zero;
						if (target != null) {
							NPC.direction = NPC.spriteDirection = pace.X > 0.5f ? -1 : pace.X < -0.5f ? 1 : NPC.direction;      // facing them as they come
						}
						ChangeState((int)Phase.Flow);
					}
					break;
				case Phase.Flow:
					NPC.velocity = Vector2.Zero;
					if (IsAuthority && Timer >= FlowTicks) {
						ChangeState((int)Phase.Form);
					}
					break;
				case Phase.Form:
					NPC.velocity = Vector2.Zero;
					if (IsAuthority && (Timer >= FormTicks || Timer >= BallTicks && !Stands())) {
						lost = 0;
						nextMelt = Main.rand.Next(210, 421);                     // of the ticks it creeps: about one in ten seconds
						nextLeap = 40;
						ChangeState((int)(Timer < FormTicks ? Phase.Leap : Phase.Creep));      // in the air: down on them
					}
					break;
				case Phase.Hold:
					RunHold();
					break;
				case Phase.Spit:
					Brake(0.7f);
					if (IsAuthority && Timer >= SpitAt && NPC.ai[2] != 0f) {
						NPC.ai[2] = 0f;
						NPC.netUpdate = true;
					}
					if (IsAuthority && Timer >= Total(SpitLens)) {
						nextLeap = 100;
						nextMelt = Math.Max(nextMelt, 150);
						ChangeState((int)Phase.Creep);
					}
					break;
				case Phase.Dying:
					Brake(0.8f);
					RunDying();
					break;
			}
			int victim = Victim;
			if (victim >= 0 && victim < Main.maxPlayers && Main.player[victim].active) {
				holder[victim] = NPC.whoAmI;
				Main.player[victim].GetModPlayer<BlobVictim>().Carry();      // where it is now, not where it was: the players have moved already
			}
			Reach();
			if (!Main.dedServ) {
				UpdateVisuals();
			}
		}

		private void RunCreep(Player target) {
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			Creep(target == null || Math.Abs(dx) < 14f ? 0 : Math.Sign(dx));
			Face(target);
			if (!IsAuthority) {
				return;
			}
			if (NPC.velocity.Y > 5f) {                              // over an edge
				ChangeState((int)Phase.Leap);
				return;
			}
			if (target == null || Timer < 24f || !NPC.collideY) {
				return;
			}
			if (nextMelt <= 0) {
				ChangeState((int)Phase.Melt);
			}
			else if (nextLeap <= 0 && CanLeap(target)) {
				ChangeState((int)Phase.Wind);
			}
		}

		/// <summary>Server: it is down: what it is made of flies up all round.</summary>
		private void Spatter() {
			int damage = ExpertStats.HostileProjectile(NPC, DropDamage);
			for (int k = 0; k < Drops; k++) {
				float side = k < Drops / 2 ? -1f : 1f, n = k % (Drops / 2);
				Vector2 v = new(side * (2.4f + 1.9f * n + Main.rand.NextFloat(-0.4f, 0.4f)), -7.2f + 1.3f * n + Main.rand.NextFloat(-0.5f, 0.5f));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), NPC.Bottom + new Vector2(side * (24f + 10f * n), -22f), v, ModContent.ProjectileType<CorrosiveSpit>(), damage, 1f, out _);
			}
		}

		private void RunHold() {
			Brake(0.8f);
			if (!IsAuthority) {
				return;
			}
			int who = (int)NPC.ai[2] - 1;
			bool gone = who < 0 || who >= Main.maxPlayers || !Main.player[who].active || Main.player[who].dead;
			if (gone || Timer >= HoldTicks || hurt >= NPC.lifeMax * FreeShare) {
				if (gone) {
					NPC.ai[2] = 0f;
				}
				ChangeState((int)Phase.Spit);
			}
		}

		// --- its end ---

		/// <summary>It dies as a boss of ours does: the last blow starts it boiling, and it is dead when that is over.</summary>
		public override bool CheckDead() {
			if (finishing || CurrentPhase == Phase.Dying && Timer >= DyingTicks - 20) {
				return true;
			}
			NPC.life = 1;
			NPC.dontTakeDamage = true;
			if (IsAuthority && CurrentPhase != Phase.Dying) {
				NPC.ai[2] = 0f;                                      // whoever is in it is out
				ChangeState((int)Phase.Dying);
			}
			return false;
		}

		private void RunDying() {
			if (!IsAuthority || finishing || Timer < DyingTicks) {
				return;
			}
			finishing = true;
			NPC.dontTakeDamage = false;
			NPC.StrikeInstantKill();
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		public override bool CheckActive() => Victim < 0 && CurrentPhase != Phase.Dying;

		// --- blows ---

		/// <summary>By touch it hurts only whom it can't take: the others while it has somebody, and whoever it has just let go of.</summary>
		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => Solid && target.whoAmI != Victim && (!Hungry || target.GetModPlayer<BlobVictim>().Spared);

		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			npcHitbox = Meets(victimHitbox, out Rectangle there) ? there : Rectangle.Empty;
			return false;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) => CorrosiveStain.Give(target);

		public override bool? CanCollideWithPlayerMeleeAttack(Player player, Item item, Rectangle meleeAttackHitbox) => player.whoAmI == Victim ? null : Meets(meleeAttackHitbox, out _);

		public override bool? CanBeHitByProjectile(Projectile projectile) {
			Rectangle attack = projectile.Hitbox, broad = NPC.Hitbox;
			broad.Location = (NPC.position + NPC.netOffset).ToPoint();     // vanilla adds it just after asking
			if (projectile.owner == Victim || !projectile.Colliding(attack, broad)) {
				return null;
			}
			return Meets(attack, out _, projectile, NPC.netOffset) ? null : false;
		}

		/// <summary>From inside, half of it (user: "he takes reduced damage from the trapped player"): there is no room to swing, and it closes again behind every shot.</summary>
		public override void ModifyHitByItem(Player player, Item item, ref NPC.HitModifiers modifiers) {
			if (player.whoAmI == Victim) {
				modifiers.FinalDamage *= InsideShare;
			}
		}

		public override void ModifyHitByProjectile(Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (projectile.owner == Victim && projectile.friendly && !projectile.npcProj && !projectile.trap) {
				modifiers.FinalDamage *= InsideShare;
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (IsAuthority && CurrentPhase == Phase.Hold) {
				hurt += Math.Max(0, hit.Damage);
			}
			if (Main.dedServ || CurrentPhase == Phase.Dying) {
				return;
			}
			for (int k = 0; k < 4 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 at = NPC.Center + Main.rand.NextVector2Circular(40f, 30f);
				if (k == 0) {
					Dust.NewDustPerfect(at, ModContent.DustType<SludgeSplash>(), new Vector2(hit.HitDirection * Main.rand.NextFloat(1f, 4f), -Main.rand.NextFloat(1f, 4f)), 0, default, 1.2f);
				}
				else {
					SludgeSystem.Mote(at, new Vector2(hit.HitDirection * Main.rand.NextFloat(0.5f, 3f), -Main.rand.NextFloat(0f, 2.5f)));
				}
			}
		}

		// --- clients: what is seen and heard of it ---

		private static void Splash(Vector2 at, int count, float wide, float up) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 off = new(Main.rand.NextFloat(-wide, wide), Main.rand.NextFloat(-6f, 0f));
				if (k % 3 == 0) {
					SludgeSystem.Mote(at + off, new Vector2(off.X * 0.05f, -Main.rand.NextFloat(0.3f, 1f) * up));
				}
				else {
					Dust.NewDustPerfect(at + off, ModContent.DustType<SludgeSplash>(), new Vector2(off.X * 0.07f, -Main.rand.NextFloat(0.4f, 1f) * up), 0, default, 1.4f);
				}
			}
		}

		private void UpdateVisuals() {
			int t = (int)Timer;
			bool tick = t != lastTick || State != lastState;
			lastTick = t;
			lastState = State;
			int frame = Frame;
			Vector2 core = NPC.Bottom + new Vector2(NPC.direction > 0 ? -R.CoreX[frame] : R.CoreX[frame], R.CoreY[frame]);
			float lamp = CurrentPhase == Phase.Flow ? 0.2f : CurrentPhase == Phase.Dying && t > 50 ? Math.Max(0f, 1f - (t - 50) / 38f) : 1f;
			Lighting.AddLight(core, 0.75f * lamp, 0.62f * lamp, 0.10f * lamp);
			Lighting.AddLight(NPC.Center, 0.10f * lamp, 0.42f * lamp, 0.05f * lamp);
			if (Victim >= 0) {
				Lighting.AddLight(Seat, 0.95f, 0.98f, 0.62f);          // its coal lights up whoever is in it, and what they have in their hands
			}
			if (!tick) {
				return;
			}
			switch (CurrentPhase) {
				case Phase.Creep:
					if (Math.Abs(NPC.velocity.X) > 0.8f && t % 34 == 6) {
						SoundEngine.PlaySound(SoundID.NPCHit13 with { Pitch = -0.7f, Volume = 0.45f, MaxInstances = 2 }, NPC.Center);
					}
					if (Main.rand.NextBool(9) && CogpunkClientConfig.RollEffect()) {
						SludgeSystem.Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-60f, 60f), -4f), new Vector2(0f, -Main.rand.NextFloat(0.3f, 0.9f)));
					}
					break;
				case Phase.Wind:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.9f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.NPCHit13 with { Pitch = -0.9f, Volume = 0.8f }, NPC.Center);
					}
					break;
				case Phase.Leap:
					if (t == 1 && NPC.velocity.Y < -2f) {
						SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.4f, Volume = 0.9f }, NPC.Center);
						Splash(NPC.Bottom, 16, 50f, 4f);
					}
					if (t % 3 == 0 && CogpunkClientConfig.RollEffect()) {
						Dust.NewDustPerfect(NPC.Bottom + new Vector2(Main.rand.NextFloat(-26f, 26f), -16f), ModContent.DustType<SludgeSplash>(), new Vector2(0f, 1f), 0, default, 1.1f);
					}
					break;
				case Phase.Splat:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Splash with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = -0.7f, Volume = 1f }, NPC.Center);
						Splash(NPC.Bottom, 34, 76f, 7f);
					}
					break;
				case Phase.Melt:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.8f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.LiquidsWaterLava with { Pitch = -0.3f, Volume = 0.5f }, NPC.Center);
					}
					Splash(NPC.Bottom, 2, 70f, 2f);
					break;
				case Phase.Form:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.3f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item154 with { Pitch = -0.6f, Volume = 0.8f }, NPC.Center);
					}
					else if (t == BallTicks) {
						SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = -0.2f, Volume = 0.9f }, NPC.Center);
						Splash(NPC.Center, 14, 46f, 3f);
					}
					for (int k = 0; k < 2 && t < BallTicks && CogpunkClientConfig.RollEffect(); k++) {      // drawn in from all round
						Vector2 off = Main.rand.NextVector2CircularEdge(74f, 62f);
						SludgeSystem.Mote(NPC.Bottom - new Vector2(0f, 48f) + off, -off * 0.05f);
					}
					break;
				case Phase.Hold:
					if (t == 1) {
						SoundEngine.PlaySound(SoundID.Item2 with { Pitch = -0.95f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Splash with { Pitch = -0.3f, Volume = 1f }, NPC.Center);
						Splash(NPC.Center, 20, 50f, 4f);
					}
					else if (t % 26 == 0) {
						SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.7f + 0.3f * (t % 78 / 78f), Volume = 0.7f, MaxInstances = 2 }, NPC.Center);
					}
					if (t % 4 == 0 && CogpunkClientConfig.RollEffect()) {
						SludgeSystem.Mote(NPC.Bottom + new Vector2(Main.rand.NextFloat(-44f, 44f), -Main.rand.NextFloat(70f, 108f)), new Vector2(0f, -Main.rand.NextFloat(0.4f, 1.1f)));
					}
					break;
				case Phase.Spit:
					if (t == SpitAt) {
						SoundEngine.PlaySound(SoundID.NPCDeath13 with { Pitch = 0f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item95 with { Pitch = -0.5f, Volume = 0.9f }, NPC.Center);
						Splash(NPC.Top + new Vector2(0f, 10f), 24, 26f, 8f);
					}
					break;
				case Phase.Dying:
					if (t < 35 && t % 7 == 1) {
						SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.8f + t * 0.03f, Volume = 0.9f, MaxInstances = 4 }, NPC.Center);
						SoundEngine.PlaySound(SoundID.LiquidsWaterLava with { Pitch = -0.5f, Volume = 0.45f }, NPC.Center);
						Splash(NPC.Center - new Vector2(0f, 20f), 5, 40f, 3f);
					}
					else if (t == 35) {
						SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = -0.8f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Splash with { Pitch = -0.6f, Volume = 1f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.5f, Volume = 0.6f }, NPC.Center);
						Splash(NPC.Center, 60, 70f, 9f);
						for (int k = 1; k <= 2; k++) {
							SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Center - new Vector2(NPC.direction * -14f, 20f), new Vector2(NPC.direction * Main.rand.NextFloat(1f, 3f), -Main.rand.NextFloat(3f, 5f)), Mod.Find<ModGore>("Blob_Gore" + k).Type, out _);
						}
					}
					break;
			}
		}

		/// <summary>Twice a frame: its gel before the shots and the players, a thin film of it and all it carries after them. Vanilla asks this of hidden enemies alone, once a frame, and
		/// draws whoever is in one of these lists when its turn comes (decompiled <c>Main.CacheNPCDraws</c>, <c>DoDraw</c>).</summary>
		public override void DrawBehind(int index) {
			under = true;
			Main.instance.DrawCacheNPCProjectiles.Add(index);
			Main.instance.DrawCacheNPCsOverPlayers.Add(index);
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool page = NPC.IsABestiaryIconDummy, first = under && !page;
			under = false;
			if (!first && !page && (CurrentPhase == Phase.Flow || CurrentPhase == Phase.Form && Timer < 10f)) {
				DrawStream(spriteBatch, screenPos, ((CurrentPhase == Phase.Form ? FlowTicks : 0f) + Timer) / (FlowTicks + 10f));
			}
			if (!page && CurrentPhase == Phase.Flow) {
				return false;
			}
			int frame = Frame;
			bool flip = !page && NPC.direction > 0;
			float scale = page ? NPC.scale : 1f;
			Vector2 anchor = NPC.Bottom - screenPos + new Vector2(0f, page ? 0f : NPC.gfxOffY + GroundContact.Sink(Type, frame));      // its foot in the floor, not on it
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			Color light = page ? Color.White : Color.Lerp(Lighting.GetColor(NPC.Center.ToTileCoordinates()), Color.White, 0.35f);
			float clock = CurrentPhase == Phase.Dying ? Timer : 0f, fade = MathHelper.Clamp((DyingTicks - clock) / 22f, 0f, 1f);
			if (page) {
				fade = 1f;
			}
			float film = page ? Thick : CurrentPhase == Phase.Hold ? MathHelper.Lerp(Film, FilmHeld, Math.Min(1f, Timer / 24f)) : Film;       // thinner where somebody is to be seen in it
			if (first) {                                               // what the film leaves of it: together they are as thick as ever
				DepthLayers.DrawParts(spriteBatch, gel, R.GelAt, R.GelParts, frame, anchor, 0, light * ((Thick - film) / (1f - film) * fade), flip, scale, whole: true);
				return false;
			}
			if (!page && CurrentPhase == Phase.Leap) {
				for (int k = 2; k > 0; k--) {                           // its light trails behind it
					DepthLayers.DrawParts(spriteBatch, glow, R.GlowAt, R.GlowParts, frame, anchor - NPC.velocity * (k * 1.7f), 0, new Color(120, 220, 20, 0) * (0.34f - 0.10f * k), flip, scale, whole: true);
				}
			}
			DepthLayers.DrawParts(spriteBatch, gel, R.GelAt, R.GelParts, frame, anchor, 0, light * (film * fade), flip, scale, whole: true);
			DepthLayers.DrawParts(spriteBatch, inner, R.BodyAt, R.BodyParts, frame, anchor, 0, light * fade, flip, scale, whole: true);
			DepthLayers.DrawParts(spriteBatch, skin, R.SkinAt, R.SkinParts, frame, anchor, 0, light * fade, flip, scale, whole: true);
			DepthLayers.DrawParts(spriteBatch, glow, R.GlowAt, R.GlowParts, frame, anchor, 0, Color.White * fade, flip, scale, whole: true);
			if (halo?.IsLoaded == true) {
				float beat = 0.80f + 0.20f * MathF.Sin(Main.GlobalTimeWrappedHourly * (CurrentPhase is Phase.Hold or Phase.Dying ? 11f : 4f)), size = CurrentPhase == Phase.Form && !page ? 60f + 3f * Timer : 124f;
				Vector2 core = anchor + new Vector2(flip ? -R.CoreX[frame] : R.CoreX[frame], R.CoreY[frame]) * scale;
				if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
					beat = 0.8f;
				}
				float burns = CurrentPhase == Phase.Dying ? MathHelper.Clamp((64f - clock) / 24f, 0f, 1f) : 1f;
				spriteBatch.Draw(halo.Value, core, null, new Color(210, 130, 20, 0) * (0.42f * beat * burns), 0f, halo.Size() * 0.5f, size * scale / halo.Width(), SpriteEffects.None, 0f);
			}
			return false;
		}

		/// <summary>What it is while it is nowhere: drops that run from where it melted to where it will be, <paramref name="run"/> 0 to 1.</summary>
		private void DrawStream(SpriteBatch sb, Vector2 screenPos, float run) {
			if (drop?.IsLoaded != true || !MathSafety.IsFinite(left)) {
				return;
			}
			const int Count = 16, Cell = 34;
			Vector2 from = left - new Vector2(0f, 10f), to = NPC.Bottom - new Vector2(0f, 48f), side = (to - from).SafeNormalize(Vector2.UnitX);
			side = new Vector2(-side.Y, side.X);
			float high = MathHelper.Clamp(Vector2.Distance(from, to) * 0.12f, 16f, 60f);
			for (int k = 0; k < Count; k++) {
				float late = k / (float)Count * 0.45f, spread = MathF.Sin(k * 12.9898f), rise = 0.4f + 0.6f * MathF.Abs(MathF.Sin(k * 4.23f));
				for (int n = 2; n >= 0; n--) {                       // each with a tail
					float p = MathHelper.Clamp((run - late) / 0.55f - n * 0.05f, 0f, 1f);
					if (p is <= 0f or >= 1f) {
						continue;
					}
					float eased = p * p * (3f - 2f * p);
					Vector2 at = Vector2.Lerp(from + new Vector2(spread * 44f, 0f), to, eased) + side * (spread * 26f * MathF.Sin(p * MathHelper.Pi)) - new Vector2(0f, high * rise * MathF.Sin(p * MathHelper.Pi));
					Rectangle source = new(k % 3 * Cell, (k + (int)Timer / 3) % 4 * Cell, 32, 32);
					sb.Draw(drop.Value, new Vector2(MathF.Round(at.X - screenPos.X), MathF.Round(at.Y - screenPos.Y)), source, Color.White * (n == 0 ? 1f : 0.45f - 0.15f * n), 0f, new Vector2(16f), 1f, SpriteEffects.None, 0f);
				}
			}
		}
	}

	/// <summary>Client -> server: the Blob in this slot is touching me (one byte; the server knows who I am and checks the rest).</summary>
	public sealed class BlobPacket : CogpunkPacket
	{
		public void Send(int npc) {
			ModPacket packet = Begin();
			packet.Write((byte)npc);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int npc = reader.ReadByte();
			if (Main.netMode == NetmodeID.Server) {
				Blob.TryHold(npc, sender);
			}
		}
	}
}

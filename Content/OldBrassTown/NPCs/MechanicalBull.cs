using System;
using System.IO;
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
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.Utilities;
using R = Cogpunk.Content.OldBrassTown.NPCs.MechanicalBullRigData;

namespace Cogpunk.Content.OldBrassTown.NPCs
{
	/// <summary>
	/// Mechanical Bull, Westworld's steam rodeo bull; redrawn and reworked in 0.72.1 (user: "rework/redesign the mechanical bull enemy as it
	/// is bellow average in quality").
	/// <list type="bullet">
	/// <item><b>The charge</b> (the user's own idea of it, 2026-11-04: it "charges then rams the player dealing massive contact damage and
	/// knockback"): with its target roughly level with it (<see cref="ChargeHeight"/>) and in sight within <see cref="ChargeRange"/> it lowers
	/// its head and rakes the ground (<see cref="PawTicks"/> ticks), then charges straight at where the target was, up to <see
	/// cref="ChargeSpeed"/>: it doesn't turn, so a jump or a step aside clears it. Its horns reach <see cref="HornReach"/> px past its body.</item>
	/// <item><b>Again</b> (0.72.1): a charge that caught nobody ends in a skid, and it rears up, wheels round on its hind legs (<see
	/// cref="RearTicks"/> ticks: the next charge's warning) and comes back, up to <see cref="MaxCharges"/> charges in a row. After the last it
	/// stands blown (<see cref="WindedTicks"/> ticks, no contact damage): the time to hit it. A charge into a wall stuns it, as it always
	/// did (<see cref="StunTicks"/>), and ends the run.</item>
	/// <item><b>Its ground</b> (0.72.1): it needs a run (<see cref="RunUp"/>). With its target closer than that it turns its rump to them and
	/// trots off to make room, for <see cref="CorneredTicks"/> at most (then it charges from where it is); with room it stands and faces them
	/// until it has its breath back.</item>
	/// <item><b>The buck</b> (0.72.1): whoever stays behind it or over its rump while it trots is thrown off (<see cref="KickWarning"/> ticks
	/// with its rump down, then both hind legs out behind it for <see cref="KickStrike"/>), up and away.</item>
	/// </list>
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the charge's direction (locked by the server
	/// with the state change), <c>ai[3]</c> the cooldown; how many charges it has run and the buck's own wait ride its ExtraAI. The server
	/// decides; every side runs the movement and sets the contact damage from the synced state (each client checks its own player's
	/// contact: <see cref="ModifyCollisionData"/> puts the horns and the hooves where they are drawn).</para>
	/// </summary>
	public class MechanicalBull : GridWalkerNPC
	{
		private enum Phase { Trot, Paw, Charge, Skid, Rear, Winded, Stunned, Kick }

		public const int Life = 450, TrotDamage = 50, Defense = 18;       // Expert
		public const int ChargeDamage = 100, KickDamage = 70;              // Expert; the charge: the user's "massive contact damage"
		public const float ChargeKnockback = 2f;                           // "massive knockback": 9 instead of vanilla's 4.5
		public const float KickKnockback = 1.6f, KickLift = 8f;
		public const int Width = 76, Height = 46;
		public const float KnockbackResist = 0.1f;
		public const float TrotSpeed = 1.5f, TrotAccel = 0.06f, JumpSpeed = 6f;
		public const float ChargeSpeed = 9.5f, ChargeAccel = 0.45f;
		public const float ChargeRange = 28f * 16f;
		public const float ChargeHeight = 4f * 16f;
		public const float Overshoot = 6f * 16f;
		public const float RunUp = 9f * 16f, HoldFar = 20f * 16f, TrotOffSpeed = 1.9f;
		public const int CorneredTicks = 110;
		public const int MaxCharges = 3;
		public const int PawTicks = 45, RearTicks = 34, WheelTick = 15;     // the telegraphs: the first charge's, the next ones'; where it turns
		public const int ChargeMaxTicks = 110;
		public const int SkidTicks = 20;
		public const int StunTicks = 90, WindedTicks = 100;
		public const float WallStunSpeed = 4f;
		public const int ChargeCooldown = 75;
		public const int KickWarning = 30, KickStrike = 9, KickTicks = 56, KickCooldown = 150;
		public const int KickReach = 76, KickTop = 74, KickLow = 16;         // px behind its middle; over its hooves' line
		public const int HornReach = 40, HornTop = 40, HornLow = 8;
		public const float SpawnWeight = 0.45f;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GoreNames = { "MechanicalBull_GoreHead", "MechanicalBull_GoreHorn", "MechanicalBull_GoreHorn", "MechanicalBull_GoreDoor",
			"MechanicalBull_GoreSaddle", "MechanicalBull_GoreLeg", "MechanicalBull_GoreLeg", "MechanicalBull_GoreLeg" };
		private static readonly Vector2[] GoreAt = { new(-62f, -40f), new(-72f, -58f), new(-60f, -66f), new(-22f, -38f), new(12f, -54f), new(-26f, -14f),
			new(30f, -14f), new(38f, -14f) };                     // from its feet, facing left

		private Phase CurrentPhase => (Phase)State;
		private ref float ChargeDir => ref NPC.ai[2];
		private ref float Cooldown => ref NPC.ai[3];
		private float targetX;
		private int charges;                                       // this run's so far, synced
		private int kickWait;                                      // ticks until it may buck again, synced
		private int cornered;                                      // ticks it has been trying to make room (every side counts it from the synced positions)
		private float gait;                                        // px of the current gait's turn (visual)
		private int step;                                          // the last gait frame a hoof was heard in (visual)

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int Columns => R.Columns;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<OldBrassTownBiome>().ModBiomeBestiaryInfoElement;

		/// <summary>Its furnace roars when it means harm, and gutters when it is spent.</summary>
		protected override float GlowStrength => CurrentPhase switch {
			Phase.Paw or Phase.Charge or Phase.Rear or Phase.Kick or Phase.Skid => 1f,
			Phase.Winded or Phase.Stunned => 0.45f + 0.15f * MathF.Sin(Timer * 0.35f),
			_ => 0.8f,
		};

		private bool Charging => CurrentPhase == Phase.Charge;
		private bool Kicking => CurrentPhase == Phase.Kick && Timer >= KickWarning && Timer < KickWarning + KickStrike;
		private int Face => NPC.direction == 0 ? -1 : NPC.direction;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			far = near = glow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;   // a machine
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, TrotDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = 300f;
			NPC.aiStyle = -1;
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => OldBrassTownSpawnRules.TownSpawnWeight(spawnInfo, SpawnWeight);

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Accessories.RedCloth>(), Accessories.RedCloth.DropOneIn));
		}

		public override void SendExtraAI(BinaryWriter writer) {
			base.SendExtraAI(writer);
			writer.Write((byte)charges);
			writer.Write((byte)Math.Min(kickWait, 255));
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			base.ReceiveExtraAI(reader);
			charges = Math.Min((int)reader.ReadByte(), MaxCharges);
			kickWait = reader.ReadByte();
		}

		protected override void UpdateState() {
			if (Cooldown > 0f) {
				Cooldown--;
			}
			if (kickWait > 0) {
				kickWait--;
			}
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : Face;
			// contact damage from the synced state, on every side (defDamage holds the mode-scaled contact damage)
			NPC.damage = CurrentPhase switch {
				Phase.Charge => NPC.defDamage * ChargeDamage / TrotDamage,
				Phase.Kick => Kicking ? NPC.defDamage * KickDamage / TrotDamage : 0,
				Phase.Stunned or Phase.Winded => 0,
				_ => NPC.defDamage,
			};
			switch (CurrentPhase) {
				case Phase.Paw:
					Run(0, 0f, TrotAccel * 4f, JumpSpeed);
					NPC.direction = NPC.spriteDirection = dir;
					if (IsAuthority && Timer >= PawTicks) {
						charges = 1;
						ChargeDir = dir;
						ChangeState((int)Phase.Charge);
					}
					break;
				case Phase.Charge:
					DoCharge(target);
					break;
				case Phase.Skid:
					NPC.velocity.X *= 0.88f;
					if (IsAuthority && Timer >= SkidTicks) {
						AfterCharge(target);
					}
					break;
				case Phase.Rear:
					NPC.velocity.X *= 0.8f;
					if (Timer >= WheelTick) {
						NPC.direction = NPC.spriteDirection = Timer == WheelTick || Timer < RearTicks - 6 ? dir : Face;
					}
					if (IsAuthority && Timer >= RearTicks) {
						charges++;
						ChargeDir = Face;
						ChangeState((int)Phase.Charge);
					}
					break;
				case Phase.Winded:
				case Phase.Stunned:
					NPC.velocity.X *= 0.85f;
					if (IsAuthority && Timer >= (CurrentPhase == Phase.Winded ? WindedTicks : StunTicks)) {
						Rest();
					}
					break;
				case Phase.Kick:
					NPC.velocity.X *= 0.8f;
					if (IsAuthority && Timer >= KickTicks) {
						kickWait = KickCooldown;
						ChangeState((int)Phase.Trot);
					}
					break;
				default:
					bool room = target == null || Math.Abs(dx) >= RunUp;
					cornered = room ? 0 : Math.Min(cornered + 1, CorneredTicks);
					if (!room && cornered < CorneredTicks) {
						Run(-dir, TrotOffSpeed, TrotAccel, JumpSpeed);
					}
					else {
						Run(target != null && Math.Abs(dx) > HoldFar ? dir : 0, TrotSpeed, TrotAccel, JumpSpeed);
					}
					FaceMotion(room ? dir : -dir);
					if (!IsAuthority || !Grounded) {
						break;
					}
					if (kickWait <= 0 && SomeoneBehind()) {
						ChangeState((int)Phase.Kick);
					}
					else if (Cooldown <= 0f && (room || cornered >= CorneredTicks) && CanCharge(target)) {
						NPC.direction = NPC.spriteDirection = dir;
						ChangeState((int)Phase.Paw);
					}
					break;
			}
			if (!Main.dedServ) {
				Effects();
			}
		}

		private bool CanCharge(Player target) => target != null && Math.Abs(target.Center.X - NPC.Center.X) < ChargeRange
			&& Math.Abs(target.Bottom.Y - NPC.Bottom.Y) < ChargeHeight
			&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height);

		/// <summary>Server: the skid is over: round again if the charge caught nobody and it has the breath, else it is blown.</summary>
		private void AfterCharge(Player target) {
			if (charges >= MaxCharges) {
				ChangeState((int)Phase.Winded);
			}
			else if (charges > 0 && CanCharge(target)) {
				ChangeState((int)Phase.Rear);
			}
			else {
				Rest();
			}
		}

		private void Rest() {
			charges = 0;
			Cooldown = ChargeCooldown;
			ChangeState((int)Phase.Trot);
		}

		/// <summary>Straight along the locked direction, never turning; a wall at speed stuns it, overshooting the target (as
		/// it stood when the charge began) by <see cref="Overshoot"/> or running out of time makes it skid (server).</summary>
		private void DoCharge(Player target) {
			int dir = ChargeDir >= 0f ? 1 : -1;
			if (Timer == 1f) {
				targetX = target != null ? target.Center.X : NPC.Center.X + dir * ChargeRange;
			}
			Run(dir, ChargeSpeed, ChargeAccel, JumpSpeed * 0.6f);
			NPC.direction = NPC.spriteDirection = dir;
			if (!IsAuthority) {
				return;
			}
			if (NPC.collideX && Math.Abs(NPC.oldVelocity.X) > WallStunSpeed) {
				NPC.velocity.X = -dir * 2f;                     // bounced off the wall
				ChangeState((int)Phase.Stunned);
				return;
			}
			bool rammed = RammedSomeone();
			if (rammed) {
				charges = 0;                                    // it got its man: no need to come back at once
			}
			bool past = dir > 0 ? NPC.Center.X > targetX + Overshoot : NPC.Center.X < targetX - Overshoot;
			if (past || Timer >= ChargeMaxTicks || rammed) {
				ChangeState((int)Phase.Skid);
			}
		}

		/// <summary>The horns' box in a charge: past its chest, at the height it carries them.</summary>
		private Rectangle Horns(Rectangle body) => new(Face > 0 ? body.Right : body.Left - HornReach, body.Bottom - HornTop, HornReach, HornTop - HornLow);

		/// <summary>Where the buck lands: from its rump back as far as its hooves go, and over it.</summary>
		private Rectangle Hooves(Rectangle body) {
			int middle = body.Center.X;
			return new Rectangle(Face > 0 ? middle - KickReach : middle, body.Bottom - KickTop, KickReach, KickTop - KickLow);
		}

		/// <summary>
		/// Server: a ram ends the charge in a skid. The thrown player flies at 9 px/tick and the bull runs at 9.5, so a
		/// charge that kept going caught them again once their hurt immunity ran out. The touch is tested here like the
		/// Boombot's (player hitboxes as the server has them, a little slack), since vanilla decides the contact hit on
		/// the hit player's own client.
		/// </summary>
		private bool RammedSomeone() {
			Rectangle box = NPC.Hitbox, horns = Horns(box);
			box.Inflate(4, 4);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && (box.Intersects(player.Hitbox) || horns.Intersects(player.Hitbox))) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Server: is a living player where its hind hooves would land?</summary>
		private bool SomeoneBehind() {
			Rectangle box = Hooves(NPC.Hitbox);
			box.Inflate(-6, 0);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost && box.Contains(player.Center.ToPoint())) {
					return true;
				}
			}
			return false;
		}

		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			if (Kicking) {
				npcHitbox = Hooves(npcHitbox);
			}
			else if (Charging) {
				Rectangle horns = Horns(npcHitbox);
				if (horns.Intersects(victimHitbox)) {
					npcHitbox = horns;
				}
			}
			return true;
		}

		/// <summary>The charge throws the player <see cref="ChargeKnockback"/> times as far, the way the bull runs (vanilla
		/// hurts players with contact knockback 4.5 whatever the NPC's own; decompiled <c>Player.Hurt</c>); the buck, away behind it.</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (Charging) {
				modifiers.Knockback *= ChargeKnockback;
				modifiers.HitDirectionOverride = ChargeDir >= 0f ? 1 : -1;
			}
			else if (Kicking) {
				modifiers.Knockback *= KickKnockback;
				modifiers.HitDirectionOverride = -Face;
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			if (Kicking && !target.noKnockback && !target.dead) {
				target.velocity.Y = Math.Min(target.velocity.Y, -KickLift * target.gravDir);
			}
			if ((Charging || Kicking) && !Main.dedServ) {
				SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.5f, Volume = 0.9f, MaxInstances = 2 }, target.Center);
			}
		}

		// effects (clients)

		private Vector2 At(int x, int y) => NPC.Bottom + new Vector2(x * -Face, y);

		private static void Puff(Vector2 at, int type, int count, Vector2 velocity, float scale, bool floats, float spread = 1f) {
			for (int k = 0; k < count; k++) {
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, type, out Dust d)) {
					d.velocity = velocity + Main.rand.NextVector2Circular(spread, spread);
					d.noGravity = floats;
					d.scale = scale;
				}
			}
		}

		/// <summary>The furnace's light, the stacks' smoke, the snorts, the hooves, the bellow, the blown valves.</summary>
		private void Effects() {
			int k = Math.Clamp(Frame, 0, R.Frames - 1);
			Vector2 stack = At(R.StackX[k], R.StackY[k]), snout = At(R.SnoutX[k], R.SnoutY[k]), rump = At(40, -30);
			bool hot = CurrentPhase is Phase.Paw or Phase.Charge or Phase.Rear or Phase.Kick;
			Lighting.AddLight(At(R.DoorX, R.DoorY), hot ? 0.75f : 0.4f, hot ? 0.38f : 0.2f, hot ? 0.1f : 0.06f);
			if (Main.rand.NextBool(Charging ? 1 : hot ? 3 : 9)) {
				Puff(stack, DustID.Smoke, 1, new Vector2(-NPC.velocity.X * 0.1f, -1.6f), Charging ? 1.5f : 1.1f, true, 0.5f);
				if (hot && Main.rand.NextBool(4)) {
					Puff(stack, DustID.Torch, 1, new Vector2(-NPC.velocity.X * 0.1f, -2f), 1.1f, true, 0.8f);
				}
			}
			switch (CurrentPhase) {
				case Phase.Paw:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item34 with { Pitch = -0.6f, Volume = 0.7f, MaxInstances = 2 }, snout);        // a snort of steam
					}
					if (Timer % 14f == 9f) {
						SoundEngine.PlaySound(SoundID.NPCHit41 with { Pitch = -0.3f, Volume = 0.5f, MaxInstances = 3 }, NPC.Bottom);   // a hoof rakes
						Puff(At(-18, -4), DustID.Sand, 4, new Vector2(-Face * 2.6f, -1.8f), 1.1f, false);
					}
					if (Timer % 15f < 5f) {
						Puff(snout, DustID.Smoke, 1, new Vector2(Face * 2.2f, 0.8f), 1.2f, true, 0.4f);
					}
					break;
				case Phase.Charge:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.DD2_OgreRoar with { Pitch = 0.4f, Volume = 0.55f, MaxInstances = 2 }, NPC.Center);   // the bellow
					}
					if (Grounded && Timer % 3f == 0f) {
						Puff(At(20, -4), DustID.Sand, 1, new Vector2(-Face * 2.5f, -1.6f), 1.2f, false);
					}
					break;
				case Phase.Skid:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item55 with { Pitch = -0.4f, Volume = 0.45f, MaxInstances = 2 }, NPC.Bottom);
					}
					if (Grounded && Timer % 2f == 0f && Math.Abs(NPC.velocity.X) > 1f) {
						Puff(At(-34, -4), Timer % 6f == 0f ? DustID.Torch : DustID.Sand, 1, new Vector2(NPC.velocity.X * 0.4f, -1.6f), 1.1f, false);
					}
					break;
				case Phase.Rear:
					if (Timer == 4f) {
						SoundEngine.PlaySound(SoundID.DD2_OgreHurt with { Pitch = 0.1f, Volume = 0.6f, MaxInstances = 2 }, NPC.Center);
						Puff(snout, DustID.Smoke, 4, new Vector2(Face * 1.8f, -0.6f), 1.3f, true);
					}
					if (Timer == RearTicks - 3) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.2f, Volume = 0.4f, MaxInstances = 2 }, NPC.Bottom);        // its fore hooves come down
						Puff(At(-22, -4), DustID.Sand, 6, new Vector2(0f, -1.6f), 1.2f, false, 2.2f);
					}
					break;
				case Phase.Kick:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item34 with { Pitch = -0.2f, Volume = 0.7f, MaxInstances = 2 }, NPC.Center);
					}
					if (Timer < KickWarning && Timer % 6f == 0f) {
						Puff(rump, DustID.Smoke, 1, new Vector2(-Face * 1.6f, -0.8f), 1.2f, true, 0.6f);
					}
					if (Timer == KickWarning) {
						SoundEngine.PlaySound(SoundID.DD2_MonkStaffSwing with { Pitch = -0.2f, Volume = 0.9f, MaxInstances = 2 }, NPC.Center);
						Puff(rump, DustID.Torch, 6, new Vector2(-Face * 4f, -1.4f), 1.3f, true, 1.6f);
					}
					break;
				case Phase.Winded:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item34 with { Pitch = -0.9f, Volume = 1f, MaxInstances = 2 }, NPC.Center);        // the valves blow
						Puff(stack, DustID.Smoke, 10, new Vector2(0f, -3f), 1.7f, true, 1.6f);
					}
					if (Timer % 5f == 0f) {
						Puff(Timer % 10f == 0f ? snout : At(-6, -50), DustID.Smoke, 1, new Vector2(Timer % 10f == 0f ? Face * 1.2f : 0f, -1.4f), 1.4f, true, 0.6f);
					}
					break;
				case Phase.Stunned:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = -0.7f, Volume = 1f }, snout);
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.1f, Volume = 0.6f }, snout);
						Puff(snout, DustID.Torch, 10, new Vector2(-Face * 2f, -2f), 1.4f, false, 2f);
						Puff(snout, DustID.Smoke, 6, new Vector2(-Face, -1f), 1.5f, true);
					}
					if (Timer % 7f == 0f) {
						Puff(At(-50, -52), DustID.Smoke, 1, new Vector2(0f, -1.4f), 1.2f, true, 0.5f);
					}
					break;
			}
		}

		/// <summary>The frame: gaits by the px it has covered (its planted hooves don't slide), the rest by the synced timer. Visual only.</summary>
		protected override int PickFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Paw:
					return R.Paw + (t < 5 ? 0 : t < 10 ? 1 : 2 + (t - 10) / 4 % 4);
				case Phase.Charge:
					return R.Charge + Gait(R.ChargeCycle, R.ChargeFrames);
				case Phase.Skid:
					return R.Skid + t / 5 % R.SkidFrames;
				case Phase.Rear:
					return R.Rear + (t < 8 ? 0 : t < RearTicks - 8 ? 1 : 2);
				case Phase.Kick:
					return R.Kick + (t < 8 ? 0 : t < KickWarning ? 1 : t < KickWarning + 3 ? 2 : t < KickWarning + KickStrike ? 3 : t < KickWarning + KickStrike + 6 ? 4 : 5);
				case Phase.Winded:
				case Phase.Stunned:
					return R.Winded + t / 9 % R.WindedFrames;
			}
			if (!Grounded) {
				return R.Air;
			}
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				return R.Trot + Gait(R.TrotCycle, R.TrotFrames);
			}
			return R.Idle + (int)((Main.GameUpdateCount / 10 + (uint)NPC.whoAmI) % R.IdleFrames);
		}

		private int Gait(int cycle, int frames) {
			gait = (gait + Math.Abs(NPC.velocity.X)) % cycle;
			int frame = Math.Min(frames - 1, (int)(gait * frames / cycle));
			if (frame != step && !Main.dedServ && !NPC.IsABestiaryIconDummy && Grounded && frame % (frames / 2) == 0) {      // a hoof comes down
				SoundEngine.PlaySound(SoundID.NPCHit41 with { Pitch = Charging ? -0.7f : -0.85f, Volume = Charging ? 0.4f : 0.16f, MaxInstances = 4 }, NPC.Bottom);
			}
			step = frame;
			return frame;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 24;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.Copper : i % 3 == 1 ? DustID.Iron : DustID.Torch, out _);
			}
			if (NPC.life <= 0) {
				for (int i = 0; i < GoreNames.Length; i++) {
					if (Mod.TryFind(GoreNames[i], out ModGore gore)) {
						SafeSpawn.TryNewGore(NPC.GetSource_Death(), At((int)GoreAt[i].X, (int)GoreAt[i].Y), NPC.velocity * 0.5f + Main.rand.NextVector2Circular(3f, 3f)
							- Vector2.UnitY * 1.5f, gore.Type, out _);
					}
				}
			}
		}
	}
}

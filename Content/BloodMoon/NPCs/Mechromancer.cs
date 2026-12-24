using System;
using Cogpunk.Content.BloodMoon.Projectiles;
using Cogpunk.Content.BloodMoon.Weapons;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Combat;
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
using R = Cogpunk.Content.BloodMoon.NPCs.MechromancerRigData;

namespace Cogpunk.Content.BloodMoon.NPCs
{
	/// <summary>
	/// Mechromancer (Mecromante), a Hardmode Blood Moon mini-boss (0.18.0, user: "mechromancer who should now spawn only on
	/// hardmode bloodmoon"; any Blood Moon after Skeletron until then: its numbers went up to match, my call). Redrawn and reworked in
	/// 0.72.0 (user: "redesign/rework the mechromancer so it looks cooler and better quality"): a halo of broken clockwork turns behind
	/// it, and it throws it (<see cref="MechromancerHalo"/>, a third spell); its dead come out of graves that burn open and stay open
	/// round them.
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the ticks since its last cast, <c>ai[3]</c>
	/// since its last summon (every side counts; the server's values ride each sync); the server targets, decides,
	/// fires and marks the graves; the drift runs on every side from synced positions; the floating eyes are drawing
	/// only (their orbit from the game clock, their gaze from the synced target). The ticks since its last throw and until a broken
	/// halo is whole again ride its ExtraAI; the thrown halo itself says it is out (<see cref="HaloAway"/>). Spawns through <see
	/// cref="SafeSpawn"/>, the graves and zombies capped (<see cref="MaxMinions"/>), the ground search bounded and
	/// bounds-checked (<see cref="TileSafety"/>).</para>
	/// </summary>
	public class Mechromancer : GridWalkerNPC
	{
		private enum Phase { Float, Cast, Summon, Leave, Hurl }

		public const int Life = 6000, ContactDamage = 0, Defense = 24;    // 0.18.0: Hardmode (1500 / 18 before)
		public const int CogDamage = 70;                                   // Expert, each (44 before 0.18.0)
		public const int Volley = 3;
		public const float CogSpeed = 7.5f, CogSpread = 0.17f;              // ~10 degrees between cogs
		public const int CastTelegraph = 40;                                // >= 30 at T0-T4
		public const int CastTicks = CastTelegraph + 30;
		public const int CastCooldown = 150;
		public const int SummonTelegraph = 50;
		public const int SummonTicks = SummonTelegraph + 30;
		public const int SummonCooldown = 480;
		// the halo: taken back over its shoulder, its flight set HurlLock ticks in (it screams), thrown at the end of the telegraph
		public const int HaloDamage = 90;                                   // Expert
		public const int HurlTelegraph = 46, HurlLock = 26;
		public const int HurlTicks = HurlTelegraph + 28;
		public const int HurlCooldown = 360;
		public const float HurlRange = 22f * 16f;
		public const int HaloRegrow = 480, HaloKindle = 40;                 // broken: whole again after 8 s, burning in over the last 40 ticks
		public const int MinionsPerSummon = 4, MaxMinions = 8;               // 0.72.1 (user: "he should spawn 4 instead of 2"); 4 at most until then
		public const float FloatSpeed = 1.6f, FloatAccel = 0.05f;
		public const float KeepX = 13f * 16f, KeepY = 5f * 16f;
		// the floaty rule: a lagged follow, a slow sway and bob round its spot, and a close hover within a blade's
		// reach of a melee fighter
		public const float SwayX = 3f * 16f, BobY = 20f, MeleeSwayX = 12f, MeleeBobY = 8f;
		// a melee fighter gets it close, eased in over BossNPC.MeleeBlendTicks and tracked at BossNPC.MeleeTrackSpeed
		public const float MeleeGap = 14f, MeleeLift = 6f;
		public const float SpellRange = 40f * 16f;
		// the graves: either side of the target, the second pair farther out, each on the first floor found near its spot
		public const int GraveOffsetTiles = 5, GraveStepTiles = 6, GraveJitterTiles = 1, GraveGapTiles = 4, GraveTries = 6, GroundSearchTiles = 16;
		public const int LostTargetTicks = 180;
		public const int LeaveFadeTicks = 60;
		public const float SpawnWeight = 0.04f;
		public const int BoneMin = 6, BoneMax = 12;
		public const int PossessedCogOdds = 4;
		// the floating eyes (drawing only): how many, their orbit round its shoulders (game px), a lap's length, their bob
		public const int EyeCount = 5;
		public const float EyeOrbitX = 62f, EyeOrbitY = 16f, EyeDrop = 26f;
		public const int EyeLapTicks = 300, SummonEyeLapTicks = 90;

		/// <summary>The sparks of its soul fire: vanilla's mint torch spark, the fire's own green (the cursed torch's lime until 0.72.0).</summary>
		internal const int SoulDust = DustID.Terragrim;

		private static Asset<Texture2D> far, near, glow, eye, eyeGlow;
		private static readonly string[] GoreNames = { "Mechromancer_GoreHood",
			"Mechromancer_GoreClaw", "Mechromancer_GoreClaw", "Mechromancer_GoreRobe", "Mechromancer_GoreRobe", "Mechromancer_GoreRobe" };
		private static readonly Vector2[] GoreAt = { new(-14f, -84f), new(-40f, -62f), new(28f, -30f), new(-8f, -50f),
			new(4f, -34f), new(-4f, -18f) };                     // from its hem, facing left

		private Phase CurrentPhase => (Phase)State;
		private ref float SinceCast => ref NPC.ai[2];
		private ref float SinceSummon => ref NPC.ai[3];
		private int lostTarget;
		private Vector2 focus;
		private int focusTarget = -1;
		private int driftClock;
		private float meleeBlend;                           // 0..1 into the melee hover (BossNPC's melee approach), synced
		private int sinceHurl;                              // ticks since its last throw, synced
		private int haloBroken;                             // ticks until its broken halo is whole again, synced
		private Vector2 hurlAim;                            // server: where the halo will go
		private float haloSpin;                             // clients: the halo's turn, in frames
		private float eyeTurn, eyeSpeed = MathHelper.TwoPi / EyeLapTicks;      // clients: the eyes' turn round it, and how fast (radians, a tick)

		/// <summary>Set by its thrown halo every tick it is out (<see cref="MechromancerHalo"/>); above 0: it is.</summary>
		internal int HaloAway;

		/// <summary>Whether the halo turns behind it: not thrown, not broken.</summary>
		public bool WearsHalo => HaloAway <= 0 && haloBroken <= HaloKindle && !(CurrentPhase == Phase.Hurl && Timer >= HurlTelegraph);

		/// <summary>Where the halo belongs, world space.</summary>
		public Vector2 HaloHome => NPC.Bottom + new Vector2(R.HaloX[R.Float] * -NPC.direction, R.HaloY[R.Float]);

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int Columns => R.Columns;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Events.BloodMoon;

		/// <summary>The bob of the float, drawing only.</summary>
		protected override Vector2 DrawAnchor {
			get {
				float bob = NPC.IsABestiaryIconDummy ? 0f : MathF.Round(MathF.Sin((Main.GameUpdateCount + NPC.whoAmI * 31) % 112 * MathHelper.TwoPi / 112f) * 2f) * 2f;
				return NPC.Bottom - new Vector2(0f, bob + 2f);
			}
		}

		protected override float GlowStrength => CurrentPhase == Phase.Leave ? Math.Max(0f, 1f - Timer / LeaveFadeTicks) : 1f;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			eye = DepthLayers.RequestOptional(Texture + "_Eye");
			eyeGlow = DepthLayers.RequestOptional(Texture + "_EyeGlow");
		}

		public override void Unload() {
			far = near = glow = eye = eyeGlow = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Mechanical[Type] = true;
			CogpunkSets.Undead[Type] = true;
			CogpunkSets.Miniboss[Type] = true;
			NPCID.Sets.NeedsExpertScaling[Type] = true;                        // no contact damage: vanilla would skip its life's mode scaling (0.72.0: it had 3000)
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Poisoned] = true;   // a machine
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Surface,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Events.BloodMoon,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override void SetDefaults() {
			NPC.width = 40;
			NPC.height = 92;                                 // the horns, the sleeves and the floating eyes are not body)
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = 0f;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath52;
			NPC.value = Item.buyPrice(gold: 1);
			NPC.rarity = 2;                                  // the Lifeform Analyzer calls it out
			NPC.aiStyle = -1;
		}

		/// <summary>The Blood Moon on the surface at night, in Hardmode (0.18.0), one at a time.</summary>
		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			if (!Main.bloodMoon || Main.dayTime || !Main.hardMode || spawnInfo.Invasion || spawnInfo.PlayerSafe || spawnInfo.Water
				|| !spawnInfo.Player.ZoneOverworldHeight || NPC.AnyNPCs(Type)) {
				return 0f;
			}
			return SpawnWeight;
		}

		public override void OnSpawn(IEntitySource source) {
			if (IsAuthority) {
				SinceCast = CastCooldown / 2f;
				SinceSummon = SummonCooldown - 90f;              // its first spell is soon a summon: what it is known for
				sinceHurl = HurlCooldown - 280;
				NPC.netUpdate = true;
			}
		}

		/// <summary>The floaty rule: it never hurts by touch.</summary>
		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		public override void SendExtraAI(System.IO.BinaryWriter writer) {
			base.SendExtraAI(writer);
			writer.Write(driftClock);
			writer.Write((byte)Math.Clamp((int)MathF.Round(meleeBlend * 255f), 0, 255));
			writer.Write((short)Math.Min(sinceHurl, HurlCooldown));
			writer.Write((short)haloBroken);
		}

		public override void ReceiveExtraAI(System.IO.BinaryReader reader) {
			base.ReceiveExtraAI(reader);
			int clock = reader.ReadInt32();
			driftClock = clock >= 0 && clock < BossNPC.DriftPeriodX * BossNPC.DriftPeriodY ? clock : 0;
			meleeBlend = reader.ReadByte() / 255f;
			sinceHurl = Math.Clamp((int)reader.ReadInt16(), 0, HurlCooldown);
			haloBroken = Math.Clamp((int)reader.ReadInt16(), 0, HaloRegrow);
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ItemID.Bone, 1, BoneMin, BoneMax));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<PossessedCog>(), PossessedCogOdds));
		}

		protected override void UpdateState() {
			if (CurrentPhase != Phase.Leave) {
				Retarget();
			}
			Player target = Target;
			int dir = target != null ? (target.Center.X >= NPC.Center.X ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			SinceCast++;
			SinceSummon++;
			sinceHurl = Math.Min(sinceHurl + 1, HurlCooldown);
			if (HaloAway > 0) {
				HaloAway--;
			}
			if (haloBroken > 0) {
				haloBroken--;
			}
			if (IsAuthority && CurrentPhase != Phase.Leave) {
				lostTarget = target == null ? lostTarget + 1 : 0;
				if (Main.dayTime || lostTarget >= LostTargetTicks) {
					ChangeState((int)Phase.Leave);
				}
			}
			NPC.damage = CurrentPhase == Phase.Leave ? 0 : NPC.defDamage;
			switch (CurrentPhase) {
				case Phase.Cast:
					NPC.velocity *= 0.9f;
					NPC.direction = NPC.spriteDirection = dir;
					if (Timer == CastTelegraph && IsAuthority) {
						Fire(target);
					}
					if (IsAuthority && Timer >= CastTicks) {
						SinceCast = 0f;
						ChangeState((int)Phase.Float);
					}
					break;
				case Phase.Summon:
					NPC.velocity *= 0.9f;
					NPC.direction = NPC.spriteDirection = dir;
					if (Timer == 1f && IsAuthority) {
						MarkGraves(target);
					}
					if (IsAuthority && Timer >= SummonTicks) {
						SinceSummon = 0f;
						ChangeState((int)Phase.Float);
					}
					break;
				case Phase.Hurl:
					NPC.velocity *= 0.9f;
					if (Timer <= HurlLock) {
						NPC.direction = NPC.spriteDirection = dir;
					}
					if (IsAuthority) {
						if (target != null && (Timer <= HurlLock || hurlAim == Vector2.Zero)) {
							hurlAim = target.Center;
						}
						if (Timer == HurlTelegraph) {
							Hurl();
						}
						if (Timer >= HurlTicks) {
							sinceHurl = 0;
							SinceCast = Math.Min(SinceCast, CastCooldown - 60f);
							ChangeState((int)Phase.Float);
						}
					}
					break;
				case Phase.Leave:
					NPC.velocity.X *= 0.95f;
					NPC.velocity.Y = Math.Max(NPC.velocity.Y - 0.08f, -3f);
					NPC.alpha = Math.Min(255, (int)(Timer * 255f / LeaveFadeTicks));
					if (IsAuthority && Timer >= LeaveFadeTicks) {
						NPC.active = false;
						if (Main.netMode == NetmodeID.Server) {
							NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
						}
					}
					break;
				default:
					Drift(target);
					NPC.direction = NPC.spriteDirection = dir;
					if (IsAuthority && target != null && Vector2.DistanceSquared(target.Center, NPC.Center) < SpellRange * SpellRange) {
						if (SinceSummon >= SummonCooldown && Timer % 30f == 0f && OwnMinions() <= MaxMinions - MinionsPerSummon) {
							ChangeState((int)Phase.Summon);
						}
						else if (sinceHurl >= HurlCooldown && WearsHalo && haloBroken <= 0 && Vector2.DistanceSquared(target.Center, NPC.Center) < HurlRange * HurlRange
							&& Collision.CanHitLine(HaloHome, 1, 1, target.position, target.width, target.height)) {
							hurlAim = Vector2.Zero;
							ChangeState((int)Phase.Hurl);
						}
						else if (HaloAway <= 0 && SinceCast >= CastCooldown && Collision.CanHitLine(FirePoint(R.Cast + ReleaseFrame), 1, 1, target.position, target.width, target.height)) {
							ChangeState((int)Phase.Cast);
						}
					}
					break;
			}
			if (!Main.dedServ) {
				Effects();
			}
		}

		/// <summary>
		/// Every side: eases towards its spot beside the target (the side it is on), slowly, through walls. The floaty
		/// rule: the spot hangs round a point that follows the target with a lag (<see cref="BossNPC.FocusFollow"/>)
		/// and sways and bobs (<see cref="BossNPC.DriftPeriodX"/>, <see cref="BossNPC.DriftPeriodY"/>; its clock synced
		/// in its ExtraAI); a melee fighter (<see cref="MeleeFocus"/>) gets it close, within a blade's reach: it slides
		/// in over 1.5 s and tracks slowly.
		/// </summary>
		private void Drift(Player target) {
			driftClock = (driftClock + 1) % (BossNPC.DriftPeriodX * BossNPC.DriftPeriodY);
			bool melee = target != null && MeleeFocus.Of(target);
			meleeBlend = MathHelper.Clamp(meleeBlend + (melee ? 1f : -1f) / BossNPC.MeleeBlendTicks, 0f, 1f);
			if (target == null) {
				NPC.velocity *= 0.95f;
				return;
			}
			float m = meleeBlend * meleeBlend * (3f - 2f * meleeBlend);          // eased, as BossNPC.MeleeAmount
			if (focusTarget != target.whoAmI || !float.IsFinite(focus.X) || !float.IsFinite(focus.Y)) {
				focusTarget = target.whoAmI;
				focus = target.Center;
			}
			focus += (target.Center - focus) * MathHelper.Lerp(BossNPC.FocusFollow, BossNPC.MeleeFocusFollow, m);
			float sway = MathF.Sin(driftClock * MathHelper.TwoPi / BossNPC.DriftPeriodX);
			float bob = MathF.Sin(driftClock * MathHelper.TwoPi / BossNPC.DriftPeriodY + MathHelper.PiOver2);
			float side = NPC.Center.X < focus.X ? -1f : 1f;
			Vector2 near = new(focus.X + side * (target.width * 0.5f + MeleeGap + NPC.width * 0.5f + sway * MeleeSwayX),
				focus.Y + target.height * 0.5f - MeleeLift - NPC.height * 0.5f + bob * MeleeBobY);
			Vector2 far = focus + new Vector2(side * KeepX + sway * SwayX, -KeepY + bob * BobY);
			Vector2 goal = Vector2.Lerp(far, near, m);
			float speed = MathHelper.Lerp(FloatSpeed, BossNPC.MeleeTrackSpeed, m);
			float turn = MathHelper.Lerp(FloatAccel * 4f, BossNPC.MeleeTrackAccel, m);
			Vector2 to = goal - NPC.Center;
			Vector2 want = to.LengthSquared() > 64f ? to.SafeNormalize(Vector2.Zero) * Math.Min(speed, to.Length() * 0.08f + 0.4f) : Vector2.Zero;
			NPC.velocity = Vector2.Lerp(NPC.velocity, want, turn);
			if (NPC.velocity.LengthSquared() > speed * speed) {
				NPC.velocity = NPC.velocity.SafeNormalize(Vector2.Zero) * speed;
			}
			if (IsAuthority && Timer % 45f == 0f) {
				NPC.netUpdate = true;                             // a gentle correction for clients' drift
			}
		}

		/// <summary>Server: the halo leaves its claw for where the target was as it screamed.</summary>
		private void Hurl() {
			Vector2 from = HaloPoint(R.Hurl + 3);
			Vector2 aim = (hurlAim - from).SafeNormalize(new Vector2(NPC.direction, 0f));
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, aim * MechromancerHalo.Speed, ModContent.ProjectileType<MechromancerHalo>(),
				ExpertStats.HostileProjectile(NPC, HaloDamage), 5f, out _, Main.myPlayer, NPC.whoAmI);
		}

		/// <summary>Every side, from the thrown halo's end: back on its shoulders, or broken.</summary>
		internal void HaloBack(bool caught) {
			HaloAway = 0;
			if (!caught) {
				haloBroken = HaloRegrow;
				if (IsAuthority) {
					NPC.netUpdate = true;
				}
			}
			haloSpin = 0f;
		}

		/// <summary>The middle of the halo in <paramref name="frame"/> (world space; the art faces left).</summary>
		private Vector2 HaloPoint(int frame) {
			int k = Math.Clamp(frame, 0, R.HaloX.Length - 1);
			return NPC.Bottom + new Vector2(R.HaloX[k] * -NPC.direction, R.HaloY[k]);
		}

		/// <summary>The Cast frame the volley leaves in: the thrust (Cast4).</summary>
		private const int ReleaseFrame = 4;

		/// <summary>The casting claw's soul fire in <paramref name="frame"/> (world space; the art faces left).</summary>
		private Vector2 FirePoint(int frame) {
			int k = Math.Clamp(frame, 0, R.FireX.Length - 1);
			return NPC.Bottom + new Vector2(R.FireX[k] * -NPC.direction, R.FireY[k]);
		}

		/// <summary>Server: the volley, from the claw's fire at where the target is now.</summary>
		private void Fire(Player target) {
			if (target == null) {
				return;
			}
			Vector2 from = FirePoint(R.Cast + ReleaseFrame);
			Vector2 aim = (target.Center - from).SafeNormalize(new Vector2(NPC.direction, 0f));
			int damage = ExpertStats.HostileProjectile(NPC, CogDamage);
			int type = ModContent.ProjectileType<SoulFireCog>();
			for (int k = 0; k < Volley; k++) {
				Vector2 v = aim.RotatedBy((k - (Volley - 1) / 2f) * CogSpread) * CogSpeed;
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, v, type, damage, 2f, out _, Main.myPlayer);
			}
		}

		/// <summary>Server: how many of its own zombies are up or rising (a fixed scan: 200 NPCs, 1000 projectiles).</summary>
		private int OwnMinions() {
			int count = 0, grave = ModContent.ProjectileType<MechromancerGrave>();
			foreach (NPC n in Main.ActiveNPCs) {
				if (n.type == MechromancerThrall.Body && n.TryGetGlobalNPC(out MechromancerThrall thrall) && thrall.Master == NPC.whoAmI) {
					count++;
				}
			}
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == grave && (int)p.ai[0] == NPC.whoAmI && MechromancerGrave.StillToRaise(p)) {
					count++;
				}
			}
			return count;
		}

		/// <summary>Server: burns up to <see cref="MinionsPerSummon"/> graves into the ground either side of the target (the
		/// telegraph); each raises a bronze Blood Zombie when it has burnt open (<see cref="MechromancerGrave"/>).</summary>
		private void MarkGraves(Player target) {
			if (target == null) {
				return;
			}
			int room = Math.Min(MinionsPerSummon, MaxMinions - OwnMinions());
			int type = ModContent.ProjectileType<MechromancerGrave>();
			Span<int> taken = stackalloc int[MinionsPerSummon];
			int middle = (int)(target.Center.X / 16f), top = (int)(target.Bottom.Y / 16f) - GroundSearchTiles / 2, dug = 0;
			for (int k = 0; k < room; k++) {
				int side = k % 2 == 0 ? -1 : 1, spot = middle + side * (GraveOffsetTiles + k / 2 * GraveStepTiles) + Main.rand.Next(-GraveJitterTiles, GraveJitterTiles + 1);
				for (int t = 0; t < GraveTries; t++) {                 // no floor there, or another grave: farther out, then on the other side
					int tx = t < GraveTries / 2 ? spot + side * t * GraveGapTiles : 2 * middle - spot - side * (t - GraveTries / 2) * GraveGapTiles;
					bool free = true;
					for (int o = 0; o < dug && free; o++) {
						free = Math.Abs(taken[o] - tx) >= GraveGapTiles;
					}
					if (!free || !FindGround(tx, top, out int groundY)) {
						continue;
					}
					Vector2 at = new(tx * 16f + 8f, groundY * 16f + MechromancerGrave.Sunk - MechromancerGrave.Height / 2f);
					if (SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), at, Vector2.Zero, type, 0, 0f, out _, Main.myPlayer, NPC.whoAmI)) {
						taken[dug++] = tx;
					}
					break;
				}
			}
		}

		/// <summary>The first solid floor at or below (<paramref name="x"/>, <paramref name="startY"/>) with three tiles of air
		/// over it, within <see cref="GroundSearchTiles"/> (bounds-checked); <paramref name="groundY"/> is the floor's tile row.</summary>
		private static bool FindGround(int x, int startY, out int groundY) {
			groundY = 0;
			for (int y = startY; y < startY + GroundSearchTiles; y++) {
				if (!TileSafety.TryGetTile(x, y, out Tile floor, 10) || !floor.HasTile || !Main.tileSolid[floor.TileType] || floor.IsActuated) {
					continue;
				}
				bool open = true;
				for (int up = 1; up <= 3 && open; up++) {
					if (!TileSafety.TryGetTile(x, y - up, out Tile air, 10) || (air.HasTile && Main.tileSolid[air.TileType] && !air.IsActuated)) {
						open = false;
					}
				}
				if (open) {
					groundY = y;
					return true;
				}
			}
			return false;
		}

		/// <summary>Clients: the soul fire's light, the telegraphs' sounds and sparks, the volley's crack, the summon's slam, the halo's
		/// scream; and the halo's turn, faster as it casts, and the eyes'.</summary>
		private void Effects() {
			Vector2 head = NPC.Bottom + new Vector2(R.HeadX * -NPC.direction, R.HeadY);
			Lighting.AddLight(head, 0.12f, 0.42f, 0.32f);
			float turn = CurrentPhase switch {
				Phase.Hurl => MathHelper.Lerp(0.2f, 1f, Math.Min(1f, Timer / HurlLock)),
				Phase.Cast or Phase.Summon => 0.5f,
				_ => 0.2f,
			};
			haloSpin = (haloSpin + turn) % R.HaloFrames;
			eyeSpeed = MathHelper.Lerp(eyeSpeed, MathHelper.TwoPi / (CurrentPhase == Phase.Summon ? SummonEyeLapTicks : EyeLapTicks), 0.08f);
			eyeTurn = (eyeTurn + eyeSpeed) % MathHelper.TwoPi;
			if (haloBroken == HaloKindle) {
				SoundEngine.PlaySound(SoundID.Item45 with { Pitch = 0.1f, Volume = 0.6f }, NPC.Center);          // it burns itself together
			}
			if (haloBroken > 0 && haloBroken <= HaloKindle && CogpunkClientConfig.RollEffect()) {
				MechromancerHalo.RimSpark(HaloPoint(Frame), NPC.velocity, 1.5f);
			}
			switch (CurrentPhase) {
				case Phase.Cast:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.5f, Volume = 0.8f }, NPC.Center);
					}
					if (Timer == CastTelegraph) {
						SoundEngine.PlaySound(SoundID.Item20 with { Pitch = -0.2f }, NPC.Center);
					}
					if (Timer < CastTelegraph && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
						Vector2 at = FirePoint(R.Cast + 2);
						Lighting.AddLight(at, 0.15f, 0.6f, 0.45f);
						if (SafeSpawn.TryNewDust(at - new Vector2(6f), 12, 12, SoulDust, out Dust d)) {
							d.noGravity = true;
							d.velocity = Main.rand.NextVector2Circular(1.5f, 1.5f) - Vector2.UnitY;
						}
					}
					break;
				case Phase.Hurl:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.2f, Volume = 0.5f }, NPC.Center);
					}
					if (Timer == HurlLock) {
						SoundEngine.PlaySound(SoundID.Zombie53 with { Pitch = 0.35f, Volume = 0.8f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Item22 with { Pitch = 0.4f, Volume = 0.6f }, NPC.Center);
					}
					if (Timer == HurlTelegraph) {
						SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.35f }, NPC.Center);
					}
					if (Timer < HurlTelegraph) {
						Lighting.AddLight(HaloPoint(Frame), 0.18f, 0.65f, 0.5f);
						if (CogpunkClientConfig.RollEffect() && (Timer >= HurlLock || Main.rand.NextBool(2))) {
							MechromancerHalo.RimSpark(HaloPoint(Frame), NPC.velocity, Timer >= HurlLock ? 4f : 2f);
						}
					}
					break;
				case Phase.Summon:
					if (Timer == 1f) {
						SoundEngine.PlaySound(SoundID.Item44 with { Pitch = -0.6f }, NPC.Center);
						SoundEngine.PlaySound(SoundID.Zombie53 with { Pitch = -0.4f, Volume = 0.7f }, NPC.Center);
					}
					if (Timer == SummonTelegraph) {
						SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 0.6f }, NPC.Bottom);
					}
					if (Timer < SummonTelegraph && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
						&& SafeSpawn.TryNewDust(head - new Vector2(8f, 8f), 16, 12, SoulDust, out Dust f)) {
						f.noGravity = true;
						f.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), Main.rand.NextFloat(-2.6f, -1.2f));
					}
					break;
				default:
					if (CurrentPhase == Phase.Float && Main.rand.NextBool(8) && CogpunkClientConfig.RollEffect()
						&& SafeSpawn.TryNewDust(head - new Vector2(6f, 6f), 12, 8, SoulDust, out Dust w)) {
						w.noGravity = true;
						w.velocity = new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), Main.rand.NextFloat(-1.6f, -0.6f));
					}
					break;
			}
		}

		/// <summary>The frame: the float's 8-frame loop (7 ticks each). A cast draws the claw in and raises it (8 ticks each), holds it
		/// flaring to the end of the telegraph, thrusts as the volley leaves, follows through and gathers a new flame. A summon bows,
		/// lifts both hands as if by strings (9 ticks each), holds them high to the end of its telegraph and flings them wide as the
		/// dead come. A throw points at its prey with one claw and winds the halo up in the other, screams from <see cref="HurlLock"/>
		/// on, and hurls it. Visual only, from the synced state and timer.</summary>
		protected override int PickFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Cast:
					return R.Cast + (t < 16 ? t / 8 : t < CastTelegraph ? 2 + t / 5 % 2 : t < CastTelegraph + 11 ? ReleaseFrame : t < CastTelegraph + 20 ? 5 : 6);
				case Phase.Summon:
					return R.Summon + (t < 27 ? t / 9 : t < SummonTelegraph ? 3 + t / 5 % 2 : t < SummonTelegraph + 14 ? 5 : t < SummonTelegraph + 22 ? 6 : 7);
				case Phase.Hurl:
					return R.Hurl + (t < 9 ? 0 : t < HurlLock ? 1 : t < HurlTelegraph ? 2 + t / 4 % 2 : t < HurlTelegraph + 9 ? 4 : t < HurlTelegraph + 19 ? 5 : 6);
				default:
					return R.Float + (int)((Main.GameUpdateCount / 7 + (uint)NPC.whoAmI) % R.FloatFrames);
			}
		}

		/// <summary>The halo behind everything, its fire long while it casts; a broken one burning itself together fades in.</summary>
		private void DrawHalo(SpriteBatch spriteBatch, Vector2 screenPos, Color light) {
			bool dummy = NPC.IsABestiaryIconDummy;
			if (!dummy && !WearsHalo) {
				return;
			}
			int k = dummy ? R.Float : Math.Clamp(Frame, 0, R.HaloX.Length - 1);
			bool right = NPC.spriteDirection == 1;
			float scale = dummy ? NPC.scale : 1f, whole = haloBroken > 0 ? 1f - haloBroken / (float)HaloKindle : 1f;
			bool hot = CurrentPhase switch {
				Phase.Hurl => Timer >= 9f,
				Phase.Cast => Timer >= 16f && Timer < CastTelegraph + 11,
				Phase.Summon => Timer >= 18f && Timer < SummonTelegraph + 14,
				_ => false,
			};
			Vector2 anchor = DrawAnchor - screenPos + new Vector2(0f, NPC.gfxOffY);
			anchor = new Vector2(MathF.Round(anchor.X), MathF.Round(anchor.Y));
			MechromancerHalo.Draw(spriteBatch, anchor + new Vector2(R.HaloX[k] * (right ? -1 : 1), R.HaloY[k]) * scale, dummy ? (int)(Main.GameUpdateCount / 5 % R.HaloFrames) : (int)haloSpin,
				hot && !dummy, NPC.GetAlpha(light) * whole, Color.White * (NPC.Opacity * GlowStrength), right, scale);
		}

		// the floating eyes (drawing only)

		/// <summary>The halo, then the back half of the eyes' orbit, behind the robe; then the body (the base); the front half goes on top.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			DrawHalo(spriteBatch, screenPos, drawColor);
			if (!NPC.IsABestiaryIconDummy) {
				DrawEyes(spriteBatch, screenPos, drawColor, front: false);
			}
			return base.PreDraw(spriteBatch, screenPos, drawColor);
		}

		protected override void DrawExtras(SpriteBatch spriteBatch, Vector2 anchor, Color light, bool flip, float scale, bool dummy) {
			if (!dummy) {
				DrawEyes(spriteBatch, Main.screenPosition, light, front: true);
			}
		}

		/// <summary>The eyes' orbit angle now: a slow lap while floating, a whirl while summoning, eased from one to the other.</summary>
		private float OrbitAngle(int k) => eyeTurn + k * MathHelper.TwoPi / EyeCount;

		/// <summary>
		/// The floating eyes on one half of their orbit round its shoulders (an ellipse, <see cref="EyeOrbitX"/> x <see
		/// cref="EyeOrbitY"/> game px, <see cref="EyeDrop"/> under its face, so none crosses the skull): those on its far side are drawn behind the body and a step darker, the rest in
		/// front. Each bobs by whole pixels (0 or 2) on its own beat, sits on the 2 px grid, and looks at the target
		/// (the pupil frame towards it, one of nine); their irises glow, brighter while it casts and summons.
		/// </summary>
		private void DrawEyes(SpriteBatch spriteBatch, Vector2 screenPos, Color light, bool front) {
			if (eye?.IsLoaded != true || eye.Value.Height < R.EyeFrames * (R.EyeCell + 2) - 2 || NPC.Opacity <= 0f) {
				return;
			}
			int dir = NPC.spriteDirection == 1 ? 1 : -1;
			Vector2 head = DrawAnchor + new Vector2(R.HeadX * 0.5f * -dir, R.HeadY + EyeDrop);
			Player target = Target;
			float flare = CurrentPhase == Phase.Cast && Timer < CastTelegraph + 12 || CurrentPhase == Phase.Hurl ? 1f : CurrentPhase == Phase.Summon ? 0.9f : 0.55f;
			for (int k = 0; k < EyeCount; k++) {
				float a = OrbitAngle(k);
				float depth = MathF.Sin(a);
				if ((depth > 0f) != front) {
					continue;
				}
				int bob = ((int)(Main.GameUpdateCount / 14) + k) % 2 * 2;
				Vector2 world = head + new Vector2(MathF.Cos(a) * EyeOrbitX, depth * EyeOrbitY + bob);
				int frame = 0;
				if (target != null) {
					Vector2 look = target.Center - world;
					if (look.LengthSquared() > 64f) {
						int octant = (int)MathF.Round(MathF.Atan2(look.Y, look.X) / MathHelper.PiOver4);
						frame = 1 + ((octant % 8) + 8) % 8;
					}
				}
				Vector2 at = world - screenPos - new Vector2(R.EyeCell * 0.5f);
				at = new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));
				Rectangle source = new(0, frame * (R.EyeCell + 2), R.EyeCell, R.EyeCell);
				Color tint = front ? light : DepthLayers.Tint(light, DepthLayers.Far);
				spriteBatch.Draw(eye.Value, at, source, tint * NPC.Opacity);
				if (eyeGlow?.IsLoaded == true && eyeGlow.Value.Height >= source.Bottom) {
					spriteBatch.Draw(eyeGlow.Value, at, source, new Color(255, 255, 255, 0) * (flare * NPC.Opacity * (front ? 1f : 0.6f)));
				}
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 24;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? SoulDust : DustID.Copper, out _);
			}
			if (NPC.life > 0) {
				return;
			}
			for (int i = 0; i < GoreNames.Length; i++) {
				if (Mod.TryFind(GoreNames[i], out ModGore gore)) {
					Vector2 off = new(GoreAt[i].X * -NPC.direction, GoreAt[i].Y);
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.Bottom + off, off.SafeNormalize(Vector2.Zero) * 1.5f + Main.rand.NextVector2Circular(2.4f, 2.4f),
						gore.Type, out _);
				}
			}
			if (WearsHalo) {
				MechromancerHalo.Shatter(NPC.GetSource_Death(), HaloPoint(Frame), Vector2.Zero);
			}
		}
	}
}

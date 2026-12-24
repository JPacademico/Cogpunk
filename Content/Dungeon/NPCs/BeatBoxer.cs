using System;
using Cogpunk.Content.Dungeon.Items;
using Cogpunk.Content.Dungeon.Projectiles;
using Cogpunk.Content.Junkyard.Items;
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
using R = Cogpunk.Content.Dungeon.NPCs.BeatBoxerRigData;

namespace Cogpunk.Content.Dungeon.NPCs
{
	/// <summary>
	/// Beat-Boxer: a heavyweight boxing robot of the Dungeon that walks at the Angry Bones' pace (<see cref="WalkSpeed"/>, decompiled
	/// <c>NPC.AI_003_Fighters</c>: 1.5 px/tick) with its guard up and fights with spring punches: with its target in line within <see
	/// cref="PunchReach"/> (7 tiles) it plants its feet and cocks its near fist by its chin while the speaker in its chest beats three
	/// times (the telegraph, <see cref="WindupTicks"/> ticks), then fires its gloves one after the other on their springs (<see
	/// cref="SpringPunch"/>: the near one, then <see cref="SecondPunchDelay"/> ticks later the far one with its shoulder behind it;
	/// always two), each reaching for where the target stood, with a strong push. Then it recovers and walks again. While it walks it
	/// jumps when its target jumps.
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the punch cooldown, <c>ai[3]</c> the reach locked for the volley
	/// (every side reads it); the server targets, decides and fires (the punches are server projectiles that follow the boxer on every
	/// side).</para>
	/// <para>0.67.0 (user: "rework/redesign the beatboxer enemy as it is bellow average in quality and does not propper look like a
	/// boxing robot"): a new body and 29 frames (art/dungeon/make_beatboxer_art.py), the beat, and a hit area as tall as the new body;
	/// its life, damage, reach and timings are the same.</para>
	/// </summary>
	public class BeatBoxer : GridWalkerNPC
	{
		private enum Phase { Walk, Windup, Punch, Recover }

		public const int Life = 440, ContactDamage = 40, Defense = 16;    // Expert
		public const int PunchDamage = 50;                                // Expert, each
		public const int Width = 34, Height = 62;                         // up to its visor; 4 tiles of headroom
		public const float KnockbackResist = 0.3f;
		public const float WalkSpeed = 1.5f, WalkAccel = 0.07f, JumpSpeed = 7f;
		public const float PunchReach = 7f * 16f;
		public const float PunchMinReach = 3f * 16f;
		public const float PunchHeight = 3f * 16f;                        // the target within this many px up or down
		public const int WindupTicks = 24, BeatTicks = 8;                 // three beats of the speaker, then the combo
		public const int SecondPunchDelay = 12;
		public const int PunchTicks = SecondPunchDelay + SpringPunch.Lifetime;
		public const int RecoverTicks = 20;
		public const int PunchCooldown = 90;
		public const int IdleFrameTicks = 9;
		public const float SpawnWeight = 0.08f;
		public const int SpawnSearchTiles = 4;
		public const int GlovesOdds = 5;
		/// <summary>The speaker in its chest, px from the ground point between its feet, facing left.</summary>
		public const int SpeakerX = -6, SpeakerY = -40;

		/// <summary>The tick each wind-up frame ends on: the speaker is lit in the frames that start a beat.</summary>
		private static readonly byte[] WindupFrameEnds = { 5, 8, 13, 16, WindupTicks };

		private static readonly SoundStyle Kick = SoundID.DrumKick with { Volume = 0.8f, PitchVariance = 0.05f, MaxInstances = 4 };
		private static readonly SoundStyle Hat = SoundID.DrumClosedHiHat with { Volume = 0.6f, PitchVariance = 0.05f, MaxInstances = 4 };
		private static readonly SoundStyle Ratchet = SoundID.Item37 with { Pitch = -0.5f, Volume = 0.5f, MaxInstances = 3 };

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GoreNames = { "BeatBoxer_GoreHead", "BeatBoxer_GoreChest", "BeatBoxer_GoreGlove", "BeatBoxer_GoreGlove",
			"BeatBoxer_GoreBoot", "BeatBoxer_GoreBoot" };

		private Phase CurrentPhase => (Phase)State;
		private ref float Cooldown => ref NPC.ai[2];
		private ref float Reach => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int Columns => R.Columns;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.TheDungeon;

		private int Facing => NPC.direction == 0 ? -1 : NPC.direction;

		/// <summary>A point of the rig (<see cref="R"/>, given facing left) in the world.</summary>
		private Vector2 At(float x, float y) => NPC.Bottom + new Vector2(x * -Facing, y);

		/// <summary>Where a fist's spring is fixed, in world space (rig data, mirrored when it faces right): the same on every side.</summary>
		public Vector2 Shoulder(int arm) => arm == SpringPunch.NearArm ? At(R.NearShoulderX, R.NearShoulderY) : At(R.FarShoulderX, R.FarShoulderY);

		/// <summary>Clients: the brass socket that arm's spring runs out of in the frame it is drawn in (the drawing only).</summary>
		public Vector2 Socket(int arm) {
			int f = Math.Clamp(Frame, 0, R.Frames - 1);
			return arm == SpringPunch.NearArm ? At(R.NearSocketX[f], R.NearSocketY[f]) : At(R.FarSocketX[f], R.FarSocketY[f]);
		}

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
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit4;
			NPC.DeathSound = SoundID.NPCDeath14;
			NPC.value = Item.buyPrice(silver: 3);
			NPC.aiStyle = -1;
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			if (!spawnInfo.Player.ZoneDungeon || !NPC.downedBoss3 || spawnInfo.Water
				|| !TileSafety.TryGetTile(spawnInfo.SpawnTileX, spawnInfo.SpawnTileY - 1, out Tile tile) || !Main.wallDungeon[tile.WallType]) {
				return 0f;
			}
			return SpawnWeight;
		}

		/// <summary>Natural spawn (decompiled <c>NPCLoader.SpawnNPC</c>: on the ground tile picked): only where its whole body fits (a
		/// capped search), or nowhere: it is a tile taller than the room vanilla looks for.</summary>
		public override int SpawnNPC(int tileX, int tileY) {
			return SpawnSpots.TryFindClear(new Vector2(tileX * 16 + 8, tileY * 16), Width, Height, SpawnSearchTiles, out Vector2 bottom)
				&& SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), (int)bottom.X, (int)bottom.Y, Type, out NPC npc) ? npc.whoAmI : Main.maxNPCs;
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<PolishedMetal>(), 1, 2, 4));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<SpringGloves>(), GlovesOdds));
		}

		protected override void UpdateState() {
			if (Cooldown > 0f) {
				Cooldown--;
			}
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			switch (CurrentPhase) {
				case Phase.Windup:
					Run(0, 0f, WalkAccel * 3f, JumpSpeed);
					if (!Main.dedServ) {
						Beat((int)Timer - 1);
					}
					if (IsAuthority && Timer >= WindupTicks) {
						ChangeState((int)Phase.Punch);
						Fire(SpringPunch.NearArm);
					}
					break;
				case Phase.Punch:
					Run(0, 0f, WalkAccel * 3f, JumpSpeed);
					if (IsAuthority && Timer == SecondPunchDelay) {
						Fire(SpringPunch.FarArm);
					}
					if (IsAuthority && Timer >= PunchTicks) {
						Cooldown = PunchCooldown;
						ChangeState((int)Phase.Recover);
					}
					break;
				case Phase.Recover:
					Run(0, 0f, WalkAccel * 3f, JumpSpeed);
					if (IsAuthority && Timer >= RecoverTicks) {
						ChangeState((int)Phase.Walk);
					}
					break;
				default:
					Run(target != null ? dir : 0, WalkSpeed, WalkAccel, JumpSpeed);
					MirrorJump(target);
					FaceMotion(dir);
					float adx = Math.Abs(dx);
					if (IsAuthority && target != null && Grounded && Cooldown <= 0f && adx <= PunchReach + Width * 0.5f
						&& Math.Abs(target.Center.Y - Shoulder(SpringPunch.NearArm).Y) < PunchHeight
						&& Collision.CanHitLine(NPC.Top, 1, 1, target.position, target.width, target.height)) {
						NPC.direction = NPC.spriteDirection = dir;
						Reach = MathHelper.Clamp(adx - Width * 0.25f, PunchMinReach, PunchReach);
						ChangeState((int)Phase.Windup);
					}
					break;
			}
		}

		/// <summary>Server: one spring punch along the facing, as far as the locked <see cref="Reach"/>.</summary>
		private void Fire(int arm) {
			int dir = NPC.direction == 0 ? -1 : NPC.direction;
			int damage = ExpertStats.HostileProjectile(NPC, PunchDamage);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), Shoulder(arm), new Vector2(dir, 0f), ModContent.ProjectileType<SpringPunch>(),
				damage, 0f, out _, Main.myPlayer, NPC.whoAmI, arm, Math.Max(PunchMinReach, Reach));
		}

		/// <summary>Clients: boom, tss, boom: a drum, a ring out of the speaker and a puff out of the pipes on every beat of the
		/// wind-up.</summary>
		private void Beat(int tick) {
			if (tick < 0 || tick >= WindupTicks || tick % BeatTicks != 0) {
				return;
			}
			int beat = tick / BeatTicks;
			if (beat == 0) {
				SoundEngine.PlaySound(Ratchet, NPC.Center);            // the springs cocked
			}
			SoundEngine.PlaySound(beat == 1 ? Hat : Kick, NPC.Center);
			FrameBurst.TryPlay<BeatRing>(At(SpeakerX, SpeakerY), NPC);
			int f = Math.Clamp(Frame, 0, R.Frames - 1);
			for (int k = 0; k < 2; k++) {
				if (SafeSpawn.TryNewDust(At(R.PipeX[f], R.PipeY[f]) - new Vector2(4f, 6f), 8, 4, DustID.Smoke, out Dust d, 0f, -1.5f, 90, default, 1.1f)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(-2.2f, -1.2f));
				}
			}
		}

		protected override int PickFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Windup:
					int k = 0;
					while (k < WindupFrameEnds.Length - 1 && t > WindupFrameEnds[k]) {
						k++;
					}
					return R.Windup + Math.Min(k, R.WindupFrames - 1);
				case Phase.Punch:
					if (t < SecondPunchDelay) {
						return R.PunchNear + (t < 3 ? 0 : t < 7 ? 1 : 2);
					}
					return R.PunchFar + (t < SecondPunchDelay + 2 ? 0 : t < SpringPunch.Lifetime ? 1 : 2);   // 2: the near glove is home
				case Phase.Recover:
					return R.Recover + Math.Clamp(t * R.RecoverFrames / RecoverTicks, 0, R.RecoverFrames - 1);
			}
			if (!Grounded) {
				return R.Air + (NPC.velocity.Y < -2f ? 0 : NPC.velocity.Y < 2f ? 1 : 2);
			}
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				if (NPC.frameCounter >= R.WalkCycle) {
					NPC.frameCounter -= R.WalkCycle;
				}
				return R.Walk + (int)(NPC.frameCounter * R.WalkFrames / R.WalkCycle) % R.WalkFrames;
			}
			return R.Idle + t / IdleFrameTicks % R.IdleFrames;
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 14;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.GoldCoin : DustID.Iron, out _);
			}
			if (NPC.life <= 0) {
				foreach (string name in GoreNames) {
					if (Mod.TryFind(name, out ModGore gore)) {
						SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
							NPC.velocity * 0.5f + Main.rand.NextVector2Circular(3f, 3f), gore.Type, out _);
					}
				}
			}
		}
	}

	/// <summary>The ring a beat of the <see cref="BeatBoxer"/>'s speaker sends out.</summary>
	public sealed class BeatRing : FrameBurst
	{
		protected override int Cell => 56;
		protected override int Frames => 5;
		protected override int TicksPerFrame => 3;
		protected override Vector3 Light => new(0.5f, 0.3f, 0.1f);
	}
}
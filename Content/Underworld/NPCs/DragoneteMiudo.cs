using System;
using Cogpunk.Content.Underworld.Projectiles;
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
using Terraria.Localization;
using Terraria.ModLoader;
using R = Cogpunk.Content.Underworld.NPCs.DragoneteMiudoRigData;

namespace Cogpunk.Content.Underworld.NPCs
{
	/// <summary>
	/// Dragonete Miúdo, a baby dragon of the Underworld (redrawn and reworked in 0.73.0, user: "rework/redesign the "dragonete
	/// miudo" enemy as it is bellow average quality"). It keeps its distance, hovering <see cref="HoverDistance"/> to one side of
	/// its target and <see cref="HoverHeight"/> above; every <see cref="SpitCooldown"/> ticks, with the target in sight within <see
	/// cref="SpitRange"/>, it inhales (the telegraph, <see cref="InhaleTicks"/> ticks: it leans back and the fire climbs from its
	/// belly to its throat) and spits a volley: <see cref="Volley"/> fire bolts (<see cref="DragoneteFireBolt"/>), <see
	/// cref="VolleyGap"/> ticks apart, each at where the target stands then. If every one of them misses, it rears up with a cry,
	/// climbing (<see cref="RearTicks"/>, the second telegraph), and swoops at the target with its jaws open, steering after it
	/// (<see cref="SwoopSpeed"/>, <see cref="SwoopSteer"/>, up to <see cref="SwoopMaxTicks"/>); reaching the target it snaps its jaws
	/// (the bite: x<see cref="BiteMultiplier"/> contact) and flies back up and away (<see cref="RetreatTicks"/>) to spit again. A
	/// swoop that goes past its target rears for one more (<see cref="Swoops"/> in all).
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the side it hovers on, <c>ai[3]</c> the swoops made since its last
	/// volley; the server targets, spits and decides every change, and learns how each bolt ended from the bolt (<see
	/// cref="BoltSpent"/>: the bolt's hit hook runs only on the hit player's client, decompiled <c>PlayerLoader.OnHurt</c>, so the
	/// bolt judges a hit on the server by its own overlap); every side flies from the synced state.</para>
	/// </summary>
	public class DragoneteMiudo : GridWalkerNPC
	{
		private enum Phase { Hover, Inhale, Spit, Rear, Swoop, Bite, Retreat }

		public const int Life = 200, ContactDamage = 60, Defense = 12;      // Expert
		public const float BiteMultiplier = 1.4f;                            // 84 in Expert
		public const int BoltDamage = 56;                                     // Expert, ExpertStats.HostileProjectile
		public const int Width = 46, Height = 52;
		public const float KnockbackResist = 0.6f;
		public const float HoverDistance = 15f * 16f, HoverHeight = 5f * 16f;
		public const float HoverSpeed = 3.6f, HoverAccel = 0.1f;
		public const int SpitCooldown = 110;
		public const float SpitRange = 34f * 16f;
		public const int InhaleTicks = 36;                                    // the telegraph
		public const int Volley = 3, VolleyGap = 11;                         // bolts a breath, ticks between two
		public const int SpitTicks = Volley * VolleyGap + 9;
		public const float BoltSpeed = 7.5f;
		public const int RearTicks = 32;                                      // the bite's telegraph
		public const float RearClimb = 3f;
		public const int Swoops = 2;                                          // tries at a bite after a volley that missed
		public const int SwoopMaxTicks = 55;
		public const float SwoopSpeed = 9f, SwoopSteer = 0.08f;
		public const int BiteTicks = 15;
		public const int RetreatTicks = 45;
		public const float RetreatSpeed = 5f;
		public const int FlapTicks = 4;
		public const float SpawnWeight = 0.12f;
		public const int SoulOdds = 5;
		/// <summary>The sprite's mass (head and body) sits this far ahead of its origin, game px: the hitbox is centred on it.</summary>
		public const float AnchorShift = 10f;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GoreNames = { "DragoneteMiudo_GoreHead", "DragoneteMiudo_GoreWing", "DragoneteMiudo_GoreTail", "DragoneteMiudo_GoreLeg" };
		private static readonly SoundStyle Flap = SoundID.Item32 with { Pitch = 0.2f, Volume = 0.35f, MaxInstances = 3 };
		private static readonly SoundStyle Breath = SoundID.DD2_DrakinBreathIn with { Pitch = 0.5f, Volume = 0.6f, MaxInstances = 3 };
		private static readonly SoundStyle Shot = SoundID.DD2_DrakinShot with { Pitch = 0.45f, Volume = 0.7f, MaxInstances = 3 };
		private static readonly SoundStyle Screech = SoundID.DD2_WyvernScream with { Pitch = 0.8f, Volume = 0.5f, MaxInstances = 3 };
		private static readonly SoundStyle Snap = SoundID.Item1 with { Pitch = -0.3f, Volume = 0.8f, MaxInstances = 3 };

		private int inFlight;                                                 // server: its bolts still flying
		private bool volleyOut, landed;                                       // server: a volley to hear back from; one of its bolts hit

		private Phase CurrentPhase => (Phase)State;
		private ref float Side => ref NPC.ai[2];
		private ref float Tries => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int Columns => R.Columns;
		protected override int FrameCount => R.Frames;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.TheUnderworld;
		protected override float GlowStrength => CurrentPhase == Phase.Inhale || CurrentPhase == Phase.Spit ? 1f : 0.8f;

		private int Face => NPC.spriteDirection == 0 ? -1 : NPC.spriteDirection;

		/// <summary>The origin drawn behind the hitbox's centre (the head leads), its feet on the hitbox's bottom (the origin lies
		/// under them, under the wings' lowest beat).</summary>
		protected override Vector2 DrawAnchor => NPC.Bottom + new Vector2(-AnchorShift * Face, R.FeetY + 2f);

		private bool Biting => CurrentPhase == Phase.Swoop || CurrentPhase == Phase.Bite;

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
			CogpunkSets.Beast[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.OnFire] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.OnFire3] = true;
		}

		public override void SetDefaults() {
			Cogpunk.Content.Banners.EnemyBanners.SetBanner(this);
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(Life, ContactDamage, Defense);
			NPC.knockBackResist = KnockbackResist;
			NPC.noGravity = true;
			NPC.lavaImmune = true;
			NPC.HitSound = SoundID.DD2_DrakinHurt with { Pitch = 0.4f };
			NPC.DeathSound = SoundID.DD2_DrakinDeath with { Pitch = 0.4f };
			NPC.value = 300f;                                                 // the Demon's
			NPC.aiStyle = -1;
		}

		/// <summary>Only in the left half of the Underworld (0.99.0, user, 2026-12-30: "should only spawn from the left side of hell for lore purposes"): the other end is the cult's.</summary>
		public static bool Home(int tileX) => tileX * 2 < Main.maxTilesX;

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			Player p = spawnInfo.Player;
			return p.ZoneUnderworldHeight && Home(spawnInfo.SpawnTileX) && !spawnInfo.PlayerInTown && !spawnInfo.Invasion ? SpawnWeight : 0f;
		}

		/// <summary>A Soul of Light in Hardmode (user, 2026-12-30: "it should have a chance to drop soul of light on hardmode"), as often as vanilla's come from the enemies of the Underground Hallow (decompiled
		/// <c>ItemDropDatabase.RegisterGlobalRules</c>: 1 in 5).</summary>
		public override void ModifyNPCLoot(NPCLoot npcLoot) => npcLoot.Add(ItemDropRule.ByCondition(new InHardmode(), ItemID.SoulofLight, SoulOdds));

		private sealed class InHardmode : IItemDropRuleCondition
		{
			private static LocalizedText text;

			public bool CanDrop(DropAttemptInfo info) => Main.hardMode && !info.IsInSimulation;

			public bool CanShowItemDropInUI() => true;

			public string GetConditionDescription() => (text ??= Language.GetOrRegister("Mods.Cogpunk.DropConditions.Hardmode")).Value;
		}

		/// <summary>Server: one of its bolts is gone, having <paramref name="hit"/> someone or not (<see cref="DragoneteFireBolt"/>).</summary>
		public void BoltSpent(bool hit) {
			if (inFlight > 0) {
				inFlight--;
				landed |= hit;
			}
		}

		protected override void UpdateState() {
			Retarget();
			Player target = Target;
			NPC.damage = Biting ? (int)(NPC.defDamage * BiteMultiplier) : NPC.defDamage;
			if (target == null) {
				NPC.velocity.Y = Math.Max(NPC.velocity.Y - 0.1f, -HoverSpeed);   // nothing to hunt: it climbs away
				NPC.EncourageDespawn(10);
				FaceMotion(NPC.direction == 0 ? -1 : NPC.direction);
				return;
			}
			int toTarget = target.Center.X >= NPC.Center.X ? 1 : -1;
			switch (CurrentPhase) {
				case Phase.Inhale:
					NPC.velocity *= 0.9f;
					NPC.direction = NPC.spriteDirection = toTarget;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(Breath, NPC.Center);
					}
					if (!Main.dedServ && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
						Vector2 mouth = Mouth(Frame), from = mouth + Main.rand.NextVector2CircularEdge(26f, 26f);   // sparks drawn in with the air
						if (SafeSpawn.TryNewDust(from, 1, 1, DustID.Torch, out Dust spark)) {
							spark.noGravity = true;
							spark.velocity = (mouth - from) * 0.09f;
						}
					}
					if (IsAuthority && Timer >= InhaleTicks) {
						volleyOut = true;
						landed = false;
						inFlight = 0;
						Tries = 0f;
						ChangeState((int)Phase.Spit);
					}
					break;
				case Phase.Spit:
					NPC.velocity *= 0.92f;
					NPC.direction = NPC.spriteDirection = toTarget;
					if (Timer < Volley * VolleyGap && (int)Timer % VolleyGap == 1) {
						NPC.velocity.X -= toTarget * 1.8f;                      // each one kicks it back
						if (IsAuthority) {
							SpitBolt(target);
						}
						if (!Main.dedServ) {
							SoundEngine.PlaySound(Shot, NPC.Center);
							for (int k = 0; k < 5 && CogpunkClientConfig.RollEffect(); k++) {
								if (SafeSpawn.TryNewDust(Mouth(R.Spit) - new Vector2(4f), 8, 8, DustID.Torch, out Dust puff)) {
									puff.noGravity = true;
									puff.velocity = new Vector2(toTarget * Main.rand.NextFloat(1f, 4f), Main.rand.NextFloat(-1.2f, 1.2f));
									puff.scale = 1.3f;
								}
							}
						}
					}
					if (IsAuthority && Timer >= SpitTicks) {
						ChangeState((int)Phase.Hover);
					}
					break;
				case Phase.Rear:
					NPC.velocity = Vector2.Lerp(NPC.velocity, new Vector2(-toTarget * 1.5f, -RearClimb), 0.1f);   // rears up and back
					NPC.direction = NPC.spriteDirection = toTarget;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(Screech, NPC.Center);
					}
					if (IsAuthority && Timer >= RearTicks) {
						ChangeState((int)Phase.Swoop);
					}
					break;
				case Phase.Swoop:
					DoSwoop(target);
					break;
				case Phase.Bite:
					NPC.velocity *= 0.9f;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(Snap, NPC.Center);
					}
					if (IsAuthority && Timer >= BiteTicks) {
						ChangeState((int)Phase.Retreat);
					}
					break;
				case Phase.Retreat:
					NPC.velocity = Vector2.Lerp(NPC.velocity, new Vector2(-toTarget * RetreatSpeed * 0.6f, -RetreatSpeed), 0.08f);
					FaceMotion(toTarget);
					FlapEffects();
					if (IsAuthority && Timer >= RetreatTicks) {
						ChangeState((int)Phase.Hover);
					}
					break;
				default:
					DoHover(target, toTarget);
					break;
			}
		}

		/// <summary>Holds a spot to one side of the target and above it; the server spits when the cooldown is over and the
		/// target is in sight, or rears for a swoop once its whole volley missed.</summary>
		private void DoHover(Player target, int toTarget) {
			if (IsAuthority && Side == 0f) {
				Side = NPC.Center.X >= target.Center.X ? 1f : -1f;
				NPC.netUpdate = true;
			}
			float side = Side >= 0f ? 1f : -1f;
			Vector2 goal = target.Center + new Vector2(side * HoverDistance, -HoverHeight + MathF.Sin(Timer * 0.06f) * 10f);
			if (NPC.collideX || NPC.collideY) {
				goal.Y -= 64f;                                                 // up and over what blocks it
			}
			Vector2 want = (goal - NPC.Center).SafeNormalize(Vector2.Zero) * Math.Min(HoverSpeed, Vector2.Distance(goal, NPC.Center) * 0.1f);
			NPC.velocity = Vector2.Lerp(NPC.velocity, want, HoverAccel);
			NPC.direction = NPC.spriteDirection = toTarget;
			FlapEffects();
			if (!IsAuthority) {
				return;
			}
			if (volleyOut && inFlight <= 0) {
				volleyOut = false;
				if (!landed) {
					ChangeState((int)Phase.Rear);
					return;
				}
			}
			if (Timer >= SpitCooldown && Vector2.DistanceSquared(target.Center, NPC.Center) < SpitRange * SpitRange
				&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height)) {
				Side = NPC.Center.X >= target.Center.X ? 1f : -1f;            // it keeps the side it is on
				ChangeState((int)Phase.Inhale);
			}
		}

		/// <summary>Jaws open, after the target, turning gently (a sidestep beats it); reaching the target it bites, passing it,
		/// hitting a wall or running out of time it rears for another try, and after the last it gives up (server).</summary>
		private void DoSwoop(Player target) {
			Vector2 want = (target.Center - NPC.Center).SafeNormalize(new Vector2(NPC.direction, 0f)) * SwoopSpeed;
			NPC.velocity = Vector2.Lerp(NPC.velocity, want, SwoopSteer);
			NPC.direction = NPC.spriteDirection = NPC.velocity.X >= 0f ? 1 : -1;
			if (!Main.dedServ && Timer % 2f == 0f && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.Torch, out Dust ember, -NPC.velocity.X * 0.2f, -NPC.velocity.Y * 0.2f)) {
				ember.noGravity = true;
				ember.scale = Main.rand.NextFloat(1f, 1.6f);
			}
			if (!IsAuthority) {
				return;
			}
			Rectangle jaws = NPC.Hitbox;
			jaws.Inflate(6, 6);
			if (jaws.Intersects(target.Hitbox)) {
				ChangeState((int)Phase.Bite);
				return;
			}
			bool passed = Timer > 10f && Vector2.Dot(target.Center - NPC.Center, NPC.velocity) < 0f;
			if (Timer >= SwoopMaxTicks || passed || (Timer > 6f && (NPC.collideX || NPC.collideY))) {
				ChangeState((int)(++Tries < Swoops ? Phase.Rear : Phase.Retreat));
			}
		}

		/// <summary>The mouth in the world in a <paramref name="frame"/> (the rig's point, mirrored for the way it faces).</summary>
		private Vector2 Mouth(int frame) {
			int k = Math.Clamp(frame, 0, R.Frames - 1);
			return DrawAnchor + new Vector2(-R.MouthX[k] * Face, R.MouthY[k]);
		}

		/// <summary>Server: one bolt from the mouth at where the target stands (how it ended comes back through
		/// <see cref="BoltSpent"/>).</summary>
		private void SpitBolt(Player target) {
			Vector2 from = Mouth(R.Spit);
			if (!Collision.CanHitLine(NPC.Center, 1, 1, from, 1, 1)) {
				from = NPC.Center;
			}
			Vector2 velocity = (target.Center - from).SafeNormalize(new Vector2(NPC.direction, 0f)) * BoltSpeed;
			if (SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, velocity, ModContent.ProjectileType<DragoneteFireBolt>(),
				ExpertStats.HostileProjectile(NPC, BoltDamage), 0f, out _, -1, NPC.whoAmI)) {
				inFlight++;
			}
		}

		private void FlapEffects() {
			if (!Main.dedServ && (int)Timer % (FlapTicks * R.FlyFrames) == 1) {
				SoundEngine.PlaySound(Flap, NPC.Center);
			}
		}

		protected override int PickFrame() {
			switch (CurrentPhase) {
				case Phase.Inhale:
					return R.Inhale + Math.Min(R.InhaleFrames - 1, (int)(Timer * R.InhaleFrames / InhaleTicks));
				case Phase.Spit:
					return R.Spit + (Timer >= Volley * VolleyGap ? 2 : (int)Timer % VolleyGap <= VolleyGap / 2 ? 0 : 1);
				case Phase.Swoop:
					return R.Swoop + (int)(Timer / 4f) % R.SwoopFrames;
				case Phase.Rear:
					return R.Rear + (Timer < 7f ? 0 : 1 + (int)(Timer / 7f) % 2);
				case Phase.Bite:
					return R.Bite + Math.Min(R.BiteFrames - 1, (int)(Timer / (BiteTicks / 3f)));
				case Phase.Retreat:
					return R.Fly + (int)(Timer / (FlapTicks - 1)) % R.FlyFrames;   // a faster beat as it climbs away
			}
			return R.Fly + (int)((Timer + NPC.whoAmI * 2) / FlapTicks) % R.FlyFrames;
		}

		/// <summary>The dive leaves its glow behind: the hot edges of its wings, drawn again where it was.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (CurrentPhase == Phase.Swoop && !NPC.IsABestiaryIconDummy && glow?.IsLoaded == true) {
				for (int k = 3; k > 0; k--) {
					Vector2 at = DrawAnchor - NPC.velocity * 2.5f * k - screenPos;
					DepthLayers.DrawCell(spriteBatch, glow.Value, Frame, R.Columns, R.CellWidth, R.CellHeight, CellPadding, R.OriginX, R.OriginY,
						new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), 0, new Color(255, 170, 90, 0) * (0.5f - 0.13f * k), Face == 1);
				}
			}
			return base.PreDraw(spriteBatch, screenPos, drawColor);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 14;
			for (int i = 0; i < count; i++) {
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, i % 3 == 0 ? DustID.Torch : DustID.Blood, out _);
			}
			if (NPC.life <= 0) {
				foreach (string name in GoreNames) {
					if (Mod.TryFind(name, out ModGore gore)) {
						SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
							NPC.velocity * 0.5f + Main.rand.NextVector2Circular(2f, 2f), gore.Type, out _);
					}
				}
			}
		}
	}
}

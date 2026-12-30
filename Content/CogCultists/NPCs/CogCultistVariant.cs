using System;
using Cogpunk.Content.Banners;
using Cogpunk.Content.Bosses.Horacio.Items;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent.Bestiary;
using Terraria.GameContent.ItemDropRules;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.CogCultists.NPCs.CogCultistRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// The Cog Cultists that roam Hardmode (0.50.0, user: "make so they start to spawn on hardmode on surface and
	/// underground and allways spawn in 2. they should have 3 variants a mage that casts spirit cogs a archer that shoots
	/// arrows and a melee that is a bit faster and deals contact damage (small dagger)"): the <see cref="CogCultistMage"/>,
	/// the <see cref="CogCultistArcher"/> and the <see cref="CogCultistAssassin"/>. They wear the Cog Cultist's body and
	/// animations (<see cref="CogCultist"/>, drawn by art/cogcultists/make_cog_cultist_art.py); that prototype no longer
	/// spawns on its own (<see cref="CogCultistSpawnRules"/>).
	/// <para>A pair arrives together (<see cref="SpawnNPC"/>: every natural spawn brings a partner of another variant
	/// beside it) and worships round one floating ritual cog (the prototype's) until a player comes into sight within
	/// <see cref="NoticeRangeX"/> x <see cref="NoticeRangeY"/>, hurts it, or a cultist near it has started fighting. Then
	/// each fights its own way (<see cref="Fight"/> and its attack states) and goes back to worship after <see
	/// cref="CalmDownTicks"/> with no player in reach.</para>
	/// <para>Sync: <c>ai[0]</c> state and <c>ai[1]</c> timer (<see cref="StateMachineNPC"/>), <c>ai[2]</c> the attack
	/// cooldown (counted down on every side, set by the server when an attack ends), <c>ai[3]</c> the variant's own (the
	/// Assassin's lunge direction). The server targets, notices, decides and fires; every side moves from the synced
	/// state. <c>localAI[0]</c>: the server's count of ticks with no target in reach.</para>
	/// </summary>
	public abstract class CogCultistVariant : GridWalkerNPC
	{
		protected const int WorshipState = 0, FightState = 1;

		public const int Width = 20, Height = 42;                           // the prototype's hitbox
		public const float WalkSpeed = 1.35f, WalkAccel = 0.08f, JumpSpeed = 7.2f;
		public const float NoticeRangeX = 24f * 16f, NoticeRangeY = 14f * 16f;
		public const float AlarmRange = 30f * 16f;                          // a fighting cultist within this wakes the others
		public const float LoseRange = 50f * 16f;
		public const int NoticeInterval = 10;
		public const int CalmDownTicks = 300;
		public const int ResidueOdds = 3, ResidueMin = 1, ResidueMax = 2;   // user: "a chance to drop 1-2 enchanting residue"
		public const int Value = 1000;                                       // the prototype's (the Cultist Archer's 10 silver)

		// The partner's spot: a floor 2-6 tiles to either side, within 3 rows of the first spawn, with room for its height.
		public const int PartnerMinOffset = 2, PartnerMaxOffset = 6, PartnerRows = 3, PartnerHeadroom = 3;

		private static Asset<Texture2D> ritualCog;

		// Client-only: the worship cog's fade and place (the prototype's visual, shared by a worshipping pair).
		private float cogFade;
		private Vector2 cogWorldPos;

		protected ref float Cooldown => ref NPC.ai[2];

		// The sheet's base frames (the body's order: the variants' sheets copy it).
		protected abstract int IdleStart { get; }
		protected abstract int IdleCount { get; }
		protected abstract int WorshipStart { get; }
		protected abstract int WorshipCount { get; }
		protected abstract int WalkStart { get; }
		protected abstract int WalkCount { get; }
		protected abstract int AirStart { get; }
		protected abstract int WalkStep { get; }

		/// <summary>Expert life, contact damage, defense.</summary>
		protected abstract int ExpertLife { get; }
		protected abstract int ExpertContact { get; }
		protected abstract int ExpertDefense { get; }
		protected abstract float KnockbackResist { get; }

		protected override IBestiaryInfoElement BestiaryBiome => BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Surface;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();                                        // frame count, bestiary walk, the variant's sheets
			if (!Main.dedServ) {
				ritualCog ??= DepthLayers.RequestOptional("Cogpunk/Content/CogCultists/NPCs/CogCultist_RitualCog");
			}
			CogpunkSets.CogCultist[Type] = true;                             // a person, no machine since 0.85.0 (user: "Cog cultists should not be considered mechs"): poison works on one
			NPCID.Sets.NeedsExpertScaling[Type] = true;                      // the Mage and the Archer touch for 0: life still scales
		}

		public override void Unload() {
			ritualCog = null;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			SetExpertStats(ExpertLife, ExpertContact, ExpertDefense);
			NPC.knockBackResist = KnockbackResist;
			NPC.HitSound = SoundID.NPCHit1;                                  // vanilla's cultists' (decompiled NPC.SetDefaults, type 438); a machine's until 0.85.0
			NPC.DeathSound = SoundID.NPCDeath1;
			NPC.value = Value;
			NPC.lavaImmune = true;                                           // as the prototype and vanilla's Moon Cultists
			NPC.aiStyle = -1;
			// One banner for the whole cult: the Cog Cultist's (kills of every variant count towards it, its buff covers them all).
			int banner = EnemyBanners.ItemFor(nameof(CogCultist));
			if (banner > 0) {
				Banner = ModContent.NPCType<CogCultist>();
				BannerItem = banner;
			}
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Surface,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Underground,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Biomes.Caverns,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => CogCultistSpawnRules.SpawnWeight(spawnInfo);

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<EnchantingResidue>(), ResidueOdds, ResidueMin, ResidueMax));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<CultistFlyer>(), CultistFlyer.DropDenominator));
			npcLoot.Add(ItemDropRule.Common(ModContent.ItemType<Scrap.Items.RustedCog>(), 1, 1, 3));            // the machines' (MechanicalEnemyLoot), kept: what they pray with
		}

		// ------------------------------------------------------------------------------------------------------------
		// Spawning in pairs
		// ------------------------------------------------------------------------------------------------------------

		/// <summary>
		/// Server, natural spawns only (vanilla calls this instead of its own <c>NPC.NewNPC</c>; <see cref="Main.maxNPCs"/>
		/// reads as "nothing spawned", decompiled <c>NPC.SpawnNPC</c>): this cultist on the chosen floor, and a partner of
		/// one of the other two variants on a floor beside it (or on the same spot if there's none). Statues, commands and
		/// other mods' spawns never come here, so the pair can't chain.
		/// </summary>
		public override int SpawnNPC(int tileX, int tileY) {
			if (!SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), tileX * 16 + 8, tileY * 16, Type, out NPC first)) {
				return Main.maxNPCs;
			}
			FindPartnerSpot(tileX, tileY, out int x, out int ground);
			SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), x * 16 + 8, ground * 16, PartnerType(), out _);
			return first.whoAmI;
		}

		/// <summary>One of the other two variants, at random.</summary>
		private int PartnerType() {
			int mage = ModContent.NPCType<CogCultistMage>(), archer = ModContent.NPCType<CogCultistArcher>(),
				assassin = ModContent.NPCType<CogCultistAssassin>();
			bool first = Main.rand.NextBool();
			if (Type == mage) {
				return first ? archer : assassin;
			}
			if (Type == archer) {
				return first ? mage : assassin;
			}
			return first ? mage : archer;
		}

		/// <summary>The nearest floor 2-6 tiles to either side (a random side first) within 3 rows, with 3 clear tiles above
		/// it and no liquid; false (and the first spawn's own tile) when there's none. Bounded: at most 2 x 5 x 7 tiles.</summary>
		private static bool FindPartnerSpot(int tileX, int tileY, out int x, out int ground) {
			int first = Main.rand.NextBool() ? 1 : -1;
			for (int k = PartnerMinOffset; k <= PartnerMaxOffset; k++) {
				for (int side = 0; side < 2; side++) {
					int cx = tileX + (side == 0 ? first : -first) * k;
					for (int dy = 0; dy <= PartnerRows * 2; dy++) {
						int gy = tileY + (dy % 2 == 0 ? dy / 2 : -(dy / 2 + 1));   // 0, -1, +1, -2, +2 ...
						if (Standable(cx, gy)) {
							x = cx;
							ground = gy;
							return true;
						}
					}
				}
			}
			x = tileX;
			ground = tileY;
			return false;
		}

		private static bool Standable(int x, int ground) {
			if (!TileSafety.TryGetTile(x, ground, out Tile floor, TileSafety.EditMargin) || !floor.HasTile || floor.IsActuated
				|| !(Main.tileSolid[floor.TileType] || Main.tileSolidTop[floor.TileType])) {
				return false;
			}
			for (int y = ground - PartnerHeadroom; y < ground; y++) {
				if (!TileSafety.TryGetTile(x, y, out Tile air, TileSafety.EditMargin) || air.LiquidAmount > 0
					|| (air.HasTile && !air.IsActuated && Main.tileSolid[air.TileType] && !Main.tileSolidTop[air.TileType])) {
					return false;
				}
			}
			return true;
		}

		// ------------------------------------------------------------------------------------------------------------
		// Behaviour
		// ------------------------------------------------------------------------------------------------------------

		protected sealed override void UpdateState() {
			Retarget();
			if (Cooldown > 0f) {
				Cooldown--;
			}
			bool worshipping = State == WorshipState;
			if (worshipping) {
				Worship();
			}
			else if (State == FightState) {
				Player target = Target;
				TrackTarget(target);
				Fight(target);
			}
			else {
				Attack(State, Target);
			}
			UpdateRitualCog(worshipping);
		}

		/// <summary>The fighting walk between attacks: move, and (server) start an attack through <see
		/// cref="StateMachineNPC.ChangeState"/> when one is ready. <paramref name="target"/> may be null.</summary>
		protected abstract void Fight(Player target);

		/// <summary>The variant's own attack states (from 2).</summary>
		protected abstract void Attack(int state, Player target);

		/// <summary>Server: ends an attack, back to fighting after <paramref name="cooldown"/> ticks.</summary>
		protected void EndAttack(int cooldown) {
			if (!IsAuthority) {
				return;
			}
			Cooldown = Math.Max(0, cooldown);
			ChangeState(FightState);
		}

		/// <summary>Bows to the ritual cog (the prototype's loop) and, on the server, notices.</summary>
		private void Worship() {
			Run(0, 0f, WalkAccel * 3f, JumpSpeed);
			if (IsAuthority && (NPC.justHit || NPC.life < NPC.lifeMax
				|| (Timer % NoticeInterval == 0f && (Sees(Target) || AlarmNear())))) {
				NPC.localAI[0] = 0f;
				ChangeState(FightState);
			}
		}

		/// <summary>Server: a living target within the notice range, in sight.</summary>
		private bool Sees(Player target) {
			if (target == null) {
				return false;
			}
			Vector2 d = target.Center - NPC.Center;
			return Math.Abs(d.X) <= NoticeRangeX && Math.Abs(d.Y) <= NoticeRangeY
				&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height / 2, target.position, target.width, target.height);
		}

		/// <summary>Server: another cultist within <see cref="AlarmRange"/> is fighting (or attacking).</summary>
		private bool AlarmNear() {
			float r2 = AlarmRange * AlarmRange;
			foreach (NPC other in Main.ActiveNPCs) {
				if (other.whoAmI != NPC.whoAmI && other.ModNPC is CogCultistVariant && (int)other.ai[0] != WorshipState
					&& Vector2.DistanceSquared(other.Center, NPC.Center) < r2) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Server: back to worship after <see cref="CalmDownTicks"/> on the ground with no target in reach.</summary>
		private void TrackTarget(Player target) {
			if (!IsAuthority) {
				return;
			}
			bool inReach = target != null && Vector2.DistanceSquared(target.Center, NPC.Center) < LoseRange * LoseRange;
			NPC.localAI[0] = inReach || NPC.justHit ? 0f : NPC.localAI[0] + 1f;
			if (NPC.localAI[0] >= CalmDownTicks && Grounded) {
				NPC.localAI[0] = 0f;
				ChangeState(WorshipState);
			}
		}

		/// <summary>Walks so the target stays between <paramref name="near"/> and <paramref name="far"/> px away (sideways),
		/// jumping with it; faces the way it walks, or the target when it stands.</summary>
		protected void KeepBand(Player target, float near, float far, float speed, float accel) {
			if (target == null) {
				Run(0, 0f, accel, JumpSpeed);
				return;
			}
			float dx = target.Center.X - NPC.Center.X;
			int dir = dx >= 0f ? 1 : -1;
			float adx = Math.Abs(dx);
			int move = adx > far ? dir : (adx < near ? -dir : 0);
			Run(move, speed, accel, JumpSpeed);
			MirrorJump(target, JumpSpeed);
			FaceMotion(dir);
		}

		/// <summary>Turns to face the target (or keeps its facing).</summary>
		protected void Face(Player target) {
			if (target != null) {
				NPC.direction = NPC.spriteDirection = target.Center.X >= NPC.Center.X ? 1 : -1;
			}
		}

		/// <summary>Server: the target is within <paramref name="range"/> and in sight from <paramref name="from"/>.</summary>
		protected static bool InSight(Player target, Vector2 from, float range) {
			return target != null && Vector2.DistanceSquared(target.Center, from) < range * range
				&& Collision.CanHitLine(from - new Vector2(1f), 2, 2, target.position, target.width, target.height);
		}

		// ------------------------------------------------------------------------------------------------------------
		// Frames and drawing
		// ------------------------------------------------------------------------------------------------------------

		/// <summary>The body's own frames: air, worship, walk (by distance) and idle (by time).</summary>
		protected int BaseFrame() {
			if (!Grounded) {
				return NPC.velocity.Y < 0f ? AirStart : AirStart + 1;
			}
			if (State == WorshipState) {
				return WorshipStart + Math.Max(0, (int)(Timer / CogCultist.WorshipFrameTicks)) % WorshipCount;
			}
			if (Math.Abs(NPC.velocity.X) > 0.15f) {
				float stride = WalkStep * WalkCount;
				NPC.frameCounter += Math.Abs(NPC.velocity.X);
				if (NPC.frameCounter >= stride) {
					NPC.frameCounter -= stride;
				}
				return WalkStart + (int)(NPC.frameCounter / WalkStep) % WalkCount;
			}
			NPC.frameCounter += 1.0;
			if (NPC.frameCounter >= CogCultist.IdleFrameTicks * IdleCount) {
				NPC.frameCounter -= CogCultist.IdleFrameTicks * IdleCount;
			}
			return IdleStart + (int)(NPC.frameCounter / CogCultist.IdleFrameTicks) % IdleCount;
		}

		/// <summary>Client: the prototype's floating ritual cog while worshipping. A worshipping pair (or more) faces the
		/// middle of the group and shares one cog over it, drawn by its lowest index; a lone cultist raises one ahead of
		/// itself. One pass over the NPCs (allocation-free); the facing runs on every side, the cog only on clients.</summary>
		private void UpdateRitualCog(bool worshipping) {
			bool wantCog = false;
			Vector2 desired = default;
			if (worshipping) {
				float minX = NPC.Center.X, maxX = NPC.Center.X, top = NPC.Bottom.Y;
				int count = 1, leader = NPC.whoAmI;
				foreach (NPC other in Main.ActiveNPCs) {
					if (other.whoAmI == NPC.whoAmI || other.ModNPC is not CogCultistVariant || (int)other.ai[0] != WorshipState
						|| Math.Abs(other.Center.X - NPC.Center.X) > CogCultist.RitualGroupRangeX
						|| Math.Abs(other.Bottom.Y - NPC.Bottom.Y) > CogCultist.RitualGroupRangeY) {
						continue;
					}
					count++;
					minX = Math.Min(minX, other.Center.X);
					maxX = Math.Max(maxX, other.Center.X);
					top = Math.Min(top, other.Bottom.Y);
					leader = Math.Min(leader, other.whoAmI);
				}
				Player target = Target;
				int dir = target != null ? (target.Center.X >= NPC.Center.X ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
				if (count >= 2) {
					float toCenter = (minX + maxX) * 0.5f - NPC.Center.X;
					dir = Math.Abs(toCenter) > 4f ? (toCenter >= 0f ? 1 : -1) : (NPC.whoAmI % 2 == 0 ? 1 : -1);
					if (leader == NPC.whoAmI) {
						wantCog = true;
						desired = new Vector2((minX + maxX) * 0.5f, top - CogCultist.RitualCogGroupHeight);
					}
				}
				else {
					wantCog = true;
					desired = new Vector2(NPC.Bottom.X + dir * CogCultist.RitualCogSoloAhead, NPC.Bottom.Y - CogCultist.RitualCogSoloHeight);
				}
				NPC.direction = NPC.spriteDirection = dir;
			}
			if (Main.dedServ) {
				return;
			}
			if (wantCog) {
				cogWorldPos = cogFade <= 0.04f ? desired : Vector2.Lerp(cogWorldPos, desired, 0.2f);
				cogFade = Math.Min(1f, cogFade + 0.04f);
				Lighting.AddLight(cogWorldPos, 0.24f * cogFade, 0.17f * cogFade, 0.06f * cogFade);
			}
			else {
				cogFade = Math.Max(0f, cogFade - 0.05f);
			}
		}

		protected sealed override void DrawExtras(SpriteBatch spriteBatch, Vector2 anchor, Color light, bool flip, float scale, bool dummy) {
			if (dummy) {
				return;
			}
			DrawRitualCog(spriteBatch, scale);
			DrawVariantExtras(spriteBatch, anchor, flip);
		}

		/// <summary>Anything the variant draws over its planes (the Mage's gathering spirit cogs).</summary>
		protected virtual void DrawVariantExtras(SpriteBatch spriteBatch, Vector2 anchor, bool flip) {
		}

		/// <summary>The prototype's translucent golden ritual cog (CogCultist.DrawExtras), on the same clock.</summary>
		private void DrawRitualCog(SpriteBatch spriteBatch, float scale) {
			if (cogFade <= 0.01f || ritualCog?.IsLoaded != true) {
				return;
			}
			uint clock = Main.GameUpdateCount;
			int cogFrame = (int)((clock / CogCultist.RitualCogFrameTicks) % R.RitualCogFrames);
			float bob = MathF.Round(MathF.Sin(clock * 0.045f) * 1.3f) * 2f;
			Vector2 at = cogWorldPos - Main.screenPosition + new Vector2(0f, bob);
			at = new Vector2(MathF.Round(at.X), MathF.Round(at.Y));
			int stride = R.RitualCogSize + R.RitualCogPadding;
			Rectangle src = new(0, cogFrame * stride, R.RitualCogSize, R.RitualCogSize);
			if (src.Bottom > ritualCog.Value.Height) {
				return;
			}
			float strength = cogFade * (0.42f + 0.07f * MathF.Sin(clock * 0.07f)) * NPC.Opacity;
			Color tint = new(
				(byte)Math.Clamp((int)(255f * strength * 1.12f), 0, 255),
				(byte)Math.Clamp((int)(238f * strength * 1.08f), 0, 255),
				(byte)Math.Clamp((int)(185f * strength), 0, 255),
				(byte)Math.Clamp((int)(255f * strength * 0.78f), 0, 255));
			spriteBatch.Draw(ritualCog.Value, at, src, tint, 0f, new Vector2(R.RitualCogSize * 0.5f), scale, SpriteEffects.None, 0f);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 4 : 16;
			for (int i = 0; i < count; i++) {
				int dustType = i % 4 == 0 ? DustID.Gold : DustID.Blood;                 // a person under the gilt (0.85.0)
				SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, dustType, out _, hit.HitDirection * 1.4f, -1.2f);
			}
			if (NPC.life <= 0) {
				for (int k = 0; k < GoreNames.Length; k++) {
					if (Mod.TryFind(GoreNames[k], out ModGore gore)) {
						SafeSpawn.TryNewGore(NPC.GetSource_Death(), NPC.position + new Vector2(Main.rand.Next(NPC.width), Main.rand.Next(NPC.height)),
							NPC.velocity * 0.5f + Main.rand.NextVector2Circular(2.8f, 2.8f), gore.Type, out _);
					}
				}
			}
		}

		// The prototype's own gores (its head, an arm, its back cog).
		private static readonly string[] GoreNames = { "CogCultist_GoreHead", "CogCultist_GoreArm", "CogCultist_GoreCog" };
	}
}

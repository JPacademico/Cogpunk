using System;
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
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>
	/// What the four kinds of the Rat Fever share (0.67.0, the user's roster since 0.68.0; art: art/secrets/ratfever/make_rats_art.py): they come only with the event
	/// (<see cref="RatFeverInvasion.FillPool"/>, no spawn chance of their own) and only where their whole body fits, squeak, bleed and
	/// fall apart alike, and take flight at dawn or once their king is dead: they run from the nearest player, dig themselves into the
	/// ground and are gone (<see cref="FleeState"/>).
	/// </summary>
	public abstract class RatFeverRat : GridWalkerNPC
	{
		/// <summary>The state index of the flight, past every rat's own.</summary>
		public const int FleeState = 9;
		public const int FleeRunTicks = 100, FleeDigTicks = 30, FleeLimit = 300;
		public const float FleeSpeed = 4.4f, FleeAccel = 0.3f, HopSpeed = 7.5f;
		public const int SpawnSearchTiles = 5;
		public const int SqueakOdds = 420;

		internal static readonly SoundStyle Squeak = SoundID.NPCHit1 with { Pitch = 0.9f, PitchVariance = 0.15f, Volume = 0.6f, MaxInstances = 4 };
		private static readonly SoundStyle DigSound = SoundID.Dig with { Pitch = 0.2f, Volume = 0.7f, MaxInstances = 4 };

		/// <summary>The gores it falls apart into (<c>Gores/</c> file names); its tail comes with them.</summary>
		protected abstract string[] Pieces { get; }

		protected bool Fleeing => State == FleeState;

		/// <summary>The rat's own behaviour, every side, while it isn't on the run.</summary>
		protected abstract void UpdateRat(Player target, float dx, int dir);

		/// <summary>The frame of the rat's own states.</summary>
		protected abstract int PickRatFrame();

		/// <summary>The first and the number of its walking or running frames, and the px of one turn of them.</summary>
		protected abstract (int First, int Count, int Cycle) Gait { get; }
		protected abstract (int First, int Count) IdleFrames { get; }

		/// <summary>It is under the ground right now: when it is over it is simply gone.</summary>
		protected virtual bool Underground => false;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.Beast[Type] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][BuffID.Confused] = true;
			NPCID.Sets.SpecificDebuffImmunity[Type][ModContent.BuffType<Buffs.BubonicPlague>()] = true;   // they have it already
		}

		protected void BaseDefaults(int life, int contact, int defense, float knockbackResist, float value) {
			Banners.EnemyBanners.SetBanner(this);
			SetExpertStats(life, contact, defense);
			NPC.knockBackResist = knockbackResist;
			NPC.HitSound = SoundID.NPCHit1 with { Pitch = 0.45f, PitchVariance = 0.2f };
			NPC.DeathSound = SoundID.NPCDeath4 with { Pitch = 0.1f, PitchVariance = 0.2f };
			NPC.value = value;
			NPC.aiStyle = -1;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				BestiaryBiome,
				BestiaryDatabaseNPCsPopulator.CommonTags.SpawnConditions.Times.NightTime,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		/// <summary>Server: only where its whole body fits (a capped search round the tile vanilla picked), or nowhere.</summary>
		public override int SpawnNPC(int tileX, int tileY) {
			return SpawnSpots.TryFindClear(new Vector2(tileX * 16 + 8, tileY * 16), NPC.width, NPC.height, SpawnSearchTiles, out Vector2 bottom)
				&& SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), (int)bottom.X, (int)bottom.Y, Type, out NPC npc) ? npc.whoAmI : Main.maxNPCs;
		}

		/// <summary>Server or singleplayer: every rat of the event runs for it (its king is dead).</summary>
		internal static void ScatterAll() {
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.ModNPC is RatFeverRat rat && !rat.Fleeing) {
					rat.TakeFlight();
				}
			}
		}

		/// <summary>Server or singleplayer.</summary>
		private void TakeFlight() {
			if (Underground) {
				Vanish();
			}
			else {
				ChangeState(FleeState);
			}
		}

		protected sealed override void UpdateState() {
			if (Fleeing) {
				Flee();
				return;
			}
			if (IsAuthority && Main.dayTime) {
				TakeFlight();
				return;
			}
			Retarget();
			Player target = Target;
			float dx = target != null ? target.Center.X - NPC.Center.X : 0f;
			int dir = target != null ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			UpdateRat(target, dx, dir);
			if (!Main.dedServ && Main.rand.NextBool(SqueakOdds)) {
				SoundEngine.PlaySound(Squeak, NPC.Center);
			}
		}

		/// <summary>Every side, once it runs for it: away from the nearest player, then into the ground.</summary>
		protected virtual void Flee() {
			if (Timer <= 1f) {
				NPC.noGravity = NPC.noTileCollide = NPC.dontTakeDamage = false;
			}
			if (Timer < FleeRunTicks || (!Grounded && Timer < FleeLimit && SinkTicks == 0f)) {
				int nearest = Player.FindClosest(NPC.position, NPC.width, NPC.height);
				int away = nearest >= 0 && nearest < Main.maxPlayers && Main.player[nearest].active && Main.player[nearest].Center.X > NPC.Center.X ? -1 : 1;
				Run(away, FleeSpeed, FleeAccel, HopSpeed);
				FaceMotion(away);
				return;
			}
			NPC.velocity.X *= 0.7f;
			SinkTicks++;
			if (!Main.dedServ) {
				if (SinkTicks % 8f == 1f) {
					SoundEngine.PlaySound(DigSound, NPC.Center);
				}
				RatGround.Dirt(NPC.Bottom, 2, NPC.width * 0.5f, 3f);
			}
			if (IsAuthority && SinkTicks >= FleeDigTicks) {
				Vanish();
			}
		}

		/// <summary>Every side: ticks it has been digging itself in at the end of its flight.</summary>
		private ref float SinkTicks => ref NPC.localAI[3];

		protected override int Buried => Fleeing ? (int)(MathHelper.Clamp(SinkTicks / FleeDigTicks, 0f, 1f) * CellHeight) & ~1 : 0;

		/// <summary>Server or singleplayer: gone, not killed: no loot.</summary>
		protected void Vanish() {
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => !Fleeing;

		/// <summary>The touch of any of them carries the plague (0.69.0); their shots give it themselves.</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			Buffs.BubonicPlague.Infect(target);
		}

		protected sealed override int PickFrame() => Fleeing ? GaitFrame() : PickRatFrame();

		/// <summary>Its walk or run by the px it moved, its idle when it stands.</summary>
		protected int GaitFrame() {
			(int first, int count, int cycle) = Gait;
			float moved = Math.Abs(NPC.velocity.X);
			if (moved > 0.2f || !Grounded) {
				NPC.frameCounter += Grounded ? moved : 0f;
				if (NPC.frameCounter >= cycle) {
					NPC.frameCounter %= cycle;
				}
				return first + (int)(NPC.frameCounter * count / cycle) % count;
			}
			(int idle, int idles) = IdleFrames;
			return idle + (int)(Main.GameUpdateCount / 9 % (uint)idles);
		}

		/// <summary>The server's look before an attack: a living target in line, between two distances across and near its own height.</summary>
		protected bool InReach(Player target, float min, float max, float rise) {
			if (target == null) {
				return false;
			}
			float ax = Math.Abs(target.Center.X - NPC.Center.X);
			return ax >= min && ax <= max && Math.Abs(target.Center.Y - NPC.Center.Y) <= rise
				&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			int count = NPC.life > 0 ? 3 : 16;
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 4 == 3 ? DustID.Poisoned : DustID.Blood, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f) + new Vector2(hit.HitDirection * 1.2f, -1f);
				}
			}
			if (NPC.life > 0) {
				return;
			}
			float push = hit.HitDirection != 0 ? hit.HitDirection : -NPC.direction;
			string[] pieces = Pieces;
			for (int k = 0; k <= pieces.Length; k++) {
				if (Mod.TryFind(k < pieces.Length ? pieces[k] : "RatFever_GoreTail", out ModGore gore)) {
					Vector2 at = NPC.position + new Vector2(NPC.width * Main.rand.NextFloat(0.2f, 0.6f), NPC.height * (k == 0 ? 0.05f : 0.5f));
					SafeSpawn.TryNewGore(NPC.GetSource_Death(), at, NPC.velocity * 0.4f
						+ new Vector2(push * Main.rand.NextFloat(1f, 3f), -Main.rand.NextFloat(1.5f, 4f)), gore.Type, out _);
				}
			}
		}

		/// <summary>One plane's sheet (clients; null when a rat has none).</summary>
		protected Asset<Texture2D> Sheet(string plane) => DepthLayers.RequestOptional(Texture + plane);
	}
}

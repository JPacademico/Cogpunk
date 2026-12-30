using System;
using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// The Lethal Learning Mechanism's duplicate (0.88.0, user: "on his second phase (half health) he summons a duplicate (with 2 less tentacles so observative players can catch) that also takes damage but does
	/// not share the boss health bar ... it should have the same health as the boss had when it summons the copy ... Also it should not have a health bar on top or under of it like normal enemies otherwise
	/// players could quick tell apart"). It is him, code and all, but for what this class says:
	/// <list type="bullet">
	/// <item>two of its tentacles are missing (<see cref="Lacks"/>), and nothing else gives it away: no bar on either of them, no name under the cursor, the same face on the map;</item>
	/// <item>it has the life he had then, on its own, and takes a quarter less (<see cref="Taken"/>);</item>
	/// <item>its player is never his as long as there is another ("should never target the same player that the boss is targeting if possible"): if he takes its player, it takes another at once;</item>
	/// <item>it attacks as he does, but while everybody hangs upside down it does nothing at all, and in his blackout it hunts beside him, somebody else each time (0.89.0); what the two do together stays fair (<see
	/// cref="MindFair"/>);</item>
	/// <item>against somebody alone it does not attack ("it just stays there to confuse the solo player"): it stands across from him and makes the faces he makes (<see cref="Model"/>);</item>
	/// <item>it comes apart when its life is gone, or when he is.</item>
	/// </list>
	/// </summary>
	public sealed class LethalLearningMechanismCopy : LethalLearningMechanism
	{
		public const float Taken = 0.75f;
		public const int FadeTicks = 44;
		public const int ReassemblersOneIn = 2;
		private const int FlagAlone = 4;

		/// <summary>Vanilla sends whoever isn't a boss only once in thirty ticks or so (decompiled <c>NPC.UpdateNetworkCode</c>: 30 on <c>netSpam</c> each time, and nothing above 90). Its lines would come late to
		/// the players' screens: kept at this, whatever it has to say goes out in the same tick, and it speaks up only a few times a second.</summary>
		internal const int SoonEnough = 60;

		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/LethalLearningMechanism";
		public override string BossHeadTexture => "Cogpunk/Content/Bosses/LethalLearningMechanism/LethalLearningMechanism_Head_Boss";
		public override LocalizedText DisplayName => ModContent.GetInstance<LethalLearningMechanism>().DisplayName;

		public override bool IsCopy => true;
		protected override int DeathAnimationTicks => FadeTicks;
		protected override bool PauseAutoTargeting => true;                   // whom it is after is settled here (Watch)

		/// <summary>There is one player only: it is here to confuse them.</summary>
		public bool Alone => ((int)NPC.ai[3] & FlagAlone) != 0;

		public override void Load() {
		}

		public override void Unload() {
		}

		public override void SetStaticDefaults() {
			CommonStatics();
			CogpunkSets.Miniboss[Type] = true;                                 // nothing that spares a boss stuns or petrifies it
			CogpunkSets.NeverElite[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
		}

		public override void SetDefaults() {
			base.SetDefaults();
			NPC.boss = false;                                                 // one bar, one defeat, one bag: his
			NPC.BossBar = Main.BigBossProgressBar.NeverValid;
			NPC.value = 0f;
			NPC.npcSlots = 0f;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
		}

		/// <summary>0.92.0 (user: "a 50% chance to drop from the Lethal Learning Mechanism duplicate (if players manage to kill the duplicate before the actual boss)"): it only dies if its own life goes; when
		/// he goes first, or leaves, it fades (<see cref="Watch"/>) and leaves nothing.</summary>
		public override void ModifyNPCLoot(NPCLoot npcLoot) => npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<TheReassemblers>(), ReassemblersOneIn));

		public override void OnKill() {
		}

		public override void OnSpawn(IEntitySource source) {
		}

		/// <summary>Server, as it is called: all he is now, its own from here on.</summary>
		internal void Become(LethalLearningMechanism mind) {
			NPC.Center = mind.NPC.Center;
			NPC.lifeMax = mind.NPC.lifeMax;
			NPC.life = Math.Max(1, mind.NPC.life);
			NPC.target = mind.NPC.target;
			NPC.ai[3] = mind.NPC.ai[3];
			NPC.dontTakeDamage = true;
			side = (sbyte)-mind.side;
			ForgetChoices();
			ChangeState((int)Phase.Split);
		}

		internal override int Claws => MindWires.Count - 2;

		/// <summary>The third from the middle on either side: a gap one sees who looks.</summary>
		public override bool Lacks(int wire) => MindWires.Rank(wire) == 2;

		/// <summary>A quarter less, and in the dark half of that, as he does: or it would be gone before him.</summary>
		public override void ModifyIncomingHit(ref NPC.HitModifiers modifiers) {
			base.ModifyIncomingHit(ref modifiers);
			modifiers.FinalDamage *= Taken;
		}

		internal override bool Idles => Alone;

		internal override int RamLag => CopyLag;

		/// <summary>Where the two they are after stand close together, it comes along his own line from the other end: one way out of both lanes.</summary>
		internal override Vector2 ComesFrom(Player at) {
			if (MindSystem.TryGet(out LethalLearningMechanism mind) && mind.Quarry is Player his && Vector2.DistanceSquared(his.Center, at.Center) < 720f * 720f) {
				Vector2 off = his.Center - mind.NPC.Center;
				if (off.LengthSquared() > 100f) {
					return From(MathF.Atan2(off.Y / RamFromY, off.X / RamFromX));
				}
			}
			return base.ComesFrom(at);
		}

		internal override bool MayCome() {
			if (dash == Vector2.Zero) {
				return false;
			}
			Vector2 way = dash;
			dash = Vector2.Zero;                                              // it isn't on its way yet
			Span<MindStrike> coming = stackalloc MindStrike[1] { MindStrike.Flying(NPC.Center - way * (StepBack * (RamAim - RamLock)), way * RamSpeed, HitboxWidth * 0.5f, HitboxHeight * 0.5f, RamAim - RamLock, RamRush) };
			bool fine = MindFair.Allows(coming, 4, MindFair.Boots);
			dash = way;
			return fine;
		}

		public override bool Vanished => CurrentPhase is Phase.Dying or Phase.Leaving && NPC.ai[1] >= FadeTicks - 2;

		internal override void Note() => MindSystem.TrackCopy(NPC);

		protected override void UpdateBoss() {
			if (IsAuthority) {
				NPC.netSpam = Math.Min(NPC.netSpam, SoonEnough);
				Watch();
			}
			else if (Alone && MindSystem.TryGet(out LethalLearningMechanism mind)) {
				side = (sbyte)-mind.side;
			}
			base.UpdateBoss();
		}

		/// <summary>Server, every tick: is he still there, whom may it have, is it needed at all?</summary>
		private void Watch() {
			if (CurrentPhase is Phase.Dying or Phase.Leaving) {
				return;
			}
			if (!MindSystem.TryGet(out LethalLearningMechanism mind) || mind.IsDying || mind.CurrentPhase == Phase.Leaving) {
				LetEverybodyGo();
				trick = Trick.None;
				ChangeState((int)Phase.Leaving);
				return;
			}
			if (mind.Last) {
				SetFlag(2);
			}
			int his = mind.NPC.target, all = Everybody();
			bool alone = all <= 1;
			if (alone != Alone) {
				NPC.ai[3] = alone ? (int)NPC.ai[3] | FlagAlone : (int)NPC.ai[3] & ~FlagAlone;
				NPC.netUpdate = true;
				if (alone && CurrentPhase is not (Phase.Hover or Phase.Split)) {
					LetEverybodyGo();
					EndAttack();
				}
			}
			if (alone) {
				if (NPC.target != his) {
					NPC.target = his;
					NPC.netUpdate = true;
				}
				side = (sbyte)-mind.side;
				return;
			}
			Player mine = CurrentTarget;
			if (mine != null && CanTarget(mine) && NPC.target != his) {
				if (Main.GameUpdateCount % 30 == 0) {                             // beside its player, on whichever side he isn't
					Vector2 spot = mine.Center + new Vector2(side * HoverX, -HoverY), across = mine.Center + new Vector2(-side * HoverX, -HoverY);
					if (Vector2.DistanceSquared(spot, mind.NPC.Center) < 340f * 340f && Vector2.DistanceSquared(across, mind.NPC.Center) > Vector2.DistanceSquared(spot, mind.NPC.Center)) {
						side = (sbyte)-side;
						NPC.netUpdate = true;
					}
				}
				return;
			}
			int best = -1;
			float near = float.MaxValue;
			foreach (Player player in Main.ActivePlayers) {
				float far = Vector2.DistanceSquared(player.Center, NPC.Center);
				if (player.whoAmI != his && CanTarget(player) && far < near) {
					near = far;
					best = player.whoAmI;
				}
			}
			if (best >= 0 && best != NPC.target) {
				NPC.target = best;
				NPC.netUpdate = true;
			}
		}

		private int Everybody() => base.Gather();

		/// <summary>Those it may attack: everybody but his player, unless there is nobody else.</summary>
		internal override int Gather() {
			int n = base.Gather();
			if (n > 1 && MindSystem.TryGet(out LethalLearningMechanism mind)) {
				int kept = 0;
				for (int k = 0; k < n; k++) {
					if (fighters[k] != mind.NPC.target) {
						fighters[kept++] = fighters[k];
					}
				}
				fighterCount = Math.Max(1, kept);
			}
			return fighterCount;
		}

		internal override LethalLearningMechanism Other() => MindSystem.TryGet(out LethalLearningMechanism mind) ? mind : null;

		internal override Phase Others() => MindSystem.TryGet(out LethalLearningMechanism mind) ? mind.CurrentPhase : Phase.Hover;

		internal override bool HasSpecials => false;

		internal override bool KeepsSide => !Alone;

		/// <summary>It blinks as he does; what is done to the players is his alone.</summary>
		internal override float TrickWeight(Trick what) => what == Trick.Blink && !Alone ? base.TrickWeight(what) : 0f;

		/// <summary>Server, against somebody alone: he blinks, and so does it, to the place across from his: which of the two went where?</summary>
		internal void Mirror(Vector2 to) {
			if (Alone && CurrentPhase == Phase.Hover && trick == Trick.None && CurrentTarget is Player target) {
				Play(Trick.Blink);
				trickTo = new Vector2(2f * target.Center.X - to.X, to.Y);
			}
		}

		internal override void RunHover() {
			Float(1f);
			if (!IsAuthority || Alone || trick == Trick.Blink || !MindSystem.TryGet(out LethalLearningMechanism mind)) {
				return;
			}
			if (mind.CurrentPhase is Phase.Invert or Phase.Blackout) {
				rest = (int)Timer + 45;                                       // nothing at all, and a moment after it to come round
			}
			else if (Timer >= rest && CurrentTarget is Player target && CanTarget(target)) {
				StartNext();
			}
		}

		/// <summary>Server: he puts the lights out, and it goes hunting with him; false when it can't (nobody for it, or it isn't there yet).</summary>
		internal bool Hunt() {
			if (Alone || !Fighting || CurrentTarget is not Player) {
				return false;
			}
			StandDown();
			trick = Trick.None;
			Begin(Phase.Blackout);
			kind = Together;
			return true;
		}

		/// <summary>Server: he does something it has no part in.</summary>
		internal void StandDown() {
			if (CurrentPhase is not (Phase.Hover or Phase.Split or Phase.Dying or Phase.Leaving)) {
				LetEverybodyGo();
				EndAttack();
			}
		}

		/// <summary>He moves them both (<see cref="LethalLearningMechanism.RunSplit"/>); should he be gone, it goes on by itself.</summary>
		internal override void RunSplit() {
			NPC.velocity = Vector2.Zero;
			if (IsAuthority && Timer > SplitTicks + 30) {
				EndAttack();
			}
		}

		internal override void RunLeaving() {
			Settle(0.86f);
			if (IsAuthority && Timer >= FadeTicks) {
				Vanish();
			}
		}

		internal override void RunDying() {
			UpdateDeath();
			Settle(0.86f);
		}

		internal override float Presence {
			get {
				if (CurrentPhase is Phase.Dying or Phase.Leaving) {
					return Math.Max(0f, 1f - NPC.ai[1] / FadeTicks);
				}
				if (MindSystem.TryGet(out LethalLearningMechanism mind)) {
					if (mind.trick == Trick.Trade) {
						return Broken(mind.trickTimer, TradeOut, TradeIn);
					}
					if (mind.CurrentPhase == Phase.Split) {
						return mind.SplitPresence;
					}
				}
				return base.Presence;
			}
		}

		/// <summary>Against somebody alone it makes his faces and his gestures.</summary>
		internal override LethalLearningMechanism Model => Alone && Fighting && MindSystem.TryGet(out LethalLearningMechanism mind) && mind.Fighting ? mind : this;
	}
}

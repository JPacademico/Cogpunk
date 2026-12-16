using Cogpunk.Content.CogCultists.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.CogCultists.NPCs.CogCultistRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// Cog Cultist Mage (0.50.0, user: "a mage that casts spirit cogs"). The plain cultist (the prototype's own sheets,
	/// so it always wears the body's latest drawing). It keeps <see cref="KeepNear"/> to <see cref="KeepFar"/> from its
	/// target; with the target in sight within <see cref="CastRange"/> it stops and raises both hands (its worship crest,
	/// the gauntlets lit) for <see cref="ChannelTicks"/> while <see cref="Cogs"/> spirit cogs gather over it one by one
	/// (the telegraph), then sweeps its arms forward and sends them at the target one after another, <see
	/// cref="LaunchEvery"/> ticks apart (<see cref="SpiritCog"/>: they pass through walls and home a little at first).
	/// No contact damage (user: the melee one is the one that touches).
	/// </summary>
	public class CogCultistMage : CogCultistVariant
	{
		private const int ChannelState = 2, CastState = 3;

		public const int Life = 380, Defense = 12;                        // Expert
		public const int CogDamage = 80;                                   // Expert, each (ExpertStats.HostileProjectile)
		public const int Cogs = 3;
		public const float KeepNear = 8f * 16f, KeepFar = 18f * 16f;
		public const float CastRange = 26f * 16f;
		public const int ChannelTicks = 45;                                // the telegraph (T5-T8: at least 20 ticks)
		public const int CogFirst = 6, CogEvery = 12, CogFadeIn = 8;       // the cogs appear 6, 18 and 30 ticks in
		public const int LaunchEvery = 8, CastTicks = 30;
		public const int CooldownMin = 100, CooldownRandom = 40;
		public const float CogSpeed = 6.5f;

		/// <summary>Where the cogs gather: game px from its feet, facing left (mirrored facing right), an arc over its
		/// raised hands and hood.</summary>
		private static readonly Vector2[] Slots = { new(-26f, -54f), new(-6f, -66f), new(14f, -56f) };

		private static Asset<Texture2D> far, near, glow;

		public override string Texture => "Cogpunk/Content/CogCultists/NPCs/CogCultist";   // the prototype's body

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int IdleStart => R.Idle;
		protected override int IdleCount => R.IdleFrames;
		protected override int WorshipStart => R.Worship;
		protected override int WorshipCount => R.WorshipFrames;
		protected override int WalkStart => R.Walk;
		protected override int WalkCount => R.WalkFrames;
		protected override int AirStart => R.Air;
		protected override int WalkStep => R.WalkStep;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override int ExpertLife => Life;
		protected override int ExpertContact => 0;
		protected override int ExpertDefense => Defense;
		protected override float KnockbackResist => 0.5f;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			base.Unload();
			far = near = glow = null;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		protected override void Fight(Player target) {
			KeepBand(target, KeepNear, KeepFar, WalkSpeed, WalkAccel);
			if (IsAuthority && Cooldown <= 0f && Grounded && InSight(target, NPC.Center - new Vector2(0f, 12f), CastRange)) {
				Face(target);
				ChangeState(ChannelState);
			}
		}

		protected override void Attack(int state, Player target) {
			Run(0, 0f, WalkAccel * 3f, JumpSpeed);
			Face(target);
			if (state == ChannelState) {
				if (!Main.dedServ) {
					ChannelEffects();
				}
				if (IsAuthority && Timer >= ChannelTicks) {
					ChangeState(CastState);
				}
				return;
			}
			int t = (int)Timer - 1;
			if (t >= 0 && t % LaunchEvery == 0 && t / LaunchEvery < Cogs) {
				Launch(t / LaunchEvery, target);
			}
			if (IsAuthority && Timer >= CastTicks) {
				EndAttack(CooldownMin + Main.rand.Next(CooldownRandom));
			}
		}

		/// <summary>The world point of gathering slot <paramref name="k"/>.</summary>
		private Vector2 SlotWorld(int k) {
			int dir = NPC.direction == 0 ? -1 : NPC.direction;
			return NPC.Bottom + new Vector2(Slots[k].X * -dir, Slots[k].Y);
		}

		/// <summary>Client: a chime and a puff of gold as each cog takes shape, light at the raised hands.</summary>
		private void ChannelEffects() {
			Lighting.AddLight(NPC.Top, 0.32f, 0.2f, 0.06f);
			for (int k = 0; k < Cogs; k++) {
				if (Timer != CogFirst + k * CogEvery) {
					continue;
				}
				Vector2 at = SlotWorld(k);
				SoundEngine.PlaySound(SoundID.Item25 with { Pitch = -0.3f + 0.2f * k, Volume = 0.55f, MaxInstances = 4 }, at);
				for (int i = 0; i < 6; i++) {
					if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(8f), 16, 16, DustID.Torch, out Dust d)) {
						d.noGravity = true;
						d.velocity *= 0.6f;
					}
				}
			}
		}

		/// <summary>Cog <paramref name="k"/> leaves its slot: the whoosh on every side, the projectile from the server,
		/// aimed at the target as it is now.</summary>
		private void Launch(int k, Player target) {
			Vector2 from = SlotWorld(k);
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = 0.1f * k, Volume = 0.6f, MaxInstances = 4 }, from);
			}
			if (!IsAuthority || target == null) {
				return;
			}
			Vector2 aim = (target.Center - from).SafeNormalize(new Vector2(NPC.direction == 0 ? -1 : NPC.direction, 0f));
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, aim * CogSpeed, ModContent.ProjectileType<SpiritCog>(),
				ExpertStats.HostileProjectile(NPC, CogDamage), 0f, out _, ai0: target.whoAmI);
		}

		protected override int PickFrame() {
			if (State == ChannelState) {
				return R.Worship;                                          // the crest: both hands raised, the gauntlets lit
			}
			if (State == CastState) {
				int t = (int)Timer;
				// The sweep forward (worship 2), the follow-through bow (3), rising (6), then its guard.
				return t < 10 ? R.Worship + 2 : (t < 20 ? R.Worship + 3 : (t < CastTicks ? R.Worship + 6 : R.Idle));
			}
			return BaseFrame();
		}

		/// <summary>The cogs still gathered over it: fading in while it channels, leaving one by one as it casts.</summary>
		protected override void DrawVariantExtras(SpriteBatch spriteBatch, Vector2 anchor, bool flip) {
			int first;
			if (State == ChannelState) {
				first = 0;
			}
			else if (State == CastState) {
				first = Timer >= 1f ? ((int)Timer - 1) / LaunchEvery + 1 : 0;
			}
			else {
				return;
			}
			int frame = (int)(Main.GameUpdateCount / SpiritCog.FrameTicks % SpiritCog.Frames);
			for (int k = first; k < Cogs; k++) {
				float alpha = 1f;
				if (State == ChannelState) {
					float since = Timer - (CogFirst + k * CogEvery);
					if (since < 0f) {
						continue;
					}
					alpha = MathHelper.Clamp(since / CogFadeIn, 0f, 1f);
				}
				Vector2 at = anchor + new Vector2(flip ? -Slots[k].X : Slots[k].X, Slots[k].Y);
				SpiritCog.DrawCog(spriteBatch, at, alpha * NPC.Opacity, (frame + k * 3) % SpiritCog.Frames);
			}
		}
	}
}

using System;
using Cogpunk.Content.Secrets.Wanted;
using System.Diagnostics;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	/// <summary>
	/// Draws the tier and the effects whose state matters to nearby players.
	/// <para>The crown hovers over the enemy's head. It glides after the head: its height eases <see cref="FollowRate"/>
	/// of the way there each tick and never trails it by more than <see cref="MaxLag"/> px, so jitter (a slime's hop, a
	/// bat's flap, a step up a slope) is smoothed while a fast move still carries it along. It bobs on a sine of real time
	/// that stops while the game is paused, read on every drawn frame (the game's clocks only move 60 times a second),
	/// and it is drawn at sub-pixel positions, so it glides a screen pixel at a time. Until 0.13.0 it stepped two pixels at
	/// a time and held still between steps.</para>
	/// <para>Bronze, Silver and Gold are rows of <c>EliteCrowns.png</c>: 13x10 art px each since 0.15.0 (user, 2026-12-03:
	/// "a bit smaller and more simetric"; 16x12 before), each silhouette mirror-symmetric. The Infernal crown is an 8-frame fire loop of its
	/// own (<c>EliteCrownInfernal.png</c>, <c>art/elites/make_elite_art.py</c>) that also sheds embers and a little light.
	/// Every crown is drawn on one baseline, its cell's bottom <see cref="CrownGap"/> px over the hitbox.</para>
	/// </summary>
	internal sealed class EliteVisuals : GlobalNPC
	{
		internal const int CrownWidth = 26, CrownHeight = 20;
		internal const int InfernalWidth = 32, InfernalHeight = 36, InfernalFrames = 8, InfernalFrameTicks = 4;
		internal const int InfernalStride = InfernalHeight + 2;
		internal const int RingSize = 128, RingRadius = 60;
		internal const int CrownGap = 12;
		internal const float BobSeconds = 2f, BobAmplitude = 3f;
		internal const float FollowRate = 0.35f, MaxLag = 8f, SnapDistance = 96f;
		internal const int EmberChance = 10;

		private static readonly Color BubbleColor = new(144, 168, 208);
		private static readonly Color GuardColor = new(223, 185, 78);
		private static readonly Color SlowColor = new(198, 189, 255);
		private static readonly Color SoulColor = new(118, 220, 162);
		private static readonly Stopwatch clock = Stopwatch.StartNew();
		private static double lastReal, bobClock;
		private static Asset<Texture2D> crowns;
		private static Asset<Texture2D> infernal;
		private static Asset<Texture2D> rings;

		private float crownY;
		private bool placed;
		private uint placedTick;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && EliteNPC.IsHostileBody(entity);

		public override void Load() {
			crowns = DepthLayers.RequestOptional("Cogpunk/Content/Elites/EliteCrowns");
			infernal = DepthLayers.RequestOptional("Cogpunk/Content/Elites/EliteCrownInfernal");
			rings = DepthLayers.RequestOptional("Cogpunk/Content/Elites/EliteRings");
		}

		public override void Unload() {
			crowns = null;
			infernal = null;
			rings = null;
		}

		/// <summary>Clients: the Infernal crown's embers and glow, from where its crown hovers.</summary>
		public override void PostAI(NPC npc) {
			if (Main.dedServ || EliteNPC.GetTier(npc) != EliteTier.Infernal || npc.Opacity <= 0f) {
				return;
			}
			Vector2 crown = new(npc.Center.X, CrownTargetY(npc) - 12f);
			Lighting.AddLight(crown, 0.45f * npc.Opacity, 0.18f * npc.Opacity, 0.05f * npc.Opacity);
			if (Main.rand.NextBool(EmberChance) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(crown - new Vector2(7f, 4f), 14, 6, DustID.Torch, out Dust ember, 0f, 0f, 0, default, 0.7f)) {
				ember.noGravity = true;
				ember.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(-1.6f, -0.8f)) + npc.velocity * 0.5f;
			}
		}

		public override void PostDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			EliteTier tier = EliteNPC.GetTier(npc);
			if (tier == EliteTier.None || npc.IsABestiaryIconDummy || npc.Opacity <= 0f) {
				placed = false;
				return;
			}

			float opacity = npc.Opacity;
			Vector2 center = npc.Center - screenPos + new Vector2(0, npc.gfxOffY);
			int hits = EliteNPC.GetShieldHits(npc);
			if (rings?.IsLoaded == true) {
				if (!EliteAuras.ShaderReady) {
					DrawAuras(npc, spriteBatch, center, opacity);              // the fallback: the aura shader draws them (0.18.0)
				}
				if (hits > 0) {
					Vector2 radius = new(npc.width * 0.5f + 10f, npc.height * 0.5f + 10f);
					DrawRing(spriteBatch, center, radius, BubbleColor, opacity * 0.8f, dashed: false);
				}
			}

			float bob = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0f
				: MathF.Sin((float)(Clock() / BobSeconds + npc.whoAmI * 0.137) * MathHelper.TwoPi) * BobAmplitude;
			Vector2 baseline = new(npc.Center.X - screenPos.X, Baseline(npc) - screenPos.Y + bob);
			if (!DrawCrown(npc, tier, spriteBatch, baseline, opacity)) {
				return;
			}

			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Rectangle dot = new(0, 0, 1, 1);
			for (int k = 0; k < hits; k++) {
				Vector2 pip = baseline + new Vector2(k * 6 - (hits - 1) * 3, 1f);
				spriteBatch.Draw(pixel, pip + new Vector2(-2f, -1f), dot, Color.Black * opacity, 0f, Vector2.Zero, 4f, SpriteEffects.None, 0f);
				spriteBatch.Draw(pixel, pip + new Vector2(-1f, 0f), dot, BubbleColor * opacity, 0f, Vector2.Zero, 2f, SpriteEffects.None, 0f);
			}
		}

		/// <summary>The crown of <paramref name="tier"/>, its cell's bottom centre on <paramref name="baseline"/> (screen px).
		/// False when its sheet is missing.</summary>
		private static bool DrawCrown(NPC npc, EliteTier tier, SpriteBatch spriteBatch, Vector2 baseline, float opacity) {
			Texture2D sheet;
			Rectangle frame;
			if (tier == EliteTier.Infernal) {
				if (infernal?.IsLoaded != true) {
					return false;
				}
				sheet = infernal.Value;
				int k = (int)((Main.GameUpdateCount / InfernalFrameTicks + (uint)npc.whoAmI) % InfernalFrames);
				frame = new Rectangle(0, k * InfernalStride, InfernalWidth, InfernalHeight);
			}
			else {
				if (crowns?.IsLoaded != true) {
					return false;
				}
				sheet = crowns.Value;
				frame = new Rectangle(0, ((int)tier - 1) * CrownHeight, CrownWidth, CrownHeight);
			}
			if (frame.Y < 0 || frame.Bottom > sheet.Height) {
				return false;
			}
			spriteBatch.Draw(sheet, baseline, frame, Color.White * opacity, 0f, new Vector2(frame.Width / 2f, frame.Height), 1f,
				SpriteEffects.None, 0f);
			return true;
		}

		/// <summary>The crown's baseline height (world px): eased after the head once a tick, at most <see cref="MaxLag"/>
		/// px away; snapped there the first time and after a teleport.</summary>
		private float Baseline(NPC npc) {
			float target = CrownTargetY(npc);
			uint now = Main.GameUpdateCount;
			if (!placed || Math.Abs(crownY - target) > SnapDistance || !float.IsFinite(crownY)) {
				crownY = target;
				placed = true;
				placedTick = now;
				return crownY;
			}
			if (now != placedTick) {
				uint steps = Math.Min(now - placedTick, 10u);
				placedTick = now;
				for (uint i = 0; i < steps; i++) {
					crownY += (target - crownY) * FollowRate;
				}
			}
			crownY = Math.Clamp(crownY, target - MaxLag, target + MaxLag);
			return crownY;
		}

		private static float CrownTargetY(NPC npc) => npc.position.Y + npc.gfxOffY - CrownGap
			- (npc.ModNPC is WhiteFang ? WhiteFang.CrownOffset : 0);

		/// <summary>Seconds of unpaused play, read on every drawn frame: a gap of more than a quarter second (a pause, a
		/// load, no crown on screen) adds nothing. It wraps at an hour, a whole number of bobs.</summary>
		private static double Clock() {
			double now = clock.Elapsed.TotalSeconds;
			double step = now - lastReal;
			lastReal = now;
			if (step > 0.0 && step < 0.25 && !Main.gamePaused) {
				bobClock += step;
				if (bobClock >= 3600.0) {
					bobClock -= 3600.0;
				}
			}
			return bobClock;
		}

		/// <summary>The auras as dashed sprite rings: only when the aura shader is missing (<see cref="EliteAuras"/>).</summary>
		private static void DrawAuras(NPC npc, SpriteBatch spriteBatch, Vector2 center, float opacity) {
			float radius = EliteEffects.AuraRadius;
			if (EliteNPC.HasPower(npc, ElitePower.GuardAura)) {
				DrawRing(spriteBatch, center, new Vector2(radius), GuardColor, opacity * 0.24f, dashed: true);
				radius -= 10f;
			}
			if (EliteNPC.HasPower(npc, ElitePower.SlowAura)) {
				DrawRing(spriteBatch, center, new Vector2(radius), SlowColor, opacity * 0.24f, dashed: true);
				radius -= 10f;
			}
			if (EliteNPC.HasPower(npc, ElitePower.SoulAura)) {
				DrawRing(spriteBatch, center, new Vector2(radius), SoulColor, opacity * 0.24f, dashed: true);
			}
		}

		private static void DrawRing(SpriteBatch batch, Vector2 center, Vector2 radius, Color color, float opacity, bool dashed) {
			Rectangle source = new(dashed ? RingSize : 0, 0, RingSize, RingSize);
			batch.Draw(rings.Value, center, source, color * opacity, 0f, new Vector2(RingSize / 2f), radius / RingRadius, SpriteEffects.None, 0f);
		}
	}
}

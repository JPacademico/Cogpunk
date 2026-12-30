using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ID;
using Terraria.ModLoader;
using A = Cogpunk.Content.Artifacts.Orbullom.OrbullomArtData;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// Black Hole (user, 2026-12-30: "summons a black hole were the cursor was aiming, it drags in a area (not global) all projectiles (including players and bosses projectyles) and enemies for 2.5 seconds and them implodes
	/// (cool effect) dealing high area damage that increases with every projectyle sucked. the black hole itself should not deal damage only the implosion, projectyles being sucked that hit enemies or players on the
	/// trajectory should still deal damage").
	/// <para>For <see cref="OrbullomChain.HoleTicks"/> ticks it draws in whatever is loose within <see cref="OrbullomChain.HoleTiles"/> tiles: every shot in the air (<see cref="LooseShots"/>), which stays what it is and
	/// hurts whom it meets on the way, and enemies; no boss, no mini-boss, no part of a worm (their moves are their own, and half of them would come apart). A shot that reaches the middle is gone; an
	/// enemy's explosive goes off there, as whenever a skill destroys one (<see cref="SkillCut"/>). Then it falls in on itself and bursts, <see cref="OrbullomChain.ImplosionTiles"/> tiles round, everybody once: <see
	/// cref="OrbullomChain.HolePercent"/>% of the weapon it was called with, and <see cref="OrbullomChain.HoleMorePercent"/>% more for each shot, up to <see cref="OrbullomChain.HoleMostShots"/>.</para>
	/// <para><b>Co-op</b>: every side draws its own copy of each shot in, alike, and lets it go when it is there; a player's shot is taken out of the world by its owner, an enemy's by the server. How many it has swallowed is
	/// what its owner's client has seen (<c>ai[1]</c>, told at the end), for that is who works out the burst. <c>ai[0]</c>: the weapon's damage.</para>
	/// </summary>
	public sealed class OrbHole : OrbCall
	{
		private const int Grows = 18, Collapses = 15, Bursts = OrbullomChain.HoleTicks + Collapses, HurtsTo = 6, TicksPerFrame = 4, Life = Bursts + A.ImplosionFrames * TicksPerFrame;
		private const float Middle = 26f, Reach = OrbullomChain.HoleTiles * 16f;
		/// <summary>How much of <see cref="OrbLens"/>' bend it asks for; and how fast enemies come, far off and close by (px a tick) (0.96.0, user: "decrese black hole distortion effect as it is too strong, also reduce the
		/// enemy pull force"; 1, and 5 and 13, before).</summary>
		private const float Bend = 0.34f, PullFar = 2.4f, PullNear = 6f;
		private const int Streaks = 40, Lights = 20;

		private int swallowed, fed;                                       // shots, as this side has seen it; ticks since the last one still shows
		private readonly bool[] walks = new bool[Main.maxNPCs];           // whom it has seen move by themself

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1200;
			CogpunkSets.SuctionProof[Type] = true;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 48;
			Projectile.timeLeft = Life;
			Projectile.netImportant = true;
		}

		/// <summary>The owner's client: one opens at <paramref name="at"/>, as strong as <paramref name="weapon"/>.</summary>
		internal static bool Open(Player owner, Vector2 at, Item weapon) {
			Vector2 off = at - owner.Center;
			if (!MathSafety.IsFinite(off)) {
				return false;
			}
			const float farthest = OrbullomChain.SightTiles * 16f;
			if (off.LengthSquared() > farthest * farthest) {
				at = owner.Center + off.SafeNormalize(Vector2.UnitX) * farthest;
			}
			int damage = owner.GetWeaponDamage(weapon);
			return SafeSpawn.TryNewProjectile(owner.GetSource_ItemUse(weapon), at, Vector2.Zero, ModContent.ProjectileType<OrbHole>(), OrbullomChain.Share(damage, OrbullomChain.HolePercent), 9f, out _, owner.whoAmI, damage,
				critical: true);
		}

		/// <summary>What the burst does with so many shots in it.</summary>
		internal static int Implosion(int weapon, int shots) => OrbullomChain.Share(weapon, OrbullomChain.HolePercent + OrbullomChain.HoleMorePercent * Math.Clamp(shots, 0, OrbullomChain.HoleMostShots));

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => Clock > Bursts && Clock <= Bursts + HurtsTo ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Within(Projectile.Center, OrbullomChain.ImplosionTiles * 16f, targetHitbox);

		protected override void Strikes(NPC target, ref NPC.HitModifiers modifiers) => modifiers.HitDirectionOverride = target.Center.X < Projectile.Center.X ? -1 : 1;

		public override void AI() {
			int clock = Clock;
			Projectile.localAI[0]++;
			fed = Math.Max(0, fed - 1);
			if (clock < Bursts) {
				float pull = MathHelper.Clamp(clock / (float)Grows, 0f, 1f) * (clock < OrbullomChain.HoleTicks ? 1f : 1.6f);
				DrawInShots(pull);
				DrawInEnemies(pull, clock);
			}
			else if (clock == Bursts && Mine) {
				Projectile.damage = Implosion((int)Projectile.ai[0], swallowed);
				Projectile.ai[1] = swallowed;
				Projectile.netUpdate = true;
			}
			if (!Main.dedServ) {
				Seen(clock);
			}
		}

		// --- what it draws in ---

		/// <summary>Every side alike. They come round it in a spiral, faster the nearer they are; whoever is in their way is hit as by any shot.</summary>
		private void DrawInShots(float pull) {
			Vector2 middle = Projectile.Center;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.whoAmI == Projectile.whoAmI || !LooseShots.OfPlayer(p, bombs: true) && (!LooseShots.OfEnemy(p, bombs: true) || SkillCut.IsBlast(p))) {
					continue;
				}
				Vector2 off = middle - p.Center;
				float far = off.Length();
				if (!(far <= Reach)) {
					continue;
				}
				if (far <= Middle + Math.Min(p.width, p.height) * 0.25f) {
					Swallow(p);
					continue;
				}
				float near = 1f - far / Reach;
				Vector2 straight = off / far, round = straight.RotatedBy(1.0f * (1f - near) * (1f - near));
				p.velocity = Vector2.Lerp(p.velocity, round * (MathHelper.Lerp(8f, 19f, near) * pull / (1 + p.extraUpdates)), (0.10f + 0.22f * near) * Math.Min(1f, pull));
				p.position += straight * Math.Min(far, (1.5f + 6f * near) * pull);                      // whatever steers itself comes, too
			}
		}

		private void Swallow(Projectile p) {
			swallowed++;
			fed = 14;
			if (!Main.dedServ) {
				Sparks(p.Center, DustID.PurpleTorch, 4, 2.5f, 0f, 1.2f);
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = -0.5f + Math.Min(swallowed, 40) * 0.025f, Volume = 0.35f, MaxInstances = 3 }, Projectile.Center);
			}
			if (p.friendly) {
				if (Main.netMode == NetmodeID.MultiplayerClient && p.owner == Main.myPlayer) {
					NetMessage.SendData(MessageID.KillProjectile, number: p.identity, number2: p.owner);
				}
				p.active = false;                                          // nothing of what its death does happens
			}
			else if (Main.netMode != NetmodeID.MultiplayerClient) {
				SkillCut.Cut(p, null);
			}
			else if (SkillCut.IsExplosive(p) && !SkillCut.KillDealsBlast(p.type)) {
				p.active = false;                                          // the server's copy goes off, and everybody hears of the blast
			}
			else {
				p.Kill();
			}
		}

		/// <summary>Every side alike; the server says now and then where they really are. Whoever no blow moves comes slower, and only if they move at all: what stands rooted stays (a turret, a statue).</summary>
		private void DrawInEnemies(float pull, int clock) {
			Vector2 middle = Projectile.Center;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.realLife >= 0 || !npc.CanBeChasedBy() || CogpunkSets.IsBossOrMiniboss(npc) || npc.knockBackResist <= 0f && !(walks[npc.whoAmI] |= npc.velocity.LengthSquared() > 0.1f)) {
					continue;
				}
				Vector2 off = middle - npc.Center;
				float far = off.Length();
				if (!(far <= Reach) || far < 6f) {
					continue;
				}
				float near = 1f - far / Reach, gives = npc.knockBackResist > 0f ? 0.05f + 0.07f * Math.Min(1f, npc.knockBackResist) : 0.04f;
				npc.velocity = Vector2.Lerp(npc.velocity, off / far * Math.Min(far * 0.25f, MathHelper.Lerp(PullFar, PullNear, near) * pull), gives);
				if (Main.netMode == NetmodeID.Server && (clock + npc.whoAmI) % 15 == 0) {
					npc.netUpdate = true;
				}
			}
		}

		// --- what is seen and heard of it (clients) ---

		private static float Calm => CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.45f : 1f;

		private void Seen(int clock) {
			Vector2 middle = Projectile.Center;
			float grown = MathHelper.Clamp(clock / (float)Grows, 0f, 1f), falls = MathHelper.Clamp((clock - OrbullomChain.HoleTicks) / (float)Collapses, 0f, 1f);
			if (clock < Bursts) {
				OrbLens.Request(middle, Bend * grown * (0.8f + 0.08f * MathF.Sin(clock * 0.16f) + 0.7f * falls), MathHelper.Lerp(A.Hole * 0.5f, 14f, falls), 0f, 0f);
				Lighting.AddLight(middle, 0.7f, 0.25f, 0.95f);
				if (clock == 0) {
					SoundEngine.PlaySound(SoundID.Item117 with { Pitch = -0.7f, Volume = 1f, MaxInstances = 2 }, middle);
					SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.8f, Volume = 0.6f, MaxInstances = 2 }, middle);
					Shake(6f, 18);
				}
				else if (clock % 18 == 0 && clock < OrbullomChain.HoleTicks) {
					SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.9f + 0.6f * clock / OrbullomChain.HoleTicks, Volume = 0.55f, MaxInstances = 3 }, middle);
				}
				else if (clock == OrbullomChain.HoleTicks) {
					SoundEngine.PlaySound(SoundID.Item117 with { Pitch = 0.5f, Volume = 1f, MaxInstances = 2 }, middle);                  // it draws breath
				}
				for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
					Vector2 off = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(90f, Reach * 0.9f);
					if (SafeSpawn.TryNewDust(middle + off, 0, 0, DustID.PurpleTorch, out Dust d)) {
						d.velocity = (-off * 0.05f + new Vector2(-off.Y, off.X) * 0.022f) * (1f + falls);
						d.noGravity = true;
						d.scale = Main.rand.NextFloat(1f, 1.7f);
					}
				}
				return;
			}
			int since = clock - Bursts;
			float gone = since / (float)(Life - Bursts);
			OrbLens.Request(middle, 0f, 1f, 110f + 470f * (1f - MathF.Pow(1f - gone, 2.2f)), (1f - gone) * (1f - gone));
			Lighting.AddLight(middle, new Vector3(1.6f, 0.9f, 1.9f) * (1f - gone));
			if (since != 0) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.6f, Volume = 1f, MaxInstances = 2 }, middle);
			SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.5f, Volume = 1f, MaxInstances = 2 }, middle);
			SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.5f, Volume = 0.8f, MaxInstances = 2 }, middle);
			Sparks(middle, DustID.PurpleTorch, 50, 17f, 0f, 1.6f);
			Sparks(middle, DustID.PinkTorch, 30, 12f, 0f, 1.4f);
			Shake(14f, 34);
		}

		private void Shake(float strength, int ticks) {
			if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, strength, 7f, ticks, 1400f, "Cogpunk:OrbHole"));
			}
		}

		private static float Dice(int k, int salt) {
			uint q = (uint)(k * 73856093 ^ salt * 19349663);
			q = (q ^ q >> 13) * 1274126177u;
			return (q >> 8 & 0xFFFF) / 65536f;
		}

		public override bool PreDraw(ref Color lightColor) {
			int clock = Clock;
			Vector2 at = Projectile.Center - Main.screenPosition;
			if (clock > Bursts) {
				Burst(at, clock - Bursts - 1);
				return false;
			}
			float grown = MathHelper.Clamp(clock / (float)Grows, 0f, 1f), falls = MathHelper.Clamp((clock - OrbullomChain.HoleTicks) / (float)Collapses, 0f, 1f), meal = fed / 14f;
			OrbullomArt.Glow(at, new Color(60, 20, 120, 0) * (0.75f * grown), 760f * (1f - 0.5f * falls));
			OrbullomArt.Glow(at, new Color(150, 50, 200, 0) * ((0.5f + 0.3f * meal) * grown), 330f + 40f * meal + 14f * MathF.Sin(clock * 0.2f));
			Texture2D dot = TextureAssets.MagicPixel.Value;
			Rectangle one = new(0, 0, 1, 1);
			for (int k = 0; k < Streaks; k++) {                                                      // light on its way in, from as far as it reaches
				float p = (clock / MathHelper.Lerp(26f, 46f, Dice(k, 1)) + Dice(k, 2)) % 1f, in_ = MathF.Pow(p, 1.7f);
				float far = MathHelper.Lerp(Reach * MathHelper.Lerp(0.6f, 0.98f, Dice(k, 3)), 40f, in_) * (1f - 0.6f * falls), turn = Dice(k, 4) * MathHelper.TwoPi + 1.5f * in_ + clock * 0.004f;
				Vector2 way = turn.ToRotationVector2(), spot = at + way * far;
				Main.EntitySpriteDraw(dot, spot, one, Color.Lerp(new Color(80, 40, 160, 0), new Color(236, 150, 244, 0), p) * (MathF.Sin(p * MathHelper.Pi) * 0.85f * grown), turn + MathHelper.Pi - 0.5f * (1f - in_), new Vector2(0f, 0.5f),
					new Vector2(12f + 46f * in_, 2f), SpriteEffects.None);
			}
			int open = A.HoleOpen * TicksPerFrame, frame = clock < open ? clock / TicksPerFrame : clock < OrbullomChain.HoleTicks ? A.HoleOpen + (clock - open) / 3 % A.HoleLoop
				: A.HoleOpen + A.HoleLoop + Math.Min(A.HoleClose - 1, (clock - OrbullomChain.HoleTicks) * A.HoleClose / Collapses);
			Rectangle source = new(frame / A.HoleRows * (A.Hole + 2), frame % A.HoleRows * (A.Hole + 2), A.Hole, A.Hole);
			Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Snapped(at), source, Color.White, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			for (int k = 0; k < Math.Min(swallowed, Lights); k++) {                                   // a light for each shot it has taken, round it until the end
				float turn = clock * MathHelper.Lerp(0.09f, 0.17f, Dice(k, 5)) + Dice(k, 6) * MathHelper.TwoPi, far = MathHelper.Lerp(56f, 98f, Dice(k, 7)) * (1f - falls);
				Vector2 spot = at + new Vector2(MathF.Cos(turn), MathF.Sin(turn) * 0.42f).RotatedBy(-0.30f) * far;
				OrbullomArt.Glow(spot, new Color(230, 120, 240, 0) * 0.8f, 26f);
				Main.EntitySpriteDraw(dot, Snapped(spot), one, Color.White, 0f, new Vector2(0.5f), 4f, SpriteEffects.None);
			}
			if (falls > 0f) {                                                                        // all of it into one point, white
				OrbullomArt.Glow(at, new Color(255, 220, 255, 0) * (falls * Calm), 60f + 160f * falls);
				Main.EntitySpriteDraw(dot, at, one, new Color(255, 230, 255, 0) * (falls * Calm), 0f, new Vector2(0.5f), new Vector2(40f + 620f * falls * falls, 4f), SpriteEffects.None);
				Main.EntitySpriteDraw(dot, at, one, new Color(200, 110, 240, 0) * (falls * Calm), 0f, new Vector2(0.5f), new Vector2(4f, 30f + 160f * falls * falls), SpriteEffects.None);
			}
			return false;
		}

		/// <summary>It has burst: a flash, the sheet's ring and clouds, bigger light the more was in it.</summary>
		private void Burst(Vector2 at, int since) {
			float gone = MathHelper.Clamp(since / (float)(Life - Bursts), 0f, 1f), full = Math.Min(Math.Max(swallowed, (int)Projectile.ai[1]), OrbullomChain.HoleMostShots) / (float)OrbullomChain.HoleMostShots;
			float flash = MathF.Max(0f, 1f - since / 14f);
			OrbullomArt.Glow(at, new Color(255, 215, 255, 0) * (flash * flash * Calm), 700f + 500f * full);
			OrbullomArt.Glow(at, new Color(170, 60, 230, 0) * ((1f - gone) * 0.9f), 620f + 260f * full);
			if (since < 16) {
				Main.EntitySpriteDraw(TextureAssets.MagicPixel.Value, at, new Rectangle(0, 0, 1, 1), new Color(255, 230, 255, 0) * (flash * Calm), 0f, new Vector2(0.5f), new Vector2(900f + 500f * full, 6f * flash + 2f), SpriteEffects.None);
			}
			if (OrbullomArt.Implosion is Texture2D sheet) {
				int frame = Math.Clamp(since / TicksPerFrame, 0, A.ImplosionFrames - 1);
				Rectangle source = new(frame / A.ImplosionRows * (A.Implosion + 2), frame % A.ImplosionRows * (A.Implosion + 2), A.Implosion, A.Implosion);
				Main.EntitySpriteDraw(sheet, Snapped(at), source, Color.White, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			}
		}
	}

	/// <summary>
	/// The black hole bends the picture round itself: a vanilla scene filter (<c>Assets/Effects/OrbLens</c>, art/effects/OrbLens.fx) that draws the finished picture in and round towards it, but leaves the hole's own body as
	/// it is drawn, and, as it bursts, a wave that runs out through everything. The hole asks for it every tick (<see cref="Request"/>); the filter is switched on and off only when that starts or stops. Vanilla runs scene filters only with
	/// the Color or White lighting (decompiled <c>Main.DoDraw</c>); without them the hole is drawn as it is. Reduce Flashing softens it. Of two holes on the screen the one nearer to the player bends it.
	/// </summary>
	public sealed class OrbLens : ModSystem
	{
		public const string FilterName = "Cogpunk:OrbLens";
		private static Asset<Effect> shader;
		private static Filter filter;
		private static Vector4 hole, shock;
		private static uint requestedAt;
		private static bool requested;

		internal static Vector4 Hole => hole;
		internal static Vector4 Shock => shock;

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset("Cogpunk/Assets/Effects/OrbLens")) {
				return;
			}
			shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/OrbLens");
			filter = new Filter(new OrbLensShaderData(shader, "OrbLensPass").UseColor(new Color(150, 60, 210)).UseIntensity(1f), EffectPriority.High);
			Filters.Scene[FilterName] = filter;
		}

		public override void Unload() {
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			filter = null;
			shader = null;
			requested = false;
		}

		public override void ClearWorld() {
			requested = false;
			hole = shock = Vector4.Zero;
		}

		/// <summary>Clients, every tick: the picture bends round <paramref name="centre"/> by <paramref name="strength"/> (0 to about 1.5), from <paramref name="body"/> px on, and a wave stands <paramref name="ring"/> px from
		/// it.</summary>
		public static void Request(Vector2 centre, float strength, float body, float ring, float wave) {
			const float seen = 2600f;                                            // px from the middle of the screen
			if (Main.dedServ || Vector2.DistanceSquared(centre, Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f) > seen * seen || requested && requestedAt == Main.GameUpdateCount && Vector2.DistanceSquared(Main.LocalPlayer.Center, centre) > Vector2.DistanceSquared(Main.LocalPlayer.Center, new Vector2(hole.X, hole.Y))) {
				return;
			}
			float k = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.6f : 1f;
			hole = new Vector4(centre.X, centre.Y, OrbullomChain.HoleTiles * 16f, MathHelper.Clamp(strength, 0f, 1.6f) * k);
			shock = new Vector4(ring, 46f + ring * 0.12f, 12f * MathHelper.Clamp(wave, 0f, 1f) * k, body);                 // 12 px at the most (34 until 0.96.0)
			requestedAt = Main.GameUpdateCount;
			requested = true;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || filter == null || shader?.IsLoaded != true) {
				return;
			}
			bool want = requested && SlowMotion.Lately(requestedAt, 2);
			if (!want) {
				requested = false;
			}
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, new Vector2(hole.X, hole.Y));
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}
	}

	/// <summary>The filter's shader data: vanilla's uniforms plus the hole, its wave and the view in world px (<see cref="SceneFilterView"/>).</summary>
	public sealed class OrbLensShaderData : ScreenShaderData
	{
		public OrbLensShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				fx.Parameters["uHole"]?.SetValue(OrbLens.Hole);
				fx.Parameters["uShock"]?.SetValue(OrbLens.Shock);
				SceneFilterView.Set(fx);
			}
			base.Apply();
		}
	}
}

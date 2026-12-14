using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Accessories
{
	/// <summary>
	/// The Star of Honor (0.16.0, user: "a artifact accessory that when equipped summons a sheriff star that floats at the
	/// diagonal top backside of the player head and flyes into enemies. Once it hits a enemy it deals 50 ranged damage and
	/// gets stuck in him on the place that it hits, shooting at the area were the star is lodged on the enemy deals 20% more
	/// damage to that enemy. The star returns to the player to find another target when the enemy is killed or when the
	/// player is too far (out of screen range)"). An artifact (once per world; the Wanted Bandit's only drop that matters).
	/// <para>Worn, it keeps a <see cref="StarOfHonorStar"/> (three with Good Cop). The star's
	/// hit is <see cref="StarDamage"/> ranged damage scaled by the wearer's ranged bonuses, its crit the wearer's ranged
	/// crit plus the artifacts' 8% base (D3 rule 9), and a permitted projectile that strikes within <see
	/// cref="WeakSpotRadius"/> px of a lodged star deals <see cref="WeakSpotBonus"/> more to that enemy (<see
	/// cref="StarOfHonorWeakSpot"/>).</para>
	/// </summary>
	public class StarOfHonor : CogpunkItem
	{
		public const int StarDamage = 50;
		public const float StarKnockback = 3f;
		public const float WeakSpotBonus = 0.20f;
		public const float WeakSpotRadius = 24f;                           // 0.18.0 (user: 'reduce the radius ... so it is harder to hit'): 40 -> 24
		public const int ArtifactCritBonus = 4;                             // Generic's 4% + 4 = the artifacts' 8% base

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                                  // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.accessory = true;
			Item.rare = ModContent.RarityType<Artifacts.ArtifactRarity>();
			Item.value = Item.sellPrice(gold: 6);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			StarOfHonorPlayer wearer = player.GetModPlayer<StarOfHonorPlayer>();
			wearer.Worn = true;
			if (player.whoAmI != Main.myPlayer) {
				return;
			}
			int starType = ModContent.ProjectileType<StarOfHonorStar>();
			int count = wearer.StarCount;
			for (int slot = 0; slot < count; slot++) {
				if (wearer.FindStar(slot) != null) {
					continue;
				}
				if (!SafeSpawn.TryNewProjectile(player.GetSource_Accessory(Item), player.Top, Vector2.Zero, starType,
						StarOfHonorStar.DamageFor(player), StarKnockback, out Projectile star, player.whoAmI,
						ai0: slot * StarOfHonorStar.SlotStride)) {
					break;
				}
				wearer.RememberStar(slot, star.whoAmI);
			}
		}
	}

	/// <summary>Per-player state for the equipped stars and the local player's weak-spot hits.</summary>
	public sealed class StarOfHonorPlayer : ModPlayer
	{
		internal const int MaxStars = 3;
		private readonly int[] stars = { -1, -1, -1 };
		internal bool Worn;
		internal int PlatinumHits;
		internal HonorContact PendingContact;

		internal int StarCount => Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.GoodCop) ? MaxStars : 1;

		internal StarOfHonorStar FindStar(int slot) {
			int index = stars[slot];
			if ((uint)index >= Main.maxProjectiles) {
				return null;
			}
			Projectile projectile = Main.projectile[index];
			return projectile.active && projectile.owner == Player.whoAmI && projectile.ModProjectile is StarOfHonorStar star
				&& star.Slot == slot ? star : null;
		}

		internal void RememberStar(int slot, int index) => stars[slot] = index;

		public override void ResetEffects() => Worn = false;

		public override void UpdateDead() {
			PlatinumHits = 0;
			PendingContact = default;
		}
	}

	/// <summary>
	/// The sheriff's star. <c>ai[0]</c> its mode and formation slot, <c>ai[1]</c> its target NPC, <c>ai[2]</c> the target's facing when it
	/// lodged; lodged, <c>velocity</c> holds its offset from the target's centre (synced with the rest: the way vanilla's
	/// javelins keep theirs, decompiled <c>Projectile.AI_113</c>: <c>Center = npc.Center - velocity * 2f</c>), mirrored when the
	/// target turns round so it stays on the same spot of its body.
	/// <list type="bullet">
	/// <item><b>Idle</b>: it floats behind and above its owner's head (<see cref="IdleOffset"/>), bobbing a pixel; every <see
	/// cref="SearchInterval"/> ticks the owner looks for a target (the owner's minion target first, else the nearest enemy in
	/// <see cref="SearchRange"/> the owner can see).</item>
	/// <item><b>Seek</b>: it flies at its target, spinning (<see cref="SeekSpeed"/>, turning a little each tick); it can hit
	/// only that enemy (the owner's client judges the hit, as vanilla does player projectiles).</item>
	/// <item><b>Lodged</b>: stuck where it struck, riding the enemy; until the enemy dies or the owner is out of view range
	/// (<see cref="RangeX"/> x <see cref="RangeY"/>, vanilla's largest view and a little more).</item>
	/// <item><b>Return</b>: back to its spot (<see cref="ReturnSpeed"/>), then Idle.</item>
	/// </list>
	/// It lives while the accessory is worn (the owner keeps <c>timeLeft</c> up; other clients keep their copy until the kill
	/// arrives). Good Cop separates their targets where possible. A suction never takes it (<see cref="CogpunkSets.SuctionProof"/>).
	/// <para>0.17.1 (user: "the lodged star of honor need a sharder light visual queue to show the player the area that has to be
	/// hit for the damage increase bonus. Also add a diferent sound queue for when the player hits the area so its gives more
	/// sensorial pleasure"): lodged, it draws its weak spot (<c>Assets/Effects/StarWeakSpot</c>, additive: a lens of gold
	/// <see cref="StarOfHonor.WeakSpotRadius"/> px round it, a dashed rim turning slowly, a reticle's four ticks), on every
	/// client; a shot that earns the bonus flashes it (<see cref="FlashTicks"/>, client-local <c>localAI[2]</c>), pings (<see
	/// cref="Ping"/>, at most once in <see cref="PingCooldown"/> ticks) and throws a few gold sparks, where vanilla works out the
	/// hit (the shooter's client).</para>
	/// </summary>
	public class StarOfHonorStar : CogpunkProjectile
	{
		public enum Mode { Idle, Seek, Lodged, Return }
		internal const int SlotStride = 4;                       // one synchronized value holds both slot and mode

		public const int Frames = 6, SpinTicks = 2, GlintEvery = 150, GlintTicks = 12;
		public const int SearchInterval = 10, MaxSeekTicks = 150;
		public const float SearchRange = 50f * 16f, RangeX = 1000f, RangeY = 640f;
		public const float SeekSpeed = 16f, SeekTurn = 0.18f, ReturnSpeed = 20f, Follow = 0.22f;
		public static readonly Vector2 IdleOffset = new(-22f, -14f);      // from the head's top middle, facing right (mirrored)
		public const int FlashTicks = 14, PingCooldown = 6;
		public const float ZoneMargin = 4f;                                // px of quad round the weak spot's rim

		/// <summary>The weak spot's ping: a two-note chime (<c>art/oldbrasstown/make_star_sounds.py</c>).</summary>
		public static readonly SoundStyle Ping = new("Cogpunk/Assets/Sounds/Weapons/WeakSpotPing") {
			Volume = 0.6f,
			PitchVariance = 0.08f,
			MaxInstances = 3,
			SoundLimitBehavior = SoundLimitBehavior.ReplaceOldest,
		};

		private static Asset<Effect> zoneShader;

		internal int Slot => (int)Projectile.ai[0] / SlotStride;

		private Mode State {
			get => (Mode)((int)Projectile.ai[0] & (SlotStride - 1));
			set => Projectile.ai[0] = Slot * SlotStride + (int)value;
		}

		private int TargetIndex => (int)Projectile.ai[1];
		private ref float SeekTicks => ref Projectile.localAI[1];
		private ref float Flash => ref Projectile.localAI[2];             // client-local: ticks left of a weak-spot hit's flash

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/StarWeakSpot")) {
				zoneShader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/StarWeakSpot");
			}
		}

		public override void Unload() {
			zoneShader = null;
		}

		public override void SetStaticDefaults() {
			CogpunkSets.SuctionProof[Type] = true;
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 6;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 20;
			Projectile.height = 20;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Ranged;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 2;
			Projectile.aiStyle = -1;
			Projectile.netImportant = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = 30;
		}

		/// <summary>The star's hit for <paramref name="player"/>: 50 through their ranged damage bonuses.</summary>
		public static int DamageFor(Player player) => Math.Max(1, (int)player.GetTotalDamage(DamageClass.Ranged).ApplyTo(StarOfHonor.StarDamage));

		/// <summary>This star is stuck in <paramref name="npc"/> (every side: the mode and target are synced).</summary>
		public static bool IsLodgedIn(Projectile star, NPC npc) =>
			star.ModProjectile is StarOfHonorStar honor && honor.IsLodgedIn(npc);

		internal bool IsLodgedIn(NPC npc) => State == Mode.Lodged && TargetIndex == npc.whoAmI;

		internal bool IsLodged => State == Mode.Lodged;

		private int ClaimedTarget => State is Mode.Seek or Mode.Lodged && Target is NPC target ? EnemyGroup(target) : -1;

		public override bool ShouldUpdatePosition() => State == Mode.Seek || State == Mode.Return;

		public override bool? CanHitNPC(NPC target) => State == Mode.Seek && target.whoAmI == TargetIndex ? null : false;

		private static bool Valid(NPC npc) => npc.active && npc.life > 0 && !npc.friendly && !npc.dontTakeDamage && !npc.immortal;

		private NPC Target => TargetIndex >= 0 && TargetIndex < Main.maxNPCs && Valid(Main.npc[TargetIndex]) ? Main.npc[TargetIndex] : null;

		private Vector2 IdleSpot(Player owner) {
			float bob = MathF.Round(MathF.Sin(Main.GameUpdateCount * MathHelper.TwoPi / 120f)) * 2f;   // one art pixel up and down
			Vector2 head = owner.Top + new Vector2(0f, owner.gfxOffY);
			return head + new Vector2((IdleOffset.X - Slot * 12f) * owner.direction, (IdleOffset.Y + Slot * 7f) * owner.gravDir + bob);
		}

		private static bool InRange(Player owner, Vector2 at) => MathF.Abs(at.X - owner.Center.X) <= RangeX && MathF.Abs(at.Y - owner.Center.Y) <= RangeY;

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			bool mine = Projectile.owner == Main.myPlayer;
			if (!owner.active || owner.dead) {
				if (mine) {
					Projectile.Kill();
				}
				return;
			}
			StarOfHonorPlayer wearer = owner.GetModPlayer<StarOfHonorPlayer>();
			if ((uint)Slot >= StarOfHonorPlayer.MaxStars || (mine && (!wearer.Worn || Slot >= wearer.StarCount))) {
				if (mine) {
					Projectile.Kill();
				}
				return;
			}
			wearer.RememberStar(Slot, Projectile.whoAmI);
			if (mine) {
				Projectile.damage = DamageFor(owner);
				Projectile.CritChance = (int)owner.GetTotalCritChance(DamageClass.Ranged) + StarOfHonor.ArtifactCritBonus;
			}
			Projectile.timeLeft = 2;
			Mode before = (Mode)(int)Projectile.localAI[0];
			switch (State) {
				case Mode.Seek:
					Seek(owner, mine);
					break;
				case Mode.Lodged:
					Ride(owner, mine);
					break;
				case Mode.Return:
					Return(owner);
					break;
				default:
					Hover(owner, mine);
					break;
			}
			Projectile.localAI[0] = (int)State;
			if (!Main.dedServ) {
				if (Flash > 0f) {
					Flash--;
				}
				Effects(before);
			}
		}

		/// <summary>A shot earned the weak spot's bonus (the shooter's client, <see cref="StarOfHonorWeakSpot"/>): the zone
		/// flashes, a few gold sparks fly from where it struck and the ping sounds, at most once in <see cref="PingCooldown"/>
		/// ticks however fast the weapon.</summary>
		internal static void OnWeakSpotHit(Projectile star, Vector2 at) {
			if (Main.dedServ || !MathSafety.IsFinite(at)) {
				return;
			}
			bool ping = star.localAI[2] <= FlashTicks - PingCooldown;
			star.localAI[2] = FlashTicks;
			if (ping) {
				SoundEngine.PlaySound(Ping, at);
			}
			for (int k = 0; k < 4; k++) {
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(3f), 6, 6, DustID.GoldFlame, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(2.2f, 2.2f);
					d.scale = 0.9f;
				}
			}
		}

		private void Hover(Player owner, bool mine) {
			Projectile.velocity = Vector2.Zero;
			Vector2 spot = IdleSpot(owner);
			Projectile.Center = Vector2.Lerp(Projectile.Center, spot, Follow);
			if (Vector2.DistanceSquared(Projectile.Center, spot) > 600f * 600f) {
				Projectile.Center = spot;                                         // left behind (a teleport): catch up at once
			}
			if (mine && ShouldSearch) {
				int found = FindTarget(owner);
				if (found >= 0) {
					BeginSeek(found);
				}
			}
		}

		private bool ShouldSearch => (Main.GameUpdateCount + (uint)Projectile.whoAmI) % SearchInterval == 0;

		private void BeginSeek(int target) {
			State = Mode.Seek;
			Projectile.ai[1] = target;
			SeekTicks = 0f;
			Projectile.velocity = (Main.npc[target].Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * SeekSpeed * 0.6f;
			Projectile.netUpdate = true;
		}

		private static int EnemyGroup(NPC npc) =>
			(uint)npc.realLife < Main.maxNPCs && Main.npc[npc.realLife].active ? npc.realLife : npc.whoAmI;

		/// <summary>Prefer an unclaimed body, then reuse a target when the other stars already cover every option.</summary>
		private int FindTarget(Player owner, bool unclaimedOnly = false) {
			StarOfHonorPlayer wearer = owner.GetModPlayer<StarOfHonorPlayer>();
			Span<int> occupied = stackalloc int[StarOfHonorPlayer.MaxStars];
			int occupiedCount = 0;
			if (wearer.StarCount > 1) {
				for (int slot = 0; slot < StarOfHonorPlayer.MaxStars; slot++) {
					if (slot != Slot && wearer.FindStar(slot) is StarOfHonorStar other && other.ClaimedTarget >= 0) {
						occupied[occupiedCount++] = other.ClaimedTarget;
					}
				}
			}
			occupied = occupied[..occupiedCount];
			float best = SearchRange * SearchRange;
			float sharedDistance = best;
			int pick = -1, fallback = -1;
			bool markedFallback = false;
			if (owner.HasMinionAttackTargetNPC) {
				NPC marked = Main.npc[owner.MinionAttackTargetNPC];
				if (marked.CanBeChasedBy(Projectile) && Vector2.DistanceSquared(marked.Center, owner.Center) < best) {
					if (!occupied.Contains(EnemyGroup(marked))) {
						return marked.whoAmI;
					}
					fallback = marked.whoAmI;
					markedFallback = true;
				}
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy(Projectile)) {
					continue;
				}
				bool shared = occupied.Contains(EnemyGroup(npc));
				float distance = Vector2.DistanceSquared(npc.Center, owner.Center);
				if (shared && (unclaimedOnly || markedFallback || distance >= sharedDistance)
					|| !shared && distance >= best
					|| !Collision.CanHitLine(owner.position, owner.width, owner.height, npc.position, npc.width, npc.height)) {
					continue;
				}
				if (shared) {
					sharedDistance = distance;
					fallback = npc.whoAmI;
				}
				else {
					best = distance;
					pick = npc.whoAmI;
				}
			}
			return pick >= 0 || unclaimedOnly ? pick : fallback;
		}

		private bool TrySplitTarget(Player owner, NPC target) {
			if (Slot == 0 || !ShouldSearch) {
				return false;
			}
			StarOfHonorPlayer wearer = owner.GetModPlayer<StarOfHonorPlayer>();
			int group = EnemyGroup(target);
			for (int slot = 0; slot < Slot; slot++) {
				if (wearer.FindStar(slot)?.ClaimedTarget == group) {
					int next = FindTarget(owner, unclaimedOnly: true);
					if (next >= 0) {
						BeginSeek(next);
						return true;
					}
					break;
				}
			}
			return false;
		}

		private void Seek(Player owner, bool mine) {
			NPC target = Target;
			SeekTicks++;
			if (target == null || !InRange(owner, Projectile.Center) || SeekTicks > MaxSeekTicks) {
				if (mine) {
					State = Mode.Return;
					Projectile.netUpdate = true;
				}
				return;
			}
			if (mine && TrySplitTarget(owner, target)) {
				return;
			}
			Vector2 want = (target.Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * SeekSpeed;
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, SeekTurn);
		}

		/// <summary>The owner's client: the strike lodges it where it hit, a little inside the target's box.</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			Vector2 offset = Projectile.Center - target.Center;
			float hx = Math.Max(0f, target.width * 0.5f - 6f), hy = Math.Max(0f, target.height * 0.5f - 6f);
			offset = new Vector2(MathHelper.Clamp(offset.X, -hx, hx), MathHelper.Clamp(offset.Y, -hy, hy));
			State = Mode.Lodged;
			Projectile.ai[1] = target.whoAmI;
			Projectile.ai[2] = Facing(target);
			Projectile.velocity = offset;
			Projectile.netUpdate = true;
		}

		private static float Facing(NPC npc) => npc.spriteDirection != 0 ? npc.spriteDirection : npc.direction != 0 ? npc.direction : 1;

		private void Ride(Player owner, bool mine) {
			NPC target = Target;
			if (target == null || !InRange(owner, target.Center)) {
				if (mine) {
					State = Mode.Return;
					Projectile.velocity = Vector2.Zero;
					Projectile.netUpdate = true;
				}
				return;
			}
			if (mine && TrySplitTarget(owner, target)) {
				return;
			}
			Vector2 offset = Projectile.velocity;
			if (Facing(target) != Projectile.ai[2]) {
				offset.X = -offset.X;                                         // it turned round: the star stays on the same side of it
			}
			Projectile.Center = target.Center + offset + new Vector2(0f, target.gfxOffY);
		}

		private void Return(Player owner) {
			Vector2 spot = IdleSpot(owner);
			Vector2 to = spot - Projectile.Center;
			float d = to.Length();
			if (d < ReturnSpeed + 4f || d > 3000f) {
				Projectile.Center = spot;
				Projectile.velocity = Vector2.Zero;
				if (Projectile.owner == Main.myPlayer) {
					State = Mode.Idle;
					Projectile.netUpdate = true;
				}
				return;
			}
			Projectile.velocity = to / d * ReturnSpeed;
		}

		private void Effects(Mode before) {
			Lighting.AddLight(Projectile.Center, 0.45f, 0.36f, 0.12f);
			Mode now = State;
			if (now == Mode.Lodged && before != Mode.Lodged) {
				SoundEngine.PlaySound(SoundID.Item52 with { Pitch = 0.4f, Volume = 0.6f, MaxInstances = 3 }, Projectile.Center);   // a metallic thunk
				for (int k = 0; k < 6; k++) {
					if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, DustID.GoldFlame, out Dust d)) {
						d.noGravity = true;
						d.velocity = Main.rand.NextVector2Circular(2.5f, 2.5f);
					}
				}
			}
			if (now == Mode.Seek && before != Mode.Seek) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.6f, Volume = 0.5f, MaxInstances = 3 }, Projectile.Center);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = tex.Height / Frames;
			Mode mode = State;
			bool flying = mode == Mode.Seek || mode == Mode.Return;
			int frame = flying ? (int)(Main.GameUpdateCount / SpinTicks % Frames) : 0;
			Rectangle src = new(0, frame * fh, tex.Width, fh - 2);
			Vector2 origin = new(tex.Width * 0.5f, (fh - 2) * 0.5f);
			if (flying) {
				for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {          // a fading trail of itself, added light (alpha 0)
					Vector2 old = Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition;
					Color c = new Color(255, 211, 92, 0) * (0.45f * (1f - k / (float)Projectile.oldPos.Length));
					Main.EntitySpriteDraw(tex, Snap(old), src, c, 0f, origin, 1f, SpriteEffects.None);
				}
			}
			Vector2 at = Snap(Projectile.Center - Main.screenPosition);
			if (mode == Mode.Lodged) {
				DrawWeakSpot(at);
			}
			Main.EntitySpriteDraw(tex, at, src, Color.White, 0f, origin, 1f, SpriteEffects.None);
			int glint = (int)((Main.GameUpdateCount + (uint)Projectile.whoAmI * 31) % GlintEvery);
			if (!flying && glint < GlintTicks) {
				float g = 1f - MathF.Abs(glint - GlintTicks * 0.5f) / (GlintTicks * 0.5f);
				Main.EntitySpriteDraw(tex, at, src, new Color(255, 246, 210, 0) * (0.7f * g), 0f, origin, 1f, SpriteEffects.None);
			}
			return false;
		}

		private static Vector2 Snap(Vector2 v) => new(MathF.Round(v.X / 2f) * 2f, MathF.Round(v.Y / 2f) * 2f);

		/// <summary>The weak spot's light round the lodged star (screen position <paramref name="at"/>): one additive shader quad,
		/// drawn under the star in a batch of its own and vanilla's projectile batch restored after (as the prism's beams are,
		/// <c>PrismVolley</c>). A missing shader draws nothing: the star still glints.</summary>
		private void DrawWeakSpot(Vector2 at) {
			if (zoneShader?.IsLoaded != true) {
				return;
			}
			Effect fx = zoneShader.Value;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			float quad = (StarOfHonor.WeakSpotRadius + ZoneMargin) * 2f;
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uRadius"]?.SetValue(StarOfHonor.WeakSpotRadius);
			fx.Parameters["uQuad"]?.SetValue(quad);
			fx.Parameters["uFlash"]?.SetValue(Math.Clamp(Flash / FlashTicks, 0f, 1f) * (calm ? 0.5f : 1f));
			fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
			SpriteBatch sb = Main.spriteBatch;
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				// the whole texture over a destination rectangle: texture coordinates 0..1 across the quad
				int side = (int)quad, left = (int)(at.X - quad * 0.5f), top = (int)(at.Y - quad * 0.5f);
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(left, top, side, side), new Color(255, 211, 92, 255));
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}
	}

}

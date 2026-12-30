using System;
using System.Collections.Generic;
using Cogpunk.Content.Bosses.Jadey.Weapons;
using Cogpunk.Content.Bosses.LethalLearningMechanism.Items;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Content.Junkyard.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.SoulWeapons
{
	/// <summary>
	/// The Chimera Whip (0.96.0, user, 2026-12-30: "add a new hardmode whip weapon crafted using the tar whip the jadey whip and the cactus whip and souls of insight"): the three of them in one braid, which comes apart
	/// into three tails as it is cracked, and whoever it strikes gets what each did: the tar's plague, a stack of the jade curse and <see cref="PetrifiedPercent"/>% more once they have turned to jade, two of the cactus's spikes.
	/// <para>What the Lethal Learning Mechanism's souls add: it <b>learns</b>. Every lash that strikes the same enemy teaches its wielder's summons <see cref="ChimeraMark.LearnsEach"/> more damage against it, up to <see
	/// cref="ChimeraMark.MostLearned"/> lessons, forgotten with the mark.</para>
	/// <para>Anchor: Durendal, the whip of the mechanical bosses' stage (decompiled 1.4.4 <c>Item.SetDefaults</c> 4678: <c>DefaultToWhip(847, 55, 2f, 4f, 28)</c>, range x1.75; its tag 9, and faster whips), measured with the
	/// same summons out (docs/balance/weapons.csv).</para>
	/// </summary>
	public class ChimeraWhip : CogpunkItem, IHeldGlow
	{
		public const int Damage = 38, UseTime = 30, Souls = 20, PetrifiedPercent = 50;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(ChimeraMark.TagDamage, ChimeraMark.LearnsEach, ChimeraMark.LearnsEach * ChimeraMark.MostLearned, PetrifiedPercent, ChimeraWhipLash.Spikes, WhipNeedle.BurstCount);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<ChimeraWhipLash>(), Damage, 3f, 5f, UseTime);
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(gold: 6);
			Item.rare = ItemRarityID.Pink;
		}

		public override bool MeleePrefix() => true;

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarWhip>()
				.AddIngredient<JadeShaperWhip>()
				.AddIngredient<CactiWhip>()
				.AddIngredient<SoulOfInsight>(Souls)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>The whip's tag: any player's minions and sentries deal <see cref="TagDamage"/> more to a marked enemy, its wielder's more with every lash (<see cref="ChimeraMarkNPC"/>).</summary>
	public class ChimeraMark : CogpunkBuff
	{
		public const int TagDamage = 8, TagTicks = 240, LearnsEach = 1, MostLearned = 5;

		public override void SetStaticDefaults() {
			BuffID.Sets.IsATagBuff[Type] = true;
		}
	}

	/// <summary>What has been learned about an enemy: each client keeps what its own player has taught (their client works out the lash and their summons' hits alike), so nothing has to be sent.</summary>
	public sealed class ChimeraMarkNPC : GlobalNPC
	{
		private byte learned;
		private int left;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		/// <summary>The wielder's client: a lash has struck <paramref name="npc"/>. The first only marks it.</summary>
		internal static int Learn(NPC npc) {
			if (!npc.TryGetGlobalNPC(out ChimeraMarkNPC mark)) {
				return 0;
			}
			mark.learned = (byte)(mark.left > 0 ? Math.Min(ChimeraMark.MostLearned, mark.learned + 1) : 0);
			mark.left = ChimeraMark.TagTicks;
			return mark.learned;
		}

		public override void PostAI(NPC npc) {
			if (left > 0 && --left == 0) {
				learned = 0;
			}
		}

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (!projectile.npcProj && !projectile.trap && projectile.IsMinionOrSentryRelated && npc.HasBuff<ChimeraMark>()) {
				int more = projectile.owner == Main.myPlayer && left > 0 ? learned * ChimeraMark.LearnsEach : 0;
				modifiers.FlatBonusDamage += (ChimeraMark.TagDamage + more) * ProjectileID.Sets.SummonTagDamageMultiplier[projectile.type];
			}
		}
	}

	/// <summary>
	/// The lash (<see cref="LashProjectile"/>): one braid down to where it parts; from there three tails, a strand of tar, blades of jade and a thorned vine, that open as it is thrown, the tar lagging behind and the vine
	/// ahead, and close again as it comes back (<see cref="Tail"/>). They are drawn and strike alike (<see cref="Colliding"/>). Whoever it strikes gets all three: the tar's plague, a stack of the jade curse and two spikes that
	/// stay in them (<see cref="WhipNeedle"/>; 0.97.0, user: "quimera whip should deal less base damage but aply tar posoning, jade curse and the 2 stick spikes on hit enemy").
	/// </summary>
	public class ChimeraWhipLash : LashProjectile
	{
		public const int PlagueTicks = 120, Spikes = 2;
		public const float FurtherEnemies = 0.88f;

		private const int Tails = 3, Strips = 4;
		private const float Forks = 0.40f, Spread = 20f, Lag = 0.036f;
		private static readonly float[] tipLong = { 18f, 18f, 18f };
		private static readonly List<Vector2> tail = new(48), other = new(48);
		private static Asset<Texture2D> glow;

		private ref float SpikedEnemies => ref Projectile.localAI[0];                  // the owner's count, this lash

		protected override float Range => 1.35f;                                       // a tile further than Durendal's
		protected override Color Sheen => new(196, 226, 120);
		protected override float GripLong => 22f;
		protected override float TipLong => 0f;
		protected override int SparkDust => DustID.GoldFlame;

		public override void Load() => glow = DepthLayers.RequestOptional("Cogpunk/Content/SoulWeapons/ChimeraWhipLash_Glow");

		public override void Unload() => glow = null;

		// --- its shape ---

		private static int ForkOf(List<Vector2> lash) => (int)(lash.Count * Forks);

		/// <summary>One of the three tails into <see cref="tail"/>, from the fork of <paramref name="lash"/> on: the lash's own outer part a moment later or earlier than it, and set off to its side.</summary>
		private void Tail(int which, List<Vector2> lash, float done) {
			tail.Clear();
			float open = MathHelper.SmoothStep(0f, 1f, MathHelper.Clamp((done - 0.24f) / 0.20f, 0f, 1f)) * (1f - MathHelper.SmoothStep(0f, 1f, MathHelper.Clamp((done - 0.80f) / 0.18f, 0f, 1f)));
			int fork = ForkOf(lash), last = lash.Count - 1;
			if (!Pose(other, done + (which - 1) * Lag * open) || other.Count != lash.Count) {
				return;
			}
			float room = Math.Max(24f, LashReach - Vector2.Distance(lash[0], lash[fork])), drawn = Math.Min(1f, room / Math.Max(1f, Vector2.Distance(other[fork], other[last])));             // no further than the braid itself would get
			for (int k = fork; k <= last; k++) {
				Vector2 way = (other[k] - other[k - 1]).SafeNormalize(Vector2.UnitY), side = new(-way.Y, way.X);
				float far = (k - fork) / (float)Math.Max(1, last - fork);
				tail.Add(lash[fork] + (other[k] - other[fork]) * drawn + side * ((which - 1) * Spread * open * MathF.Sqrt(far)));
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			float done = Done;
			if (!Pose(Points, done)) {
				return null;
			}
			Rectangle near = targetHitbox;
			near.Inflate(projHitbox.Width / 2, projHitbox.Height / 2);
			for (int k = 0, fork = ForkOf(Points); k <= fork; k++) {
				if (near.Contains(Points[k].ToPoint())) {
					return true;
				}
			}
			for (int which = 0; which < Tails; which++) {
				Tail(which, Points, done);
				foreach (Vector2 at in tail) {
					if (near.Contains(at.ToPoint())) {
						return true;
					}
				}
			}
			return false;
		}

		// --- what it does ---

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + ChimeraWhip.PetrifiedPercent / 100f;
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<ChimeraMark>(), ChimeraMark.TagTicks);
			TarPlague.InflictOn(target, PlagueTicks);
			JadeCurseNPC.Hit(target);
			owner.MinionAttackTargetNPC = target.whoAmI;
			WhipNeedle.Stick(Projectile, target, HitEffects.Times(Projectile, target, Spikes), hit.HitDirection, ref SpikedEnemies);
			if (Projectile.owner == Main.myPlayer) {
				int learned = ChimeraMarkNPC.Learn(target);
				if (!Main.dedServ) {
					Understood(target, learned);
				}
			}
			Projectile.damage = (int)(Projectile.damage * FurtherEnemies);
		}

		/// <summary>The wielder's own eyes: a ring of gold round whom it has learned something about, brighter with every lesson, and a chime that climbs with them.</summary>
		private static void Understood(NPC target, int learned) {
			if (learned == 0) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item35 with { Pitch = -0.5f + 0.22f * learned, Volume = 0.35f, MaxInstances = 3 }, target.Center);
			int count = 5 + 3 * learned;
			float wide = Math.Max(target.width, target.height) * 0.5f + 14f;
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 way = (MathHelper.TwoPi * k / count).ToRotationVector2();
				if (SafeSpawn.TryNewDust(target.Center + way * wide, 0, 0, DustID.GoldFlame, out Dust d)) {
					d.velocity = way * -2.2f;
					d.noGravity = true;
					d.scale = 0.9f + 0.08f * learned;
				}
			}
		}

		// --- what is seen of it (clients) ---

		protected override void LashSeen(float done) {
			Lighting.AddLight(Points[ForkOf(Points)], 0.45f, 0.36f, 0.14f);
			if (done is < 0.3f or > 0.8f || !Main.rand.NextBool(3) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			int which = Main.rand.Next(Tails), dust = which switch { 0 => ModContent.DustType<TarSplash>(), 1 => DustID.GemEmerald, _ => DustID.JunglePlants };
			Tail(which, Points, done);
			if (tail.Count > 1 && SafeSpawn.TryNewDust(tail[^1] - new Vector2(4f), 8, 8, dust, out Dust drop)) {
				drop.velocity = (tail[^1] - tail[^2]).SafeNormalize(Vector2.Zero) * 1.2f;
				drop.noGravity = which == 1;
				drop.scale = 0.9f;
			}
		}

		protected override void DrawLash(Texture2D sheet, List<Vector2> on, float done, float seen, float from) {
			int step = from > 0f ? 6 : 4;
			for (int k = 0; k < Tails; k++) {                                          // the tails under the collar they come out of, the middle one last
				int which = k == 2 ? 1 : k * 2;
				Tail(which, on, done);
				if (tail.Count < 3) {
					continue;
				}
				float whole = LashRibbon.Measure(tail), end = whole - tipLong[which];
				LashRibbon.Lay(sheet, 1 + which, 2f, end, seen, step);
				if (which == 1 && from <= 0f && glow?.IsLoaded == true) {
					LashRibbon.Lay(glow.Value, 1 + which, 2f, end, 0.85f, step, lit: true);
				}
				LashRibbon.Tip(sheet, Strips, which, end, seen);
				if (which == 0 && from <= 0f) {
					TarWhipProjectile.Drops(sheet, Strips, whole, done, Projectile.identity);
				}
			}
			if (from > 0f) {
				return;                                                                 // phantom frames: the tails alone
			}
			LashRibbon.Measure(on);
			float fork = LashRibbon.Along(ForkOf(on));
			LashRibbon.Lay(sheet, 0, GripLong, fork, 1f, step);
			Vector2 at = LashRibbon.At(fork, out float way);
			Main.EntitySpriteDraw(sheet, at - Main.screenPosition, new Rectangle(Strips * LashRibbon.Stride + 6, 188, 20, 14), Color.Lerp(Lighting.GetColor(at.ToTileCoordinates()), Color.White, 0.3f), way - MathHelper.PiOver2,
				new Vector2(9.4f, 7f), 1f, SpriteEffects.None);
			LashRibbon.Grip(sheet, Strips);
		}
	}
}

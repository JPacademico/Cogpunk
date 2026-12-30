using System;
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
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using A = Cogpunk.Content.Secrets.WellPreserved.AmberArtData;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// Something an attack of the Amber Hammer calls up (<see cref="AmberHammerChain"/>): it is where it was spawned and never moves, strikes for a few ticks of its own clock, and is gone. In its owner's form:
	/// amber, jade (its hits lay the curse, and a charged attack's are harder on the petrified) or light (its owner made it holy as it was spawned, <see cref="AmberHammerChain.Bless"/>).
	/// </summary>
	public abstract class AmberCall : CogpunkProjectile
	{
		protected Player Owner => Main.player[Projectile.owner];
		protected HammerForm Form => AmberHammerChain.FormOf(Owner);
		protected abstract bool Charged { get; }
		protected int Clock => (int)Projectile.localAI[0];

		public override void SetDefaults() {
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 260;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => AmberHammerChain.Modify(Owner, target, Charged, ref modifiers);

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) => AmberHammerChain.OnHit(Owner, target);

		protected static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		/// <summary>Everybody within <paramref name="reach"/> px of <paramref name="middle"/>.</summary>
		protected static bool Within(Vector2 middle, float reach, Rectangle target) => Vector2.DistanceSquared(Vector2.Clamp(middle, target.TopLeft(), target.BottomRight()), middle) <= reach * reach;

		/// <summary>Clients: <paramref name="count"/> bits of the stone flying apart.</summary>
		protected void Bits(Vector2 at, int count, float speed, float up = 0f) {
			int dust = AmberHammerChain.DustOf(Form);
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(6f), 12, 12, dust, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(speed, speed) - new Vector2(0f, up);
					d.scale = Main.rand.NextFloat(0.9f, 1.5f);
					d.noGravity = k % 2 == 0;
				}
			}
		}
	}

	/// <summary>
	/// One of the spikes a slam sends along the ground (<see cref="AmberHammerChain.Spikes"/>), its foot where it was spawned: it waits <c>ai[0]</c> ticks, is up out of the ground in a few, a little too far and
	/// back, then it breaks. All of a slam's share one wait between two blows on the same enemy, and no more than <see cref="AmberHammerChain.SpikeStrikes"/> of them strike it. <c>ai[1]</c>: which of them, its sign the way they run;
	/// <c>ai[2]</c> 1: a charged slam's.
	/// </summary>
	public sealed class AmberSpike : AmberCall
	{
		private const int Up = 5, Stands = 18, Down = 8, HurtsFrom = 1, HurtsTo = 10;

		private bool begun;
		private Vector2 foot;

		private int Which => Math.Abs((int)Projectile.ai[1]);
		/// <summary>Its own clock: under 0 while it waits.</summary>
		private int Age => Clock - Math.Clamp((int)Projectile.ai[0], 0, 120);
		protected override bool Charged => Projectile.ai[2] >= 1f;

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = 34;
			Projectile.height = 56;
			Projectile.usesLocalNPCImmunity = false;
			Projectile.usesIDStaticNPCImmunity = true;
			Projectile.idStaticNPCHitCooldown = 18;
		}

		public override bool? CanDamage() => Age is >= HurtsFrom and <= HurtsTo ? null : false;

		public override bool? CanHitNPC(NPC target) => Owner.GetModPlayer<AmberHammerPlayer>().SpikesMayStrike(target) ? null : false;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Owner.GetModPlayer<AmberHammerPlayer>().SpikeStruck(target);
			base.OnHitNPC(target, hit, damageDone);
		}

		public override void AI() {
			if (!begun) {
				begun = true;
				foot = Projectile.Center;                                // spawned with its middle there
				Projectile.Bottom = foot;
			}
			int age = Age;
			if (age >= Up + Stands + Down) {
				Projectile.Kill();
				return;
			}
			if (age >= 0 && !Main.dedServ) {
				Seen(age);
			}
			Projectile.localAI[0]++;
		}

		private void Seen(int age) {
			Lighting.AddLight(Projectile.Center, AmberHammerChain.LightOf(Form) * 0.72f);
			if (age == 0) {
				if (Which % 3 == 1) {
					SoundEngine.PlaySound(SoundID.Item70 with { Pitch = 0.15f + 0.03f * Which, Volume = 0.42f, MaxInstances = 4 }, foot);
				}
				Collision.HitTiles(foot - new Vector2(12f, 6f), new Vector2(0f, -4f), 24, 12);
			}
			if (age == 1) {
				Bits(foot - new Vector2(0f, 8f), 3, 1.6f, 2.4f);
			}
			else if (age == Up + Stands) {
				Bits(foot - new Vector2(0f, 26f), 7, 2f, 0.6f);
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = Projectile.ai[1] < 0f ? -1 : 1;
			base.ModifyHitNPC(target, ref modifiers);
		}

		public override bool PreDraw(ref Color lightColor) {
			int age = Age;
			if (age < 0) {
				return false;
			}
			float up = age < Up ? 1.12f * MathF.Sin(MathHelper.PiOver2 * (age + 1f) / Up) : age < Up + 4 ? MathHelper.Lerp(1.12f, 1f, (age - Up) / 4f) : age < Up + Stands ? 1f : 1f - (age - Up - Stands) / (float)Down;
			int seen = Math.Clamp((int)Even(Math.Min(up, 1f) * A.SpikeHigh), 0, A.SpikeHigh);
			if (seen <= 0) {
				return false;
			}
			HammerForm form = Form;
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new((int)form * (A.SpikeWide + 2), (Which * 7 + 1) % A.Spikes * (A.SpikeHigh + 2), A.SpikeWide, seen);
			Vector2 at = new(Even(foot.X - A.SpikeWide * 0.5f - Main.screenPosition.X), Even(foot.Y + 2f - seen - Main.screenPosition.Y));
			SpriteEffects flip = (Which & 1) == 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Main.EntitySpriteDraw(sheet, at, source, Color.Lerp(lightColor, Color.White, form == HammerForm.Reliquary ? 0.9f : 0.55f), 0f, Vector2.Zero, 1f, flip);
			float flash = age < 8 ? 1f - age / 8f : 0f;                              // it comes up hot
			if (form == HammerForm.Reliquary || flash > 0f) {
				Main.EntitySpriteDraw(sheet, at, source, new Color(255, 255, 255, 0) * (0.55f * flash + (form == HammerForm.Reliquary ? 0.22f : 0f)), 0f, Vector2.Zero, 1f, flip);
			}
			return false;
		}
	}

	/// <summary>What the thrown stone does where it strikes (Caught in Amber): it flies apart, and whoever is within <see cref="AmberHammerChain.ShatterTiles"/> tiles is hurt once. The reliquary's is a cross of light
	/// (user: "a holy cool explosion that deals holy damage"). <c>ai[0]</c> 1: thrown as a charged attack.</summary>
	public sealed class AmberShatter : AmberCall
	{
		private const int TicksPerFrame = 3, HurtsTo = 5;

		protected override bool Charged => Projectile.ai[0] >= 1f;

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 32;
			Projectile.timeLeft = A.ShatterFrames * TicksPerFrame;
		}

		public override bool? CanDamage() => Clock <= HurtsTo ? null : false;

		public override void AI() {
			int clock = Clock;
			Projectile.localAI[0]++;
			if (Main.dedServ) {
				return;
			}
			HammerForm form = Form;
			float left = 1f - clock / (float)(A.ShatterFrames * TicksPerFrame);
			Lighting.AddLight(Projectile.Center, AmberHammerChain.LightOf(form) * (1.7f * left));
			if (clock != 0) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.25f, Volume = 0.9f, MaxInstances = 3 }, Projectile.Center);
			SoundEngine.PlaySound((form == HammerForm.Reliquary ? SoundID.Item29 : SoundID.Item14) with { Pitch = form == HammerForm.Reliquary ? 0.25f : 0.1f, Volume = 0.55f, MaxInstances = 3 }, Projectile.Center);
			Bits(Projectile.Center, 18, 6.5f, 1.2f);
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Main.rand.NextVector2Unit(), 3.5f, 9f, 10, 900f, "Cogpunk:AmberShatter"));
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Within(Projectile.Center, AmberHammerChain.ShatterTiles * 16f, targetHitbox);

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = target.Center.X < Projectile.Center.X ? -1 : 1;
			base.ModifyHitNPC(target, ref modifiers);
		}

		public override bool PreDraw(ref Color lightColor) {
			HammerForm form = Form;
			int frame = Math.Min(Clock / TicksPerFrame, A.ShatterFrames - 1);
			Rectangle source = new((int)form * (A.Shatter + 2), frame * (A.Shatter + 2), A.Shatter, A.Shatter);
			Vector2 at = new(Even(Projectile.Center.X - Main.screenPosition.X) - A.Shatter * 0.5f, Even(Projectile.Center.Y - Main.screenPosition.Y) - A.Shatter * 0.5f);
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Main.EntitySpriteDraw(sheet, at, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			if (form == HammerForm.Reliquary) {
				Main.EntitySpriteDraw(sheet, at, source, new Color(255, 255, 255, 0) * 0.5f, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}
	}

	/// <summary>
	/// Extinction Event: a burning lump of the stone out of the sky (<see cref="AmberHammerChain.Meteor"/>) onto somebody (<c>ai[2]</c>: whom, or -1) or a place (<c>ai[0]</c>, <c>ai[1]</c>), through whatever is
	/// over it: it follows them down until its last ticks, and its blast takes in <see cref="AmberHammerChain.MeteorTiles"/> tiles round, everybody once. It hurts nobody on its way. Its velocity is only the way
	/// it falls. 0.94.0 (user: "the amber meteor design could use improvements"): it tumbles, a claw in it, its fire torn back in tongues; its blast is a rolling ball of fire that throws its splinters.
	/// </summary>
	public sealed class AmberMeteor : AmberCall
	{
		private const float Speed = 21f, From = 672f;                // a little over half a second
		private const int Falls = (int)(From / Speed), TicksPerFrame = 4, BlastTicks = A.BlastFrames * TicksPerFrame, Holds = 6, HurtsTo = 6;
		private static readonly Vector2 Down = new(0.5f, 0.866f);     // the way its picture falls
		private static Asset<Texture2D> blast;

		private bool grounded;

		protected override bool Charged => true;
		private Vector2 Goal {
			get => new(Projectile.ai[0], Projectile.ai[1]);
			set => (Projectile.ai[0], Projectile.ai[1]) = (value.X, value.Y);
		}
		private int Way => Projectile.velocity.X < 0f ? -1 : 1;

		public override void Load() => blast = DepthLayers.RequestOptional("Cogpunk/Content/Secrets/WellPreserved/AmberMeteor_Blast");

		public override void Unload() => blast = null;

		internal static void Send(Player owner, IEntitySource source, Vector2 at, int whom, int damage, float knockback) {
			Vector2 down = new(Down.X * owner.direction, Down.Y);
			if (SafeSpawn.TryNewProjectile(source, at - down * From, down * Speed, ModContent.ProjectileType<AmberMeteor>(), damage, knockback, out Projectile meteor, owner.whoAmI, at.X, at.Y, whom)) {
				AmberHammerChain.Bless(owner, meteor);
			}
		}

		public override void SetStaticDefaults() => ProjectileID.Sets.DrawScreenCheckFluff[Type] = 900;

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 28;
			Projectile.timeLeft = Falls + BlastTicks + 30;
		}

		public override bool? CanDamage() => Clock >= Falls && Clock < Falls + HurtsTo ? null : false;

		public override void AI() {
			int clock = Clock, whom = (int)Projectile.ai[2];
			if (!MathSafety.IsFinite(Goal) || clock >= Falls + BlastTicks) {
				Projectile.Kill();
				return;
			}
			if (clock < Falls - Holds && whom >= 0 && whom < Main.maxNPCs && Main.npc[whom].active && Vector2.DistanceSquared(Main.npc[whom].Center, Goal) < 320f * 320f) {
				Goal = Main.npc[whom].Center;
			}
			if (clock == Falls && SlamWave.Surface((int)(Goal.X / 16f), Goal.Y, 3, 4, out int row)) {      // over the ground it bursts on it
				grounded = true;
				Goal = new Vector2(Goal.X, row * 16f);
			}
			Projectile.localAI[0]++;
			Vector2 down = new(Down.X * Way, Down.Y);
			Projectile.Center = Goal - down * (Math.Max(0, Falls - clock) * Speed);
			if (!Main.dedServ) {
				Seen(clock, down);
			}
		}

		private void Seen(int clock, Vector2 down) {
			HammerForm form = Form;
			Vector3 light = AmberHammerChain.LightOf(form);
			if (clock == 0) {
				SoundEngine.PlaySound(SoundID.Item88 with { Pitch = -0.3f, Volume = 0.7f, MaxInstances = 2 }, Goal);
			}
			if (clock < Falls) {
				Lighting.AddLight(Projectile.Center, light * 1.3f);
				int burns = form switch { HammerForm.Jade => DustID.CursedTorch, HammerForm.Reliquary => DustID.GoldFlame, _ => DustID.Torch };
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.Center - new Vector2(10f), 20, 20, Main.rand.NextBool(3) ? AmberHammerChain.DustOf(form) : burns, out Dust d)) {
					d.velocity = -down * Main.rand.NextFloat(1f, 5f) + Main.rand.NextVector2Circular(1f, 1f);
					d.scale = Main.rand.NextFloat(1f, 1.8f);
					d.noGravity = true;
				}
				return;
			}
			Lighting.AddLight(Goal - new Vector2(0f, grounded ? 40f : 0f), light * (2f * (1f - (clock - Falls) / (float)BlastTicks)));
			if (clock != Falls) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.45f, Volume = 1f, MaxInstances = 2 }, Goal);
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.6f, Volume = 0.7f, MaxInstances = 2 }, Goal);
			if (grounded) {
				SlamArt.Strike(AmberHammer.ShapeOf(Owner).Look, Goal, 1.9f);
			}
			Bits(Goal, 34, 9f, grounded ? 5f : 0f);
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Goal, Vector2.UnitY, 9f, 7f, 18, 1200f, "Cogpunk:AmberMeteor"));
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Within(Goal, AmberHammerChain.MeteorTiles * 16f, targetHitbox);

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = target.Center.X < Goal.X ? -1 : 1;
			base.ModifyHitNPC(target, ref modifiers);
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			target.AddBuff(BuffID.OnFire3, 5 * 60);
			base.OnHitNPC(target, hit, damageDone);
		}

		public override bool PreDraw(ref Color lightColor) {
			SpriteEffects flip = Way < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			HammerForm form = Form;
			int clock = Clock;
			if (clock < Falls) {
				int turn = clock / 3 % A.MeteorFrames;
				Rectangle source = new(((int)form * 2 + turn / A.MeteorRows) * (A.MeteorWide + 2), turn % A.MeteorRows * (A.MeteorHigh + 2), A.MeteorWide, A.MeteorHigh);
				Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Projectile.Center - Main.screenPosition, source, Color.White, 0f, new Vector2(Way < 0 ? A.MeteorWide - A.MeteorX : A.MeteorX, A.MeteorY), 1f, flip);
				return false;
			}
			if (blast?.IsLoaded == true) {
				int frame = Math.Min((clock - Falls) / TicksPerFrame, A.BlastFrames - 1);
				int high = grounded ? A.Blast / 2 + 6 : A.Blast;                        // on the ground the lower half of it is under it
				Rectangle source = new(((int)form * 2 + frame / A.BlastRows) * (A.Blast + 2), frame % A.BlastRows * (A.Blast + 2), A.Blast, high);
				Vector2 at = new(Even(Goal.X - Main.screenPosition.X) - A.Blast * 0.5f, Even(Goal.Y - Main.screenPosition.Y) - A.Blast * 0.5f);
				Main.EntitySpriteDraw(blast.Value, at, source, Color.White, 0f, Vector2.Zero, 1f, flip);
				if (form == HammerForm.Reliquary) {
					Main.EntitySpriteDraw(blast.Value, at, source, new Color(255, 255, 255, 0) * 0.14f, 0f, Vector2.Zero, 1f, flip);
				}
			}
			return false;
		}
	}
}

using System;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.DisposalFacility.Boss;
using Cogpunk.Content.DisposalFacility.Items;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Content.Mechanist.Parry;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using C = Cogpunk.Content.DisposalFacility.Scales.ScalesChain;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>The skill's key: none until the player sets it, as every skill's.</summary>
	public sealed class OmegaRaySkill : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		public override void Load() => Key = KeybindLoader.RegisterKeybind(Mod, "OmegaRay", MechactusFormSystem.Unbound);

		public override void Unload() => Key = null;

		/// <summary>Clients: the key it is on, or null.</summary>
		internal static string BoundKey() => MechactusFormSystem.BoundKey(Key);
	}

	/// <summary>The next ray isn't ready. It outlives its wearer.</summary>
	public sealed class OmegaSpent : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// The chain's last step (<see cref="ScalesChain"/>; user, 2026-12-30: "gains a active skill that can be used while the scales are active and fires a high damage continuous beam ray for 2.5 seconds, the scales are depleted after
	/// the skill and need to charge again. the player suffes a bit os continuous knockback force while it fires and it has a brief slow motion effect before firing, it should have a 3 minute cooldown and should track the cursor slowly
	/// so its a bit hard to manage the aim while firing"): her last light, as much of it as somebody can hold in both hands. Time slows round them while a small sun gathers there (hers, <see cref="SalamancerOmega.Sun"/>), then it leaves
	/// in one beam (<c>Assets/Effects/OmegaRay</c>), up to the first wall in its way and through everybody before that.
	/// <para>Its velocity: the way it points. While the sun gathers that follows the cursor at once; afterwards by <see cref="Turn"/> a tick and no faster.</para>
	/// <para><b>Co-op</b>: the wearer's own client aims it, strikes with it, is pushed by it, and puts the scales out when it is over; the others are told where it points every few ticks and turn theirs to it. Every side slows time for
	/// itself as the sun appears (the server for the enemies), and the ray alone keeps full speed (<see cref="CogpunkSets.IgnoresSlowMotion"/>).</para>
	/// </summary>
	public sealed class OmegaRay : CogpunkProjectile
	{
		public const int Gather = 40, Burn = 150, Close = 12, StrikeEvery = 6;
		public const float HalfWidth = 22f, Reach = 1760f, Turn = 0.018f;
		/// <summary>px: how fast its front runs; how far in front of its wearer it is held; how far it goes into the wall that stops it.</summary>
		private const float Climb = 140f, Held = 30f, Bite = 14f;
		/// <summary>What it pushes its wearer back by, a tick, until they go back this fast: somebody who stands drifts off, somebody who runs against it holds their ground.</summary>
		private const float Push = 0.30f, MostPush = 1.6f;
		private const float SunRadius = 17f;
		private const int TellEvery = 5;

		private float open, head;                                   // drawn: how wide it stands, how far it has come
		private bool blocked;                                       // it ends on a wall
		private float told;                                         // the way the others were told last; theirs: the way they were told

		public override string Texture => "Cogpunk/Content/DisposalFacility/Sludge/SludgeMote";       // nothing of it is drawn

		private ref float Age => ref Projectile.localAI[0];
		private bool Firing => Age >= Gather && Age < Gather + Burn;

		/// <summary>What it does a second to whoever stays in it, with the player's own bonuses (the tooltip): those of the class they are best at, so that it is as strong in anybody's hands.</summary>
		internal static int DamageASecond(Player player) {
			BestClass.Of(player, C.RayDamage, out int damage);
			return damage * 60 / StrikeEvery;
		}

		/// <summary>This player's, if there is one.</summary>
		internal static Projectile Of(Player wearer) {
			int type = ModContent.ProjectileType<OmegaRay>();
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.owner == wearer.whoAmI && p.type == type) {
					return p;
				}
			}
			return null;
		}

		/// <summary>The wearer's own client: the key was pressed.</summary>
		internal static bool TryUse(Player wearer) {
			IrradiatedScalesPlayer scales = wearer.GetModPlayer<IrradiatedScalesPlayer>();
			if (wearer.whoAmI != Main.myPlayer || !scales.Worn || !C.Has(wearer, C.OmegaNode) || !wearer.GetModPlayer<ParryPlayer>().Able() || Of(wearer) != null) {
				return false;
			}
			Vector2 way = (Main.MouseWorld - wearer.MountedCenter).SafeNormalize(Vector2.UnitX * wearer.direction);
			DamageClass best = BestClass.Of(wearer, C.RayDamage, out int damage);
			if (!scales.Burning || wearer.HasBuff(ModContent.BuffType<OmegaSpent>()) || !SafeSpawn.TryNewProjectile(wearer.GetSource_Misc("Cogpunk:IrradiatedScales"), wearer.MountedCenter + way * Held, way,
				ModContent.ProjectileType<OmegaRay>(), damage, 2f, out Projectile ray, wearer.whoAmI, critical: true)) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, wearer.Center);                    // not yet
				return false;
			}
			ray.CritChance = (int)wearer.GetTotalCritChance(best);
			ray.ArmorPenetration = (int)wearer.GetTotalArmorPenetration(best);
			wearer.channel = false;
			wearer.itemAnimation = wearer.itemTime = 0;             // both hands are for it
			wearer.AddBuff(ModContent.BuffType<OmegaSpent>(), C.RayRest);
			return true;
		}

		public override void SetStaticDefaults() {
			CogpunkSets.IgnoresSlowMotion[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)Reach + 400;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = StrikeEvery;
			Projectile.timeLeft = Gather + Burn + Close;
			Projectile.aiStyle = -1;
			Projectile.hide = true;                                    // DrawBehind
		}

		/// <summary>Over the enemies, under every other projectile and under its wearer: it hides nobody's shot, and not whoever holds it.</summary>
		public override void DrawBehind(int index, System.Collections.Generic.List<int> behindNPCsAndTiles, System.Collections.Generic.List<int> behindNPCs, System.Collections.Generic.List<int> behindProjectiles,
			System.Collections.Generic.List<int> overPlayers, System.Collections.Generic.List<int> overWiresUI) => behindProjectiles.Add(index);

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override bool? CanDamage() => Firing && Age > Gather + 1 ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) =>
			SwingPose.CapsuleHitsRect(Projectile.Center, Projectile.Center + Projectile.velocity * Math.Max(1f, head), HalfWidth, targetHitbox);

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => modifiers.HitDirectionOverride = Projectile.velocity.X < 0f ? -1 : 1;

		public override void AI() {
			Player wearer = Main.player[Projectile.owner];
			bool mine = Projectile.owner == Main.myPlayer;
			IrradiatedScalesPlayer scales = wearer.GetModPlayer<IrradiatedScalesPlayer>();
			if (!wearer.active || wearer.dead || wearer.CCed || !MathSafety.IsFinite(wearer.Center) || !MathSafety.IsFinite(Projectile.velocity) || mine && !scales.Burning) {
				Projectile.Kill();
				return;
			}
			if (Age == 0f) {
				SlowMotion.StartZone(wearer.Center, CritKillSlowMotion.ZoneHalf, Gather);
				told = Projectile.localAI[1] = Projectile.velocity.ToRotation();
				if (!Main.dedServ) {
					Begins();
				}
			}
			Aim(wearer, mine);
			Vector2 way = Projectile.velocity;
			Projectile.Center = wearer.MountedCenter + new Vector2(0f, wearer.gfxOffY) + way * Held;
			Hold(wearer, way);
			if (mine) {
				scales.KeepLit(2);                                     // they last as long as it does
			}
			if (Age == Gather && !Main.dedServ) {
				Goes(way);
			}
			if (Age >= Gather) {
				float free = Free(Projectile.Center, way, out blocked);
				head = Math.Min(free, head + Climb);
				open = MathHelper.Clamp(Math.Min((Age - Gather + 1f) / 5f, (Gather + Burn + Close - Age) / Close), 0f, 1f);
				if (mine && Firing && !wearer.mount.Cart) {
					Vector2 back = -way;
					if (Vector2.Dot(wearer.velocity, back) < MostPush) {
						wearer.velocity += back * Push;
					}
				}
				if (!Main.dedServ) {
					Shine(way);
				}
			}
			else if (!Main.dedServ) {
				Draws(Age / Gather);
			}
			Age++;
		}

		/// <summary>The wearer's own client turns it to the cursor and tells the others; they turn theirs after it, a little faster than it can turn, so it never lags and never jumps.</summary>
		private void Aim(Player wearer, bool mine) {
			float now = Projectile.localAI[1], want = Projectile.velocity.ToRotation();
			if (mine) {
				Vector2 to = Main.MouseWorld - wearer.MountedCenter;
				want = to.LengthSquared() > 24f * 24f && MathSafety.IsFinite(to) ? to.ToRotation() : now;
			}
			else {
				told = Math.Abs(MathHelper.WrapAngle(want - now)) > 0.0005f ? want : told;       // it isn't as this side left it: a message has come
				want = told;
			}
			float most = Age < Gather ? 0.30f : mine ? Turn : Turn * 1.6f;
			now += MathHelper.Clamp(MathHelper.WrapAngle(want - now), -most, most);
			Projectile.localAI[1] = now;
			Projectile.velocity = now.ToRotationVector2();
			if (mine && Age % TellEvery == 0f && Math.Abs(MathHelper.WrapAngle(now - told)) > 0.004f) {
				told = now;
				Projectile.netUpdate = true;
			}
		}

		/// <summary>Both arms out, along it, on every side.</summary>
		private void Hold(Player wearer, Vector2 way) {
			wearer.ChangeDir(way.X < 0f ? -1 : 1);
			float arms = new Vector2(way.X, way.Y * wearer.gravDir).ToRotation() - MathHelper.PiOver2;
			float shake = Firing ? 0.03f * MathF.Sin(Age * 1.9f) : 0f;
			wearer.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, arms + shake);
			wearer.SetCompositeArmBack(true, Player.CompositeArmStretchAmount.Full, arms - shake);
		}

		/// <summary>px from there to the first wall that way (platforms are none), a little into it; the whole of its reach without one.</summary>
		private static float Free(Vector2 from, Vector2 way, out bool wall) {
			const float Step = 8f;
			for (float far = 0f; far < Reach; far += Step) {
				Point at = (from + way * far).ToTileCoordinates();
				if (!TileSafety.TryGetTile(at.X, at.Y, out Tile tile, 2)) {
					wall = false;
					return far;
				}
				if (tile.HasUnactuatedTile && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType]) {
					wall = true;
					return far + Bite;
				}
			}
			wall = false;
			return Reach;
		}

		/// <summary>It is over, however that came: the scales are spent.</summary>
		public override void OnKill(int timeLeft) {
			Player wearer = Main.player[Projectile.owner];
			if (Projectile.owner == Main.myPlayer && wearer.active) {
				wearer.GetModPlayer<IrradiatedScalesPlayer>().PutOut();
			}
		}

		// --- seen and heard (clients) ---

		private void Begins() {
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -1f, Volume = 0.6f, MaxInstances = 2 }, Projectile.Center);                  // time stretching, as after a critical kill
			SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = -0.35f, Volume = 0.8f, MaxInstances = 2 }, Projectile.Center);
		}

		/// <summary>Light is drawn into the sun, the more the closer it is to going.</summary>
		private void Draws(float k) {
			Lighting.AddLight(Projectile.Center, 0.25f + 0.65f * k, 0.45f + 1.0f * k, 0.12f * k);
			if (Age % 10f == 1f) {
				SoundEngine.PlaySound(SoundID.Item15 with { Pitch = -0.7f + 1.4f * k, Volume = 0.25f + 0.25f * k, MaxInstances = 2 }, Projectile.Center);
			}
			for (int n = 0; n < 2 && CogpunkClientConfig.RollEffect(); n++) {
				Vector2 off = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(40f, 96f);
				if (SafeSpawn.TryNewDust(Projectile.Center + off, 0, 0, DustID.CursedTorch, out Dust d)) {
					d.velocity = -off / 14f;
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(1f, 1.5f);
				}
			}
		}

		private static bool MayShake => CogpunkClientConfig.Instance?.ScreenShake ?? true;

		private void Goes(Vector2 way) {
			SoundEngine.PlaySound(SoundID.Zombie104 with { Pitch = 0.1f, Volume = 0.7f, MaxInstances = 2 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item122 with { Pitch = -0.4f, Volume = 0.8f, MaxInstances = 2 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 0.7f, MaxInstances = 2 }, Projectile.Center);
			if (MayShake && Vector2.DistanceSquared(Projectile.Center, Main.LocalPlayer.Center) < 1400f * 1400f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, -way, 9f, 9f, 26, 1200f, "Cogpunk:OmegaRay"));
			}
		}

		private void Shine(Vector2 way) {
			float bright = open;
			Lighting.AddLight(Projectile.Center, 0.9f * bright, 1.4f * bright, 0.3f * bright);
			for (float far = 40f; far < head; far += 56f) {
				Lighting.AddLight(Projectile.Center + way * far, 0.5f * bright, 0.95f * bright, 0.12f * bright);
			}
			if (Age % 14f == 0f && Firing) {
				SoundEngine.PlaySound(SoundID.Item34 with { Pitch = -0.55f, Volume = 0.45f, MaxInstances = 3 }, Projectile.Center);
				if (MayShake && Projectile.owner == Main.myPlayer) {
					Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, -way, 2f, 7f, 14, 900f, "Cogpunk:OmegaRayHum"));
				}
			}
			Vector2 side = way.RotatedBy(MathHelper.PiOver2);
			for (int k = 0; k < 2 && CogpunkClientConfig.RollEffect(); k++) {
				Vector2 off = side * (Main.rand.NextBool() ? 1f : -1f);
				SludgeSystem.Mote(Projectile.Center + way * Main.rand.NextFloat(30f, Math.Max(31f, Math.Min(head, 1100f))) + off * HalfWidth * 0.8f, off * Main.rand.NextFloat(0.6f, 2.2f) + way * Main.rand.NextFloat(1f, 5f));
			}
			if (!blocked || bright < 0.5f) {
				return;
			}
			Vector2 end = Projectile.Center + way * (head - Bite);
			Lighting.AddLight(end, 1.1f, 1.7f, 0.4f);
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(end - new Vector2(8f), 16, 16, k == 0 ? DustID.Smoke : DustID.CursedTorch, out Dust d)) {
					d.velocity = -way.RotatedByRandom(1.1) * Main.rand.NextFloat(2f, 8f);
					d.noGravity = k != 0;
					d.scale = Main.rand.NextFloat(1.1f, 1.8f);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Vector2 at = Projectile.Center - Main.screenPosition;
			if (!MathSafety.IsFinite(at)) {
				return false;
			}
			at = new Vector2(MathF.Round(at.X * 0.5f) * 2f, MathF.Round(at.Y * 0.5f) * 2f);
			if (Age < Gather) {
				float k = MathHelper.Clamp(Age / Gather, 0f, 1f);
				ScalesArt.Sun(Main.spriteBatch, at, SunRadius * (0.12f + 0.88f * k * k * (3f - 2f * k)), k * k, Age / 60f);
				return false;
			}
			ScalesArt.Ray(Main.spriteBatch, at, Projectile.velocity, HalfWidth, head, open, (Age - Gather) / 60f);
			if (blocked) {
				ScalesArt.Halo(at + Projectile.velocity * (head - Bite), new Color(150, 240, 60, 0) * (0.8f * open), 150f);
				ScalesArt.Halo(at + Projectile.velocity * (head - Bite), new Color(255, 255, 220, 0) * (0.8f * open), 62f);
			}
			ScalesArt.Sun(Main.spriteBatch, at, SunRadius * open, 1f, Age / 60f);
			return false;
		}
	}
}

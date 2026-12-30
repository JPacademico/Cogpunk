using System;
using System.IO;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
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
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Bezorro.Items
{
	/// <summary>
	/// The Rhino Helmet's horns meet an attack (0.80.0; the rules are the user's of 2026-12-30, 0.97.0: "bounced off attacks on the rhino helm sould still deal full damage to the player ... it cant bounce 2 attacks in a row
	/// naturally"; its chain: <see cref="RhinoHelmetChain"/>). A hostile shot's hit is worked out on the hit player's own client (decompiled <c>Projectile.Damage</c>), so that client rolls, takes it, and sends the shot back as
	/// a projectile of its own (<see cref="BouncedShot"/>); the shot itself is the server's, which takes it out of the world for everybody (<see cref="RhinoBouncePacket"/>). With Thick Skinned whoever runs into the wearer can
	/// bounce as well, with a clash (<see cref="HornClash"/>). No beam bounces (<see cref="BeamShot"/>).
	/// <para>A bounce leaves the wearer untouchable for less time than a hit does ("bounces should give less imunity frames than getting hit": <see cref="Deflect"/>).</para>
	/// </summary>
	public sealed class RhinoHelmetPlayer : ModPlayer
	{
		public bool Worn;
		private int turning = -1;                                  // the shot that is being bounced by the hit under way (its slot)
		private int pushing = -1;                                  // the enemy that is (Thick Skinned)
		private bool byChance, spent;                              // the bounce under way is a roll's; the last attack that landed was bounced by one, so the next can't be
		private bool soft;                                         // the hit under way bounced

		/// <summary>Owner: bounces since the last melee hit (Payback).</summary>
		public int Payback { get; private set; }

		/// <summary>Owner: how angry (Beetlemania), and for how long.</summary>
		public int Anger { get; private set; }
		private int angerLeft;

		public override void ResetEffects() => Worn = false;

		/// <summary>Whether what strikes now bounces: always behind the Kabuto's shell, else by chance (<see cref="RhinoHelmetChain.BounceChance"/>), and never by chance twice in a row.</summary>
		private bool Bounces() {
			byChance = false;
			if (Player.HasBuff(ModContent.BuffType<KabutoGuard>())) {
				return true;
			}
			return byChance = !spent && Main.rand.Next(100) < RhinoHelmetChain.BounceChance(Player);
		}

		/// <summary>Whoever touches them, also what nothing can hurt (spiked balls, a boss between two phases); not the blow of a grab, which has them by then.</summary>
		public override void ModifyHitByNPC(NPC npc, ref Player.HurtModifiers modifiers) {
			pushing = -1;
			if (Worn && Player.whoAmI == Main.myPlayer && RhinoHelmetChain.Has(Player, RhinoHelmetChain.ThickNode) && !npc.friendly && !GrabAttack.Holds(Player) && Bounces()) {
				pushing = npc.whoAmI;
				modifiers.FinalDamage *= RhinoHelmetChain.TakenShare(Player);
			}
		}

		public override void OnHitByNPC(NPC npc, Player.HurtInfo hurtInfo) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool bounced = soft = pushing >= 0 && pushing == npc.whoAmI;
			pushing = -1;
			spent = bounced && byChance;
			if (bounced) {
				Clash(npc, hurtInfo.SourceDamage);
			}
		}

		public override void ModifyHitByProjectile(Projectile proj, ref Player.HurtModifiers modifiers) {
			turning = -1;
			if (Worn && Player.whoAmI == Main.myPlayer && BouncedShot.CanBounce(proj) && Bounces()) {
				turning = proj.whoAmI;
				modifiers.FinalDamage *= RhinoHelmetChain.TakenShare(Player);
			}
		}

		/// <summary>It landed (a hit that is dodged turns nothing).</summary>
		public override void OnHitByProjectile(Projectile proj, Player.HurtInfo hurtInfo) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			bool bounced = soft = turning >= 0 && turning == proj.whoAmI;
			turning = -1;
			spent = bounced && byChance;
			if (bounced) {
				Bounced(BouncedShot.Bounce(Player, proj, hurtInfo.SourceDamage));
			}
		}

		/// <summary>The hit has just made them untouchable, as any does (decompiled <c>Player.Hurt</c>: after the hooks above, before this one); a bounce for less long.</summary>
		public override void PostHurt(Player.HurtInfo info) {
			if (!soft) {
				return;
			}
			soft = false;
			int ticks = Deflect.Immunity(Player), counter = info.CooldownCounter;
			if (counter >= 0 && counter < Player.hurtCooldowns.Length) {
				Player.hurtCooldowns[counter] = Math.Min(Player.hurtCooldowns[counter], ticks);
			}
			else {
				Player.immuneTime = Math.Min(Player.immuneTime, ticks);
			}
		}

		/// <summary>The wearer's own client: <paramref name="npc"/> ran into the horns with a blow of <paramref name="hit"/>. It gets its share of it back, is thrown off (<paramref name="hard"/>: how hard), and steel rings on
		/// horn.</summary>
		internal void Clash(NPC npc, int hit, float hard = 12f) {
			int way = npc.Center.X < Player.Center.X ? -1 : 1;
			Vector2 to = (npc.Center - Player.Center).SafeNormalize(new Vector2(way, 0f)), horns = Player.Center + new Vector2(MathF.Abs(to.X) < 0.3f ? to.X * 30f : way * 30f, to.Y * 24f - 10f * Player.gravDir);      // where they are, not on the wearer's chest
			ExtraStrike.Deal(npc, Math.Max(1, (int)(hit * RhinoHelmetChain.BounceShare(Player))), way, DamageClass.Default, knockback: hard);
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("RhinoHelmet"), horns, new Vector2(way, 0f), ModContent.ProjectileType<HornClash>(), 0, 0f, out _, Player.whoAmI);
			Bounced((npc.Center - Player.Center).SafeNormalize(new Vector2(way, 0f)));
		}

		/// <summary>The wearer's own client: one more attack has bounced, off towards <paramref name="way"/>.</summary>
		internal void Bounced(Vector2 way) {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (RhinoHelmetChain.Has(Player, RhinoHelmetChain.PaybackNode)) {
				Payback = Math.Min(RhinoHelmetChain.MostPayback, Payback + 1);
			}
			if (RhinoHelmetChain.Has(Player, RhinoHelmetChain.ManiaNode)) {
				Anger = Math.Min(RhinoHelmetChain.MostAnger, Anger + 1);
				angerLeft = RhinoHelmetChain.AngerTicks;
				Player.AddBuff(ModContent.BuffType<BeetleAnger>(), RhinoHelmetChain.AngerTicks);
			}
			if (RhinoHelmetChain.Has(Player, RhinoHelmetChain.StampedeNode)) {
				StampedeBeetle.Send(Player, way);
			}
		}

		// --- Payback: the next melee hit ---

		private static bool Weapon(Projectile proj) => proj.CountsAsClass(DamageClass.Melee) && !proj.npcProj && !proj.minion && proj.ModProjectile is not (HornGore or StampedeBeetle or BouncedShot);

		public override void ModifyHitNPCWithItem(Item item, NPC target, ref NPC.HitModifiers modifiers) {
			if (Payback > 0 && Worn && item.CountsAsClass(DamageClass.Melee)) {
				modifiers.SourceDamage *= 1f + Payback * RhinoHelmetChain.PaybackPercent / 100f;
			}
		}

		public override void ModifyHitNPCWithProj(Projectile proj, NPC target, ref NPC.HitModifiers modifiers) {
			if (Payback > 0 && Worn && Weapon(proj)) {
				modifiers.SourceDamage *= 1f + Payback * RhinoHelmetChain.PaybackPercent / 100f;
			}
		}

		public override void OnHitNPCWithItem(Item item, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Payback > 0 && Worn && item.CountsAsClass(DamageClass.Melee)) {
				Paid(target);
			}
		}

		public override void OnHitNPCWithProj(Projectile proj, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Payback > 0 && Worn && Weapon(proj)) {
				Paid(target);
			}
		}

		private void Paid(NPC target) {
			int owed = Payback;
			Payback = 0;
			SafeSpawn.TryNewProjectile(Player.GetSource_Misc("RhinoHelmet"), target.Center, new Vector2(target.Center.X < Player.Center.X ? -1f : 1f, 0f), ModContent.ProjectileType<HornClash>(), 0, 0f, out _, Player.whoAmI,
				HornClash.PaidMode, owed);
		}

		public override void PostUpdateEquips() {
			if (!Worn) {
				Payback = Anger = angerLeft = 0;
				spent = false;
				return;
			}
			if (Payback > 0 && Player.whoAmI == Main.myPlayer) {
				Player.AddBuff(ModContent.BuffType<HornPayback>(), 2);
			}
			if (Anger > 0) {
				Player.GetAttackSpeed(DamageClass.Melee) += Anger * RhinoHelmetChain.AngerSpeed / 100f;
				Player.statDefense += Anger * RhinoHelmetChain.AngerDefense;
			}
		}

		public override void PostUpdate() {
			if (angerLeft > 0 && --angerLeft == 0) {
				Anger = 0;
			}
		}

		public override void UpdateDead() {
			Payback = Anger = angerLeft = 0;
			spent = false;
		}
	}

	/// <summary>
	/// A shot on its way back: it keeps the look of what it was (<c>ai[0]</c>: its type; <c>ai[1]</c>: how far its picture is turned from the way it flies; <c>ai[2]</c>:
	/// its frame) inside a comet of the helmet's gold, so everybody sees whose it is now (D3: gold is a friend's light). It hits one enemy for half of what the shot
	/// would have dealt, whatever its wearer's bonuses are. With Rhinoplasty (<see cref="RhinoHelmetChain"/>) for all of it, and it turns after an enemy.
	/// </summary>
	public sealed class BouncedShot : CogpunkProjectile
	{
		public const int Life = 150, Size = 18, ClangTicks = 18, TrailLength = 9;
		/// <summary>What can be bounced: something that flies (px a tick) and is no bigger than this (px): no ground wave, beam, puddle or blast.</summary>
		public const float LeastFlight = 1.5f;
		public const int MostSize = 64;
		public const float LeastSpeed = 11f, MostSpeed = 20f, Sight = 900f;
		private const int StarCell = 80, StarFrames = 6, MostPicture = 84;

		private static Asset<Texture2D> halo, star;

		public override string Texture => "Cogpunk/Content/Bosses/Bezorro/Items/BouncedShot";

		public override void Load() {
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
			star = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Parry/ParryStar");
		}

		public override void Unload() {
			halo = star = null;
		}

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = TrailLength;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = Size;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			Projectile.DamageType = DamageClass.Default;               // the shot's damage, not its wearer's
		}

		// --- the bounce ---

		public static bool CanBounce(Projectile p) {
			if (!p.active || !p.hostile || p.friendly || p.trap || p.damage <= 0 || p.width > MostSize || p.height > MostSize || p.ModProjectile is SlamWave
				|| SkillCut.IsBlast(p) || SkillCut.IsExplosive(p) || BeamShot.Is(p)) {
				return false;
			}
			float flight = p.velocity.Length() * (1 + p.extraUpdates);
			return float.IsFinite(flight) && flight >= LeastFlight;
		}

		/// <summary>The wearer's own client: <paramref name="shot"/> goes back, and out of the world as what it was. <paramref name="hit"/>: what it struck them for before
		/// their armor, as the game worked it out (the number on a hostile shot is not that: decompiled, <c>Projectile.Damage</c> doubles it and
		/// <c>CombinedHooks.ModifyHitByProjectile</c> multiplies it by the world's difficulty again).</summary>
		/// <returns>Which way it goes.</returns>
		internal static Vector2 Bounce(Player player, Projectile shot, int hit) {
			Vector2 way = Aim(player, shot);
			float speed = MathHelper.Clamp(shot.velocity.Length() * (1 + shot.extraUpdates) * 1.15f, LeastSpeed, MostSpeed);
			float turned = MathHelper.WrapAngle(shot.rotation - shot.velocity.ToRotation());
			if (SafeSpawn.TryNewProjectile(player.GetSource_OnHurt(shot), player.Center + way * 14f, way * speed, ModContent.ProjectileType<BouncedShot>(),
				Math.Max(1, (int)(hit * RhinoHelmetChain.BounceShare(player))), 5f, out Projectile back, player.whoAmI, shot.type, float.IsFinite(turned) ? turned : 0f, shot.frame)) {
				back.CritChance = 0;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RhinoBouncePacket>().Send(shot);
			}
			shot.active = false;                                       // not killed: nothing of what its death does happens
			return way;
		}

		/// <summary>Back the way it came, at the enemy nearest to that line (in sight of the wearer).</summary>
		private static Vector2 Aim(Player player, Projectile shot) {
			Vector2 back = (-shot.velocity).SafeNormalize(new Vector2(-player.direction, 0f)), best = back;
			float most = -1f;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy()) {
					continue;
				}
				Vector2 to = npc.Center - player.Center;
				float far = to.Length();
				if (far > Sight || far < 4f) {
					continue;
				}
				to /= far;
				float along = Vector2.Dot(to, back), worth = along - far / (Sight * 1.5f);
				if (along > -0.2f && worth > most && Collision.CanHitLine(player.Center - new Vector2(4f), 8, 8, npc.Center - new Vector2(4f), 8, 8)) {
					most = worth;
					best = to;
				}
			}
			return best;
		}

		// --- its flight ---

		public override void AI() {
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[1] = Projectile.Center.X;
				Projectile.localAI[2] = Projectile.Center.Y;
				if (!Main.dedServ) {
					KabutoShellLayer.Flare(Main.player[Projectile.owner]);
					Clang();
				}
			}
			Projectile.localAI[0]++;
			if (RhinoHelmetChain.Has(Main.player[Projectile.owner], RhinoHelmetChain.PlastyNode)) {
				Seek();
			}
			Projectile.rotation = Projectile.velocity.ToRotation() + (float.IsFinite(Projectile.ai[1]) ? Projectile.ai[1] : 0f);
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.75f, 0.58f, 0.22f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.position, Size, Size, DustID.GoldFlame, out Dust d)) {
				d.velocity = Projectile.velocity * -0.12f + Main.rand.NextVector2Circular(0.8f, 0.8f);
				d.noGravity = true;
				d.scale = Main.rand.NextFloat(0.9f, 1.3f);
			}
		}

		/// <summary>Rhinoplasty, every side alike: it turns after the nearest enemy, all the way round if it has to.</summary>
		private void Seek() {
			NPC best = null;
			float least = Sight * Sight * 0.5f, speed = Projectile.velocity.Length();
			foreach (NPC npc in Main.ActiveNPCs) {
				float far = Vector2.DistanceSquared(npc.Center, Projectile.Center);
				if (far < least && npc.CanBeChasedBy(Projectile)) {
					(least, best) = (far, npc);
				}
			}
			if (best != null && speed > 1f) {
				float now = Projectile.velocity.ToRotation(), want = (best.Center - Projectile.Center).ToRotation();
				Projectile.velocity = (now + MathHelper.Clamp(MathHelper.WrapAngle(want - now), -0.12f, 0.12f)).ToRotationVector2() * speed;
			}
		}

		/// <summary>Horn on steel: every client hears and sees it, from the shot's first tick.</summary>
		private void Clang() {
			SoundEngine.PlaySound(SoundID.NPCHit4 with { Pitch = 0.35f, Volume = 0.8f, MaxInstances = 4 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item37 with { Pitch = 0.6f, Volume = 0.45f, MaxInstances = 4 }, Projectile.Center);
			Vector2 way = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			for (int k = 0; k < 14 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center, 0, 0, DustID.GoldFlame, out Dust d)) {
					d.velocity = way.RotatedByRandom(1.1f) * Main.rand.NextFloat(2f, 7f);
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(1f, 1.6f);
				}
			}
		}

		public override void OnKill(int timeLeft) {
			for (int k = 0; k < 10 && !Main.dedServ && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center, 0, 0, DustID.GoldFlame, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(4f, 4f);
					d.noGravity = true;
					d.scale = 1.2f;
				}
			}
		}

		// --- its look ---

		public override bool PreDraw(ref Color lightColor) {
			Vector2 middle = Projectile.Center - Main.screenPosition;
			Color gold = new(255, 190, 70, 0);
			if (halo?.IsLoaded == true) {
				Vector2 origin = halo.Size() * 0.5f;
				for (int k = Projectile.oldPos.Length - 1; k >= 0; k--) {
					if (Projectile.oldPos[k] == Vector2.Zero) {
						continue;
					}
					float p = 1f - (k + 1f) / (Projectile.oldPos.Length + 1f);
					Main.EntitySpriteDraw(halo.Value, Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, null, gold * (0.42f * p), 0f, origin, (14f + 26f * p) / halo.Width(), SpriteEffects.None);
				}
				Main.EntitySpriteDraw(halo.Value, middle, null, gold * 0.75f, 0f, origin, 58f / halo.Width(), SpriteEffects.None);
			}
			if (Picture(out Texture2D texture, out Rectangle source)) {
				Main.EntitySpriteDraw(texture, middle, source, new Color(255, 236, 190), Projectile.rotation, source.Size() * 0.5f, 1f, SpriteEffects.None);
				Main.EntitySpriteDraw(texture, middle, source, new Color(200, 140, 40, 0), Projectile.rotation, source.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			else {                                                     // it had no picture of its own (light, dust, a sheet we don't know the cells of): a bolt of gold
				Texture2D bolt = TextureAssets.Projectile[Type].Value;
				Main.EntitySpriteDraw(bolt, middle, null, Color.White, Projectile.velocity.ToRotation(), bolt.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			int age = (int)Projectile.localAI[0];
			if (age < ClangTicks && star?.IsLoaded == true) {
				Rectangle cell = new(age * StarFrames / ClangTicks * (StarCell + 2), 0, StarCell, StarCell);
				Main.EntitySpriteDraw(star.Value, new Vector2(Projectile.localAI[1], Projectile.localAI[2]) - Main.screenPosition, cell, Color.White * (CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f), 0f,
					new Vector2(StarCell * 0.5f), 1f, SpriteEffects.None);
			}
			return false;
		}

		/// <summary>The bounced shot's own picture, if it has one that can be drawn as it is.</summary>
		private bool Picture(out Texture2D texture, out Rectangle source) {
			texture = null;
			source = default;
			int type = (int)Projectile.ai[0];
			if (type <= ProjectileID.None || type >= ProjectileLoader.ProjectileCount || type == Type || ContentSamples.ProjectilesByType[type].alpha >= 255 || ContentSamples.ProjectilesByType[type].hide) {
				return false;
			}
			Main.instance.LoadProjectile(type);
			Asset<Texture2D> asset = TextureAssets.Projectile[type];
			if (asset?.IsLoaded != true) {
				return false;
			}
			texture = asset.Value;
			int frames = Math.Max(1, Main.projFrames[type]), high = texture.Height / frames;
			if (texture.Width < 4 || high < 4 || texture.Width > MostPicture || high > MostPicture) {
				return false;
			}
			source = new Rectangle(0, Math.Clamp((int)Projectile.ai[2], 0, frames - 1) * high, texture.Width, high);
			return true;
		}
	}

	/// <summary>Client -> server: I bounced this shot (its identity, owner and type; the server knows who I am, and checks the rest): it takes it out of the world for everybody.</summary>
	public sealed class RhinoBouncePacket : CogpunkPacket
	{
		/// <summary>How far from the wearer the server's copy of the shot may be, px.</summary>
		private const float Reach = 400f;

		public void Send(Projectile shot) {
			ModPacket packet = Begin();
			packet.Write((ushort)shot.identity);
			packet.Write((byte)shot.owner);
			packet.Write((short)shot.type);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int identity = reader.ReadUInt16(), owner = reader.ReadByte(), type = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers) {
				return;
			}
			Player player = Main.player[sender];
			if (!player.active || player.dead || player.armor[0].ModItem is not RhinoHelmet) {
				return;
			}
			foreach (Projectile shot in Main.ActiveProjectiles) {
				if (shot.identity != identity || shot.owner != owner || shot.type != type) {
					continue;
				}
				if (BouncedShot.CanBounce(shot) && Vector2.DistanceSquared(shot.Center, player.Center) <= Reach * Reach) {
					shot.active = false;
					NetMessage.SendData(MessageID.KillProjectile, -1, -1, null, identity, owner);
				}
				return;
			}
		}
	}
}

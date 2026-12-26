using System;
using System.IO;
using Cogpunk.Content.Mechanist;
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
	/// The Rhino Helmet's horns meet a shot (0.80.0, user: "rhino helm now should give 15% chance to bounce back enemy projectyles (takes only 50% of the damage but the
	/// bounced projectyle also does only 50% of its damage to enemies)"). A hostile shot's hit is worked out on the hit player's own client (decompiled
	/// <c>Projectile.Damage</c>), so that client rolls, takes half, and sends the shot back as a projectile of its own (<see cref="BouncedShot"/>); the shot itself is
	/// the server's, which takes it out of the world for everybody (<see cref="RhinoBouncePacket"/>).
	/// </summary>
	public sealed class RhinoHelmetPlayer : ModPlayer
	{
		public bool Worn;
		private int turning = -1;                                  // the shot that is being bounced by the hit under way (its slot)

		public override void ResetEffects() => Worn = false;

		public override void ModifyHitByProjectile(Projectile proj, ref Player.HurtModifiers modifiers) {
			turning = -1;
			if (Worn && Player.whoAmI == Main.myPlayer && BouncedShot.CanBounce(proj) && Main.rand.Next(100) < RhinoHelmet.BounceChance) {
				turning = proj.whoAmI;
				modifiers.FinalDamage *= RhinoHelmet.BounceShare;
			}
		}

		/// <summary>It landed (a hit that is dodged turns nothing).</summary>
		public override void OnHitByProjectile(Projectile proj, Player.HurtInfo hurtInfo) {
			if (turning < 0 || turning != proj.whoAmI) {
				return;
			}
			turning = -1;
			BouncedShot.Bounce(Player, proj, hurtInfo.SourceDamage);
		}
	}

	/// <summary>
	/// A shot on its way back: it keeps the look of what it was (<c>ai[0]</c>: its type; <c>ai[1]</c>: how far its picture is turned from the way it flies; <c>ai[2]</c>:
	/// its frame) inside a comet of the helmet's gold, so everybody sees whose it is now (D3: gold is a friend's light). It hits one enemy for half of what the shot
	/// would have dealt, whatever its wearer's bonuses are.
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
				|| SkillCut.IsBlast(p) || SkillCut.IsExplosive(p)) {
				return false;
			}
			float flight = p.velocity.Length() * (1 + p.extraUpdates);
			return float.IsFinite(flight) && flight >= LeastFlight;
		}

		/// <summary>The wearer's own client: <paramref name="shot"/> goes back, and out of the world as what it was. <paramref name="hit"/>: what it struck them for before
		/// their armor, as the game worked it out (the number on a hostile shot is not that: decompiled, <c>Projectile.Damage</c> doubles it and
		/// <c>CombinedHooks.ModifyHitByProjectile</c> multiplies it by the world's difficulty again).</summary>
		internal static void Bounce(Player player, Projectile shot, int hit) {
			Vector2 way = Aim(player, shot);
			float speed = MathHelper.Clamp(shot.velocity.Length() * (1 + shot.extraUpdates) * 1.15f, LeastSpeed, MostSpeed);
			float turned = MathHelper.WrapAngle(shot.rotation - shot.velocity.ToRotation());
			if (SafeSpawn.TryNewProjectile(player.GetSource_OnHurt(shot), player.Center + way * 14f, way * speed, ModContent.ProjectileType<BouncedShot>(),
				Math.Max(1, (int)(hit * RhinoHelmet.BounceShare)), 5f, out Projectile back, player.whoAmI, shot.type, float.IsFinite(turned) ? turned : 0f, shot.frame)) {
				back.CritChance = 0;
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<RhinoBouncePacket>().Send(shot);
			}
			shot.active = false;                                       // not killed: nothing of what its death does happens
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
					Clang();
				}
			}
			Projectile.localAI[0]++;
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

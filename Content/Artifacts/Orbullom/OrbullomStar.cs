using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.Chat;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// One star in <see cref="OneIn"/> is no star (0.80.0, user: "it has a 1% chance to fall from the sky in the place of a fallen star. remenber Only one per world since it
	/// is an artifact"). Vanilla's stars come from a spawner that waits for three seconds in the sky and then lets the star go (decompiled <c>Projectile.AI_148_StarSpawner</c>,
	/// on the server or in singleplayer): at that moment, while the world still has no Orbullom, the roll is made, and the same spawner lets this go instead.
	/// </summary>
	public sealed class OrbullomStars : GlobalProjectile
	{
		public const int OneIn = 100;
		/// <summary>Decompiled: how long the spawner waits.</summary>
		private const float Waits = 180f;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => entity.type == ProjectileID.FallingStarSpawner;

		public override bool PreAI(Projectile projectile) {
			if (Main.netMode == NetmodeID.MultiplayerClient || projectile.owner != Main.myPlayer || Main.dayTime && !Main.remixWorld || projectile.ai[0] + Main.desiredWorldEventsUpdateRate < Waits
				|| !OrbullomStar.MayFall() || !Main.rand.NextBool(OneIn)) {
				return true;
			}
			if (!OrbullomStar.LetGo(projectile)) {
				return true;
			}
			projectile.Kill();
			return false;
		}
	}

	/// <summary>
	/// The Orbullom on its way into the world. It falls as a star does, with a longer light behind it, and lies where it lands under a pillar of light that can be seen from
	/// far off. Whoever comes to it, with room in their bags, has it. Like the stars it is gone by morning; the world has no Orbullom yet then, and another can fall some
	/// other night: it is only the world's one once somebody holds it (an item on the ground would be claimed for the world at once, <see cref="ArtifactSystem"/>, and lost
	/// for good with the first restart). Everybody is told which way it went.
	/// <para>The server decides; <c>ai[0]</c> is the <see cref="Stage"/>, <c>ai[1]</c> its clock.</para>
	/// </summary>
	public sealed class OrbullomStar : CogpunkProjectile
	{
		public enum Stage { Falls, Lies, Fades }

		public const int FadeTicks = 70, Size = 28;
		/// <summary>How near somebody has to come, px.</summary>
		public const float Reach = 60f;

		private static Asset<Texture2D> halo;
		private float gone;                                        // clients: how much of it has faded

		public Stage Now => (Stage)Math.Clamp((int)Projectile.ai[0], 0, 2);

		public override void Load() {
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			halo = null;
		}

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Orbullom.Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 22;
			ProjectileID.Sets.TrailingMode[Type] = 0;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1800;       // its pillar is seen when it isn't
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = Size;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;                            // out of whatever it starts in first, as vanilla's star
			Projectile.ignoreWater = true;
			Projectile.timeLeft = 600;
			Projectile.aiStyle = -1;
			Projectile.netImportant = true;                            // whoever joins hears of it; it isn't the one to make room for another
		}

		/// <summary>Whether this world may still get one: it has none, and none is on its way.</summary>
		public static bool MayFall() {
			if (!ArtifactSystem.Available(ModContent.ItemType<Orbullom>())) {
				return false;
			}
			int type = ModContent.ProjectileType<OrbullomStar>();
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == type) {
					return false;
				}
			}
			return true;
		}

		/// <summary>Server or singleplayer: from <paramref name="spawner"/>, the way its star would have gone (decompiled <c>AI_148_StarSpawner</c>).</summary>
		public static bool LetGo(Projectile spawner) {
			Vector2 velocity = spawner.velocity;
			int near = (int)spawner.ai[1];
			if (near >= 0 && near < Main.maxPlayers && Main.player[near].active) {
				velocity.X = Math.Abs(velocity.X * 0.35f) * (spawner.Center.X < Main.player[near].Center.X ? 1f : -1f);
			}
			if (!SafeSpawn.TryNewProjectile(spawner.GetSource_FromThis(), spawner.Center, velocity, ModContent.ProjectileType<OrbullomStar>(), 0, 0f, out _, Main.myPlayer)) {
				return false;
			}
			float share = spawner.Center.X / (Main.maxTilesX * 16f);
			string key = "Mods.Cogpunk.Artifacts.OrbullomFalls" + (share < 1f / 3f ? "West" : share > 2f / 3f ? "East" : "Middle");
			Color colour = new(120, 230, 180);
			if (Main.netMode == NetmodeID.Server) {
				ChatHelper.BroadcastChatMessage(NetworkText.FromKey(key), colour);
			}
			else {
				Main.NewText(Language.GetTextValue(key), colour);
			}
			return true;
		}

		public override void AI() {
			Projectile.timeLeft = 600;
			MathSafety.Sanitize(ref Projectile.velocity);
			bool decides = Main.netMode != NetmodeID.MultiplayerClient, night = !Main.dayTime || Main.remixWorld;
			switch (Now) {
				case Stage.Falls:
					if (!Projectile.tileCollide && !Collision.SolidCollision(Projectile.position, Projectile.width, Projectile.height)) {
						Projectile.tileCollide = true;
					}
					if (decides && (!night || Projectile.velocity.LengthSquared() < 1f || !TileSafety.InWorld((int)(Projectile.Center.X / 16f), (int)(Projectile.Center.Y / 16f), 12))) {
						Turn(Stage.Fades);
					}
					break;
				case Stage.Lies:
					Projectile.velocity = Vector2.Zero;
					Projectile.tileCollide = false;
					Projectile.ai[1]++;
					if (decides) {
						if (!night || !ArtifactSystem.Available(ModContent.ItemType<Orbullom>())) {
							Turn(Stage.Fades);
						}
						else if (Projectile.ai[1] > 30f) {
							Give();
						}
					}
					break;
				default:
					Projectile.velocity *= 0.9f;
					Projectile.tileCollide = false;
					if (++Projectile.ai[1] >= FadeTicks) {
						Projectile.Kill();
						return;
					}
					break;
			}
			if (!Main.dedServ) {
				Show();
			}
		}

		private void Turn(Stage to) {
			Projectile.ai[0] = (float)to;
			Projectile.ai[1] = 0f;
			Projectile.netUpdate = true;
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Now == Stage.Falls) {
				Turn(Stage.Lies);
			}
			Projectile.velocity = Vector2.Zero;
			return false;
		}

		/// <summary>Server or singleplayer: to the first who has come to it, if they can carry it.</summary>
		private void Give() {
			int type = ModContent.ItemType<Orbullom>();
			foreach (Player player in Main.ActivePlayers) {
				if (player.dead || player.ghost || Vector2.DistanceSquared(player.Center, Projectile.Center) > Reach * Reach || !player.ItemSpace(ContentSamples.ItemsByType[type]).CanTakeItemToPersonalInventory) {
					continue;
				}
				if (SafeSpawn.TryNewItem(Projectile.GetSource_FromThis(), player.Hitbox, type, 1, out _)) {
					ArtifactSystem.MarkDropped(type);
					Projectile.Kill();
				}
				return;
			}
		}

		// --- clients ---

		private void Show() {
			gone = Now == Stage.Fades ? MathHelper.Clamp(Projectile.ai[1] / FadeTicks, 0f, 1f) : 0f;
			if (Projectile.localAI[0] != Projectile.ai[0] + 1f) {
				bool first = Projectile.localAI[0] == 0f;
				Projectile.localAI[0] = Projectile.ai[0] + 1f;
				if (Now == Stage.Falls) {
					SoundEngine.PlaySound(SoundID.Item9 with { Pitch = -0.5f, Volume = 1f }, Projectile.Center);
				}
				else if (Now == Stage.Lies && !first) {
					Land();
				}
			}
			float k = (0.8f + 0.2f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3f)) * (1f - gone);
			Lighting.AddLight(Projectile.Center, 0.3f * k, 1.1f * k, 0.8f * k);
			if (!Main.rand.NextBool(Now == Stage.Falls ? 1 : 4) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (SafeSpawn.TryNewDust(Projectile.position, Size, Size, Main.rand.NextBool(3) ? DustID.GemAmethyst : DustID.GemEmerald, out Dust d)) {
				d.velocity = Now == Stage.Falls ? Projectile.velocity * -0.12f + Main.rand.NextVector2Circular(1f, 1f) : new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), -Main.rand.NextFloat(0.8f, 2.4f));
				d.noGravity = true;
				d.scale = Main.rand.NextFloat(0.8f, 1.4f);
			}
		}

		private void Land() {
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.3f, Volume = 0.8f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.2f, Volume = 0.9f }, Projectile.Center);
			if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 7f, 8f, 20, 1100f, "Cogpunk:Orbullom"));
			}
			for (int k = 0; k < 40 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center, 0, 0, k % 3 == 0 ? DustID.GemAmethyst : DustID.GemEmerald, out Dust d)) {
					d.velocity = (MathHelper.TwoPi * k / 40f).ToRotationVector2() * new Vector2(7f, 3.2f) + new Vector2(0f, -1.6f);
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(1.1f, 1.7f);
				}
			}
			for (int k = 0; k < 10; k++) {
				SafeSpawn.TryTileDust((int)(Projectile.Center.X / 16f) + Main.rand.Next(-2, 3), (int)((Projectile.Bottom.Y + 6f) / 16f));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float seen = 1f - gone, time = Main.GlobalTimeWrappedHourly;
			bool lies = Now != Stage.Falls;
			Vector2 middle = Projectile.Center - Main.screenPosition + (lies ? new Vector2(0f, -10f + MathF.Round(MathF.Sin(time * 2f) * 1.5f) * 2f) : Vector2.Zero);
			if (halo?.IsLoaded == true) {
				Vector2 origin = halo.Size() * 0.5f;
				float unit = 1f / halo.Width();
				if (lies) {                                           // the pillar over it
					float beat = 0.85f + 0.15f * MathF.Sin(time * 2.3f), up = MathHelper.Clamp(Now == Stage.Lies ? Projectile.ai[1] / 40f : 1f, 0f, 1f);
					Vector2 high = new(0f, -780f * up);
					Main.EntitySpriteDraw(halo.Value, middle + high, null, new Color(30, 170, 120, 0) * (0.34f * beat * seen), 0f, origin, new Vector2(110f * unit, 1900f * up * unit), SpriteEffects.None);
					Main.EntitySpriteDraw(halo.Value, middle + high, null, new Color(170, 255, 215, 0) * (0.42f * beat * seen), 0f, origin, new Vector2(30f * unit, 1800f * up * unit), SpriteEffects.None);
				}
				else {
					for (int k = Projectile.oldPos.Length - 1; k >= 0; k--) {
						if (Projectile.oldPos[k] == Vector2.Zero) {
							continue;
						}
						float p = 1f - (k + 1f) / (Projectile.oldPos.Length + 1f);
						Color tint = Color.Lerp(new Color(110, 50, 200, 0), new Color(60, 230, 160, 0), p) * (0.50f * p);
						Main.EntitySpriteDraw(halo.Value, Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, null, tint, 0f, origin, (14f + 46f * p) * unit, SpriteEffects.None);
					}
				}
				Main.EntitySpriteDraw(halo.Value, middle, null, new Color(40, 200, 140, 0) * (0.70f * seen), 0f, origin, 120f * unit, SpriteEffects.None);
				Main.EntitySpriteDraw(halo.Value, middle, null, new Color(110, 60, 210, 0) * (0.35f * seen), 0f, origin, 190f * unit, SpriteEffects.None);
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int cell = texture.Height / Orbullom.Frames;
			Rectangle source = new(0, (int)(time * 60f / Orbullom.FrameTicks) % Orbullom.Frames * cell, texture.Width, cell - 2);
			Main.EntitySpriteDraw(texture, middle, source, Color.White * seen, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}
}

using System;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameInput;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Summons
{
	/// <summary>The Jade Nova's key (user: "has to choose button on mod controll config"): a mod keybind with no default ("None" is
	/// never pressed, as the Mechactus Core's), so it does nothing until the player binds it in Settings &gt; Controls.</summary>
	public sealed class JadeNovaSystem : ModSystem
	{
		public const string Unbound = "None";

		public static ModKeybind Key { get; private set; }

		public override void Load() {
			Key = KeybindLoader.RegisterKeybind(Mod, "JadeNova", Unbound);
		}

		public override void Unload() {
			Key = null;
		}
	}

	/// <summary>
	/// The Jade Nova (0.34.0; user, 2026-12-10: "gives the player a skill (has to choose button on mod controll config) that makes a
	/// quick jade aura explosion (ensure cool shader effect) arround it (same range as the elite enemies auras) instantly
	/// petrifiyng enemies and bosses (bypasses petrification cooldown), it should have a 120 seconds cooldown, it should only work
	/// while the player has a jade summon"). On the owner's client: the node researched, a jade summon out (the Jade Coin's
	/// counters), not recharging, alive: a <see cref="JadeNovaBurst"/> at the player (a player projectile: vanilla syncs it, and
	/// the server's copy does the petrifying) and <see cref="JadeNovaCooldown"/> for <see cref="ResearchNodes.JadeNovaCooldownTicks"/>.
	/// Pressed without a jade summon, it says so over the player (at most once a second).
	/// </summary>
	public sealed class JadeNovaPlayer : ModPlayer
	{
		private int hintTicks;

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (JadeNovaSystem.Key?.JustPressed == true) {
				TryNova();
			}
		}

		public override void PostUpdate() {
			if (hintTicks > 0) {
				hintTicks--;
			}
		}

		private void TryNova() {
			if (Player.whoAmI != Main.myPlayer || Player.dead || Player.CCed || Mechanist.Parry.ParryPlayer.Guarding(Player)
				|| !Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.JadeNova)) {
				return;
			}
			if (Player.HasBuff(ModContent.BuffType<JadeNovaCooldown>())) {
				Hint("Mods.Cogpunk.JadeNova.Recharging");
				return;
			}
			if (Player.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()] <= 0) {
				Hint("Mods.Cogpunk.JadeNova.NoSummon");
				return;
			}
			if (SafeSpawn.TryNewProjectile(Player.GetSource_Misc("Cogpunk:JadeNova"), Player.Center, Vector2.Zero, ModContent.ProjectileType<JadeNovaBurst>(),
				0, 0f, out _, Player.whoAmI, critical: true)) {
				Player.AddBuff(ModContent.BuffType<JadeNovaCooldown>(), ResearchNodes.JadeNovaCooldownTicks);
			}
		}

		private void Hint(string key) {
			if (hintTicks > 0 || Main.dedServ) {
				return;
			}
			hintTicks = 60;
			CombatText.NewText(Player.getRect(), new Color(150, 230, 180), Language.GetTextValue(key));
		}
	}

	/// <summary>The Jade Nova recharging: kept through death (vanilla clears other buffs on death) and saved with the character.</summary>
	public class JadeNovaCooldown : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// The Jade Nova's burst: a jade shockwave out to <see cref="Radius"/> (the elites' aura's reach, <see
	/// cref="Elites.EliteEffects.AuraRadius"/>: 20 tiles) over <see cref="Life"/> ticks, from where it was cast. Its front is the
	/// shader's (<c>Assets/Effects/JadeNova</c>: <see cref="Front"/> is the same easing), and every enemy it reaches turns to jade
	/// on the server (or in singleplayer) at once, past any ward (<see cref="JadeCurseNPC.ForcePetrify"/>; a body once). Deals no
	/// damage. Clients: a chime and a burst of jade as it is cast, a small punch of the caster's camera (behind Screen Shake), the
	/// shader's quad in its own additive batch (vanilla's projectile batch restored after); with no shader, a ring of jade dust.
	/// </summary>
	public class JadeNovaBurst : CogpunkProjectile
	{
		public const int Life = 36;
		public const float Margin = 8f;
		public static readonly Color Jade = new(96, 214, 150);
		private static Asset<Effect> shader;
		private bool[] reached;

		public static float Radius => Elites.EliteEffects.AuraRadius;

		public override string Texture => "Cogpunk/Content/Research/Summons/JadeCoin";

		private int Age => Life - Projectile.timeLeft;

		/// <summary>0.1: the front's reach at <paramref name="t"/> of the burst (the shader's <c>Ease(t * 1.15)</c>).</summary>
		public static float Front(float t) {
			float v = 1f - MathHelper.Clamp(t * 1.15f, 0f, 1f);
			return 1f - v * v * v;
		}

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 720;
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/JadeNova")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/JadeNova");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.damage = 0;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		public override bool? CanCutTiles() => false;

		public override bool ShouldUpdatePosition() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				if (!Main.dedServ) {
					Cast();
				}
			}
			if (!Main.dedServ) {
				float glow = 1f - Age / (float)Life;
				Lighting.AddLight(Projectile.Center, 0.25f * glow, 0.8f * glow, 0.5f * glow);
			}
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			reached ??= new bool[Main.maxNPCs];
			float front = Radius * Front(Age / (float)Life) + 8f;
			float frontSq = front * front;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (reached[npc.whoAmI] || npc.friendly || npc.townNPC || npc.CountsAsACritter || npc.immortal || npc.lifeMax <= 5) {
					continue;
				}
				Vector2 nearest = Vector2.Clamp(Projectile.Center, npc.TopLeft, npc.BottomRight);
				if (Vector2.DistanceSquared(nearest, Projectile.Center) <= frontSq) {
					reached[npc.whoAmI] = true;
					JadeCurseNPC.ForcePetrify(npc);
				}
			}
		}

		/// <summary>Clients, as it is cast: the chime and crack, a burst of jade, the caster's camera punched a little.</summary>
		private void Cast() {
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.45f, Volume = 0.9f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.6f, Volume = 0.8f }, Projectile.Center);
			if (CogpunkClientConfig.RollEffect()) {
				int count = shader?.IsLoaded == true ? 24 : 48;
				for (int k = 0; k < count; k++) {
					float angle = k * MathHelper.TwoPi / count;
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, DustID.GemEmerald, out Dust d)) {
						d.noGravity = true;
						d.velocity = angle.ToRotationVector2() * (shader?.IsLoaded == true ? Main.rand.NextFloat(3f, 7f) : 9f);
						d.scale = 1.3f;
					}
				}
			}
			if (Projectile.owner == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 4f, 9f, 18, 1000f, "Cogpunk:JadeNova"));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (shader?.IsLoaded != true) {
				return false;
			}
			Effect fx = shader.Value;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			float quad = (Radius + Margin) * 2f;
			fx.Parameters["uProgress"]?.SetValue(MathHelper.Clamp(Age / (float)Life, 0f, 1f));
			fx.Parameters["uRadius"]?.SetValue(Radius);
			fx.Parameters["uQuad"]?.SetValue(quad);
			fx.Parameters["uSeed"]?.SetValue(Projectile.identity * 0.37f % MathHelper.TwoPi);
			fx.Parameters["uCalm"]?.SetValue(calm ? 1f : 0f);
			Vector2 at = Projectile.Center - Main.screenPosition;
			SpriteBatch sb = Main.spriteBatch;
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				// the whole texture over a destination rectangle: texture coordinates 0..1 across the quad, on the 2 px grid
				int side = (int)quad, left = (int)MathF.Round((at.X - quad * 0.5f) / 2f) * 2, top = (int)MathF.Round((at.Y - quad * 0.5f) / 2f) * 2;
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(left, top, side, side), Jade);
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
			return false;
		}
	}
}

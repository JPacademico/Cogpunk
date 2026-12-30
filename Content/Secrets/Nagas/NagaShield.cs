using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// A Naga Mage's lightning shield (0.37.0, user: "shield other enemies (can only be used one) with a lightning shield that adds
	/// 80 contact damage to the enemy and a 700 health shield").
	/// <para>A bubble NPC round its ally: <see cref="Life"/> life of its own (Expert; projectile-like, so the modes are scaled
	/// here), no defense, no loot, never elite or in the bestiary. Every side keeps it on the ally (its index and type in
	/// <c>ai[0]</c>/<c>ai[1]</c>, synced), its box the ally's grown by <see cref="Margin"/>, so every hit meant for the ally meets
	/// the shield: while it stands the ally can't be hit (<see cref="NagaShieldGuard"/>). The ally keeps its own touch and
	/// everything it does (a Raider's poison), <see cref="ExtraContact"/> (Expert) harder; an ally with no touch of its own (a
	/// Mage) gets the bubble's: <see cref="ExtraContact"/>. It goes when it breaks or the ally dies.</para>
	/// <para>Drawn over the players (vanilla's over-players NPC layer) through the storm shader's Shield technique
	/// (<c>Assets/Effects/NagaStorm</c>): a film with lightning crawling over it, banded, flaring where it is hit.</para>
	/// </summary>
	public sealed class NagaShield : CogpunkNPC
	{
		public const int Life = 900;                        // Expert: "a 700 health shield"; 0.94.0: grown with the nagas (NagaMage.Life)
		public const int ExtraContact = 92;                 // Expert: "adds 80 contact damage to the enemy"; as above
		public const int Margin = 12;
		public const int FlashTicks = 14;

		public override string Texture => "Terraria/Images/MagicPixel";

		private ref float Ally => ref NPC.ai[0];
		private ref float AllyType => ref NPC.ai[1];
		private ref float Age => ref NPC.localAI[0];
		private ref float Flash => ref NPC.localAI[1];

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricTouch[Type] = true;
			NPCID.Sets.ProjectileNPC[Type] = true;
			NPCID.Sets.ImmuneToAllBuffs[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
		}

		public override void SetDefaults() {
			NPC.width = 48;
			NPC.height = 48;
			NPC.lifeMax = NagaBarrier.ScaledLife(Life);
			NPC.life = NPC.lifeMax;
			NPC.damage = 0;
			NPC.defense = 0;
			NPC.knockBackResist = 0f;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.aiStyle = -1;
			NPC.value = 0f;
			NPC.npcSlots = 0f;
			NPC.HitSound = SoundID.NPCHit53 with { Pitch = 0.4f, Volume = 0.7f };
			NPC.DeathSound = SoundID.Item94 with { Pitch = 0.2f };
		}

		public override bool CheckActive() => false;

		/// <summary><see cref="ExtraContact"/> for the world's mode (Expert's; half in Classic, 1.5x in Master).</summary>
		internal static int ExtraContactScaled() => Math.Max(1, (int)Math.Round(ExtraContact * Main.GameModeInfo.EnemyDamageMultiplier / 2f));

		/// <summary>An enemy a Mage may shield: alive, hostile, not a boss, mini-boss or body part, not a barrier, shield or other
		/// projectile-like NPC, not shielded already.</summary>
		public static bool CanGuard(NPC npc) {
			return npc.active && npc.life > 0 && !npc.friendly && !npc.townNPC && !npc.dontTakeDamage && npc.lifeMax >= 100
				&& !NPCID.Sets.ProjectileNPC[npc.type] && !NPCID.Sets.CountsAsCritter[npc.type] && !CogpunkSets.IsBossOrMiniboss(npc)
				&& (npc.realLife < 0 || npc.realLife == npc.whoAmI) && !NagaShieldGuard.Guarded(npc.whoAmI);
		}

		/// <summary>Server: a shield round <paramref name="ally"/>.</summary>
		public static bool TryRaise(NPC mage, NPC ally) {
			if (!CanGuard(ally)) {
				return false;
			}
			int type = ModContent.NPCType<NagaShield>(), x = (int)ally.Center.X, y = (int)ally.Bottom.Y + Margin;
			for (int k = ally.whoAmI + 1; k < Main.maxNPCs; k++) {
				if (!Main.npc[k].active) {                             // a slot after the ally's: it moves after the ally each tick
					return SafeSpawn.TryNewNPC(mage.GetSource_FromAI(), x, y, type, out _, k, ally.whoAmI, ally.type);
				}
			}
			return SafeSpawn.TryNewNPC(mage.GetSource_FromAI(), x, y, type, out _, 0, ally.whoAmI, ally.type);
		}

		private NPC Protected() {
			int i = (int)Ally;
			if (i < 0 || i >= Main.maxNPCs) {
				return null;
			}
			NPC ally = Main.npc[i];
			return ally.active && ally.life > 0 && ally.type == (int)AllyType ? ally : null;
		}

		public override void AI() {
			NPC ally = Protected();
			if (ally == null) {
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					NPC.active = false;
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
					}
				}
				return;
			}
			NPC.width = ally.width + Margin * 2;
			NPC.height = ally.height + Margin * 2;
			NPC.Center = ally.Center;
			NPC.velocity = Vector2.Zero;                      // placed on the ally every tick: a velocity would carry it a tick ahead
			NPC.direction = NPC.spriteDirection = ally.direction;
			NPC.damage = ally.damage > 0 ? 0 : ExtraContactScaled();   // the ally's own touch is raised instead (NagaShieldGuard)
			NagaShieldGuard.Guard(ally.whoAmI);
			Age++;
			if (Flash > 0f) {
				Flash--;
			}
			if (Age == 1f && !Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.3f, Volume = 0.7f }, NPC.Center);
				NagaEffects.Sparks(NPC.Center, 14, 4f);
			}
			if (!Main.dedServ) {
				Lighting.AddLight(NPC.Center, 0.2f, 0.55f, 0.6f);
				if (Main.rand.NextBool(8)) {
					NagaEffects.Sparks(NPC.Center + Main.rand.NextVector2CircularEdge(NPC.width * 0.5f, NPC.height * 0.5f), 1, 1f);
				}
			}
		}

		/// <summary>Over the players and the ally (vanilla's over-players NPC layer).</summary>
		public override void DrawBehind(int index) {
			Main.instance.DrawCacheNPCsOverPlayers.Add(index);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			Flash = FlashTicks;
			if (Main.dedServ) {
				return;
			}
			NagaEffects.Sparks(NPC.Center, NPC.life > 0 ? 3 : 24, NPC.life > 0 ? 2.5f : 6f);
		}

		/// <summary>The bubble's size round a shield box (the ally's box grown by <see cref="Margin"/>): wider and taller than the
		/// box by a share of the ally, so the sprite (a Naga's hood and tail reach past its hitbox) sits inside it.</summary>
		internal static int BubbleWidth(int box) => (box + 16 + (box - Margin * 2) / 2) & ~1;

		internal static int BubbleHeight(int box) => (box + 16 + (box - Margin * 2) / 4) & ~1;

		/// <summary>The bubble through the storm shader (vanilla's NPC batch restored exactly after, decompiled <c>Main.DoDraw</c>:
		/// Deferred, AlphaBlend, <c>DefaultSamplerState</c>, no depth, <c>Rasterizer</c>, <c>Transform</c>); a banded ring without it.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			Vector2 at = NPC.Center - screenPos;
			int w = BubbleWidth(NPC.width), h = BubbleHeight(NPC.height);
			NPC ally = Protected();
			if (ally != null && NagaSystem.IsNaga(ally.type)) {
				// 0.37.2: round a Naga's whole sprite (its hood and tail reach well past its hitbox): the ellipse its art generator
				// measured over every frame, mirrored when it faces right (the art faces left)
				float sx = ally.spriteDirection == 1 ? -1f : 1f;
				at = ally.Bottom + new Vector2(NagaRigData.BubbleX * sx, NagaRigData.BubbleY + ally.gfxOffY) - screenPos;
				w = NagaRigData.BubbleWidth;
				h = NagaRigData.BubbleHeight;
			}
			Rectangle dest = new((int)MathF.Round(at.X - w * 0.5f) & ~1, (int)MathF.Round(at.Y - h * 0.5f) & ~1, w, h);
			float fadeIn = Math.Min(1f, Age / 16f);
			float flash = MathHelper.Clamp(Flash / FlashTicks, 0f, 1f);
			Microsoft.Xna.Framework.Graphics.Effect fx = NagaSystem.Storm?.IsLoaded == true ? NagaSystem.Storm.Value : null;
			if (fx == null) {
				Texture2D px = TextureAssets.MagicPixel.Value;
				Color rim = new Color(150, 240, 225, 0) * (0.5f * fadeIn + 0.5f * flash);
				spriteBatch.Draw(px, new Rectangle(dest.X, dest.Y, dest.Width, 2), rim);
				spriteBatch.Draw(px, new Rectangle(dest.X, dest.Bottom - 2, dest.Width, 2), rim);
				spriteBatch.Draw(px, new Rectangle(dest.X, dest.Y, 2, dest.Height), rim);
				spriteBatch.Draw(px, new Rectangle(dest.Right - 2, dest.Y, 2, dest.Height), rim);
				return false;
			}
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			fx.CurrentTechnique = fx.Techniques["Shield"];
			fx.Parameters["uTime"]?.SetValue(calm ? 0f : Main.GlobalTimeWrappedHourly + NPC.whoAmI * 1.7f);
			fx.Parameters["uSize"]?.SetValue(new Vector2(w, h));
			fx.Parameters["uFlash"]?.SetValue(flash * (calm ? 0.5f : 1f));
			fx.Parameters["uFade"]?.SetValue(fadeIn * (0.6f + 0.4f * NPC.life / (float)Math.Max(1, NPC.lifeMax)));
			spriteBatch.End();
			spriteBatch.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				spriteBatch.Draw(TextureAssets.MagicPixel.Value, dest, NagaEffects.Storm);
			}
			finally {
				spriteBatch.End();
				spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
			return false;
		}
	}

	/// <summary>
	/// Who is under a shield: every side marks the ally each tick the shield's AI runs (<see cref="Guard"/>), and the mark holds
	/// for that tick and the next. A guarded NPC can't be hit by a weapon, a projectile or a friendly NPC, and its touch deals
	/// <see cref="NagaShield.ExtraContact"/> more (where the hit is worked out: the touched player's client).
	/// </summary>
	public sealed class NagaShieldGuard : GlobalNPC
	{
		private static readonly uint[] guardedUntil = new uint[Main.maxNPCs];

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		internal static void Guard(int index) {
			if (index >= 0 && index < guardedUntil.Length) {
				guardedUntil[index] = Main.GameUpdateCount + 1;
			}
		}

		internal static bool Guarded(int index) => index >= 0 && index < guardedUntil.Length && guardedUntil[index] >= Main.GameUpdateCount
			&& guardedUntil[index] != 0;

		internal static void Clear() => Array.Clear(guardedUntil);

		public override bool? CanBeHitByItem(NPC npc, Player player, Item item) => Guarded(npc.whoAmI) ? false : null;

		public override bool? CanBeHitByProjectile(NPC npc, Projectile projectile) => Guarded(npc.whoAmI) ? false : null;

		public override bool CanBeHitByNPC(NPC npc, NPC attacker) => !Guarded(npc.whoAmI);

		public override void ModifyHitPlayer(NPC npc, Player target, ref Player.HurtModifiers modifiers) {
			if (Guarded(npc.whoAmI)) {
				modifiers.SourceDamage.Flat += NagaShield.ExtraContactScaled();
			}
		}
	}

	/// <summary>The guard marks don't outlive the world.</summary>
	public sealed class NagaShieldGuardSystem : ModSystem
	{
		public override void SetStaticDefaults() => ElectricCharge.LiveWhile(static npc => NagaShieldGuard.Guarded(npc.whoAmI));      // the shield's lightning is on its touch, too

		public override void ClearWorld() => NagaShieldGuard.Clear();
	}
}

using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.GameContent.UI.BigProgressBar;
using Terraria.ModLoader;

namespace Cogpunk.Core.UI
{
	/// <summary>What a boss can tell its Cogpunk boss bar. Both members are optional.</summary>
	public interface IBossBarInfo
	{
		/// <summary>The bar stays hidden, for example during an intro before the boss shows himself.</summary>
		bool HideBossBar => false;

		/// <summary>A shield over the life: the bar shows it as steam over the fluid, with its numbers instead of the life's.</summary>
		bool TryGetBossBarShield(out float shield, out float shieldMax) {
			shield = shieldMax = 0f;
			return false;
		}
	}

	/// <summary>
	/// Cogpunk's boss health bars (0.47.0, user, 2026-12-16: "make custom stylized health bars for the mod bosses (like some mods
	/// do). Not convoluted."). The design is shared: a brass gauge round the boss's head icon, riveted rails with notches at the
	/// quarters, a brass end cap with a gem, and the fluid in the boss's own colour (art/ui/make_boss_bars.py). Each boss has a
	/// sealed subclass whose texture is its colours (<c>Content/Bosses/BossBars</c>), set as <c>NPC.BossBar</c> in its SetDefaults.
	/// <para>tModLoader draws it with its own fancy bar from the texture (516 x 348 in vanilla's layout; decompiled
	/// <c>BossBarLoader.DrawFancyBar_TML</c>), so the health numbers option and other mods' boss bar styles keep working. This class
	/// only supplies the icon (the boss's head; vanilla's fallback would be the Guide's), the life, and an optional shield or hidden
	/// state from <see cref="IBossBarInfo"/>. Client-side UI only, no allocation.</para>
	/// </summary>
	public abstract class CogpunkBossBar : ModBossBar
	{
		private int headIndex = -1;

		public override Asset<Texture2D> GetIconTexture(ref Rectangle? iconFrame) {
			if (headIndex >= 0 && headIndex < TextureAssets.NpcHeadBoss.Length && TextureAssets.NpcHeadBoss[headIndex] != null) {
				return TextureAssets.NpcHeadBoss[headIndex];
			}
			iconFrame = new Rectangle(0, 0, 1, 1);
			return TextureAssets.MagicPixel;                       // no head to show: drawn transparent (PreDraw)
		}

		public override bool? ModifyInfo(ref BigProgressBarInfo info, ref float life, ref float lifeMax, ref float shield, ref float shieldMax) {
			int i = info.npcIndexToAimAt;
			if (i < 0 || i >= Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[i];
			if (!npc.active || npc.lifeMax <= 0) {
				return false;
			}
			IBossBarInfo boss = npc.ModNPC as IBossBarInfo;
			if (boss != null && boss.HideBossBar) {
				return false;
			}
			int head = npc.GetBossHeadTextureIndex();
			if (head >= 0) {
				headIndex = head;
			}
			life = Utils.Clamp(npc.life, 0, npc.lifeMax);
			lifeMax = npc.lifeMax;
			shield = shieldMax = 0f;
			if (boss != null && boss.TryGetBossBarShield(out float now, out float max) && max > 0f && float.IsFinite(now)) {
				shield = Utils.Clamp(now, 0f, max);
				shieldMax = max;
			}
			return true;
		}

		public override bool PreDraw(SpriteBatch spriteBatch, NPC npc, ref BossBarDrawParams drawParams) {
			if (headIndex < 0) {
				drawParams.IconColor = Color.Transparent;
			}
			return true;
		}
	}
}

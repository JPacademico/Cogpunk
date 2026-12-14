using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Core.Combat;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Weapons
{
	/// <summary>
	/// The Tetanus lance, a held projectile: the moveset lives in <see cref="ChargedLanceProjectile"/> since 0.38.0 (the Stingspear
	/// shares it); this lance is <see cref="Tetanus"/>'s, reaches <see cref="Tetanus.ReachTiles"/> tiles and every hit inflicts <see
	/// cref="TetanusDebuff"/>. Its glow (needle edge, rust cracks) and the lunge's flash are <c>TetanusProjectile_Glow</c> and
	/// <c>TetanusFlash</c>.
	/// </summary>
	public class TetanusProjectile : ChargedLanceProjectile
	{
		private static Asset<Texture2D> glow;
		private static Asset<Texture2D> flash;

		protected override int LanceItemType => ModContent.ItemType<Tetanus>();
		protected override float ReachTiles => Tetanus.ReachTiles;
		protected override int ChargeStepTicks => Tetanus.ChargeStepTicks;
		protected override int ChargeStepPercent => Tetanus.ChargeStepPercent;
		protected override int MaxChargeSteps => Tetanus.MaxChargeSteps;
		protected override Asset<Texture2D> Glow => glow;
		protected override Asset<Texture2D> Flash => flash;

		public override void SetStaticDefaults() {
			glow = TryRequest("Cogpunk/Content/Bosses/TrashTr0m/Weapons/TetanusProjectile_Glow");
			flash = TryRequest("Cogpunk/Content/Bosses/TrashTr0m/Weapons/TetanusFlash");
		}

		public override void Unload() {
			glow = null;
			flash = null;
		}

		protected override void OnLanceHit(NPC target, NPC.HitInfo hit, int damageDone) {
			target.AddBuff(ModContent.BuffType<TetanusDebuff>(), Tetanus.DebuffTicks);
		}
	}
}

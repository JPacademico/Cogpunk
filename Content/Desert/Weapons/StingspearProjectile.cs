using Cogpunk.Content.Desert.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The Stingspear's lance (<see cref="ChargedLanceProjectile"/>): every hit poisons (<see cref="DeathstingPlayer.Poison"/>); a
	/// target touched by the point (<see cref="ChargedLanceProjectile.TipHit"/>) takes +<see cref="Stingspear.TipBonusPercent"/>%,
	/// marked by a jade glint and a sharper sound. Its glow (the sting's jade venom) is <c>StingspearProjectile_Glow</c>; the
	/// lunge's flash is the Tetanus's ring.
	/// </summary>
	public class StingspearProjectile : ChargedLanceProjectile
	{
		private static Asset<Texture2D> glow, flash;

		protected override int LanceItemType => ModContent.ItemType<Stingspear>();
		protected override float ReachTiles => Stingspear.ReachTiles;
		protected override int ChargeStepTicks => Stingspear.ChargeStepTicks;
		protected override int ChargeStepPercent => Stingspear.ChargeStepPercent;
		protected override int MaxChargeSteps => Stingspear.MaxChargeSteps;
		protected override Asset<Texture2D> Glow => glow;
		protected override Asset<Texture2D> Flash => flash;
		protected override int MoteDust => DustID.GemEmerald;
		protected override int StepDust => DustID.Enchanted_Gold;
		protected override int FullDust => DustID.GreenTorch;
		protected override int HitDustA => DustID.GemEmerald;
		protected override int HitDustB => DustID.Copper;

		public override void SetStaticDefaults() {
			glow = TryRequest("Cogpunk/Content/Desert/Weapons/StingspearProjectile_Glow");
			flash = TryRequest("Cogpunk/Content/Bosses/TrashTr0m/Weapons/TetanusFlash");
		}

		public override void Unload() {
			glow = flash = null;
		}

		protected override void ModifyLanceHit(NPC target, ref NPC.HitModifiers modifiers) {
			if (TipHit(target)) {
				modifiers.SourceDamage *= 1f + Stingspear.TipBonusPercent / 100f;
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item153 with { Pitch = 0.5f, Volume = 0.6f, MaxInstances = 3 }, TipWorld);   // the sting's crack
					for (int i = 0; i < 6; i++) {
						if (SafeSpawn.TryNewDust(TipWorld - new Vector2(3f), 6, 6, DustID.GemEmerald, out Dust d)) {
							d.velocity = Main.rand.NextVector2CircularEdge(2.2f, 2.2f);
							d.noGravity = true;
							d.scale = 0.9f;
						}
					}
				}
			}
		}

		protected override void OnLanceHit(NPC target, NPC.HitInfo hit, int damageDone) {
			DeathstingPlayer.Poison(target, Stingspear.PoisonTicks);
		}
	}
}

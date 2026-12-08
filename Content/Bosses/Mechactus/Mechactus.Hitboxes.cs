using System;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.Mechactus.MechactusRigData;

namespace Cogpunk.Content.Bosses.Mechactus
{
	/// <summary>
	/// Hitboxes that follow the art (the boss-fight rule, as Trash-Tr0m's). The NPC rectangle is the broad phase; the
	/// narrow phase is the generator's silhouette strips: <see cref="R.BodyHit"/> (vertical strips of each body frame)
	/// and <see cref="R.FarGunHit"/> / <see cref="R.NearGunHit"/> (boxes along each Cak-ti minigun at every aim), placed
	/// for the pose and the aims of this tick (synced state only, so every side agrees).
	/// <list type="bullet">
	/// <item>Contact damage (<see cref="ModifyCollisionData"/>): only the body's strips.</item>
	/// <item>Melee swings and projectiles hit the body and both guns where they meet a strip.</item>
	/// </list>
	/// </summary>
	public partial class Mechactus
	{
		private Rectangle Box(short[] boxes, int index, Vector2 origin) {
			int i = index * 4;
			if (i < 0 || i + 3 >= boxes.Length) {
				return Rectangle.Empty;
			}
			int x0 = boxes[i], y0 = boxes[i + 1], x1 = boxes[i + 2], y1 = boxes[i + 3];
			if (x1 <= x0 || y1 <= y0) {
				return Rectangle.Empty;
			}
			bool flip = NPC.spriteDirection == 1;
			float left = flip ? origin.X - x1 : origin.X + x0;
			float right = flip ? origin.X - x0 : origin.X + x1;
			int l = (int)MathF.Round(left), t = (int)MathF.Round(origin.Y + y0);
			return new Rectangle(l, t, (int)MathF.Round(right) - l, (int)MathF.Round(origin.Y + y1) - t);
		}

		private bool TouchesBody(Rectangle box, out Rectangle hit, Projectile projectile = null, Vector2 offset = default) {
			int frame = ClampFrame(BodyFrame());
			Vector2 origin = RigOrigin + offset;
			for (int k = 0; k < R.BodyStrips; k++) {
				hit = Box(R.BodyHit, frame * R.BodyStrips + k, origin);
				if (!hit.IsEmpty && (projectile?.Colliding(box, hit) ?? hit.Intersects(box))) {
					return true;
				}
			}
			hit = Rectangle.Empty;
			return false;
		}

		private bool TouchesGuns(Rectangle box, Projectile projectile = null, Vector2 offset = default) {
			int frame = ClampFrame(BodyFrame());
			if (R.GunsBaked[frame] != 0) {
				return false;                                       // the wreck's guns are part of its body strips
			}
			for (int g = 0; g < 2; g++) {
				bool near = g == 0;
				int index = AimIndex(near, near ? NearAim : FarAim);
				Vector2 pivot = PivotWorld(near) + offset;
				short[] boxes = near ? R.NearGunHit : R.FarGunHit;
				for (int k = 0; k < R.GunStrips; k++) {
					Rectangle hit = Box(boxes, index * R.GunStrips + k, pivot);
					if (!hit.IsEmpty && (projectile?.Colliding(box, hit) ?? hit.Intersects(box))) {
						return true;
					}
				}
			}
			return false;
		}

		/// <summary>True if <paramref name="box"/> meets the body or either gun as drawn now.</summary>
		public bool TouchesSilhouette(Rectangle box) => TouchesBody(box, out _) || TouchesGuns(box);

		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			npcHitbox = TouchesBody(victimHitbox, out Rectangle hit) ? hit : Rectangle.Empty;
			return false;
		}

		public override bool? CanCollideWithPlayerMeleeAttack(Player player, Item item, Rectangle meleeAttackHitbox) {
			return TouchesSilhouette(meleeAttackHitbox);
		}

		public override bool? CanBeHitByProjectile(Projectile projectile) {
			Rectangle attack = projectile.Hitbox;
			if (TouchesBody(attack, out _, projectile, NPC.netOffset) || TouchesGuns(attack, projectile, NPC.netOffset)) {
				return null;
			}
			return false;
		}
	}
}

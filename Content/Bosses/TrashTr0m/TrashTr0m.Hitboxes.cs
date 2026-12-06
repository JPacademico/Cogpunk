using System;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.TrashTr0m.TrashTr0mRigData;

namespace Cogpunk.Content.Bosses.TrashTr0m
{
	/// <summary>
	/// Hitboxes that follow the art. The NPC rectangle covers every body and arm pose for incoming weapon hits.
	/// It is only the broad phase: a hunched, three-quarter body leaves big
	/// empty corners in it (above the head, under the waist). The narrow phase uses the silhouette strips the art
	/// generator measures from every frame (<see cref="R.BodyHit"/>, <see cref="R.NearHit"/>, <see
	/// cref="R.FarHit"/>: vertical strips, each the box of the opaque pixels in it), for the pose the boss is in
	/// right now (<see cref="ResolvePose"/>, synced state only, so the server and every client agree).
	/// <list type="bullet">
	/// <item><b>Contact damage</b> (<see cref="ModifyCollisionData"/>, decompiled <c>NPC.GetMeleeCollisionData</c>:
	/// the player is hit if its hitbox meets the rectangle this returns): the strip the player touches, or an empty
	/// rectangle. Only body strips can deal contact damage.</item>
	/// <item><b>Melee swings</b> (<see cref="CanCollideWithPlayerMeleeAttack"/>, the exact swing rectangle) and
	/// <b>projectiles</b> (<see cref="CanBeHitByProjectile"/>) hit only where they meet a strip. Beams and whips
	/// run their own collision tests against the same strips.</item>
	/// </list>
	/// </summary>
	public partial class TrashTr0m
	{
		/// <summary>World rectangle of strip <paramref name="k"/> of <paramref name="frame"/> (empty if the strip is empty).</summary>
		private Rectangle Strip(short[] boxes, int frame, int strips, int k, Vector2 offset) {
			int i = (frame * strips + k) * 4;
			if (i < 0 || i + 3 >= boxes.Length) {
				return Rectangle.Empty;
			}
			int x0 = boxes[i], y0 = boxes[i + 1], x1 = boxes[i + 2], y1 = boxes[i + 3];
			if (x1 <= x0 || y1 <= y0) {
				return Rectangle.Empty;
			}
			bool flip = NPC.spriteDirection == 1;
			Vector2 topLeft = RigToWorld(flip ? x1 : x0, y0) + offset;
			Vector2 bottomRight = RigToWorld(flip ? x0 : x1, y1) + offset;
			int left = (int)MathF.Round(topLeft.X);
			int top = (int)MathF.Round(topLeft.Y);
			return new Rectangle(left, top, (int)MathF.Round(bottomRight.X) - left, (int)MathF.Round(bottomRight.Y) - top);
		}

		/// <summary>True if <paramref name="box"/> meets the silhouette of the current pose; <paramref name="hit"/> is the strip.</summary>
		public bool TouchesSilhouette(Rectangle box, out Rectangle hit) => TouchesSilhouette(box, out hit, null, Vector2.Zero);

		private bool TouchesSilhouette(Rectangle box, out Rectangle hit, Projectile projectile, Vector2 offset) {
			ResolvePose(out int body, out int arm);
			return TouchesLayer(box, R.BodyHit, body, R.BodyStrips, out hit, projectile, offset)
				|| TouchesLayer(box, R.NearHit, arm, R.ArmStrips, out hit, projectile, offset)
				|| TouchesLayer(box, R.FarHit, arm, R.ArmStrips, out hit, projectile, offset);
		}

		private bool TouchesLayer(Rectangle box, short[] boxes, int frame, int count, out Rectangle hit,
			Projectile projectile = null, Vector2 offset = default) {
			for (int k = 0; k < count; k++) {
				hit = Strip(boxes, frame, count, k, offset);
				if (!hit.IsEmpty && (projectile?.Colliding(box, hit) ?? hit.Intersects(box))) {
					return true;
				}
			}
			hit = Rectangle.Empty;
			return false;
		}

		public override bool ModifyCollisionData(Rectangle victimHitbox, ref int immunityCooldownSlot, ref MultipliableFloat damageMultiplier, ref Rectangle npcHitbox) {
			ResolvePose(out int body, out _);
			npcHitbox = TouchesLayer(victimHitbox, R.BodyHit, body, R.BodyStrips, out Rectangle hit) ? hit : Rectangle.Empty;
			return false;
		}

		public override bool? CanCollideWithPlayerMeleeAttack(Player player, Item item, Rectangle meleeAttackHitbox) {
			return TouchesSilhouette(meleeAttackHitbox, out _);
		}

		public override bool? CanBeHitByProjectile(Projectile projectile) {
			Rectangle attack = projectile.Hitbox;
			Rectangle broad = NPC.Hitbox;
			// Projectile.Damage adds netOffset just after asking this hook.
			broad.Location = (NPC.position + NPC.netOffset).ToPoint();
			if (!projectile.Colliding(attack, broad)) {
				return null;
			}
			return TouchesSilhouette(attack, out _, projectile, NPC.netOffset) ? null : false;
		}

		/// <summary>
		/// While it sucks, every projectile's hit lands at <see cref="SuckProjectileDamageTaken"/> (60% less): the
		/// suction's whole 5 s, not its wind-up. Runs where vanilla works out the hit (a player projectile's owner, the
		/// server for others) and reads the synced phase (<c>ai[0]</c>), so every side agrees; item swings are untouched.
		/// After the other multipliers (<c>FinalDamage</c>), so a crit or a buff still counts, cut like the rest.
		/// </summary>
		public override void ModifyHitByProjectile(Projectile projectile, ref NPC.HitModifiers modifiers) {
			if (IsSucking) {
				modifiers.FinalDamage *= SuckProjectileDamageTaken;
			}
		}
	}
}

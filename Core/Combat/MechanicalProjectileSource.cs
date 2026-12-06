using System.IO;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Core.Combat
{
	/// <summary>Tracks whether a hostile projectile came from a mechanical enemy, including secondary projectiles.</summary>
	public sealed class MechanicalProjectileSource : GlobalProjectile
	{
		public bool FromMechanicalEnemy { get; private set; }

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.hostile;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				FromMechanicalEnemy = source is EntitySource_Parent parent && (parent.Entity switch {
					NPC npc => !npc.friendly && CogpunkSets.IsMechanical(npc),
					Projectile original => IsMechanicalAttack(original),
					_ => false,
				});
			}
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter binaryWriter) =>
			bitWriter.WriteBit(FromMechanicalEnemy);

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader binaryReader) =>
			FromMechanicalEnemy = bitReader.ReadBit();

		public static bool IsMechanicalAttack(Projectile projectile) =>
			projectile.hostile && projectile.TryGetGlobalProjectile(out MechanicalProjectileSource source) && source.FromMechanicalEnemy;
	}
}

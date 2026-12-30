using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Which projectiles are loose in the air, so that something may drag them off: Trash-Tr0m's breath (a player's only), the Orbullom's black hole (everybody's). What flies by its own velocity is; what somebody holds,
	/// what keeps to somebody, a beam, a wave along the ground or a puddle isn't.
	/// </summary>
	public static class LooseShots
	{
		/// <summary>An enemy's shot that does less than this (px a tick) lies somewhere; one that is bigger (px) is more than a shot.</summary>
		public const float LeastFlight = 1.2f;
		public const int MostSize = 96;

		/// <summary>Friendly, damaging, free-flying projectiles. Never minions, sentries, pets, hooks, whips, yoyos, flails,
		/// spears or anything the player is holding; never a companion (<see cref="CogpunkSets.SuctionProof"/>: the Star of
		/// Honor's star), nor anything lodged in an enemy or otherwise not moved by its velocity. 0.17.1 (user: the star "gets
		/// sucked to the middle of his boddy, redenring it unreachable"): a lodged star, like vanilla's stuck javelins (decompiled
		/// <c>Projectile.AI</c> style 113: <c>Center = npc.Center - velocity * 2f</c>), keeps its offset from the enemy in
		/// <c>velocity</c>, so steering it pulled its spot into the body.</summary>
		/// <param name="bombs">Bombs, too, which carry no damage until they go off (decompiled <c>Projectile.AI_016</c>).</param>
		public static bool OfPlayer(Projectile p, bool bombs = false) {
			if (!p.active || !p.friendly || p.hostile || p.damage <= 0 && !(bombs && p.aiStyle == ProjAIStyleID.Explosive) || p.minion || p.sentry || Main.projPet[p.type]) {
				return false;
			}
			if (CogpunkSets.IsSuctionProof(p.type) || (p.aiStyle == ProjAIStyleID.StickProjectile && p.ai[0] == 1f)
				|| !ProjectileLoader.ShouldUpdatePosition(p)) {
				return false;
			}
			switch (p.aiStyle) {
				case ProjAIStyleID.Hook:
				case ProjAIStyleID.Flail:
				case ProjAIStyleID.Spear:
				case ProjAIStyleID.HeldProjectile:
				case ProjAIStyleID.Yoyo:
				case ProjAIStyleID.Whip:
					return false;
			}
			if (ProjectileID.Sets.IsAWhip[p.type] || p.owner < 0 || p.owner >= Main.maxPlayers) {
				return false;
			}
			return Main.player[p.owner].heldProj != p.whoAmI;
		}

		/// <summary>A shot of an enemy's, a boss's or a trap's on its way. Whoever drags it asks itself whether it is an explosion (<c>SkillCut.IsBlast</c>).</summary>
		public static bool OfEnemy(Projectile p, bool bombs = false) {
			if (!p.active || !p.hostile || p.friendly || p.damage <= 0 && !(bombs && p.aiStyle == ProjAIStyleID.Explosive) || p.width > MostSize || p.height > MostSize || CogpunkSets.IsSuctionProof(p.type) || p.ModProjectile is SlamWave
				|| !ProjectileLoader.ShouldUpdatePosition(p)) {
				return false;
			}
			float flight = p.velocity.Length() * (1 + p.extraUpdates);
			return float.IsFinite(flight) && flight >= LeastFlight;
		}
	}
}

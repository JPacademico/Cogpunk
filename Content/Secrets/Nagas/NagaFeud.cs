using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// The Nagas' feud (0.38.0, user, 2026-12-14: "naga enemies should also attack other non naga enemies since they are
	/// territorialist, but priotitize the players if possible. Other enemies also attack nagas.").
	/// <list type="bullet">
	/// <item><b>Who</b>: the Nagas' side (<see cref="IsNagaSide"/>: a Naga and the lightning shield round one) against every
	/// other enemy (<see cref="IsRival"/>: hostile, alive, takes damage; never a critter, a town NPC, a boss, a mini-boss, a
	/// body part of a bigger NPC or a projectile-like NPC such as the Mage's barrier).</item>
	/// <item><b>Players first</b>: a Naga fights another enemy only while no living player is within <see
	/// cref="PlayerPriorityRange"/>; it then goes for the nearest rival within <see cref="RivalRange"/> (the server picks it
	/// every 20 ticks, synced in <c>ai[3]</c>: <see cref="NagaBase.ChooseAim"/>). The ruins' beetles hunt the Nagas the same
	/// way (<see cref="Jungle.NPCs.RhinoBeetle"/>).</item>
	/// <item><b>Damage</b> (0.40.0, user: "make so nagas deal double damage to other enemies and only recieve 50% of the damage from
	/// other enemies"): a Naga's touch or shot deals other enemies <see cref="NagaDamageDealt"/> times its hit, and theirs deal the
	/// Nagas (and a Naga's shield) <see cref="NagaDamageTaken"/> of theirs (<see cref="Strike"/>).</item>
	/// <item><b>Touch</b> (<see cref="NagaFeudSystem.PostUpdateNPCs"/>): where a Naga's box meets a rival's, each with contact
	/// damage hurts the other, vanilla's NPC-on-NPC hit line for line (decompiled <c>NPC.BeHurtByOtherNPC</c>: knockback 6, a
	/// 30-tick <c>immune[255]</c>, no player credit, <c>NPCLoader.CanHitNPC</c> asked first, so a shielded Naga is spared).
	/// Vanilla's own path (<c>NPCID.Sets.TakesDamageFromHostilesWithoutBeingFriendly</c>) is not used: it would also give the
	/// Nagas the critters' slow regeneration and let Nagas hurt each other.</item>
	/// <item><b>Shots</b> (<see cref="NagaFeudSystem.PostUpdateProjectiles"/>): a hostile projectile an enemy fired (<see
	/// cref="NagaFeudShot"/>, tagged where it spawns) hurts the other side it passes through, once per NPC every <see
	/// cref="ShotCooldown"/> ticks, ending if it can't pierce. Vanilla's hostile-shot-on-NPC path is not used: in singleplayer it
	/// runs the local player's on-hit hooks (decompiled <c>CombinedHooks.OnHitNPCWithProj</c>: <c>TryGetOwner</c> finds player 0)
	/// and sets the player's immunity slot on the struck NPC.</item>
	/// </list>
	/// Everything here runs on the server (or a single player); each strike is sent like vanilla's (<c>SendStrikeNPC</c>).
	/// </summary>
	public static class NagaFeud
	{
		public const float PlayerPriorityRange = 50f * 16f;   // my call: a player this near is always the target ("prioritize the players")
		public const float RivalRange = 30f * 16f;            // my call: the territory a Naga defends (the Mage's barrier range)
		public const int ContactCooldown = 30;                // vanilla's NPC-on-NPC immunity (decompiled NPC.BeHurtByOtherNPC)
		public const float ContactKnockback = 6f;             // vanilla's
		public const int ShotCooldown = 10;                   // vanilla's immune[owner] after a non-local-immunity shot
		public const float NagaDamageDealt = 2f;              // 0.40.0 (user): "nagas deal double damage to other enemies"
		public const float NagaDamageTaken = 0.5f;            // 0.40.0 (user): "and only recieve 50% of the damage from other enemies"

		private static int shieldType = -1;

		private static int ShieldType => shieldType >= 0 ? shieldType : (shieldType = ModContent.NPCType<NagaShield>());

		internal static void Unload() => shieldType = -1;

		/// <summary>An enemy the Nagas fight and that fights them.</summary>
		public static bool IsRival(NPC npc) {
			if (npc == null || !npc.active || npc.life <= 0 || npc.friendly || npc.townNPC || npc.dontTakeDamage || npc.immortal || npc.lifeMax <= 5) {
				return false;
			}
			int type = npc.type;
			if (type <= NPCID.None || type >= NPCLoader.NPCCount || NagaSystem.IsNaga(type) || type == ShieldType
				|| NPCID.Sets.ProjectileNPC[type] || NPCID.Sets.CountsAsCritter[type]) {
				return false;
			}
			return (npc.realLife < 0 || npc.realLife == npc.whoAmI) && !CogpunkSets.IsBossOrMiniboss(npc);
		}

		/// <summary>On the Nagas' side: a living Naga, or the lightning shield round one.</summary>
		public static bool IsNagaSide(NPC npc) => npc != null && npc.active && npc.life > 0 && (NagaSystem.IsNaga(npc.type) || npc.type == ShieldType);

		/// <summary>The rival at <paramref name="index"/>, or null (gone, or no longer a rival).</summary>
		public static NPC RivalAt(int index) => index >= 0 && index < Main.maxNPCs && IsRival(Main.npc[index]) ? Main.npc[index] : null;

		/// <summary>The Naga at <paramref name="index"/>, or null.</summary>
		public static NPC NagaAt(int index) => index >= 0 && index < Main.maxNPCs && Main.npc[index].active && Main.npc[index].life > 0
			&& NagaSystem.IsNaga(Main.npc[index].type) ? Main.npc[index] : null;

		/// <summary>A living player within <see cref="PlayerPriorityRange"/> of <paramref name="from"/>.</summary>
		public static bool PlayerNear(Vector2 from) {
			float r2 = PlayerPriorityRange * PlayerPriorityRange;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && Vector2.DistanceSquared(player.Center, from) <= r2) {
					return true;
				}
			}
			return false;
		}

		/// <summary>The nearest rival within <paramref name="range"/> of <paramref name="from"/>, or -1 (one pass, no allocation).</summary>
		public static int NearestRival(Vector2 from, float range) {
			int best = -1;
			float bestD = range * range;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!IsRival(npc)) {
					continue;
				}
				float d = Vector2.DistanceSquared(npc.Center, from);
				if (d <= bestD) {
					bestD = d;
					best = npc.whoAmI;
				}
			}
			return best;
		}

		/// <summary>The nearest Naga within <paramref name="range"/> of <paramref name="from"/>, or -1 (for the enemies that hunt them).</summary>
		public static int NearestNaga(Vector2 from, float range) {
			int best = -1;
			float bestD = range * range;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.life <= 0 || !NagaSystem.IsNaga(npc.type)) {
					continue;
				}
				float d = Vector2.DistanceSquared(npc.Center, from);
				if (d <= bestD) {
					bestD = d;
					best = npc.whoAmI;
				}
			}
			return best;
		}

		/// <summary>
		/// Server: <paramref name="victim"/> takes <paramref name="damage"/> from something at <paramref name="fromX"/>, vanilla's
		/// NPC-on-NPC strike (its defense, its hit modifiers, a damage roll, no player credit), sent to every client. Every feud
		/// strike is one side's on the other, so the victim's side sets the scale: a Naga-side victim takes <see
		/// cref="NagaDamageTaken"/> of the hit, any other <see cref="NagaDamageDealt"/> (after its defense, as vanilla's own damage
		/// multipliers are). <paramref name="attacker"/>'s <c>ModifyHitNPC</c>/<c>OnHitNPC</c> hooks run for a touch (null for a shot).
		/// </summary>
		internal static void Strike(NPC victim, NPC attacker, int damage, float knockback, float fromX, HitElement element = HitElement.None) {
			if (damage <= 0 || !victim.active || victim.life <= 0) {
				return;
			}
			int dir = fromX > victim.Center.X ? -1 : 1;
			NPC.HitModifiers modifiers = victim.GetIncomingStrikeModifiers(DamageClass.Default, dir);
			modifiers.FinalDamage *= (IsNagaSide(victim) ? NagaDamageTaken : NagaDamageDealt) * Elements.Factor(victim, element);
			if (attacker != null) {
				NPCLoader.ModifyHitNPC(attacker, victim, ref modifiers);
			}
			NPC.HitInfo hit = modifiers.ToHitInfo(damage, false, knockback, damageVariation: true);
			int done = victim.StrikeNPC(hit, fromNet: false, noPlayerInteraction: true);
			if (Main.netMode != NetmodeID.SinglePlayer) {
				NetMessage.SendStrikeNPC(victim, in hit);
			}
			if (element == HitElement.Electric) {
				Electric.Shock.Give(victim, done, dir, byPlayer: false);         // a Mage's lightning shocks whoever it hits (0.88.0)
			}
			victim.netUpdate = true;
			if (attacker != null) {
				NPCLoader.OnHitNPC(attacker, victim, in hit);
			}
		}
	}

	/// <summary>The feud's touches and shots, on the server (or a single player): <see cref="NagaFeud"/>.</summary>
	public sealed class NagaFeudSystem : ModSystem
	{
		private static readonly byte[] shotCooldown = new byte[Main.maxNPCs + 1];
		private static bool anyNaga;

		public override void Unload() {
			NagaFeud.Unload();
		}

		public override void ClearWorld() {
			Array.Clear(shotCooldown);
			anyNaga = false;
		}

		/// <summary>Touch: every Naga-side body against every rival it overlaps (a few Nagas x the active NPCs a tick).</summary>
		public override void PostUpdateNPCs() {
			anyNaga = false;
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			foreach (NPC a in Main.ActiveNPCs) {
				if (!NagaFeud.IsNagaSide(a)) {
					continue;
				}
				anyNaga = true;
				Rectangle ra = a.Hitbox;
				foreach (NPC b in Main.ActiveNPCs) {
					if (b.whoAmI == a.whoAmI || !NagaFeud.IsRival(b) || !ra.Intersects(b.Hitbox)) {
						continue;
					}
					if (b.damage > 0 && a.immune[255] == 0 && !a.dontTakeDamage && NPCLoader.CanHitNPC(b, a)) {
						NagaFeud.Strike(a, b, b.damage, NagaFeud.ContactKnockback, b.Center.X);
						a.immune[255] = NagaFeud.ContactCooldown;
					}
					if (a.damage > 0 && b.immune[255] == 0 && b.active && NPCLoader.CanHitNPC(a, b)) {
						NagaFeud.Strike(b, a, a.damage, NagaFeud.ContactKnockback, a.Center.X);
						b.immune[255] = NagaFeud.ContactCooldown;
					}
					if (!a.active || a.life <= 0) {
						break;
					}
				}
			}
		}

		/// <summary>Shots: every hostile projectile tagged by <see cref="NagaFeudShot"/> against the other side's NPCs it overlaps.</summary>
		public override void PostUpdateProjectiles() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			for (int i = 0; i < Main.maxNPCs; i++) {
				if (shotCooldown[i] > 0) {
					shotCooldown[i]--;
				}
			}
			if (!anyNaga) {
				return;                                          // no Naga about: nothing to feud over
			}
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (!p.hostile || p.damage <= 0 || !p.TryGetGlobalProjectile(out NagaFeudShot shot) || shot.Side == NagaFeudShot.None
					|| ProjectileLoader.CanDamage(p) == false) {
					continue;
				}
				Rectangle rp = p.Hitbox;
				foreach (NPC n in Main.ActiveNPCs) {
					bool other = shot.Side == NagaFeudShot.FromRival ? NagaFeud.IsNagaSide(n) : NagaFeud.IsRival(n);
					if (!other || shotCooldown[n.whoAmI] > 0 || n.dontTakeDamage || !p.Colliding(rp, n.Hitbox)) {
						continue;
					}
					if (shot.Side == NagaFeudShot.FromRival && NagaShieldGuard.Guarded(n.whoAmI)) {
						continue;                                    // its shield takes the shot (the shield is on the Nagas' side too)
					}
					NagaFeud.Strike(n, null, p.damage, p.knockBack, p.Center.X, Elements.Of(p));
					shotCooldown[n.whoAmI] = NagaFeud.ShotCooldown;
					if (p.penetrate == 1) {
						p.Kill();                                    // the server owns NPC shots: the kill is sent
						break;
					}
					if (p.penetrate > 1) {
						p.penetrate--;
					}
				}
			}
		}
	}

	/// <summary>
	/// Which side fired a hostile projectile (<see cref="NagaFeud"/>), decided where it spawns (the server or a single player):
	/// from a Naga (or a shot of a Naga's, such as the orb's rays), from a rival enemy, or neither (traps, bosses, players'
	/// reflected shots). Hostile projectiles only.
	/// </summary>
	public sealed class NagaFeudShot : GlobalProjectile
	{
		public const byte None = 0, FromRival = 1, FromNaga = 2;

		public byte Side;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.hostile;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			Side = None;
			if (Main.netMode == NetmodeID.MultiplayerClient || source is not EntitySource_Parent parent) {
				return;
			}
			if (parent.Entity is NPC npc) {
				Side = NagaFeud.IsNagaSide(npc) ? FromNaga : NagaFeud.IsRival(npc) ? FromRival : None;
			}
			else if (parent.Entity is Projectile from && from.TryGetGlobalProjectile(out NagaFeudShot shot)) {
				Side = shot.Side;                                    // a shot's own shots (the lightning orb's rays)
			}
		}
	}
}

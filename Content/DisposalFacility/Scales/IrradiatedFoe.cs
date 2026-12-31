using System;
using System.IO;
using Cogpunk.Content.DisposalFacility.Items;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using C = Cogpunk.Content.DisposalFacility.Scales.ScalesChain;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// Chain Reaction (<see cref="ScalesChain"/>; user, 2026-12-30: "All attacks while active aply irradiated (dot damage, explode when dies) and if they die with the debuff they explode dealing area damage (6 blocks) and spreading the
	/// debuff, debuff should last 2 seconds"): on an enemy (what the Salamancer's fight does to players has the same name and is another thing: <see cref="Boss.Irradiated"/>). It burns it for <see cref="C.FoeBurn"/> a second, and
	/// whoever dies with it goes off (<see cref="IrradiatedBlasts"/>).
	/// <para>The striker's own client gives it, before its blow is worked out: the server hears of it before it hears of the blow, so one that dies of the very first goes off as well. An enemy of many parts has it once, on the part its
	/// life is counted on, or a worm would burn as many times over as it has segments.</para>
	/// </summary>
	public sealed class IrradiatedFoe : CogpunkBuff
	{
		/// <summary>Told anew only when a third of it is over: a fast weapon would send it dozens of times a second.</summary>
		private const int Renew = 40;

		public override string Texture => "Cogpunk/Content/DisposalFacility/Sludge/Irradiated";

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
		}

		/// <summary>A striking player's own client; the server for what a blast reaches.</summary>
		internal static void Give(NPC target) {
			if (!C.Counts(target)) {
				return;
			}
			NPC body = Main.npc[C.Body(target)];
			int type = ModContent.BuffType<IrradiatedFoe>();
			if (!body.active || body.buffImmune[type]) {
				return;
			}
			int slot = body.FindBuffIndex(type);
			if (slot >= 0 && body.buffTime[slot] > C.FoeTicks - Renew) {
				return;
			}
			if (Main.netMode != NetmodeID.Server) {
				body.AddBuff(type, C.FoeTicks);
				return;
			}
			body.AddBuff(type, C.FoeTicks, quiet: true);           // vanilla's own message goes out before the buff is on its list (decompiled NPC.AddBuff): the clients would never see it
			NetMessage.SendData(MessageID.NPCBuffs, number: body.whoAmI);
		}
	}

	/// <summary>What it does to an enemy, how it looks, and what comes of their deaths.</summary>
	public sealed class IrradiatedFoes : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => !NPCID.Sets.CountsAsCritter[entity.type] && !NPCID.Sets.ActsLikeTownNPC[entity.type];

		private static bool On(NPC npc) => npc.HasBuff(ModContent.BuffType<IrradiatedFoe>());

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			if (On(npc)) {
				npc.lifeRegen = Math.Min(npc.lifeRegen, 0) - C.FoeBurn * 2;
				damage = Math.Max(damage, C.FoeBurn / 5);
			}
		}

		/// <summary>The server or a single player.</summary>
		public override void OnKill(NPC npc) {
			if (!C.Counts(npc)) {
				return;
			}
			int by = npc.lastInteraction;
			if (On(npc)) {
				IrradiatedBlasts.Add(npc.Center, by);
			}
			if (by >= 0 && by < Main.maxPlayers && Main.player[by].active) {
				Main.player[by].GetModPlayer<IrradiatedScalesPlayer>().Killed();
			}
		}

		// --- it glows ---

		private static float Breath(NPC npc) => 0.82f + 0.18f * MathF.Sin(Main.GlobalTimeWrappedHourly * 9f + npc.whoAmI * 1.7f);

		private static bool Shown(NPC npc) => !npc.IsABestiaryIconDummy && On(npc);

		private static void Glow(NPC npc, Vector2 screenPos, float size, float strong) =>
			ScalesArt.Halo(npc.Center - screenPos + new Vector2(0f, npc.gfxOffY), new Color(74, 196, 10, 0) * (strong * Breath(npc)), MathHelper.Clamp(Math.Max(npc.width, npc.height) * size, 64f, 440f));

		/// <summary>Behind it, so that it stands dark before its own light.</summary>
		public override bool PreDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (Shown(npc)) {
				Glow(npc, screenPos, 2.7f, 0.60f);
			}
			return true;
		}

		/// <summary>And a breath of it over it.</summary>
		public override void PostDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (Shown(npc)) {
				Glow(npc, screenPos, 1.6f, 0.26f);
			}
		}

		public override void DrawEffects(NPC npc, ref Color drawColor) {
			if (!Shown(npc)) {
				return;
			}
			float breath = Breath(npc);
			drawColor = new Color(Math.Max((int)(drawColor.R * 0.82f), (int)(120 * breath)), Math.Max((int)drawColor.G, (int)(205 * breath)), Math.Max((int)(drawColor.B * 0.60f), (int)(60 * breath)), drawColor.A);
			if (Main.gamePaused) {
				return;
			}
			Lighting.AddLight(npc.Center, 0.22f * breath, 0.52f * breath, 0.05f);
			if (Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(npc.position + new Vector2(Main.rand.NextFloat(npc.width), Main.rand.NextFloat(npc.height)), new Vector2(npc.velocity.X * 0.3f, -Main.rand.NextFloat(0.4f, 1.6f)));
			}
		}
	}

	/// <summary>
	/// Irradiated enemies that have died, and are about to go off: whoever is within <see cref="C.BlastTiles"/> tiles shares its <see cref="C.BlastDamage"/>, armor or not (0.101.0, user, 2026-12-31: "reduce crowd damage for the
	/// scales": until then each of them took all of it, so what a death did grew with the crowd, and all of them together with its square), and is irradiated first, so that one that dies of it goes off in its turn, a moment later. The server's (or a single player's) alone to work out: one death is one blast, however many players have struck it, and the kills it makes are the last striker's.
	/// <para>D0: a death only joins the queue, which is emptied once a tick, so a chain never calls itself; the queue has an end (what doesn't fit is lost), and a chain ends with the last enemy at the latest.</para>
	/// </summary>
	public sealed class IrradiatedBlasts : ModSystem
	{
		private const int Fuse = 7, MostWaiting = 48, MostClouds = 14;

		private struct Due
		{
			public Vector2 At;
			public int By, Fuse;
		}

		private static readonly Due[] due = new Due[MostWaiting];
		private static int waiting;
		private static bool[] struck;
		private static int[] reached;

		internal static void Add(Vector2 at, int by) {
			if (waiting < due.Length && MathSafety.IsFinite(at)) {
				due[waiting++] = new Due { At = at, By = by, Fuse = Fuse };
			}
		}

		public override void ClearWorld() => waiting = 0;

		public override void Unload() {
			struck = null;
			reached = null;
		}

		public override void PostUpdateNPCs() {
			if (waiting == 0 || Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			int now = waiting;                                          // what these set off waits for the next ticks
			for (int k = 0; k < now;) {
				if (--due[k].Fuse > 0) {
					k++;
					continue;
				}
				Due one = due[k];
				due[k] = due[--now];
				due[now] = due[--waiting];
				Go(in one);
			}
		}

		private static void Go(in Due one) {
			const float Radius = C.BlastTiles * 16f;
			if (Alive() < MostClouds) {
				FalloutBlast.Set(one.At, Radius);
			}
			struck ??= new bool[Main.maxNPCs];
			reached ??= new int[Main.maxNPCs];
			Array.Clear(struck);
			bool byPlayer = one.By >= 0 && one.By < Main.maxPlayers && Main.player[one.By].active;
			int count = 0;
			foreach (NPC npc in Main.ActiveNPCs) {
				int body = C.Body(npc);
				if (struck[body] || !npc.CanBeChasedBy() || Vector2.DistanceSquared(one.At, Vector2.Clamp(one.At, npc.position, npc.position + npc.Size)) > Radius * Radius) {
					continue;
				}
				struck[body] = true;
				reached[count++] = npc.whoAmI;
			}
			for (int k = 0; k < count; k++) {
				NPC npc = Main.npc[reached[k]];
				if (!npc.active) {
					continue;                                          // what one of the others' deaths has brought about
				}
				IrradiatedFoe.Give(npc);
				if (byPlayer) {
					npc.PlayerInteraction(one.By);
				}
				ExtraStrike.Deal(npc, C.BlastShare(count), npc.Center.X < one.At.X ? -1 : 1, DamageClass.Generic, byPlayer: Main.netMode == NetmodeID.SinglePlayer, knockback: 5f);
			}
		}

		private static int Alive() {
			int count = 0, type = ModContent.ProjectileType<FalloutBlast>();
			foreach (Projectile p in Main.ActiveProjectiles) {
				count += p.type == type ? 1 : 0;
			}
			return count;
		}
	}

	/// <summary>The server tells a wearer that they have made a kill (Critical Mass): nothing else in it.</summary>
	public sealed class ScalesKillPacket : CogpunkPacket
	{
		public void Send(int player) => Begin().Send(player);

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				Main.LocalPlayer.GetModPlayer<IrradiatedScalesPlayer>().Longer();
			}
		}
	}
}

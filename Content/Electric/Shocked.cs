using System;
using Cogpunk.Content.Mechanist.Buffs;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Electric
{
	/// <summary>
	/// <b>Shocked!</b> (0.88.0, user: "Add a new debuff effect called "Shocked!" it should increase electric damage taken by 5% and can stack up to 3 times, o the third stack it should briefly stun (1.5s) and
	/// consume all stacks ... Shocked debuff on bosses should not stun but still consume the stacks"). Whatever is electric (<see cref="Elements"/>: vanilla's lightning, the mod's, a jellyfish while it
	/// discharges) puts a stack on whoever it hurts, enemies and players alike.
	/// <list type="bullet">
	/// <item><b>One stack, two stacks</b> are two debuffs (<see cref="Shocked"/>, <see cref="ShockedTwice"/>): vanilla sends an enemy's and a player's debuffs to everybody, so nothing of ours has to.
	/// Each is worth <see cref="ElectricCharge.PercentEach"/>% (<see cref="ElectricCharge"/>).</item>
	/// <item><b>The third</b> lets go of it all: a player is stunned for <see cref="StunTicks"/> ticks (<see cref="Electrocuted"/>), an enemy as long, by the mod's one stun for enemies (<see
	/// cref="StunnedNPC"/>), which spares bosses, mini-bosses and worms; those only lose their stacks (<see cref="ShockDischarge"/>). And it hurts, bosses, too: half of what the blow that sets it off
	/// took, once more (<see cref="ElectricCharge.DischargePercent"/>, 0.91.0; a fixed 30 in 0.90.0). For an enemy that is a strike of its own (<see cref="Discharge"/>), for a player part of the very
	/// blow (<see cref="ShockedPlayer.ModifyHurt"/>).</item>
	/// <item><b>No stun without end</b>: two stacks are at least <see cref="Apart"/> ticks apart, however many bolts hit, and after a discharge nothing charges them again until <see cref="SpentTicks"/>
	/// ticks have gone by.</item>
	/// <item><b>What is seen of it</b> keeps to the outline of who bears it: <see cref="ShockArcs"/>.</item>
	/// </list>
	/// </summary>
	public static class Shock
	{
		public const int Ticks = 8 * 60, Apart = 30, StunTicks = 90, SpentTicks = 5 * 60;

		private static int TypeOnce => ModContent.BuffType<Shocked>();
		private static int TypeTwice => ModContent.BuffType<ShockedTwice>();

		private static int TimeOf(int[] types, int[] times, int type) {
			int at = Array.IndexOf(types, type);
			return at < 0 ? 0 : times[at];
		}

		/// <summary>Whoever works the hit out (the striking player's client, the server for its own): a stack on <paramref name="struck"/>, or on the whole it is a part of, or, over two, the discharge.
		/// </summary>
		/// <param name="done">What the blow took from it.</param>
		/// <param name="byPlayer">A player's own hit, whose kill it then is.</param>
		public static void Give(NPC struck, int done, int direction, bool byPlayer = true) {
			NPC npc = ElectricCharge.Bearer(struck);
			if (!npc.active || npc.life <= 0 || npc.friendly || npc.townNPC || npc.lifeMax <= 5 && !npc.immortal || NPCID.Sets.ProjectileNPC[npc.type] || npc.HasBuff<ShockDischarge>()) {
				return;
			}
			int stacks = ElectricCharge.Of(npc);
			if (stacks > 0 && TimeOf(npc.buffType, npc.buffTime, stacks == 2 ? TypeTwice : TypeOnce) > Ticks - Apart) {
				return;                                                     // the last one has hardly landed
			}
			if (stacks == 2) {
				npc.AddBuff(ModContent.BuffType<ShockDischarge>(), SpentTicks);
				StunnedNPC.TryStun(npc, StunTicks, through: true);
				Discharge(struck, done, direction, byPlayer);
			}
			else {
				npc.AddBuff(stacks == 1 ? TypeTwice : TypeOnce, Ticks);
			}
		}

		/// <summary>What the third stack takes as it lets go, where the blow landed and right after it. The blow has met its defense and whatever makes electricity hurt it more already: half of that, and
		/// nothing on top.</summary>
		private static void Discharge(NPC struck, int done, int direction, bool byPlayer) {
			if (done > 0) {
				ExtraStrike.Deal(struck, Math.Max(1, (int)MathF.Round(done * ElectricCharge.DischargeShare)), direction, DamageClass.Default, byPlayer);
			}
		}

		/// <summary>The hurt player's own client: would the next electric blow be one more stack?</summary>
		private static bool Takes(Player player, int stacks) => player.whoAmI == Main.myPlayer && !player.dead && player.GetModPlayer<ShockedPlayer>().Spent <= 0 && !player.HasBuff<Electrocuted>()
			&& (stacks == 0 || TimeOf(player.buffType, player.buffTime, stacks == 2 ? TypeTwice : TypeOnce) <= Ticks - Apart);

		/// <summary>The hurt player's own client: the blow being worked out is the one that sets it off.</summary>
		internal static bool WillDischarge(Player player) => ElectricCharge.Of(player) == 2 && Elements.Striking == HitElement.None && Takes(player, 2);

		/// <summary>The hurt player's own client.</summary>
		public static void Give(Player player) {
			int stacks = ElectricCharge.Of(player);
			if (!Takes(player, stacks)) {
				return;
			}
			if (stacks == 2) {
				Electrocuted.Give(player, StunTicks);
				return;
			}
			if (stacks == 1) {
				player.ClearBuff(TypeOnce);                                    // one icon says it all
			}
			player.AddBuff(stacks == 1 ? TypeTwice : TypeOnce, Ticks);
		}

		/// <summary>The player's own client: their charge is gone, and stays gone for a while (a stun, whatever gave it; a grab that ran the current through them).</summary>
		public static void Spend(Player player) {
			player.ClearBuff(TypeOnce);
			player.ClearBuff(TypeTwice);
			player.GetModPlayer<ShockedPlayer>().Spent = SpentTicks;
		}
	}

	/// <summary>One stack (<see cref="Shock"/>).</summary>
	public class Shocked : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.pvpBuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.IsATagBuff[Type] = true;                          // a mark on who has it, no harm by itself: machines and bosses that shrug off debuffs carry it, too
			if (GetType() == typeof(Shocked)) {
				ElectricCharge.Once = Type;
			}
		}

		public override LocalizedText Description => base.Description.WithFormatArgs(ElectricCharge.DischargePercent);
	}

	/// <summary>Two stacks.</summary>
	public class ShockedTwice : Shocked
	{
		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ElectricCharge.Twice = Type;
		}
	}

	/// <summary>
	/// On an enemy: its third stack has let go (<see cref="Shock"/>). Every side takes the other two off it, and as long as this is there no new one comes.
	/// </summary>
	public class ShockDischarge : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Electric/Electrocuted";       // only ever on enemies, where no icon shows

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.IsATagBuff[Type] = true;
		}

		public override void Update(NPC npc, ref int buffIndex) {
			int once = ElectricCharge.Once, twice = ElectricCharge.Twice;
			for (int k = 0; k < npc.buffType.Length; k++) {
				if (npc.buffType[k] > 0 && (npc.buffType[k] == once || npc.buffType[k] == twice)) {
					npc.buffTime[k] = 0;                                       // vanilla clears it at the end of this pass
				}
			}
			if (npc.TryGetGlobalNPC(out ShockedNPC it)) {
				it.Discharged = npc.buffTime[buffIndex] - (Shock.SpentTicks - Shock.StunTicks);
			}
		}
	}

	/// <summary>An enemy and its charge: what gives it, and what is seen of it.</summary>
	public sealed class ShockedNPC : GlobalNPC
	{
		/// <summary>Ticks the discharge still shows (this tick's, from the debuff).</summary>
		internal int Discharged;
		private int shown;                                                    // stacks seen last tick (clients: the crack of a new one)

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		public override void ResetEffects(NPC npc) => Discharged = 0;

		public override void OnHitByItem(NPC npc, Player player, Item item, NPC.HitInfo hit, int damageDone) {
			if (Elements.OfBlade(item, player) == HitElement.Electric) {
				Shock.Give(npc, damageDone, hit.HitDirection);
			}
		}

		public override void OnHitByProjectile(NPC npc, Projectile projectile, NPC.HitInfo hit, int damageDone) {
			if (Elements.Of(projectile) == HitElement.Electric) {
				Shock.Give(npc, damageDone, hit.HitDirection);
			}
		}

		/// <summary>One in so many parts of a worm shows the charge they all share.</summary>
		private const int PartsShown = 6;

		/// <summary>Its stacks, or 3 while the discharge shows, <paramref name="since"/> ticks after it: its own, or those of the whole it is a <paramref name="part"/> of.</summary>
		private int Charge(NPC npc, out int since, out bool part) {
			NPC whole = ElectricCharge.Bearer(npc);
			part = whole.whoAmI != npc.whoAmI;
			int left = !part ? Discharged : whole.TryGetGlobalNPC(out ShockedNPC it) ? it.Discharged : 0;
			since = Shock.StunTicks - left;
			return left > 0 ? 3 : ElectricCharge.Of(whole);
		}

		/// <summary>The arcs on its outline this tick: a spark a stack, the discharge once round it, and while that stuns it one more now and then.</summary>
		private static int Arcs(NPC npc, Span<ShockArc> into, Vector2 half, int stacks, int since, bool part) {
			if (stacks < 3) {
				return ShockArcs.Crawl(into, half, npc.whoAmI, stacks, ShockArcs.Period, part ? PartsShown : 1u);
			}
			if (since < ShockArcs.RoundTicks) {
				return part && npc.whoAmI % PartsShown != 0 ? 0 : ShockArcs.Round(into, half, npc.whoAmI, since);
			}
			return StunnedNPC.IsStunned(npc) ? ShockArcs.Crawl(into, half, npc.whoAmI, 1, ShockArcs.StunPeriod) : 0;
		}

		public override void PostAI(NPC npc) {
			if (Main.dedServ) {
				return;
			}
			int stacks = Charge(npc, out int since, out bool part);
			if (stacks > shown && !part) {
				bool gone = stacks == 3;
				SoundEngine.PlaySound((gone ? SoundID.Item122 : SoundID.Item93) with { Pitch = gone ? 0.35f : 0.1f + 0.2f * stacks, Volume = gone ? 0.5f : 0.3f, MaxInstances = 3 }, npc.Center);
			}
			shown = stacks;
			if (stacks > 0) {
				Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
				ShockArcs.Live(npc.Center, arcs[..Arcs(npc, arcs, ShockArcs.Outline(npc.width, npc.height), stacks, since, part)]);
			}
		}

		public override void PostDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (npc.IsABestiaryIconDummy || npc.hide || npc.Opacity < 0.2f) {
				return;
			}
			int stacks = Charge(npc, out int since, out bool part);
			if (stacks == 0) {
				return;
			}
			Vector2 half = ShockArcs.Outline(npc.width, npc.height);
			Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
			ShockArcs.Draw(spriteBatch, npc.Center - screenPos + new Vector2(0f, npc.gfxOffY), half, arcs[..Arcs(npc, arcs, half, stacks, since, part)]);
		}
	}

	/// <summary>A player and their charge: every electric blow on them, worked out on their own client.</summary>
	public sealed class ShockedPlayer : ModPlayer
	{
		/// <summary>Their own client: ticks until anything can charge them again.</summary>
		internal int Spent;
		private bool electric;
		private float owed;
		private int shown;

		public override void OnRespawn() => Spent = 0;

		public override void PreUpdate() {
			if (Spent > 0) {
				Spent--;
			}
		}

		public override void ModifyHurt(ref Player.HurtModifiers modifiers) {
			electric = Elements.OfHurt(modifiers.DamageSource) == HitElement.Electric;
			if (electric) {
				modifiers.FinalDamage *= ElectricCharge.Factor(Player);
				if (Shock.WillDischarge(Player)) {
					modifiers.FinalDamage *= 1f + ElectricCharge.DischargeShare;                               // in one number and one message with the blow
				}
			}
		}

		public override void OnHurt(Player.HurtInfo info) {
			if (Player.whoAmI == Main.myPlayer && electric && Elements.Striking == HitElement.None) {      // a grab's current is a stun already (Shock.Spend)
				Shock.Give(Player);
			}
			electric = false;
		}

		/// <summary>Vanilla's Electrified is electricity, too: its loss (decompiled <c>Player.UpdateLifeRegen</c>: 8, and 32 more while they walk) counts the charge.</summary>
		public override void UpdateBadLifeRegen() {
			int stacks = Player.electrified ? ElectricCharge.Of(Player) : 0;
			if (stacks == 0) {
				owed = 0f;
				return;
			}
			owed += (Player.controlLeft || Player.controlRight ? 40 : 8) * stacks * ElectricCharge.PercentEach / 100f;
			int whole = (int)owed;
			owed -= whole;
			Player.lifeRegen -= whole;
		}

		public override void PostUpdate() {
			if (Main.dedServ) {
				return;
			}
			int stacks = ElectricCharge.Of(Player);
			if (stacks > shown) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.1f + 0.2f * stacks, Volume = 0.55f, MaxInstances = 3 }, Player.Center);
			}
			shown = stacks;
			if (stacks > 0) {
				Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
				ShockArcs.Live(Player.Center, arcs[..ShockArcs.Crawl(arcs, ShockArcs.Outline(Player.width, Player.height), Player.whoAmI, stacks, ShockArcs.Period)]);
			}
		}
	}

	/// <summary>On a charged player: the same sparks along their outline.</summary>
	public sealed class ShockedLayer : PlayerDrawLayer
	{
		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) => drawInfo.shadow == 0f && !drawInfo.drawPlayer.dead && ElectricCharge.Of(drawInfo.drawPlayer) > 0;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			Vector2 half = ShockArcs.Outline(player.width, player.height);
			Span<ShockArc> arcs = stackalloc ShockArc[ShockArcs.Most];
			ShockArcs.Draw(ref drawInfo, half, arcs[..ShockArcs.Crawl(arcs, half, player.whoAmI, ElectricCharge.Of(player), ShockArcs.Period)]);
		}
	}

	/// <summary>Which of vanilla's enemies are electric only at times, and the tidying up.</summary>
	public sealed class ElectricSystem : ModSystem
	{
		public override void SetStaticDefaults() {
			// decompiled NPC.AI, aiStyle 18: in water, now and then, a jellyfish discharges (ai[1] is 1) and hurts whoever touches or strikes it
			ElectricCharge.LiveWhile(static npc => npc.aiStyle == NPCAIStyleID.Jellyfish && npc.wet && npc.ai[1] == 1f);
		}

		public override void Unload() => ElectricCharge.Forget();
	}
}

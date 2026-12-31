using Cogpunk.Content.DisposalFacility.Items;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using C = Cogpunk.Content.DisposalFacility.Scales.ScalesChain;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// Hot Zone (<see cref="ScalesChain"/>; user, 2026-12-30: "alies in a area arround you get the positive effects of the scales when it is active (except active skill and duration extending effects)"): an ally within <see
	/// cref="C.ZoneTiles"/> tiles of somebody whose scales burn. What it gives is what the scales give, and no more of it to somebody whose own scales burn. Everybody sees spectral scales down their back (<see
	/// cref="IrradiatedScalesLayer"/>).
	/// </summary>
	public sealed class HotZone : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/DisposalFacility/Scales/Node_HotZone";

		public override LocalizedText Description => base.Description.WithFormatArgs(IrradiatedScales.Bonus);

		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			if (!player.GetModPlayer<IrradiatedScalesPlayer>().Burning) {
				IrradiatedScalesBuff.Give(player);
			}
		}
	}

	/// <summary>
	/// The ally's side of it. Their own client works out whose light they stand in (it knows whose scales burn, who has the node and where everybody is) and gives itself the buff, which vanilla tells the others. What the wearer has
	/// researched comes with it: enemies the ally strikes are irradiated (Chain Reaction), life comes back faster (Critical Mass), a debuff is washed off as the scales catch (<see cref="Caught"/>), and a blow that would kill spends the
	/// scales instead (<see cref="HalfLife"/>). Nothing an ally does keeps the scales burning.
	/// </summary>
	public sealed class HotZonePlayer : ModPlayer
	{
		private const int Lasts = 12;

		private int source = -1;                                    // the player's own client: whose light they stand in

		/// <summary>Whose scales shine on them (their own client; null: nobody's).</summary>
		internal Player Source => source >= 0 && Main.player[source] is { active: true, dead: false } p && p.GetModPlayer<IrradiatedScalesPlayer>().Shines ? p : null;

		private static bool Reaches(Player wearer, Player ally) =>
			Vector2.DistanceSquared(wearer.Center, ally.Center) <= C.ZoneTiles * 16f * C.ZoneTiles * 16f && Allies.Are(wearer, ally);

		public override void PreUpdateBuffs() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			source = -1;
			if (Player.dead || Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			float nearest = float.MaxValue;
			foreach (Player wearer in Main.ActivePlayers) {
				if (wearer.whoAmI == Player.whoAmI || wearer.dead || !wearer.GetModPlayer<IrradiatedScalesPlayer>().Shines || !C.Has(wearer, C.ZoneNode) || !Reaches(wearer, Player)) {
					continue;
				}
				float d = Vector2.DistanceSquared(wearer.Center, Player.Center);
				if (d < nearest) {
					(nearest, source) = (d, wearer.whoAmI);
				}
			}
			if (source >= 0) {
				Player.AddBuff(ModContent.BuffType<HotZone>(), Lasts);
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (Source is Player wearer && C.Has(wearer, C.ChainNode)) {
				IrradiatedFoe.Give(target);
			}
		}

		public override void UpdateLifeRegen() {
			if (Source is Player wearer && C.Has(wearer, C.CriticalNode) && !Player.GetModPlayer<IrradiatedScalesPlayer>().Burning) {
				Player.lifeRegen += C.Regeneration * 2;
			}
		}

		/// <summary>Every side that sees somebody's scales catch: their allies near are washed as well, each on their own client.</summary>
		internal static void Caught(Player wearer) {
			if (Main.netMode != NetmodeID.MultiplayerClient || wearer.whoAmI == Main.myPlayer) {
				return;
			}
			Player me = Main.LocalPlayer;
			if (me.active && !me.dead && C.Has(wearer, C.ZoneNode) && C.Has(wearer, C.DeconNode) && Reaches(wearer, me)) {
				Decontaminate(me);
			}
		}

		/// <summary>Decontamination: one debuff, whichever, washed off (the player's own client).</summary>
		internal static void Decontaminate(Player player) {
			int gone = Cleanse.OneOf(player);
			if (gone <= 0 || Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item85 with { Pitch = -0.2f, Volume = 0.8f }, player.Center);
			CombatText.NewText(player.getRect(), new Color(140, 238, 128), "-" + Lang.GetBuffName(gone));
			for (int k = 0; k < 14 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(player.position + new Vector2(Main.rand.NextFloat(player.width), Main.rand.NextFloat(player.height)), new Vector2(Main.rand.NextFloat(-1f, 1f), Main.rand.NextFloat(0.6f, 2.4f)));
			}
		}
	}
}

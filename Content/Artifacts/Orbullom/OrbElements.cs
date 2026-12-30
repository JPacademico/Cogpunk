using System;
using Cogpunk.Content.Electric;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>What a star is infused with, in the order of its sheet's columns, the common ones first.</summary>
	public enum OrbElement : byte
	{
		None,
		Frostburn,
		Hellfire,
		Shocked,
		Shadowflame,
		CursedInferno,
		Ichor,
		AcidVenom,
		JadeCurse,
		Celled,
		Daybroken,
	}

	/// <summary>
	/// The elements of <b>Alignment</b> (user, 2026-12-30: "every star should come infused with a random element (diferent star color for every debuff) that aply a debuff (shocked, hell fire, cursed inferno, jade curse,
	/// frostburn, shadowflame, daybroken, celled, acid venom, ichor. the more powerfull ones should be rarer)"). How rare each is and how long it lasts are mine: by what it takes from an enemy a second (decompiled
	/// <c>NPC.UpdateNPC_BuffApplyDOTs</c>: Frostburn 8, Hellfire and Shadowflame 15, Cursed Inferno 24, Acid Venom 30, Daybroken 100), Ichor by its 15 defense, the jade curse and the shock by what their stacks do. Each lasts
	/// <see cref="Ticks"/> ticks (0.97.0, user: "debuffs should last 1.5 seconds"), however many are on an enemy already.
	/// <para><b>Celled</b> does nothing by itself in the game: what hurts are the Stardust Cells stuck in the enemy, 20 a second each. A star leaves three of its own (<see cref="StarCells"/>): 60 a second.</para>
	/// </summary>
	internal static class OrbElements
	{
		public const int Kinds = 11, CellsRegen = 3 * 2 * 20;

		/// <summary>How long what a star leaves lasts.</summary>
		public const int Ticks = 90;

		private readonly record struct Kind(int Weight, int Buff, int Dust, Color Glow, Color Hem);

		// weights add up to 1000: how many of a thousand stars
		private static readonly Kind[] kinds = {
			new(0, 0, DustID.GemEmerald, new Color(30, 170, 120, 0), new Color(90, 40, 170, 0)),
			new(250, BuffID.Frostburn, DustID.IceTorch, new Color(90, 140, 210, 0), new Color(50, 70, 150, 0)),
			new(200, BuffID.OnFire3, DustID.Torch, new Color(230, 100, 30, 0), new Color(150, 40, 20, 0)),
			new(185, 0, DustID.YellowTorch, new Color(230, 200, 50, 0), new Color(150, 90, 10, 0)),
			new(145, BuffID.ShadowFlame, DustID.Shadowflame, new Color(130, 80, 210, 0), new Color(60, 30, 130, 0)),
			new(82, BuffID.CursedInferno, DustID.CursedTorch, new Color(120, 220, 30, 0), new Color(20, 110, 20, 0)),
			new(66, BuffID.Ichor, DustID.IchorTorch, new Color(210, 150, 60, 0), new Color(120, 70, 10, 0)),
			new(31, BuffID.Venom, DustID.PinkTorch, new Color(230, 70, 140, 0), new Color(120, 20, 90, 0)),
			new(29, 0, DustID.GemEmerald, new Color(60, 190, 120, 0), new Color(10, 90, 60, 0)),
			new(8, 0, DustID.BlueTorch, new Color(10, 200, 220, 0), new Color(10, 80, 150, 0)),
			new(4, BuffID.Daybreak, DustID.SolarFlare, new Color(255, 190, 70, 0), new Color(220, 60, 10, 0)),
		};

		private static ref readonly Kind Of(OrbElement e) => ref kinds[Math.Clamp((int)e, 0, Kinds - 1)];

		public static int Weight(OrbElement e) => Of(e).Weight;
		public static int Dust(OrbElement e) => Of(e).Dust;
		/// <summary>Its light on the air (added), near and further out.</summary>
		public static Color Glow(OrbElement e) => Of(e).Glow;
		public static Color Hem(OrbElement e) => Of(e).Hem;
		public static Vector3 Light(OrbElement e) => Of(e).Glow.ToVector3() * 0.9f;

		/// <summary>Whoever sends the stars: one for each place of <paramref name="into"/>, at random by their weights, no two alike.</summary>
		public static void Draw(Span<OrbElement> into) {
			int taken = 0;
			for (int k = 0; k < into.Length; k++) {
				int left = 0;
				for (int e = 1; e < Kinds; e++) {
					left += (taken >> e & 1) == 0 ? kinds[e].Weight : 0;
				}
				int roll = Main.rand.Next(Math.Max(1, left));
				for (int e = 1; e < Kinds; e++) {
					if ((taken >> e & 1) == 0 && (roll -= kinds[e].Weight) < 0) {
						into[k] = (OrbElement)e;
						taken |= 1 << e;
						break;
					}
				}
			}
		}

		/// <summary>The owner's client: a star of <paramref name="element"/> has struck <paramref name="target"/> for <paramref name="done"/>.</summary>
		public static void Infuse(NPC target, OrbElement element, int done, int direction) {
			ref readonly Kind kind = ref Of(element);
			switch (element) {
				case OrbElement.None:
					break;
				case OrbElement.Shocked:
					Shock.Give(target, done, direction);
					break;
				case OrbElement.JadeCurse:
					JadeCurseNPC.Hit(target);
					break;
				case OrbElement.Celled:
					target.AddBuff(ModContent.BuffType<StarCells>(), Ticks);
					break;
				default:
					target.AddBuff(kind.Buff, Ticks);
					break;
			}
		}
	}

	/// <summary>Celled, by a star (<see cref="OrbElements"/>): three cells in an enemy, 60 life a second. On enemies only.</summary>
	public sealed class StarCells : CogpunkBuff
	{
		public override string Texture => "Terraria/Images/Buff_" + BuffID.StardustMinionBleed;

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.buffNoSave[Type] = true;
			BuffID.Sets.GrantImmunityWith[Type].Add(BuffID.StardustMinionBleed);
		}

		public override void Update(NPC npc, ref int buffIndex) {
			if (npc.TryGetGlobalNPC(out OrbFoe foe)) {
				foe.Cells = true;
			}
		}
	}

	/// <summary>
	/// What stars leave on an enemy. <b>Marks</b> (Constellation, user: "enemies hit by shooting stars take 5% extra damage from the next attack (stacks)"): one for each star that struck it, and the next hit of their
	/// sender's weapon takes them all, 5% more for each (<see cref="OrbullomPlayer"/>). They are their sender's alone, whose client works out both the stars and the weapon, so nobody else has to hear of them: each client
	/// keeps its own player's. A body in parts has them on its root. And the cells of <see cref="StarCells"/>, on every side.
	/// </summary>
	public sealed class OrbFoe : GlobalNPC
	{
		internal byte Marks;
		internal bool Cells;
		private int left, flash;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && entity.lifeMax > 5 && !entity.friendly;

		public override void ResetEffects(NPC npc) => Cells = false;

		public static void Mark(NPC npc, int count) {
			if (JadeCurseNPC.Root(npc).TryGetGlobalNPC(out OrbFoe foe)) {
				foe.Marks = (byte)Math.Min(OrbullomChain.MostMarks, foe.Marks + count);
				foe.left = OrbullomChain.MarkTicks;
			}
		}

		public static int Of(NPC npc) => JadeCurseNPC.Root(npc).TryGetGlobalNPC(out OrbFoe foe) ? foe.Marks : 0;

		/// <summary>The hit has taken them.</summary>
		public static void Spend(NPC npc) {
			if (JadeCurseNPC.Root(npc).TryGetGlobalNPC(out OrbFoe foe) && foe.Marks > 0) {
				foe.Marks = 0;
				foe.flash = 10;
			}
		}

		public override void PostAI(NPC npc) {
			if (left > 0 && --left == 0) {
				Marks = 0;
			}
			flash = Math.Max(0, flash - 1);
			if (Cells && !Main.dedServ && Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.BlueTorch, out Dust d)) {
				d.noGravity = true;
				d.velocity *= 0.4f;
				d.scale = 1.2f;
			}
		}

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			if (Cells) {
				npc.lifeRegen = Math.Min(npc.lifeRegen, 0) - OrbElements.CellsRegen;
				damage = Math.Max(damage, 20);
			}
		}

		/// <summary>Its marks: small stars in an arc over it, a thread of light from each to the next. They go up in a flash as the hit takes them.</summary>
		public override void PostDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (Marks == 0 && flash == 0 || OrbullomArt.Motes is not Texture2D motes) {
				return;
			}
			float time = Main.GlobalTimeWrappedHourly;
			Vector2 over = new Vector2(npc.Center.X, npc.position.Y + npc.gfxOffY - 16f) - screenPos;
			if (flash > 0) {
				OrbullomArt.Glow(over, new Color(130, 240, 200, 0) * (flash / 10f), 40f + (10 - flash) * 12f);
			}
			int n = Math.Min((int)Marks, 8);
			Vector2 was = default;
			float wide = MathHelper.Clamp(npc.width * 0.5f + 10f, 18f, 64f), seen = Math.Min(1f, left / 30f);
			for (int k = 0; k < n; k++) {
				float along = n == 1 ? 0f : k / (n - 1f) * 2f - 1f;
				Vector2 at = over + new Vector2(along * wide, -10f + 12f * along * along - (k % 2 == 0 ? 0f : 9f) + 2f * MathF.Round(MathF.Sin(time * 3f + k * 1.7f)));
				if (k > 0) {
					Vector2 way = at - was;
					spriteBatch.Draw(TextureAssets.MagicPixel.Value, was, new Rectangle(0, 0, 1, 1), new Color(90, 200, 160, 0) * (0.7f * seen), way.ToRotation(), new Vector2(0f, 0.5f), new Vector2(way.Length(), 2f),
						SpriteEffects.None, 0f);
				}
				was = at;
			}
			for (int k = 0; k < n; k++) {
				float along = n == 1 ? 0f : k / (n - 1f) * 2f - 1f;
				Vector2 at = over + new Vector2(along * wide, -10f + 12f * along * along - (k % 2 == 0 ? 0f : 9f) + 2f * MathF.Round(MathF.Sin(time * 3f + k * 1.7f)));
				spriteBatch.Draw(motes, new Vector2(MathF.Round(at.X * 0.5f) * 2f, MathF.Round(at.Y * 0.5f) * 2f), new Rectangle(12, 0, 10, 10), Color.White * seen, 0f, new Vector2(5f), 1f, SpriteEffects.None, 0f);
			}
		}
	}
}

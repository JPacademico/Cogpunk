using System;
using Cogpunk.Content.Bosses.TrashTr0m.Buffs;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// What the Enchanted Cog's five weapons share (0.83.0, user: "add one weapon for each class for enchanted cog tier made with enchanted cog and a previous pre hardmode
	/// weapon"): the cog itself in its sizes, spinning in drawn pictures (<c>art/templates/gear2d.py</c>: a quarter turn, its light always from the top left), its sparks, its
	/// glow, and who is nearest. The weapons: <see cref="Cogwrench"/> (melee), <see cref="RunespringBow"/> (ranged), <see cref="Cogmancer"/> (magic), <see
	/// cref="RunespringWhip"/> (summon), <see cref="RunecogLauncher"/> (Mechanist). Each is one older weapon and <see cref="Cost"/> Enchanted Cogs at the anvil the cogs are made at.
	/// </summary>
	public sealed class RuneCogs : ModSystem
	{
		public const int Cost = 6;

		public enum Size { Head, Small, Middle, Saw }

		private const int Kinds = 4;
		private static readonly string[] names = { "RuneCogHead", "RuneCogSmall", "RuneCog", "CogwrenchWheel" };
		private static readonly int[] cells = { 22, 26, 38, CogwrenchData.WheelCell }, frames = { 12, 12, 12, CogwrenchData.WheelPictures };
		private static readonly float[] turns = { MathHelper.PiOver2, MathHelper.PiOver2, MathHelper.PiOver2, CogwrenchData.WheelTurn };      // after which the pictures begin again
		private static readonly Asset<Texture2D>[] sheets = new Asset<Texture2D>[Kinds], lights = new Asset<Texture2D>[Kinds];
		private static Asset<Texture2D> halo;

		public override void Load() {
			const string folder = "Cogpunk/Content/CogCultists/Weapons/";
			for (int k = 0; k < Kinds; k++) {
				sheets[k] = DepthLayers.RequestOptional(folder + names[k]);
				lights[k] = DepthLayers.RequestOptional(folder + names[k] + "_Glow");
			}
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() {
			Array.Clear(sheets);
			Array.Clear(lights);
			halo = null;
		}

		/// <summary>What every one of them lends a combination: its cogs give Tetanus.</summary>
		public static CombinatorTrait Tetanus => new(TraitKind.Debuff, 1f, c: ModContent.BuffType<TetanusDebuff>(), d: RustedCogTetanus.EnemyTicks);

		internal static Vector2 Whole(Vector2 at) => new(MathF.Round(at.X), MathF.Round(at.Y));

		/// <summary>The cog at a place of the world, turned to <paramref name="angle"/> (clockwise), its metal in the light there and its runes at full light.</summary>
		public static void Draw(Vector2 centre, float angle, Size size, float opacity = 1f, bool metal = true, bool mirrored = false) {
			if (!TryPicture(size, angle, out Texture2D sheet, out Texture2D glow, out Rectangle source)) {
				return;
			}
			Vector2 at = Whole(centre - Main.screenPosition), origin = source.Size() * 0.5f;
			SpriteEffects flip = mirrored ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			if (metal) {
				Color light = Color.Lerp(Lighting.GetColor(centre.ToTileCoordinates()), Color.White, 0.40f);
				Main.EntitySpriteDraw(sheet, at, source, light * opacity, 0f, origin, 1f, flip);
			}
			Main.EntitySpriteDraw(glow, at, source, Color.White * opacity, 0f, origin, 1f, flip);
		}

		/// <summary>The picture of a cog turned to <paramref name="angle"/>, and its runes' alone; false while they aren't loaded.</summary>
		public static bool TryPicture(Size size, float angle, out Texture2D sheet, out Texture2D glow, out Rectangle source) {
			int k = (int)size;
			sheet = glow = null;
			source = default;
			if (sheets[k]?.IsLoaded != true || lights[k]?.IsLoaded != true || !float.IsFinite(angle)) {
				return false;
			}
			float share = angle / turns[k] - MathF.Floor(angle / turns[k]);
			source = new Rectangle(0, Math.Clamp((int)(share * frames[k]), 0, frames[k] - 1) * (cells[k] + 2), cells[k], cells[k]);
			sheet = sheets[k].Value;
			glow = lights[k].Value;
			return true;
		}

		/// <summary>Where it was, as light: gold, fainter the longer ago.</summary>
		public static void Trail(Projectile p, Size size, int copies, float strength, bool mirrored = false) {
			int k = (int)size;
			if (sheets[k]?.IsLoaded != true) {
				return;
			}
			Vector2 half = p.Size * 0.5f, origin = new(cells[k] * 0.5f);
			Rectangle source = new(0, 0, cells[k], cells[k]);
			for (int n = Math.Min(copies, p.oldPos.Length) - 1; n >= 1; n--) {
				if (p.oldPos[n] != Vector2.Zero) {
					Main.EntitySpriteDraw(sheets[k].Value, Whole(p.oldPos[n] + half - Main.screenPosition), source, new Color(255, 176, 70, 0) * (strength * (1f - n / (float)copies)), 0f, origin,
						1f, mirrored ? SpriteEffects.FlipHorizontally : SpriteEffects.None);
				}
			}
		}

		public static void Halo(Vector2 centre, float size, float strength) => Halo(centre, size, new Color(255, 170, 60), strength);

		public static void Halo(Vector2 centre, float size, Color colour, float strength) {
			if (halo?.IsLoaded == true && strength > 0f) {
				colour.A = 0;
				Main.EntitySpriteDraw(halo.Value, Whole(centre - Main.screenPosition), null, colour * strength, 0f, halo.Size() * 0.5f, size / halo.Width(), SpriteEffects.None);
			}
		}

		/// <summary>Clients: gold sparks out of a place, thrown along <paramref name="drift"/>.</summary>
		public static void Sparks(Vector2 at, int count, float speed, Vector2 drift = default, float scale = 1f) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at - new Vector2(3f), 6, 6, k % 3 == 0 ? DustID.Enchanted_Gold : DustID.GoldFlame, out Dust d)) {
					d.velocity = drift + Main.rand.NextVector2Circular(speed, speed);
					d.noGravity = k % 2 == 0;
					d.scale = scale * Main.rand.NextFloat(0.8f, 1.25f);
				}
			}
		}

		/// <summary>The nearest enemy within <paramref name="range"/> px that can be seen from there, not <paramref name="but"/> and not one <paramref name="shot"/> can't hit again yet; -1 without one.</summary>
		public static int Nearest(Vector2 from, float range, Projectile shot = null, int but = -1) {
			int best = -1;
			float near = range * range;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.whoAmI == but || !npc.CanBeChasedBy() || shot != null && shot.usesLocalNPCImmunity && shot.localNPCImmunity[npc.whoAmI] != 0) {
					continue;
				}
				float d = Vector2.DistanceSquared(npc.Center, from);
				if (d < near && Collision.CanHitLine(from - new Vector2(2f), 4, 4, npc.position, npc.width, npc.height)) {
					near = d;
					best = npc.whoAmI;
				}
			}
			return best;
		}

		/// <summary>The enemy nearest to <paramref name="from"/> within <paramref name="range"/> px that can be seen from its middle and is another body (a worm's segments are one); -1 without one.</summary>
		public static int NearestOther(NPC from, float range) {
			int best = -1, body = Body(from);
			float near = range * range;
			Vector2 centre = from.Center;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.whoAmI == from.whoAmI || Body(npc) == body || !npc.CanBeChasedBy()) {
					continue;
				}
				float d = Vector2.DistanceSquared(npc.Center, centre);
				if (d < near && Collision.CanHitLine(centre - new Vector2(2f), 4, 4, npc.position, npc.width, npc.height)) {
					near = d;
					best = npc.whoAmI;
				}
			}
			return best;
		}

		private static int Body(NPC npc) => npc.realLife >= 0 && npc.realLife < Main.maxNPCs ? npc.realLife : npc.whoAmI;
	}
}

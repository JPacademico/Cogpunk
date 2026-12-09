using System.Collections.Generic;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Weapons
{
	/// <summary>A rope lash with a brass grip, collars and a weighted cog tip. Uses Terraria's whip motion and collision.</summary>
	public class CogwhipProjectile : CogpunkProjectile
	{
		public const int Segments = 20, TagTicks = 240;
		public const float RangeMultiplier = 0.75f, MultihitFactor = 0.5f;
		public const int FrameWidth = 16, FrameHeight = 20, CollarInterval = 4;
		private static readonly Color RopeColor = new(194, 142, 98);
		private static readonly Vector2 Grip = new(8f, 8f);
		private static readonly List<Vector2> points = new(Segments + 2);

		protected virtual float LashRange => RangeMultiplier;
		protected virtual float LashFalloff => MultihitFactor;
		protected virtual int TagBuff => BuffID.BlandWhipEnemyDebuff;
		protected virtual Color LashColor => RopeColor;

		public override void SetStaticDefaults() => ProjectileID.Sets.IsAWhip[Type] = true;

		public override void SetDefaults() {
			Projectile.DefaultToWhip();
			Projectile.WhipSettings.Segments = Segments;
			Projectile.WhipSettings.RangeMultiplier = LashRange;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(TagBuff, TagTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			Projectile.damage = (int)(Projectile.damage * LashFalloff);
		}

		public override bool PreDraw(ref Color lightColor) {
			points.Clear();
			Projectile.FillWhipControlPoints(Projectile, points);
			if (points.Count < 2) {
				return false;
			}
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Color lashColor = LashColor;
			for (int i = 0; i < points.Count - 1; i++) {
				Vector2 a = points[i];
				Vector2 step = points[i + 1] - a;
				Main.EntitySpriteDraw(pixel, a - Main.screenPosition, new Rectangle(0, 0, 1, 1),
					Lighting.GetColor(a.ToTileCoordinates(), lashColor), step.ToRotation() - MathHelper.PiOver2,
					new Vector2(0.5f, 0f), new Vector2(2f, step.Length() + 1f), SpriteEffects.None);
			}
			int tip = points.Count - 1;
			DrawPart(sheet, points[0], points[1] - points[0], 0);
			for (int i = CollarInterval; i < tip; i += CollarInterval) {
				DrawPart(sheet, points[i], points[i + 1] - points[i], 1);
			}
			DrawPart(sheet, points[tip], points[tip] - points[tip - 1], 2);
			return false;
		}

		private static void DrawPart(Texture2D sheet, Vector2 at, Vector2 direction, int frame) {
			Rectangle source = new(0, frame * FrameHeight, FrameWidth, FrameHeight);
			Main.EntitySpriteDraw(sheet, at - Main.screenPosition, source, Lighting.GetColor(at.ToTileCoordinates()),
				direction.ToRotation() - MathHelper.PiOver2, Grip, 1f, SpriteEffects.None);
		}
	}
}

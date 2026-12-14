using System;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ModLoader;
using R = Cogpunk.Content.Bosses.TarTyrant.Armor.TyrantCapeRigData;

namespace Cogpunk.Content.Bosses.TarTyrant.Armor
{
	/// <summary>
	/// The Tyrant Cape's tar drips (0.38.0, user, 2026-12-14: "tyrant cape should have a tar dripping animation effect so it looks
	/// like its dripping tar"). Visual only, on every client for every wearer whose cape shows (vanilla shows the back equip when no
	/// back accessory hides it: <c>Player.back</c> is the cape's slot).
	/// <para>Down each of the cape's <see cref="R.Columns"/> drip columns (the generator's, <see cref="R"/>: the column's place
	/// per player frame, so a drip rides the cape as it billows) a run of wet tar slides from under the collar to the hem over the
	/// first <see cref="RunShare"/> of a <see cref="SwellMin"/>-<see cref="SwellMax"/>-tick cycle (the hem nearly sweeps the
	/// ground, so most of the dripping shows on the cape), beads under the hem through the sheet's four swell frames, then lets
	/// go: a falling drop (world space, vanilla-like gravity) that splashes
	/// on the first solid tile (two splash frames, a tar splash dust) or is lost in liquid or after <see cref="DropLife"/> ticks.
	/// At most <see cref="MaxDrops"/> a wearer; fixed arrays, nothing allocated per tick (D1). The drawing (<see
	/// cref="TyrantCapeDripLayer"/>) places the swelling drips with vanilla's back-equip transform and tells this where each hangs
	/// in the world, where its drop starts.</para>
	/// </summary>
	public sealed class TyrantCapeDripPlayer : ModPlayer
	{
		public const int SwellMin = 70, SwellMax = 150;           // my calls: a slow ooze, out of step between the columns
		public const float RunShare = 0.7f;                        // the cycle's share spent running down the cape
		public const int MaxDrops = 6, DropLife = 90, SplashTicks = 10;
		public const float Gravity = 0.22f, MaxFall = 7f;

		internal float[] swell;
		internal float[] rate;
		internal Vector2[] hang;                                   // where each column's drip hangs (world), from the last drawing
		internal uint[] hangSeen;
		internal Vector2[] dropPos, dropVel;
		internal int[] dropAge;                                   // 0: free; > 0 falling; < 0 splashing (ticks left as -n)
		internal bool[] dropFlip;
		internal static int CapeSlot { get; set; } = -1;

		/// <summary>The arrays, made the first time this wearer's cape shows (never for the game's player clones or players
		/// without the cape), once.</summary>
		private void EnsureArrays() {
			if (swell != null) {
				return;
			}
			swell = new float[R.Columns];
			rate = new float[R.Columns];
			hang = new Vector2[R.Columns];
			hangSeen = new uint[R.Columns];
			dropPos = new Vector2[MaxDrops];
			dropVel = new Vector2[MaxDrops];
			dropAge = new int[MaxDrops];
			dropFlip = new bool[MaxDrops];
			for (int k = 0; k < R.Columns; k++) {
				swell[k] = k / (float)R.Columns;                   // out of step from the start
				rate[k] = 1f / ((SwellMin + SwellMax) / 2);
			}
		}

		internal bool CapeShows => CapeSlot > 0 && Player.back == CapeSlot && !Player.dead;

		public override void PostUpdate() {
			if (Main.dedServ) {
				return;
			}
			bool shows = CapeShows;
			if (shows) {
				EnsureArrays();
			}
			if (swell == null) {
				return;
			}
			for (int k = 0; k < R.Columns; k++) {
				if (!shows) {
					continue;
				}
				swell[k] += rate[k];
				if (swell[k] < 1f) {
					continue;
				}
				swell[k] = 0f;
				rate[k] = 1f / Main.rand.Next(SwellMin, SwellMax + 1);
				if (Main.GameUpdateCount - hangSeen[k] <= 2) {
					Release(hang[k]);                              // only from where it was last drawn (on screen)
				}
			}
			for (int d = 0; d < MaxDrops; d++) {
				UpdateDrop(d);
			}
		}

		private void Release(Vector2 at) {
			for (int d = 0; d < MaxDrops; d++) {
				if (dropAge[d] != 0) {
					continue;
				}
				dropPos[d] = at;
				dropVel[d] = new Vector2(Player.velocity.X * 0.5f, Player.velocity.Y * 0.5f);
				dropAge[d] = 1;
				dropFlip[d] = Player.gravDir < 0f;
				return;
			}
		}

		private void UpdateDrop(int d) {
			if (dropAge[d] == 0) {
				return;
			}
			if (dropAge[d] < 0) {
				dropAge[d]++;                                     // the splash plays out
				return;
			}
			float g = dropFlip[d] ? -1f : 1f;
			dropVel[d].Y = MathHelper.Clamp(dropVel[d].Y + Gravity * g, -MaxFall, MaxFall);
			dropVel[d].X *= 0.96f;
			Vector2 next = dropPos[d] + dropVel[d];
			if (!MathSafety.IsFinite(next) || ++dropAge[d] > DropLife || !TileSafety.InWorld((int)(next.X / 16f), (int)(next.Y / 16f), 2)) {
				dropAge[d] = 0;
				return;
			}
			if (Collision.WetCollision(next - new Vector2(1f), 2, 2)) {
				dropAge[d] = 0;                                    // lost in the water
				return;
			}
			if (Collision.SolidCollision(next - new Vector2(1f, dropFlip[d] ? 2f : 0f), 2, 2)) {
				dropAge[d] = -SplashTicks;                        // a splash where it lands
				if (CogpunkClientConfig.RollEffect()) {
					SafeSpawn.TryNewDust(dropPos[d] - new Vector2(4f), 8, 4, ModContent.DustType<TarSplash>(), out _);
				}
				return;
			}
			dropPos[d] = next;
		}

		public override void OnRespawn() {
			if (dropAge != null) {
				Array.Clear(dropAge);
			}
		}
	}

	/// <summary>
	/// Draws the Tyrant Cape's drips right after the back equip (vanilla's <c>DrawPlayer_10_BackAcc</c>), with its transform
	/// (decompiled: the frame's centre at <c>Position + bodyPosition + (width / 2, height - bodyFrame.Height / 2 + 4)</c>, floored,
	/// turned by <c>bodyRotation</c>, mirrored by <c>playerEffect</c>), its lighting (<c>colorArmorBody</c>) and its dye
	/// (<c>cBack</c>): the swelling drip under each column, then the falling drops and splashes in the world. Not for after-images.
	/// </summary>
	public sealed class TyrantCapeDripLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> sheet;
		private const int RunCellHeight = 8;                       // the run's four art rows

		/// <summary>A point of the back-equip frame (from its centre, facing right) as drawn: mirrored for the facing and gravity.</summary>
		private static Vector2 Place(float x, float y, bool flipX, bool flipY) => new(flipX ? -x : x, flipY ? -y : y);

		public override void Load() {
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Content/Bosses/TarTyrant/Armor/TyrantCapeDrip")) {
				sheet = ModContent.Request<Texture2D>("Cogpunk/Content/Bosses/TarTyrant/Armor/TyrantCapeDrip");
			}
		}

		public override void Unload() {
			sheet = null;
			TyrantCapeDripPlayer.CapeSlot = -1;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.BackAcc);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (TyrantCapeDripPlayer.CapeSlot < 0) {
				TyrantCapeDripPlayer.CapeSlot = EquipLoader.GetEquipSlot(Mod, TyrantCape.CapeEquipName, EquipType.Back);
			}
			return TyrantCapeDripPlayer.CapeSlot > 0 && drawInfo.drawPlayer.back == TyrantCapeDripPlayer.CapeSlot && drawInfo.shadow == 0f
				&& sheet?.IsLoaded == true;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (!player.TryGetModPlayer(out TyrantCapeDripPlayer drips) || drips.swell == null) {
				return;
			}
			Texture2D tex = sheet.Value;
			int frame = Math.Clamp(player.bodyFrame.Y / Math.Max(1, player.bodyFrame.Height), 0, R.Frames - 1);
			Vector2 centre = (drawInfo.Position - Main.screenPosition + player.bodyPosition
				+ new Vector2(player.width / 2, player.height - player.bodyFrame.Height / 2) + new Vector2(0f, 4f)).Floor();
			bool flipX = (drawInfo.playerEffect & SpriteEffects.FlipHorizontally) != 0;
			bool flipY = (drawInfo.playerEffect & SpriteEffects.FlipVertically) != 0;
			Vector2 half = drawInfo.bodyVect;                       // vanilla's origin for the back equip
			float rotation = player.bodyRotation;
			int cell = R.DripCell;
			bool live = !Main.gameMenu && player.whoAmI >= 0 && player.whoAmI < Main.maxPlayers;
			for (int k = 0; k < R.Columns; k++) {
				int top = R.DripTop[frame * R.Columns + k];
				if (top < 0) {
					continue;
				}
				float swell = drips.swell[k];
				int run = R.RunTop[frame * R.Columns + k];
				bool running = swell < TyrantCapeDripPlayer.RunShare && run >= 0 && run < top - RunCellHeight;
				// the run's top slides from under the collar until its head meets the hem; then the bead swells there
				float y = running ? MathF.Round(MathHelper.Lerp(run, top - RunCellHeight, swell / TyrantCapeDripPlayer.RunShare) / 2f) * 2f : top;
				Vector2 at = centre + Place(R.ColumnX[k] + 1f - half.X, y - half.Y, flipX, flipY).RotatedBy(rotation);
				int f = running ? R.Run : R.Swell + Math.Clamp((int)((swell - TyrantCapeDripPlayer.RunShare) / (1f - TyrantCapeDripPlayer.RunShare)
					* R.SwellFrames), 0, R.SwellFrames - 1);
				Rectangle src = new(0, f * (cell + 2), cell, cell);
				drawInfo.DrawDataCache.Add(new DrawData(tex, at, src, drawInfo.colorArmorBody, rotation, new Vector2(cell / 2f, 0f), 1f,
					flipY ? SpriteEffects.FlipVertically : SpriteEffects.None) { shader = drawInfo.cBack });
				if (live) {
					drips.hang[k] = centre + Place(R.ColumnX[k] + 1f - half.X, top - half.Y, flipX, flipY).RotatedBy(rotation) + Main.screenPosition;
					drips.hangSeen[k] = Main.GameUpdateCount;
				}
			}
			for (int d = 0; d < TyrantCapeDripPlayer.MaxDrops; d++) {
				int age = drips.dropAge[d];
				if (age == 0) {
					continue;
				}
				int f = age > 0 ? R.Falling : R.Splash + Math.Clamp((TyrantCapeDripPlayer.SplashTicks + age) * R.SplashFrames / TyrantCapeDripPlayer.SplashTicks,
					0, R.SplashFrames - 1);
				Rectangle src = new(0, f * (cell + 2), cell, cell);
				Vector2 world = drips.dropPos[d];
				Vector2 origin = age > 0 ? new Vector2(cell / 2f, 0f) : new Vector2(cell / 2f, cell);
				Vector2 screen = (world - Main.screenPosition).Floor();
				Color light = Lighting.GetColor(world.ToTileCoordinates());
				drawInfo.DrawDataCache.Add(new DrawData(tex, new Vector2(MathF.Round(screen.X / 2f) * 2f, MathF.Round(screen.Y / 2f) * 2f), src, light,
					0f, origin, 1f, drips.dropFlip[d] ? SpriteEffects.FlipVertically : SpriteEffects.None) { shader = drawInfo.cBack });
			}
		}
	}
}

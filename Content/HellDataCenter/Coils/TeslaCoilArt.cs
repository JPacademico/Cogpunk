using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Coils
{
	/// <summary>
	/// What a Tesla coil's charge looks and sounds like (0.99.0, user, 2026-12-30: "Improve the effects of the tesla coils towers from the data center area"), clients only: the coils on the screen (<see cref="Saw"/>, from their tiles) are
	/// drawn over the tiles sixty times a second.
	/// <list type="bullet">
	/// <item><b>Charging</b>: five rings of glass round the winding light from the foot up, one every two seconds, each with a tick; light climbs from one to the next.</item>
	/// <item><b>Full</b>: the torus burns, streamers leap off it, motes are drawn in from as far as it reaches (<see cref="TeslaCoilEntity.Reach"/>): whoever sees them drift stands too near.</item>
	/// <item><b>Somebody near</b>: thin light feels its way to them, longer and longer, a rising whine with it. Then the stroke (<see cref="TeslaBolt"/>).</item>
	/// <item><b>After it</b>: dark, the winding red-hot, smoke.</item>
	/// <item><b>Fed</b> (0.102.0, <see cref="Vault.CoilVault"/>): what is electric blue on every other coil is green on one that has killed an enemy, its glass also while it is dark, and a low green light never leaves its foot.</item>
	/// </list>
	/// </summary>
	public sealed class TeslaCoilArt : ModSystem
	{
		/// <summary>The lights' sheet (art/helldatacenter/make_tesla_coil_art.py): whole pictures of the coil, side by side.</summary>
		private const int CellW = 48, CellH = 144, Stride = CellW + 2, Rings = 5, Alive = 5, AliveFrames = 4, Hot = 9, Glass = 10, HotTicks = 100;
		private const int Most = 12, SeenTicks = 20;

		private struct Seen
		{
			public Point16 At;
			public uint When;
			public int Lit;                                      // rings lit when last looked at: a tick for each new one
			public float Feel;                                   // 0..1: how far its light has come to whoever it feels
			public Vector2 From, Whom;
		}

		private static readonly Seen[] seen = new Seen[Most];
		private static Asset<Texture2D> lights, fedLights, halo;

		public override void Load() {
			lights = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Coils/TeslaCoil_Lights");
			fedLights = DepthLayers.RequestOptional("Cogpunk/Content/HellDataCenter/Coils/TeslaCoil_FedLights");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() => lights = fedLights = halo = null;

		public override void ClearWorld() => Array.Clear(seen);

		internal static bool TryCoil(int left, int top, out TeslaCoilEntity coil) {
			coil = TileEntity.ByPosition.TryGetValue(new Point16(left, top), out TileEntity it) ? it as TeslaCoilEntity : null;
			return coil != null;
		}

		internal static float RingLit(float charge, int ring) => MathHelper.Clamp(charge * Rings - ring, 0f, 1f);

		/// <summary>How hot the winding still is (1 as it has struck).</summary>
		internal static float Heat(TeslaCoilEntity coil) => coil.Struck && coil.Elapsed < HotTicks ? 1f - coil.Elapsed / (float)HotTicks : 0f;

		internal static void Halo(SpriteBatch sb, Vector2 at, float size, Color colour, float strength) => Halo(sb, at, new Vector2(size), colour, strength);

		private static void Halo(SpriteBatch sb, Vector2 at, Vector2 size, Color colour, float strength) {
			if (halo?.IsLoaded == true && strength > 0.01f) {
				sb.Draw(halo.Value, at, null, new Color(colour.R, colour.G, colour.B, 0) * strength, 0f, halo.Size() * 0.5f, size / halo.Size(), SpriteEffects.None, 0f);
			}
		}

		// ---- which are on the screen --------------------------------------------------------------------------------------------------------------------------------

		/// <summary>A coil drawn this frame, by its upper left tile: kept in the slot it had, else in the stalest.</summary>
		internal static void Saw(int left, int top) {
			Point16 at = new(left, top);
			int slot = 0;
			for (int k = 0; k < Most; k++) {
				if (seen[k].At == at) {
					slot = k;
					break;
				}
				if (seen[k].When < seen[slot].When) {
					slot = k;
				}
			}
			if (seen[slot].At != at) {
				seen[slot] = new Seen { At = at, Lit = -1 };
			}
			seen[slot].When = Main.GameUpdateCount;
		}

		private static int SlotOf(int left, int top) {
			for (int k = 0; k < Most; k++) {
				if (seen[k].At.X == left && seen[k].At.Y == top && seen[k].When > 0) {
					return k;
				}
			}
			return -1;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu) {
				return;
			}
			for (int k = 0; k < Most; k++) {
				ref Seen it = ref seen[k];
				if (it.When == 0 || Main.GameUpdateCount - it.When > SeenTicks || !TryCoil(it.At.X, it.At.Y, out TeslaCoilEntity coil)) {
					it.When = 0;
					continue;
				}
				Live(ref it, coil);
			}
		}

		private static void Live(ref Seen it, TeslaCoilEntity coil) {
			int lit = Math.Min(Rings, (int)(coil.Charge * Rings));
			if (it.Lit >= 0 && lit > it.Lit) {
				bool full = lit == Rings;
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.55f + 0.2f * lit, Volume = 0.16f + 0.03f * lit, MaxInstances = 4 }, coil.Crown);
				if (full) {
					SoundEngine.PlaySound(SoundID.Item122 with { Pitch = 0.55f, Volume = 0.3f, MaxInstances = 3 }, coil.Crown);
				}
			}
			it.Lit = lit;
			float heat = Heat(coil);
			if (heat > 0.2f && Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(coil.Crown + new Vector2(-12f, 14f), 24, 70, DustID.Smoke, out Dust smoke)) {
				smoke.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), -Main.rand.NextFloat(0.6f, 1.5f));
				smoke.scale = 1.1f;
				smoke.noGravity = true;
			}
			if (!coil.Full) {
				it.Feel = 0f;
				return;
			}
			if (Main.rand.NextBool(70)) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.3f, Volume = 0.12f, MaxInstances = 4 }, coil.Crown);
			}
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				Mote(coil);
			}
			if (coil.TryFindNearest(out int who, out Vector2 from)) {
				if (it.Feel <= 0f) {
					SoundEngine.PlaySound(SoundID.DD2_LightningAuraZap with { Pitch = 0.6f, Volume = 0.35f, MaxInstances = 2 }, coil.Crown);
				}
				it.Feel = Math.Min(1f, it.Feel + 1f / TeslaCoilEntity.FeelTicks);
				it.From = from;
				it.Whom = who >= 0 ? Main.player[who].Center : Main.npc[-who - 1].Center;
			}
			else {
				it.Feel = Math.Max(0f, it.Feel - 2f / TeslaCoilEntity.FeelTicks);
			}
		}

		/// <summary>A speck at the edge of its reach, drawn in: the edge is where they come from.</summary>
		private static void Mote(TeslaCoilEntity coil) {
			Rectangle body = coil.Body;
			Vector2 near = new(Main.rand.NextFloat(body.Left, body.Right), Main.rand.NextFloat(body.Top, body.Bottom));
			Vector2 out2 = Main.rand.NextVector2Unit();
			near.X = MathF.Abs(out2.X) > 0.3f ? out2.X > 0f ? body.Right : body.Left : near.X;
			near.Y = MathF.Abs(out2.Y) > 0.7f ? out2.Y > 0f ? body.Bottom : body.Top : near.Y;
			Vector2 at = near + out2 * TeslaCoilEntity.Reach;
			if (!Collision.SolidCollision(at - new Vector2(2f), 4, 4) && SafeSpawn.TryNewDust(at - new Vector2(4f), 1, 1, TeslaBolt.Speck(coil.Fed), out Dust d)) {
				d.noGravity = true;
				d.noLight = true;
				d.velocity = (coil.Crown - at).SafeNormalize(Vector2.Zero) * Main.rand.NextFloat(1.2f, 2.4f);
				d.scale = Main.rand.NextFloat(0.7f, 1.05f);
			}
		}

		// ---- drawn --------------------------------------------------------------------------------------------------------------------------------------------------------

		private static uint Dice(int a, int b) {
			unchecked {
				uint h = (2166136261u ^ (uint)a) * 16777619u;
				h = (h ^ (uint)b) * 16777619u;
				h = (h ^ (h >> 15)) * 2246822519u;
				return h ^ (h >> 13);
			}
		}

		/// <summary>Over the tiles (<c>ModTile.SpecialDraw</c>): the coil whose upper left tile is at (<paramref name="left"/>, <paramref name="top"/>).</summary>
		internal static void Draw(SpriteBatch sb, int left, int top) {
			if (!TryCoil(left, top, out TeslaCoilEntity coil)) {
				return;
			}
			bool fed = coil.Fed;
			Asset<Texture2D> sheet = fed && fedLights?.IsLoaded == true ? fedLights : lights;
			if (sheet?.IsLoaded != true) {
				return;
			}
			Color hue = TeslaBolt.Hue(fed);
			Vector2 at = new(left * 16 - (int)Main.screenPosition.X, top * 16 - (int)Main.screenPosition.Y);
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			float charge = coil.Charge, heat = Heat(coil), clock = Main.GlobalTimeWrappedHourly;
			void Cell(int cell, float strength) {
				if (strength > 0.01f) {
					sb.Draw(sheet.Value, at, new Rectangle(cell * Stride, 0, CellW, CellH), Color.White * Math.Min(1f, strength));
				}
			}
			if (fed) {
				Halo(sb, at + new Vector2(24f, 128f), new Vector2(120f, 60f), hue, 0.30f + 0.06f * MathF.Sin(clock * 1.7f + left));
				Cell(Glass, 1f);
			}
			Cell(Hot, heat);
			Halo(sb, at + new Vector2(24f, 76f), new Vector2(90f, 150f), new Color(255, 110, 30), 0.35f * heat);
			for (int k = 0; k < Rings; k++) {
				float lit = RingLit(charge, k);
				lit *= lit;
				Halo(sb, at + new Vector2(24f, RingY(k)), new Vector2(86f, 44f), hue, 0.34f * lit * (0.88f + 0.12f * MathF.Sin(clock * 4f + k)));
				Cell(k, lit);
			}
			int slot = SlotOf(left, top);
			if (coil.Full) {
				float beat = calm ? 0.8f : 0.72f + 0.28f * MathF.Sin(clock * 9f + left);
				Halo(sb, at + new Vector2(24f, 18f), new Vector2(150f, 100f), hue, 0.55f * beat);
				Cell(Alive + (calm ? 0 : (int)(Main.GameUpdateCount / 4 % AliveFrames)), 1f);
			}
			else if (charge < 0.2f) {
				return;                                             // nothing leaps yet
			}
			if (!LightningFx.Open(sb)) {
				return;
			}
			int who = left * 131 + top;
			if (!coil.Full) {
				Climb(sb, at, charge, who, fed);
			}
			else {
				Streamers(sb, at, who, calm, fed);
				if (slot >= 0 && seen[slot].Feel > 0.02f) {
					Feelers(sb, seen[slot], who, fed);
				}
			}
			LightningFx.Shut(sb);
		}

		/// <summary>The middle of ring <paramref name="k"/>, px under the coil's top.</summary>
		private static float RingY(int k) => 103f - 16f * k;

		/// <summary>Now and then a spark from the ring that is lit to the next, up either side of the winding.</summary>
		private static void Climb(SpriteBatch sb, Vector2 at, float charge, int who, bool fed) {
			const int Window = 26, Lasts = 9;
			int round = (int)(Main.GameUpdateCount / Window), age = (int)(Main.GameUpdateCount % Window), top = Math.Min(Rings - 1, (int)(charge * Rings));
			uint dice = Dice(who, round);
			if (top < 1 || age >= Lasts || (dice & 3) == 0) {
				return;
			}
			int k = (int)(dice >> 4) % top;
			float side = (dice & 8) != 0 ? 14f : -14f;
			ArcLook look = ArcLook.Of(TeslaBolt.Hue(fed), 0.9f * (1f - age / (float)Lasts), dice % 89);
			(look.Core, look.Strands, look.Sway, look.Wide, look.Glow, look.Forks) = (TeslaBolt.Core(fed), 1, 7f, 1f, 8f, 0f);
			LightningFx.Arc(sb, at + new Vector2(24f + side, RingY(k)), at + new Vector2(24f + side * 0.9f, RingY(k + 1)), look);
		}

		/// <summary>Off the full torus into the air: three at a time, each from somewhere else on its rim, up and out.</summary>
		private static void Streamers(SpriteBatch sb, Vector2 at, int who, bool calm, bool fed) {
			for (int k = 0; k < (calm ? 1 : 3); k++) {
				int lasts = calm ? 40 : 13 + k * 3, round = (int)((Main.GameUpdateCount + k * 7) / lasts), age = (int)((Main.GameUpdateCount + k * 7) % lasts);
				uint dice = Dice(who + k * 977, round);
				float turn = -MathHelper.Pi * (0.04f + 0.92f * (dice % 1000) / 1000f), far = 34f + (dice >> 10) % 40;
				Vector2 way = new(MathF.Cos(turn), MathF.Sin(turn) * 0.85f), root = at + new Vector2(24f + way.X * 21f, 18f + way.Y * 9f);
				float t = age / (float)lasts;
				ArcLook look = ArcLook.Of(TeslaBolt.Hue(fed), 1.15f * (1f - t * t), dice % 97);
				(look.Core, look.Strands, look.Sway, look.Wide, look.Glow, look.Forks, look.Front) = (TeslaBolt.Core(fed), 1, 12f, 1.2f, 11f, 0.5f, Math.Min(1f, t * 5f + 0.2f));
				LightningFx.Arc(sb, root, root + way * far, look);
			}
		}

		/// <summary>Thin light on its way to whoever stands too near: two threads, a little further with every tick.</summary>
		private static void Feelers(SpriteBatch sb, in Seen it, int who, bool fed) {
			Vector2 a = it.From - Main.screenPosition, b = it.Whom - Main.screenPosition;
			for (int k = 0; k < 2; k++) {
				ArcLook look = ArcLook.Of(TeslaBolt.Hue(fed), 0.35f + 0.55f * it.Feel, who % 53 + k * 19);
				(look.Core, look.Strands, look.Sway, look.Wide, look.Glow, look.Forks, look.Front) = (TeslaBolt.Core(fed), 1, 26f, 0.7f, 8f, 0.25f, Math.Min(0.96f, it.Feel * (0.85f + 0.15f * k)));
				LightningFx.Arc(sb, a, b, look);
			}
		}
	}
}

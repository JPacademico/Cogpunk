using System;
using System.Collections.Generic;
using Cogpunk.Content.Gems.Buffs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.Shaders;
using Terraria.ID;
using Terraria.ModLoader;
using D = Cogpunk.Content.Gems.JadeStoneData;

namespace Cogpunk.Content.Gems
{
	/// <summary>How far the jade has somebody, as it is seen (clients): what the curse says, a little late, so that it climbs.</summary>
	internal struct JadeLook
	{
		public const int CrackTicks = 36, SealTicks = 30;

		/// <summary>0 .. 1: how much of them is stone. <see cref="Flash"/>: the moment they turn. <see cref="Age"/>: ticks as a statue, -1 no statue. <see cref="Left"/>: ticks until they wake.</summary>
		public float Amount, Flash;
		public int Age, Left;
		private bool begun;

		public readonly bool Shows => begun && (Amount > 0.01f || Age >= 0);
		public readonly float Crack => Age >= 0 && Left < CrackTicks ? 1f - Math.Max(0, Left) / (float)CrackTicks : 0f;

		/// <summary>One tick on: <paramref name="share"/> of them cursed (its stacks of those it takes), or a statue for another <paramref name="left"/> ticks. True as a statue breaks.</summary>
		public bool Tick(float share, bool stone, int left) {
			if (!begun) {
				(begun, Age) = (true, -1);
			}
			bool broke = false;
			if (stone) {
				Age++;
				Left = left;
				Amount = Math.Min(1f, Amount + 0.12f);
				if (Age == 0) {
					Flash = 1f;
				}
			}
			else {
				broke = Age >= 0;
				Age = -1;
				if (broke) {
					Amount = share;                                   // the shell falls off at once
				}
				Amount += Math.Clamp(MathHelper.Clamp(share, 0f, 0.95f) - Amount, -0.02f, 0.035f);
			}
			Flash = Math.Max(0f, Flash - 0.07f);
			return broke;
		}

		public void Clear() => this = default;
	}

	/// <summary>
	/// What the jade curse looks like (0.93.0, user: "improve/rework the visual effects for jade curse and jade petrification so it looks cooler and not just a green paint on the target"). Clients only.
	/// <list type="bullet">
	/// <item><b>The curse</b> climbs: the target's own picture turns to jade from the feet up, as much of it as the curse has stacks of those it needs, a burning edge where the stone ends and veins of it that run
	/// ahead (<c>JadeStone.fxc</c>, <see cref="Open"/> for enemies, <see cref="JadeStoneShaderData"/> for players).</item>
	/// <item><b>The statue</b>: a seal comes down on it (<see cref="DrawSeal"/>), all of it is stone, veined and polished, raw jade grows at its feet (<see cref="Bloom"/>); before it wakes it cracks, and then its
	/// shell flies off in splinters (<see cref="Shatter"/>).</item>
	/// </list>
	/// <para>An enemy is drawn in a batch of its own with the shader, the game's before and after it (<see cref="JadeStoneNPC"/>); the parts of one body share theirs. No more than <see cref="Most"/> batches a frame
	/// (D1): whoever comes after those, or without the shader, is tinted green as ever. A batch left open by a drawing that threw is closed before the next enemy's, and after the last (D0).</para>
	/// </summary>
	public sealed class JadeStoneArt : ModSystem
	{
		private const string Path = "Cogpunk/Assets/Effects/JadeStone";
		private const int Most = 28, MostBits = 180;
		private static Asset<Effect> shader;
		private static Asset<Texture2D> noise, bloom, seal, bits;
		private static int batches, openFor = -1;
		private static byte[] draws;                                   // by enemy type: 0 not looked at, 1 the game draws it, 2 it draws itself

		private struct Bit
		{
			public Vector2 At, Speed;
			public float Turn, Spin;
			public int Life;
			public byte Kind;
		}

		private static readonly Bit[] pool = new Bit[MostBits];
		private static int next, alive;

		internal static bool Ready => shader?.IsLoaded == true && noise?.IsLoaded == true;
		/// <summary>Another enemy can be drawn through the shader this frame.</summary>
		internal static bool Room => Ready && batches < Most;
		/// <summary>The shader's number among the dyes (0: none): what a player's pieces are drawn with.</summary>
		internal static int Dye { get; private set; }

		private static readonly Vector3[] ramp = { V(7, 48, 37), V(18, 70, 58), V(30, 114, 88), V(61, 162, 122), V(93, 201, 140), V(123, 217, 167), V(196, 250, 214) };      // the palette's JadeyJade and a Ghost
		private static readonly string[] rampNames = { "uC0", "uC1", "uC2", "uC3", "uC4", "uC5", "uC6" };
		private static readonly Vector3 hot = V(226, 252, 210), vein = V(96, 240, 140);

		private static Vector3 V(int r, int g, int b) => new(r / 255f, g / 255f, b / 255f);

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset(Path)) {
				shader = ModContent.Request<Effect>(Path);
				GameShaders.Armor.BindShader(DyeKey, new JadeStoneShaderData(shader, "P0"));
				Dye = GameShaders.Armor.GetShaderIdFromItemId(DyeKey);
			}
			noise = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/PlasmaNoise");
			bloom = DepthLayers.RequestOptional("Cogpunk/Content/Gems/JadeBloom");
			seal = DepthLayers.RequestOptional("Cogpunk/Content/Gems/JadeSeal");
			bits = DepthLayers.RequestOptional("Cogpunk/Content/Gems/JadeBits");
			try {
				On_Main.DrawNPCs += static (orig, self, behindTiles) => {
					try {
						orig(self, behindTiles);
					}
					finally {
						Close(Main.spriteBatch);
					}
				};
				On_Main.DrawCachedNPCs += static (orig, self, cache, behindTiles) => {
					try {
						orig(self, cache, behindTiles);
					}
					finally {
						Close(Main.spriteBatch);
					}
				};
			}
			catch (Exception e) {
				SafeLog.Error("JadeStone.Detours", e);
			}
		}

		/// <summary>No item has it: a dye is bound to an item's number, and this one is nobody's to wear.</summary>
		private const int DyeKey = -930001;

		public override void Unload() {
			shader = null;
			noise = bloom = seal = bits = null;
			draws = null;
			Dye = 0;
			openFor = -1;
			Clear();
		}

		public override void OnWorldUnload() => Clear();

		private static void Clear() {
			Array.Clear(pool);
			alive = 0;
		}

		/// <summary>A new frame.</summary>
		public override void ModifyTransformMatrix(ref Terraria.Graphics.SpriteViewMatrix Transform) => batches = 0;

		// --- the shader ---

		internal static bool Set(float amount, float crack, float flash, float seed, Vector4 frame, bool down) {
			if (!Ready) {
				return false;
			}
			Effect fx = shader.Value;
			EffectParameterCollection p = fx.Parameters;
			p["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly % 1000f);
			p["uSeed"]?.SetValue(seed);
			p["uAmount"]?.SetValue(amount);
			p["uCrack"]?.SetValue(crack);
			p["uFlash"]?.SetValue(flash);
			p["uZoom"]?.SetValue(Math.Max(0.25f, Main.GameViewMatrix.Zoom.X));
			p["uFrame"]?.SetValue(frame);
			p["uDown"]?.SetValue(down ? 1f : 0f);
			p["uCalm"]?.SetValue(CogpunkClientConfig.Instance?.ReduceFlashing == true ? 1f : 0f);
			for (int k = 0; k < ramp.Length; k++) {
				p[rampNames[k]]?.SetValue(ramp[k]);
			}
			p["uHot"]?.SetValue(hot);
			p["uVein"]?.SetValue(vein);
			GraphicsDevice device = Main.instance.GraphicsDevice;
			device.Textures[1] = noise.Value;
			device.SamplerStates[1] = SamplerState.LinearWrap;
			return true;
		}

		/// <summary>From an enemy's drawing, before it: a batch with the shader, for all of its body if it has parts (they are drawn one after another, and look alike). False: it is drawn as ever.</summary>
		internal static bool Open(SpriteBatch sb, NPC npc, NPC root, in JadeLook look) {
			bool parts = npc.realLife >= 0 || root.whoAmI != npc.whoAmI;
			if (parts && openFor == root.whoAmI) {
				return true;
			}
			Close(sb);
			if (!Ready || batches >= Most) {
				return false;
			}
			Vector4 frame = Vector4.Zero;
			if (!parts && look.Amount < 0.999f && DrawnByTheGame(npc.type) && TextureAssets.Npc[npc.type]?.IsLoaded == true) {
				Texture2D sheet = TextureAssets.Npc[npc.type].Value;
				frame = new Vector4(npc.frame.X / (float)sheet.Width, npc.frame.Y / (float)sheet.Height, npc.frame.Width / (float)sheet.Width, npc.frame.Height / (float)sheet.Height);
			}
			if (!Set(look.Amount, look.Crack, look.Flash, root.whoAmI * 0.137f % 1f, frame, Math.Abs(MathHelper.WrapAngle(npc.rotation)) > 2.2f)) {
				return false;
			}
			sb.End();
			batches++;
			openFor = parts ? root.whoAmI : Main.maxNPCs + 1;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, shader.Value, Main.GameViewMatrix.TransformationMatrix);
			return true;
		}

		/// <summary>The game's own batch again, if one of these is open.</summary>
		internal static void Close(SpriteBatch sb) {
			if (openFor < 0) {
				return;
			}
			openFor = -1;
			sb.End();
			Main.instance.GraphicsDevice.Textures[1] = null;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
		}

		/// <summary>Whether the batch that is open goes on with this enemy.</summary>
		internal static bool GoesOn(NPC root) => openFor == root.whoAmI;

		/// <summary>An enemy whose picture is its frame of its sheet: the game's own, and a mod's that leaves its drawing to the game. Others lay their pieces from sheets of their own: the stone takes those patch by
		/// patch.</summary>
		private static bool DrawnByTheGame(int type) {
			if (draws == null || draws.Length != NPCLoader.NPCCount) {
				draws = new byte[NPCLoader.NPCCount];
			}
			if (type < 0 || type >= draws.Length) {
				return false;
			}
			if (draws[type] == 0) {
				ModNPC npc = NPCLoader.GetNPC(type);
				System.Reflection.MethodInfo own = npc?.GetType().GetMethod(nameof(ModNPC.PreDraw), new[] { typeof(SpriteBatch), typeof(Vector2), typeof(Color) });
				draws[type] = own == null || own.DeclaringType == typeof(ModNPC) ? (byte)1 : (byte)2;
			}
			return draws[type] == 1;
		}

		// --- round a statue ---

		private static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		/// <summary>Raw jade out of the ground at the feet of a statue <paramref name="wide"/> px wide and <paramref name="high"/> px high, its foot at <paramref name="foot"/> (screen px): it grows in a few ticks, the
		/// middle first, and stands before them (<paramref name="front"/>: low) or behind. Under one that <paramref name="hangs"/> in the air it grows downwards, behind it only. Given to <paramref name="draw"/>
		/// piece by piece.</summary>
		internal static void Bloom(Vector2 foot, int wide, int high, int age, int seed, Color light, bool front, bool hangs, Action<Texture2D, Vector2, Rectangle, Color, SpriteEffects> draw) {
			if (bloom?.IsLoaded != true || age < 0 || front && hangs) {
				return;
			}
			if (hangs) {
				wide = wide * 2 / 3;
				foot.Y -= high * 0.3f;
			}
			int count = Math.Clamp(wide / 17 + 1, 3, 12), most = Math.Clamp((int)(hangs ? high * 0.5f + 6f : front ? high * 0.40f + 4f : high * 0.80f + 8f), 12, D.BloomHigh);
			for (int k = 0; k < count; k++) {
				if ((k & 1) == 0 != front && !hangs) {
					continue;
				}
				float along = k / (float)(count - 1) * 2f - 1f, out_ = MathF.Abs(along);
				float t = MathHelper.Clamp((age - 2f - out_ * 5f) / 7f, 0f, 1f);
				if (t <= 0f) {
					continue;
				}
				t = 1f + 1.7f * MathF.Pow(t - 1f, 3f) + 0.7f * MathF.Pow(t - 1f, 2f);                       // a little too far, and back
				int kind = ((seed * 7 + k * 3) % 5 + (out_ > 0.6f ? 2 : 0)) % D.Blooms, up = Math.Clamp((int)Even(t * most), 0, D.BloomHigh);
				float x = foot.X + along * (wide * 0.5f + (hangs ? 0f : 5f)) - D.BloomWide * 0.5f;
				Vector2 at = new(Even(x), Even(foot.Y) + (hangs ? -2f : 2f - up));
				SpriteEffects flip = ((seed + k) & 1) == 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
				draw(bloom.Value, at, new Rectangle(kind * (D.BloomWide + 2), 0, D.BloomWide, up), light, hangs ? flip | SpriteEffects.FlipVertically : flip);
			}
		}

		/// <summary>The seal at <paramref name="at"/> (screen px), <paramref name="age"/> ticks after it began to come down. False: it is over.</summary>
		internal static bool TrySeal(int age, out Texture2D sheet, out Rectangle source, out float strength) {
			sheet = null;
			source = default;
			strength = 0f;
			if (seal?.IsLoaded != true || age < 0 || age >= JadeLook.SealTicks) {
				return false;
			}
			int frame = age < 2 ? 0 : age < 4 ? 1 : age < 7 ? 2 : age < 12 ? 3 : age < 17 ? 4 : Math.Min(5 + (age - 17) / 4, D.SealFrames - 1);
			sheet = seal.Value;
			source = new Rectangle(0, frame * (D.Seal + 2), D.Seal, D.Seal);
			strength = (CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 0.95f) * (age < 17 ? 1f : 1f - (age - 17) / 18f);
			return true;
		}

		/// <summary>A statue breaks: its shell flies off <paramref name="body"/> in splinters.</summary>
		internal static void Shatter(Rectangle body, Vector2 speed) {
			if (Main.dedServ) {
				return;
			}
			int count = Math.Clamp(body.Width * body.Height / 90, 10, 40);
			for (int k = 0; k < count && (k < 8 || CogpunkClientConfig.RollEffect()); k++) {
				Vector2 at = new(body.X + Main.rand.NextFloat(body.Width), body.Y + Main.rand.NextFloat(body.Height)), away = (at - body.Center.ToVector2()).SafeNormalize(-Vector2.UnitY);
				if (!MathSafety.IsFinite(at)) {
					return;
				}
				pool[next] = new Bit {
					At = at, Speed = away * Main.rand.NextFloat(1.2f, 4.6f) + speed * 0.3f - new Vector2(0f, Main.rand.NextFloat(0.6f, 3f)), Spin = Main.rand.NextFloat(-0.35f, 0.35f),
					Life = Main.rand.Next(34, 62), Kind = (byte)Main.rand.Next(D.Bits),
				};
				next = (next + 1) % MostBits;
				alive = MostBits;
			}
		}

		public override void PostUpdateDusts() {
			if (Main.dedServ || alive == 0) {
				return;
			}
			alive = 0;
			for (int k = 0; k < MostBits; k++) {
				ref Bit b = ref pool[k];
				if (b.Life <= 0) {
					continue;
				}
				b.Life--;
				alive++;
				b.Speed.Y += 0.28f;
				b.Speed.X *= 0.985f;
				Vector2 to = b.At + b.Speed;
				if (b.Speed.Y > 0f && Collision.SolidCollision(to - new Vector2(3f), 6, 6)) {
					b.Speed = new Vector2(b.Speed.X * 0.5f, -b.Speed.Y * 0.32f);
					b.Spin *= 0.5f;
				}
				else {
					b.At = to;
				}
				b.Turn += b.Spin;
			}
		}

		/// <summary>The splinters, over the enemies and under the players.</summary>
		public override void PostDrawTiles() {
			if (alive == 0 || bits?.IsLoaded != true) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				for (int k = 0; k < MostBits; k++) {
					ref Bit b = ref pool[k];
					if (b.Life <= 0) {
						continue;
					}
					Color light = Color.Lerp(Lighting.GetColor((int)(b.At.X / 16f), (int)(b.At.Y / 16f)), Color.White, 0.35f) * Math.Min(1f, b.Life / 12f);
					sb.Draw(bits.Value, b.At - Main.screenPosition, new Rectangle(b.Kind * (D.Bit + 2), 0, D.Bit, D.Bit), light, b.Turn, new Vector2(D.Bit * 0.5f), 1f, SpriteEffects.None, 0f);
				}
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>
	/// The jade on enemies (clients): how far it is seen to have them (<see cref="JadeLook"/>, kept by <see cref="JadeCurseNPC"/>), and the batch their pictures are drawn in. It belongs to every NPC there is, so that a batch
	/// that is open is closed before whoever comes next.
	/// </summary>
	public sealed class JadeStoneNPC : GlobalNPC
	{
		private static SpriteBatch batch;
		private static readonly Action<Texture2D, Vector2, Rectangle, Color, SpriteEffects> put = static (sheet, at, source, light, flip) => batch.Draw(sheet, at, source, light, 0f, Vector2.Zero, 1f, flip, 0f);

		private static bool Cursed(NPC npc, out NPC root, out JadeCurseNPC jade) {
			root = npc;
			jade = null;
			if (npc.IsABestiaryIconDummy || npc.whoAmI < 0 || npc.whoAmI >= Main.maxNPCs) {
				return false;
			}
			root = JadeCurseNPC.Root(npc);
			return root.TryGetGlobalNPC(out jade) && jade.Look.Shows;
		}

		public override bool PreDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (npc.IsABestiaryIconDummy) {
				return true;
			}
			if (!Cursed(npc, out NPC root, out JadeCurseNPC jade)) {
				JadeStoneArt.Close(spriteBatch);
				return true;
			}
			if (!JadeStoneArt.GoesOn(root)) {
				JadeStoneArt.Close(spriteBatch);
				if (jade.Look.Age >= 0 && npc.whoAmI == root.whoAmI) {
					Grown(npc, spriteBatch, screenPos, drawColor, jade.Look.Age, false);
				}
			}
			JadeStoneArt.Open(spriteBatch, npc, root, jade.Look);
			return true;
		}

		public override void PostDraw(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			if (npc.IsABestiaryIconDummy || !Cursed(npc, out NPC root, out JadeCurseNPC jade)) {
				return;
			}
			if (!JadeStoneArt.GoesOn(root)) {
				JadeStoneArt.Close(spriteBatch);
			}
			if (npc.whoAmI != root.whoAmI || jade.Look.Age < 0) {
				return;
			}
			JadeStoneArt.Close(spriteBatch);
			Grown(npc, spriteBatch, screenPos, drawColor, jade.Look.Age, true);
			if (JadeStoneArt.TrySeal(jade.Look.Age, out Texture2D sheet, out Rectangle source, out float strength)) {
				Vector2 at = npc.Center + new Vector2(0f, npc.gfxOffY) - screenPos;
				spriteBatch.Draw(sheet, new Vector2(MathF.Round(at.X * 0.5f) * 2f, MathF.Round(at.Y * 0.5f) * 2f), source, new Color(255, 255, 255, 0) * strength, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None, 0f);
			}
		}

		private static void Grown(NPC npc, SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor, int age, bool front) {
			batch = spriteBatch;
			Vector2 foot = new(npc.Center.X - screenPos.X, npc.Bottom.Y + npc.gfxOffY - screenPos.Y + 2f);
			bool hangs = npc.noGravity && !Collision.SolidCollision(npc.BottomLeft, npc.width, 8);
			JadeStoneArt.Bloom(foot, Math.Min(npc.width, 220), npc.height, age, npc.whoAmI, Color.Lerp(drawColor, Color.White, 0.3f) with { A = 255 }, front, hangs, put);
		}
	}

	/// <summary>The shader as the game applies a dye: to every piece a player is drawn of, one call each.</summary>
	public sealed class JadeStoneShaderData : ArmorShaderData
	{
		public JadeStoneShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply(Entity entity, DrawData? drawData = null) {
			Effect fx = Shader;
			if (fx == null || drawData is not DrawData piece || piece.texture == null) {
				return;
			}
			JadeLook look = (entity as Player)?.GetModPlayer<JadeCursePlayer>().Look ?? default;
			Rectangle source = piece.sourceRect ?? new Rectangle(0, 0, piece.texture.Width, piece.texture.Height);
			Vector4 frame = new(source.X / (float)piece.texture.Width, source.Y / (float)piece.texture.Height, source.Width / (float)piece.texture.Width, source.Height / (float)piece.texture.Height);
			// their pieces are all cut from frames as high as they are (56 px), so the stone climbs through all of them at one height; anything of another size takes it patch by patch
			if (source.Height is < 54 or > 58) {
				frame = Vector4.Zero;
			}
			if (JadeStoneArt.Set(look.Amount, look.Crack, look.Flash, (entity?.whoAmI ?? 0) * 0.173f % 1f, frame, (piece.effect & SpriteEffects.FlipVertically) != 0)) {
				fx.CurrentTechnique.Passes[0].Apply();
			}
		}
	}

	/// <summary>The jade on players (clients): their pieces go through the shader, whatever dye they wear; raw jade at a statue's feet and the seal on it.</summary>
	public sealed class JadeStoneLayer : PlayerDrawLayer
	{
		private static List<DrawData> cache;
		private static int at;
		private static readonly Action<Texture2D, Vector2, Rectangle, Color, SpriteEffects> last = static (sheet, place, source, light, flip) => cache.Add(new DrawData(sheet, place, source, light, 0f, Vector2.Zero, 1f, flip));
		private static readonly Action<Texture2D, Vector2, Rectangle, Color, SpriteEffects> first = static (sheet, place, source, light, flip) => cache.Insert(at++, new DrawData(sheet, place, source, light, 0f, Vector2.Zero, 1f, flip));

		public override Position GetDefaultPosition() => PlayerDrawLayers.AfterLastVanillaLayer;

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && !player.dead && !player.isDisplayDollOrInanimate && JadeStoneArt.Dye > 0 && JadeStoneArt.Ready && player.GetModPlayer<JadeCursePlayer>().Look.Shows;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			JadeLook look = player.GetModPlayer<JadeCursePlayer>().Look;
			cache = drawInfo.DrawDataCache;
			for (int k = 0; k < cache.Count; k++) {
				DrawData piece = cache[k];
				piece.shader = JadeStoneArt.Dye;
				cache[k] = piece;
			}
			if (look.Age < 0) {
				return;
			}
			bool down = player.gravDir == -1f;
			Vector2 foot = drawInfo.Position + new Vector2(player.width * 0.5f, down ? 0f : player.height) - Main.screenPosition;
			Color light = Color.Lerp(Lighting.GetColor((int)(player.Center.X / 16f), (int)(player.Center.Y / 16f)), Color.White, 0.3f);
			if (!down) {
				at = 0;
				JadeStoneArt.Bloom(foot, player.width + 8, player.height, look.Age, player.whoAmI, light, false, false, first);
				JadeStoneArt.Bloom(foot, player.width + 8, player.height, look.Age, player.whoAmI, light, true, false, last);
			}
			if (JadeStoneArt.TrySeal(look.Age, out Texture2D sheet, out Rectangle source, out float strength)) {
				Vector2 middle = drawInfo.Position + player.Size * 0.5f - Main.screenPosition;
				cache.Add(new DrawData(sheet, new Vector2(MathF.Round(middle.X * 0.5f) * 2f, MathF.Round(middle.Y * 0.5f) * 2f), source, new Color(255, 255, 255, 0) * strength, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None));
			}
		}
	}
}

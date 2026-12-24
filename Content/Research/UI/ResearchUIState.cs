using System;
using System.Text;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.GameContent.UI.Elements;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.UI;
using Terraria.Utilities;

namespace Cogpunk.Content.Research.UI
{
	/// <summary>The research window.</summary>
	public sealed class ResearchUIState : UIState
	{
		public const float WindowMaxWidth = 1080f, WindowMaxHeight = 700f, Header = 46f, TabHeight = 28f;

		private ResearchWindow window;
		private ResearchTreeView tree;
		private ResearchArtifactSelector artifacts;

		public override void Update(GameTime gameTime) {
			ResearchPlayer r = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			if (!ResearchTabStrip.TabShown(tree.Tab, r)) {
				tree.Tab = ResearchNodes.MainTab;                 // its tab went away (another character, another world)
				tree.ResetView();
			}
			bool showSelector = tree.Tab == ResearchNodes.ArtifactsTab;
			if (artifacts.Shown != showSelector) {
				artifacts.Shown = showSelector;
				tree.Width.Set(showSelector ? -ResearchArtifactSelector.PanelWidth : 0f, 1f);
				window.Recalculate();
			}
			if (showSelector) {
				artifacts.UpdateInventory(Main.LocalPlayer);
			}
			base.Update(gameTime);
		}

		public override void OnInitialize() {
			window = new ResearchWindow();
			window.Width.Set(0f, 0.84f);
			window.Height.Set(0f, 0.8f);
			window.MaxWidth.Set(WindowMaxWidth, 0f);
			window.MaxHeight.Set(WindowMaxHeight, 0f);
			window.MinWidth.Set(560f, 0f);
			window.MinHeight.Set(400f, 0f);
			window.HAlign = 0.5f;
			window.VAlign = 0.5f;
			Append(window);

			UIElement clip = new() { OverflowHidden = true };
			clip.Left.Set(10f, 0f);
			clip.Top.Set(Header + TabHeight, 0f);
			clip.Width.Set(-20f, 1f);
			clip.Height.Set(-Header - TabHeight - 10f, 1f);
			window.Append(clip);

			tree = new ResearchTreeView();
			tree.Width.Set(0f, 1f);
			tree.Height.Set(0f, 1f);
			clip.Append(tree);

			artifacts = new ResearchArtifactSelector(tree);
			artifacts.Left.Set(-ResearchArtifactSelector.PanelWidth, 1f);
			artifacts.Width.Set(ResearchArtifactSelector.PanelWidth, 0f);
			artifacts.Height.Set(0f, 1f);
			clip.Append(artifacts);

			ResearchTabStrip tabs = new(tree);
			tabs.Left.Set(10f, 0f);
			tabs.Top.Set(Header, 0f);
			tabs.Width.Set(-20f, 1f);
			tabs.Height.Set(TabHeight, 0f);
			window.Append(tabs);

			ResearchCloseButton close = new();
			close.Width.Set(28f, 0f);
			close.Height.Set(28f, 0f);
			close.Left.Set(-38f, 1f);
			close.Top.Set(10f, 0f);
			close.OnLeftClick += (_, _) => IngameFancyUI.Close();
			window.Append(close);
		}

		public override void OnActivate() {
			tree?.ResetView(resetZoom: true);
		}
	}

	/// <summary>The panel: a dark field in a brass frame (Cogpunk palette), the title and the knowledge count.</summary>
	public sealed class ResearchWindow : UIElement
	{
		private static readonly Color Rim = new(21, 22, 28), Brass = new(184, 138, 51), BrassLight = new(223, 185, 78), BrassDark = new(90, 58, 23);
		private static readonly Color Field = new(24, 20, 36), Steam = new(238, 241, 243), Jade = new(140, 201, 176);
		private int shownKnowledge = int.MinValue;
		private string knowledgeText = "";
		private static Asset<Texture2D> knowledgeIcon;                 // ResearchKnowledge.png: the knowledge point's sign

		public static void UnloadAssets() {
			knowledgeIcon = null;
		}

		public ResearchWindow() {
			if (!Main.dedServ && knowledgeIcon == null) {
				const string path = "Cogpunk/Content/Research/UI/ResearchKnowledge";
				knowledgeIcon = ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
			}
		}

		protected override void DrawSelf(SpriteBatch sb) {
			if (IsMouseHovering) {
				Main.LocalPlayer.mouseInterface = true;
			}
			CalculatedStyle d = GetDimensions();
			Rectangle r = d.ToRectangle();
			Texture2D px = TextureAssets.MagicPixel.Value;
			sb.Draw(px, r, Rim);
			sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, r.Height - 4), BrassDark);
			sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, 2), BrassLight);
			sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, 2, r.Height - 4), BrassLight);
			sb.Draw(px, new Rectangle(r.X + 4, r.Y + 4, r.Width - 8, r.Height - 8), Brass);
			sb.Draw(px, new Rectangle(r.X + 8, r.Y + 8, r.Width - 16, r.Height - 16), Rim);
			sb.Draw(px, new Rectangle(r.X + 10, r.Y + 10, r.Width - 20, r.Height - 20), Field);

			string title = Language.GetTextValue("Mods.Cogpunk.Research.Title");
			Vector2 size = FontAssets.DeathText.Value.MeasureString(title) * 0.55f;
			Utils.DrawBorderStringBig(sb, title, new Vector2(MathF.Round(d.X + d.Width / 2f - size.X / 2f), d.Y + 12f), BrassLight, 0.55f);

			// the knowledge points: their sign and the number; the words only if the art is missing; hovering the sign
			// names it
			int k = Main.LocalPlayer.GetModPlayer<ResearchPlayer>().Knowledge;
			bool icon = knowledgeIcon?.IsLoaded == true;
			if (k != shownKnowledge) {
				shownKnowledge = k;
				knowledgeText = icon ? k.ToString() : Language.GetTextValue("Mods.Cogpunk.Research.Knowledge", k);   // only on change
			}
			if (icon) {
				Texture2D t = knowledgeIcon.Value;
				Rectangle at = new((int)d.X + 18, (int)d.Y + 12, t.Width, t.Height);
				sb.Draw(t, at, Color.White);
				Utils.DrawBorderStringBig(sb, knowledgeText, new Vector2(at.Right + 8f, d.Y + 12f), Jade, 0.5f);
				if (at.Contains(Main.MouseScreen.ToPoint())) {
					Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Research.KnowledgeName"));
				}
			}
			else {
				Utils.DrawBorderString(sb, knowledgeText, new Vector2(d.X + 20f, d.Y + 16f), Jade, 1f);
			}
		}
	}

	/// <summary>The close button.</summary>
	public sealed class ResearchCloseButton : UIElement
	{
		protected override void DrawSelf(SpriteBatch sb) {
			Rectangle r = GetDimensions().ToRectangle();
			Texture2D px = TextureAssets.MagicPixel.Value;
			bool hover = IsMouseHovering;
			sb.Draw(px, r, new Color(21, 22, 28));
			sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, r.Height - 4), hover ? new Color(184, 138, 51) : new Color(90, 58, 23));
			Utils.DrawBorderString(sb, "X", new Vector2(r.Center.X - 5f, r.Y + 4f), hover ? Color.White : new Color(223, 185, 78), 1f);
			if (hover) {
				Main.LocalPlayer.mouseInterface = true;
				Main.instance.MouseText(Language.GetTextValue("Mods.Cogpunk.Research.Close"));
			}
		}
	}

	/// <summary>Switches research trees. The Mystery and Artifacts tabs appear as their discoveries are made.</summary>
	public sealed class ResearchTabStrip : UIElement
	{
		private static readonly Color Rim = new(21, 22, 28), Brass = new(184, 138, 51), BrassLight = new(223, 185, 78),
			BrassDark = new(90, 58, 23), Field = new(24, 20, 36), Ink = new(238, 241, 243), Dim = new(138, 144, 150), Aether = new(128, 150, 238);
		private const float Pad = 14f, Gap = 6f, TextScale = 0.9f;

		private readonly ResearchTreeView tree;
		private readonly Rectangle[] rects = new Rectangle[ResearchNodes.TabCount];
		private readonly string[] names = new string[ResearchNodes.TabCount];
		private readonly float[] widths = new float[ResearchNodes.TabCount];
		private int hovered = -1;

		public ResearchTabStrip(ResearchTreeView tree) {
			this.tree = tree;
		}

		private static string NameKey(int tab) => tab switch {
			ResearchNodes.MechanistTab => "Mods.Cogpunk.Research.Tabs.Mechanist",
			ResearchNodes.MysteryTab => "Mods.Cogpunk.Research.Tabs.Mystery",
			ResearchNodes.ArtifactsTab => "Mods.Cogpunk.Research.Tabs.Artifacts",
			ResearchNodes.SecretsTab => "Mods.Cogpunk.Research.Tabs.Secrets",
			_ => "Mods.Cogpunk.Research.Tabs.Main",
		};

		/// <summary>The main, Mechanist and Secrets tabs are always available.</summary>
		public static bool TabShown(int tab, ResearchPlayer r) => tab == ResearchNodes.MainTab || tab == ResearchNodes.MechanistTab
			|| tab == ResearchNodes.SecretsTab
			|| (tab == ResearchNodes.MysteryTab && r.MysteryTab) || (tab == ResearchNodes.ArtifactsTab && r.ArtifactsTab);

		private float Layout() {
			CalculatedStyle d = GetDimensions();
			float x = d.X;
			ResearchPlayer r = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			for (int t = 0; t < ResearchNodes.TabCount; t++) {
				if (!TabShown(t, r)) {
					rects[t] = Rectangle.Empty;                     // a tab the player hasn't got: no room, no click
					continue;
				}
				string name = Language.GetTextValue(NameKey(t));
				if (!ReferenceEquals(name, names[t])) {
					names[t] = name;                             // the language changed (or the first frame): measure once
					widths[t] = FontAssets.MouseText.Value.MeasureString(name).X * TextScale;
				}
				int w = (int)(widths[t] + Pad * 2f);
				rects[t] = new Rectangle((int)x, (int)d.Y + 2, w, (int)d.Height - 2);
				x += w + Gap;
			}
			float width = x - d.X - Gap;
			float fit = width > d.Width && width > 0f ? d.Width / width : 1f;
			for (int t = 0; t < rects.Length && fit < 1f; t++) {
				if (!rects[t].IsEmpty) {
					rects[t].X = (int)(d.X + (rects[t].X - d.X) * fit);
					rects[t].Width = (int)(rects[t].Width * fit);
				}
			}
			return fit;
		}

		public override void LeftClick(UIMouseEvent evt) {
			base.LeftClick(evt);
			if (hovered < 0 || hovered == tree.Tab) {
				return;
			}
			tree.Tab = hovered;
			tree.ResetView();
			SoundEngine.PlaySound(SoundID.MenuTick);
		}

		protected override void DrawSelf(SpriteBatch sb) {
			hovered = -1;
			float fit = Layout();
			Texture2D px = TextureAssets.MagicPixel.Value;
			Point mouse = Main.MouseScreen.ToPoint();
			for (int t = 0; t < ResearchNodes.TabCount; t++) {
				Rectangle r = rects[t];
				if (r.IsEmpty) {
					continue;
				}
				bool open = t == tree.Tab;
				bool over = IsMouseHovering && r.Contains(mouse);
				if (over) {
					hovered = t;
					Main.LocalPlayer.mouseInterface = true;
				}
				Color rim = open ? BrassLight : over ? Brass : BrassDark;
				sb.Draw(px, r, Rim);
				sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, r.Height - 2), rim);
				sb.Draw(px, new Rectangle(r.X + 4, r.Y + 4, r.Width - 8, r.Height - 4), open ? Field : Rim);
				Color ink = open ? (t == ResearchNodes.MysteryTab ? Aether : t == ResearchNodes.ArtifactsTab ? Artifacts.ArtifactRarity.Tint : BrassLight)
					: over ? Ink : Dim;
				Utils.DrawBorderString(sb, names[t], new Vector2(r.X + Pad * fit, r.Y + 6f), ink, TextScale * fit);
			}
		}
	}

	/// <summary>
	/// The tree: every visible node (secret ones once revealed) as a square with its item's sprite. The main tab
	/// starts at The Basics in the center; curved arrows only connect the nodes a node <see cref="ResearchNode.Links"/>
	/// to; the starry field behind drifts a little as the view is dragged. Dragging: hold the left button anywhere
	/// in the field, a node too, and move past <see cref="DragThreshold"/> px; the view follows the mouse, kept so
	/// some node stays in sight (<see cref="ClampPan"/>: the visible nodes' bounds), and the release doesn't count
	/// as a click. The wheel zooms the graph around the pointer. Hover shows the node's name, effects and requirements.
	/// Left click unlocks it if available (<see cref="ResearchPlayer.TryUnlock"/>), with a chime and a flash, or a dull
	/// click if not.
	/// <para>Drawn by hand (no element per node): the node squares are laid out every frame into a preallocated
	/// array, the tooltip is rebuilt only when the hovered node or what the player has changes.</para>
	/// </summary>
	public sealed class ResearchTreeView : UIElement
	{
		public const int NodeSize = 56;
		public const float SpacingX = 132f, SpacingY = 116f, BottomMargin = 64f;
		public const int Stars = 260;
		private const int StarField = 2048;
		public const float DragThreshold = 6f;
		private const int DefaultZoomPercent = 100, MinZoomPercent = 50, MaxZoomPercent = 150, ZoomStepPercent = 10;

		private static Asset<Texture2D> frames;                  // ResearchNode.png: locked, available, researched (56 x 56, 2 apart)
		private static Asset<Texture2D> questionMark;            // ResearchQuestion.png: Cogpunk-stylized teaser '?' (24 x 32)
		private static Asset<Texture2D> runes;                   // the Fundamental Stones' glyphs (14 x 18 on a 16 px stride)
		private static Asset<Texture2D>[] iconTextures;          // nodes' own icons (ResearchNode.IconTexture), by node index
		private const int GlyphW = 14, GlyphH = 18, GlyphStride = 16;
		private static readonly Color LinkDim = new(127, 135, 148), LinkLit = new(223, 185, 78), LinkShadow = new(21, 22, 28);
		private const float LinkWander = 3f, LinkMargin = 24f, LinkHeadAngle = 0.52f, LinkHeadLength = 13f;
		private const float LinkTaperIn = 0.16f, LinkTaperOut = 0.84f;       // the stroke is thin before and after these
		private const int LinkMaxSteps = 200;

		/// <summary>Only nodes for the current tab and selected artifact are drawn and counted for panning.</summary>
		public int Tab;
		public int ArtifactItemType { get; private set; }

		private Vector2 pan;
		private int zoomPercent = DefaultZoomPercent;
		private bool pressing, moved;
		private Vector2 pressAt, pressPan;
		private Rectangle[] rects = Array.Empty<Rectangle>();
		private Item[] icons = Array.Empty<Item>();
		private int hovered = -1, tipFor = -2, tipStamp = -1;
		private string tip = "";
		private int flashNode = -1, flashTicks;
		private readonly StringBuilder builder = new(512);
		private static readonly int[] starX = new int[Stars], starY = new int[Stars];
		private static readonly byte[] starShade = new byte[Stars];

		static ResearchTreeView() {
			UnifiedRandom r = new(1118);
			for (int k = 0; k < Stars; k++) {
				starX[k] = r.Next(StarField);
				starY[k] = r.Next(StarField);
				starShade[k] = (byte)r.Next(4);
			}
		}

		public ResearchTreeView() {
			if (!Main.dedServ && frames == null) {
				const string path = "Cogpunk/Content/Research/UI/ResearchNode";
				frames = ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
			}
			if (!Main.dedServ && questionMark == null) {
				const string qPath = "Cogpunk/Content/Research/UI/ResearchQuestion";
				questionMark = ModContent.HasAsset(qPath) ? ModContent.Request<Texture2D>(qPath) : null;
			}
			if (!Main.dedServ && runes == null) {
				const string glyphs = "Cogpunk/Content/Secrets/FundamentalRunes";
				runes = ModContent.HasAsset(glyphs) ? ModContent.Request<Texture2D>(glyphs) : null;
			}
		}

		/// <summary>The node belongs to the tab on show.</summary>
		private bool OnTab(ResearchNode node) => node.Tab == Tab && (Tab != ResearchNodes.ArtifactsTab
			|| (ArtifactItemType > ItemID.None && node.ArtifactItemType == ArtifactItemType));

		private bool IsMainTab => Tab == ResearchNodes.MainTab;
		private float Zoom => zoomPercent / 100f;
		private int Scaled(int pixels) => (pixels * zoomPercent + 50) / 100;
		private float ColumnStep(float width) => IsMainTab ? MathHelper.Clamp(width / 7.5f, 70f, 84f) : SpacingX;
		private float RowStep(float height) => Tab switch {
			ResearchNodes.MainTab => MathHelper.Clamp(height / 5f, 64f, 70f),
			ResearchNodes.MechanistTab => MathHelper.Clamp((height - NodeSize - 24f) / 3f, 54f, 88f),
			_ => SpacingY,
		};
		private float RowOrigin(float height) => Tab switch {
			ResearchNodes.MainTab => height * 0.5f,
			ResearchNodes.MechanistTab => height * 0.5f + 1.5f * RowStep(height),
			_ => height - BottomMargin,
		};
		private Vector2 TreeOrigin(CalculatedStyle d) => new(d.X + d.Width / 2f, d.Y + RowOrigin(d.Height));

		public void SelectArtifact(int itemType) {
			if (ArtifactItemType != itemType) {
				ArtifactItemType = itemType;
				ResetView();
			}
		}

		public void ResetView(bool resetZoom = false) {
			if (resetZoom) {
				zoomPercent = DefaultZoomPercent;
			}
			pan = Vector2.Zero;
			pressing = false;
			moved = false;
			hovered = -1;
			tipFor = -2;
		}

		private void Layout() {
			var nodes = ResearchNodes.All;
			if (rects.Length != nodes.Count) {
				rects = new Rectangle[nodes.Count];
				icons = new Item[nodes.Count];
				for (int k = 0; k < nodes.Count; k++) {
					icons[k] = new Item(nodes[k].IconItem);
				}
			}
			CalculatedStyle d = GetDimensions();
			Vector2 origin = TreeOrigin(d) + pan;
			int size = Scaled(NodeSize);
			float columnStep = ColumnStep(d.Width) * Zoom, rowStep = RowStep(d.Height) * Zoom;
			for (int k = 0; k < nodes.Count; k++) {
				ResearchNode node = nodes[k];
				int x = (int)MathF.Round(origin.X + node.Column * columnStep - size / 2f);
				int y = (int)MathF.Round(origin.Y - node.Row * rowStep - size / 2f);
				rects[k] = new Rectangle(x, y, size, size);
			}
		}

		public override void Update(GameTime gameTime) {
			base.Update(gameTime);
			if (pressing) {
				if (!Main.mouseLeft) {
					pressing = false;                            // the release's click event ran before this (UserInterface.Update_Inner,
					moved = false;                               // then Update_End): LeftClick has already seen the drag
				}
				else {
					Vector2 delta = Main.MouseScreen - pressAt;
					if (!moved && delta.LengthSquared() > DragThreshold * DragThreshold) {
						moved = true;
					}
					if (moved) {
						pan = pressPan + delta;
						Main.LocalPlayer.mouseInterface = true;
					}
				}
			}
			ClampPan();
			if (flashTicks > 0) {
				flashTicks--;
			}
		}

		/// <summary>Keeps every branch on the main tab and every visible node on the other tabs reachable.</summary>
		private void ClampPan() {
			var nodes = ResearchNodes.All;
			ResearchPlayer research = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			int minC = 0, maxC = 0, minR = 0, maxR = 0;
			for (int k = 0; k < nodes.Count; k++) {
				if (!OnTab(nodes[k]) || (!IsMainTab && !nodes[k].Teaser && !research.Visible(nodes[k]))) {
					continue;
				}
				minC = Math.Min(minC, nodes[k].Column);
				maxC = Math.Max(maxC, nodes[k].Column);
				minR = Math.Min(minR, nodes[k].Row);
				maxR = Math.Max(maxR, nodes[k].Row);
			}
			CalculatedStyle d = GetDimensions();
			float half = Scaled(NodeSize) / 2f;
			float columnStep = ColumnStep(d.Width) * Zoom, rowStep = RowStep(d.Height) * Zoom;
			float x0 = minC * columnStep - half, x1 = maxC * columnStep + half;
			float yTop = RowOrigin(d.Height) - maxR * rowStep - half;
			float yBottom = RowOrigin(d.Height) - minR * rowStep + half;
			// Keep the graph in reach without snapping the pan when its bounds grow past the viewport during zoom.
			float overlapX = Math.Min(d.Width, x1 - x0) / 2f, overlapY = Math.Min(d.Height, yBottom - yTop) / 2f;
			pan.X = MathHelper.Clamp(pan.X, overlapX - d.Width / 2f - x1, d.Width / 2f - overlapX - x0);
			pan.Y = MathHelper.Clamp(pan.Y, overlapY - yBottom, d.Height - overlapY - yTop);
		}

		public override void ScrollWheel(UIScrollWheelEvent evt) {
			base.ScrollWheel(evt);
			if (Tab == ResearchNodes.ArtifactsTab && ArtifactItemType == ItemID.None) {
				return;
			}
			int next = Math.Clamp(zoomPercent + Math.Sign(evt.ScrollWheelValue) * ZoomStepPercent, MinZoomPercent, MaxZoomPercent);
			if (next == zoomPercent) {
				return;
			}
			Vector2 anchor = evt.MousePosition - TreeOrigin(GetDimensions());
			pan = anchor - (anchor - pan) * (next / (float)zoomPercent);
			zoomPercent = next;
			ClampPan();
			if (pressing) {
				// Anchor any continued drag to the zoomed position and suppress the pending click.
				moved = true;
				pressAt = evt.MousePosition;
				pressPan = pan;
			}
		}

		public override void LeftMouseDown(UIMouseEvent evt) {
			base.LeftMouseDown(evt);
			pressing = true;
			moved = false;
			pressAt = evt.MousePosition;
			pressPan = pan;
		}

		public override void LeftClick(UIMouseEvent evt) {
			base.LeftClick(evt);
			if (!pressing || moved || Vector2.DistanceSquared(evt.MousePosition, pressAt) > DragThreshold * DragThreshold
				|| !ContainsPoint(evt.MousePosition)) {
				return;
			}
			Layout();
			var nodes = ResearchNodes.All;
			ResearchPlayer r = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			Point mouse = evt.MousePosition.ToPoint();
			for (int k = nodes.Count - 1; k >= 0; k--) {
				ResearchNode node = nodes[k];
				if (OnTab(node) && rects[k].Contains(mouse) && (node.Teaser || r.Visible(node))) {
					ClickNode(node, r);
					return;
				}
			}
		}

		private void ClickNode(ResearchNode node, ResearchPlayer r) {
			if (node.Name == ResearchNodes.StopRightThere) {
				r.ToggleEvilSpread();
				SoundEngine.PlaySound(SoundID.MenuTick);
				tipFor = -2;
				return;
			}
			if (r.TryUnlock(node)) {
				SoundEngine.PlaySound(SoundID.ResearchComplete);
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.Unlocked", node.DisplayName.Value), new Color(223, 185, 78));
				flashNode = node.Index;
				flashTicks = 30;
				tipFor = -2;
			}
			else {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f });
			}
		}

		protected override void DrawSelf(SpriteBatch sb) {
			CalculatedStyle d = GetDimensions();
			Rectangle area = d.ToRectangle();
			Texture2D px = TextureAssets.MagicPixel.Value;
			if (IsMouseHovering) {
				Main.LocalPlayer.mouseInterface = true;
			}
			DrawStars(sb, px, area);
			if (Tab == ResearchNodes.ArtifactsTab && ArtifactItemType == ItemID.None) {
				Utils.DrawBorderString(sb, Language.GetTextValue("Mods.Cogpunk.Research.NoArtifactInInventory"),
					area.Center.ToVector2(), new Color(138, 144, 150), 0.8f, 0.5f, 0.5f);
				return;
			}
			Layout();
			Player player = Main.LocalPlayer;
			ResearchPlayer research = player.GetModPlayer<ResearchPlayer>();
			var nodes = ResearchNodes.All;

			// links first (under the nodes); a teaser's line shows with its question mark. Every line's shadow, then every
			// line's ink, so a crossing line never cuts another's ink.
			for (int pass = 0; pass < 2; pass++) {
				for (int k = 0; k < nodes.Count; k++) {
					if (!OnTab(nodes[k]) || (!nodes[k].Teaser && !research.Visible(nodes[k]))) {
						continue;
					}
					foreach (string link in nodes[k].Links) {
						ResearchNode from = ResearchNodes.Get(link);
						if (from != null && from.Index < rects.Length && OnTab(from) && research.Visible(from)) {
							DrawLink(sb, px, area, rects[from.Index], rects[k], research.Has(from) ? LinkLit : LinkDim, from.Index * 257 + k,
								shadow: pass == 0);
						}
					}
				}
			}

			hovered = -1;
			Point mouse = Main.MouseScreen.ToPoint();
			bool hasVisibleNodes = false;
			for (int k = 0; k < nodes.Count; k++) {
				ResearchNode node = nodes[k];
				if (!OnTab(node)) {
					continue;
				}
				bool visible = research.Visible(node);
				if (!visible && !node.Teaser) {
					continue;
				}
				hasVisibleNodes = true;
				Rectangle r = rects[k];
				if (!area.Intersects(r)) {
					continue;
				}
				if (!visible) {
					bool overTeaser = IsMouseHovering && r.Contains(mouse);
					if (overTeaser) {
						hovered = k;
					}
					DrawNode(sb, px, r, 0, overTeaser, 0);
					if (questionMark?.IsLoaded == true) {
						DrawCenteredIcon(sb, questionMark.Value, r, overTeaser ? Color.White : new Color(232, 232, 240));
					}
					else {
						Utils.DrawBorderStringBig(sb, "?", r.Center.ToVector2(), new Color(223, 185, 78), 0.75f * Zoom, 0.5f, 0.42f);
					}
					continue;
				}
				ResearchPlayer.Blocker why = research.Check(node);
				int state = why == ResearchPlayer.Blocker.Unlocked ? 2 : why == ResearchPlayer.Blocker.None ? 1 : 0;
				if (node.Name == ResearchNodes.StopRightThere && !research.SlowEvilSpread) {
					state = 0;
				}
				bool over = IsMouseHovering && r.Contains(mouse);
				if (over) {
					hovered = k;
				}
				bool isBasics = node.Name == ResearchNodes.TheBasics;
				if (isBasics) {
					DrawBasicsPedestal(sb, px, r, state);
				}
				DrawNode(sb, px, r, state, over, k == flashNode ? flashTicks : 0);
				bool failed = state == 2 && node.Failed != null && node.Failed();
				Color tint = state == 0 || failed ? new Color(120, 120, 130) : Color.White;
				if (!DrawIconTexture(sb, k, r, tint) && !DrawGlyph(sb, node.IconGlyph, r, tint)) {
					ItemSlot.DrawItemIcon(icons[k], ItemSlot.Context.InventoryItem, sb, r.Center.ToVector2(), Zoom, 32f, tint);
				}
				if (state == 2 && node.Completed != null && node.Completed()) {
					DrawMark(sb, px, r, CheckCells, 7, 6, CheckRim, CheckInk);
				}
				else if (failed) {
					DrawMark(sb, px, r, CrossCells, 6, 6, CrossRim, CrossInk);
				}
				if (isBasics && state != 2) {
					DrawBasicsCallout(sb, px, r, state == 1);
				}
			}
			if (Tab == ResearchNodes.SecretsTab && !hasVisibleNodes) {
				Utils.DrawBorderString(sb, Language.GetTextValue("Mods.Cogpunk.Research.NoSecretQuests"),
					area.Center.ToVector2(), new Color(138, 144, 150), 0.8f, 0.5f, 0.5f);
				return;
			}
			Utils.DrawBorderString(sb, Language.GetTextValue("Mods.Cogpunk.Research.DragHint"), new Vector2(area.X + 10f, area.Bottom - 26f),
				new Color(138, 144, 150), 0.8f);
			if (hovered >= 0 && !moved) {
				Main.instance.MouseText(Tooltip(nodes[hovered], research));
			}
		}

		private void DrawStars(SpriteBatch sb, Texture2D px, Rectangle area) {
			// the Mystery of the Past's field is the deep blue of the stones' slate (aether's darkest); the Artifacts' a dark jade
			sb.Draw(px, area, Tab == ResearchNodes.MysteryTab ? new Color(16, 22, 46) : Tab == ResearchNodes.ArtifactsTab ? new Color(12, 26, 22)
				: new Color(18, 16, 30));
			float t = Main.GlobalTimeWrappedHourly;
			int ox = (int)(pan.X * 0.3f), oy = (int)(pan.Y * 0.3f);
			for (int k = 0; k < Stars; k++) {
				int x = area.X + Mod(starX[k] + ox, Math.Max(1, area.Width));
				int y = area.Y + Mod(starY[k] + oy, Math.Max(1, area.Height));
				int shade = starShade[k];
				bool twinkle = shade == 3 && MathF.Sin(t * 2.2f + k) > 0.6f;
				Color c = shade switch {
					0 => new Color(46, 50, 59),
					1 => new Color(70, 58, 147),
					2 => new Color(127, 135, 148),
					_ => twinkle ? new Color(238, 241, 243) : new Color(198, 189, 255),
				};
				int size = shade == 3 ? 4 : 2;
				if (x + size <= area.Right && y + size <= area.Bottom) {
					sb.Draw(px, new Rectangle(x, y, size, size), c);
				}
			}
		}

		private static int Mod(int a, int m) => ((a % m) + m) % m;

		private void DrawCenteredIcon(SpriteBatch sb, Texture2D texture, Rectangle r, Color tint, Rectangle? source = null, int nativeScale = 1) {
			int width = Scaled((source?.Width ?? texture.Width) * nativeScale);
			int height = Scaled((source?.Height ?? texture.Height) * nativeScale);
			Rectangle destination = new(r.Center.X - width / 2, r.Center.Y - height / 2, width, height);
			sb.Draw(texture, destination, source, tint);
		}

		/// <summary>A sigil from the Fundamental Stones' glyph sheet as a node's icon, at 2x (whole pixels), glowing pale blue like
		/// the cuts in the slate; false when the node has none or the sheet is missing (the item icon is drawn instead).</summary>
		private bool DrawGlyph(SpriteBatch sb, int glyph, Rectangle r, Color tint) {
			if (glyph < 0 || runes?.IsLoaded != true) {
				return false;
			}
			Rectangle source = new(glyph * GlyphStride, 0, GlyphW, GlyphH);
			if (source.Right > runes.Value.Width || source.Bottom > runes.Value.Height) {
				return false;
			}
			DrawCenteredIcon(sb, runes.Value, r, tint, source, nativeScale: 2);
			return true;
		}

		/// <summary>
		/// A node's own icon texture (<see cref="ResearchNode.IconTexture"/>, 2x art, centered on whole pixels
		/// in its square); false when it has none or it is missing (the glyph or the item is drawn
		/// instead). Each is asked for once, on clients, only when it exists.
		/// </summary>
		private bool DrawIconTexture(SpriteBatch sb, int k, Rectangle r, Color tint) {
			var nodes = ResearchNodes.All;
			if (k < 0 || k >= nodes.Count || nodes[k].IconTexture == null || Main.dedServ) {
				return false;
			}
			if (iconTextures == null || iconTextures.Length != nodes.Count) {
				iconTextures = new Asset<Texture2D>[nodes.Count];
				for (int i = 0; i < nodes.Count; i++) {
					string path = nodes[i].IconTexture;
					iconTextures[i] = path != null && ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
				}
			}
			Asset<Texture2D> icon = iconTextures[k];
			if (icon?.IsLoaded != true) {
				return false;
			}
			DrawCenteredIcon(sb, icon.Value, r, tint);
			return true;
		}

		// a check of 2 px squares: the shape's cells (x, y) on a 7 x 6 grid, bottom-right of the node
		private static readonly Point[] CheckCells = {
			new(6, 0), new(5, 1), new(6, 1), new(0, 2), new(4, 2), new(5, 2), new(0, 3), new(1, 3), new(3, 3), new(4, 3),
			new(1, 4), new(2, 4), new(3, 4), new(2, 5),
		};
		private static readonly Color CheckInk = new(140, 228, 88), CheckRim = new(21, 22, 28);
		// a cross for a quest that failed for good, on a 6 x 6 grid
		private static readonly Point[] CrossCells = {
			new(0, 0), new(1, 0), new(4, 0), new(5, 0), new(1, 1), new(2, 1), new(3, 1), new(4, 1), new(2, 2), new(3, 2),
			new(2, 3), new(3, 3), new(1, 4), new(2, 4), new(3, 4), new(4, 4), new(0, 5), new(1, 5), new(4, 5), new(5, 5),
		};
		private static readonly Color CrossInk = new(236, 86, 70), CrossRim = new(44, 12, 18);

		/// <summary>
		/// A completed secret quest's green check (0.16.0, user: "completed secret quests should get a green checked mark on the
		/// node"), or a failed one's red cross, at the node's bottom-right: the dark rim (each cell's square grown by one cell) under
		/// the ink. A few cells, no allocation.
		/// </summary>
		private void DrawMark(SpriteBatch sb, Texture2D px, Rectangle r, Point[] cells, int wide, int tall, Color rim, Color ink) {
			int cell = Scaled(2);
			int ox = r.Right - Scaled(6) - wide * cell, oy = r.Bottom - Scaled(6) - tall * cell;
			for (int pass = 0; pass < 2; pass++) {
				foreach (Point c in cells) {
					int x = ox + c.X * cell, y = oy + c.Y * cell;
					if (pass == 0) {
						sb.Draw(px, new Rectangle(x - cell, y - cell, 3 * cell, 3 * cell), rim);
					}
					else {
						sb.Draw(px, new Rectangle(x, y, cell, cell), ink);
					}
				}
			}
		}

		/// <summary>The static textures go with the mod.</summary>
		public static void UnloadAssets() {
			frames = null;
			questionMark = null;
			runes = null;
			iconTextures = null;
		}

		/// <summary>A node's square: the generated frame for its state (or a drawn one if the art is missing), lit on hover,
		/// a flash as it is researched.</summary>
		private void DrawNode(SpriteBatch sb, Texture2D px, Rectangle r, int state, bool over, int flash) {
			int stroke = Scaled(2);
			if (frames?.IsLoaded == true) {
				Rectangle src = new(0, state * (NodeSize + 2), NodeSize, NodeSize);
				if (src.Bottom <= frames.Value.Height) {
					sb.Draw(frames.Value, r, src, Color.White);
				}
			}
			else {
				Color rim = state == 2 ? new Color(223, 185, 78) : state == 1 ? new Color(140, 201, 176) : new Color(79, 85, 98);
				Rectangle border = r, inner = r;
				border.Inflate(-stroke, -stroke);
				int inset = Scaled(6);
				inner.Inflate(-inset, -inset);
				sb.Draw(px, r, new Color(21, 22, 28));
				sb.Draw(px, border, rim);
				sb.Draw(px, inner, new Color(30, 28, 44));
			}
			if (over) {
				DrawOutline(sb, px, r, stroke, Color.White);
			}
			if (flash > 0) {
				sb.Draw(px, r, new Color(255, 250, 222) * (flash / 30f * 0.6f));
			}
		}

		private static void DrawOutline(SpriteBatch sb, Texture2D px, Rectangle r, int stroke, Color ink) {
			sb.Draw(px, new Rectangle(r.X, r.Y, r.Width, stroke), ink);
			sb.Draw(px, new Rectangle(r.X, r.Bottom - stroke, r.Width, stroke), ink);
			sb.Draw(px, new Rectangle(r.X, r.Y + stroke, stroke, r.Height - 2 * stroke), ink);
			sb.Draw(px, new Rectangle(r.Right - stroke, r.Y + stroke, stroke, r.Height - 2 * stroke), ink);
		}

		/// <summary>
		/// Ornate double-rimmed root frame and corner brackets around <see cref="ResearchNodes.TheBasics"/> so it
		/// stands out as the keystone node of the tree.
		/// </summary>
		private void DrawBasicsPedestal(SpriteBatch sb, Texture2D px, Rectangle r, int state) {
			float pulse = 0.65f + 0.35f * MathF.Sin(Main.GlobalTimeWrappedHourly * 4.5f);
			Color outer = state == 2 ? new Color(223, 185, 78)
				: state == 1 ? Color.Lerp(new Color(140, 201, 176), new Color(223, 185, 78), pulse)
				: Color.Lerp(new Color(184, 138, 51), new Color(238, 210, 110), pulse);
			int stroke = Scaled(2), rim = Scaled(6), cornerLength = Scaled(8);
			Rectangle frame = r;
			frame.Inflate(rim, rim);
			if (state != 2) {
				Rectangle halo = r;
				int glow = Scaled(10);
				halo.Inflate(glow, glow);
				sb.Draw(px, halo, new Color(223, 185, 78, 0) * (0.18f + 0.18f * pulse));
			}
			sb.Draw(px, frame, new Color(21, 22, 28));
			Rectangle inset = frame;
			inset.Inflate(-stroke, -stroke);
			DrawOutline(sb, px, inset, stroke, outer);
			// Brass corner brackets.
			Color corner = new(238, 210, 110);
			sb.Draw(px, new Rectangle(frame.X - stroke, frame.Y - stroke, cornerLength, stroke), corner);
			sb.Draw(px, new Rectangle(frame.X - stroke, frame.Y - stroke, stroke, cornerLength), corner);
			sb.Draw(px, new Rectangle(frame.Right - rim, frame.Y - stroke, cornerLength, stroke), corner);
			sb.Draw(px, new Rectangle(frame.Right, frame.Y - stroke, stroke, cornerLength), corner);
			sb.Draw(px, new Rectangle(frame.X - stroke, frame.Bottom, cornerLength, stroke), corner);
			sb.Draw(px, new Rectangle(frame.X - stroke, frame.Bottom - rim, stroke, cornerLength), corner);
			sb.Draw(px, new Rectangle(frame.Right - rim, frame.Bottom, cornerLength, stroke), corner);
			sb.Draw(px, new Rectangle(frame.Right, frame.Bottom - rim, stroke, cornerLength), corner);
		}

		/// <summary>Bouncing pointer arrow and localized "START HERE" badge below <see cref="ResearchNodes.TheBasics"/> while it
		/// has not yet been researched, so players immediately see it must be unlocked first.</summary>
		private void DrawBasicsCallout(SpriteBatch sb, Texture2D px, Rectangle r, bool ready) {
			int stroke = Scaled(2);
			int bounce = (int)MathF.Round(MathF.Sin(Main.GlobalTimeWrappedHourly * 5f) * 3f * Zoom);
			int tipX = r.Center.X;
			int tipY = r.Bottom + Scaled(10) + bounce;
			Color arrowCol = ready ? new Color(140, 228, 88) : new Color(238, 210, 110);
			for (int row = 0; row < 5; row++) {
				int half = row * stroke;
				sb.Draw(px, new Rectangle(tipX - half - stroke, tipY + half, (row + 1) * 2 * stroke, stroke), new Color(21, 22, 28));
				sb.Draw(px, new Rectangle(tipX - half, tipY + half, Math.Max(stroke, half * 2), stroke), arrowCol);
			}
			string label = Language.GetTextValue("Mods.Cogpunk.Research.StartHere");
			float textScale = 0.78f * Zoom;
			int pillW = (int)MathF.Ceiling(FontAssets.MouseText.Value.MeasureString(label).X * textScale) + Scaled(16);
			Rectangle pill = new(tipX - pillW / 2, tipY + 6 * stroke, pillW, Scaled(22));
			sb.Draw(px, pill, new Color(21, 22, 28) * 0.92f);
			DrawOutline(sb, px, pill, stroke, arrowCol);
			Utils.DrawBorderString(sb, label, new Vector2(pill.Center.X, pill.Center.Y + stroke), arrowCol, textScale, 0.5f, 0.5f);
		}

		/// <summary>
		/// A hand-drawn arrow from <paramref name="a"/> to <paramref name="b"/> (0.15.0, user, 2026-12-03: "redesign the arrows
		/// that connect nodes on the ancient research menu as they are currently ugly, they should look more hand draw"; until
		/// then a dotted curve with a head of dots): one pen stroke on the UI's 2 px grid along a gentle curve that wanders a
		/// little (by the link's own <paramref name="seed"/>, so a line never shimmers), a blot where the pen lands, thin as
		/// it starts and lifts and full in the middle, and an open head of two quick strokes of unequal length that kick out
		/// a little. From the top of a node below to the bottom of one above, or side to side between nodes on one row.
		/// <para>Drawn twice: with <paramref name="shadow"/> a dark under-stroke a step down and right (the ink's shadow on
		/// the stars), then the ink; the caller draws every shadow first, so a crossing line never cuts another's ink. No
		/// allocation; squares that land on the last one's grid cell are skipped; a line off the field isn't drawn.</para>
		/// </summary>
		private void DrawLink(SpriteBatch sb, Texture2D px, Rectangle area, Rectangle a, Rectangle b, Color c, int seed, bool shadow) {
			Vector2 p0, p2;
			bool sideways = Math.Abs(b.Center.Y - a.Center.Y) < Math.Abs(b.Center.X - a.Center.X) / 2;
			if (sideways) {
				bool right = b.Center.X > a.Center.X;
				p0 = new(right ? a.Right : a.Left, a.Center.Y);
				p2 = new(right ? b.Left : b.Right, b.Center.Y);
			}
			else {
				bool up = b.Center.Y <= a.Center.Y;
				p0 = new(a.Center.X, up ? a.Top : a.Bottom);
				p2 = new(b.Center.X, up ? b.Bottom : b.Top);
			}
			Vector2 p1 = sideways
				? new((p0.X + p2.X) / 2f, (p0.Y + p2.Y) / 2f - Math.Abs(p2.X - p0.X) * 0.25f)
				: new((p0.X + p2.X) / 2f + (p2.Y - p0.Y) * 0.25f, (p0.Y + p2.Y) / 2f);
			float scale = Zoom, margin = LinkMargin * scale;
			float minX = Math.Min(p0.X, Math.Min(p1.X, p2.X)) - margin, maxX = Math.Max(p0.X, Math.Max(p1.X, p2.X)) + margin;
			float minY = Math.Min(p0.Y, Math.Min(p1.Y, p2.Y)) - margin, maxY = Math.Max(p0.Y, Math.Max(p1.Y, p2.Y)) + margin;
			if (maxX < area.Left || minX > area.Right || maxY < area.Top || minY > area.Bottom) {
				return;
			}
			Color ink = shadow ? LinkShadow : c;
			int grid = Scaled(2), wide = grid * 2;
			Vector2 offset = shadow ? new Vector2(grid, grid) : Vector2.Zero;
			uint h = (uint)seed * 2654435761u;
			h ^= h >> 15;
			h *= 2246822519u;
			h ^= h >> 13;
			float phase = (h & 1023u) / 1023f * MathHelper.TwoPi;
			float waves = 1f + ((h >> 10) & 3u) * 0.5f;                   // 1 to 2.5 half-waves along the line
			float amp = LinkWander * scale * (0.6f + ((h >> 12) & 3u) * 0.2f);
			float length = Vector2.Distance(p0, p1) + Vector2.Distance(p1, p2);
			int steps = Math.Clamp((int)(length / grid), 8, LinkMaxSteps);
			int lastX = int.MinValue, lastY = int.MinValue, lastW = 0;
			Vector2 q = p0, prev = p0;
			for (int s = 0; s <= steps; s++) {
				float t = s / (float)steps;
				float u = 1f - t;
				Vector2 at = u * u * p0 + 2f * u * t * p1 + t * t * p2;
				Vector2 tangent = (2f * u * (p1 - p0) + 2f * t * (p2 - p1)).SafeNormalize(Vector2.UnitY);
				float wander = MathF.Sin(t * waves * MathHelper.Pi + phase) * amp * MathF.Sin(t * MathHelper.Pi);
				prev = q;
				q = at + new Vector2(-tangent.Y, tangent.X) * wander + offset;
				int w = s == 0 || (t >= LinkTaperIn && t <= LinkTaperOut) ? wide : grid;
				Stamp(sb, px, q, w, grid, ink, ref lastX, ref lastY, ref lastW);
			}
			// the head: two strokes flicked back from the tip, one a little longer, each kicking out as it ends
			Vector2 dir = (q - prev).SafeNormalize(Vector2.UnitY);
			for (int side = -1; side <= 1; side += 2) {
				float spread = LinkHeadAngle + (side > 0 ? 0.06f : -0.05f);
				float len = (LinkHeadLength + (side > 0 ? 2f : 0f) + ((h >> 14) & 1u)) * scale;
				Vector2 back = (-dir).RotatedBy(spread * side);
				Vector2 kick = new Vector2(-back.Y, back.X) * side;
				int barbSteps = (int)(len / grid);
				for (int s = 1; s <= barbSteps; s++) {
					float v = s / (float)barbSteps;
					Vector2 at = q + back * (v * len) + kick * (v * v * 1.6f * scale);
					Stamp(sb, px, at, v < 0.45f ? wide : grid, grid, ink, ref lastX, ref lastY, ref lastW);
				}
			}
		}

		/// <summary>A <paramref name="w"/> px square of the stroke centred on <paramref name="at"/>, snapped to the current grid;
		/// skipped when it would cover the last one exactly.</summary>
		private static void Stamp(SpriteBatch sb, Texture2D px, Vector2 at, int w, int grid, Color c, ref int lastX, ref int lastY, ref int lastW) {
			int x = (int)MathF.Floor((at.X - w * 0.5f) / grid) * grid;
			int y = (int)MathF.Floor((at.Y - w * 0.5f) / grid) * grid;
			if (x == lastX && y == lastY && w == lastW) {
				return;
			}
			lastX = x;
			lastY = y;
			lastW = w;
			sb.Draw(px, new Rectangle(x, y, w, w), c);
		}

		/// <summary>The hover text (rebuilt when the node, the points or the inventory change, else every half second).</summary>
		private string Tooltip(ResearchNode node, ResearchPlayer r) {
			int stamp = (int)(Main.GameUpdateCount / 30);
			if (node.Index == tipFor && stamp == tipStamp) {
				return tip;
			}
			tipFor = node.Index;
			tipStamp = stamp;
			builder.Clear();
			if (node.Teaser && !r.Visible(node)) {
				string hint = node.TeaserHint != null ? "Mods.Cogpunk.Research.Hints." + node.TeaserHint : "Mods.Cogpunk.Research.Teaser";
				builder.Append("[c/DFB94E:???]").Append('\n').Append("[c/8A909A:").Append(Language.GetTextValue(hint)).Append(']');
				if (node.TeaserProgress != null) {
					builder.Append('\n').Append("[c/8A909A:").Append(node.TeaserProgress(Main.LocalPlayer).Replace("]", "")).Append(']');
				}
				return tip = builder.ToString();
			}
			builder.Append("[c/DFB94E:").Append(node.DisplayName.Value).Append(']').Append('\n');
			builder.Append(node.Description.Value).Append('\n');
			if (node.Name == ResearchNodes.StopRightThere) {
				AddLine(Language.GetTextValue(r.SlowEvilSpread ? "Mods.Cogpunk.Research.EvilSpreadOn" : "Mods.Cogpunk.Research.EvilSpreadOff"), r.SlowEvilSpread);
				builder.Append(Language.GetTextValue("Mods.Cogpunk.Research.EvilSpreadToggle"));
				return tip = builder.ToString();
			}
			if (node.Name == ResearchNodes.TheBasics && !r.Has(node)) {
				builder.Append("[c/EED26E:").Append(Language.GetTextValue("Mods.Cogpunk.Research.BasicsNotice")).Append(']').Append('\n');
			}
			if (r.Has(node)) {
				string status = node.StatusText?.Invoke(Main.LocalPlayer);
				if (!string.IsNullOrEmpty(status)) {
					builder.Append('\n').Append("[c/EED26E:").Append(status.Replace("]", "")).Append(']');
				}
				bool completed = node.Completed != null && node.Completed();
				bool failed = !completed && node.Failed != null && node.Failed();
				string done = completed ? "Mods.Cogpunk.Research.QuestCompleted" : failed ? "Mods.Cogpunk.Research.QuestFailed"
					: node.IsArtifactRecord ? "Mods.Cogpunk.Artifacts.Found" : node.Record ? "Mods.Cogpunk.Research.Discovered" : "Mods.Cogpunk.Research.Researched";
				builder.Append('\n').Append(failed ? "[c/EC5646:" : "[c/8CE458:").Append(Language.GetTextValue(done)).Append(']');
				return tip = builder.ToString();
			}
			builder.Append('\n');
			if (node.Cost > 0) {
				AddLine(Language.GetTextValue("Mods.Cogpunk.Research.Cost", node.Cost, r.Knowledge), r.Knowledge >= node.Cost);
			}
			foreach (string req in node.Requires) {
				ResearchNode need = ResearchNodes.Get(req);
				if (need != null) {
					AddLine(Language.GetTextValue("Mods.Cogpunk.Research.Requires", need.DisplayName.Value), r.Has(need));
				}
			}
			if (node.ConditionText != null) {
				bool met = node.Condition == null || node.Condition(Main.LocalPlayer);
				AddLine(node.ConditionText(Main.LocalPlayer), met);
			}
			foreach (ResearchItemCost cost in node.Items) {
				int have = r.CountItems(cost);
				int required = cost.RequiredCount(r);
				AddLine(Language.GetTextValue("Mods.Cogpunk.Research.Takes", Language.GetTextValue("Mods.Cogpunk.Research.Costs." + cost.LabelKey, required), have),
					have >= required);
			}
			if (node.Coins > 0) {
				AddLine(Language.GetTextValue("Mods.Cogpunk.Research.CoinCost", Main.ValueToCoins(node.Coins)), Main.LocalPlayer.CanAfford(node.Coins));
			}
			builder.Append('\n').Append(r.Check(node) == ResearchPlayer.Blocker.None
				? "[c/8CE458:" + Language.GetTextValue("Mods.Cogpunk.Research.ClickToResearch") + "]"
				: "[c/8A909A:" + Language.GetTextValue("Mods.Cogpunk.Research.NotYet") + "]");
			return tip = builder.ToString();
		}

		private void AddLine(string text, bool met) {
			builder.Append(met ? "[c/8CE458:" : "[c/EC7A58:").Append(text.Replace("]", "")).Append(']').Append('\n');
		}
	}
}

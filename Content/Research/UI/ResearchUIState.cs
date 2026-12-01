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
			tree?.ResetView();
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
	/// as a click. Hover: the node's name, what it does and what it needs (met in green, missing in red); left
	/// click: unlock it if it can be (<see cref="ResearchPlayer.TryUnlock"/>), with a chime and a flash, or a dull
	/// click if not.
	/// <para>Drawn by hand (no element per node): the node squares are laid out every frame into a preallocated
	/// array, the tooltip is rebuilt only when the hovered node or what the player has changes.</para>
	/// </summary>
	public sealed class ResearchTreeView : UIElement
	{
		public const int NodeSize = 56;
		public const float SpacingX = 132f, SpacingY = 116f, BottomMargin = 64f;
		private const int BranchPadding = 8, BranchHeaderHeight = 22;
		public const int Stars = 260;
		private const int StarField = 2048;
		public const float DragThreshold = 6f, PanMargin = 24f;

		private static Asset<Texture2D> frames;                  // ResearchNode.png: locked, available, researched (56 x 56, 2 apart)
		private static Asset<Texture2D> questionMark;            // ResearchQuestion.png: Cogpunk-stylized teaser '?' (24 x 32)
		private static Asset<Texture2D> runes;                   // the Fundamental Stones' glyphs (14 x 18 on a 16 px stride)
		private static Asset<Texture2D>[] iconTextures;          // nodes' own icons (ResearchNode.IconTexture), by node index
		private const int GlyphW = 14, GlyphH = 18, GlyphStride = 16;
		private static readonly Color LinkDim = new(127, 135, 148), LinkLit = new(223, 185, 78);

		/// <summary>Only nodes for the current tab and selected artifact are drawn and counted for panning.</summary>
		public int Tab;
		public int ArtifactItemType { get; private set; }

		private Vector2 pan;
		private bool pressing, moved;
		private Vector2 pressAt, pressPan;
		private Rectangle[] rects = Array.Empty<Rectangle>();
		private readonly Rectangle[] branchBounds = new Rectangle[Enum.GetValues<ResearchBranch>().Length];
		private static readonly (ResearchBranch Branch, string Label, Color Accent)[] MainBranches = {
			(ResearchBranch.Cactus, "Mods.Cogpunk.Research.Branches.Cactus", new Color(166, 195, 113)),
			(ResearchBranch.Gems, "Mods.Cogpunk.Research.Branches.Gems", new Color(151, 204, 187)),
			(ResearchBranch.Economics, "Mods.Cogpunk.Research.Branches.Economics", new Color(229, 197, 120)),
			(ResearchBranch.Sparks, "Mods.Cogpunk.Research.Branches.Sparks", new Color(235, 165, 113)),
			(ResearchBranch.Exploration, "Mods.Cogpunk.Research.Branches.Exploration", new Color(144, 187, 221)),
			(ResearchBranch.Combat, "Mods.Cogpunk.Research.Branches.Combat", new Color(226, 149, 149)),
			(ResearchBranch.Utility, "Mods.Cogpunk.Research.Branches.Utility", new Color(193, 177, 223)),
		};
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

		public void SelectArtifact(int itemType) {
			if (ArtifactItemType != itemType) {
				ArtifactItemType = itemType;
				ResetView();
			}
		}

		public void ResetView() {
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
			float cx = d.X + d.Width / 2f + pan.X;
			float originY = d.Y + RowOrigin(d.Height) + pan.Y;
			float columnStep = ColumnStep(d.Width), rowStep = RowStep(d.Height);
			Array.Clear(branchBounds);
			for (int k = 0; k < nodes.Count; k++) {
				ResearchNode node = nodes[k];
				int x = (int)MathF.Round(cx + node.Column * columnStep - NodeSize / 2f);
				int y = (int)MathF.Round(originY - node.Row * rowStep - NodeSize / 2f);
				rects[k] = new Rectangle(x, y, NodeSize, NodeSize);
				if (IsMainTab && node.Tab == ResearchNodes.MainTab && node.Branch != ResearchBranch.None) {
					ref Rectangle bounds = ref branchBounds[(int)node.Branch];
					bounds = bounds.IsEmpty ? rects[k] : Rectangle.Union(bounds, rects[k]);
				}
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
			float half = NodeSize / 2f + (IsMainTab ? BranchPadding : 0);
			float columnStep = ColumnStep(d.Width), rowStep = RowStep(d.Height);
			float x0 = minC * columnStep - half, x1 = maxC * columnStep + half;
			float yTop = RowOrigin(d.Height) - maxR * rowStep - half;
			float yBottom = RowOrigin(d.Height) - minR * rowStep + half;
			float a = d.Width / 2f - PanMargin - x1, b = -d.Width / 2f + PanMargin - x0;
			float c = PanMargin - yTop, e = d.Height - PanMargin - yBottom;
			pan.X = MathHelper.Clamp(pan.X, Math.Min(a, b), Math.Max(a, b));
			pan.Y = MathHelper.Clamp(pan.Y, Math.Min(c, e), Math.Max(c, e));
		}

		public override void LeftMouseDown(UIMouseEvent evt) {
			base.LeftMouseDown(evt);
			pressing = true;
			moved = false;
			pressAt = Main.MouseScreen;
			pressPan = pan;
		}

		public override void LeftClick(UIMouseEvent evt) {
			base.LeftClick(evt);
			if (moved) {
				return;                                          // that was a drag, not a click
			}
			if (hovered < 0 || hovered >= ResearchNodes.All.Count) {
				return;
			}
			ResearchNode node = ResearchNodes.All[hovered];
			if (!OnTab(node) || !rects[hovered].Contains(evt.MousePosition.ToPoint())) {
				return;
			}
			ResearchPlayer r = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			if (r.TryUnlock(node)) {
				SoundEngine.PlaySound(SoundID.ResearchComplete);
				Main.NewText(Language.GetTextValue("Mods.Cogpunk.Research.Unlocked", node.DisplayName.Value), new Color(223, 185, 78));
				flashNode = hovered;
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
			if (IsMainTab) {
				DrawMainBranches(sb, px, area);
			}
			Player player = Main.LocalPlayer;
			ResearchPlayer research = player.GetModPlayer<ResearchPlayer>();
			var nodes = ResearchNodes.All;

			// links first (under the nodes); a teaser's line shows with its question mark
			for (int k = 0; k < nodes.Count; k++) {
				if (!OnTab(nodes[k]) || (!nodes[k].Teaser && !research.Visible(nodes[k]))) {
					continue;
				}
				foreach (string link in nodes[k].Links) {
					ResearchNode from = ResearchNodes.Get(link);
					if (from != null && from.Index < rects.Length && OnTab(from) && research.Visible(from)) {
						DrawLink(sb, px, rects[from.Index], rects[k], research.Has(from) ? LinkLit : LinkDim);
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
						Texture2D qt = questionMark.Value;
						Vector2 qAt = new((r.X + (r.Width - qt.Width) / 2) & ~1, (r.Y + (r.Height - qt.Height) / 2) & ~1);
						sb.Draw(qt, qAt, overTeaser ? Color.White : new Color(232, 232, 240));
					}
					else {
						Utils.DrawBorderStringBig(sb, "?", r.Center.ToVector2(), new Color(223, 185, 78), 0.75f, 0.5f, 0.42f);
					}
					continue;
				}
				ResearchPlayer.Blocker why = research.Check(node);
				int state = why == ResearchPlayer.Blocker.Unlocked ? 2 : why == ResearchPlayer.Blocker.None ? 1 : 0;
				bool over = IsMouseHovering && r.Contains(mouse);
				if (over) {
					hovered = k;
				}
				bool isBasics = node.Name == ResearchNodes.TheBasics;
				if (isBasics) {
					DrawBasicsPedestal(sb, px, r, state);
				}
				DrawNode(sb, px, r, state, over, k == flashNode ? flashTicks : 0);
				Color tint = state == 0 ? new Color(120, 120, 130) : Color.White;
				if (!DrawIconTexture(sb, k, r, tint) && !DrawGlyph(sb, node.IconGlyph, r, tint)) {
					ItemSlot.DrawItemIcon(icons[k], ItemSlot.Context.InventoryItem, sb, r.Center.ToVector2(), 1f, 32f, tint);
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

		private void DrawMainBranches(SpriteBatch sb, Texture2D pixel, Rectangle view) {
			foreach ((ResearchBranch branch, string labelKey, Color accent) in MainBranches) {
				Rectangle panel = branchBounds[(int)branch];
				if (panel.IsEmpty) {
					continue;
				}
				panel.Inflate(BranchPadding, BranchPadding);
				bool headerAtBottom = branch is ResearchBranch.Gems or ResearchBranch.Economics or ResearchBranch.Utility;
				if (!headerAtBottom) {
					panel.Y -= BranchHeaderHeight;
				}
				panel.Height += BranchHeaderHeight;
				if (!view.Intersects(panel)) {
					continue;
				}
				int headerY = headerAtBottom ? panel.Bottom - BranchHeaderHeight : panel.Y;
				sb.Draw(pixel, panel, new Color(24, 23, 38));
				sb.Draw(pixel, new Rectangle(panel.X, headerY, panel.Width, BranchHeaderHeight), new Color(31, 29, 46));
				sb.Draw(pixel, new Rectangle(panel.X, headerY, panel.Width, 2), accent * 0.7f);
				// Align the title towards The Basics so it stays in view even when the rest of the branch needs panning.
				float anchor = branch switch {
					ResearchBranch.Cactus or ResearchBranch.Gems or ResearchBranch.Exploration => 1f,
					ResearchBranch.Economics or ResearchBranch.Sparks or ResearchBranch.Combat => 0f,
					_ => 0.5f,
				};
				float titleX = MathHelper.Lerp(panel.Left + BranchPadding, panel.Right - BranchPadding, anchor);
				Utils.DrawBorderString(sb, Language.GetTextValue(labelKey), new Vector2(titleX, headerY + 12f), accent, 0.8f, anchor, 0.5f);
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

		/// <summary>A sigil from the Fundamental Stones' glyph sheet as a node's icon, at 2x (whole pixels), glowing pale blue like
		/// the cuts in the slate; false when the node has none or the sheet is missing (the item icon is drawn instead).</summary>
		private static bool DrawGlyph(SpriteBatch sb, int glyph, Rectangle r, Color tint) {
			if (glyph < 0 || runes?.IsLoaded != true) {
				return false;
			}
			Rectangle source = new(glyph * GlyphStride, 0, GlyphW, GlyphH);
			if (source.Right > runes.Value.Width || source.Bottom > runes.Value.Height) {
				return false;
			}
			Vector2 at = new(r.Center.X - GlyphW, r.Center.Y - GlyphH);
			sb.Draw(runes.Value, at, source, tint, 0f, Vector2.Zero, 2f, SpriteEffects.None, 0f);
			return true;
		}

		/// <summary>
		/// A node's own icon texture (<see cref="ResearchNode.IconTexture"/>, 2x art, drawn at scale 1 on whole pixels
		/// in the middle of its square); false when it has none or it is missing (the glyph or the item is drawn
		/// instead). Each is asked for once, on clients, only when it exists.
		/// </summary>
		private static bool DrawIconTexture(SpriteBatch sb, int k, Rectangle r, Color tint) {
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
			Texture2D t = icon.Value;
			Vector2 at = new((int)(r.Center.X - t.Width / 2f) & ~1, (int)(r.Center.Y - t.Height / 2f) & ~1);
			sb.Draw(t, at, tint);
			return true;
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
		private static void DrawNode(SpriteBatch sb, Texture2D px, Rectangle r, int state, bool over, int flash) {
			if (frames?.IsLoaded == true) {
				Rectangle src = new(0, state * (NodeSize + 2), NodeSize, NodeSize);
				if (src.Bottom <= frames.Value.Height) {
					sb.Draw(frames.Value, r, src, Color.White);
				}
			}
			else {
				Color rim = state == 2 ? new Color(223, 185, 78) : state == 1 ? new Color(140, 201, 176) : new Color(79, 85, 98);
				sb.Draw(px, r, new Color(21, 22, 28));
				sb.Draw(px, new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, r.Height - 4), rim);
				sb.Draw(px, new Rectangle(r.X + 6, r.Y + 6, r.Width - 12, r.Height - 12), new Color(30, 28, 44));
			}
			if (over) {
				sb.Draw(px, new Rectangle(r.X, r.Y, r.Width, 2), Color.White);
				sb.Draw(px, new Rectangle(r.X, r.Bottom - 2, r.Width, 2), Color.White);
				sb.Draw(px, new Rectangle(r.X, r.Y, 2, r.Height), Color.White);
				sb.Draw(px, new Rectangle(r.Right - 2, r.Y, 2, r.Height), Color.White);
			}
			if (flash > 0) {
				sb.Draw(px, r, new Color(255, 250, 222) * (flash / 30f * 0.6f));
			}
		}

		/// <summary>
		/// Ornate double-rimmed root frame and corner brackets around <see cref="ResearchNodes.TheBasics"/> so it
		/// stands out as the keystone node of the tree.
		/// </summary>
		private static void DrawBasicsPedestal(SpriteBatch sb, Texture2D px, Rectangle r, int state) {
			float pulse = 0.65f + 0.35f * MathF.Sin(Main.GlobalTimeWrappedHourly * 4.5f);
			Color outer = state == 2 ? new Color(223, 185, 78)
				: state == 1 ? Color.Lerp(new Color(140, 201, 176), new Color(223, 185, 78), pulse)
				: Color.Lerp(new Color(184, 138, 51), new Color(238, 210, 110), pulse);
			Rectangle frame = new(r.X - 6, r.Y - 6, r.Width + 12, r.Height + 12);
			if (state != 2) {
				Rectangle halo = new(r.X - 10, r.Y - 10, r.Width + 20, r.Height + 20);
				sb.Draw(px, halo, new Color(223, 185, 78, 0) * (0.18f + 0.18f * pulse));
			}
			sb.Draw(px, frame, new Color(21, 22, 28));
			sb.Draw(px, new Rectangle(frame.X + 2, frame.Y + 2, frame.Width - 4, 2), outer);
			sb.Draw(px, new Rectangle(frame.X + 2, frame.Bottom - 4, frame.Width - 4, 2), outer);
			sb.Draw(px, new Rectangle(frame.X + 2, frame.Y + 2, 2, frame.Height - 4), outer);
			sb.Draw(px, new Rectangle(frame.Right - 4, frame.Y + 2, 2, frame.Height - 4), outer);
			// Corner brackets (6x6 brass accents)
			Color corner = new(238, 210, 110);
			sb.Draw(px, new Rectangle(frame.X - 2, frame.Y - 2, 8, 2), corner);
			sb.Draw(px, new Rectangle(frame.X - 2, frame.Y - 2, 2, 8), corner);
			sb.Draw(px, new Rectangle(frame.Right - 6, frame.Y - 2, 8, 2), corner);
			sb.Draw(px, new Rectangle(frame.Right, frame.Y - 2, 2, 8), corner);
			sb.Draw(px, new Rectangle(frame.X - 2, frame.Bottom, 8, 2), corner);
			sb.Draw(px, new Rectangle(frame.X - 2, frame.Bottom - 6, 2, 8), corner);
			sb.Draw(px, new Rectangle(frame.Right - 6, frame.Bottom, 8, 2), corner);
			sb.Draw(px, new Rectangle(frame.Right, frame.Bottom - 6, 2, 8), corner);
		}

		/// <summary>Bouncing pointer arrow and localized "START HERE" badge below <see cref="ResearchNodes.TheBasics"/> while it
		/// has not yet been researched, so players immediately see it must be unlocked first.</summary>
		private static void DrawBasicsCallout(SpriteBatch sb, Texture2D px, Rectangle r, bool ready) {
			int bounce = ((int)(MathF.Sin(Main.GlobalTimeWrappedHourly * 5f) * 3f)) & ~1;
			int tipX = r.Center.X & ~1;
			int tipY = (r.Bottom + 10 + bounce) & ~1;
			Color arrowCol = ready ? new Color(140, 228, 88) : new Color(238, 210, 110);
			for (int row = 0; row < 5; row++) {
				int half = row * 2;
				sb.Draw(px, new Rectangle(tipX - half - 2, tipY + row * 2, half * 2 + 4, 2), new Color(21, 22, 28));
				sb.Draw(px, new Rectangle(tipX - half, tipY + row * 2, half * 2, 2), arrowCol);
			}
			string label = Language.GetTextValue("Mods.Cogpunk.Research.StartHere");
			Vector2 size = Terraria.GameContent.FontAssets.MouseText.Value.MeasureString(label) * 0.78f;
			int pillW = ((int)size.X + 16) & ~1;
			int pillH = 22;
			Rectangle pill = new(tipX - pillW / 2, tipY + 12, pillW, pillH);
			sb.Draw(px, pill, new Color(21, 22, 28) * 0.92f);
			sb.Draw(px, new Rectangle(pill.X, pill.Y, pill.Width, 2), arrowCol);
			sb.Draw(px, new Rectangle(pill.X, pill.Bottom - 2, pill.Width, 2), arrowCol);
			sb.Draw(px, new Rectangle(pill.X, pill.Y, 2, pill.Height), arrowCol);
			sb.Draw(px, new Rectangle(pill.Right - 2, pill.Y, 2, pill.Height), arrowCol);
			Utils.DrawBorderString(sb, label, new Vector2(pill.Center.X, pill.Center.Y + 2f), arrowCol, 0.78f, 0.5f, 0.5f);
		}

		/// <summary>
		/// A curved arrow from <paramref name="a"/> to <paramref name="b"/>: a quadratic curve of 2 px dots and a head
		/// of dots at its end; from the top of a node below to the bottom of one above, or side to side between nodes
		/// on one row.
		/// </summary>
		private static void DrawLink(SpriteBatch sb, Texture2D px, Rectangle a, Rectangle b, Color c) {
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
			const int steps = 40;
			Vector2 last = p0;
			for (int s = 0; s <= steps; s++) {
				float t = s / (float)steps;
				Vector2 q = (1 - t) * (1 - t) * p0 + 2 * (1 - t) * t * p1 + t * t * p2;
				sb.Draw(px, new Rectangle((int)q.X & ~1, (int)q.Y & ~1, 2, 2), c);
				if (s == steps - 2) {
					last = q;
				}
			}
			Vector2 dir = (p2 - last).SafeNormalize(Vector2.UnitY);
			Vector2 side = new(-dir.Y, dir.X);
			for (int k = 1; k <= 4; k++) {
				Vector2 q1 = p2 - dir * (k * 2f) + side * (k * 2f), q2 = p2 - dir * (k * 2f) - side * (k * 2f);
				sb.Draw(px, new Rectangle((int)q1.X & ~1, (int)q1.Y & ~1, 2, 2), c);
				sb.Draw(px, new Rectangle((int)q2.X & ~1, (int)q2.Y & ~1, 2, 2), c);
			}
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
			if (node.Name == ResearchNodes.TheBasics && !r.Has(node)) {
				builder.Append("[c/EED26E:").Append(Language.GetTextValue("Mods.Cogpunk.Research.BasicsNotice")).Append(']').Append('\n');
			}
			if (r.Has(node)) {
				string done = node.IsArtifactRecord ? "Mods.Cogpunk.Artifacts.Found"
					: node.Record ? "Mods.Cogpunk.Research.Discovered" : "Mods.Cogpunk.Research.Researched";
				builder.Append('\n').Append("[c/8CE458:").Append(Language.GetTextValue(done)).Append(']');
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

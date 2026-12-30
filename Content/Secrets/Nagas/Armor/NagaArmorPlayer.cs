using System;
using System.IO;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Nagas.Armor.NagaSpiritData;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>
	/// The Naga Scale armor's set bonus: a serpent sleeps in the scales, and eats the next debuff somebody lays on its wearer (what counts: <see cref="DebuffOrigin"/>). They get
	/// <see cref="Restored"/> life and mana, and for a while they cast faster for half the mana and nobody can lay that debuff on them again (<see cref="SerpentsHaste"/>); it sheds
	/// its skin and is hungry again after <see cref="RechargeTicks"/> (<see cref="ShedSkin"/>).
	/// <para><b>How, and what it costs</b> (user: "Verify optimized way to implement"): the game has no hook that says a debuff is coming, and every buff of every player goes
	/// through <c>Player.AddBuff</c> many times a tick, so a detour there would cost everybody. Instead the wearer's own client looks through their own list, once a tick, just
	/// before the game lets the buffs act (<see cref="PreUpdateBuffs"/>, decompiled <c>Player.Update</c>): one pass over 44 numbers against a table, no memory. A debuff laid on by
	/// a hit is found before its first tick, so it never does anything. Who doesn't wear the set, or waits for it, pays one comparison.</para>
	/// <para>Only what is new counts: the list of the tick before is kept (<see cref="before"/>), so what somebody already had when they put the set on, or when it woke, stays.</para>
	/// </summary>
	public sealed class NagaArmorPlayer : ModPlayer
	{
		public const int Restored = 75, HasteTicks = 15 * 60, RechargeTicks = 120 * 60;

		/// <summary>This tick: the whole set is worn; the haste runs; the serpent recovers. Set by the armor and the buffs, read a tick later.</summary>
		public bool Worn, Hasted, Recovering;
		private bool wears, recovers;
		private int[] before = Array.Empty<int>();
		private bool noted;                                                // the list in `before` is last tick's
		private int restoreIn;

		// what everybody sees (clients)
		public const int PictureTicks = 2, CoilTicks = 4;
		internal int Strike, Shed;                                          // ticks since it struck, since it left its skin; 0: not now
		internal int Eaten;                                                 // the debuff: its icon, and what they are immune to while the haste lasts
		internal int Side = 1;                                              // which way it struck
		internal float Turn;                                                // where in the coil's loop it is, pictures
		internal float Kick;                                                // a spell was just cast
		internal NagaTail Tail;                                             // the greaves', made when they are first worn
		internal int Recharge;                                              // ticks to go, as far as this client knows
		private bool coiled;

		/// <summary>The serpent is awake.</summary>
		public bool Ready => wears && !recovers;

		/// <summary>How much of it has grown back, 0..1.</summary>
		internal float Regrown => recovers ? 1f - MathHelper.Clamp(Recharge / (float)RechargeTicks, 0f, 1f) : 1f;

		internal bool Coiled => coiled;

		public override void ResetEffects() {
			wears = Worn;
			recovers = Recovering;
			coiled = Hasted;
			Worn = Hasted = Recovering = false;
		}

		public override void UpdateDead() {
			noted = false;
			restoreIn = 0;
			Strike = Shed = 0;
			Worn = Hasted = Recovering = wears = coiled = false;
			Tail?.Forget();
		}

		public override void ModifyManaCost(Item item, ref float reduce, ref float mult) {
			if (Hasted) {
				mult *= 1f - SerpentsHaste.ManaSaved / 100f;
			}
		}

		public override void PreUpdateBuffs() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (!Ready) {
				noted = false;
				return;
			}
			if (noted) {
				for (int slot = 0; slot < Player.MaxBuffs; slot++) {
					int type = Player.buffType[slot];
					if (type > 0 && Main.debuff[type] && Array.IndexOf(before, type) < 0 && DebuffOrigin.IsAttack(Player, slot)) {
						Devour(slot);
						return;
					}
				}
			}
			if (before.Length != Player.MaxBuffs) {
				before = new int[Player.MaxBuffs];
			}
			Array.Copy(Player.buffType, before, before.Length);
			noted = true;
		}

		/// <summary>The wearer's client: that one is gone, and what it was worth comes back to them (a tick later: this early in a tick their greatest life and mana aren't worked
		/// out, and if it was a debuff that stops healing it still does).</summary>
		private void Devour(int slot) {
			int type = Player.buffType[slot];
			Player.DelBuff(slot);
			Player.AddBuff(ModContent.BuffType<SerpentsHaste>(), HasteTicks);
			Player.AddBuff(ModContent.BuffType<ShedSkin>(), RechargeTicks);
			restoreIn = 2;
			noted = false;
			recovers = true;
			Show(type);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<NagaDevourPacket>().Send(Player.whoAmI, type);
			}
		}

		public override void PostUpdateMiscEffects() {
			if (restoreIn > 0 && --restoreIn == 0 && !Player.dead) {
				Player.Heal(Restored);
				Player.statMana = Math.Min(Player.statManaMax2, Player.statMana + Restored);
				Player.ManaEffect(Restored);
			}
		}

		/// <summary>Every side that sees it: it strikes.</summary>
		internal void Show(int type) {
			Strike = 1;
			Shed = 0;
			Eaten = type;
			Side = Player.direction == 0 ? 1 : Player.direction;
			Turn = 0f;
			Recharge = RechargeTicks;
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = -0.45f, Volume = 0.8f, MaxInstances = 2 }, Player.Center);       // the nagas' hiss
			}
		}

		public override void PostUpdate() {
			if (Recharge > 0) {
				Recharge--;
			}
			if (Main.dedServ) {
				return;
			}
			Kick = Math.Max(0f, Kick - 0.05f);
			if (Hasted && Player.ItemAnimationJustStarted && Player.HeldItem.CountsAsClass(DamageClass.Magic)) {
				Kick = 1f;
			}
			Drag();
			Spirit();
		}

		/// <summary>The tail, by where its wearer is drawn now (<c>gfxOffY</c>: a step up is taken at once and shown gliding).</summary>
		private void Drag() {
			if (Player.legs <= 0 || Player.legs != NagaArmorArt.LegSlot || Player.mount.Active) {
				Tail?.Forget();
				return;
			}
			bool left = Player.direction == -1, down = Player.gravDir == -1f;
			(Tail ??= new NagaTail()).Step(Player.position + new Vector2((Player.width - 40) / 2, Player.height - 52 + Player.gfxOffY) + NagaTailLayer.Hip(Player, left, down), left ? -1 : 1, down ? -1 : 1);
		}

		private void Spirit() {
			if (Strike > 0) {
				Strike++;
				Vector2 prey = Player.MountedCenter + new Vector2(R.PreyX * Side, R.PreyY);
				if (Strike == R.Bite * PictureTicks) {
					Bite(prey);
				}
				Lighting.AddLight(Player.Center, 0.10f, 0.55f, 0.34f);
				if (Strike > R.StrikeFrames * PictureTicks) {
					Strike = 0;
				}
				return;
			}
			if (Hasted) {
				Turn = (Turn + (1f + 1.2f * Kick) / CoilTicks) % R.CoilFrames;
				float light = 0.75f + 0.5f * Kick;
				Lighting.AddLight(Player.Center, 0.07f * light, 0.40f * light, 0.25f * light);
				if (Main.rand.NextBool(Kick > 0f ? 2 : 7)) {
					Motes(Player.Center + Main.rand.NextVector2Circular(22f, 26f), 1, 0.4f, new Vector2(0f, -0.9f), 0.8f);
				}
				return;
			}
			if (coiled && Shed == 0 && !Player.dead) {                        // the haste ended this tick: out of its skin
				Shed = 1;
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = 0.1f, Volume = 0.45f, MaxInstances = 2 }, Player.Center);
			}
			if (Shed > 0 && ++Shed > R.ShedFrames * 4) {
				Shed = 0;
			}
		}

		private void Bite(Vector2 at) {
			SoundEngine.PlaySound(SoundID.Item2 with { Pitch = -0.5f, Volume = 0.9f }, at);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.35f, Volume = 0.55f }, at);
			for (int k = 0; k < 18; k++) {
				Vector2 way = (MathHelper.TwoPi * k / 18f).ToRotationVector2();
				Motes(at + way * 6f, 1, 0.3f, way * (k % 2 == 0 ? 4.2f : 2.6f), 1.15f);
			}
			for (int k = 0; k < 10 && CogpunkClientConfig.RollEffect(); k++) {      // what is left of it
				if (SafeSpawn.TryNewDust(at - new Vector2(8f), 16, 16, DustID.Smoke, out Dust d, 0f, 0f, 120, new Color(150, 90, 170), 1.1f)) {
					d.velocity = Main.rand.NextVector2Circular(2.4f, 2.4f);
					d.noGravity = true;
				}
			}
		}

		internal static void Motes(Vector2 at, int count, float spread, Vector2 drift, float scale) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at, 0, 0, DustID.GemEmerald, out Dust d)) {
					d.velocity = drift + Main.rand.NextVector2Circular(spread, spread);
					d.noGravity = true;
					d.scale = scale * Main.rand.NextFloat(0.8f, 1.2f);
				}
			}
		}

		/// <summary>As the lump goes down, a green light runs over the wearer.</summary>
		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			int from = (R.Bite + 2) * PictureTicks;
			if (Strike <= from || CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				return;
			}
			float k = MathF.Sin(MathHelper.Pi * MathHelper.Clamp((Strike - from) / 16f, 0f, 1f));
			r = MathHelper.Lerp(r, 0.55f, k * 0.7f);
			g = MathHelper.Lerp(g, 1f, k);
			b = MathHelper.Lerp(b, 0.80f, k * 0.7f);
			fullBright |= k > 0.35f;
		}
	}

	/// <summary>The wearer's client -> server -> the others: the serpent ate this debuff (three bytes), for its strike. What it does for the wearer rides on their buffs, life and
	/// mana, which vanilla sends.</summary>
	public sealed class NagaDevourPacket : CogpunkPacket
	{
		public void Send(int player, int buff, int toClient = -1, int ignoreClient = -1) {
			ModPacket packet = Begin();
			packet.Write((byte)player);
			packet.Write((ushort)buff);
			packet.Send(toClient, ignoreClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int player = reader.ReadByte(), buff = reader.ReadUInt16();
			if (!PlayerStateSync.TryAccept(player, sender, out Player p) || buff <= 0 || buff >= BuffLoader.BuffCount) {
				return;
			}
			p.GetModPlayer<NagaArmorPlayer>().Show(buff);
			if (PlayerStateSync.ShouldRelay(p)) {
				Send(player, buff, -1, sender);
			}
		}
	}
}

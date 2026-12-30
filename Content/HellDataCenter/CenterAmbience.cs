using System;
using Cogpunk.Content.HellDataCenter.Core;
using Cogpunk.Content.HellDataCenter.Gate;
using Cogpunk.Content.HellDataCenter.Tiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using ReLogic.Utilities;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using L = Cogpunk.Content.HellDataCenter.Generation.CenterLayout;

namespace Cogpunk.Content.HellDataCenter
{
	/// <summary>
	/// What the Hellish Data Center sounds and breathes like, for whoever is in it (clients only): the hum of the servers, loudest in the stacks; the fire in the gate; the stone's beat (<see cref="CorePulse"/>), a deep thump
	/// that is near in the core and far at the gate, and shakes a little dust loose there; embers off the lava and the gratings, green motes among the machines. art/helldatacenter/make_center_sounds.py.
	/// </summary>
	public sealed class CenterAmbience : ModSystem
	{
		private static readonly SoundStyle Hum = new("Cogpunk/Assets/Sounds/Ambience/ServerHum", SoundType.Ambient) { IsLooped = true, Volume = 0.75f, MaxInstances = 1 };
		private static readonly SoundStyle Fire = new("Cogpunk/Assets/Sounds/Ambience/FelFire", SoundType.Ambient) { IsLooped = true, Volume = 0.9f, MaxInstances = 1 };
		private static readonly SoundStyle Beat = new("Cogpunk/Assets/Sounds/Ambience/CoreBeat", SoundType.Ambient) { MaxInstances = 2 };

		/// <summary>A sound that goes on for as long as it is wanted: it starts, swells, sinks and stops with what it is asked for.</summary>
		private struct Loop
		{
			private SlotId slot;
			private float volume;

			public void Want(in SoundStyle style, float wanted) {
				volume = MathHelper.Lerp(volume, wanted, 0.03f);
				bool playing = SoundEngine.TryGetActiveSound(slot, out ActiveSound sound) && sound.IsPlayingOrPaused;
				if (wanted <= 0f && volume < 0.01f) {
					if (playing) {
						sound.Stop();
					}
					volume = 0f;
					return;
				}
				if (!playing) {
					slot = SoundEngine.PlaySound(style);
					if (!SoundEngine.TryGetActiveSound(slot, out sound)) {
						return;
					}
				}
				sound.Volume = volume;
			}

			public void Stop() {
				if (SoundEngine.TryGetActiveSound(slot, out ActiveSound sound)) {
					sound.Stop();
				}
				volume = 0f;
			}
		}

		private static Loop hum, fire;
		private static int beat = -1;

		public override void OnWorldUnload() {
			if (!Main.dedServ) {
				hum.Stop();
				fire.Stop();
			}
			beat = -1;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.LocalPlayer == null) {
				return;
			}
			Player me = Main.LocalPlayer;
			bool here = CenterSystem.Contains(me.Center);
			hum.Want(Hum, here ? HumAt(me.Center) : 0f);
			fire.Want(Fire, here && FelGate.Up ? MathHelper.Clamp(1.1f - Vector2.Distance(me.Center, CenterSystem.GateBox.Center() * 16f) / 1100f, 0f, 1f) : 0f);
			if (!here) {
				beat = -1;
				return;
			}
			int now = CorePulse.Count;
			if (beat != now) {
				if (beat >= 0) {
					Thump(me);
				}
				beat = now;
			}
			Motes();
		}

		/// <summary>How loud the servers are: from outside a murmur, in the stacks and the loft over them everything.</summary>
		private static float HumAt(Vector2 at) {
			Rectangle area = CenterSystem.Area;
			float x = at.X / 16f - area.X, y = at.Y / 16f - area.Y;
			if (x < L.Front) {
				return 0.10f;
			}
			float dx = Math.Max(0f, Math.Abs(x - 152f) - 26f), dy = Math.Max(0f, Math.Abs(y - 54f) - 28f);
			return MathHelper.Clamp(1f - (dx + dy * 1.6f) / 60f, 0.28f, 1f);
		}

		private static void Thump(Player me) {
			float far = Vector2.Distance(me.Center, CenterSystem.Heart) / 16f;
			SoundEngine.PlaySound(Beat with { Volume = MathHelper.Clamp(1.05f - far / 190f, 0.12f, 1f) });
			if (!CenterSystem.CoreHall.Contains(me.Center.ToTileCoordinates())) {
				return;
			}
			for (int k = 0; k < 10 && CogpunkClientConfig.RollEffect(); k++) {          // a little dust, loose from the vault
				Vector2 at = me.Center + new Vector2(Main.rand.NextFloat(-700f, 700f), -Main.rand.NextFloat(80f, 420f));
				if (!Collision.SolidCollision(at, 4, 4) && SafeSpawn.TryNewDust(at, 4, 4, DustID.Ash, out Dust d)) {
					d.velocity = new Vector2(0f, Main.rand.NextFloat(0.4f, 1.6f));
					d.scale = 1.1f;
				}
			}
		}

		/// <summary>Three places on the screen a tick: over lava or a grating an ember rises, among the machines now and then a green mote.</summary>
		private static void Motes() {
			for (int k = 0; k < 3; k++) {
				int i = (int)((Main.screenPosition.X + Main.rand.Next(Main.screenWidth)) / 16f), j = (int)((Main.screenPosition.Y + Main.rand.Next(Main.screenHeight)) / 16f);
				if (!CenterSystem.ContainsTile(i, j) || !TileSafety.TryGetTile(i, j, out Tile here, 5) || here.HasTile && Main.tileSolid[here.TileType] || here.LiquidAmount > 0) {
					continue;
				}
				Tile under = Main.tile[i, j + 1];
				bool hot = under.LiquidAmount > 0 && under.LiquidType == LiquidID.Lava || under.HasTile && under.TileType == ModContent.TileType<HellGrateTile>();
				if (!hot && (!CenterSystem.InBuilding(i, j) || !Main.rand.NextBool(9)) || !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(new Vector2(i * 16f, j * 16f + (hot ? 10f : 0f)), 16, 4, hot ? DustID.Torch : DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = hot ? new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(-2.6f, -1.0f)) : new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), Main.rand.NextFloat(-0.7f, -0.2f));
					d.scale = hot ? Main.rand.NextFloat(0.9f, 1.5f) : Main.rand.NextFloat(0.5f, 0.8f);
				}
			}
		}
	}
}

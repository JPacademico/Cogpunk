using System;
using System.IO;
using Cogpunk.Content.DisposalFacility.Items;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using C = Cogpunk.Content.DisposalFacility.Scales.ScalesChain;

namespace Cogpunk.Content.DisposalFacility.Scales
{
	/// <summary>
	/// Half-Life (<see cref="ScalesChain"/>; user, 2026-12-30: "a hit that would be fatal while the scales are active puts them out and heals 120 health instead, they cant charge again for 3 minutes after that"). With Hot Zone that is
	/// one of the things an ally in their light has, too: whoever of them would have died first is saved, and the scales are out for all of them.
	/// </summary>
	internal static class HalfLife
	{
		/// <summary>The dying player's own client, as every death is: whether this one is refused.</summary>
		public static bool Refuses(Player dying) {
			if (dying.whoAmI != Main.myPlayer || DeathSave.Taken(dying)) {
				return false;
			}
			IrradiatedScalesPlayer own = dying.GetModPlayer<IrradiatedScalesPlayer>();
			bool theirs = own.Burning && C.Has(dying, C.HalfLifeNode);
			Player wearer = theirs ? dying : dying.GetModPlayer<HotZonePlayer>().Source;
			if (wearer == null || !theirs && !C.Has(wearer, C.HalfLifeNode)) {
				return false;
			}
			DeathSave.Take(dying);
			dying.statLife = Math.Clamp(C.SavedLife, 1, Math.Max(1, dying.statLifeMax2));
			dying.HealEffect(dying.statLife);
			dying.SetImmuneTimeForAllTypes(C.SafeTicks);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				NetMessage.SendData(MessageID.PlayerLifeMana, -1, -1, null, dying.whoAmI);
			}
			if (theirs) {
				own.GoColdFor(C.ColdTicks);                             // they are seen to go out on the next tick, with all that comes with it
			}
			else {
				wearer.GetModPlayer<IrradiatedScalesPlayer>().Spend();
				ModContent.GetInstance<HalfLifePacket>().Send(wearer.whoAmI);
			}
			HalfLifeShell.Show(dying);
			return true;
		}
	}

	/// <summary>An ally's life was saved: their client -> the server (who looks whether that can be) -> the client of whoever wears the scales, which puts them out.</summary>
	public sealed class HalfLifePacket : CogpunkPacket
	{
		public void Send(int wearer, int toClient = -1) {
			if (Main.netMode == NetmodeID.SinglePlayer) {
				return;
			}
			ModPacket packet = Begin();
			packet.Write((byte)wearer);
			packet.Send(toClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			int index = reader.ReadByte();
			if (index >= Main.maxPlayers || !Main.player[index].active) {
				return;
			}
			Player wearer = Main.player[index];
			if (Main.netMode == NetmodeID.Server) {
				float reach = C.ZoneTiles * 16f + 800f;                   // and what they have moved since
				if (sender >= 0 && sender < Main.maxPlayers && Main.player[sender].active && C.Has(wearer, C.HalfLifeNode) && C.Has(wearer, C.ZoneNode) && Allies.Are(wearer, Main.player[sender])
					&& Vector2.DistanceSquared(wearer.Center, Main.player[sender].Center) < reach * reach) {
					Send(index, index);
				}
				return;
			}
			IrradiatedScalesPlayer scales = wearer.GetModPlayer<IrradiatedScalesPlayer>();
			if (index == Main.myPlayer && scales.Burning) {
				scales.GoColdFor(C.ColdTicks);
			}
		}
	}

	/// <summary>Half-Life (<see cref="ScalesChain"/>): the scales have just kept somebody alive, and stay cold until this is over, whatever becomes of their wearer meanwhile.</summary>
	public sealed class ColdScales : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}

	/// <summary>
	/// What everybody sees of it: the shell of hexagons the Salamancer hides in snaps shut round the wearer (<c>HalfLifeShell.png</c>, one column of cells), takes the blow, and flies apart. It hurts and helps nobody by itself:
	/// <see cref="HalfLife"/> has done that already.
	/// </summary>
	public sealed class HalfLifeShell : CogpunkProjectile
	{
		public const int Cell = 128, Stride = 130, Pictures = 11, TicksEach = 4;

		internal static void Show(Player wearer) => SafeSpawn.TryNewProjectile(wearer.GetSource_Misc("Cogpunk:IrradiatedScales"), wearer.MountedCenter, Vector2.Zero, ModContent.ProjectileType<HalfLifeShell>(), 0, 0f, out _,
			wearer.whoAmI, critical: true);

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Pictures * TicksEach;
			Projectile.aiStyle = -1;
			Projectile.hide = true;                                    // over the players: DrawBehind
		}

		public override void DrawBehind(int index, System.Collections.Generic.List<int> behindNPCsAndTiles, System.Collections.Generic.List<int> behindNPCs, System.Collections.Generic.List<int> behindProjectiles,
			System.Collections.Generic.List<int> overPlayers, System.Collections.Generic.List<int> overWiresUI) => overPlayers.Add(index);

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override bool? CanDamage() => false;

		public override void AI() {
			Player wearer = Main.player[Projectile.owner];
			if (wearer.active && !wearer.dead && MathSafety.IsFinite(wearer.Center)) {
				Projectile.Center = wearer.MountedCenter;
			}
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0]++ == 0f) {
				SoundEngine.PlaySound(SoundID.Item113 with { Pitch = 0.3f, Volume = 0.8f }, Projectile.Center);                       // the hall's alarm
				SoundEngine.PlaySound(SoundID.DD2_EtherianPortalOpen with { Pitch = 0.4f, Volume = 0.9f }, Projectile.Center);
				SoundEngine.PlaySound(SoundID.LiquidsWaterLava with { Pitch = -0.3f, Volume = 0.8f }, Projectile.Center);
				CombatText.NewText(wearer.getRect(), new Color(178, 240, 0), Language.GetTextValue("Mods.Cogpunk.Items.IrradiatedScales.Scram"), dramatic: true);
			}
			if (Projectile.timeLeft == (Pictures - 5) * TicksEach) {
				SoundEngine.PlaySound(SoundID.Item27 with { Pitch = -0.2f, Volume = 0.8f }, Projectile.Center);
				for (int k = 0; k < 22 && CogpunkClientConfig.RollEffect(); k++) {
					Vector2 way = Main.rand.NextVector2CircularEdge(1f, 1f);
					SludgeSystem.Mote(Projectile.Center + way * 40f, way * Main.rand.NextFloat(1f, 5f));
				}
			}
			float bright = MathHelper.Clamp(Projectile.timeLeft / 24f, 0f, 1f);
			Lighting.AddLight(Projectile.Center, 0.5f * bright, 1.1f * bright, 0.2f * bright);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle cell = new(0, Math.Clamp((Pictures * TicksEach - Projectile.timeLeft) / TicksEach, 0, Pictures - 1) * Stride, Cell, Cell);
			if (cell.Bottom > sheet.Height) {
				return false;                                           // no art: nothing
			}
			Vector2 at = Projectile.Center - Main.screenPosition;
			float dim = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.5f : 1f;
			ScalesArt.Halo(at, new Color(70, 190, 10, 0) * (dim * MathHelper.Clamp(Projectile.timeLeft / 30f, 0f, 0.8f)), 190f);
			Main.EntitySpriteDraw(sheet, at, cell, Color.White * 0.9f, 0f, new Vector2(Cell * 0.5f), 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(sheet, at, cell, new Color(120, 230, 40, 0) * (0.5f * dim), 0f, new Vector2(Cell * 0.5f), 1f, SpriteEffects.None);
			return false;
		}
	}
}

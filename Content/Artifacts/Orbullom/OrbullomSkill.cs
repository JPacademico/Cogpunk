using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Mechanist.Parry;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// The Orbullom's skill (user, 2026-12-30: "should give a skill (player set key/button)"): one key for either side of the fork, since nobody has both, and no default: the player binds it in Settings &gt; Controls.
	/// Black Hole opens one where the cursor points (<see cref="OrbHole"/>); Second Sun makes the next three volleys one big star each (<see cref="OrbSun"/>). Then the sky needs three minutes
	/// (<see cref="SkyMending"/>). With the last node a <see cref="CosmicRevelation"/> begins with it.
	/// </summary>
	public sealed class OrbullomSkill : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		public override void Load() => Key = KeybindLoader.RegisterKeybind(Mod, "OrbullomSkill", MechactusFormSystem.Unbound);

		public override void Unload() => Key = null;

		/// <summary>Clients: the key it is on, or null.</summary>
		internal static string BoundKey() => MechactusFormSystem.BoundKey(Key);

		/// <summary>The wearer's own client: the key was pressed.</summary>
		internal static bool TryUse(Player player, OrbullomPlayer orb) {
			OrbForm fork = OrbullomChain.Fork(player);
			if (player.whoAmI != Main.myPlayer || !orb.Worn || fork == OrbForm.Sky || !player.GetModPlayer<ParryPlayer>().Able()) {
				return false;
			}
			Item weapon = player.HeldItem;
			if (player.HasBuff(ModContent.BuffType<SkyMending>()) || fork == OrbForm.Hollow && (!OrbullomPlayer.Counts(weapon) || !OrbHole.Open(player, Main.MouseWorld, weapon))) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Pitch = -0.6f }, player.Center);                     // not yet, or nothing in hand for the hole to be as strong as
				return false;
			}
			if (fork == OrbForm.Radiant) {
				orb.Suns = OrbullomChain.SunVolleys;
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.2f, Volume = 0.9f }, player.Center);
				SoundEngine.PlaySound(SoundID.Item45 with { Pitch = -0.4f, Volume = 0.8f }, player.Center);
			}
			player.AddBuff(ModContent.BuffType<SkyMending>(), OrbullomChain.SkillRest);
			if (OrbullomChain.Has(player, OrbullomChain.RevealNode)) {
				orb.Reveal();
			}
			return true;
		}
	}

	/// <summary>The last node (user, 2026-12-30: "after using a orbullon skill (black hole or second sun) for the next 6 seconds all attacks count as fifth attack, picking up a floating wishing star adds 3 seconds to the
	/// duration instead of stacking additional fifth attacks"): <see cref="OrbullomPlayer.Revealing"/>.</summary>
	public sealed class CosmicRevelation : CogpunkBuff
	{
		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;
	}

	/// <summary>A second sun is up: so many of the next volleys are one big star (<see cref="OrbullomPlayer.Suns"/>, which keeps it; the others see it by this).</summary>
	public sealed class SecondSunRisen : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
		}
	}

	/// <summary>The sky in the globe hasn't closed again. It outlives its wearer.</summary>
	public sealed class SkyMending : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}
}

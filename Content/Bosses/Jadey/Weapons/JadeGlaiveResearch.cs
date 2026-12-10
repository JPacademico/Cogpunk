using System;
using Cogpunk.Content.Gems;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameInput;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	internal static class JadeGlaiveResearch
	{
		public const int FellBaseDamage = 25;
		public const int InfusionTicks = 5 * 60;
		public const float InfusionMultiplier = 1.10f;

		internal static bool IsInfused(Player owner) => owner.HasBuff(ModContent.BuffType<JadeGlaiveInfusion>());

		internal static bool HasFellEnergy(Player owner) => IsInfused(owner) &&
			owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.FellEnergy);

		internal static void Infuse(Player owner) => owner.AddBuff(ModContent.BuffType<JadeGlaiveInfusion>(), InfusionTicks);

		internal static int ScaleDamage(int damage, float factor) => Math.Max(1, (int)MathF.Round(damage * factor));

		public static void Modify(Player owner, NPC target, bool thrown, ref NPC.HitModifiers modifiers) {
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (research.Has(ResearchNodes.Lapidate) && JadeCurseNPC.Petrified(target)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.LapidateBonus;
			}
			if (thrown && research.Has(ResearchNodes.ThrowProficiency)) {
				modifiers.SourceDamage *= 1f + ResearchNodes.ThrowProficiencyBonus;
			}
			if (IsInfused(owner)) {
				modifiers.SourceDamage *= InfusionMultiplier;
			}
		}

		/// <summary>The petrification state is captured before the attack applies its own curse.</summary>
		public static void AfterHit(Player owner, NPC target, bool wasPetrified) {
			if (!wasPetrified || owner.whoAmI != Main.myPlayer || owner.dead) {
				return;
			}
			bool killed = target.life <= 0 || !target.active;
			ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
			if (research.Has(ResearchNodes.JadeTreatment)) {
				owner.Heal(killed ? ResearchNodes.JadeTreatmentKillHeal : ResearchNodes.JadeTreatmentHeal);
			}
			if (killed && research.Has(ResearchNodes.Lapidate)) {
				Infuse(owner);
			}
		}
	}

	public sealed class FellLinkSystem : ModSystem
	{
		internal static ModKeybind Key { get; private set; }

		public override void Load() => Key = KeybindLoader.RegisterKeybind(Mod, "FellLink", "None");

		public override void Unload() => Key = null;
	}

	public sealed class FellLinkPlayer : ModPlayer
	{
		public const int CooldownTicks = 8 * 60;
		public const int LandingSearchRadius = 3;
		private const int RodTeleportStyle = 1;

		public override void ProcessTriggers(TriggersSet triggersSet) {
			if (FellLinkSystem.Key?.JustPressed != true || Player.whoAmI != Main.myPlayer || Player.dead || Player.CCed
				|| Player.HasBuff(ModContent.BuffType<FellLinkCooldown>())
				|| !Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.FellLink)) {
				return;
			}
			int throwType = ModContent.ProjectileType<JadeGlaiveThrown>();
			foreach (Projectile glaive in Main.ActiveProjectiles) {
				if (glaive.owner != Player.whoAmI || glaive.type != throwType) {
					continue;
				}
				// The returning glaive can cross blocks, so look for the nearest place that fits the player.
				Vector2 wantBottom = glaive.Center + new Vector2(0f, Player.height / 2f);
				if (SpawnSpots.TryFindClear(wantBottom, Player.width, Player.height, LandingSearchRadius, out Vector2 bottom)) {
					Vector2 destination = bottom - new Vector2(Player.width / 2f, Player.height);
					Player.Teleport(destination, RodTeleportStyle);
					if (Main.netMode == NetmodeID.MultiplayerClient) {
						NetMessage.SendData(MessageID.TeleportEntity, number: 0, number2: Player.whoAmI,
							number3: destination.X, number4: destination.Y, number5: RodTeleportStyle);
					}
					JadeGlaiveResearch.Infuse(Player);
					Player.AddBuff(ModContent.BuffType<FellLinkCooldown>(), CooldownTicks);
				}
				return;
			}
		}
	}

	public sealed class JadeGlaiveInfusion : CogpunkBuff
	{
		public override string Texture => $"Terraria/Images/Buff_{BuffID.WeaponImbueCursedFlames}";

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;
	}

	public sealed class FellLinkCooldown : CogpunkBuff
	{
		public override string Texture => "Cogpunk/Content/Research/Summons/JadeNovaCooldown";

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.persistentBuff[Type] = true;
			BuffID.Sets.NurseCannotRemoveDebuff[Type] = true;
		}
	}
}

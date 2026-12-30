using Cogpunk.Content.Jungle.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent.Bestiary;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Ruins.NPCs
{
	/// <summary>
	/// Armored Beetle (0.38.0, user, 2026-12-14: "make a variant of the rhino beetle with some armor plates called "armored beetle"
	/// that should spawn on the fundamental ruins. it should have 50% chance to reflect ranged projectiles (it only takes 50% of the
	/// damage from the reflected shot) and a bit more armor than the original").
	/// <para>The <see cref="RhinoBeetle"/> in every way (its AI, frames, RigData) under riveted steel plates
	/// (art/secrets/make_armored_beetle_art.py), with <see cref="ArmoredDefense"/> defense (the beetle's 45), more life and a harder ram. A ranged shot that
	/// vanilla's own reflection could turn (<see cref="CanReflect"/>: <c>Projectile.CanBeReflected</c>, the Selenian's list:
	/// arrows, bullets and other plain shots) glances off the plates <see cref="ReflectChance"/> of the time: the beetle takes <see
	/// cref="ReflectedDamageTaken"/> of the hit and the shot flies back at its shooter, hostile, at half its damage, as vanilla's
	/// reflection sends it (decompiled <c>NPC.ReflectProjectile</c>). The roll and the turn are the shooter's own client's, where
	/// vanilla works out the hit (<see cref="ModifyHitByProjectile"/> then <see cref="OnHitByProjectile"/>).</para>
	/// <para>Once the ruins are open, in the Fundamental Ruins only (one of the ruins' own enemies, <see cref="FundamentalRuinsSpawnRules"/>),
	/// at most <see cref="MaxAlive"/> at once; it hunts the Nagas while no player is near (<see cref="RhinoBeetle.HuntsNagas"/>), and
	/// they it (<see cref="Nagas.NagaFeud"/>).</para>
	/// </summary>
	public class ArmoredBeetle : RhinoBeetle
	{
		// 0.94.0 (user: "buff the enemies of the area ... to match the progression level"; anchors: NagaMage.Life): the Rhino Beetle's 800 life and 120 (192 as it charges), 55 defense, until then
		public const int ArmoredLife = 1350, ArmoredTouch = 144;   // Expert; 230 as it charges
		public const int ArmoredDefense = 60;                 // "a bit more armor than the original" (45)
		public const float ReflectChance = 0.5f;               // "50% chance to reflect ranged projectiles"
		public const float ReflectedDamageTaken = 0.5f;        // "it only takes 50% of the damage from the reflected shot"
		public const float RuinsSpawnWeight = 0.4f;            // my call: rarer than the Raider (1.0) and the Mage (0.6)
		public const int MaxAlive = 2;

		private static Asset<Texture2D> armoredFar, armoredNear, armoredGlow;
		private static readonly string[] ArmoredGores = { "ArmoredBeetle_GoreHorn", "ArmoredBeetle_GoreShell", "ArmoredBeetle_GoreLeg", "ArmoredBeetle_GorePlate" };
		private static readonly SoundStyle Glance = SoundID.Item150 with { Pitch = 0.2f, Volume = 0.8f, MaxInstances = 4 };   // vanilla's reflection sound

		private int reflecting = -1;                          // the shot turning this hit (the shooter's client, between the two hooks)

		// Its sheets share the Rhino Beetle's cells and frames: RhinoBeetleRigData (art/secrets/make_armored_beetle_art.py checks it).

		protected override int ExpertLife => ArmoredLife;
		protected override int ExpertContact => ArmoredTouch;
		protected override int ExpertDefense => ArmoredDefense;
		protected override int CoinValue => Item.buyPrice(silver: 15);
		protected override string[] Gores => ArmoredGores;
		protected override Asset<Texture2D> FarSheet => armoredFar;
		protected override Asset<Texture2D> NearSheet => armoredNear;
		protected override Asset<Texture2D> GlowSheet => armoredGlow;
		protected override IBestiaryInfoElement BestiaryBiome => ModContent.GetInstance<FundamentalRuinsBiome>().ModBiomeBestiaryInfoElement;

		protected override void LoadSheets() {
			armoredFar = DepthLayers.RequestOptional(Texture + "_Far");
			armoredNear = DepthLayers.RequestOptional(Texture + "_Near");
			armoredGlow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			armoredFar = armoredNear = armoredGlow = null;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			NPC.HitSound = SoundID.NPCHit4;                        // the plates ring
			SpawnModBiomes = new[] { ModContent.GetInstance<FundamentalRuinsBiome>().Type };
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) {
			if (!Main.hardMode || !FundamentalRuinsWards.Opened || spawnInfo.Water) {
				return 0f;
			}
			float weight = FundamentalRuinsSpawnRules.SpawnWeight(spawnInfo, RuinsSpawnWeight);
			return weight > 0f && NPC.CountNPCS(Type) < MaxAlive ? weight : 0f;
		}

		public override void SetBestiary(BestiaryDatabase database, BestiaryEntry bestiaryEntry) {
			bestiaryEntry.Info.AddRange(new IBestiaryInfoElement[] {
				ModContent.GetInstance<FundamentalRuinsBiome>().ModBiomeBestiaryInfoElement,
				new FlavorTextBestiaryInfoElement(this.GetLocalizationKey("Bestiary")),
			});
		}

		/// <summary>A shot it can turn: a player's ranged shot of a kind vanilla's own reflection turns (arrows, bullets and the like),
		/// still flying friendly.</summary>
		public static bool CanReflect(Projectile p) {
			return p.active && p.friendly && !p.hostile && p.damage > 0 && !p.npcProj && !p.trap && !p.minion && !p.sentry
				&& p.owner >= 0 && p.owner < Main.maxPlayers && p.DamageType.CountsAsClass(DamageClass.Ranged) && p.CanBeReflected();
		}

		/// <summary>The shooter's client: half the shots glance off; such a hit deals <see cref="ReflectedDamageTaken"/>.</summary>
		public override void ModifyHitByProjectile(Projectile projectile, ref NPC.HitModifiers modifiers) {
			reflecting = -1;
			if (!CanReflect(projectile) || Main.rand.NextFloat() >= ReflectChance) {
				return;
			}
			modifiers.FinalDamage *= ReflectedDamageTaken;
			reflecting = projectile.whoAmI;
		}

		/// <summary>The shooter's client, after the hit: the shot turns back hostile at its shooter. Vanilla takes a pierce off right
		/// after this hook (decompiled <c>Projectile.Damage</c>), so one is given back first: the turned shot flies on.</summary>
		public override void OnHitByProjectile(Projectile projectile, NPC.HitInfo hit, int damageDone) {
			if (reflecting != projectile.whoAmI) {
				return;
			}
			reflecting = -1;
			if (!projectile.active || projectile.owner < 0 || projectile.owner >= Main.maxPlayers) {
				return;
			}
			Player shooter = Main.player[projectile.owner];
			if (projectile.penetrate > 0) {
				projectile.penetrate++;
			}
			projectile.reflected = true;
			projectile.hostile = true;
			projectile.friendly = false;
			Vector2 back = (shooter.Center - projectile.Center).SafeNormalize(-projectile.velocity.SafeNormalize(Vector2.UnitX));
			float speed = projectile.oldVelocity.Length();
			if (!float.IsFinite(speed) || speed < 2f) {
				speed = 8f;
			}
			Vector2 scatter = Main.rand.NextVector2Unit() * 0.05f;           // vanilla's turn: back at the shooter, a little scattered
			projectile.velocity = (back + scatter).SafeNormalize(back) * speed;
			projectile.damage = System.Math.Max(1, projectile.damage / 2);
			projectile.netUpdate = true;
			if (!Main.dedServ) {
				SoundEngine.PlaySound(Glance, projectile.Center);
				for (int i = 0; i < 6 && CogpunkClientConfig.RollEffect(); i++) {
					if (SafeSpawn.TryNewDust(projectile.Center - new Vector2(4f), 8, 8, i % 2 == 0 ? DustID.Iron : DustID.GoldFlame, out Dust d)) {
						d.velocity = back.RotatedByRandom(0.9f) * Main.rand.NextFloat(1.5f, 3.5f);
						d.noGravity = i % 2 == 1;
						d.scale = 0.9f;
					}
				}
			}
		}
	}
}

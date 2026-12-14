using System;
using Cogpunk.Core.Safety;
using Mono.Cecil.Cil;
using MonoMod.Cil;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife
{
	internal sealed class LavaSlimeLava : ModSystem
	{
		public override void Load() {
			try {
				IL_NPC.VanillaHitEffect += SkipLavaSpill;
			}
			catch (Exception e) {
				SafeLog.Error("Hooks.LavaSlimeLava", e);
			}
		}

		private static void SkipLavaSpill(ILContext il) {
			var cursor = new ILCursor(il);
			if (!cursor.TryGotoNext(MoveType.Before,
				i => i.MatchCall<Main>("get_expertMode"),
				i => i.MatchBrfalse(out _),
				i => i.MatchLdarg(0),
				i => i.MatchLdfld<NPC>(nameof(NPC.type)),
				i => i.MatchLdcI4(NPCID.LavaSlime),
				i => i.MatchBneUn(out _),
				i => i.MatchLdsfld<Main>(nameof(Main.netMode)),
				i => i.MatchLdcI4(NetmodeID.MultiplayerClient),
				i => i.MatchBeq(out _),
				i => i.MatchLdsfld<Main>(nameof(Main.remixWorld)),
				i => i.MatchBrtrue(out _))) {
				SafeLog.Warn("Hooks.LavaSlimeLava.Pattern", "Could not find the vanilla Lava Slime spill check.");
				return;
			}

			// Force only this check to fail, before vanilla writes liquid or reframes any tiles.
			cursor.Index++;
			cursor.Emit(OpCodes.Ldc_I4_0);
			cursor.Emit(OpCodes.And);
		}
	}
}

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A weapon whose base crit the user set by hand, an exception to the crit-by-rarity rule (D3 rule 9, <see cref="RarityCrit"/>):
	/// the Cogspring Crossbow's 8% at Orange (0.41.0, user, 2026-12-15: "8% base crit"). <see cref="BaseCrit"/> is the whole base
	/// chance in percent, the player's Generic 4% included; <see cref="RarityCrit"/> still sets <c>Item.crit</c> from it, so no
	/// weapon sets <c>Item.crit</c> itself.
	/// </summary>
	public interface IFixedBaseCrit
	{
		int BaseCrit { get; }
	}
}

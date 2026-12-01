namespace Cogpunk.Content.Bosses.Jadey.Weapons
{
	/// <summary>The Jade Cursed Glaives' rig: the slash sheet's cells (2x px; the origin is the wielder's centre),
	/// the shoulder the arm turns on, the hub and the long blade's tip at each of the swing's samples (2x px from the
	/// wielder's centre, facing right; kind 0 first, then kind 1), which frames pass in front of the body, and the
	/// thrown glaive's spin cells.</summary>
	public static class JadeGlaiveRigData
	{
		public const int CellWidth = 168, CellHeight = 168, OriginX = 78, OriginY = 92, Gap = 2;
		public const int FramesPerSlash = 8, SamplesPerSlash = 16, SpinCell = 148, SpinFrames = 16, SpinRows = 8;
		public const int ShoulderX = 2, ShoulderY = -8;
		public static readonly short[] HubX = { 0, 0, 1, 3, 5, 7, 9, 10, 12, 12, 12, 12, 11, 11, 10, 10, 0, 0, 1, 3, 5, 7, 9, 10, 12, 12, 12, 12, 11, 11, 10, 10 };
		public static readonly short[] HubY = { -11, -13, -14, -14, -14, -13, -11, -10, -8, -6, -4, -3, -2, -2, -2, -2, -5, -3, -2, -2, -2, -3, -5, -6, -8, -10, -12, -13, -14, -14, -14, -14 };
		public static readonly short[] TipX = { -70, -70, -59, -38, -9, 21, 49, 72, 88, 95, 94, 85, 71, 63, 55, 55, -70, -70, -59, -38, -9, 21, 49, 72, 88, 95, 94, 85, 71, 63, 55, 55 };
		public static readonly short[] TipY = { -45, -71, -90, -98, -94, -79, -57, -31, -3, 24, 45, 60, 68, 69, 70, 70, 29, 55, 74, 82, 78, 63, 41, 15, -13, -40, -61, -76, -84, -85, -86, -86 };
		public static readonly byte[] Near = { 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0 };
	}
}

using Microsoft.Xna.Framework.Graphics;

namespace Cogpunk.Content.Artifacts
{
	/// <summary>
	/// An artifact whose look can change (0.36.0: the Jade Cursed Glaives' research transforms them into the Jade Demon Glaive
	/// or the Fellflame Glaive). <see cref="ArtifactGlobalItem"/> draws it on the ground from <see cref="LookTexture"/> instead
	/// of its item texture when that isn't null. Clients only (drawing).
	/// </summary>
	public interface IArtifactLook
	{
		/// <summary>The texture to draw it with right now, or null for its own item texture.</summary>
		Texture2D LookTexture();
	}
}

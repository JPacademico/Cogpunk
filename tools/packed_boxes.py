"""Where a packed layer's pixels lie (the tables of DepthLayers): a frame is one box (`BodyFrames`) or, since 0.77.0, a few tight ones (`BodyAt`, `BodyParts`)."""


def has(arrays, layer, prefix=""):
    return prefix + layer + "Frames" in arrays or prefix + layer + "Parts" in arrays


def boxes(arrays, layer, frame, prefix=""):
    """The boxes of one frame: (page, x, y, width, height, origin x, origin y), those with nothing in them left out."""
    table = arrays.get(prefix + layer + "Frames")
    if table is not None:
        rows = [frame]
    else:
        table, at = arrays.get(prefix + layer + "Parts"), arrays.get(prefix + layer + "At")
        if table is None or at is None or frame + 1 >= len(at):
            return []
        rows = range(at[frame], at[frame + 1])
    return [tuple(table[k * 7:k * 7 + 7]) for k in rows if table[k * 7 + 3] > 0 and table[k * 7 + 4] > 0]


def count(arrays, layer, prefix=""):
    """How many frames the layer has."""
    if prefix + layer + "Frames" in arrays:
        return len(arrays[prefix + layer + "Frames"]) // 7
    return len(arrays[prefix + layer + "At"]) - 1 if prefix + layer + "At" in arrays else 0

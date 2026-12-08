"""User-authored Jadey redesign rig and complementary animation pose library (2026-12-07).

Preserves the user's exact 1x pixel-art sprites for Jadey's base body (53 x 96), breathing squash pose (53 x 94),
and three modular arm poses (resting lap dip, horizontal unclasped lap lift, and outstretched horizontal casting arm),
together with pixel-matched complementary arm poses, facial expressions, tassel sway, and glow masks for all of
Jadey's boss animations (Idle, Whip, Zone, Channel, Laser, Intro, Death/Statue, and Coin Flick).

Coordinate space:
  - Body grid: 53 x 96 art px (x = 0..52, symmetry axis x = 26; y = 0..95, tassel bottom y = 95).
  - Rig space (1x art px, exported 2x): origin (0, 0) at body pixel (26, 95), so rig (rx, ry) = (bx - 26, by - 95).
"""
import math

PAL = {
    "K": (22, 24, 24),       # Charcoal 0 (cloth / hair / brocade outline)
    "d": (42, 44, 44),       # Charcoal 1 (dark sleeve / trouser shade)
    "c": (59, 62, 62),       # Charcoal 2 (main charcoal qipao, fur & patches)
    "m": (66, 68, 69),       # Charcoal 3 (mid charcoal hair / fold)
    "h": (72, 74, 74),       # Charcoal 4 (lit hair highlight)
    "o": (39, 29, 20),       # JadeyGold 0 (warm dark-brown outline around white panda fur)
    "s": (196, 180, 150),    # Ivory 3 (warm cream shadow on cheek, chin, neck & cuff base)
    "w": (250, 246, 230),    # Ivory 5 (clean ivory-white panda fur)
    "W": (255, 255, 255),    # Steam 3 (eye sclera & bright glint)
    "j": (7, 48, 37),        # JadeyJade 0 (deepest jade pupil & bun bead shade)
    "J": (18, 70, 58),       # Ghost 1 (dark jade woven brocade stripe)
    "g": (61, 162, 122),     # JadeyJade 2 (jade eye iris & bun bead)
    "a": (93, 201, 140),     # JadeyJade 3 (mid jade gem & brocade)
    "A": (123, 217, 167),    # JadeyJade 4 (bright mint-jade dragon brocade & gem)
    "L": (196, 250, 214),    # Ghost 5 (luminous pale jade highlight)
    "1": (137, 113, 55),     # JadeyGold 1 (darkest antique gold)
    "2": (164, 133, 52),     # JadeyGold 2 (shaded antique gold)
    "3": (191, 154, 64),     # JadeyGold 3 (mid antique gold)
    "4": (223, 185, 78),     # Brass 4 (bright gold brocade, tiara, sparkles & cushion trim)
    "5": (230, 213, 150),    # JadeyGold 5 (pale gold sheen)
    "6": (246, 231, 161),    # Brass 5 (brightest gold highlight)
    "r": (104, 28, 27),      # Carmine 0 (deep carmine cushion outline)
    "p": (158, 55, 56),      # Carmine 1 (shaded carmine cushion)
    "q": (185, 68, 69),      # Carmine 2 (mid carmine cushion)
    "R": (232, 86, 86),      # Carmine 3 (vivid coral-carmine cushion top, woven brocade, buttons & blush)
    "P": (234, 139, 139),    # Carmine 4 (soft pink cheek blush highlight)
}

AXIS_X = 26
ORIGIN_BODY_Y = 96
HEAD_SPLIT_Y = 44            # rows 0..44 = head + chin outline; rows 45..95 = torso, sash, legs, feet, cushion, tassels

# Exact 1:1 armless base body from the user's sprite (53 x 96 art px)
BODY_ARMLESS = (
    ".........................KKK.........................",
    ".......................KKhhhKK.......................",
    "......................KhhhhhhhK......................",
    "....................ALJhhhhhhhmK.....................",
    "....................JJjLhhhhhhmK.....................",
    "....................KmmjjAaJhhmcK....................",
    "....................KhhmmjJjLhmcK....................",
    "...........KKK......KhhhhmmmjJAgj......KKK...........",
    "..........KhhhK......KhhhhhhmcJjj.....KhhhK..........",
    ".........KhhhhmK.....KmmmmmmccdK.....KmhhhhK.........",
    "........KhhmmmccK...KKKcccccddKKK...KccmmhhmK........",
    "........KmmccccdKKKKmccKKdddKKccmKKKKddccmmcK........",
    "........KcccddKKKmmhmmmccKKKccmmmhmmKKKddccdK........",
    ".........KddKKmmmhhmhhhmmcccmmhhmhhmhmmKKddK.........",
    "..........KKmhhhmhhmhhmccmmmhmmhhmhhmhhcmKK..........",
    "..........KmhhhmhhmhhhcmhhhhhhcmhcmhcmhhcmK..........",
    "..........KmmhhmhhmhhhcmhhhhhhcmhhcmhcmhccK..........",
    "..........Khhhhh665444444444444444433hhhhhK..........",
    ".........Ko66533333333324aAa41122222222221oK.........",
    ".........o633sssssssssss4Aag4sssssssssss111oo........",
    ".........ossswwwwwwwwwwss4s4sswwwwwwwwwwsssoo........",
    ".........owwwwwwwwwwwwwwwswswwwwwwwwwwwwwwsoo........",
    "........owwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwsoo.......",
    ".......owwwwwwwKwKwKwwwwwwwwwwwwwKwKwKwwwwwwsoo......",
    ".......owwwwwwwcccccwwwwwwwwwwwwwcccccsswwwwsoo......",
    ".......owwwwwwccccccccwwwwwwwwwccccccccsswwwsoo......",
    ".......owwwwwcccKKKKKccwwwwwwwccKKKKKcccsswwsoo......",
    ".......owwwwcccKKKKKKKccwwwwwccKKKKKKKcccswssoo......",
    ".......owwwwcccWWWWWWWccwwwwwccWWWWWWWcccswssoo......",
    ".......owwwwcccWWWggWWccwwwwwccWWggWWWcccssssoo......",
    ".......owwwwcccWWgjjgWccwwwwwccWgjjgWWcccssssoo......",
    ".......owwwwcccWWgjjgWccsssssccWgjjgWWcccssssoo......",
    "........owwwwccccccccccswwwwwsccccccccccssssoo.......",
    "........owwwwwccccccccswwwwwwwsccccccccsssssoo.......",
    "........owwwwwwwwwwwwwwwwwwwwwwwwwwwssssssssoo.......",
    ".........owwRPRwwwwwwwwwcKKKcwwwwwwwwsRPRssoo........",
    ".........owwwRPRwwwwwwwwcccccwwwwwwwwRPRsssoo........",
    "..........owwwwwwwwwwwwwwwcwwwwwwwwwwsssssoo.........",
    "...........owwwwwwwwwwwwwwcwwwwwwwwssssssoo..........",
    "............owwwwwwwwwwcccwcccwwwwssssssoo...........",
    ".............oowwwwwwwwwwwwwwwwwssssssooo............",
    "...............owwwwwwwwwwwwwssssssssooo.............",
    "................oooowwwwwwwssssssooooo...............",
    "..................ooooooooooooooooooo................",
    "....................ooooooooooooo....................",
    "................KKKKcccsssssssccccKKK................",
    "...............KccccccccwwwwwccARA4ccK...............",
    "...............KccccccccccwccccRAA4ccK...............",
    "...............KccccccmRddcccccRAA4ccK...............",
    "...............KcccmRdddmccccccAAR4ccK...............",
    "...............KmRdddmcccccccccARA4ccK...............",
    "...............Kddmcccccccccc4cARA4ccK...............",
    "...............Kcccccccccc4c4ccAAA4ccK...............",
    "...............Kcccccccc4ccccccAAR4ccK...............",
    "...............Kcccccccccccc4444RA4ccK...............",
    "................Kccccccccc4cccA4RA4cK................",
    "................Kccccccccc4c4AA4AA4cK................",
    "................Kccccccc4cc4AA4AA4ccK................",
    "................Kccccccccccc44AA4cccK................",
    "................Kccccccccc4c4AR4ccccK................",
    ".................KccccccccccARA4cccK.................",
    ".................KccccccccccARA4ccdK.................",
    ".................KdddcccccccAAA4cddK.................",
    ".................KddddccccccARA4dddK.................",
    ".................KddddddddddRAA4dddK.................",
    ".................KddddddddddRAA4dddK.................",
    ".................KKdddddddddAAA4ddKK.................",
    ".................KKKKKKKKKKKKKKKKKKK.................",
    "................KJJJJJRRRRJJJJJR444RK................",
    "................KRRRJJJJJRRRRRJJRRRJK................",
    "................K44RRRRRJJJJJRRRJJJJK................",
    "...............K4444444RRRJJJJJRRRRRJK...............",
    "...............K444RRR444RRRRJJJJJJRRK...............",
    "..............KKKKKKKKKKKKKKKKKKKKKKKKK..............",
    "...........KKKKKcccccccccccccccccccccKKKKK...........",
    "..........KKKKKKddcccccccccccccccccddKKKKKK..........",
    ".........KKccccKKKdddcccccccccccdddKKKccccKK.........",
    ".........KccccccccKKKddddcccddddKKKccccccccK.........",
    ".........KcccccccccccKKKKdddKKKKcccccccccccK.........",
    ".........KcccccccccccccccKKKKKKKoocccccccccK.........",
    ".........KKcccccccccccccccdRJ4JKwwooocccccKK.........",
    "..........KKKccccccccccccdJRJ4RKwwwwwoooKKK..........",
    "...........KoKKKKKdddcccdJJR4RJKwwwwwwwwoK...........",
    "...........KowKwwwKKKdddJ4RJRJ4KwwwwwwKwoK...........",
    ".......rrrrKoKwwwwwwwKKJ4R4JRJ4KwwwwwwwKoKrrrr.......",
    "....rrrppppKowwwwwwooKJKKK4JR4JKoowwwwwwoKpppprrr....",
    "...rpppqqqqpowKwwwoppKJ4JRKRJ4JKppowwwKwopqqqqpppr...",
    "...rRRRRRRqpoKwwwopqqRKKKKRKKKKRqqpowwwKopqRRRRRRr...",
    "..4rRRRRRRRqpoooopqRRRRRRRRRRRRRRRqpoooopqRRRRRRRr4..",
    ".14446565RRRqppppqRRRRRRRRRRRRRRRRRqppppqRRR65654441.",
    ".44r112446564444456544444444445654444444465644211r44.",
    ".14.rrr123332123333212333333212333333212333321rrr.41.",
    "144....rrrrrrRRRRRRRRRRRRRRRRRRRRRRRRRRRrrrrrr....441",
    "144..........rrrrrrrrrrrrrrrrrrrrrrrrrrr..........441",
    "144...............................................441",
    ".14...............................................41.",
)

# Exact 1:1 resting bent arm from the user's sprite (24 x 26)
ARM_DIP_ROWS = (
    "......KKK...............",
    ".....KcccK..............",
    "....KccccK..............",
    "...KcccccK..............",
    "..KccccccK..............",
    "..KcccccdK..............",
    ".KccccccK...............",
    ".KcccccdK...............",
    ".KcccccdK...............",
    "KcccccdK................",
    "KcccccdK................",
    "KcccccdK................",
    "KccccdK.................",
    "KccccdK.................",
    "KccccdKK................",
    "Kccdd4RRK...............",
    "Kdd44RJJ4K..............",
    "KJJRRJJRRKo.............",
    "KRRJJJR4Kssoo...........",
    "KJJJJRKKswwwwo..........",
    "KJRRRKsswwwwwwooooooo...",
    "KR4KKswwwwwwwwwwwwwwwo..",
    "KKKJJooooooooowwwwowowo.",
    "K4JJ4RRK......ooowwowowo",
    ".K44RKK..........owwowoo",
    "..KKK.............ooooo.",
)

# User's horizontal-forearm lap lift sprite (24 x 26) with smooth rounded outer shoulder bevel matching ARM_DIP_ROWS
ARM_LAP_ROWS = (
    ".....KKK................",
    "....KcccK...............",
    "...KccccK...............",
    "..KcccccK...............",
    ".KccccccK...............",
    ".KccccccK...............",
    "KcccccccK...............",
    "KcccccccK...............",
    "KcccccccK...............",
    "KcccccccK...............",
    "KcccccccK...............",
    "KcccccccK...............",
    "KccccccK................",
    "KccccdK.................",
    "KcccddKK................",
    "Kcddd4RRK...............",
    "Kdd44RJJ4K..............",
    "KJJRRJJRRKo.......ooooo.",
    "KRRJJJR4Kssoo....owwowoo",
    "KJJJJRKKswwwwoooowwowowo",
    "KJRRRKsswwwwwwwwwwowowo.",
    "KR4KKswwwwwwwwwwwwwwwo..",
    "KKKJJoooooooooooooooo...",
    "K4JJ4RRK................",
    ".K44RKK.................",
    "..KKK...................",
)

# Exact 1:1 outstretched horizontal casting arm from the user's sprite (41 x 13, mirrored for left shoulder)
ARM_EXT_ROWS = (
    "..oooo...................................",
    "ooowowo......................KKKKKKKK....",
    "owowowo...........KKKKKKKKKKKccccccccK...",
    ".owowowo......ooooKRJJRJdccdccccccccccK..",
    ".owowowo....oowwwsK4RJRJddcccccccccccccK.",
    ".owwwwwooooowwwwwsKJRJJR4dccccccccccccccK",
    "..owwoowwwwwwwwwwsKJRJJR4ddcccccccccccccK",
    "..owwwwowwwwwwwwssKR4RJJR4dcccccccccccccK",
    "...oooooooooooooooKR4JRJJRKKKKKKKKKKKKKK.",
    "..................K4RJ4RJK...............",
    "...................KRJJRK................",
    "...................K4RJK.................",
    "....................KKK..................",
)

# Follow-through hold 1 px lower after rope-dart throw
ARM_EXT_HOLD_ROWS = (
    "..oooo...................................",
    ".owowooo.....................KKKKKKKK....",
    ".owowowo...........KKKKKKKKKKccccccccK...",
    "..owwwwo......ooooKJRJJJRKdcccccccccccK..",
    "..owwwwwo...oowwwsK4RJRJ4KddcccccccccccK.",
    "...owwwwwoooowwwwwKJRJJJR4KcccccccccccccK",
    "...owwwwwwwwwwwwwwKJRJJJR4KdccccccccccccK",
    "...owwwwowwwwwwwssKR4RJJR4KccccccccccccK.",
    "....ooooooooooooooKR4JRJJRKKKKKKKKKKKKK..",
    "..................K4RJR4RJK..............",
    "...................KRJJ4RK...............",
    "....................K4RJK................",
    ".....................KKK.................",
)

# Foreshortened intermediary sweeping forearm past hip between inward lap and outward extension
ARM_TURN_FRONT_ROWS = (
    "..............KKKK.",
    ".............KccccK",
    "............KcccccK",
    "...........KccccccK",
    "..........KccccccdK",
    ".........KcccccccdK",
    "........KccccccccK.",
    "........KcccccccdK.",
    ".......KccccccccK..",
    ".......KccccccdK...",
    "......KccccccdKK...",
    ".....KKddddd4RRK...",
    "....KJJRR44JJRRK...",
    "...oKRR44JJRRJJ4K..",
    "..owK44JJRRJJ44RK..",
    ".owwoKKRRJJ44RRK...",
    "owwwoowsK44RRJJK...",
    "owowowwwsKKKKKK....",
    "owowowwwso.........",
    ".oowwwwoo..........",
    "..oooooo...........",
)

# Far-arm coin-cocking intermediary (wrist cocked with glinting golden-jade coin poised above thumb)
ARM_FLICK_COCK_ROWS = (
    "................KKKK.",
    "...............KccccK",
    "..............KcccccK",
    ".............KccccccK",
    "............KccccccdK",
    "...........KcccccccdK",
    "..........KccccccccK.",
    "..........KcccccccdK.",
    "..46.....KccccccccK..",
    ".4AL4....KccccccdK...",
    "..44....KccccccdKK...",
    "..oooo.KKddddd4RRK...",
    ".owwwooKJJRR44JJRRK..",
    "owowowwKRR44JJRRJ4K..",
    "owowowwsK4JJRRJJ4RK..",
    ".oowwwwssKRRJJ44RK...",
    "..ooooooooK44RRJJK...",
    "...........KKKKKK....",
)

# Halfway outward extension (~130 deg elbow bend)
ARM_HALF_OUT_ROWS = (
    ".........................KKKK..",
    "..oooo..................KccccK.",
    ".owowoo................KccccccK",
    "owowowo...............KcccccccK",
    "owowowo.........KKKKKKccccccccK",
    ".owwwwo.....oooKJR44RJKccccccdK",
    ".owwwwwoooowwwsK4JJRR4KccccccK.",
    "..owwwwwwwwwwwsKRJ44RJKdcccccK.",
    "...owwwwwwwwwssKJRJJ4RKddcccK..",
    "....oooooooooooK4R44JRKKKKKK...",
    "...............KRJJRR4K........",
    "................K4RRJK.........",
    ".................K4RK..........",
    "..................KK...........",
)

# ~22 deg upward-outward sweep (and Flick3 coin-release snap!)
ARM_DIAG_LOW_ROWS = (
    "..oooo................................",
    ".owowoo...............................",
    "owowowo...............................",
    "owowwwo...............................",
    ".owwwwwo..............................",
    "..owwwwwooo...........................",
    "...owwwwwwwwooo....KKKKK..............",
    "....oowwwwwwwwwsooKJR4RJK.............",
    "......oowwwwwwwwssK4JJR4KKK...........",
    "........ooooooooooKR44JJRKdKKK........",
    "..................KJRJJ44KccccKKK.....",
    "..................K4RRJJRKcccccccKKKK.",
    "..................KRJJ44RKcccccccccccK",
    "...................K4RRJ4KcccccccccccK",
    "....................KJR4RKdccccccccccK",
    ".....................KKKK.KKcccccccccK",
    "............................KKKccccccK",
    "...............................KKKcccK",
    "..................................KKKK",
)

# ~48 deg upward-outward rise (curving outside round cheeks, flush into shoulder at y=45..52)
ARM_DIAG_HIGH_ROWS = (
    "..ooooo..........................",
    ".owowowo.........................",
    "owowowwo.........................",
    "owowwwwo.........................",
    ".owwwwwwo........................",
    "..owwwwwwo.......................",
    "...owwwwwwo......................",
    "....owwwwwwoo....................",
    ".....owwwwwwwso..KKKKK...........",
    "......oowwwwwwssKJR4RJK..........",
    "........ooooooooK4JJR44K.........",
    "................KR44JJRKK........",
    "................KJRJJ44KcKK......",
    "................K4RRJJRKcccKK....",
    ".................KRJJ44KcccccK...",
    "..................K4RRJKccccccK..",
    "...................KKKKKcccccccK.",
    ".......................KccccccccK",
    "........................KcccccccK",
    "........................Kcccccccc",
    ".........................Kccccccc",
    ".........................Kccccccc",
    "..........................Kcccccc",
    "..........................Kcccccc",
    "...........................Kccccc",
    "...........................Kccccc",
    "............................Kcccc",
    "............................Kdddc",
    ".............................KKKK",
)

# ~72 deg overhead raise A (Whip spin A & Zone ritual hold A)
ARM_HIGH_A_ROWS = (
    "..ooooo................",
    ".owowowo...............",
    "owowowwo...............",
    "owowwwwo...............",
    ".owwwwwo...............",
    "..owwwwo...............",
    "..owwwwo...............",
    "...owwwwo..............",
    "...owwwwo..............",
    "...owwwwwo.............",
    "....owwwwso............",
    "....owwwwso............",
    "...KKsssssKK...........",
    "..K4RKKKKKR4K..........",
    ".KJR44JJRR4JJK.........",
    ".KRJJRR44JJRRK.........",
    "K44RRJJ44RRJJ4K........",
    "KJR44RRJJ44RRK.........",
    ".KKK4JJRR44KK..........",
    "....KKKKKKKK...........",
    "....KcccccccK..........",
    "....KcccccccK..........",
    ".....KcccccccK.........",
    ".....KcccccccK.........",
    ".....KcccccccK.........",
    "......KcccccccK........",
    "......KcccccccK........",
    ".......KcccccccK.......",
    ".......KcccccccK.......",
    "........KcccccccK......",
    ".........KcccccccK.....",
    "..........KcccccccKK...",
    "...........KccccccccKK.",
    "............KcccccccccK",
    ".............KccccccccK",
    "..............KcccccccK",
    "...............KccccccK",
    "................KcccccK",
    ".................KddddK",
    "..................KKKKK",
)

# ~78 deg overhead raise B (2 px higher + 1 px wrist orbit & cuff shift)
ARM_HIGH_B_ROWS = (
    "..ooooo.................",
    ".owowowo................",
    "owowowwo................",
    "owowwwwo................",
    ".owwwwwo................",
    "..owwwwo................",
    "..owwwwo................",
    "...owwwwo...............",
    "...owwwwo...............",
    "...owwwwwo..............",
    "....owwwwso.............",
    "....owwwwso.............",
    "...KKsssssKK............",
    "..KR4KKKKK4RK...........",
    ".K4JJR44RRJJ4K..........",
    ".KJRRJJ44RRJJK..........",
    "KR44JJRR44JJR4K.........",
    "K4JJRR44JJRR4K..........",
    ".KKKR44JJRRKK...........",
    "....KKKKKKKK............",
    ".....KcccccccK..........",
    ".....KcccccccK..........",
    ".....KcccccccK..........",
    "......KcccccccK.........",
    "......KcccccccK.........",
    ".......KcccccccK........",
    ".......KcccccccK........",
    "........KcccccccK.......",
    "........KcccccccK.......",
    ".........KcccccccK......",
    ".........KcccccccK......",
    "..........KcccccccK.....",
    "...........KcccccccKK...",
    "............KccccccccKK.",
    ".............KcccccccccK",
    "..............KccccccccK",
    "...............KcccccccK",
    "................KccccccK",
    ".................KcccccK",
    "..................KddddK",
    "...................KKKKK",
)

# Zone ground-slam strike (cuff flared up from downward snap, angled-downward panda palm beside knee)
ARM_SLAM_ROWS = (
    ".............KKKK.",
    "............KccccK",
    "...........KcccccK",
    "..........KccccccK",
    ".........KccccccdK",
    "........KcccccccdK",
    ".......KccccccccK.",
    "......KccccccccdK.",
    ".....KccccccccdK..",
    "....KccccccccdK...",
    "...KKddddcccKK....",
    "..K4RJJ44RRJJK....",
    ".KJR44RRJJ44RRK...",
    ".KRJJRR44JJRR44K..",
    "..KK44JJRR44JJKK..",
    "....KKKssssKKKK...",
    ".....oowwwwo......",
    "....owwwwwwo......",
    "....owwwwwwo......",
    "...owwwwwwwo......",
    "..owwwwwwwwo......",
    ".owwwwwwwwwo......",
    ".owowowwwwo.......",
    "owowowowwo........",
    "owowowowo.........",
    ".ooooooo..........",
)

# Laser intermediary: raising two-finger mudra hand past upper chest
ARM_CHEST_FOCUS_ROWS = (
    "............ooo...",
    "...........owwo...",
    "..........owowo...",
    "..........owwwo...",
    ".........owwwwo...",
    "........owwwwwo...",
    ".......owwwwwso...",
    "..KKKK.osssssoo...",
    ".K4RJJKKsssKK.....",
    "KJR44RRJKKKccccK..",
    "KRJJRR44JKccccccK.",
    "K44JJRR44KcccccccK",
    ".KKR44JJRKcccccccK",
    "...KKKKKKccccccccK",
    "....KcccccccccccK.",
    ".....KcccccccccK..",
    "......KKKKKKKKK...",
)

# Laser focus & shot: two-finger jademancer mudra beside golden tiara (cheek, blush & eye stay 100% clear)
ARM_BROW_FOCUS_ROWS = (
    "..........ooo......",
    ".........owwwo.....",
    ".........owowo.....",
    ".........owowo.....",
    "........owwwwo.....",
    "........owwwwo.....",
    ".......owwwwwo.....",
    ".......owwwwwo.....",
    "......owwwwwwo.....",
    "......owwwwwwo.....",
    ".....owwwwwwwo.....",
    ".....owwwwwsso.....",
    "....KKssssssKK.....",
    "...K4RKKKKKKR4K....",
    "..KJR44JJRR44JJK...",
    ".KRJJRR44JJRR44K...",
    ".K44RRJJ44RRJJ4K...",
    "..KK44JJRR44JJKK...",
    "....KKKKKKKKKK.....",
    "....KccccccccK.....",
    "....KcccccccccK....",
    ".....KcccccccccK...",
    ".....KccccccccccK..",
    "......KccccccccccK.",
    ".......KccccccccccK",
    "........KcccccccccK",
    ".........KccccccccK",
    "..........KcccccccK",
    "...........KccccccK",
    "............KcccccK",
    ".............KddddK",
    "..............KKKKK",
)

# Arm pose table: (anchor_x, anchor_y, paw_dx, paw_dy, clip_mode, rows)
ARM_POSES = {
    "dip":         (7,   45, 17, 22, "front", ARM_DIP_ROWS),
    "lap":         (8,   45, 17, 19, "front", ARM_LAP_ROWS),
    "turn_front":  (-1,  45, 3,  17, "out",   ARM_TURN_FRONT_ROWS),
    "flick_cock":  (-3,  45, 3,  12, "out",   ARM_FLICK_COCK_ROWS),
    "half_out":    (-13, 45, 3,  5,  "out",   ARM_HALF_OUT_ROWS),
    "ext":         (-22, 44, 3,  4,  "out",   ARM_EXT_ROWS),
    "ext_hold":    (-22, 45, 3,  4,  "out",   ARM_EXT_HOLD_ROWS),
    "diag_low":    (-20, 34, 3,  4,  "out",   ARM_DIAG_LOW_ROWS),
    "diag_high":   (-15, 22, 3,  4,  "out",   ARM_DIAG_HIGH_ROWS),
    "high_a":      (-6,  10, 4,  4,  "out",   ARM_HIGH_A_ROWS),
    "high_b":      (-7,  8,  4,  4,  "out",   ARM_HIGH_B_ROWS),
    "slam":        (-1,  45, 4,  25, "out",   ARM_SLAM_ROWS),
    "chest_focus": (1,   38, 13, 3,  "mudra", ARM_CHEST_FOCUS_ROWS),
    "brow_focus":  (-3,  19, 10, 2,  "mudra", ARM_BROW_FOCUS_ROWS),
    "brow_fire":   (-4,  19, 10, 2,  "mudra", ARM_BROW_FOCUS_ROWS),
}

# Crisp 21 x 24 art-px (42 x 48 game-px) boss minimap & healthbar head icon matching the new design!
BOSS_HEAD_ICON_ROWS = (
    ".........KKK.........",
    ".......ALhhhKK.......",
    ".......KJjAaJhcK.....",
    "..KKK..KhhhmjJAj.KKK.",
    ".KhhhK..KmmmmcK.KhhhK",
    ".KmmcdKKKccccKKKdcmcK",
    "..KddKmmhhhhhhmmKddK.",
    "...KmhhhhhhhhhhhhcK..",
    "...Kh65444aAa4433hK..",
    "..Ko63ssssAaasss11oK.",
    "..oswwwwwwwwwwwwwwso.",
    ".owwwKwKwKwwwKwKwKwso",
    ".owwwcccccwwwcccccwso",
    ".owwcKKKKKcwcKKKKKcso",
    ".owwcWWggWcwcWggWWcso",
    ".owwcWgjjgcwcWgjjgcso",
    ".owwwcccccwwwcccccwso",
    "..owwwwwwwwwwwwwwwso.",
    "..owRPRwwwcKcwwwRPRo.",
    "...owwwwwwwcwwwwwwso.",
    "....owwwwccwccwwwso..",
    ".....oowwwwwwwwsoo...",
    ".......ooooooooo.....",
    ".....................",
)


def _build_masks():
    head = {}
    lower = {}
    for y, row in enumerate(BODY_ARMLESS):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            c = PAL[ch]
            if y <= HEAD_SPLIT_Y:
                head[(x, y)] = c
            else:
                lower[(x, y)] = c
    torso_inner = {(x, y) for (x, y) in lower if 45 <= y <= 66 and 16 <= x <= 36}
    return head, lower, torso_inner


HEAD_PX, LOWER_PX, TORSO_INNER = _build_masks()


def _apply_face(head_px, glow_px, head_dy, eyes, gaze, mouth, gem):
    """Stamps facial expressions (eyes, gaze direction, mouth, brow gem & bun bead glow) in body coordinates."""
    def put(bx, by, ch, gl=False):
        q = (bx, by + head_dy)
        col = PAL[ch]
        head_px[q] = col
        if gl:
            glow_px[q] = col

    # 1. Eyes (left patch window x=15..21, right patch window x=31..37, base y=26..31; eyelashes at base y=23)
    lash_xs = ((15, 17, 19), (33, 35, 37))
    win_xs = ((15, 21), (31, 37))
    if eyes == 0:
        # Serene closed eyelids: 3D upper-lid highlight arch ('h'/'m') above a curved 'K' lash crease inside the panda patch!
        for xs in lash_xs:
            for lx in xs:
                put(lx, 23, "w")
        for x0, x1 in win_xs:
            for yy in range(26, 32):
                for xx in range(x0, x1 + 1):
                    put(xx, yy, "c")
            # Soft upper eyelid contour (1-2 steps lighter than patch 'c') so closed lids have clear 3D form & carry into jade statue
            put(x0 + 1, 28, "m")
            for xx in range(x0 + 2, x1 - 1):
                put(xx, 28, "h")
            put(x1 - 1, 28, "m")
            for xx in range(x0 + 1, x1):
                put(xx, 29, "m")
            # Curved closed lash line + delicate downward lashes
            put(x0, 29, "K")
            put(x1, 29, "K")
            for xx in range(x0 + 1, x1):
                put(xx, 30, "K")
            put(x0 + 1, 31, "d")
            put(x0 + 3, 31, "K")
            put(x0 + 5, 31, "d")
    elif eyes == 3:
        # Half-open blink / focused squint: lower top lashes by 1 px, lid drops to y=28, sleek 2-row iris slit at y=30..31
        for xs in lash_xs:
            for lx in xs:
                put(lx, 23, "w")
        for k, (x0, x1) in enumerate(win_xs):
            for xx in range(x0, x1 + 1):
                put(xx, 26, "c")
                put(xx, 27, "K")
                put(xx, 28, "K")
                put(xx, 29, "K")
                put(xx, 30, "W")
                put(xx, 31, "W")
            ix = (17 if k == 0 else 32) + gaze
            put(ix, 30, "g")
            put(ix + 1, 30, "j")
            put(ix + 2, 30, "j")
            put(ix + 3, 30, "g")
            put(ix, 31, "g")
            put(ix + 1, 31, "j")
            put(ix + 2, 31, "j")
            put(ix + 3, 31, "g")
    elif eyes == 2:
        # Supernatural glowing jade eyes (Channel, Zone peak, Laser fire): luminous mint-jade iris & pale jade core!
        for k, (x0, x1) in enumerate(win_xs):
            for xx in range(x0, x1 + 1):
                put(xx, 28, "W")
                put(xx, 29, "W")
                put(xx, 30, "W")
                put(xx, 31, "W")
            ix = (17 if k == 0 else 32) + gaze
            put(ix + 1, 29, "A", True)
            put(ix + 2, 29, "A", True)
            for yy in (30, 31):
                put(ix, yy, "a", True)
                put(ix + 1, yy, "L", True)
                put(ix + 2, yy, "L", True)
                put(ix + 3, yy, "a", True)
            put(ix + 1, 30, "W", True)
            # Soft eye-glow halo pixels
            for gx in range(ix, ix + 4):
                glow_px[(gx, 28 + head_dy)] = PAL["a"]
    elif gaze != 0:
        # Open eyes shifted by gaze (-1 = looking left toward target)
        for k, (x0, x1) in enumerate(win_xs):
            for yy in range(28, 32):
                for xx in range(x0, x1 + 1):
                    put(xx, yy, "W")
            ix = (17 if k == 0 else 32) + gaze
            put(ix + 1, 29, "g")
            put(ix + 2, 29, "g")
            for yy in (30, 31):
                put(ix, yy, "g")
                put(ix + 1, yy, "j")
                put(ix + 2, yy, "j")
                put(ix + 3, yy, "g")

    # 2. Mouth (base y=37..40, centered at x=26)
    if mouth == 1:
        # Confident smirk: left mouth corner curls up 1 px at (22, 38)
        put(22, 38, "c")
        put(23, 38, "c")
        put(23, 39, "w")
    elif mouth == 2:
        # Fierce battle shout / gasp: cute open panda mouth with carmine inner tongue
        for xx in range(23, 30):
            put(xx, 39, "w" if xx < 28 else "s")
        for xx in (25, 26, 27):
            put(xx, 38, "K")
            put(xx, 40, "c")
        put(24, 39, "c")
        put(28, 39, "c")
        put(25, 39, "p")
        put(26, 39, "R")
        put(27, 39, "p")

    # 3. Brow gem (x=25..27, base y=18..19) & hair bun jade beads (base y=3..7)
    for (bx, by), col in list(head_px.items()):
        if by - head_dy <= 8 and col in (PAL["A"], PAL["L"], PAL["a"], PAL["g"]):
            if gem >= 1 or col in (PAL["A"], PAL["L"]):
                glow_px[(bx, by)] = col
    if gem == 0:
        for (gx, gy, ch) in ((25, 18, "a"), (26, 18, "A"), (27, 18, "a"), (25, 19, "A"), (26, 19, "a")):
            glow_px[(gx, gy + head_dy)] = PAL[ch]
    elif gem == 1:
        for (gx, gy, ch) in ((25, 18, "A"), (26, 18, "L"), (27, 18, "A"), (25, 19, "L"), (26, 19, "A"), (27, 19, "a")):
            put(gx, gy, ch, True)
    else:
        for (gx, gy, ch) in ((25, 18, "L"), (26, 18, "W"), (27, 18, "L"), (25, 19, "L"), (26, 19, "L"), (27, 19, "A")):
            put(gx, gy, ch, True)
        for (dx, dy, ch) in ((-2, 0, "a"), (2, 0, "a"), (0, -1, "A"), (0, 2, "A"), (-1, -1, "g"), (1, -1, "g")):
            glow_px[(26 + dx, 18 + head_dy + dy)] = PAL[ch]


def _apply_tassel_and_float(lower_px, glow_px, sway):
    """Sways the hanging golden corner tassels (rows 92..95) by `sway` (-1/0/+1) and adds the cushion's jade float glow."""
    if sway != 0:
        for y in (93, 94, 95):
            for side_xs in ((0, 1, 2, 3), (49, 50, 51, 52)):
                saved = {x: lower_px.pop((x, y)) for x in side_xs if (x, y) in lower_px}
                shift = sway if y >= 94 else (sway if y == 93 and sway > 0 else 0)
                if y == 93:
                    shift = 0
                for x, col in saved.items():
                    nx = max(0, min(52, x + shift))
                    lower_px[(nx, y)] = col
    # Cushion float light (glow only, in the empty gap beneath the crimson cushion x=10..42, y=94..96)
    for bx in range(11, 42):
        by = 95 if 14 <= bx <= 38 else 94
        ch = "A" if (bx + sway * 2) % 5 == 0 else "a" if (bx + sway) % 2 == 0 else "g"
        glow_px[(bx, by)] = PAL[ch]
        if 17 <= bx <= 35:
            glow_px[(bx, 96)] = PAL["g" if (bx + sway) % 2 else "J"]


def _render_arm(pose_name, arm_dy, head_mask, flip, rope_hint=False):
    """Returns ({(rx, ry): rgb}, paw_rig_xy) for either the near arm (flip=False) or far arm (flip=True)."""
    ax, ay, pdx, pdy, mode, rows = ARM_POSES[pose_name]
    aw = len(rows[0])
    ox = (53 - ax - aw) if flip else ax
    oy = ay + arm_dy
    out = {}
    for y, r in enumerate(rows):
        rr = r[::-1] if flip else r
        for x, ch in enumerate(rr):
            if ch == ".":
                continue
            bx, by = ox + x, oy + y
            # Never let a shrugged shoulder top poke 1-2 px over her round panda chin
            if y <= 3 and (bx, by) in head_mask:
                continue
            if mode == "out":
                if (bx, by) in TORSO_INNER or (bx, by) in head_mask:
                    continue
            elif mode == "mudra":
                if ch in ("K", "c", "d") and ((bx, by) in TORSO_INNER or (bx, by) in head_mask):
                    continue
            out[(bx - AXIS_X, by - ORIGIN_BODY_Y)] = PAL[ch]

    paw_bx = (ox + (aw - 1 - pdx)) if flip else (ox + pdx)
    paw_by = oy + pdy

    # Subtle crimson silk cord & jade dart glimpse in near paw during Whip0..1 windup anticipation
    if rope_hint and not flip:
        px0, py0 = paw_bx - AXIS_X, paw_by - ORIGIN_BODY_Y
        for (dx, dy, ch) in ((0, 2, "R"), (-1, 3, "4"), (-1, 4, "R"), (0, 5, "q"), (-1, 6, "A"), (-1, 7, "g")):
            if (px0 + dx, py0 + dy) not in out:
                out[(px0 + dx, py0 + dy)] = PAL[ch]

    return out, (paw_bx - AXIS_X, paw_by - ORIGIN_BODY_Y)


def draw(far, mid, near, glow, p, flick_pose=None):
    """Renders Jadey into (far, mid, near, glow) Canvases in rig coordinates; returns (near_paw, far_paw)."""
    head_px = {(x, y + p.head_dy): c for (x, y), c in HEAD_PX.items()}
    head_mask = set(head_px.keys())

    if flick_pose is not None:
        far_px, far_paw = _render_arm(flick_pose, 0, head_mask, flip=True)
        far.px.update(far_px)
        return None, far_paw

    lower_px = dict(LOWER_PX)
    body_glow = {}
    _apply_tassel_and_float(lower_px, body_glow, p.sway)
    _apply_face(head_px, body_glow, p.head_dy, p.eyes, p.gaze, p.mouth, p.gem)

    # Compose armless body (lower + head on top) into mid
    for (bx, by), col in lower_px.items():
        mid.px[(bx - AXIS_X, by - ORIGIN_BODY_Y)] = col
    for (bx, by), col in head_px.items():
        mid.px[(bx - AXIS_X, by - ORIGIN_BODY_Y)] = col
    for (bx, by), col in body_glow.items():
        rx, ry = bx - AXIS_X, by - ORIGIN_BODY_Y
        if (rx, ry) in mid.px:
            mid.glow[(rx, ry)] = col
        glow.put_glow(rx, ry, col)

    far_px, far_paw = _render_arm(p.far_pose, p.arm_dy, head_mask, flip=True)
    near_px, near_paw = _render_arm(p.near_pose, p.arm_dy, head_mask, flip=False, rope_hint=p.rope_hint)
    far.px.update(far_px)
    near.px.update(near_px)

    # Jade casting wisps hovering around open paws on Jadey_Glow.png only (keeps arm line-art 100% crisp)
    for paw, level, cv in ((near_paw, p.hand_glow, near), (far_paw, p.far_glow, far)):
        if not level or paw is None:
            continue
        wisp = (
            ((0, -2, "L"), (-1, -1, "A"), (1, -1, "A"), (0, -3, "a"))
            if level == 1 else
            ((0, -2, "L"), (-1, -2, "A"), (1, -2, "A"), (0, -3, "L"), (-2, -1, "a"), (2, -1, "a"), (0, -4, "g"))
        )
        for dx, dy, ch in wisp:
            q = (paw[0] + dx, paw[1] + dy)
            if q not in cv.px and q not in mid.px:
                glow.put_glow(q[0], q[1], PAL[ch])

    return near_paw, far_paw


def head_icon_px():
    """{(x, y): rgb} for Jadey_Head_Boss.png (21 x 24 art px -> 42 x 48 game px)."""
    out = {}
    for y, r in enumerate(BOSS_HEAD_ICON_ROWS):
        for x, ch in enumerate(r):
            if ch != ".":
                out[(x, y)] = PAL[ch]
    return out, len(BOSS_HEAD_ICON_ROWS[0]), len(BOSS_HEAD_ICON_ROWS)

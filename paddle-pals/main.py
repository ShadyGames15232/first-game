"""Paddle Pals - an 8-bit paddle-and-ball game.

One player against the computer, or two players on one phone
(one at each end). Drag a finger on your half of the screen to
move your paddle. First to 5 points wins.

All pictures and sounds are made in code: no image or sound files.
"""
import asyncio
import datetime
import json
import math
import os
import random
import sys
import time
from array import array

import pygame

# ---------------------------------------------------------------
# Size: the game is drawn on a tiny "pixel" canvas, then blown up
# so every pixel becomes a chunky 3x3 block.
# ---------------------------------------------------------------
LW, LH = 180, 320
SCALE = 3
W, H = LW * SCALE, LH * SCALE
FPS = 60
WIN_SCORE = 5
HARD_GOALS = 2             # on Hard you only need this many goals to win

MALLET_R = 11              # air hockey paddle size (radius)
BALL = 16                  # puck size (it is drawn from 9x9 pixel art, doubled)
TOP_Y = 30                 # where each paddle starts
BOTTOM_Y = LH - 30
FINGER_GAP = 14            # paddle sits a little above your finger so you can see it
START_SPEED = 2.2          # pixels per frame
PLAYER_SPEED = 5.0
POWER_PULL = 55            # how far (pixels) you pull back to fill the power bar
POWER_BOOST = 0.8          # a full bar makes the hit up to 80% faster
POWER_LIMIT = 1.35         # ...but never faster than 1.35 x the level's top speed         # how fast your paddle glides to your finger or mouse
# Computer levels:
#   ai_speed - how fast the computer's paddle moves
#   aim      - how far off it may aim (bigger = more misses)
#   predict  - does it work out where the ball will land?
#   tricky   - how often it aims shots away from you (0 = never, 1 = always)
#   max      - top speed of the ball
#   speed_up - how much faster the ball gets on every hit
LEVELS = {
    "EASY":   dict(ai_speed=2.2, aim=22, predict=False, tricky=0.15, max=5.0, speed_up=1.06),
    "MEDIUM": dict(ai_speed=3.2, aim=14, predict=True, tricky=0.55, max=6.8, speed_up=1.085),
    "HARD":   dict(ai_speed=4.0, aim=10, predict=True, tricky=0.8, max=7.6, speed_up=1.095),
}
TWO_PLAYER = dict(ai_speed=3.0, aim=12, predict=True, tricky=0.5, max=6.5, speed_up=1.08)
MAX_SPEED = max(v["max"] for v in LEVELS.values())
KEY_SPEED = 3.5
SERVE_TIME = 1.6           # seconds before the ball starts moving

# 8-bit colours
BG_TOP = (40, 22, 66)
BG_BOTTOM = (18, 30, 70)
NET = (110, 110, 170)
WHITE = (255, 255, 255)
YELLOW = (255, 224, 64)
BLUE = (64, 200, 255)
PINK = (255, 96, 150)
GREEN = (100, 232, 120)
ORANGE = (255, 160, 60)
DARK = (12, 8, 28)
GREY = (160, 160, 200)

# ---------------------------------------------------------------
# Tiny 3x5 pixel font
# ---------------------------------------------------------------
FONT = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"],
    "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
    "Z": ["###", "..#", ".#.", "#..", "###"],
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"],
    "3": ["##.", "..#", ".#.", "..#", "##."],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "5": ["###", "#..", "##.", "..#", "##."],
    "6": [".##", "#..", "###", "#.#", "###"],
    "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "##."],
    "!": [".#.", ".#.", ".#.", "...", ".#."],
    "?": ["##.", "..#", ".#.", "...", ".#."],
    "-": ["...", "...", "###", "...", "..."],
    ".": ["...", "...", "...", "...", ".#."],
    " ": ["...", "...", "...", "...", "..."],
    ":": ["...", ".#.", "...", ".#.", "..."],
    "+": ["...", ".#.", "###", ".#.", "..."],
    "/": ["..#", "..#", ".#.", "#..", "#.."],
    "'": [".#.", ".#.", "...", "...", "..."],
    ",": ["...", "...", "...", ".#.", "#.."],
    "%": ["#.#", "..#", ".#.", "#..", "#.#"],
    ">": ["#..", ".#.", "..#", ".#.", "#.."],
}

_text_cache = {}


def text_surface(text, size, color, flip=False):
    """Draw text with the pixel font. flip=True turns it upside down
    so the player at the top of the screen can read it."""
    key = (text, size, color, flip)
    surf = _text_cache.get(key)
    if surf is not None:
        return surf
    text = text.upper()
    width = max(1, len(text) * 4 * size - size)
    surf = pygame.Surface((width, 5 * size), pygame.SRCALPHA)
    for i, ch in enumerate(text):
        rows = FONT.get(ch, FONT["?"])
        for ry, row in enumerate(rows):
            for rx, c in enumerate(row):
                if c == "#":
                    surf.fill(color, (i * 4 * size + rx * size, ry * size, size, size))
    if flip:
        surf = pygame.transform.rotate(surf, 180)
    _text_cache[key] = surf
    return surf


def draw_text(surf, text, size, color, cx, cy, flip=False):
    """Centered pixel text with a dark drop shadow."""
    shadow = text_surface(text, size, DARK, flip)
    main = text_surface(text, size, color, flip)
    rect = main.get_rect(center=(int(cx), int(cy)))
    off = -max(1, size // 2) if flip else max(1, size // 2)
    surf.blit(shadow, rect.move(off, off))
    surf.blit(main, rect)


# ---------------------------------------------------------------
# Backgrounds ("maps") for each 1-player level, drawn in code
# ---------------------------------------------------------------
MAP_NAMES = {"EASY": "GRASSY MEADOW", "MEDIUM": "DEEP OCEAN", "HARD": "OUTER SPACE"}
_backgrounds = {}


def make_meadow():
    rng = random.Random(1)
    s = pygame.Surface((LW, LH))
    for ty in range(0, LH, 10):
        for tx in range(0, LW, 10):
            shade = (40, 104, 56) if (tx // 10 + ty // 10) % 2 else (36, 96, 52)
            s.fill(shade, (tx, ty, 10, 10))
    for _ in range(70):                       # grass tufts
        x, y = rng.randrange(2, LW - 4), rng.randrange(0, LH - 3)
        dark = (26, 74, 38)
        s.fill(dark, (x, y, 1, 2))
        s.fill(dark, (x + 2, y, 1, 2))
        s.fill(dark, (x + 1, y + 1, 1, 2))
    for _ in range(26):                       # little flowers
        x, y = rng.randrange(3, LW - 4), rng.randrange(3, LH - 4)
        petal = rng.choice(((255, 150, 200), (240, 240, 255), (190, 150, 255)))
        s.fill(petal, (x - 1, y, 3, 1))
        s.fill(petal, (x, y - 1, 1, 3))
        s.fill((255, 200, 80), (x, y, 1, 1))
    return s


def make_ocean():
    rng = random.Random(2)
    s = pygame.Surface((LW, LH))
    for y in range(LH):                       # deeper blue towards the middle
        d = abs(y - LH / 2) / (LH / 2)
        s.fill((18 + int(10 * d), 50 + int(20 * d), 112 + int(20 * d)), (0, y, LW, 1))
    for row, y in enumerate(range(8, LH, 18)):  # pixel waves
        shift = row * 7
        for x in range(0, LW):
            wy = y + int(round(math.sin((x + shift) / 6.0) * 1.5))
            if (x + shift) % 24 < 14:
                s.fill((70, 125, 190), (x, wy, 1, 1))
    for _ in range(18):                       # bubbles
        x, y = rng.randrange(4, LW - 4), rng.randrange(4, LH - 4)
        pygame.draw.circle(s, (110, 170, 220), (x, y), rng.choice((1, 2)), 1)
    for fx, fy, col in ((30, 100, (255, 140, 60)), (140, 222, (120, 220, 200))):  # fish
        s.fill(col, (fx, fy, 6, 3))
        s.fill(col, (fx + 6, fy - 1, 2, 1))
        s.fill(col, (fx + 6, fy + 3, 2, 1))
        s.fill(col, (fx + 7, fy, 1, 3))
        s.fill(DARK, (fx + 1, fy + 1, 1, 1))
    return s


def make_space():
    rng = random.Random(3)
    s = pygame.Surface((LW, LH))
    s.fill((8, 6, 22))
    for _ in range(110):                      # stars
        g = rng.randrange(70, 200)
        s.fill((g, g, min(255, g + 30)), (rng.randrange(LW), rng.randrange(LH), 1, 1))
    for _ in range(10):                       # bright twinkly stars
        x, y = rng.randrange(3, LW - 3), rng.randrange(3, LH - 3)
        s.fill((150, 150, 210), (x - 1, y, 3, 1))
        s.fill((150, 150, 210), (x, y - 1, 1, 3))
        s.fill(WHITE, (x, y, 1, 1))
    # a ringed planet and a little moon
    pygame.draw.circle(s, (150, 70, 70), (34, 86), 15)
    pygame.draw.circle(s, (190, 100, 90), (30, 82), 8)
    pygame.draw.ellipse(s, (210, 180, 120), (12, 82, 46, 8), 1)
    pygame.draw.circle(s, (120, 120, 140), (148, 246), 8)
    s.fill((90, 90, 110), (145, 243, 3, 3))
    s.fill((90, 90, 110), (150, 249, 2, 2))
    return s


# Pixel animals. Each letter is a colour, "." is see-through.
# They are drawn facing right and flipped when they walk left.
ANIMAL_COLORS = {
    "w": (245, 245, 245), "p": (255, 150, 190), "k": (20, 16, 30),
    "r": (230, 50, 50), "o": (255, 150, 60), "y": (255, 220, 90),
    "g": (90, 190, 90), "G": (40, 120, 60), "h": (150, 210, 120),
    "u": (170, 110, 230), "b": (150, 210, 255), "B": (70, 120, 200),
    "c": (200, 200, 220), "n": (140, 90, 50),
    "S": (250, 200, 160), "N": (95, 55, 30), "P": (255, 110, 170), "L": (70, 140, 230),
    "J": (50, 70, 140), "K": (40, 30, 45), "R": (230, 50, 80),
    "T": (225, 165, 130), "H": (150, 95, 55), "Q": (200, 65, 130), "V": (220, 95, 110),
    "M": (40, 95, 180), "D": (35, 50, 105),
    "A": (60, 190, 180), "a": (35, 135, 130), "Y": (250, 220, 120), "I": (70, 55, 95),
    "F": (215, 60, 60), "f": (150, 35, 45),
    "O": (205, 165, 75), "Z": (45, 40, 55), "z": (95, 90, 110), "X": (180, 95, 30),
    "E": (185, 75, 40), "U": (100, 60, 150),
    "W": (255, 255, 255), "q": (240, 140, 40),
}
SPRITES = {
    "bunny": [
        ".w.w....",
        ".w.w....",
        ".www....",
        "wkwww...",
        "pwwwwww.",
        ".wwwwwww",
        "..wwwww.",
        "..w..w..",
    ],
    "ladybug": [
        "..kk...",
        ".rkrr..",
        "krrkrrk",
        ".rrrkr.",
        "..rrr..",
    ],
    "butterfly": [
        "uu...uu",
        "uuu.uuu",
        "uppkppu",
        ".uukuu.",
        "uu.k.uu",
        "u.....u",
    ],
    "snail": [
        "....nnn..",
        "...nyynn.",
        "k..nynyn.",
        "yy.nyyn..",
        "yyyyyyyy.",
    ],
    "fish": [
        "..ooo...o",
        ".ooooo.oo",
        "okoooooo.",
        ".ooooo.oo",
        "..ooo...o",
    ],
    "turtle": [
        "..GGG....",
        ".GgGgG.hh",
        "GgGgGgGhk",
        ".GGGGG.h.",
        ".h...h...",
    ],
    "octopus": [
        ".uuu.",
        "uuuuu",
        "ukuku",
        "uuuuu",
        "u.u.u",
        "u.u.u",
    ],
    "space cat": [
        ".bbbbbbb.",
        "b.o...o.b",
        "b.ooooo.b",
        "b.kokok.b",
        "b.ooooo.b",
        ".bbbbbbb.",
        "..ccccc..",
        "..c...c..",
    ],
    "space whale": [
        "......bb...",
        "..BBBBBBB.B",
        ".BkBBBBBBBB",
        "BBBBBBBBB.B",
        ".wwwwwww...",
    ],
    "penguin": [
        "..kkk..",
        ".kkkkk.",
        ".kwkwk.",
        ".kwwwko",
        "kkwwwkk",
        "kkwwwkk",
        ".kwwwk.",
        "..o.o..",
    ],
    "crab": [
        "r.....r",
        "rr...rr",
        ".r.k.r.",
        ".rrrrr.",
        "rrrrrrr",
        ".r.r.r.",
    ],
    "space dog": [
        ".bbbbbbb.",
        "b.nn.nn.b",
        "b.nwwwn.b",
        "b.nkwkn.b",
        "b..wkw..b",
        ".bbbbbbb.",
        "..ccccc..",
        "..c...c..",
    ],
}
# For each level: (animal, height on screen, speed). Speed < 0 walks left.
LEVEL_ANIMALS = {
    "STADIUM": [],
    "SNOW": [("penguin", 150, 0.12), ("penguin", 290, -0.1)],
    "BEACH": [("crab", 182, 0.15), ("crab", 300, -0.12)],
    "VOLCANO": [],
    "MOON": [("space cat", 60, 0.15), ("space dog", 285, -0.12)],
    "LAB": [("fish", 40, 0.3), ("octopus", 80, -0.12)],
    "FACTORY": [],
    "POWER": [],
    "THRONE": [],
    "BACKYARD": [], "ARCADE": [], "POOL": [], "ROOFTOP": [],
    "CANDY": [], "CASTLE": [], "JUNGLE": [("butterfly", 120, 0.3)], "CAVE": [],
    "CAMP": [("bunny", 150, 0.15)], "CAMPFIRE": [], "CUP": [], "GLITCH": [], "LEAGUE": [], "HALL": [],
    "EASY": [("bunny", 52, 0.22), ("butterfly", 118, -0.35), ("ladybug", 200, 0.15),
             ("snail", 236, -0.08), ("bunny", 274, -0.18)],
    "MEDIUM": [("fish", 50, 0.3), ("turtle", 110, -0.15), ("octopus", 205, 0.12),
               ("fish", 240, -0.4), ("turtle", 280, 0.18)],
    "HARD": [("space cat", 55, 0.18), ("space whale", 120, -0.12), ("space dog", 210, -0.2),
             ("space cat", 262, 0.1)],
}
_sprites = {}


def sprite(name, facing_left):
    key = (name, facing_left)
    if key not in _sprites:
        rows = SPRITES[name]
        surf = pygame.Surface((len(rows[0]) * 2, len(rows) * 2), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    surf.fill(ANIMAL_COLORS[ch], (x * 2, y * 2, 2, 2))
        if facing_left:
            surf = pygame.transform.flip(surf, True, False)
        surf.set_alpha(175)      # a bit faded so the ball stands out
        _sprites[key] = surf
    return _sprites[key]


# ---------------------------------------------------------------
# Coins, chests and pucks
# ---------------------------------------------------------------
COIN_REWARD = {"EASY": 250, "MEDIUM": 500, "HARD": 750}
CHEST_COST = 2500
DUPLICATE_REFUND = 1000
EPIC = (190, 120, 255)
RARITY_COLORS = {"SECRET": (255, 110, 170), "STARTER": GREY, "COMMON": WHITE, "RARE": BLUE, "EPIC": EPIC,
                 "LEGENDARY": ORANGE, "EXCLUSIVE": (200, 120, 255),
                 "MYTHIC": (255, 215, 60)}

# chance = how likely a chest gives it (all chances add up to 1.0)
PUCKS = [
    dict(id="classic", name="CLASSIC", rarity="STARTER", chance=0.0, odds="",
         desc=("THE GOOD OLD PUCK.", "NO POWERS."),
         trail=[YELLOW, (255, 180, 60)],
         art=["..ooooo..",
              ".oyyyyyo.",
              "oywyyyyyo",
              "oyyyyyyyo",
              "oyyyyyyyo",
              "oyyyyyyyo",
              "oyyyyyyyo",
              ".oyyyyyo.",
              "..ooooo.."]),
    dict(id="ice", name="ICE", rarity="COMMON", chance=None, odds="COMMON - 1 IN 6",
         desc=("YOUR HITS MAKE THE", "COMPUTER SLOW FOR 1 SEC"),
         trail=[(150, 210, 255), WHITE],
         art=["..BBBBB..",
              ".BbbwbbB.",
              "BbwbwbwbB",
              "BbbwwwbbB",
              "BwwwwwwwB",
              "BbbwwwbbB",
              "BbwbwbwbB",
              ".BbbwbbB.",
              "..BBBBB.."]),
    dict(id="zoom", name="ZOOM", rarity="COMMON", chance=1 / 6, odds="COMMON - 1 IN 6",
         desc=("YOUR HITS GO A", "LITTLE BIT FASTER"),
         trail=[(255, 80, 40), (255, 160, 60), YELLOW],
         art=["..rrrrr..",
              ".rooooyr.",
              "roooyyoor",
              "rooyyooor",
              "royyyyyor",
              "roooyyoor",
              "roooyooor",
              ".royooor.",
              "..rrrrr.."]),
    dict(id="ghost", name="GHOST", rarity="RARE", chance=0.05, odds="RARE - 1 IN 20",
         desc=("TURNS SEE-THROUGH SO THE", "COMPUTER REACTS LATE"),
         trail=[(200, 200, 230), (120, 120, 160)],
         art=["..ccccc..",
              ".cwwwwwc.",
              "cwwwwwwwc",
              "cwkwwwkwc",
              "cwkwwwkwc",
              "cwwwwwwwc",
              "cwwwkwwwc",
              ".cwwwwwc.",
              "..ccccc.."]),
    dict(id="zigzag", name="ZIGZAG", rarity="RARE", chance=0.05, odds="RARE - 1 IN 20",
         desc=("WIGGLES LEFT AND RIGHT", "AFTER YOU HIT IT"),
         trail=[(90, 190, 90), YELLOW],
         art=["..GGGGG..",
              ".GgggggG.",
              "GgggggggG",
              "GyggyggyG",
              "GgyygyygG",
              "GgggggggG",
              "GyggyggyG",
              ".GgyygyG.",
              "..GGGGG.."]),
    dict(id="magnet", name="MAGNET", rarity="EPIC", chance=0.03, odds="EPIC - 1 IN 33",
         desc=("PUSHES AWAY FROM THE", "COMPUTER'S PADDLE"),
         trail=[(230, 50, 50), WHITE],
         art=["..ccccc..",
              ".ckkkkkc.",
              "ckwwkwwkc",
              "ckrrkrrkc",
              "ckrrkrrkc",
              "ckrrrrrkc",
              "ckkrrrkkc",
              ".ckkkkkc.",
              "..ccccc.."]),
    dict(id="cat", name="CAT", rarity="LEGENDARY", chance=0.005, odds="LEGENDARY - 1 IN 200",
         desc=("A CAT JUMP-SCARES THE", "COMPUTER - IT FREEZES!"),
         trail=[(255, 150, 190), (255, 150, 60)],
         art=["o.......o",
              "oo.....oo",
              "ooooooooo",
              "okkoookko",
              "okwoookwo",
              "oooopoooo",
              "wwookooww",
              ".ooooooo.",
              "..ooooo.."]),
    dict(id="bubble", name="BUBBLE", rarity="COMMON", chance=1 / 8, odds="COMMON - 1 IN 8",
         desc=("SLOWS THE COMPUTER", "FOR A MOMENT"),
         trail=[(150, 210, 255), WHITE],
         art=[
              "..bbbbb..",
              ".b.....b.",
              "b.WW....b",
              "b.W.....b",
              "b.......b",
              "b.......b",
              "b......pb",
              ".b.....b.",
              "..bbbbb..",
         ]),
    dict(id="pizza", name="PIZZA", rarity="COMMON", chance=1 / 8, odds="COMMON - 1 IN 8",
         desc=("YOUR HITS GO A TINY", "BIT FASTER. YUM!"),
         trail=[(255, 220, 90), (230, 50, 80)],
         art=[
              "..OOOOO..",
              ".OyyyyyO.",
              "OyRyyyRyO",
              "OyyyRyyyO",
              "OyRyyyyyO",
              "OyyyyRyyO",
              "OyyRyyyRO",
              ".OyyyyyO.",
              "..OOOOO..",
         ]),
    dict(id="donut", name="DONUT", rarity="COMMON", chance=1 / 8, odds="COMMON - 1 IN 8",
         desc=("A LITTLE WIGGLE", "AFTER YOU HIT IT"),
         trail=[(255, 150, 190), (140, 90, 50)],
         art=[
              "..nnnnn..",
              ".npPpbpn.",
              "npypppPpn",
              "npp...ppn",
              "nPp...ypn",
              "npp...ppn",
              "npbppPpyn",
              ".nppyppn.",
              "..nnnnn..",
         ]),
    dict(id="snowflake", name="SNOWFLAKE", rarity="RARE", chance=0.05, odds="RARE - 1 IN 20",
         desc=("FREEZES THE COMPUTER", "SLOW FOR 1.5 SECONDS"),
         trail=[(150, 210, 255), WHITE, (70, 120, 200)],
         art=[
              "..BBBBB..",
              ".BbbWbbB.",
              "BbWbWbWbB",
              "BbbWWWbbB",
              "BWWWWWWWB",
              "BbbWWWbbB",
              "BbWbWbWbB",
              ".BbbWbbB.",
              "..BBBBB..",
         ]),
    dict(id="soccer", name="SOCCER BALL", rarity="RARE", chance=0.05, odds="RARE - 1 IN 20",
         desc=("FASTER HITS THAT", "CURVE A LITTLE"),
         trail=[WHITE, (20, 16, 30)],
         art=[
              "..kkkkk..",
              ".kwwkwwk.",
              "kwwkkkwwk",
              "kwwwkwwwk",
              "kkwwwwwkk",
              "kwwwkwwwk",
              "kwwkkkwwk",
              ".kwwkwwk.",
              "..kkkkk..",
         ]),
    dict(id="slime", name="SLIME", rarity="RARE", chance=0.05, odds="RARE - 1 IN 20",
         desc=("ON YOUR SIDE, WALL HITS", "SLOW IT DOWN FOR 0.5 SEC"),
         trail=[(120, 220, 90), (60, 160, 60)],
         art=[
              "...g.....",
              "..gGg.g..",
              ".gGhhgGg.",
              "gGhwkhhGg",
              "gGhhhhwkg",
              "gGhhhhhhg",
              "gGGhhhhGg",
              ".gGGGGGg.",
              "g.gg.gg.g",
         ]),
    dict(id="rainbow", name="RAINBOW", rarity="EPIC", chance=0.03, odds="EPIC - 1 IN 33",
         desc=("A SURPRISE POWER", "EVERY TIME YOU HIT IT!"),
         trail=[(230, 50, 50), (255, 150, 60), (255, 220, 90), (90, 190, 90), (70, 120, 200), (170, 110, 230)],
         art=[
              "..rrrrr..",
              ".rooooor.",
              "royyyyyor",
              "roygggyor",
              "roygbgyor",
              "roygggyor",
              "royyyyyor",
              ".rooooor.",
              "..rrrrr..",
         ]),
    dict(id="airplane", name="AIRPLANE", rarity="EPIC", chance=0.03, odds="EPIC - 1 IN 33",
         desc=("TAKE OFF! YOUR HITS ZOOM", "AND IT FLIES OUT OF SIGHT"),
         trail=[(120, 190, 255), WHITE, (230, 60, 60)],
         art=[
              "..bbwbb..",
              ".bbbwbbb.",
              "bbbwJwbbb",
              "bbwwwwwbb",
              "rwwwwwwwr",
              "bbbbwbbbb",
              "bbbbwbbbb",
              ".bbwwwbb.",
              "..bbrbb..",
         ]),
    dict(id="lightning", name="LIGHTNING", rarity="EPIC", chance=0.025, odds="EPIC - 1 IN 40",
         desc=("YOUR HITS ZOOM", "SUPER FAST!"),
         trail=[(255, 220, 90), WHITE, (50, 70, 140)],
         art=[
              "..JJJJJ..",
              ".JJJyyJJ.",
              "JJJyyJJJJ",
              "JJyyJJJJJ",
              "JyyyyyyJJ",
              "JJJJyyJJJ",
              "JJJyyJJJJ",
              ".JyyJJJJ.",
              "..JJJJJ..",
         ]),
    dict(id="alien", name="ALIEN", rarity="LEGENDARY", chance=0.004, odds="LEGENDARY - 1 IN 250",
         desc=("THE COMPUTER CAN'T SEE", "IT FOR A WHOLE SECOND"),
         trail=[(150, 210, 120), (90, 190, 90)],
         art=[
              "..ggggg..",
              ".gGhhhGg.",
              "ghhhhhhhg",
              "gkkhhhkkg",
              "gkkkhkkkg",
              "ghhhhhhhg",
              "ghhhkhhhg",
              ".ghhhhhg.",
              "..ggggg..",
         ]),
    dict(id="dragon", name="DRAGON", rarity="LEGENDARY", chance=0.002, odds="LEGENDARY - 1 IN 500",
         desc=("FIRE HITS! FAST, SLOWS", "AND SHRINKS THE COMPUTER"),
         trail=[(255, 150, 60), (230, 50, 50), (255, 220, 90)],
         art=[
              "..fffff..",
              ".fFFFFFf.",
              "fFyFFFyFf",
              "fFkFFFkFf",
              "fFFFFFFFf",
              "fFoFoFoFf",
              "fFFFFFFFf",
              ".fFoFoFf.",
              "..fffff..",
         ]),
    dict(id="diamond", name="DIAMOND", rarity="MYTHIC", chance=0.001, odds="MYTHIC - 1 IN 1000",
         desc=("FREEZES + SHRINKS THE", "COMPUTER. DOUBLE COINS!"),
         trail=[(150, 210, 255), WHITE, (255, 215, 60)],
         art=[
              "..IIIII..",
              ".IIIbIII.",
              "IIIbWbIII",
              "IIbWWbbII",
              "IbWWbbbBI",
              "IIbbbbBII",
              "IIIbbBIII",
              ".IIIbIII.",
              "..IIIII..",
         ]),
    # Only for beating Todoroki in Chapter 2 - never in chests.
    dict(id="fireice", name="FIRE+ICE", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT TODOROKI IN STORY",
         desc=("HITS GO FASTER AND SLOW", "THE COMPUTER FOR 1 SEC"),
         trail=[(255, 90, 40), (150, 210, 255), (255, 200, 60)],
         art=["..rroBB..",
              ".rooybbB.",
              "rooyybwbB",
              "roooybbbB",
              "rooyybwbB",
              "roooybbbB",
              "rooyybwbB",
              ".rooybbB.",
              "..rroBB.."]),
    # Only for beating ????? in story mode - never in chests. A little bigger!
    dict(id="octo", name="OCTO", rarity="EXCLUSIVE", chance=0.0, odds="BEAT ????? IN STORY",
         big=3, desc=("EXCLUSIVE! A LITTLE BIGGER", "THAN ALL THE OTHER PUCKS"),
         trail=[(150, 95, 215), (255, 150, 190)],
         art=["...UUUUU...",
              ".UUuuuuuUU.",
              ".UuupppuuU.",
              "UuuppppppuU",
              "UuupkppkpuU",
              "UuuppppppuU",
              "UuupupupuuU",
              "UuupupupuuU",
              ".UuuuuuuuU.",
              ".UUuuuuuUU.",
              "...UUUUU..."]),
    # Secret! Type PADDLE PALS in the hidden code button. Hidden until you have it.
    dict(id="pals", name="PALS", rarity="SECRET", chance=0.0, secret=True,
         odds="SECRET CODE",
         desc=("EVERY HIT MAKES A", "SILLY MEME SOUND!"),
         trail=[(255, 220, 90), (255, 110, 170), (150, 210, 255)],
         art=["..yyyyy..",
              ".yyyyyyy.",
              "ykkkykkky",
              "ykwkkkwky",
              "yykkykkyy",
              "yyyyyyyyy",
              "yrkyyykry",
              ".yykkkyy.",
              "..yyyyy.."]),
    # Story pucks from Chapters 11 and 12 - never in chests.
    dict(id="crown", name="CROWN", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT MAX STARR IN THE LEGENDS LEAGUE",
         desc=("ROYAL POWER: FAST HITS", "THAT WIGGLE ON THEIR SIDE"),
         trail=[(255, 220, 90), (170, 110, 230), WHITE],
         art=["..uuuuu..",
              ".uuuuuuu.",
              "uyuuyuuyu",
              "uyyuyuyyu",
              "uyyyyyyyu",
              "uyryyyryu",
              "uyyyyyyyu",
              ".uuuuuuu.",
              "..uuuuu.."]),
    dict(id="legacy", name="LEGACY", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT YOUR PARENT IN CHAPTER 12",
         desc=("THE BEST POWER: SUPER FAST", "AND IT BLINKS AWAY"),
         trail=[(255, 220, 90), WHITE, (255, 150, 60)],
         art=["..yyyyy..",
              ".yOOyOOy.",
              "yOOOyOOOy",
              "yyyyWyyyy",
              "yOOWWWOOy",
              "yyyyWyyyy",
              "yOOOyOOOy",
              ".yOOyOOy.",
              "..yyyyy.."]),
    # The New Year's gift - never in chests.
    dict(id="firework", name="FIREWORK", rarity="EXCLUSIVE", chance=0.0,
         odds="A NEW YEAR'S GIFT",
         desc=("BOOM POWER: FASTER HITS", "WITH A BIG FLASH!"),
         trail=[(255, 220, 90), (255, 90, 160), (90, 200, 255)],
         art=["..kkykk..",
              ".kPkykbk.",
              "kkkPybkkk",
              "yyyyWyyyy",
              "kkkbyPkkk",
              ".kbkykPk.",
              "..kkykk..",
              "...kkk...",
              "........."]),
    # The holiday gift - only from the holiday present, never in chests.
    dict(id="present", name="PRESENT", rarity="EXCLUSIVE", chance=0.0,
         odds="A HOLIDAY GIFT",
         desc=("SURPRISE POWER: FASTER HITS", "AND IT BLINKS AWAY"),
         trail=[(220, 40, 60), (255, 220, 70), (60, 180, 90)],
         art=["...y.y...",
              "..y.y.y..",
              "rrrryrrrr",
              "rrrryrrrr",
              "yyyyyyyyy",
              "rrrryrrrr",
              "rrrryrrrr",
              "rrrryrrrr",
              "........."]),
    # Story pucks from Chapters 7 to 10 - never in chests.
    dict(id="candy", name="CANDY", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT KING SUGARPLUM IN STORY",
         desc=("SWEET POWER: FASTER HITS", "THAT WIGGLE ON THEIR SIDE"),
         trail=[(255, 110, 170), WHITE, (255, 200, 230)],
         art=["..wwwww..",
              ".wpprppw.",
              "wprwwwrpw",
              "wprwpwrpw",
              "wprwwprpw",
              "wpprrrppw",
              ".wpppppw.",
              "..wwwww..",
              "........."]),
    dict(id="dino", name="DINO EGG", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT MEGA REX IN STORY",
         desc=("ROAR POWER: FASTER HITS", "AND THEIR PADDLE SLOWS"),
         trail=[(90, 190, 90), (240, 230, 200), (60, 140, 60)],
         art=["...www...",
              "..wwgww..",
              ".wwwwwgw.",
              ".wgwwwww.",
              "wwwwwgwww",
              "wwgwwwwww",
              "wwwwwwgww",
              ".wwgwwww.",
              "..wwwww.."]),
    dict(id="smores", name="S'MORES", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT CAMPFIRE CARL IN STORY",
         desc=("GOOEY POWER: IT TURNS", "INVISIBLE FOR A MOMENT"),
         trail=[(255, 150, 40), (255, 230, 180), (170, 110, 60)],
         art=["..nnnnn..",
              ".nnnnnnn.",
              "wwwwwwwww",
              "NNNNNNNNN",
              "wwwwwwwww",
              "nnnnnnnnn",
              ".nnnnnnn.",
              "..nnnnn..",
              "........."]),
    dict(id="glitch", name="GLITCH", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT THE GLITCH IN STORY",
         desc=("BZZT POWER: IT ZIGZAGS", "AND FLICKERS ON THEIR SIDE"),
         trail=[(60, 220, 220), (220, 60, 220), (40, 255, 120)],
         art=["..AAkAA..",
              ".APAAkAA.",
              "AAkAAPAkA",
              "kAAPAAAAk",
              "AAAAkAPAA",
              "APkAAAkAA",
              "AAAAPAAkA",
              ".AkAAAAA.",
              "..AAkAP.."]),
    # Only for beating Octo Jr in Chapter 6 - never in chests.
    dict(id="friends", name="BEST FRIENDS", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT OCTO JR IN STORY",
         desc=("FRIEND POWER: FASTER HITS", "THAT WIGGLE ON THEIR SIDE"),
         trail=[(255, 110, 170), (255, 150, 190), WHITE],
         art=["..wwwww..",
              ".wPPwPPw.",
              "wPPPPPPPw",
              "wPPPPPPPw",
              "wPPPPPPPw",
              "w.PPPPP.w",
              "w..PPP..w",
              ".w..P..w.",
              "..wwwww.."]),
    # Only for beating the Octo-Bot 3000 in Chapter 5 - never in chests.
    dict(id="robot", name="ROBOT", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT THE OCTO-BOT 3000",
         desc=("ROBO-PUNCH: FASTER HITS", "AND THE OTHER SIDE SLOWS"),
         trail=[(200, 200, 220), (230, 50, 50)],
         art=["..zzzzz..",
              ".zcccccz.",
              "zcrrcrrcz",
              "zcrrcrrcz",
              "zcccccccz",
              "zckckckcz",
              "zcccccccz",
              ".zcccccz.",
              "..zzzzz.."]),
    # Only for beating Max Starr in Chapter 4 - never in chests.
    dict(id="globe", name="GLOBE", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT MAX STARR IN STORY",
         desc=("YOUR HITS SHRINK THE", "COMPUTER'S PADDLE FOR 2 SEC"),
         trail=[(70, 140, 230), (90, 190, 90)],
         art=["..BBBBB..",
              ".BBggBBB.",
              "BbgggBBgB",
              "BbbggBggB",
              "BBbgBBBgB",
              "BBBBBggBB",
              "BgBBBgggB",
              ".BgBBBgB.",
              "..BBBBB.."]),
    # Only for beating Frickin Chicken in Chapter 3 - never in chests.
    dict(id="roast", name="ROAST POT", rarity="EXCLUSIVE", chance=0.0,
         odds="BEAT FRICKIN CHICKEN IN STORY",
         desc=("FLASHBANGS THE COMPUTER", "EVERY 15 SECONDS!"),
         trail=[(255, 150, 60), (255, 220, 90), (230, 50, 50)],
         art=["...rr....",
              "..wwww...",
              "..wkwwoo.",
              "..wwwwr..",
              "kzzzzzzzk",
              "zzccccczz",
              ".zzzzzzz.",
              ".ZrorroZ.",
              "..ryyor.."]),
]
PUCK_BY_ID = {p["id"]: p for p in PUCKS}
# ICE gets whatever chance is left, so all the chest chances add up to exactly 1
PUCK_BY_ID["ice"]["chance"] = 1.0 - sum(p["chance"] for p in PUCKS if p["chance"])

# The big cat that pops up for the jump scare
CAT_SCARE = [
    "o.........o",
    "oo.......oo",
    "ooo.....ooo",
    "ooooooooooo",
    "owkwooowkwo",
    "owwwooowwwo",
    "ooooopooooo",
    "oooopkpoooo",
    ".ooookoooo.",
    "..ooooooo..",
]


def roll_puck(rng=random):
    """Pick a puck from a chest using each puck's chance."""
    r = rng.random()
    total = 0.0
    for p in PUCKS:
        total += p["chance"]
        if r < total:
            return p["id"]
    return PUCKS[-1]["id"]


_puck_art = {}


def pixel_art(rows, scale, alpha=255):
    key = (tuple(rows), scale, alpha)
    if key not in _puck_art:
        surf = pygame.Surface((len(rows[0]) * scale, len(rows) * scale), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    surf.fill(ANIMAL_COLORS[ch], (x * scale, y * scale, scale, scale))
        if alpha < 255:
            surf.set_alpha(alpha)
        _puck_art[key] = surf
    return _puck_art[key]


def draw_puck(surf, x, y, pid, scale=2, alpha=255, shadow=True):
    art = pixel_art(PUCK_BY_ID[pid]["art"], scale, alpha)
    r = art.get_rect(center=(int(round(x)), int(round(y))))
    if shadow and alpha == 255:
        surf.fill(DARK, (r.x + scale, r.bottom - scale // 2, r.w - 2 * scale, max(1, scale)))
    surf.blit(art, r)


def draw_coin(surf, x, y, size=1):
    x, y = int(x), int(y)
    pygame.draw.circle(surf, (190, 130, 20), (x, y + size), 4 * size)
    pygame.draw.circle(surf, YELLOW, (x, y), 4 * size)
    surf.fill((190, 130, 20), (x - size // 2, y - 2 * size, max(1, size), 4 * size))
    surf.fill(WHITE, (x - 2 * size, y - 2 * size, size, size))


def draw_chest(surf, cx, cy, s=2, opened=False, shake=0):
    """A pixel treasure chest. s = how big each pixel is."""
    cx += shake
    brown, dark_brown, gold = (150, 90, 45), (95, 55, 30), (255, 200, 60)
    w, h = 22 * s, 12 * s
    x, y = int(cx - w / 2), int(cy)
    pygame.draw.rect(surf, DARK, (x + s, y + s, w, h))
    pygame.draw.rect(surf, brown, (x, y, w, h))
    pygame.draw.rect(surf, dark_brown, (x, y + h - 2 * s, w, 2 * s))
    for bx in (x + 3 * s, x + w - 5 * s):
        pygame.draw.rect(surf, gold, (bx, y, 2 * s, h))
    lid_y = y - 8 * s - (10 * s if opened else 0)
    if opened:
        # glow coming out of the open chest
        glow = pygame.Surface((w, 10 * s), pygame.SRCALPHA)
        glow.fill((255, 230, 120, 170))
        surf.blit(glow, (x, y - 10 * s))
    pygame.draw.rect(surf, DARK, (x + s, lid_y + s, w, 8 * s))
    pygame.draw.rect(surf, (175, 110, 55), (x, lid_y, w, 8 * s))
    pygame.draw.rect(surf, (210, 140, 70), (x, lid_y, w, s))
    for bx in (x + 3 * s, x + w - 5 * s):
        pygame.draw.rect(surf, gold, (bx, lid_y, 2 * s, 8 * s))
    if not opened:
        pygame.draw.rect(surf, gold, (cx - 2 * s, y - 2 * s, 4 * s, 5 * s))
        pygame.draw.rect(surf, DARK, (cx - s // 2, y, max(1, s), 2 * s))


# ---------------------------------------------------------------
# Story mode heroes (made-up characters)
# ---------------------------------------------------------------
HEROES = {
    "emily": dict(name="EMILY", color=PINK, art=[
        "......KKKKKKK.......",
        ".....KNNNNNNNKK.....",
        "....KNNHHHNNNNNK....",
        "...KNNHHNNNNNNNNK...",
        "...KNHNNNNNNNNNNK...",
        "..KNNNSSSSSSSSNNNK..",
        "..KNNSSSSSSSSSSNNK..",
        "..KNNSNNSSSSNNSNNK..",
        "..KNNSSkSSSSkSSNNK..",
        "..KNNSSkSSSSkSSNNK..",
        "..KNNSpSSSSSSpSNNK..",
        "..KNNSSSSVVSSSSNNK..",
        "..KNNKSSSSSSSSKNNK..",
        "..KNNNKKSSSSKKNNNK..",
        "..KNNKAAAAAAAAKNNK..",
        "...KKAAAAAAAAAAKK...",
        "...KAAAAAAAAAAAAK...",
        "..KAKAAAAAAAAAAKAK..",
        "..KAKAAAAYAAAAAKAK..",
        "..KAKAAAYYYAAAAKAK..",
        "..KAKAAAAYAAAAAKAK..",
        "..KAKaAAAAAAAAaKAK..",
        "..KSKaaaaaaaaaaKSK..",
        "..KSKJJJJJJJJJJKSK..",
        "...KKJJJJJJJJJJKK...",
        "....KJJJJJJJJJJK....",
        "...KJJJJJJJJJJJJK...",
        "...KDDDDDDDDDDDDK...",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "...KwwwwK..KwwwwK...",
        "...KwwwwK..KwwwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
    ]),
    "rod": dict(name="ROD", color=BLUE, art=[
        "......KKKKKK........",
        "....KKNNNNNNKK......",
        "...KNNNHHHNNNNK.....",
        "..KNNHHNNNNNNNNK....",
        "..KNNNNNNNNNNNNNK...",
        "..KNNNNNNNNNNSSNK...",
        "..KNSSSSSSSSSSSNK...",
        "..KNSNNSSSSNNSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KFFFFwFFwFFFK....",
        "..KFFFFFwFFwFFFFK...",
        "..KFFFFFFFFFFFFFK...",
        ".KFKFFFFFFFFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KfKfFFFFFFFFFfKfK..",
        ".KSKfffffffffffKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KwwwwK..KwwwwK...",
        "...KFFwwK..KFFwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
    ]),
}
# Chapter 1: the people you play, from easiest to hardest.
# (made-up characters; same computer settings as the levels, plus paddle size r)
OPPONENTS = {
    "robert": dict(name="ROBERT", tag="HE KINDA STINKS AT THIS", color=(90, 190, 90),
                   scene="EASY", ai_speed=1.6, aim=24, predict=False, tricky=0.0,
                   max=4.6, speed_up=1.05, art=[
        "......KKKKKK........",
        "....KKOOOOOOKK......",
        "...KOOOYYYOOOOK.....",
        "..KOOYYOOOOOOOOK....",
        "..KOOOOOOOOOOOOOK...",
        "..KOOOOOOOOOOSSOK...",
        "..KOSSSSSSSSSSSOK...",
        "..KOSOOSSSSOOSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KggggwggwgggK....",
        "..KgggggwggwggggK...",
        "..KgggggggggggggK...",
        ".KgKgggggggggggKgK..",
        ".KgKgggggggggggKgK..",
        ".KgKgggggggggggKgK..",
        ".KgKgggggggggggKgK..",
        ".KGKGgggggggggGKGK..",
        ".KSKGGGGGGGGGGGKSK..",
        ".KSKKnnnnnnnnnKKSK..",
        "..KK.KnnnnnnnnK.KK..",
        ".....KnnnnnnnnK.....",
        "....KnnnnKKnnnnK....",
        "....KnnnK..KnnnK....",
        "....KnnnK..KnnnK....",
        "....KnnNK..KnnNK....",
        "....KnnNK..KnnNK....",
        "....KnnNK..KnnNK....",
        "....KnnNK..KnnNK....",
        "....KnnNK..KnnNK....",
        "....KNNNK..KNNNK....",
        "....KNNNK..KNNNK....",
        "...KwwwwK..KwwwwK...",
        "...KggwwK..KggwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                   ]),
    "trevor": dict(name="TREVOR", tag="A LITTLE BETTER THAN ROBERT", color=ORANGE,
                   scene="EASY", ai_speed=2.0, aim=22, predict=False, tricky=0.1,
                   max=5.0, speed_up=1.06, art=[
        "......KKKKKK........",
        "....KKZZZZZZKK......",
        "...KZZZzzzZZZZK.....",
        "..KZZzzZZZZZZZZK....",
        "..KZZZZZZZZZZZZZK...",
        "..KZZZZZZZZZZSSZK...",
        "..KZSSSSSSSSSSSZK...",
        "..KZSZZSSSSZZSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KoooowoowoooK....",
        "..KooooowoowooooK...",
        "..KoooooooooooooK...",
        ".KoKoooooooooooKoK..",
        ".KoKoooooooooooKoK..",
        ".KoKoooooooooooKoK..",
        ".KoKoooooooooooKoK..",
        ".KXKXoooooooooXKXK..",
        ".KSKXXXXXXXXXXXKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KwwwwK..KwwwwK...",
        "...KoowwK..KoowwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                   ]),
    "samantha": dict(name="SAMANTHA", tag="A LITTLE BETTER THAN TREVOR", color=EPIC,
                     scene="MEDIUM", ai_speed=2.4, aim=19, predict=False, tricky=0.2,
                     max=5.6, speed_up=1.07, art=[
        "......KKKKKKK.......",
        ".....KEEEEEEEKK.....",
        "....KEEoooEEEEEK....",
        "...KEEooEEEEEEEEK...",
        "...KEoEEEEEEEEEEK...",
        "..KEEESSSSSSSSEEEK..",
        "..KEESSSSSSSSSSEEK..",
        "..KEESEESSSSEESEEK..",
        "..KEESSkSSSSkSSEEK..",
        "..KEESSkSSSSkSSEEK..",
        "..KEESpSSSSSSpSEEK..",
        "..KEESSSSVVSSSSEEK..",
        "..KEEKSSSSSSSSKEEK..",
        "..KEEEKKSSSSKKEEEK..",
        "..KEEKuuuuuuuuKEEK..",
        "...KKuuuuuuuuuuKK...",
        "...KuuuuuuuuuuuuK...",
        "..KuKuuuuuuuuuuKuK..",
        "..KuKuuuuYuuuuuKuK..",
        "..KuKuuuYYYuuuuKuK..",
        "..KuKuuuuYuuuuuKuK..",
        "..KuKUuuuuuuuuUKuK..",
        "..KSKUUUUUUUUUUKSK..",
        "..KSKJJJJJJJJJJKSK..",
        "...KKJJJJJJJJJJKK...",
        "....KJJJJJJJJJJK....",
        "...KJJJJJJJJJJJJK...",
        "...KDDDDDDDDDDDDK...",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "...KwwwwK..KwwwwK...",
        "...KwwwwK..KwwwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                     ]),
    "gary": dict(name="GARY THE GIGACHAD", short="GARY", tag="A LITTLE BETTER THAN SAMANTHA",
                 color=YELLOW,
                 scene="MEDIUM", ai_speed=2.5, aim=18, predict=True, tricky=0.22,
                 max=5.75, speed_up=1.071, art=[
        "......KKKKKK........",
        "....KKnnnnnnKK......",
        "...KnnnHHHnnnnK.....",
        "..KnnHHnnnnnnnnK....",
        "..KnnnnnnnnnnnnnK...",
        "..KnnnnnnnnnnSSnK...",
        "..KnSSSSSSSSSSSnK...",
        "..KnSnnSSSSnnSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KyyyywyywyyyK....",
        "..KyyyyywyywyyyyK...",
        "..KyyyyyyyyyyyyyK...",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KXKXyyyyyyyyyXKXK..",
        ".KSKXXXXXXXXXXXKSK..",
        ".KSKKZZZZZZZZZKKSK..",
        "..KK.KZZZZZZZZK.KK..",
        ".....KZZZZZZZZK.....",
        "....KZZZZKKZZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KKKKK..KKKKK....",
        "....KKKKK..KKKKK....",
        "...KwwwwK..KwwwwK...",
        "...KyywwK..KyywwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                 ]),
    "octo": dict(name="?????", tag="WHO IS THIS HUGE GUY?!", color=(120, 70, 170),
                 scene="HARD", ai_speed=3.2, aim=14, predict=True, tricky=0.5,
                 max=6.6, speed_up=1.085, r=15, art=[
        "..........KKKKKKKKKK..........",
        "........KKuuuuuuuuuuKK........",
        ".......KuuuuuuuuuuuuuuK.......",
        "......KuuuuUUUUUUUUuuuuK......",
        "......KuuuUkkkkkkkkUuuuK......",
        ".....KuuuUkkkkkkkkkkUuuuK.....",
        ".....KuuuUkkYYkkYYkkUuuuK.....",
        ".....KuuuUkkkkkkkkkkUuuuK.....",
        ".....KuuuUkkkkkkkkkkUuuuK.....",
        "......KuuuUkkkkkkkkUuuuK......",
        "......KuuuuUUUUUUUUuuuuK......",
        "....KKKuuuuuuuuuuuuuuuuKKK....",
        "...KuuuuuuuuuuuuuuuuuuuuuuK...",
        "..KuuuuuuuuuuuuuuuuuuuuuuuuK..",
        ".KuuuuuuuuuuuuuuuuuuuuuuuuuuK.",
        ".KuuuKuuuuuuuuuuuuuuuuuuKuuuK.",
        ".KuuuKuuuuuuuppppuuuuuuuKuuuK.",
        ".KuuuKuuuuuuppppppuuuuuuKuuuK.",
        ".KuuuKuuuuuupkppkpuuuuuuKuuuK.",
        ".KuuuKuuuuuuppppppuuuuuuKuuuK.",
        ".KuuuKuuuuuupupuupuuuuuuKuuuK.",
        ".KuuuKuuuuuupupuupuuuuuuKuuuK.",
        ".KuuuKuuuuuuuuuuuuuuuuuuKuuuK.",
        ".KUUUKuuuuuuuuuuuuuuuuuuKUUUK.",
        ".KSSSKUUUUUUUUUUUUUUUUUUKSSSK.",
        ".KSSSKZZZZZZZZZZZZZZZZZZKSSSK.",
        "..KKKKZZZZZZZZZZZZZZZZZZKKKK..",
        "......KZZZZZZZZZZZZZZZZK......",
        "......KZZZZZZZKKZZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KzzzzzzK..KzzzzzzK......",
        ".....KKKKKKKKK..KKKKKKKKK.....",
                 ]),
    # ---- Chapter 2: fans who want to play you ----
    "lucia": dict(name="LUCIA", tag="YOUR BIGGEST FAN!", color=(255, 200, 60),
                  scene="EASY", ai_speed=2.1, aim=21, predict=False, tricky=0.1,
                  max=5.0, speed_up=1.06, art=[
        "......KKKKKKK.......",
        ".....KZZZZZZZKK.....",
        "....KZZzzzZZZZZK....",
        "...KZZzzZZZZZZZZK...",
        "...KZzZZZZZZZZZZK...",
        "..KZZZSSSSSSSSZZZK..",
        "..KZZSSSSSSSSSSZZK..",
        "..KZZSZZSSSSZZSZZK..",
        "..KZZSSkSSSSkSSZZK..",
        "..KZZSSkSSSSkSSZZK..",
        "..KZZSpSSSSSSpSZZK..",
        "..KZZSSSSVVSSSSZZK..",
        "..KZZKSSSSSSSSKZZK..",
        "..KZZZKKSSSSKKZZZK..",
        "..KZZKyyyyyyyyKZZK..",
        "...KKyyyyyyyyyyKK...",
        "...KyyyyyyyyyyyyK...",
        "..KyKyyyyyyyyyyKyK..",
        "..KyKyyyyWyyyyyKyK..",
        "..KyKyyyWWWyyyyKyK..",
        "..KyKyyyyWyyyyyKyK..",
        "..KyKXyyyyyyyyXKyK..",
        "..KSKXXXXXXXXXXKSK..",
        "..KSKJJJJJJJJJJKSK..",
        "...KKJJJJJJJJJJKK...",
        "....KJJJJJJJJJJK....",
        "...KJJJJJJJJJJJJK...",
        "...KDDDDDDDDDDDDK...",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "...KwwwwK..KwwwwK...",
        "...KwwwwK..KwwwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "maple": dict(name="MAPLE", tag="LOVES AIR HOCKEY", color=(90, 190, 90),
                  scene="EASY", ai_speed=2.3, aim=20, predict=False, tricky=0.15,
                  max=5.3, speed_up=1.065, art=[
        "......KKKKKKK.......",
        ".....KOOOOOOOKK.....",
        "....KOOYYYOOOOOK....",
        "...KOOYYOOOOOOOOK...",
        "...KOYOOOOOOOOOOK...",
        "..KOOOSSSSSSSSOOOK..",
        "..KOOSSSSSSSSSSOOK..",
        "..KOOSOOSSSSOOSOOK..",
        "..KOOSSkSSSSkSSOOK..",
        "..KOOSSkSSSSkSSOOK..",
        "..KOOSpSSSSSSpSOOK..",
        "..KOOSSSSVVSSSSOOK..",
        "..KOOKSSSSSSSSKOOK..",
        "..KOOOKKSSSSKKOOOK..",
        "..KOOKggggggggKOOK..",
        "...KKggggggggggKK...",
        "...KggggggggggggK...",
        "..KgKggggggggggKgK..",
        "..KgKggggFgggggKgK..",
        "..KgKgggFFFggggKgK..",
        "..KgKggggFgggggKgK..",
        "..KgKGggggggggGKgK..",
        "..KSKGGGGGGGGGGKSK..",
        "..KSKJJJJJJJJJJKSK..",
        "...KKJJJJJJJJJJKK...",
        "....KJJJJJJJJJJK....",
        "...KJJJJJJJJJJJJK...",
        "...KDDDDDDDDDDDDK...",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "...KwwwwK..KwwwwK...",
        "...KwwwwK..KwwwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "todoroki": dict(name="TODOROKI", tag="COOL AS ICE", color=(150, 210, 255),
                     scene="MEDIUM", ai_speed=2.45, aim=18, predict=True, tricky=0.2,
                     max=5.6, speed_up=1.07, art=[
        "......KKKKKK........",
        "....KKDDDDDDKK......",
        "...KDDDMMMDDDDK.....",
        "..KDDMMDDDDDDDDK....",
        "..KDDDDDDDDDDDDDK...",
        "..KDDDDDDDDDDSSDK...",
        "..KDSSSSSSSSSSSDK...",
        "..KDSDDSSSSDDSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KccccWccWcccK....",
        "..KcccccWccWccccK...",
        "..KcccccccccccccK...",
        ".KcKcccccccccccKcK..",
        ".KcKcccccccccccKcK..",
        ".KcKcccccccccccKcK..",
        ".KcKcccccccccccKcK..",
        ".KzKzccccccccczKzK..",
        ".KSKzzzzzzzzzzzKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KWWWWK..KWWWWK...",
        "...KccWWK..KccWWK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                     ]),
    "tiger": dict(name="TIGER", tag="WEARS A TIGER MASK. RAWR!", color=(240, 140, 40),
                  scene="MEDIUM", ai_speed=2.6, aim=17, predict=True, tricky=0.25,
                  max=5.8, speed_up=1.072, art=[
        "...KK......KK.......",
        "..KqqK....KqqK......",
        "..KqqqKKKKqqqK......",
        "..KqqqqqqqqqqqK.....",
        "..KqkqqqqqqkqqK.....",
        "..KqqkqqqqkqqqK.....",
        "..KqwwqqqqwwqqK.....",
        "..KqwkqqqqwkqqK.....",
        "..KkqqqqqqqqkqK.....",
        "..KqqqwwwwqqqqK.....",
        "..KqkqwkkwqkqqK.....",
        "...KqqwwwwqqqK......",
        "....KKqqqqKKK.......",
        "....KKKSSSSKKKK.....",
        "...KZZZZwZZwZZZK....",
        "..KZZZZZwZZwZZZZK...",
        "..KZZZZZZZZZZZZZK...",
        ".KZKZZZZZZZZZZZKZK..",
        ".KZKZZZZZZZZZZZKZK..",
        ".KZKZZZZZZZZZZZKZK..",
        ".KZKZZZZZZZZZZZKZK..",
        ".KqKqZZZZZZZZZqKqK..",
        ".KSKqqqqqqqqqqqKSK..",
        ".KSKKZZZZZZZZZKKSK..",
        "..KK.KZZZZZZZZK.KK..",
        ".....KZZZZZZZZK.....",
        "....KZZZZKKZZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KZZKK..KZZKK....",
        "....KKKKK..KKKKK....",
        "....KKKKK..KKKKK....",
        "...KwwwwK..KwwwwK...",
        "...KZZwwK..KZZwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "declan": dict(name="DECLAN", tag="THINKS HE'S THE BEST", color=BLUE,
                   scene="MEDIUM", ai_speed=2.75, aim=16, predict=True, tricky=0.3,
                   max=6.0, speed_up=1.075, art=[
        "......KKKKKK........",
        "....KKEEEEEEKK......",
        "...KEEEoooEEEEK.....",
        "..KEEooEEEEEEEEK....",
        "..KEEEEEEEEEEEEEK...",
        "..KEEEEEEEEEESSEK...",
        "..KESSSSSSSSSSSEK...",
        "..KESEESSSSEESSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KLLLLwLLwLLLK....",
        "..KLLLLLwLLwLLLLK...",
        "..KLLLLLLLLLLLLLK...",
        ".KLKLLLLLLLLLLLKLK..",
        ".KLKLLLLLLLLLLLKLK..",
        ".KLKLLLLLLLLLLLKLK..",
        ".KLKLLLLLLLLLLLKLK..",
        ".KMKMLLLLLLLLLMKMK..",
        ".KSKMMMMMMMMMMMKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KwwwwK..KwwwwK...",
        "...KLLwwK..KLLwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                   ]),
    "hazel": dict(name="HAZEL", tag="THE WHOLE PARK SHOOK...", color=(150, 95, 215),
                  scene="HARD", ai_speed=2.6, aim=17, predict=True, tricky=0.25,
                  max=5.9, speed_up=1.072, r=12, art=[
        "......KKKKKKK.......",
        ".....KnnnnnnnKK.....",
        "....KnnHHHnnnnnK....",
        "...KnnHHnnnnnnnnK...",
        "...KnHnnnnnnnnnnK...",
        "..KnnnSSSSSSSSnnnK..",
        "..KnnSSSSSSSSSSnnK..",
        "..KnnSnnSSSSnnSnnK..",
        "..KnnSSkSSSSkSSnnK..",
        "..KnnSSkSSSSkSSnnK..",
        "..KnnSpSSSSSSpSnnK..",
        "..KnnSSSSVVSSSSnnK..",
        "..KnnKSSSSSSSSKnnK..",
        "..KnnnKKSSSSKKnnnK..",
        "..KnnKuuuuuuuuKnnK..",
        "...KKuuuuuuuuuuKK...",
        "...KuuuuuuuuuuuuK...",
        "..KuKuuuuuuuuuuKuK..",
        "..KuKuuuupuuuuuKuK..",
        "..KuKuuupppuuuuKuK..",
        "..KuKuuuupuuuuuKuK..",
        "..KuKUuuuuuuuuUKuK..",
        "..KSKUUUUUUUUUUKSK..",
        "..KSKJJJJJJJJJJKSK..",
        "...KKJJJJJJJJJJKK...",
        "....KJJJJJJJJJJK....",
        "...KJJJJJJJJJJJJK...",
        "...KDDDDDDDDDDDDK...",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "....KIIIK..KIIIK....",
        "...KwwwwK..KwwwwK...",
        "...KwwwwK..KwwwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "max": dict(name="MAX STARR", tag="A FAMOUS PLAYER", color=YELLOW, scene="EASY",
                ai_speed=2.0, aim=20, predict=False, tricky=0.0, max=5.0, speed_up=1.06, art=[
        "......KKKKKK........",
        "....KKZZZZZZKK......",
        "...KZZZzzzZZZZK.....",
        "..KZZzzZZZZZZZZK....",
        "..KZZZZZZZZZZZZZK...",
        "..KZZZZZZZZZZSSZK...",
        "..KZSSSSSSSSSSSZK...",
        "..KSkkkkSSkkkkSSK...",
        "..KSSkkSSSSkkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KyyyywyywyyyK....",
        "..KyyyyywyywyyyyK...",
        "..KyyyyyyyyyyyyyK...",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KyKyyyyyyyyyyyKyK..",
        ".KXKXyyyyyyyyyXKXK..",
        ".KSKXXXXXXXXXXXKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KwwwwK..KwwwwK...",
        "...KyywwK..KyywwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                ]),
    # ---- Chapter 3: the stadium (made-up players) ----
    "gears": dict(name="GEARS", tag="A GENIUS IN A ROBOT SUIT", color=(200, 200, 220),
                  scene="STADIUM", ai_speed=2.6, aim=17, predict=True, tricky=0.25,
                  max=5.8, speed_up=1.072, art=[
        "......KKKKKK........",
        "....KKzzzzzzKK......",
        "...KzzzccczzzzK.....",
        "..KzzcczzzzzzzzK....",
        "..KzzzzzzzzzzzzzK...",
        "..KzzzzzzzzzzSSzK...",
        "..KzSSSSSSSSSSSzK...",
        "..KzSzzSSSSzzSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KcccccccccccK....",
        "..KcccccccccccccK...",
        "..KcccccccccccccK...",
        ".KcKcccccbbccccKcK..",
        ".KcKcccccbbccccKcK..",
        ".KcKcccccccccccKcK..",
        ".KcKcccccccccccKcK..",
        ".KzKzccccccccczKzK..",
        ".KSKzzzzzzzzzzzKSK..",
        ".KSKKzzzzzzzzzKKSK..",
        "..KK.KzzzzzzzzK.KK..",
        ".....KzzzzzzzzK.....",
        "....KzzzzKKzzzzK....",
        "....KzzzK..KzzzK....",
        "....KzzzK..KzzzK....",
        "....KzzKK..KzzKK....",
        "....KzzKK..KzzKK....",
        "....KzzKK..KzzKK....",
        "....KzzKK..KzzKK....",
        "....KzzKK..KzzKK....",
        "....KKKKK..KKKKK....",
        "....KKKKK..KKKKK....",
        "...KccccK..KccccK...",
        "...KccccK..KccccK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "blitz": dict(name="BLITZ", tag="THE FASTEST PLAYER ALIVE", color=(215, 60, 60),
                  scene="STADIUM", ai_speed=2.77, aim=16.5, predict=True, tricky=0.32,
                  max=6.05, speed_up=1.075, art=[
        "......KKKKKK........",
        "....KKFFFFFFKK......",
        "...KFFFWWWFFFFK.....",
        "..KFFWWFFFFFFFFK....",
        "..KFFFFFFFFFFFFFK...",
        "..KFFFFFFFFFFSSFK...",
        "..KFSSSSSSSSSSSFK...",
        "..KFSFFSSSSFFSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KFFFFwFFwFFFK....",
        "..KFFFFFwFFwFFFFK...",
        "..KFFFFFFFFFFFFFK...",
        ".KFKFFFFWWWFFFFKFK..",
        ".KFKFFFFFWFFFFFKFK..",
        ".KFKFFFFWWWFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KfKfFFFFFFFFFfKfK..",
        ".KSKfffffffffffKSK..",
        ".KSKKcccccccccKKSK..",
        "..KK.KccccccccK.KK..",
        ".....KccccccccK.....",
        "....KccccKKccccK....",
        "....KcccK..KcccK....",
        "....KcccK..KcccK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KzzzK..KzzzK....",
        "....KzzzK..KzzzK....",
        "...KwwwwK..KwwwwK...",
        "...KFFwwK..KFFwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "rob": dict(name="ROCKET ARM ROB", short="ROB", tag="HUGE THROWING ARM", color=BLUE,
                scene="STADIUM", ai_speed=2.9, aim=15.5, predict=True, tricky=0.38,
                max=6.2, speed_up=1.078, art=[
        "......KKKKKK........",
        "....KKLLLLLLKK......",
        "...KLLLWWWLLLLK.....",
        "..KLLWWLLLLLLLLK....",
        "..KLLLLLLLLLLLLLK...",
        "..KLLLLLLLLLLSSLK...",
        "..KLSSSSSSSSSSSLK...",
        "..KLSLLSSSSLLSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KLLLLwLLwLLLK....",
        "..KLLLLLwLLwLLLLK...",
        "..KLLLLLLLLLLLLLK...",
        ".KLKLLLLWWWLLLLKLK..",
        ".KLKLLLLWLLLLLLKLK..",
        ".KLKLLLLWWWLLLLKLK..",
        ".KLKLLLLLLLLLLLKLK..",
        ".KMKMLLLLLLLLLMKMK..",
        ".KSKMMMMMMMMMMMKSK..",
        ".KSKKyyyyyyyyyKKSK..",
        "..KK.KyyyyyyyyK.KK..",
        ".....KyyyyyyyyK.....",
        "....KyyyyKKyyyyK....",
        "....KyyyK..KyyyK....",
        "....KyyyK..KyyyK....",
        "....KyyXK..KyyXK....",
        "....KyyXK..KyyXK....",
        "....KyyXK..KyyXK....",
        "....KyyXK..KyyXK....",
        "....KyyXK..KyyXK....",
        "....KXXXK..KXXXK....",
        "....KXXXK..KXXXK....",
        "...KwwwwK..KwwwwK...",
        "...KLLwwK..KLLwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                ]),
    "joe": dict(name="TOE SUCKING JOE", short="JOE", tag="OLD, WISE, AND NO SHOES. EVER.",
                color=(190, 140, 90), scene="STADIUM", ai_speed=3.0, aim=15, predict=True,
                tricky=0.42, max=6.35, speed_up=1.08, art=[
        "......KKKKKK........",
        "....KKSSSSSSKK......",
        "...KSSSWWSSSSSK.....",
        "..KcSSWSSSSSSSSK....",
        "..KccSSSSSSSSSccK...",
        "..KccTTSSSSTTSccK...",
        "..KcSSSSSSSSSSScK...",
        "..KcScccSSSccSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSTSkSSSSSkSTSK...",
        "..KSSSSWWWWWSSSSK...",
        "..KSTSSSVVVSSTSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KnnnnwnnwnnnK....",
        "..KnnnnnwnnwnnnnK...",
        "..KnnnnnnnnnnnnnK...",
        ".KnKnnnnnnnnnnnKnK..",
        ".KnKnnnnnnnnnnnKnK..",
        ".KnKnnnnnnnnnnnKnK..",
        ".KnKnnnnnnnnnnnKnK..",
        ".KNKNnnnnnnnnnNKNK..",
        ".KSKNNNNNNNNNNNKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KSSSSK..KSSSSK...",
        "...KSTSTK..KSTSTK...",
        "...KSSSSK..KSSSSK...",
        "...KKKKKK..KKKKKK...",
                ]),
    "kai": dict(name="CATCH-EM KAI", short="KAI", tag="CATCHES EVERYTHING", color=(170, 110, 230),
                scene="STADIUM", ai_speed=3.2, aim=14, predict=True, tricky=0.48,
                max=6.6, speed_up=1.085, art=[
        "......KKKKKK........",
        "....KKZZZZZZKK......",
        "...KZZZzzzZZZZK.....",
        "..KZZzzZZZZZZZZK....",
        "..KZZZZZZZZZZZZZK...",
        "..KZZZZZZZZZZSSZK...",
        "..KZSSSSSSSSSSSZK...",
        "..KZSZZSSSSZZSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KuuuuwuuwuuuK....",
        "..KuuuuuwuuwuuuuK...",
        "..KuuuuuuuuuuuuuK...",
        ".KuKuuuuWWWuuuuKuK..",
        ".KuKuuuuuuWuuuuKuK..",
        ".KuKuuuuuWuuuuuKuK..",
        ".KuKuuuuuuuuuuuKuK..",
        ".KUKUuuuuuuuuuUKUK..",
        ".KSKUUUUUUUUUUUKSK..",
        ".KSKKcccccccccKKSK..",
        "..KK.KccccccccK.KK..",
        ".....KccccccccK.....",
        "....KccccKKccccK....",
        "....KcccK..KcccK....",
        "....KcccK..KcccK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KcczK..KcczK....",
        "....KzzzK..KzzzK....",
        "....KzzzK..KzzzK....",
        "...KwwwwK..KwwwwK...",
        "...KuuwwK..KuuwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
                ]),
    "chicken": dict(name="FRICKIN CHICKEN", short="CHICKEN", tag="TINY... BUT FAST!",
                    color=(245, 245, 245), scene="STADIUM", ai_speed=4.0, aim=9, predict=True,
                    tricky=0.62, max=7.1, speed_up=1.09, r=10, art=[
        "....RR......",
        "...RRRR.....",
        "..KWWWWK....",
        ".KWWkWWWK...",
        ".KWWWWWWKoo.",
        ".KWWWWWWWoo.",
        "..KWWWWWRK..",
        "..KWWWWWWWK.",
        ".KWWWWWWWWWK",
        ".KWcWWWWWcWK",
        ".KWWccccWWK.",
        "..KKWWWWKK..",
        "....y..y....",
        "...yy..yy...",
                    ]),
    "dj": dict(name="DJ MEGAPHONE", tag="THE ANNOUNCER", color=PINK, scene="STADIUM",
               ai_speed=2.0, aim=20, predict=False, tricky=0.0, max=5.0, speed_up=1.06, art=[
        "......KKKKKK........",
        "....KKyyyyyyKK......",
        "...KyyyWWWyyyyK.....",
        "..KyyWWyyyyyyyyK....",
        "..KyyyyyyyyyyyyyK...",
        "..kkkkkkkkkkkkkkk...",
        ".kkySSSSSSSSSSSykk..",
        ".kkySyySSSSyySSSkk..",
        ".kkSSSkSSSSSkSSSkk..",
        ".kkSSSkSSSSSkSSSkk..",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KppppwppwpppK....",
        "..KpppppwppwppppK...",
        "..KpppppppppppppK...",
        ".KpKpppppppppppKpK..",
        ".KpKpppppppppppKpK..",
        ".KpKpppppppppppKpK..",
        ".KpKpppppppppppKpK..",
        ".KQKQpppppppppQKQK..",
        ".KSKQQQQQQQQQQQKSK..",
        ".KSKKJJJJJJJJJKKSK..",
        "..KK.KJJJJJJJJK.KK..",
        ".....KJJJJJJJJK.....",
        "....KJJJJKKJJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJJK..KJJJK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KJJDK..KJJDK....",
        "....KDDDK..KDDDK....",
        "....KDDDK..KDDDK....",
        "...KwwwwK..KwwwwK...",
        "...KppwwK..KppwwK...",
        "...KccccK..KccccK...",
        "...KKKKKK..KKKKKK...",
               ]),
}
OPPONENTS.update({
    "yeti": dict(name="THE YETI", short="YETI", tag="KING OF THE SNOWY MOUNTAIN",
                 color=(150, 210, 255), scene="SNOW", ai_speed=3.0, aim=15, predict=True,
                 tricky=0.4, max=6.3, speed_up=1.08, r=12, art=[
        "....KcK.KKKK.KcK....",
        "....KKwwwwwwKK......",
        "...KwwwcccwwwwK.....",
        "..KwwccwwwwwwwwK....",
        "..KwwwwwwwwwwwwwK...",
        "..KwwwwwwwwwwbbwK...",
        "..KwbbbbbbbbbbbwK...",
        "..KwbwwbbbbwwbbbK...",
        "..KbbbkbbbbbkbbbK...",
        "..KbbbkbbbbbkbbbK...",
        "..KbbbbbbBbbbbbbK...",
        "..KbbbbbkkkbbbbbK...",
        "...KBbbbbbbbbbBK....",
        "....KKKccccKKKK.....",
        "...KwwwcwwwwwwcK....",
        "..KcwwwwwwcwwwwwK...",
        "..KwwwcwwwwwwcwwK...",
        ".KcKwwwwwwwwwwwKcK..",
        ".KwKwcwwwwwwcwwKwK..",
        ".KwKwwwwcwwwwwwKwK..",
        ".KwKcwwwwwwcwwwKwK..",
        ".KcKcwwcwwwwwwcKcK..",
        ".KcKcccccccccccKcK..",
        ".KcKKwcwwwwwwcKKcK..",
        "..KK.KwwwcwwwwK.KK..",
        ".....KwwwwwwcwK.....",
        "....KwwwcKKwwwwK....",
        "....KwwwK..KwwwK....",
        "....KwwcK..KwwcK....",
        "....KwwcK..KwwcK....",
        "....KwccK..KwccK....",
        "....KwwcK..KwwcK....",
        "....KcwcK..KcwcK....",
        "....KwwcK..KwwcK....",
        "....KcccK..KcccK....",
        "....KcccK..KcccK....",
        "...KccccK..KccccK...",
        "...KccccK..KccccK...",
        "...KwwwwK..KwwwwK...",
        "...KKKKKK..KKKKKK...",
                 ]),
    "sunny": dict(name="SURFER SUNNY", short="SUNNY", tag="SHE RIDES THE BIGGEST WAVES",
                  color=(255, 220, 90), scene="BEACH", ai_speed=3.15, aim=14.5, predict=True,
                  tricky=0.44, max=6.45, speed_up=1.082, art=[
        "......KKKKKK........",
        "....KKYYYYYYKK......",
        "...KYYYOOOYYYYK.....",
        "..KYYOOYYYYYYYYK....",
        "..KYYYYYYYYYYYYYK...",
        "..KYYYYYYYYYYSSYK...",
        "..KYSSSSSSSSSSSYK...",
        "..KYSYYSSSSYYSSSK...",
        "..KSkkkkkkkkkkSSK...",
        "..KSSkkSSSSkkSSSK...",
        ".YYSSSSSSTSSSSSSKY..",
        ".YYSSSSSVVVSSSSSKY..",
        ".Y.KTSSSSSSSSSTK.Y..",
        ".Y..KKKSSSSKKKK..Y..",
        ".Y.KqqqqwqqwqqqK.Y..",
        ".YYqqqqqwqqwqqqqKY..",
        ".YYqqqqqqqqqqqqqKY..",
        ".KqKqqqqqyyqqqqKqK..",
        ".KqKqqqqqyyqqqqKqK..",
        ".KqKqqqqqqqqqqqKqK..",
        ".KqKqqqqqqqqqqqKqK..",
        ".KXKXqqqqqqqqqXKXK..",
        ".KSKXXXXXXXXXXXKSK..",
        ".KSKKLLLLLLLLLKKSK..",
        "..KK.KLLLLLLLLK.KK..",
        ".....KLLLLLLLLK.....",
        "....KLLLLKKLLLLK....",
        "....KLLLK..KLLLK....",
        "....KLLLK..KLLLK....",
        "....KLLMK..KLLMK....",
        "....KSSTK..KSSTK....",
        "....KSSTK..KSSTK....",
        "....KSSTK..KSSTK....",
        "....KSSTK..KSSTK....",
        "....KTTTK..KTTTK....",
        "....KTTTK..KTTTK....",
        "...KyyyyK..KyyyyK...",
        "...KooyyK..KooyyK...",
        "...KyyyyK..KyyyyK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "larry": dict(name="LAVA LARRY", short="LARRY", tag="HIS PADDLE IS ON FIRE!",
                  color=(255, 120, 40), scene="VOLCANO", ai_speed=3.3, aim=13.5, predict=True,
                  tricky=0.48, max=6.6, speed_up=1.084, art=[
        "....K.KyK.KyK.......",
        "....KKrrrrrrKK......",
        "...KrrrooorrrrK.....",
        "..KrroorrrrrrrrK....",
        "..KrrrrrrrrrrrrrK...",
        "..KrrrrrrrrrrSSrK...",
        "..KrSSSSSSSSSSSrK...",
        "..KrSrrSSSSrrSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSkSSSSSkSSSK...",
        "..KSSSSSSTSSSSSSK...",
        "..KSSSSSVVVSSSSSK...",
        "...KTSSSSSSSSSTK....",
        "....KKKSSSSKKKK.....",
        "...KFFFFwFFwFFFK....",
        "..KFFFFFwFFwFFFFK...",
        "..KFFFFFFFoFFFFFK...",
        ".KFKFFFFFoFFFFFKFK..",
        ".KFKFFFFFyoFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KFKFFFFFFFFFFFKFK..",
        ".KfKfFFFFFFFFFfKfK..",
        ".KSKfffffffffffKSK..",
        ".KSKKZZZZZZZZZKKSK..",
        "..KK.KZZZZZZZZK.KK..",
        ".....KZZZZZZZZK.....",
        "....KZZZZKKZZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZZK..KZZZK....",
        "....KZZzK..KZZzK....",
        "....KZZzK..KZZzK....",
        "....KZZzK..KZZzK....",
        "....KZZzK..KZZzK....",
        "....KZZzK..KZZzK....",
        "....KzzzK..KzzzK....",
        "....KzzzK..KzzzK....",
        "...KkkkkK..KkkkkK...",
        "...KrrkkK..KrrkkK...",
        "...KZZZZK..KZZZZK...",
        "...KKKKKK..KKKKKK...",
                  ]),
    "ace": dict(name="ASTRO ACE", short="ACE", tag="THE FIRST PLAYER IN SPACE",
                color=(150, 210, 255), scene="MOON", ai_speed=3.45, aim=12.5, predict=True,
                tricky=0.52, max=6.8, speed_up=1.086, art=[
        "........KbK.........",
        "....KKwwwwwwKK......",
        "...KwwwcccwwwwK.....",
        "..KwwccwwwwwwwwK....",
        "..KwwwwwwwwwwwwwK...",
        "..KwwwwwwwwwwBBwK...",
        "..KwBBBBBBBBBBBwK...",
        "..KwBwwBBBBwwBBBK...",
        "..KBBBbBBBBBbBBBK...",
        "..KBBBbBBBBBbBBBK...",
        "..KBBBBBBBBBBBBBK...",
        "..KBBBBBBBBBBBBBK...",
        "...KBBBBBBBBBBBK....",
        "....KKKqqqqKKKK.....",
        "...KwwwwwwwwwwwK....",
        "..KwwwwwwwwwwwwwK...",
        "..KwwwwwwwwwwwwwK...",
        ".KwKwwwwwwwLLwwKwK..",
        ".KwKwwwwwwwLrwwKwK..",
        ".KwKwwwwwwwwwwwKwK..",
        ".KwKwwwwwwwwwwwKwK..",
        ".KqKqwwwwwwwwwqKqK..",
        ".KqKqqqqqqqqqqqKqK..",
        ".KqKKwwwwwwwwwKKqK..",
        "..KK.KwwwwwwwwK.KK..",
        ".....KwwwwwwwwK.....",
        "....KwwwwKKwwwwK....",
        "....KwwwK..KwwwK....",
        "....KwwwK..KwwwK....",
        "....KwwcK..KwwcK....",
        "....KwwcK..KwwcK....",
        "....KwwcK..KwwcK....",
        "....KwwcK..KwwcK....",
        "....KwwcK..KwwcK....",
        "....KcccK..KcccK....",
        "....KcccK..KcccK....",
        "...KzzzzK..KzzzzK...",
        "...KzzzzK..KzzzzK...",
        "...KZZZZK..KZZZZK...",
        "...KKKKKK..KKKKKK...",
                ]),
})
# Max Starr is the champion of the whole world (the final boss of Chapter 4)
OPPONENTS["max"].update(tag="CHAMPION OF THE WHOLE WORLD", scene="MOON", ai_speed=3.8, aim=10.5,
                        predict=True, tricky=0.58, max=7.0, speed_up=1.088, r=12)
OPPONENTS.update({
    "bolt": dict(name="BOLT", short="BOLT", tag="OCTO'S ROBOT GUARD", color=(150, 210, 255),
                 scene="FACTORY", ai_speed=3.4, aim=13, predict=True, tricky=0.48, max=6.7,
                 speed_up=1.085, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......y......y......",
        ".....KyK....KyK.....",
        "......K......K......",
        "......K......K......",
        "....KKKKKKKKKKKK....",
        "...KccccccccccccK...",
        "..KccccKKKKKKccccK..",
        "..KcccKbbbbbbKcccK..",
        "..KcccKbBBBBbKcccK..",
        "..KcccKbBkkBbKcccK..",
        "..KcccKbBkkBbKcccK..",
        "..KcccKbBBBBbKcccK..",
        "..KcccKbbbbbbKcccK..",
        "..KccccKKKKKKccccK..",
        "..KccccccccccccccK..",
        "..KczKzKzKzKzKzzcK..",
        "..KccccccccccccccK..",
        "...KccccccccccccK...",
        "KK..KKKKKKKKKKKK..KK",
        "KzK..KzzzzzzzzK..KzK",
        "KzzKKzzrrzzrrzzKKzzK",
        ".KzzzzzzzzzzzzzzzzK.",
        "..KKKKzzzzzzzzKKKK..",
        "......KzzzzzzK......",
        ".......KzzzzK.......",
        "......KZZZZZZK......",
        ".....KZZzZZzZZK.....",
        ".....KZzZZZZzZK.....",
        ".....KZZzZZzZZK.....",
        "......KZZZZZZK......",
        ".......KKKKKK.......",
                 ]),
    "sparky": dict(name="SPARKY", short="SPARKY", tag="FULL OF ELECTRICITY! BZZZT!",
                   color=(255, 220, 90), scene="POWER", ai_speed=3.6, aim=12, predict=True,
                   tricky=0.53, max=6.9, speed_up=1.087, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "..........Ky........",
        ".........Kyy........",
        "........Kyy.........",
        ".......KyyyyyK......",
        "..........yyK.......",
        ".........yyK........",
        "........yK..........",
        "......KKKKKKKK......",
        ".....KooooooooK.....",
        ".....KorrooorrK.....",
        ".....KorrooorrK.....",
        ".....KooooooooK.....",
        ".....KoKKKKKKoK.....",
        ".....KooooooooK.....",
        "......KKKKKKKK......",
        "........KzzK........",
        "...KK.KKKKKKKK.KK...",
        "..KyyKKooooooKKyyK..",
        "..KyK.KoyyyyoK.KyK..",
        "..KyK.KoyKKyoK.KyK..",
        "..KyK.KoyyyyoK.KyK..",
        "..KK..KooooooK..KK..",
        "......KKKKKKKK......",
        ".......Kz..zK.......",
        "......Kz....zK......",
        ".......Kz..zK.......",
        "......Kz....zK......",
        ".......Kz..zK.......",
        "......Kz....zK......",
        ".......Kz..zK.......",
        "......Kz....zK......",
        ".....KKKK..KKKK.....",
        ".....KZZK..KZZK.....",
                   ]),
    "shark": dict(name="ROBO-SHARK", short="SHARK", tag="CHOMP CHOMP!", color=(70, 140, 230),
                  scene="LAB", ai_speed=3.8, aim=11, predict=True, tricky=0.57, max=7.0,
                  speed_up=1.089, r=12, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "........K...........",
        ".......KLK..........",
        "......KLLLK.........",
        ".....KLLLLLK........",
        "....KKLLLLLLKK......",
        "...KLLLLLLLLLLKK....",
        "..KLLLLLLLLLLLLLK...",
        "..KLLLLKKLLLLLLLLK..",
        "..KLLLKrrKLLLLLLLK..",
        "..KLLLLKKLLLLLLLLLK.",
        "..KLLLLLLLLLLLLLLLK.",
        "..KwwwwwwwwwwwwwwwK.",
        "..KwkwkwkwkwkwkwkwK.",
        "..KKKKKKKKKKKKKKKKK.",
        "..KwkwkwkwkwkwkwkwK.",
        "..KwwwwwwwwwwwwwwwK.",
        "KKKLLLLLLLLLLLLLLLKK",
        "KLLKLLLwwwwwwLLLLKLK",
        ".KLKLLwwzzzzwwLLLKLK",
        "..KKLLwwzzzzwwLLLKK.",
        "...KLLwwwwwwwwLLLK..",
        "...KLLLwwwwwwLLLLK..",
        "....KLLLLLLLLLLLK...",
        ".....KLLLLLLLLLK....",
        "......KLLLLLLLK.....",
        ".......KLLLLLK......",
        "........KLLLK.......",
        "........KLLLK.......",
        ".......KLLLLLK......",
        "......KLLKKKLLK.....",
        ".....KLLK...KLLK....",
        "....KKKK.....KKKK...",
                  ]),
    "octobot": dict(name="OCTO-BOT 3000", short="OCTO-BOT", tag="OCTO IN A GIANT ROBOT!",
                    color=(230, 50, 50), scene="THRONE", ai_speed=3.9, aim=10, predict=True,
                    tricky=0.6, max=7.1, speed_up=1.09, r=16, art=[
        "..........KKKKrKKKKK..........",
        "........KKccccccccccKK........",
        ".......KccccccccccccccK.......",
        "......KcccczzzzzzzzccccK......",
        "......KccczZZZZZZZZzcccK......",
        ".....KccczZZZZZZZZZZzcccK.....",
        ".....KccczZZrrZZrrZZzcccK.....",
        ".....KccczZZZZZZZZZZzcccK.....",
        ".....KccczZZZZZZZZZZzcccK.....",
        "......KccczZZZZZZZZzcccK......",
        "......KcccczzzzzzzzccccK......",
        "....KKKccccccccccccccccKKK....",
        "...KccccccccccccccccccccccK...",
        "..KccccccccccccccccccccccccK..",
        ".KcczcccccccccccccccccccczccK.",
        ".KcccKccccccccccccccccccKcccK.",
        ".KcccKcccccccrrrrcccccccKcccK.",
        ".KcccKccccccrrrrrrccccccKcccK.",
        ".KcczKccccccrZrrZrccccccKzccK.",
        ".KcccKccccccrrrrrrccccccKcccK.",
        ".KcccKccccccrcrccrccccccKcccK.",
        ".KcccKccccccrcrccrccccccKcccK.",
        ".KcczKccccccccccccccccccKzccK.",
        ".KzzzKccccccccccccccccccKzzzK.",
        ".KcccKzzzzzzzzzzzzzzzzzzKcccK.",
        ".KcccKZZZZZZZZZZZZZZZZZZKcccK.",
        "..KKKKZZZZZZZZZZZZZZZZZZKKKK..",
        "......KZZZZZZZZZZZZZZZZK......",
        "......KZZZZZZZKKZZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KZZZZZZK..KZZZZZZK......",
        "......KzzzzzzK..KzzzzzzK......",
        ".....KKKKKKKKK..KKKKKKKKK.....",
                    ]),
})
# Chapter 6: 30 years later, you play as Emily's or Rod's kid
HEROES.update({
    "olive": dict(name="OLIVE", color=(90, 190, 90), art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        "..KK.KEEEEEEEK.KK...",
        ".KgGKEEXXEEEEEKGgK..",
        ".KGgKEXEEEEEEEKgGK..",
        "..KEEESSSSSSSEEEK...",
        "..KEESSSSSSSSSSEK...",
        "..KEESkSSSSSkSSEK...",
        "..KEESkSSSSSkSSEK...",
        "..KEESpSSSSSSpSEK...",
        "..KEEESSSRRSSSEEK...",
        "..KEE.KSSSSSSK.EEK..",
        "..KE...KKSSKK...EK..",
        ".......KggggK.......",
        ".....KKggggggKK.....",
        "....KSKggwwggKSK....",
        "....KSKggwwggKSK....",
        "....KSKggggggKSK....",
        "....KKggggggggKK....",
        "....KggggggggggK....",
        "...KggggggggggggK...",
        "...KKKKKKKKKKKKKK...",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        ".....KrrrK.KrrrK....",
        ".....KKKKK.KKKKK....",
    ]),
    "jeffey": dict(name="JEFFEY", color=(255, 150, 60), art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        "....KKMMMMMMMKK.....",
        "...KMMMMMMMMMMMK....",
        "..KYKMMMMMMMMMKYK...",
        "..KYYSSSSSSSSSYYK...",
        "..KYSSSSSSSSSSSYK...",
        "..KYSkSSSSSSkSSYK...",
        "..KYSkSSSSSSkSSYK...",
        "...KSSSSSSSSSSSK....",
        "...KSSSSkkkSSSSK....",
        "....KSSSSSSSSSK.....",
        ".....KKSSSSKK.......",
        ".......KqqqqK.......",
        ".....KKqqqqqqKK.....",
        "....KSKqqyyqqKSK....",
        "....KSKqyyyyqKSK....",
        "....KSKqqyyqqKSK....",
        "....KSKqqqqqqKSK....",
        "....KKKqqqqqqKKK....",
        ".....KLLLLLLLLK.....",
        ".....KLLLKKLLLK.....",
        ".....KLLLK.KLLLK....",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        ".....KwwwK.KwwwK....",
        ".....KKKKK.KKKKK....",
    ]),
})
KIDS = ("olive", "jeffey")
OPPONENTS.update({
    "inky": dict(name="INKY", short="INKY", tag="SHY, BUT REALLY GOOD", color=(170, 110, 230),
                 scene="BACKYARD", ai_speed=3.2, aim=14, predict=True, tricky=0.45, max=6.5,
                 speed_up=1.082, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKKK......",
        "....KKuuuuuuuuKK....",
        "...KuuuuuuuuuuuuK...",
        "..KuuuuuuuuuuuuuuK..",
        "..KuKKKKuuuKKKKuK...",
        "..KKwwkKKuKKwwkKK...",
        "..KuuuuuuuuuuuuuuK..",
        "..KuuuuuUUUUuuuuuK..",
        "...KuuuuuuuuuuuuK...",
        "....KuuuuuuuuuuK....",
        "...KuKuuKuuKuuKuK...",
        "..KuKuKuK.KuKuKuK...",
        "..KuKuKuK.KuKuKuK...",
        ".KuK.KuKuKuKuK.KuK..",
        ".KuK.KuK..KuK.KuK.Ku",
        "KuK..KuK..KuK..KuK.K",
        "KK...KK....KK...KK.K",
                 ]),
    "squirt": dict(name="SQUIRT", short="SQUIRT", tag="THE FASTEST OCTOPUS EVER", color=(70, 140, 230),
                   scene="ARCADE", ai_speed=3.6, aim=12.5, predict=True, tricky=0.5, max=6.9,
                   speed_up=1.087, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        ".....KrrrrrrrK......",
        "....KrrrrrrrrrKKK...",
        "......KKKKKKKK......",
        "....KKLLLLLLLLKK....",
        "...KLLLLLLLLLLLLK...",
        "..KLLLLLLLLLLLLLLK..",
        "..KLLLwwLLLLwwLLLK..",
        "..KLLLwkLLLLwkLLLK..",
        "..KLLLLLLLLLLLLLLK..",
        "..KLLLLLMMMMLLLLLK..",
        "...KLLLLLLLLLLLLK...",
        "....KLLLLLLLLLLK....",
        "...KLKLLKLLKLLKLK...",
        "..KLKLKLK.KLKLKLK...",
        "..KLKLKLK.KLKLKLK...",
        ".KLK.KLKLKLKLK.KLK..",
        ".KLK.KLK..KLK.KLK.KL",
        "KLK..KLK..KLK..KLK.K",
        "KK...KK....KK...KK.K",
                   ]),
    "bubbles": dict(name="BUBBLES", short="BUBBLES", tag="GIGGLY AND TRICKY", color=(255, 150, 190),
                    scene="POOL", ai_speed=3.5, aim=12, predict=True, tricky=0.56, max=6.8,
                    speed_up=1.086, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...KK..........KK...",
        "..KyyK..KK....KyyK..",
        "..KyyyKKyyKKKKyyyK..",
        "......KKKKKKKK......",
        "....KKppppppppKK....",
        "...KppppppppppppK...",
        "..KppppppppppppppK..",
        "..KpppwwppppwwpppK..",
        "..KpppwkppppwkpppK..",
        "..KppppppppppppppK..",
        "..KpppppPPPPpppppK..",
        "...KppppppppppppK...",
        "....KppppppppppK....",
        "...KpKppKppKppKpK...",
        "..KpKpKpK.KpKpKpK...",
        "..KpKpKpK.KpKpKpK...",
        ".KpK.KpKpKpKpK.KpK..",
        ".KpK.KpK..KpK.KpK.Kp",
        "KpK..KpK..KpK..KpK.K",
        "KK...KK....KK...KK.K",
                    ]),
    "octojr": dict(name="OCTO JR", short="OCTO JR", tag="THE OLDEST. LEARNED FROM DAD!",
                   color=(100, 60, 150), scene="ROOFTOP", ai_speed=4.0, aim=9.5, predict=True,
                   tricky=0.62, max=7.2, speed_up=1.09, r=13, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......K.K..K.K......",
        "......KyKKKyKK......",
        "......KyyyyyyK......",
        "......KKKKKKKK......",
        "....KKUUUUUUUUKK....",
        "...KUUUUUUUUUUUUK...",
        "..KUUUUUUUUUUUUUUK..",
        "..KUUKKKKKUKKKKKUK..",
        "..KUUKkkkKKKkkkKUK..",
        "..KUUUUUUUUUUUUUUK..",
        "..KUUUUUIIIIUUUUUK..",
        "...KUUUUUUUUUUUUK...",
        "....KUUUUUUUUUUK....",
        "...KUKUUKUUKUUKUK...",
        "..KUKUKUK.KUKUKUK...",
        "..KUKUKUK.KUKUKUK...",
        ".KUK.KUKUKUKUK.KUK..",
        ".KUK.KUK..KUK.KUK.KU",
        "KUK..KUK..KUK..KUK.K",
        "KK...KK....KK...KK.K",
                   ]),
})
OPPONENTS.update({
    "marsh": dict(name="MARSHMALLOW MO", short="MO", tag="SOFT, FLUFFY AND SNEAKY", color=(245, 240, 250),
               scene="CANDY", ai_speed=3.6, aim=12, predict=True, tricky=0.5, max=6.8,
               speed_up=1.085, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKKK......",
        "....KKwwwwwwwwKK....",
        "...KwwwwwwwwwwwwK...",
        "..KwwwwwwwwwwwwwwK..",
        "..KwwKKKwwwwKKKwwK..",
        ".KwwKbkKwwwwKbkKwwK.",
        ".KwwKkkKwwwwKkkKwwK.",
        ".KwwwwwwwwwwwwwwwwK.",
        ".KwwwwppppppppwwwwK.",
        ".KwwwwwpwwwwpwwwwwK.",
        ".KwwwwwwppppwwwwwwK.",
        ".KwwwwwwwwwwwwwwwwK.",
        "..KwwwwwwwwwwwwwwK..",
        "..KcwwwwwwwwwwwwcK..",
        "...KccccccccccccK...",
        "....KKccccccccKK....",
        "....KcccK..KcccK....",
        "....KKKKK..KKKKK....",
    ]),
    "gummy": dict(name="GUMMY", tag="SQUISHY AND SPEEDY", color=(230, 60, 70),
               scene="CANDY", ai_speed=3.7, aim=11.5, predict=True, tricky=0.52, max=6.9,
               speed_up=1.086, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "........KK..........",
        ".......KgGK.........",
        "......KKKKKKKK......",
        "....KKrrrrrrrrKK....",
        "...KrrrrrrrrrrrrK...",
        "..KrrrrrrrrrrrrrrK..",
        "..KrrKKKrrrrKKKrrK..",
        ".KrrKwkKrrrrKwkKrrK.",
        ".KrrKkkKrrrrKkkKrrK.",
        ".KrrrrrrrrrrrrrrrrK.",
        ".KrrrrkkkkkkkkrrrrK.",
        ".KrrrrrkwwwwkrrrrrK.",
        ".KrrrrrrkkkkrrrrrrK.",
        ".KrrrrrrrrrrrrrrrrK.",
        "..KrrrrrrrrrrrrrrK..",
        "..KfrrrrrrrrrrrrfK..",
        "...KffffffffffffK...",
        "....KKffffffffKK....",
        "....KfffK..KfffK....",
        "....KKKKK..KKKKK....",
    ]),
    "cookie": dict(name="COOKIE CRUMB", short="COOKIE", tag="NEVER CRUMBLES", color=(170, 110, 60),
               scene="CANDY", ai_speed=3.8, aim=11, predict=True, tricky=0.55, max=7.0,
               speed_up=1.087, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKKK......",
        "....KKnnnnnnnnKK....",
        "...KnnnnnnnnnnnnK...",
        "..KnnnnnnnnnnnnnnK..",
        "..KnnKKKnnnnKKKnnK..",
        ".KnnKwkKnnnnKwkKnnK.",
        ".KnnKkkKnnnnKkkKnnK.",
        ".KnNnnNnnnnnnnnnnnK.",
        ".KnnnnkkkkkkkknnnnK.",
        ".KnnnnnkwwwwknnnnnK.",
        ".KnNnnNnkkkknnnnnnK.",
        ".KnNnnNnnnnnnnnnnnK.",
        "..KnnnnnnnnnnnnnnK..",
        "..KNnnnnnnnnnnnnNK..",
        "...KNNNNNNNNNNNNK...",
        "....KKNNNNNNNNKK....",
        "....KNNNK..KNNNK....",
        "....KKKKK..KKKKK....",
    ]),
    "king": dict(name="KING SUGARPLUM", short="KING", tag="RULER OF THE CANDY KINGDOM", color=(240, 130, 200),
               scene="CASTLE", ai_speed=4.0, aim=10, predict=True, tricky=0.6, max=7.2,
               speed_up=1.09, r=14, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....K.K..K..K.K.....",
        "....KyKKKyKKKyK.....",
        "....KyyyyyyyyyK.....",
        "......KKKKKKKK......",
        "....KKppppppppKK....",
        "...KppppppppppppK...",
        "..KppppppppppppppK..",
        "..KppKKKppppKKKppK..",
        ".KppKwkKppppKwkKppK.",
        ".KppKkkKppppKkkKppK.",
        ".KppppppppppppppppK.",
        ".KppppkkkkkkkkppppK.",
        ".KpppppkwwwwkpppppK.",
        ".KppppppkkkkppppppK.",
        ".KppppppppppppppppK.",
        "..KppppppppppppppK..",
        "..KPppppppppppppPK..",
        "...KPPPPPPPPPPPPK...",
        "....KKPPPPPPPPKK....",
        "....KPPPK..KPPPK....",
        "....KKKKK..KKKKK....",
    ]),
    "rexjr": dict(name="REX JR", tag="SMALL DINO, BIG HITS", color=(90, 190, 90),
               scene="JUNGLE", ai_speed=3.8, aim=11, predict=True, tricky=0.55, max=7.0,
               speed_up=1.087, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...........KKKKK....",
        "..........KggggKK...",
        "..........KgwkgggK..",
        "..........KgggggggK.",
        "..........KgggKKKKK.",
        "..........KggwkwkK..",
        ".....K.K..KgggKKKK..",
        "....KyKyKKgggK......",
        "...KyKggggghhK......",
        "..KgggggggghhKK.....",
        ".KggggggggghhgK.....",
        "KgggggggggghhKK.....",
        "KgggKgggggghhK......",
        ".KK..KgggggghhK.....",
        ".....KggggggghK.....",
        ".....KggKKggKK......",
        ".....KGGK.KGGK......",
        ".....KKKK..KKKK.....",
    ]),
    "pterry": dict(name="PTERRY", tag="FLIES HIGH, SHOOTS FAST", color=(170, 120, 230),
               scene="JUNGLE", ai_speed=3.9, aim=10.5, predict=True, tricky=0.57, max=7.1,
               speed_up=1.088, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....KK.........KK...",
        "...KuuK.......KuuK..",
        "..KuuuuK.....KuuuuK.",
        ".KuuuuuuK...KuuuuuuK",
        "...........KKKKK....",
        "..........KuuuuKK...",
        "..........KuwkuuuK..",
        "..........KuuuuuuuK.",
        "..........KuuuKKKKK.",
        "..........KuuwkwkK..",
        ".....K.K..KuuuKKKK..",
        "....KuKuKKuuuK......",
        "...KuKuuuuuppK......",
        "..KuuuuuuuuppKK.....",
        ".KuuuuuuuuuppuK.....",
        "KuuuuuuuuuuppKK.....",
        "KuuuKuuuuuuppK......",
        ".KK..KuuuuuuppK.....",
        ".....KuuuuuuupK.....",
        ".....KuuKKuuKK......",
        ".....KUUK.KUUK......",
        ".....KKKK..KKKK.....",
    ]),
    "trike": dict(name="TRIKE", tag="THREE HORNS OF POWER", color=(240, 150, 50),
               scene="JUNGLE", ai_speed=4.0, aim=10, predict=True, tricky=0.6, max=7.2,
               speed_up=1.089, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...........KKKKK....",
        "..........KooooKK...",
        "..........KowkoooK..",
        "..........KoooooooK.",
        "..........KoooKKKKK.",
        "..........KoowkwkK..",
        ".....K.K..KoooKKKK..",
        "....KwKwKKoooK......",
        "...KwKoooooyyK......",
        "..KooooooooyyKK.....",
        ".KoooooooooyyoK.....",
        "KooooooooooyyKK.....",
        "KoooKooooooyyK......",
        ".KK..KooooooyyK.....",
        ".....KoooooooyK.....",
        ".....KooKKooKK......",
        ".....KXXK.KXXK......",
        ".....KKKK..KKKK.....",
    ]),
    "megarex": dict(name="MEGA REX", tag="KING OF DINO ISLAND", color=(220, 60, 50),
               scene="CAVE", ai_speed=4.1, aim=9.5, predict=True, tricky=0.63, max=7.3,
               speed_up=1.091, r=15, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...........KKKKK....",
        "..........KFFFFKK...",
        "..........KFwkFFFK..",
        "..........KFFFFFFFK.",
        "..........KFFFKKKKK.",
        "..........KFFwkwkK..",
        ".....K.K..KFFFKKKK..",
        "....KkKkKKFFFK......",
        "...KkKFFFFFyyK......",
        "..KFFFFFFFFyyKK.....",
        ".KFFFFFFFFFyyFK.....",
        "KFFFFFFFFFFyyKK.....",
        "KFFFKFFFFFFyyK......",
        ".KK..KFFFFFFyyK.....",
        ".....KFFFFFFFyK.....",
        ".....KFFKKFFKK......",
        ".....KffK.KffK......",
        ".....KKKK..KKKK.....",
    ]),
    "scout": dict(name="SCOUT", tag="THE CAMP LEADER", color=(80, 170, 80),
               scene="CAMP", ai_speed=3.9, aim=10.5, predict=True, tricky=0.57, max=7.1,
               speed_up=1.088, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        "....KKGGGGGGGKK.....",
        "...KGGGGGGGGGGGK....",
        "..KNKGGGGGGGGGKNK...",
        "..KNNSSSSSSSSSNNK...",
        "..KNSSSSSSSSSSSNK...",
        "..KNSkSSSSSSkSSNK...",
        "..KNSkSSSSSSkSSNK...",
        "...KSSSSSSSSSSSK....",
        "...KSSSSkkkSSSSK....",
        "....KSSSSSSSSSK.....",
        ".....KKSSSSKK.......",
        ".......KggggK.......",
        ".....KKggggggKK.....",
        "....KSKggYYggKSK....",
        "....KSKgYYYYgKSK....",
        "....KSKggYYggKSK....",
        "....KSKggggggKSK....",
        "....KKKggggggKKK....",
        ".....KnnnnnnnnK.....",
        ".....KnnnKKnnnK.....",
        ".....KnnnK.KnnnK....",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        ".....KwwwK.KwwwK....",
        ".....KKKKK.KKKKK....",
    ]),
    "froggy": dict(name="FROGGY", tag="THE LAKE CHAMP", color=(80, 200, 90),
               scene="CAMP", ai_speed=4.0, aim=10, predict=True, tricky=0.6, max=7.2,
               speed_up=1.089, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...KKKK......KKKK...",
        "..KwwkK......KwwkK..",
        "..KwwwK......KwwwK..",
        "......KKKKKKKK......",
        "....KKggggggggKK....",
        "...KggggggggggggK...",
        "..KggggggggggggggK..",
        "..KggKKKggggKKKggK..",
        ".KggKwkKggggKwkKggK.",
        ".KggKkkKggggKkkKggK.",
        ".KggggggggggggggggK.",
        ".KggggrrrrrrrrggggK.",
        ".KgggggrwwwwrgggggK.",
        ".KggggggrrrrggggggK.",
        ".KggggggggggggggggK.",
        "..KggggggggggggggK..",
        "..KGggggggggggggGK..",
        "...KGGGGGGGGGGGGK...",
        "....KKGGGGGGGGKK....",
        "....KGGGK..KGGGK....",
        "....KKKKK..KKKKK....",
    ]),
    "lolli": dict(name="LOLLI", tag="PRACTICED ALL SUMMER", color=(255, 130, 190),
               scene="CAMP", ai_speed=4.1, aim=9.5, predict=True, tricky=0.62, max=7.3,
               speed_up=1.09, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        "..KK.KPPPPPPPK.KK...",
        ".KuUKPPQQPPPPPKUuK..",
        ".KUuKPQPPPPPPPKuUK..",
        "..KPPPSSSSSSSPPPK...",
        "..KPPSSSSSSSSSSPK...",
        "..KPPSkSSSSSkSSPK...",
        "..KPPSkSSSSSkSSPK...",
        "..KPPSpSSSSSSpSPK...",
        "..KPPPSSSRRSSSPPK...",
        "..KPP.KSSSSSSK.PPK..",
        "..KP...KKSSKK...PK..",
        ".......KuuuuK.......",
        ".....KKuuuuuuKK.....",
        "....KSKuuwwuuKSK....",
        "....KSKuuwwuuKSK....",
        "....KSKuuuuuuKSK....",
        "....KKuuuuuuuuKK....",
        "....KuuuuuuuuuuK....",
        "...KuuuuuuuuuuuuK...",
        "...KKKKKKKKKKKKKK...",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        ".....KpppK.KpppK....",
        ".....KKKKK.KKKKK....",
    ]),
    "carl": dict(name="CAMPFIRE CARL", short="CARL", tag="HOT HOT HOT!", color=(255, 140, 40),
               scene="CAMPFIRE", ai_speed=4.2, aim=9, predict=True, tricky=0.65, max=7.4,
               speed_up=1.092, r=14, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "........y...........",
        "......KyyK..y.......",
        ".....KyooyKyyK......",
        "....KyorroyooyK.....",
        "......KKKKKKKK......",
        "....KKooooooooKK....",
        "...KooooooooooooK...",
        "..KooooooooooooooK..",
        "..KooKKKooooKKKooK..",
        ".KooKwkKooooKwkKooK.",
        ".KooKkkKooooKkkKooK.",
        ".KooooooooooooooooK.",
        ".KooookkkkkkkkooooK.",
        ".KoooookwwwwkoooooK.",
        ".KooooookkkkooooooK.",
        ".KooooooooooooooooK.",
        "..KooooooooooooooK..",
        "..KroooooooooooorK..",
        "...KrrrrrrrrrrrrK...",
        "....KKrrrrrrrrKK....",
        "....KrrrK..KrrrK....",
        "....KKKKK..KKKKK....",
    ]),
    "champ": dict(name="CHAMP", tag="WON THE CUP 10 TIMES", color=(230, 60, 60),
               scene="CUP", ai_speed=4.2, aim=9, predict=True, tricky=0.66, max=7.4,
               speed_up=1.092, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKK.......",
        "....KKrrrrrrrKK.....",
        "...KrrrrrrrrrrrK....",
        "..KkKrrrrrrrrrKkK...",
        "..KkkSSSSSSSSSkkK...",
        "..KkSSSSSSSSSSSkK...",
        "..KkSkSSSSSSkSSkK...",
        "..KkSkSSSSSSkSSkK...",
        "...KSSSSSSSSSSSK....",
        "...KSSSSkkkSSSSK....",
        "....KSSSSSSSSSK.....",
        ".....KKSSSSKK.......",
        ".......KwwwwK.......",
        ".....KKwwwwwwKK.....",
        "....KSKwwrrwwKSK....",
        "....KSKwrrrrwKSK....",
        "....KSKwwrrwwKSK....",
        "....KSKwwwwwwKSK....",
        "....KKKwwwwwwKKK....",
        ".....KkkkkkkkkK.....",
        ".....KkkkKKkkkK.....",
        ".....KkkkK.KkkkK....",
        "......KSSK.KSSK.....",
        "......KSSK.KSSK.....",
        ".....KwwwK.KwwwK....",
        ".....KKKKK.KKKKK....",
    ]),
    "glitch": dict(name="THE GLITCH", short="GLITCH", tag="BZZT! WANTS TO DELETE THE GAME", color=(60, 200, 200),
               scene="GLITCH", ai_speed=4.4, aim=8.5, predict=True, tricky=0.7, max=7.6,
               speed_up=1.094, r=15, art=[
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "......KKKKKKKK......",
        "....KKAAAAAAAAKK....",
        "...KAbAAAAAAAAAAK...",
        "..KAAAAAAAAAAAAAAK..",
        "..KAAKKKAAAAKKKAAK..",
        ".KAbKPkKAAAAKPkKAAK.",
        ".KAAKkkKAAAAKkkKAAK.",
        ".KAAAAAAAAAAAAAAAAK.",
        ".KAbAAkkkkkkkkAAAAK.",
        ".KAAAAAkwwwwkAAAAAK.",
        ".KAAAAAAkkkkAAAAAAK.",
        ".KAbAAAAAAAAAAAAAAK.",
        "..KAAAAAAAAAAAAAAK..",
        "..KaAAAAAAAAAAAAaK..",
        "...KaaaaaaaaaaaaK...",
        "....KKaaaaaaaaKK....",
        "....KaaaK..KaaaK....",
        "....KKKKK..KKKKK....",
    ]),
})
def _legend(key, **extra):
    """An old boss, back and stronger for the Legends League."""
    o = dict(OPPONENTS[key])
    o.update(tag="A LEGEND IS BACK!", ai_speed=o["ai_speed"] + 0.7, aim=max(8.5, o["aim"] - 3),
             tricky=min(0.7, o["tricky"] + 0.15), max=max(o["max"], 7.4),
             speed_up=max(o["speed_up"], 1.092))
    o.update(extra)
    return o


OPPONENTS.update({
    "todoroki_l": _legend("todoroki", scene="LEAGUE"),
    "chicken_l": _legend("chicken", scene="LEAGUE"),
    "king_l": _legend("king", scene="LEAGUE"),
    "max_l": _legend("max", scene="LEAGUE", tag="THE BEST... 50 YEARS AGO", ai_speed=4.3, aim=9),
    "octojr_l": _legend("octojr", scene="HALL", tag="YOUR BEST FRIEND", ai_speed=4.3, aim=9),
    "octo_l": _legend("octo", name="OCTO", scene="HALL", tag="AN OLD LEGEND", ai_speed=4.4, aim=8.5),
})
for _k in ("emily", "rod"):
    OPPONENTS["boss_" + _k] = dict(name=HEROES[_k]["name"], tag="THE BEST PLAYER EVER",
                                   color=HEROES[_k]["color"], scene="HALL", ai_speed=4.5, aim=8,
                                   predict=True, tricky=0.72, max=7.7, speed_up=1.095,
                                   art=HEROES[_k]["art"])

STORY_WIN = 3                 # story matches are first to 3
# Boss Rush: beat 5 story bosses in a row. Lose once and it's over!
RUSH_BOSSES = ["octo", "todoroki", "chicken", "max", "octobot", "octojr", "king", "megarex",
               "carl", "glitch"]
RUSH_SIZE = 5
RUSH_WIN = 1500               # coins for each boss you beat
RUSH_BONUS = 15000            # extra coins for beating all 5
# coins for finishing each chapter (once per story save)
CHAPTER_PRIZES = {1: 10000, 2: 15000, 3: 20000, 4: 25000, 5: 30000, 6: 35000,
                  7: 40000, 8: 45000, 9: 50000, 10: 100000, 11: 125000, 12: 250000}
CREDITS_CHAPTER = 5           # the big ending movie plays after this chapter
CHAPTER_PRIZE = CHAPTER_PRIZES[1]
# Chapter 1, step by step. A save slot remembers which step it is on.
STORY_STEPS = [("scene", "intro"), ("match", "robert"), ("match", "trevor"),
               ("match", "samantha"), ("match", "gary"), ("scene", "stranger"),
               ("match", "octo"), ("scene", "octo_reveal"), ("scene", "trophy")]
CHAPTERS = {
    1: STORY_STEPS,
    2: [("scene", "c2_intro"), ("match", "lucia"), ("scene", "c2_walk1"),
        ("match", "maple"), ("scene", "c2_walk2"), ("match", "todoroki"),
        ("scene", "c2_walk3"), ("match", "tiger"), ("scene", "c2_walk4"),
        ("match", "declan"), ("scene", "c2_hazel"), ("match", "hazel"),
        ("scene", "c2_reveal"), ("scene", "c2_invite")],
}
CHAPTERS[3] = [("scene", "c3_intro"), ("match", "gears"), ("scene", "c3_2"),
               ("match", "blitz"), ("scene", "c3_3"), ("match", "rob"), ("scene", "c3_4"),
               ("match", "joe"), ("scene", "c3_5"), ("match", "kai"),
               ("scene", "c3_chicken"), ("match", "chicken"), ("scene", "c3_end")]
CHAPTERS[4] = [("scene", "c4_intro"), ("match", "yeti"), ("scene", "c4_beach"),
               ("match", "sunny"), ("scene", "c4_volcano"), ("match", "larry"),
               ("scene", "c4_moon"), ("match", "ace"), ("scene", "c4_max"), ("match", "max"),
               ("scene", "c4_end")]
CHAPTERS[5] = [("scene", "c5_intro"), ("match", "bolt"), ("scene", "c5_sparky"),
               ("match", "sparky"), ("scene", "c5_lab"), ("match", "shark"),
               ("scene", "c5_boss"), ("match", "octobot"), ("scene", "c5_end")]
CHAPTERS[6] = [("scene", "c6_intro"), ("pick", "kid"), ("scene", "c6_inky"), ("match", "inky"),
               ("scene", "c6_arcade"), ("match", "squirt"), ("scene", "c6_pool"),
               ("match", "bubbles"), ("scene", "c6_boss"), ("match", "octojr"), ("scene", "c6_end")]
CHAPTERS[7] = [("scene", "c7_intro"), ("match", "marsh"), ("scene", "c7_gummy"), ("match", "gummy"),
               ("scene", "c7_cookie"), ("match", "cookie"), ("scene", "c7_boss"), ("match", "king"),
               ("scene", "c7_end")]
CHAPTERS[8] = [("scene", "c8_intro"), ("match", "rexjr"), ("scene", "c8_pterry"), ("match", "pterry"),
               ("scene", "c8_trike"), ("match", "trike"), ("scene", "c8_boss"), ("match", "megarex"),
               ("scene", "c8_end")]
CHAPTERS[9] = [("scene", "c9_intro"), ("match", "scout"), ("scene", "c9_froggy"), ("match", "froggy"),
               ("scene", "c9_lolli"), ("match", "lolli"), ("scene", "c9_boss"), ("match", "carl"),
               ("scene", "c9_end")]
CHAPTERS[10] = [("scene", "c10_intro"), ("match", "champ"), ("scene", "c10_glitch"), ("match", "glitch"),
                ("scene", "c10_end")]
CHAPTERS[11] = [("scene", "c11_intro"), ("match", "todoroki_l"), ("scene", "c11_chicken"),
                ("match", "chicken_l"), ("scene", "c11_king"), ("match", "king_l"),
                ("scene", "c11_boss"), ("match", "max_l"), ("scene", "c11_end")]
# "parent" turns into your own mom or dad: Emily or Rod
CHAPTERS[12] = [("scene", "c12_intro"), ("match", "octojr_l"), ("scene", "c12_octo"),
                ("match", "octo_l"), ("scene", "c12_boss"), ("match", "parent"), ("scene", "c12_end")]
LAST_CHAPTER = max(CHAPTERS)
CHAPTER_TITLES = {1: "THE TOURNAMENT", 2: "FAMOUS!", 3: "THE STADIUM", 4: "WORLD TOUR",
                  5: "OCTO'S REVENGE", 6: "THE NEXT GENERATION", 7: "CANDY KINGDOM",
                  8: "DINO ISLAND", 9: "CAMP PADDLE", 10: "THE PADDLE PALS CUP",
                  11: "THE LEGENDS LEAGUE", 12: "THE LEGACY"}
# the secret code that unlocks the PALS puck (spaces don't matter)
SECRET_CODE = "PADDLEPALS"
GIFT_CODES = {"SKYPILOT": "airplane"}     # secret gift codes for one special player
CODE_MAX = 12
# homemade meme-style sounds for the PALS puck
MEME_SOUNDS = ["meme_boom", "meme_bruh", "meme_horn", "meme_slide",
               "meme_bonk", "meme_oof", "meme_sad", "meme_boing"]
# achievements: (id, name, what to do, coins). Checked by App.achievement_progress.
ACHIEVEMENTS = [
    ("first_win", "FIRST WIN", "BEAT THE COMPUTER", 500),
    ("win10", "WINNER", "WIN 10 GAMES", 2000),
    ("win50", "CHAMPION", "WIN 50 GAMES", 10000),
    ("hard", "HARD MODE HERO", "WIN ON HARD", 3000),
    ("goals100", "SHARPSHOOTER", "SCORE 100 GOALS", 3000),
    ("pow", "POW!", "HIT A BIG POWER SHOT", 500),
    ("trick", "TRICK SHOT", "SCORE OFF A WALL", 1000),
    ("chest1", "TREASURE", "OPEN A CHEST", 500),
    ("chest20", "CHEST HUNTER", "OPEN 20 CHESTS", 5000),
    ("pucks10", "COLLECTOR", "OWN 10 PUCKS", 3000),
    ("legend", "LEGENDARY!", "GET A LEGENDARY PUCK", 5000),
    ("diamond", "SHINY!", "FIND THE DIAMOND PUCK", 20000),
    ("skin", "LOOKING GOOD", "BUY A PADDLE SKIN", 1000),
    ("octo", "OCTO SMASHER", "BEAT ????? IN STORY", 2000),
    ("world", "WORLD CHAMP", "FINISH CHAPTER 4", 5000),
    ("finale", "LEGEND", "FINISH CHAPTER 5", 10000),
    ("nextgen", "NEXT GENERATION", "FINISH CHAPTER 6", 10000),
    ("cupwin", "CUP WINNER", "FINISH CHAPTER 10", 20000),
    ("online", "ONLINE WINNER", "WIN AN ONLINE GAME", 2000),
    ("daily7", "7 DAYS IN A ROW", "CLAIM 7 DAILY GIFTS", 5000),
]
ACH_BY_ID = {a[0]: a for a in ACHIEVEMENTS}
STAT_NAMES = ("wins", "hard_wins", "goals", "pow", "trick", "chests", "online_wins")

TRICK_COINS = 100        # bonus coins for a trick shot (1 player)


def party_color(t):
    """A color that keeps changing, for celebrating."""
    return (YELLOW, PINK, GREEN, BLUE, ORANGE)[int(t * 8) % 5]


# the daily gift: coins for day 1..7 in a row (day 7 and up keep the biggest prize)
DAILY = [500, 750, 1000, 1500, 2000, 2500, 5000]


def today():
    return datetime.date.today()


def holiday_season(day=None):
    """The winter holidays: Dec 15 to Jan 6. Returns the year it started, or None."""
    day = day or today()
    if day.month == 12 and day.day >= 15:
        return day.year
    if day.month == 1 and day.day <= 6:
        return day.year - 1
    return None


HOLIDAY_COINS = 5000
NEWYEAR_COINS = 10000


def new_year(day=None):
    """New Year's: Dec 31 to Jan 2. Returns the new year (like 2027), or None."""
    day = day or today()
    if day.month == 12 and day.day == 31:
        return day.year + 1
    if day.month == 1 and day.day <= 2:
        return day.year
    return None


# maps you can vote for in 2 player and online games: (background, name)
MAPS = [("EASY", "MEADOW"), ("MEDIUM", "OCEAN"), ("HARD", "SPACE"), ("PARK", "PARK"),
        ("STADIUM", "STADIUM"), ("SNOW", "SNOW"), ("BEACH", "BEACH"), ("VOLCANO", "VOLCANO"),
        ("MOON", "MOON")]
MAP_NAMES = dict(MAPS)
VOTE_SHOW = 1.8          # seconds the winning map is shown before the game starts
_thumbs = {}


def map_thumb(key):
    """A little picture of a map for the vote screen."""
    if key not in _thumbs:
        part = background(key).subsurface(pygame.Rect(0, 40, LW, 138))
        _thumbs[key] = pygame.transform.scale(part, (52, 40))
    return _thumbs[key]


# online play: codes are letters, at least this long
ONLINE_MIN = 3
# the tutorial: (title, words, picture)
TUTORIAL = [
    ("WELCOME!", "PADDLE PALS IS AIR HOCKEY! HERE'S HOW TO PLAY.", "table"),
    ("MOVE", "DRAG YOUR PADDLE WITH YOUR FINGER. ON A COMPUTER, JUST MOVE THE MOUSE.", "move"),
    ("SCORE!", "HIT THE PUCK INTO THE GOAL AT THE TOP TO SCORE A POINT.", "score"),
    ("POWER SHOT", "PULL YOUR PADDLE BACK, THEN SWING! THE FARTHER BACK, THE HARDER YOU HIT.", "power"),
    ("COINS AND PUCKS", "WIN GAMES TO GET COINS. OPEN CHESTS TO GET COOL PUCKS WITH POWERS!", "chest"),
    ("STORY MODE", "PLAY AS EMILY OR ROD AND BEAT EVERYONE IN THE STORY!", "story"),
]
# the order pucks are listed in on the MY PUCKS screen
RARITY_ORDER = ["STARTER", "COMMON", "RARE", "EPIC", "LEGENDARY", "MYTHIC", "EXCLUSIVE", "SECRET"]
# the part of the MY PUCKS screen that scrolls
PUCK_LIST = pygame.Rect(0, 28, LW, 194)
# the roast pot puck flashbangs the computer this often (seconds), blinding it
ROAST_EVERY = 15.0
FLASH_TIME = 1.2
# exclusive pucks you win by beating someone in story mode
STORY_PUCKS = {"octo": "octo", "todoroki": "fireice", "chicken": "roast", "max": "globe",
               "octobot": "robot", "octojr": "friends", "king": "candy", "megarex": "dino",
               "carl": "smores", "glitch": "glitch", "max_l": "crown", "boss_emily": "legacy",
               "boss_rod": "legacy"}
STORY_MATCHES = [k for kind, k in STORY_STEPS if kind == "match"]
CUTSCENES = {
    "intro": [
        ("walk", "ONE SUNNY DAY, {HERO} WAS WALKING THROUGH THE PARK..."),
        ("sign", "THEN {HERO} SAW A BIG SIGN!"),
        ("sign", "COME TO THE PADDLE PALS TOURNAMENT! THE BEST AIR HOCKEY PLAYERS IN TOWN!"),
        ("signup", "{HERO} WENT RIGHT IN AND SIGNED UP!"),
        ("lineup", "TO WIN, {HERO} HAS TO BEAT EVERY PLAYER. FIRST UP: ROBERT!"),
    ],
    "stranger": [
        ("cheer", "{HERO} BEAT GARY THE GIGACHAD! THE CROWD GOES WILD!"),
        ("shake", "SUDDENLY... THE GROUND STARTS TO SHAKE!"),
        ("boss", "A HUGE GUY STOMPS IN. NOBODY KNOWS WHO HE IS..."),
        ("boss", "?????: SO YOU THINK YOU'RE THE BEST? PROVE IT!"),
    ],
    "octo_reveal": [
        ("boss_beaten", "?????: WOW... YOU'RE REALLY GOOD, {HERO}."),
        ("reveal", "OCTO: MY NAME... IS OCTO."),
        ("reveal", "OCTO: WE WILL MEET AGAIN, PADDLE PAL!"),
        ("octo_puck", "{HERO} GOT THE EXCLUSIVE OCTO PUCK! IT'S A LITTLE BIGGER THAN THE OTHERS."),
    ],
    "trophy": [
        ("trophy", "{HERO} WON THE PADDLE PALS TOURNAMENT!"),
        ("trophy", "THE PRIZE: 10,000 COINS!"),
        ("trophy", "CHAPTER 1 COMPLETE!"),
    ],
}
CUTSCENES.update({
    "c2_intro": [
        ("walk", "AFTER WINNING THE TOURNAMENT, {HERO} GOT FAMOUS!"),
        ("walk", "{HERO} STARTED WALKING TO THE NEXT TOURNAMENT..."),
        ("fans", "BUT FANS KEPT WANTING TO PLAY {HERO}!"),
        ("meet:lucia", "LUCIA: OMG, IT'S {HERO}! PLEASE PLAY ME!"),
    ],
    "c2_walk1": [
        ("walk", "{HERO} BEAT LUCIA AND KEPT WALKING..."),
        ("meet:maple", "MAPLE: HEY! YOU'RE {HERO}! LET'S PLAY!"),
    ],
    "c2_walk2": [
        ("walk", "{HERO} BEAT MAPLE AND KEPT WALKING..."),
        ("meet:todoroki", "TODOROKI: I'VE BEEN WAITING FOR YOU, {HERO}."),
    ],
    "c2_walk3": [
        ("puck:fireice", "{HERO} GOT THE EXCLUSIVE FIRE+ICE PUCK FOR BEATING TODOROKI!"),
        ("walk", "{HERO} KEPT WALKING..."),
        ("meet:tiger", "TIGER: RAWR! NOBODY BEATS THE TIGER!"),
    ],
    "c2_walk4": [
        ("walk", "{HERO} BEAT TIGER AND KEPT WALKING..."),
        ("meet:declan", "DECLAN: MY TURN! I'M THE BEST IN THE WHOLE PARK!"),
    ],
    "c2_hazel": [
        ("walk", "{HERO} BEAT DECLAN AND KEPT WALKING..."),
        ("quake", "SUDDENLY... THE WHOLE PARK STARTS TO SHAKE!"),
        ("fall", "{HERO} FELL DOWN!"),
        ("meet:hazel", "HAZEL: HELLO, {HERO}. I'M HAZEL. LET'S PLAY."),
    ],
    "c2_reveal": [
        ("meet:hazel", "HAZEL: NO WAY... YOU BEAT ME?!"),
        ("poof", "HAZEL PULLED OFF HER DISGUISE..."),
        ("reveal_park", "OCTO: IT WAS ME, OCTO, THE WHOLE TIME!"),
        ("reveal_park", "OCTO: YOU WIN THIS TIME, {HERO}!"),
    ],
    "c2_invite": [
        ("famous", "{HERO} GOT EVEN MORE FAMOUS!"),
        ("meet:max", "A FAMOUS PLAYER WALKED UP TO {HERO}..."),
        ("meet:max", "MAX STARR: YOU'RE AMAZING! YOU'RE INVITED TO THE WORLD CHAMPIONSHIP!"),
        ("continued", "TO BE CONTINUED..."),
    ],
})
# the old octo puck page now uses the general "puck:" scene
CUTSCENES["octo_reveal"] = [("puck:octo", t) if sc == "octo_puck" else (sc, t)
                            for sc, t in CUTSCENES["octo_reveal"]]
CUTSCENES.update({
    "c3_intro": [
        ("stadium_walk", "{HERO} WALKED INTO THE GIANT STADIUM..."),
        ("stadium", "THE CROWD WAS HUGE!"),
        ("announce", "DJ MEGAPHONE: LADIES AND GENTLEMEN... PLEASE WELCOME... {HERO}!!!"),
        ("cheer_stadium", "THE WHOLE STADIUM CHEERED!"),
        ("announce:gears", "DJ MEGAPHONE: FIRST UP... THE GENIUS IN THE ROBOT SUIT... GEARS!"),
    ],
    "c3_2": [("announce:blitz", "DJ MEGAPHONE: {HERO} WINS! NEXT UP... THE FASTEST PLAYER ALIVE... BLITZ!")],
    "c3_3": [("announce:rob", "DJ MEGAPHONE: WHAT A GAME! NEXT... THE QUARTERBACK... ROCKET ARM ROB!")],
    "c3_4": [("announce:joe", "DJ MEGAPHONE: INCREDIBLE! NEXT... HE NEVER WEARS SHOES... TOE SUCKING JOE!")],
    "c3_5": [("announce:kai", "DJ MEGAPHONE: UNSTOPPABLE! NEXT... HE CATCHES EVERYTHING... CATCH-EM KAI!")],
    "c3_chicken": [
        ("announce", "DJ MEGAPHONE: AND NOW... THE FINAL BOSS..."),
        ("chicken_in", "A TINY CHICKEN WALKED ONTO THE FIELD..."),
        ("chicken_in", "FRICKIN CHICKEN: BAWK! BAWK! I'M FRICKIN CHICKEN!"),
        ("announce:chicken", "DJ MEGAPHONE: DON'T LET HIS SIZE FOOL YOU!"),
    ],
    "c3_end": [
        ("cheer_stadium", "{HERO} BEAT FRICKIN CHICKEN!"),
        ("puck:roast", "{HERO} GOT THE EXCLUSIVE ROAST POT PUCK!"),
        ("shack", "{HERO} WALKED FRICKIN CHICKEN OVER TO CLUCK SHACK..."),
        ("pot", "...AND THREW HIM IN THE POT!"),
        ("pot_eat", "{HERO}: DELICIOUS!"),
        ("continued", "TO BE CONTINUED..."),
    ],
})
CUTSCENES.update({
    "c4_intro": [
        ("stadium", "A FEW DAYS AFTER THE BIG STADIUM WIN..."),
        ("postcard", "A LETTER CAME FOR {HERO}!"),
        ("postcard", "IT SAID: YOU ARE INVITED TO THE PADDLE PALS WORLD TOUR!"),
        ("plane:SNOW", "SO {HERO} HOPPED ON A PLANE..."),
        ("place:SNOW", "FIRST STOP: THE SNOWY MOUNTAINS! BRRR!"),
        ("visit:yeti", "THE YETI: RAAAWR! NOBODY PLAYS ON MY MOUNTAIN!"),
    ],
    "c4_beach": [
        ("plane:BEACH", "{HERO} BEAT THE YETI AND FLEW TO THE BEACH!"),
        ("place:BEACH", "SUN, SAND AND WAVES!"),
        ("visit:sunny", "SURFER SUNNY: COWABUNGA! READY TO RIDE THE WAVES?"),
    ],
    "c4_volcano": [
        ("plane:VOLCANO", "NEXT STOP... A REAL VOLCANO!"),
        ("place:VOLCANO", "IT'S SO HOT HERE! WATCH OUT FOR THE LAVA!"),
        ("visit:larry", "LAVA LARRY: I'M SO HOT, MY PADDLE IS ON FIRE!"),
    ],
    "c4_moon": [
        ("rocket", "{HERO} TOOK A ROCKET... ALL THE WAY TO THE MOON!"),
        ("place:MOON", "THERE'S THE EARTH! IT LOOKS SO SMALL!"),
        ("visit:ace", "ASTRO ACE: WELCOME TO SPACE! LET'S SEE WHAT YOU'VE GOT!"),
    ],
    "c4_max": [
        ("rocket_land", "WAIT... ANOTHER ROCKET IS LANDING!"),
        ("visit:max", "MAX STARR: HI {HERO}! IT'S ME, MAX STARR!"),
        ("visit:max", "MAX STARR: I'M THE CHAMPION OF THE WHOLE WORLD. I SENT YOU THAT LETTER!"),
        ("visit:max", "MAX STARR: BEAT ME AND YOU'LL BE THE NEW WORLD CHAMPION. LET'S PLAY!"),
    ],
    "c4_end": [
        ("world_trophy", "{HERO} BEAT MAX STARR!"),
        ("world_trophy", "MAX STARR: WOW! YOU REALLY ARE THE BEST IN THE WORLD!"),
        ("world_trophy", "{HERO} IS THE NEW CHAMPION OF THE WHOLE WORLD!"),
        ("puck:globe", "{HERO} GOT THE EXCLUSIVE GLOBE PUCK!"),
        ("continued", "TO BE CONTINUED..."),
    ],
})
PLACE_NAMES = {"CANDY": "CANDY KINGDOM", "CASTLE": "CANDY CASTLE", "JUNGLE": "DINO ISLAND",
               "CAVE": "MEGA REX'S CAVE", "CAMP": "CAMP PADDLE", "CAMPFIRE": "THE CAMPFIRE",
               "CUP": "THE PADDLE PALS CUP", "GLITCH": "GLITCH WORLD",
               "LEAGUE": "THE LEGENDS LEAGUE", "HALL": "THE HALL OF FAME",
               "BACKYARD": "OCTO'S BACKYARD", "ARCADE": "THE ARCADE", "POOL": "POOL PARTY",
               "ROOFTOP": "THE ROOFTOP",
               "FACTORY": "ROBOT FACTORY", "LAB": "SECRET LAB", "POWER": "POWER ROOM",
               "THRONE": "OCTO'S THRONE ROOM",
               "SNOW": "SNOWY MOUNTAINS", "BEACH": "SUNNY BEACH", "VOLCANO": "THE VOLCANO",
               "MOON": "THE MOON"}
CUTSCENES.update({
    "c5_intro": [
        ("party", "{HERO} WON EVERYTHING! TIME FOR THE BIGGEST PARTY EVER!"),
        ("party", "EVERYONE CAME TO CELEBRATE! HOORAY FOR {HERO}!"),
        ("grab", "WAIT... WHAT'S THAT NOISE?!"),
        ("grab", "OCTO: HA HA HA! GOTCHA, {HERO}!"),
        ("grab_away", "OCTO GRABBED {HERO} WITH A GIANT ROBOT CLAW AND FLEW AWAY!"),
        ("place:FACTORY", "{HERO} WOKE UP IN OCTO'S ROBOT FACTORY. TIME TO ESCAPE!"),
        ("visit:bolt", "BOLT: BEEP BOOP! PRISONER ESCAPING! YOU MUST BEAT ME FIRST!"),
    ],
    "c5_sparky": [
        ("place:POWER", "{HERO} SNUCK INTO THE POWER ROOM. IT'S BUZZING!"),
        ("visit:sparky", "SPARKY: BZZZT! I'M FULL OF ELECTRICITY! YOU WON'T GET PAST ME!"),
    ],
    "c5_lab": [
        ("sub", "{HERO} JUMPED IN A SUBMARINE AND CHASED OCTO UNDER THE SEA!"),
        ("place:LAB", "OCTO'S SECRET UNDERWATER LAB! THERE ARE FISH OUTSIDE!"),
        ("visit:shark", "ROBO-SHARK: CHOMP CHOMP! NOBODY GETS PAST ME!"),
    ],
    "c5_boss": [
        ("place:THRONE", "AT THE END OF THE LAB WAS OCTO'S THRONE ROOM..."),
        ("at:THRONE:octo", "OCTO: YOU ESCAPED?! FINE. MEET MY BEST INVENTION EVER..."),
        ("octobot_reveal", "THE OCTO-BOT 3000!!!"),
        ("octobot_reveal", "OCTO: I'M INSIDE A GIANT ROBOT NOW! YOU CAN'T BEAT ME!"),
    ],
    "c5_end": [
        ("octobot_down", "CLANK! BOING! THE OCTO-BOT 3000 FELL TO PIECES!"),
        ("at:THRONE:octo", "OCTO: ...YOU WIN, {HERO}. YOU REALLY ARE THE BEST."),
        ("at:THRONE:octo", "OCTO: I'M SORRY I GRABBED YOU. CAN WE BE FRIENDS?"),
        ("friends", "{HERO} AND OCTO SHOOK HANDS. NOW THEY'RE FRIENDS!"),
        ("party_octo", "BACK HOME, THE PARTY STARTED AGAIN - AND OCTO CAME TOO!"),
        ("legend", "{HERO} IS NOW A PADDLE PALS LEGEND!"),
        ("puck:robot", "{HERO} GOT THE EXCLUSIVE ROBOT PUCK!"),
    ],
})
# ---------- save codes: move your progress to another device ----------
# These lists must only ever grow at the END, so old codes keep working.
SAVE_PUCK_IDS = ["classic", "ice", "zoom", "ghost", "zigzag", "magnet", "cat", "bubble", "pizza",
                 "donut", "snowflake", "soccer", "slime", "rainbow", "lightning", "alien", "dragon",
                 "diamond", "fireice", "octo", "pals", "friends", "robot", "globe", "roast",
                 "candy", "dino", "smores", "glitch", "present", "airplane", "firework",
                 "crown", "legacy"]
SAVE_SKIN_IDS = ["classic", "fire", "ice", "melon", "smiley", "rainbow", "galaxy", "chicken", "cat",
                 "gold", "candycane"]
SAVE_ACH_IDS = ["first_win", "win10", "win50", "hard", "goals100", "pow", "trick", "chest1",
                "chest20", "pucks10", "legend", "diamond", "skin", "octo", "world", "finale",
                "nextgen", "online", "daily7", "cupwin"]
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no I, O, 0 or 1 (easy to mix up)
# usernames are made from 2 fun words and a number, so nobody can type a real name
NAME_WORDS_A = ["SPEEDY", "SILLY", "MIGHTY", "SNEAKY", "HAPPY", "COSMIC", "TURBO", "FUZZY",
                "SUPER", "LUCKY", "ZIPPY", "GIANT"]
NAME_WORDS_B = ["PANDA", "TIGER", "ROBOT", "DRAGON", "PENGUIN", "ROCKET", "NINJA", "TACO",
                "SHARK", "WIZARD", "MONKEY", "COMET"]
MAX_FRIENDS = 8


def make_username(a, b, number):
    return "%s%s%d" % (NAME_WORDS_A[a], NAME_WORDS_B[b], number)


def split_username(name):
    """'SPEEDYPANDA123' -> (0, 0, 123), or None if it isn't a real Paddle Pals username."""
    name = "".join(ch for ch in str(name).upper() if ch.isalnum())
    for a, wa in enumerate(NAME_WORDS_A):
        if name.startswith(wa):
            rest = name[len(wa):]
            for b, wb in enumerate(NAME_WORDS_B):
                num = rest[len(wb):]
                if rest.startswith(wb) and len(num) == 3 and num.isdigit() and num[0] != "0":
                    return a, b, int(num)
    return None


def friend_code(me, friend):
    """The same secret match code on both devices, made from the two usernames."""
    import zlib
    pair = "|".join(sorted([me, friend]))
    n = zlib.crc32(pair.encode()) & 0xFFFFFFFF
    out = "F"
    for _ in range(7):
        out += CODE_LETTERS[n % 32]
        n //= 32
    return out


def _mask(items, order):
    return sum(1 << i for i, k in enumerate(order) if k in items)


def _unmask(value, order):
    return [k for i, k in enumerate(order) if value >> i & 1]


def make_save_code(app):
    """All your progress packed into a short code of letters and numbers."""
    import zlib
    out = bytearray([1])                                   # code version
    out += min(app.coins, 2 ** 32 - 1).to_bytes(4, "big")
    out += _mask(app.owned, SAVE_PUCK_IDS).to_bytes(6, "big")
    out.append(SAVE_PUCK_IDS.index(app.puck) if app.puck in SAVE_PUCK_IDS else 0)
    out += _mask(app.skins, SAVE_SKIN_IDS).to_bytes(2, "big")
    out.append(SAVE_SKIN_IDS.index(app.skin) if app.skin in SAVE_SKIN_IDS else 0)
    out += _mask(app.achieved, SAVE_ACH_IDS).to_bytes(4, "big")
    out.append(min(app.daily_streak, 255))
    for slot in (list(app.story) + [None, None, None])[:3]:
        if not slot:
            out += bytes(5)
            continue
        kid = {"olive": 1, "jeffey": 2}.get(slot.get("kid"), 0)
        out.append(1 | (2 if slot["hero"] == "rod" else 0) | kid << 2)
        out.append(min(int(slot.get("chapter", 1)), 255))
        out.append(min(int(slot.get("stage", 0)), 255))
        done = 1 if slot.get("done") else 0
        for ch in range(2, 9):
            if slot.get("done%d" % ch):
                done |= 1 << (ch - 1)
        out.append(done)
        out.append(_mask(slot.get("paid", []), range(1, 9)) & 255)
    for slot in (list(app.story) + [None, None, None])[:3]:      # chapters 9 and 10
        b = 0
        if slot:
            b = (int(bool(slot.get("done9"))) | int(bool(slot.get("done10"))) << 1 |
                 int(9 in slot.get("paid", [])) << 2 | int(10 in slot.get("paid", [])) << 3 |
                 int(bool(slot.get("done11"))) << 4 | int(bool(slot.get("done12"))) << 5 |
                 int(11 in slot.get("paid", [])) << 6 | int(12 in slot.get("paid", [])) << 7)
        out.append(b)
    parts = split_username(getattr(app, "username", "") or "")
    if parts:
        out += bytes([parts[0] << 4 | parts[1], parts[2] >> 8, parts[2] & 255])
    else:
        out += bytes([255, 0, 0])
    out[0] = 3
    out += (zlib.crc32(bytes(out)) & 0xFFFF).to_bytes(2, "big")
    bits = "".join("{:08b}".format(b) for b in out)
    bits += "0" * (-len(bits) % 5)
    code = "".join(CODE_LETTERS[int(bits[i:i + 5], 2)] for i in range(0, len(bits), 5))
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


def read_save_code(code):
    """Unpack a save code. Returns the saved things, or None if the code is wrong."""
    import zlib
    letters = [ch for ch in str(code).upper() if ch.isalnum()]
    if not letters or any(ch not in CODE_LETTERS for ch in letters):
        return None
    bits = "".join("{:05b}".format(CODE_LETTERS.index(ch)) for ch in letters)
    data = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits) - 7, 8))
    size = {1: 37, 2: 40, 3: 43}.get(data[0] if data else 0)
    if not size or len(data) < size:
        return None
    data = data[:size]
    if (zlib.crc32(data[:size - 2]) & 0xFFFF) != int.from_bytes(data[size - 2:size], "big"):
        return None
    got = {"coins": int.from_bytes(data[1:5], "big"),
           "owned": _unmask(int.from_bytes(data[5:11], "big"), SAVE_PUCK_IDS) or ["classic"],
           "puck": SAVE_PUCK_IDS[data[11]] if data[11] < len(SAVE_PUCK_IDS) else "classic",
           "skins": _unmask(int.from_bytes(data[12:14], "big"), SAVE_SKIN_IDS) or ["classic"],
           "skin": SAVE_SKIN_IDS[data[14]] if data[14] < len(SAVE_SKIN_IDS) else "classic",
           "achieved": _unmask(int.from_bytes(data[15:19], "big"), SAVE_ACH_IDS),
           "daily_streak": data[19], "story": []}
    for n in range(3):
        b = data[20 + n * 5: 25 + n * 5]
        if not b[0] & 1:
            got["story"].append(None)
            continue
        slot = {"hero": "rod" if b[0] & 2 else "emily",
                "kid": {1: "olive", 2: "jeffey"}.get(b[0] >> 2 & 3),
                "chapter": max(1, min(b[1], LAST_CHAPTER)), "stage": b[2],
                "done": bool(b[3] & 1), "octo_losses": 0,
                "paid": [ch for ch in range(1, 9) if b[4] >> (ch - 1) & 1]}
        for ch in range(2, 9):
            slot["done%d" % ch] = bool(b[3] >> (ch - 1) & 1)
        extra = data[35 + n] if size >= 40 else 0
        slot["done9"], slot["done10"] = bool(extra & 1), bool(extra & 2)
        slot["done11"], slot["done12"] = bool(extra & 16), bool(extra & 32)
        slot["paid"] += [ch for ch, bit in ((9, 4), (10, 8), (11, 64), (12, 128)) if extra & bit]
        got["story"].append(slot)
    got["username"] = ""
    if size == 43:
        a, b, number = data[38] >> 4, data[38] & 15, data[39] << 8 | data[40]
        if a < len(NAME_WORDS_A) and b < len(NAME_WORDS_B) and 100 <= number <= 999:
            got["username"] = make_username(a, b, number)
    return got


# ---------- voices: each character talks with the device's voice ----------
# who -> (pitch 0..2, speed, "m" or "f" voice)
VOICES = {
    "narrator": (0.9, 0.95, "m"), "emily": (1.4, 1.05, "f"), "rod": (1.15, 1.05, "m"),
    "octo": (0.2, 0.75, "m"), "octobot": (0.1, 0.8, "m"), "bolt": (0.4, 1.15, "m"),
    "sparky": (1.8, 1.35, "m"), "shark": (0.3, 1.0, "m"), "chicken": (2.0, 1.5, "f"),
    "joe": (0.7, 0.85, "m"), "gary": (0.5, 0.9, "m"), "max": (1.0, 1.1, "m"),
    "yeti": (0.1, 0.7, "m"), "sunny": (1.6, 1.15, "f"), "larry": (0.8, 1.25, "m"),
    "ace": (1.0, 1.0, "m"), "lucia": (1.4, 1.1, "f"), "maple": (1.7, 1.15, "f"),
    "samantha": (1.3, 1.0, "f"), "robert": (1.0, 1.0, "m"), "trevor": (1.2, 1.1, "m"),
    "todoroki": (0.9, 0.95, "m"), "tiger": (0.6, 1.0, "m"), "declan": (1.1, 1.1, "m"),
    "hazel": (1.3, 1.0, "f"), "dj": (1.0, 1.3, "m"), "gears": (0.5, 1.0, "m"),
    "blitz": (1.2, 1.4, "m"), "rob": (0.8, 1.0, "m"), "kai": (1.2, 1.2, "m"),
    "olive": (1.6, 1.15, "f"), "jeffey": (1.5, 1.2, "m"), "inky": (1.3, 0.85, "f"),
    "squirt": (1.6, 1.55, "m"), "bubbles": (1.9, 1.2, "f"), "octojr": (0.5, 0.95, "m"),
    "marsh": (1.3, 0.85, "m"), "gummy": (2.0, 1.45, "f"), "cookie": (0.9, 1.1, "m"),
    "king": (0.6, 0.85, "m"), "rexjr": (1.5, 1.2, "m"), "pterry": (1.9, 1.3, "f"),
    "trike": (0.7, 0.95, "m"), "megarex": (0.1, 0.7, "m"), "scout": (1.3, 1.1, "m"),
    "froggy": (1.8, 1.3, "m"), "lolli": (1.6, 1.15, "f"), "carl": (0.8, 1.3, "m"),
    "champ": (1.1, 1.1, "m"), "glitch": (0.2, 1.5, "m"),
}


def speaker_key(name):
    """Which character a cutscene name like 'OCTO' or 'MAX STARR' belongs to."""
    name = name.strip().upper()
    if name in ("OCTO", "?????"):
        return "octo"
    for key, hero in HEROES.items():
        if hero["name"] == name:
            return key
    for key, opp in OPPONENTS.items():
        if name in (opp["name"], opp.get("short", "")):
            return key
    return "narrator"


def split_speaker(text):
    """'OCTO: HELLO' -> ('OCTO', 'HELLO'). No name -> (None, text)."""
    colon = text.find(":")
    if 0 < colon <= 16 and all(ch.isalpha() or ch in " ?-" for ch in text[:colon]):
        return text[:colon], text[colon + 1:].strip()
    return None, text


def speakable(text):
    """Turn SHOUTY GAME TEXT into a sentence a voice reads nicely."""
    text = text.replace("?????", "the mystery player").replace("...", ", ")
    text = text.lower()
    out, cap = [], True
    for ch in text:
        out.append(ch.upper() if cap and ch.isalpha() else ch)
        if ch.isalpha():
            cap = False
        if ch in ".!?":
            cap = True
    return "".join(out)


# ---------- THE END: the credits and the story movie ----------
CREDIT_STAR = 7.0            # seconds for "STARRING ROD AND EMILY"
CAST_EACH = 2.4              # seconds for each pair of characters
CAST = ["robert", "trevor", "samantha", "gary", "octo", "lucia", "maple", "todoroki", "tiger",
        "declan", "hazel", "dj", "gears", "blitz", "rob", "joe", "kai", "chicken", "yeti", "sunny",
        "larry", "ace", "max", "bolt", "sparky", "shark", "octobot"]
SLIDE_TIME = 6.5             # seconds for each part of the story movie
# (background, who is in it, caption). HERO = Rod or Emily.
MOVIE = [
    ("arena", ["HERO", "robert"], "IT ALL STARTED AT THE PADDLE PALS TOURNAMENT..."),
    ("arena", ["trevor", "HERO", "samantha"], "{HERO} BEAT TREVOR AND SAMANTHA..."),
    ("arena", ["HERO", "gary"], "...AND EVEN GARY THE GIGACHAD!"),
    ("arena", ["HERO", "octo"], "THEN A HUGE MYSTERY PLAYER SHOWED UP. IT WAS OCTO!"),
    ("trophy", ["HERO"], "{HERO} WON THE PADDLE PALS TROPHY AND 10,000 COINS!"),
    ("PARK", ["lucia", "HERO", "maple"], "{HERO} GOT FAMOUS! FANS CAME TO PLAY."),
    ("PARK", ["todoroki", "tiger", "declan"], "TODOROKI, TIGER AND DECLAN WANTED A GAME TOO."),
    ("PARK", ["HERO", "hazel"], "HAZEL WAS REALLY OCTO IN DISGUISE!"),
    ("STADIUM", ["gears", "HERO", "blitz"], "AT THE BIG STADIUM, {HERO} FACED GEARS AND BLITZ..."),
    ("STADIUM", ["rob", "joe", "kai"], "...ROCKET ARM ROB, TOE SUCKING JOE AND CATCH-EM KAI..."),
    ("STADIUM", ["HERO", "chicken"], "...AND FRICKIN CHICKEN, WHO ENDED UP IN THE POT!"),
    ("SNOW", ["HERO", "yeti"], "THEN THE WORLD TOUR! THE YETI ON THE SNOWY MOUNTAIN..."),
    ("BEACH", ["HERO", "sunny"], "SURFER SUNNY AT THE BEACH..."),
    ("VOLCANO", ["HERO", "larry"], "LAVA LARRY AT THE VOLCANO..."),
    ("MOON", ["ace", "HERO", "max"], "...AND MAX STARR, ON THE MOON!"),
    ("FACTORY", ["bolt", "HERO", "sparky"], "OCTO CAME BACK AND GRABBED {HERO}! BUT {HERO} ESCAPED..."),
    ("THRONE", ["HERO", "octobot"], "...AND BEAT THE GIANT OCTO-BOT 3000!"),
    ("STADIUM", ["HERO", "octo"], "AND IN THE END, OCTO BECAME {HERO}'S FRIEND."),
]
CREDITS_MOVIE_AT = CREDIT_STAR + ((len(CAST) + 1) // 2) * CAST_EACH
CREDITS_END_AT = CREDITS_MOVIE_AT + len(MOVIE) * SLIDE_TIME
OR_IS_IT_AFTER = 5.0         # "OR IS IT????" comes 5 seconds after THE END
CUTSCENES.update({
    "c6_intro": [
        ("thirty", "30 YEARS LATER..."),
        ("bbq", "{PARENT} AND OCTO ARE NOW BEST FRIENDS!"),
        ("bbq", "OCTO: THE BARBECUE IS READY, {PARENT}! BEST FRIENDS FOREVER!"),
        ("bbq_kids", "{PARENT} HAS TWO KIDS, OLIVE AND JEFFEY. OCTO HAS FOUR!"),
        ("bbq", "OCTO: MY KIDS SAY THEY'RE THE BEST PADDLE PALS PLAYERS IN TOWN!"),
        ("bbq", "{PARENT}: OH YEAH? MY KIDS WILL SHOW THEM HOW IT'S DONE!"),
        ("bbq_kids", "IT'S ON! THE NEXT GENERATION OF PADDLE PALS BEGINS!"),
    ],
    "c6_inky": [
        ("visit:inky", "INKY: UM... HI. I'M INKY. I'M SHY, BUT I'M REALLY GOOD."),
    ],
    "c6_arcade": [
        ("place:ARCADE", "NEXT, EVERYONE MET UP AT THE ARCADE!"),
        ("visit:squirt", "SQUIRT: I'M THE FASTEST OCTOPUS IN THE WORLD! ZOOM ZOOM!"),
    ],
    "c6_pool": [
        ("place:POOL", "THEN A POOL PARTY! SPLASH!"),
        ("visit:bubbles", "BUBBLES: TEE HEE! LET'S PLAY, AND THEN WE CAN GO SWIMMING!"),
    ],
    "c6_boss": [
        ("place:ROOFTOP", "THE BIG FINAL MATCH, ON A ROOFTOP AT NIGHT!"),
        ("visit:octojr", "OCTO JR: I'M THE OLDEST. I LEARNED EVERY TRICK FROM MY DAD!"),
        ("visit:octojr", "OCTO JR: LET'S SEE IF YOU'RE AS GOOD AS YOUR PARENT, {HERO}!"),
    ],
    "c6_end": [
        ("visit:octojr", "OCTO JR: WOW... YOU'RE AMAZING! CAN WE BE FRIENDS, LIKE OUR PARENTS?"),
        ("family", "{HERO} AND OCTO JR SHOOK HANDS!"),
        ("family", "OCTO: OUR KIDS ARE BEST FRIENDS NOW, {PARENT}!"),
        ("family", "{PARENT}: JUST LIKE US! BEST FRIENDS FOREVER!"),
        ("puck:friends", "{HERO} GOT THE EXCLUSIVE BEST FRIENDS PUCK!"),
        ("continued", "TO BE CONTINUED..."),
    ],
})
CUTSCENES.update({
    "c7_intro": [
        ("at:ARCADE:octojr", "OCTO JR: {HERO}! COME QUICK! THE OLD ARCADE GAME IS GLOWING!"),
        ("glitch", "WHOOSH! THE GAME SUCKED {HERO} AND OCTO JR RIGHT INSIDE!"),
        ("place:CANDY", "THEY LANDED IN A WHOLE WORLD MADE OF CANDY!"),
        ("visit:marsh", "MARSHMALLOW MO: WELCOME! TO GET HOME, YOU MUST BEAT THE CANDY KINGDOM!"),
    ],
    "c7_gummy": [("visit:gummy", "GUMMY: I'M SQUISHY AND I'M SPEEDY! BOING BOING!")],
    "c7_cookie": [("visit:cookie", "COOKIE CRUMB: DON'T CRUMBLE UNDER PRESSURE, KID!")],
    "c7_boss": [
        ("place:CASTLE", "AT LAST... THE GIANT CANDY CASTLE!"),
        ("visit:king", "KING SUGARPLUM: NOBODY HAS EVER BEATEN ME! I'M JUST TOO SWEET!"),
    ],
    "c7_end": [
        ("visit:king", "KING SUGARPLUM: YOU WIN! TAKE THIS MAGIC CANDY. IT OPENS THE DOOR HOME!"),
        ("puck:candy", "{HERO} GOT THE EXCLUSIVE CANDY PUCK!"),
        ("at:CANDY:octojr", "OCTO JR: THE DOOR IS OPEN! BUT WAIT... IT DOESN'T LOOK LIKE HOME..."),
        ("continued", "TO BE CONTINUED..."),
    ],
    "c8_intro": [
        ("place:JUNGLE", "THE DOOR DROPPED THEM ON AN ISLAND FULL OF... DINOSAURS!"),
        ("at:JUNGLE:octojr", "OCTO JR: UH OH. I THINK WE WENT BACK IN TIME!"),
        ("visit:rexjr", "REX JR: RAWR! I'M A LITTLE DINO, BUT I HIT REALLY HARD!"),
    ],
    "c8_pterry": [("visit:pterry", "PTERRY: I CAN FLY! YOU'LL NEVER CATCH MY SHOTS!")],
    "c8_trike": [("visit:trike", "TRIKE: THREE HORNS. THREE GOALS. THAT'S ALL I NEED!")],
    "c8_boss": [
        ("place:CAVE", "STOMP... STOMP... THE WHOLE GROUND IS SHAKING!"),
        ("visit:megarex", "MEGA REX: ROOOAR! I AM THE KING OF DINO ISLAND!"),
    ],
    "c8_end": [
        ("visit:megarex", "MEGA REX: RAWR... YOU'RE GOOD! TAKE MY LUCKY EGG."),
        ("puck:dino", "{HERO} GOT THE EXCLUSIVE DINO EGG PUCK!"),
        ("at:JUNGLE:octojr", "OCTO JR: THE EGG CRACKED OPEN... THERE'S A MAP INSIDE! IT SAYS CAMP PADDLE!"),
        ("continued", "TO BE CONTINUED..."),
    ],
    "c9_intro": [
        ("place:CAMP", "THE MAP TOOK THEM HOME, JUST IN TIME FOR SUMMER CAMP!"),
        ("visit:scout", "SCOUT: WELCOME TO CAMP PADDLE! THE BEST CAMPER WINS THE GOLDEN PADDLE!"),
    ],
    "c9_froggy": [("visit:froggy", "FROGGY: RIBBIT! I'M THE CHAMP OF THE LAKE! HOP TO IT!")],
    "c9_lolli": [("visit:lolli", "LOLLI: I PRACTICED ALL SUMMER. GET READY!")],
    "c9_boss": [
        ("place:CAMPFIRE", "THE LAST MATCH IS AT THE BIG CAMPFIRE!"),
        ("visit:carl", "CAMPFIRE CARL: I'M HOT HOT HOT! NOBODY BEATS CARL!"),
    ],
    "c9_end": [
        ("visit:carl", "CAMPFIRE CARL: WOW, YOU'RE ON FIRE! S'MORES FOR EVERYONE!"),
        ("puck:smores", "{HERO} GOT THE EXCLUSIVE S'MORES PUCK!"),
        ("at:CAMP:scout", "SCOUT: YOU WON THE GOLDEN PADDLE! NOW YOU CAN PLAY IN THE PADDLE PALS CUP!"),
        ("continued", "TO BE CONTINUED..."),
    ],
    "c10_intro": [
        ("place:CUP", "THE PADDLE PALS CUP! THE BIGGEST TOURNAMENT IN THE WORLD!"),
        ("bbq_kids", "{PARENT}, OCTO AND ALL THE KIDS CAME TO CHEER!"),
        ("visit:champ", "CHAMP: I'VE WON THE CUP 10 TIMES. YOU'RE NEXT ON MY LIST!"),
    ],
    "c10_glitch": [
        ("at:CUP:champ", "CHAMP: NO WAY... YOU BEAT ME! YOU'RE THE NEW CHAMPION!"),
        ("glitch", "WAIT... WHAT'S HAPPENING TO THE SCREEN?!"),
        ("visit:glitch", "THE GLITCH: BZZT! I AM THE GLITCH! I WILL DELETE PADDLE PALS FOREVER!"),
        ("at:GLITCH:octojr", "OCTO JR: {HERO}, YOU'RE THE ONLY ONE WHO CAN STOP IT!"),
    ],
    "c10_end": [
        ("visit:glitch", "THE GLITCH: BZZT... ERROR... I... LOST..."),
        ("glitch", "POP! THE GLITCH WAS GONE. PADDLE PALS WAS SAVED!"),
        ("bbq_kids", "EVERYONE CHEERED! {HERO} SAVED THE GAME AND WON THE CUP!"),
        ("puck:glitch", "{HERO} GOT THE EXCLUSIVE GLITCH PUCK!"),
        ("continued", "TO BE CONTINUED..."),
    ],
    "c11_intro": [
        ("bbq_kids", "A FEW YEARS LATER, A GOLDEN LETTER CAME IN THE MAIL..."),
        ("place:LEAGUE", "IT SAID: YOU ARE INVITED TO THE LEGENDS LEAGUE!"),
        ("at:LEAGUE:octojr", "OCTO JR: ONLY THE BEST PLAYERS EVER GET IN HERE. YOU GOT THIS, {HERO}!"),
        ("visit:todoroki_l", "TODOROKI: I'M OLDER NOW... BUT I'M STILL COOL AS ICE!"),
    ],
    "c11_chicken": [("visit:chicken_l", "FRICKIN CHICKEN: BAWK! I'VE BEEN TRAINING FOR YEARS! BAWK BAWK!")],
    "c11_king": [("visit:king_l", "KING SUGARPLUM: I CAME ALL THE WAY FROM THE CANDY KINGDOM FOR THIS!")],
    "c11_boss": [
        ("place:LEAGUE", "THE LAST LEGEND STEPPED ONTO THE TABLE..."),
        ("visit:max_l", "MAX STARR: I WAS THE BEST... BEFORE YOUR PARENTS CAME ALONG!"),
    ],
    "c11_end": [
        ("visit:max_l", "MAX STARR: AMAZING! YOU REALLY ARE A LEGEND, KID. TAKE MY CROWN!"),
        ("puck:crown", "{HERO} GOT THE EXCLUSIVE CROWN PUCK!"),
        ("visit:max_l", "MAX STARR: BUT THERE'S ONE PLAYER EVEN BETTER THAN ME..."),
        ("at:LEAGUE:octojr", "OCTO JR: WHO?! WHO COULD BE BETTER THAN MAX STARR?!"),
        ("continued", "TO BE CONTINUED..."),
    ],
    "c12_intro": [
        ("place:HALL", "THE PADDLE PALS HALL OF FAME. THE BEST PLAYERS EVER ARE UP ON THE WALL."),
        ("bbq_kids", "AND RIGHT IN THE MIDDLE... WAS {PARENT}!"),
        ("at:HALL:octojr", "OCTO JR: THE BEST PLAYER EVER IS YOUR PARENT?! WOW!"),
        ("at:HALL:octojr", "OCTO JR: BUT BEFORE YOU PLAY THEM... YOU HAVE TO BEAT YOUR BEST FRIEND!"),
    ],
    "c12_octo": [
        ("at:HALL:octojr", "OCTO JR: GOOD GAME, BEST FRIEND. GO SHOW THEM WHAT YOU'VE GOT!"),
        ("visit:octo_l", "OCTO: I LOST TO YOUR PARENT 30 YEARS AGO. LET'S SEE IF YOU'RE JUST AS GOOD!"),
    ],
    "c12_boss": [
        ("visit:octo_l", "OCTO: HA! YOU'RE EVEN BETTER THAN THEY WERE!"),
        ("visit:parent", "{PARENT}: I WAS THE BEST FOR A LONG, LONG TIME."),
        ("visit:parent", "{PARENT}: SOMEDAY SOMEONE HAD TO TAKE MY PLACE. I ALWAYS HOPED IT WOULD BE YOU."),
        ("visit:parent", "{PARENT}: DON'T GO EASY ON ME, {HERO}. SHOW ME YOU'RE THE BEST!"),
    ],
    "c12_end": [
        ("visit:parent", "{PARENT}: YOU DID IT... I'M SO PROUD OF YOU!"),
        ("puck:legacy", "{HERO} GOT THE EXCLUSIVE LEGACY PUCK!"),
        ("bbq_kids", "EVERYONE CHEERED! {HERO} IS THE NEW BEST PADDLE PALS PLAYER EVER!"),
        ("at:HALL:octojr", "OCTO JR: NOW YOUR PICTURE GOES RIGHT NEXT TO {PARENT}'S ON THE WALL!"),
        ("the_end_real", "THE END."),
    ],
})
BOSS_SCENES = ("stranger", "octo_reveal", "c2_hazel", "c2_reveal", "c3_chicken", "c4_max",
               "c5_boss", "c7_boss", "c8_boss", "c9_boss", "c10_glitch", "c11_boss", "c12_boss")
STORY_SLOTS = 3
MENU_STATES = ("menu", "level", "chest", "opening", "pucks", "sound", "code", "tutorial",
               "username", "friends", "invite", "holiday", "rush", "newyear",
               "online_code", "online_wait", "vote", "vote_result", "daily", "skins",
               "achievements", "credits", "pick_kid", "savecode", "chapters",
               "story_slots", "story_pick", "story_home", "cutscene", "versus")


def short_name(key):
    """A shorter name for small spaces (GARY THE GIGACHAD -> GARY)."""
    return OPPONENTS[key].get("short", OPPONENTS[key]["name"])


def fit_size(text, max_width, sizes=(3, 2, 1)):
    """The biggest pixel-font size that fits in max_width."""
    for size in sizes:
        if len(text) * 4 * size - size <= max_width:
            return size
    return sizes[-1]


def wrap_text(text, width):
    """Split text into lines of at most width letters."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        lines.append(line)
    return lines


def person_art(key):
    return HEROES[key]["art"] if key in HEROES else OPPONENTS[key]["art"]


VIEW = {"3d": False}             # 3D mode on or off (the start page or settings pick it)
_blocky = {}


def blocky_art(hero, scale):
    """A character with real thickness, like it's made of 3D blocks."""
    key = (hero, scale)
    if key not in _blocky:
        art = pixel_art(person_art(hero), scale)
        side = art.copy()
        side.fill((95, 95, 125, 255), special_flags=pygame.BLEND_RGBA_MULT)   # the darker sides
        depth = max(2, scale * 2)
        out = pygame.Surface((art.get_width() + depth, art.get_height() + depth), pygame.SRCALPHA)
        for k in range(depth, 0, -1):
            out.blit(side, (k, depth - k))
        out.blit(art, (0, depth))
        _blocky[key] = (out, depth)
    return _blocky[key]


def draw_hero(surf, hero, cx, cy, scale=3):
    if VIEW["3d"]:
        img, depth = blocky_art(hero, scale)
        r = img.get_rect(center=(int(cx) + depth // 2, int(cy) - depth // 2))
        shadow = pygame.Surface((r.w + 6, max(4, 4 * scale)), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        surf.blit(shadow, shadow.get_rect(center=(int(cx) + depth, r.bottom - scale)))
        surf.blit(img, r)
        return
    art = pixel_art(person_art(hero), scale)
    r = art.get_rect(center=(int(cx), int(cy)))
    surf.fill(DARK, (r.x + 2 * scale, r.bottom - 2 * scale, r.w - 4 * scale, scale))   # shadow
    surf.blit(art, r)


# ---------- 3D table: a tilted table seen from your end ----------
T3_TOP, T3_BOT, T3_A = 52.0, 312.0, 0.9          # far edge, near edge, how much smaller far away is
T3_HC = (T3_BOT - T3_TOP) * (1 + T3_A) / T3_A
T3_HORIZON = T3_BOT - T3_HC
T3_ROWS = []
for _ys in range(int(T3_TOP), int(T3_BOT) + 1):
    _d = T3_HC / (_ys - T3_HORIZON)
    _v = 1 - (_d - 1) / T3_A
    T3_ROWS.append((_ys, max(0, min(LH - 1, int(_v * LH))), max(1, int(round(LW / _d)))))


def project(x, y):
    """Where a spot on the table shows on the screen in 3D, and how big things are there."""
    d = 1 + T3_A * (1 - y / LH)
    return LW / 2 + (x - LW / 2) / d, T3_HORIZON + T3_HC / d, 1 / d


def unproject(sx, sy):
    """The spot on the table under a tap on the 3D screen."""
    sy = max(T3_TOP, min(T3_BOT, sy))
    d = T3_HC / (sy - T3_HORIZON)
    y = (1 - (d - 1) / T3_A) * LH
    x = LW / 2 + (sx - LW / 2) * d
    return max(0.0, min(LW - 1.0, x)), max(0.0, min(LH - 1.0, y))


_room = []


def room_surface():
    """The room around the table (a dark arcade with a glowing floor)."""
    if not _room:
        r = pygame.Surface((LW, LH))
        for y in range(LH):
            f = y / LH
            r.fill((int(14 + 20 * f), int(10 + 12 * f), int(34 + 30 * f)), (0, y, LW, 1))
        for x in range(-LW, 2 * LW, 24):                      # floor lines going into the distance
            pygame.draw.line(r, (40, 34, 80), (LW // 2 + (x - LW // 2) // 3, int(T3_TOP)), (x, LH), 1)
        _room.append(r)
    return _room[0]


def warp_table(src, dst):
    """Draw the flat game picture as a tilted 3D table."""
    dst.blit(room_surface(), (0, 0))
    cx = LW // 2
    for ys, sy, w in T3_ROWS:
        row = pygame.transform.scale(src.subsurface((0, sy, LW, 1)), (w, 1))
        dst.blit(row, (cx - w // 2, ys))
    # the table's sides and front edge, so it looks solid
    far_w = T3_ROWS[0][2]
    tl, tr = (cx - far_w // 2, int(T3_TOP)), (cx + far_w // 2, int(T3_TOP))
    bl, br = (0, int(T3_BOT)), (LW - 1, int(T3_BOT))
    pygame.draw.polygon(dst, (60, 50, 110), [bl, br, (br[0], br[1] + 7), (bl[0], bl[1] + 7)])
    pygame.draw.line(dst, (140, 130, 220), tl, bl, 2)
    pygame.draw.line(dst, (140, 130, 220), tr, br, 2)
    pygame.draw.line(dst, (140, 130, 220), tl, tr, 2)


_pieces = {}


def _piece_top(kind, key, color, r):
    """The top of a 3D puck or paddle, squashed to look tilted."""
    ck = (kind, key, color, r)
    if ck not in _pieces:
        size = 2 * r + 4
        flat = pygame.Surface((size, size), pygame.SRCALPHA)
        if kind == "puck":
            draw_puck(flat, size / 2, size / 2, key, shadow=False)
        else:
            draw_skin(flat, size / 2, size / 2, key, color, r)
        _pieces[ck] = flat
    return _pieces[ck]


def draw_3d_paddle(c, p):
    sx, sy, s = project(p.cx, p.cy)
    w = max(6, int(2 * p.r * s * 1.45))
    h = max(4, int(w * 0.6))
    lift = max(2, int(5 * s))
    shadow = pygame.Surface((w + 6, h + 4), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 100), shadow.get_rect())
    c.blit(shadow, shadow.get_rect(center=(int(sx) + 3, int(sy) + 2)))
    side = tuple(max(0, int(v * 0.55)) for v in p.color)
    pygame.draw.ellipse(c, side, (int(sx - w / 2), int(sy - h / 2), w, h))           # the sides
    pygame.draw.rect(c, side, (int(sx - w / 2), int(sy - lift), w, lift))
    top = pygame.transform.scale(_piece_top("paddle", p.skin, p.color, p.r), (w, h))
    c.blit(top, (int(sx - w / 2), int(sy - h / 2 - lift)))                          # the top
    # the handle you hold
    kw = max(3, int(w * 0.42))
    kh = max(2, int(kw * 0.6))
    stem = max(3, int(9 * s))
    hx, hy = int(sx), int(sy - lift - stem)
    pygame.draw.rect(c, side, (hx - kw // 4, hy, max(2, kw // 2), stem))
    pygame.draw.ellipse(c, side, (hx - kw // 2, hy - kh // 2 + 2, kw, kh))
    light = tuple(min(255, int(v * 1.15) + 20) for v in p.color)
    pygame.draw.ellipse(c, light, (hx - kw // 2, hy - kh // 2, kw, kh))


def draw_3d_puck(c, x, y, pid, alpha=255, spin=0.0):
    """A thick 3D puck: a shadow, a colored side that spins, and the puck's face on top."""
    sx, sy, s = project(x, y)
    w = max(7, int(BALL * s * 1.7))
    h = max(4, int(w * 0.55))
    lift = max(3, int(6 * s))
    edge = PUCK_BY_ID[pid]["trail"][0] if pid in PUCK_BY_ID else (200, 200, 200)
    dark = tuple(max(0, v - 110) for v in edge)
    mid = tuple(max(0, v - 50) for v in edge)
    x0, y0 = int(sx - w / 2), int(sy - h / 2)
    if alpha == 255:
        shadow = pygame.Surface((w + 6, h + 4), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 120), shadow.get_rect())
        c.blit(shadow, shadow.get_rect(center=(int(sx) + 3, int(sy) + 3)))
        side = pygame.Surface((w, h + lift), pygame.SRCALPHA)
        pygame.draw.ellipse(side, dark, (0, lift, w, h))                # the bottom
        side.fill(dark, (0, h // 2, w, lift))
        for k in range(6):                                              # spinning stripes
            px = int((math.sin(spin + k * math.pi / 3) * 0.5 + 0.5) * (w - 2))
            if math.cos(spin + k * math.pi / 3) > 0:
                side.fill(mid, (px, h // 2, 2, lift))
        pygame.draw.ellipse(side, edge, (0, 0, w, h))                   # the rim
        c.blit(side, (x0, y0 - lift))
    top = pygame.transform.scale(_piece_top("puck", pid, None, BALL // 2 + 1), (w - 2, h - 2))
    if alpha != 255:
        top.set_alpha(alpha)
    c.blit(top, (x0 + 1, y0 - lift + 1))
    if alpha == 255:                                                    # a shiny spot
        c.fill(WHITE, (x0 + w // 4, y0 - lift + h // 4, max(1, w // 6), 1))


def draw_tilted_puck(c, x, y, pid, spin=0.0, size=14):
    """A thick, tilted 3D puck anywhere on the screen (menus, shop)."""
    w, h, lift = size, max(4, int(size * 0.55)), max(3, size // 3)
    edge = PUCK_BY_ID[pid]["trail"][0] if pid in PUCK_BY_ID else (200, 200, 200)
    dark = tuple(max(0, v - 110) for v in edge)
    mid = tuple(max(0, v - 50) for v in edge)
    x0, y0 = int(x - w / 2), int(y - h / 2)
    shadow = pygame.Surface((w + 6, h + 4), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 120), shadow.get_rect())
    c.blit(shadow, shadow.get_rect(center=(int(x) + 3, int(y) + 3)))
    pygame.draw.ellipse(c, dark, (x0, y0, w, h))
    c.fill(dark, (x0, y0 + h // 2 - lift, w, lift))
    for k in range(6):
        a = spin + k * math.pi / 3
        if math.cos(a) > 0:
            c.fill(mid, (x0 + int((math.sin(a) * 0.5 + 0.5) * (w - 2)), y0 + h // 2 - lift, 2, lift))
    pygame.draw.ellipse(c, edge, (x0, y0 - lift, w, h))
    top = pygame.transform.scale(_piece_top("puck", pid, None, BALL // 2 + 1), (w - 2, h - 2))
    c.blit(top, (x0 + 1, y0 - lift + 1))


def draw_portrait(surf, key, rect, name, color):
    """A framed head-and-shoulders picture of someone, with their name."""
    rows = person_art(key)
    while rows and set(rows[0]) == {"."}:
        rows = rows[1:]                         # start at the top of their head
    width = len(rows[0])
    if width >= 20:
        x0 = (width - 20) // 2                  # the big guy is wider: take the middle
        face = pixel_art([r[x0:x0 + 20] for r in rows[:16]], 2)
    else:
        face = pixel_art(rows[:16], 3)          # little ones (the chicken) get zoomed in
    pygame.draw.rect(surf, DARK, rect.move(1, 1))
    pygame.draw.rect(surf, (24, 20, 58), rect)
    inner = rect.inflate(-4, -4)
    inner.h -= 9
    pygame.draw.rect(surf, (70, 80, 130), inner)
    surf.set_clip(inner)
    surf.blit(face, (inner.centerx - face.get_width() // 2, inner.y + 1))
    surf.set_clip(None)
    pygame.draw.rect(surf, color, rect, 1)
    draw_text(surf, name, 1, color, rect.centerx, rect.bottom - 6)


def draw_trophy(surf, cx, cy, s=2):
    """A shiny gold cup. s = how big each pixel is."""
    gold, dark, shine = (250, 200, 60), (190, 130, 20), (255, 250, 200)
    rows = ["..GGGGGGGG..",
            "GGgggggggGGG",
            "G.gggwggg..G",
            "G.ggggwgg..G",
            ".GgggggggGG.",
            "...gggggg...",
            "....gggg....",
            ".....gg.....",
            ".....gg.....",
            "...dddddd...",
            "..dddddddd.."]
    cols = {"G": dark, "g": gold, "w": shine, "d": (120, 80, 40)}
    w, h = len(rows[0]) * s, len(rows) * s
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    # dark outline so it stands out
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    surf.fill(DARK, (x0 + x * s + ox, y0 + y * s + oy, s, s))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                surf.fill(cols[ch], (x0 + x * s, y0 + y * s, s, s))


SAVE_KEY = "paddle-pals-save"


def game_version():
    """The build number, written next to this file when the website is built."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "version.txt")) as f:
            return "V" + f.read().strip()
    except Exception:
        return ""


class Storage:
    """Remembers coins and pucks: in the browser (localStorage) on the web,
    or in a small file on a computer."""

    def __init__(self, path=None, memory=False):
        self.memory = memory
        self.mem = {}
        self.path = path or os.path.join(os.path.expanduser("~"), ".paddle_pals_save.json")

    def load(self):
        try:
            if self.memory:
                return json.loads(json.dumps(self.mem))
            if sys.platform == "emscripten":
                import platform as web
                raw = web.window.localStorage.getItem(SAVE_KEY)
                return json.loads(str(raw)) if raw else {}
            if os.path.exists(self.path):
                with open(self.path) as f:
                    return json.load(f)
        except Exception as err:
            print("Could not load save:", err)
        return {}

    def save(self, data):
        try:
            if self.memory:
                self.mem = json.loads(json.dumps(data))
            elif sys.platform == "emscripten":
                import platform as web
                web.window.localStorage.setItem(SAVE_KEY, json.dumps(data))
            else:
                with open(self.path, "w") as f:
                    json.dump(data, f)
        except Exception as err:
            print("Could not save:", err)


class WebNet:
    """Online play in the web browser. The page has a little helper (PPNET, using
    the free PeerJS service) that finds the friend who typed the same code and
    then sends messages straight between the two devices."""

    def __init__(self):
        import platform as web
        self.js = web.window.PPNET

    def start(self, code):
        self.js.start("paddlepals-" + code.lower())

    def status(self):
        return str(self.js.status())      # waiting / joining / connected / closed / error

    def role(self):
        return str(self.js.role())        # host (runs the game) or guest

    def send(self, msg):
        try:
            self.js.send(json.dumps(msg))
        except Exception:
            pass

    def poll(self):
        try:
            return [json.loads(m) for m in json.loads(str(self.js.poll()))]
        except Exception:
            return []

    def stop(self):
        try:
            self.js.stop()
        except Exception:
            pass


class WebFriends:
    """Friends in the web browser: shows who is online and sends game invites.
    Uses the page's little PPFRIEND helper (PeerJS). Nothing is stored online."""

    def __init__(self):
        import platform as web
        self.js = web.window.PPFRIEND

    def start(self, name):
        try:
            self.js.start(name)
        except Exception:
            pass

    def check(self, names):
        try:
            self.js.check(json.dumps(names))
        except Exception:
            pass

    def online(self):
        try:
            return list(json.loads(str(self.js.online())))
        except Exception:
            return []

    def invite(self, name):
        try:
            self.js.invite(name)
        except Exception:
            pass

    def poll(self):
        try:
            return list(json.loads(str(self.js.poll())))
        except Exception:
            return []


def make_friends_net():
    if sys.platform != "emscripten":
        return None
    try:
        return WebFriends()
    except Exception as err:
        print("No friends helper:", err)
        return None


def make_net():
    """The online connection, or None where online play can't work."""
    if sys.platform != "emscripten":
        return None
    try:
        return WebNet()
    except Exception as err:
        print("No online helper:", err)
        return None


def make_stadium():
    """A big stadium at night: lights, a giant screen, a packed crowd and the field."""
    rng = random.Random(11)
    s = pygame.Surface((LW, LH))
    s.fill((14, 14, 38), (0, 0, LW, 46))                      # night sky
    for _ in range(30):
        s.fill((200, 200, 240), (rng.randrange(LW), rng.randrange(0, 40), 1, 1))
    for x in (6, LW - 14):                                   # light towers
        s.fill((80, 80, 100), (x + 3, 8, 2, 40))
        s.fill((255, 250, 210), (x, 4, 8, 6))
        glow = pygame.Surface((40, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 250, 200, 60), glow.get_rect())
        s.blit(glow, (x - 16, -6))
    screen = pygame.Rect(44, 4, 92, 34)                        # the giant screen
    s.fill((60, 60, 80), screen.inflate(4, 4))
    s.fill((20, 30, 70), screen)
    title = text_surface("PADDLE PALS", 2, YELLOW)
    s.blit(title, title.get_rect(center=(screen.centerx, screen.y + 12)))
    sub = text_surface("WORLD CHAMPIONSHIP", 1, (150, 210, 255))
    s.blit(sub, sub.get_rect(center=(screen.centerx, screen.y + 26)))
    s.fill((60, 60, 80), (screen.centerx - 2, screen.bottom + 2, 4, 6))
    # the stands, packed with fans
    for row, y in enumerate(range(46, 120, 6)):
        s.fill((70, 40, 95) if row % 2 else (58, 32, 82), (0, y, LW, 6))
        for x in range(1 + (row % 2) * 2, LW, 4):
            if x % 45 in (0, 1, 2, 3):                          # stairs
                continue
            shirt = rng.choice(((230, 70, 80), (70, 140, 230), (250, 210, 80), (90, 200, 110),
                                (240, 240, 240), (200, 110, 230)))
            skin = rng.choice(((250, 205, 165), (210, 160, 120), (160, 110, 75), (110, 75, 50)))
            s.fill(shirt, (x, y + 3, 3, 3))
            s.fill(skin, (x, y + 1, 3, 2))
    for x in range(0, LW, 45):                                  # stair aisles
        s.fill((120, 120, 140), (x, 46, 4, 74))
    s.fill((230, 230, 240), (0, 120, LW, 2))                    # railing
    for k, x in enumerate(range(0, LW, 36)):                    # advert boards
        s.fill(((220, 60, 70), (60, 120, 220), (250, 200, 60), (80, 190, 100), (190, 100, 230))[k % 5],
               (x, 122, 36, 8))
    for k, word in enumerate(("GO!", "WOW", "YAY", "GO!", "POW")):
        t = text_surface(word, 1, WHITE)
        s.blit(t, (k * 36 + 18 - t.get_width() // 2, 124))
    # the field
    for k, y in enumerate(range(130, LH, 16)):
        s.fill((52, 150, 62) if k % 2 else (62, 165, 72), (0, y, LW, 16))
    for y in range(146, LH, 32):
        s.fill((235, 245, 235), (0, y, LW, 1))
        for x in range(10, LW, 20):
            s.fill((235, 245, 235), (x, y + 15, 1, 3))
    pygame.draw.circle(s, (235, 245, 235), (LW // 2, 232), 24, 1)
    return s


def make_park():
    """A sunny park for the story cutscenes."""
    rng = random.Random(7)
    s = pygame.Surface((LW, LH))
    for y in range(0, 112):                                  # sky
        f = y / 112
        s.fill((int(110 + 70 * f), int(185 + 40 * f), int(245 + 10 * f)), (0, y, LW, 1))
    pygame.draw.circle(s, (255, 235, 140), (150, 24), 13)    # the sun
    pygame.draw.circle(s, (255, 250, 200), (147, 21), 6)
    for cx, cy, r in ((-20, 104, 60), (70, 112, 70), (170, 108, 64)):   # far hills
        pygame.draw.circle(s, (120, 195, 115), (cx, cy), r)
    s.fill((95, 180, 85), (0, 112, LW, LH - 112))            # grass
    for y in range(118, LH, 14):                              # mowing stripes
        s.fill((102, 188, 92), (0, y, LW, 7))
    for x in range(-6, LW + 10, 24):                          # a row of trees
        h = rng.randint(-4, 4)
        s.fill((110, 70, 40), (x + 10, 100 + h, 5, 24))
        s.fill((80, 50, 30), (x + 13, 100 + h, 2, 24))
        pygame.draw.circle(s, (35, 115, 55), (x + 12, 94 + h), 14)
        pygame.draw.circle(s, (55, 145, 65), (x + 9, 90 + h), 9)
        pygame.draw.circle(s, (85, 175, 85), (x + 7, 87 + h), 4)
    # bushes behind the path
    for x in range(4, LW, 30):
        pygame.draw.circle(s, (40, 125, 55), (x + rng.randint(0, 8), 168), 9)
        pygame.draw.circle(s, (65, 155, 70), (x + 4, 165), 5)
    # the dirt path
    s.fill((190, 155, 100), (0, 172, LW, 36))
    s.fill((220, 188, 132), (0, 175, LW, 30))
    for _ in range(40):
        s.fill((175, 140, 90), (rng.randrange(LW), rng.randrange(177, 203), 2, 1))
    # a park bench
    wood, iron = (150, 90, 45), (60, 55, 70)
    s.fill(iron, (12, 162, 3, 14))
    s.fill(iron, (48, 162, 3, 14))
    for yy in (150, 155):
        s.fill(wood, (8, yy, 46, 3))
    s.fill(wood, (8, 161, 46, 3))
    # a lamppost
    s.fill(iron, (164, 118, 3, 56))
    s.fill(iron, (160, 112, 11, 4))
    pygame.draw.circle(s, (255, 240, 160), (165, 110), 4)
    # flower beds at the front
    s.fill((120, 80, 50), (0, 212, LW, 16))
    for x in range(4, LW, 9):
        col = rng.choice(((255, 120, 150), (255, 220, 90), (240, 240, 255), (190, 140, 255)))
        s.fill((50, 140, 60), (x + 1, 214, 1, 6))
        s.fill(col, (x, 212, 3, 3))
    return s


def draw_clouds(surf, t):
    """Fluffy clouds that drift across the park sky."""
    for i, (y, speed, size) in enumerate(((22, 6, 1.0), (46, 4, 0.8), (14, 3, 0.6))):
        x = (t * speed + i * 70) % (LW + 60) - 30
        r = int(7 * size)
        for dx, dy, rr in ((0, 0, r), (r, -3, r + 2), (2 * r, 0, r), (r, 3, r)):
            pygame.draw.circle(surf, (250, 252, 255), (int(x + dx), y + dy), rr)


def make_snow():
    rng = random.Random(11)
    s = pygame.Surface((LW, LH))
    for y in range(LH):                                         # pale winter sky to snow
        f = y / LH
        s.fill((int(170 + 60 * f), int(205 + 40 * f), int(240 + 12 * f)), (0, y, LW, 1))
    for cx, top, w, col in ((30, 20, 70, (150, 165, 200)), (120, 8, 90, (130, 145, 185)),
                            (175, 30, 60, (155, 170, 205))):   # mountains
        pygame.draw.polygon(s, col, [(cx - w, 110), (cx, top), (cx + w, 110)])
        pygame.draw.polygon(s, WHITE, [(cx - w * 0.28, top + 26), (cx, top), (cx + w * 0.28, top + 26),
                                       (cx + 6, top + 20), (cx - 4, top + 28)])
    s.fill((235, 242, 252), (0, 110, LW, LH - 110))             # snowy ground
    for y in range(118, LH, 22):
        s.fill((222, 232, 248), (0, y, LW, 6))
    for x in (6, 158, 20, 170):                                 # pine trees at the sides
        y0 = 96 if x in (6, 158) else 240
        for k in range(3):
            pygame.draw.polygon(s, (35, 100, 70), [(x - 8 + k, y0 + 10 + k * 7), (x + 6, y0 + k * 7),
                                                   (x + 20 - k, y0 + 10 + k * 7)])
            s.fill(WHITE, (x + 4, y0 + 1 + k * 7, 4, 2))
        s.fill((95, 60, 35), (x + 5, y0 + 30, 3, 6))
    for _ in range(70):                                         # snowflakes
        s.fill(WHITE, (rng.randrange(LW), rng.randrange(110), 1, 1))
    return s


def make_beach():
    rng = random.Random(12)
    s = pygame.Surface((LW, LH))
    for y in range(70):                                          # sky
        s.fill((120 + y, 200 + y // 3, 250), (0, y, LW, 1))
    pygame.draw.circle(s, (255, 230, 120), (34, 26), 12)        # sun
    s.fill((40, 150, 210), (0, 70, LW, 50))                     # ocean
    for y in range(76, 120, 9):
        for x in range(rng.randrange(-10, 0), LW, 26):
            s.fill((150, 220, 245), (x, y, 10, 1))
    s.fill(WHITE, (0, 118, LW, 3))                              # foamy waves
    s.fill((245, 222, 160), (0, 121, LW, LH - 121))             # sand
    for _ in range(140):
        s.fill((225, 198, 135), (rng.randrange(LW), rng.randrange(122, LH), 1, 1))
    for x, y in ((24, 260), (150, 200), (90, 300)):              # shells
        pygame.draw.circle(s, (255, 170, 180), (x, y), 3)
        s.fill((230, 130, 150), (x - 1, y - 2, 1, 4))
    # a palm tree
    s.fill((150, 100, 55), (156, 64, 5, 60))
    for dx, dy in ((-18, 6), (18, 6), (-12, -6), (12, -6), (0, -10)):
        pygame.draw.line(s, (40, 150, 70), (158, 64), (158 + dx, 64 + dy), 4)
    pygame.draw.circle(s, (120, 80, 40), (156, 68), 3)
    # a beach umbrella
    pygame.draw.circle(s, (230, 60, 60), (20, 150), 16, draw_top_left=True, draw_top_right=True)
    pygame.draw.circle(s, WHITE, (20, 150), 9, draw_top_left=True, draw_top_right=True)
    s.fill((120, 90, 60), (19, 150, 2, 22))
    return s


def make_volcano():
    rng = random.Random(13)
    s = pygame.Surface((LW, LH))
    for y in range(110):                                         # smoky red sky
        f = y / 110
        s.fill((int(60 + 90 * f), int(20 + 30 * f), int(30 + 10 * f)), (0, y, LW, 1))
    pygame.draw.polygon(s, (70, 45, 45), [(10, 112), (70, 26), (110, 26), (170, 112)])  # volcano
    pygame.draw.polygon(s, (255, 120, 30), [(70, 26), (110, 26), (100, 44), (90, 34), (80, 46)])
    for k in range(5):                                           # lava running down
        x = 76 + k * 7
        pygame.draw.line(s, (255, 90 + k * 20, 20), (x, 30), (x - 6 + k * 3, 70 + k * 6), 2)
    for cx, cy in ((80, 14), (98, 8), (110, 18)):                # smoke
        pygame.draw.circle(s, (90, 80, 80), (cx, cy), 8)
    s.fill((55, 38, 40), (0, 112, LW, LH - 112))                 # dark rock ground
    for _ in range(14):                                          # glowing cracks
        x, y = rng.randrange(LW), rng.randrange(120, LH)
        for k in range(rng.randint(3, 6)):
            nx, ny = x + rng.randint(-6, 6), y + rng.randint(2, 6)
            pygame.draw.line(s, (255, 110, 30), (x, y), (nx, ny), 1)
            x, y = nx, ny
    for _ in range(40):                                          # embers in the sky
        s.fill((255, 180, 60), (rng.randrange(LW), rng.randrange(100), 1, 1))
    return s


def make_moon():
    rng = random.Random(14)
    s = pygame.Surface((LW, LH))
    s.fill((6, 6, 20))
    for _ in range(80):                                          # stars
        g = rng.randrange(90, 230)
        s.fill((g, g, g), (rng.randrange(LW), rng.randrange(100), 1, 1))
    pygame.draw.circle(s, (50, 110, 210), (140, 40), 18)        # the Earth!
    for dx, dy, r in ((-6, -4, 6), (5, 6, 5), (8, -8, 3)):
        pygame.draw.circle(s, (70, 170, 90), (140 + dx, 40 + dy), r)
    pygame.draw.circle(s, WHITE, (134, 26), 3)
    s.fill((150, 150, 160), (0, 100, LW, LH - 100))             # moon ground
    for y in range(106, LH, 30):
        s.fill((140, 140, 152), (0, y, LW, 10))
    for _ in range(18):                                          # craters
        x, y, r = rng.randrange(LW), rng.randrange(112, LH), rng.randint(3, 9)
        pygame.draw.circle(s, (115, 115, 128), (x, y), r)
        pygame.draw.circle(s, (170, 170, 180), (x - 1, y - 1), r, 1)
    # a little flag
    s.fill((200, 200, 210), (18, 70, 2, 34))
    s.fill((230, 60, 60), (20, 70, 14, 9))
    s.fill(WHITE, (20, 73, 14, 2))
    return s


def make_factory():
    rng = random.Random(15)
    s = pygame.Surface((LW, LH))
    s.fill((60, 60, 72))
    for y in range(0, 110, 12):                                    # metal wall panels
        s.fill((70, 70, 84), (0, y, LW, 10))
    for x in range(0, LW, 30):
        s.fill((48, 48, 58), (x, 0, 2, 110))
    for cx, cy, r in ((30, 40, 18), (150, 30, 14), (95, 70, 10)):  # big gears
        for k in range(8):
            a = k * math.pi / 4
            s.fill((150, 140, 110), (cx + math.cos(a) * r - 3, cy + math.sin(a) * r - 3, 6, 6))
        pygame.draw.circle(s, (150, 140, 110), (cx, cy), r)
        pygame.draw.circle(s, (90, 85, 70), (cx, cy), r // 3)
    s.fill((40, 40, 46), (0, 100, LW, 12))                         # a conveyor belt
    for x in range(0, LW, 10):
        s.fill((80, 80, 90), (x, 104, 5, 4))
    for x in range(0, LW, 16):                                     # warning stripes
        pygame.draw.polygon(s, (240, 200, 40), [(x, 112), (x + 8, 112), (x + 2, 118), (x - 6, 118)])
    s.fill((95, 95, 108), (0, 118, LW, LH - 118))                  # metal floor
    for y in range(118, LH, 24):
        s.fill((85, 85, 98), (0, y, LW, 1))
    for _ in range(30):                                            # bolts in the floor
        s.fill((130, 130, 145), (rng.randrange(LW), rng.randrange(120, LH), 2, 2))
    for x in (8, 168):                                             # red warning lights
        pygame.draw.circle(s, (230, 50, 50), (x, 12), 4)
    return s


def make_power():
    """Sparky's power room: humming machines and crackling electricity."""
    rng = random.Random(17)
    s = pygame.Surface((LW, LH))
    for y in range(110):
        s.fill((20 + y // 6, 18, 40 + y // 4), (0, y, LW, 1))
    for x in (20, 90, 160):                                        # tesla coils
        s.fill((120, 120, 140), (x - 4, 40, 8, 66))
        for k in range(5):
            s.fill((200, 120, 60), (x - 7, 46 + k * 11, 14, 4))
        pygame.draw.circle(s, (170, 170, 190), (x, 36), 9)
        pygame.draw.circle(s, (220, 220, 240), (x - 3, 33), 3)
    for x0, x1 in ((20, 90), (90, 160)):                           # lightning between them
        pts, x, y = [], x0, 36
        while x < x1:
            pts.append((x, y))
            x += rng.randint(6, 12)
            y = 36 + rng.randint(-8, 8)
        pts.append((x1, 36))
        pygame.draw.lines(s, (255, 240, 120), False, pts, 2)
        pygame.draw.lines(s, WHITE, False, pts, 1)
    s.fill((45, 40, 70), (0, 110, LW, LH - 110))                   # rubber floor tiles
    for y in range(110, LH, 18):
        for x in range(0 if (y // 18) % 2 else 9, LW, 18):
            s.fill((52, 46, 80), (x, y, 9, 9))
    for x in range(0, LW, 16):                                     # yellow danger stripes
        pygame.draw.polygon(s, (240, 200, 40), [(x, 106), (x + 8, 106), (x + 2, 112), (x - 6, 112)])
    for _ in range(25):                                            # little sparks
        s.fill((255, 240, 120), (rng.randrange(LW), rng.randrange(110), 1, 1))
    return s


def make_throne():
    """Octo's throne room: the final boss arena."""
    rng = random.Random(18)
    s = pygame.Surface((LW, LH))
    for y in range(LH):
        f = y / LH
        s.fill((int(40 + 30 * f), int(10 + 10 * f), int(60 + 30 * f)), (0, y, LW, 1))
    # a giant octopus logo on the wall
    pygame.draw.circle(s, (120, 60, 160), (LW // 2, 50), 26)
    for k in range(8):
        x = LW // 2 - 28 + k * 8
        pygame.draw.line(s, (120, 60, 160), (x + 4, 66), (x + (k % 3 - 1) * 4, 96), 4)
    s.fill((230, 50, 50), (LW // 2 - 11, 44, 7, 6))                # glowing red eyes
    s.fill((230, 50, 50), (LW // 2 + 5, 44, 7, 6))
    for x in (12, 168):                                            # purple flames on torches
        s.fill((110, 90, 70), (x - 2, 40, 4, 40))
        pygame.draw.circle(s, (200, 110, 255), (x, 36), 6)
        pygame.draw.circle(s, (255, 200, 255), (x, 36), 3)
    s.fill((60, 30, 70), (0, 108, LW, 4))
    for y in range(112, LH, 22):                                   # a checkered boss floor
        for x in range(0 if (y // 22) % 2 else 22, LW, 44):
            s.fill((70, 40, 90), (x, y, 22, 22))
    pygame.draw.rect(s, (230, 50, 50), (2, 112, LW - 4, LH - 114), 1)   # glowing red border
    for _ in range(40):
        s.fill((200, 120, 255), (rng.randrange(LW), rng.randrange(105), 1, 1))
    return s


def make_backyard():
    rng = random.Random(19)
    s = pygame.Surface((LW, LH))
    for y in range(80):
        s.fill((130 + y // 2, 200 + y // 6, 250), (0, y, LW, 1))
    pygame.draw.circle(s, (255, 230, 120), (150, 22), 11)
    for cx, cy in ((40, 22), (95, 34)):
        for dx, r in ((-8, 6), (0, 8), (8, 6)):
            pygame.draw.circle(s, WHITE, (cx + dx, cy), r)
    s.fill((150, 100, 55), (0, 62, LW, 44))                         # a wooden fence
    for x in range(0, LW, 12):
        s.fill((175, 120, 70), (x + 1, 60, 10, 46))
        pygame.draw.polygon(s, (175, 120, 70), [(x + 1, 60), (x + 6, 54), (x + 11, 60)])
    s.fill((120, 80, 45), (0, 74, LW, 3))
    s.fill((120, 80, 45), (0, 94, LW, 3))
    s.fill((80, 170, 80), (0, 106, LW, LH - 106))                   # grass
    for y in range(110, LH, 20):
        s.fill((72, 160, 72), (0, y, LW, 8))
    for _ in range(26):                                             # flowers
        x, y = rng.randrange(LW), rng.randrange(112, LH)
        s.fill(rng.choice(((255, 220, 90), (255, 150, 190), WHITE)), (x, y, 2, 2))
    s.fill((60, 60, 70), (150, 82, 22, 12))                         # the barbecue grill
    s.fill((40, 40, 50), (153, 94, 2, 12))
    s.fill((40, 40, 50), (167, 94, 2, 12))
    for k in range(3):
        pygame.draw.circle(s, (180, 180, 190), (156 + k * 6, 76 - k * 4), 2)
    return s


def make_arcade():
    rng = random.Random(20)
    s = pygame.Surface((LW, LH))
    s.fill((24, 14, 44))
    for i, col in enumerate(((255, 80, 160), (80, 220, 255), (255, 220, 90), (120, 255, 120))):
        x = 8 + i * 44                                              # arcade machines
        s.fill((50, 40, 80), (x, 30, 32, 76))
        s.fill(col, (x + 4, 36, 24, 18))
        s.fill(DARK, (x + 6, 38, 20, 14))
        s.fill(col, (x + 9, 43, 5, 4))
        s.fill(col, (x + 18, 46, 4, 2))
        pygame.draw.circle(s, (230, 50, 50), (x + 10, 66), 3)
        pygame.draw.circle(s, (90, 190, 90), (x + 22, 66), 3)
        s.fill(col, (x, 28, 32, 2))
    pygame.draw.line(s, (255, 80, 160), (10, 12), (170, 12), 2)    # neon lights
    pygame.draw.line(s, (80, 220, 255), (10, 18), (170, 18), 1)
    s.fill((30, 20, 60), (0, 108, LW, LH - 108))                    # space carpet
    for _ in range(60):
        x, y = rng.randrange(LW), rng.randrange(110, LH)
        col = rng.choice(((255, 80, 160), (80, 220, 255), (255, 220, 90), (120, 255, 120)))
        if rng.random() < 0.5:
            s.fill(col, (x, y, 3, 1))
        else:
            pygame.draw.circle(s, col, (x, y), 2, 1)
    return s


def make_pool():
    s = pygame.Surface((LW, LH))
    s.fill((235, 235, 225))                                         # pool deck
    for x in range(0, LW, 14):
        s.fill((220, 220, 210), (x, 0, 1, 104))
    for x, col in ((24, (230, 50, 50)), (150, (255, 220, 90))):      # umbrellas + chairs
        pygame.draw.circle(s, col, (x, 40), 14, draw_top_left=True, draw_top_right=True)
        s.fill((120, 90, 60), (x - 1, 40, 2, 24))
        s.fill((80, 160, 230), (x - 12, 72, 24, 8))
    s.fill((150, 150, 160), (86, 66, 2, 40))                        # a ladder
    s.fill((150, 150, 160), (96, 66, 2, 40))
    for y in (74, 84, 94):
        s.fill((150, 150, 160), (86, y, 12, 2))
    s.fill((60, 170, 230), (0, 104, LW, LH - 104))                  # the water
    s.fill((200, 230, 245), (0, 104, LW, 3))
    for y in range(112, LH, 14):
        for x in range(-10 + (y % 28), LW, 30):
            s.fill((120, 210, 245), (x, y, 14, 1))
    pygame.draw.circle(s, (255, 110, 170), (30, 200), 8, 3)         # a floatie ring
    pygame.draw.circle(s, (255, 220, 90), (150, 280), 8, 3)
    return s


def make_rooftop():
    rng = random.Random(21)
    s = pygame.Surface((LW, LH))
    for y in range(110):
        s.fill((10, 14 + y // 8, 40 + y // 3), (0, y, LW, 1))
    for _ in range(50):
        s.fill(WHITE, (rng.randrange(LW), rng.randrange(60), 1, 1))
    pygame.draw.circle(s, (250, 245, 210), (148, 22), 10)
    pygame.draw.circle(s, (10, 16, 46), (152, 19), 9)               # a crescent moon
    x = 0
    while x < LW:                                                   # the city skyline
        w, h = rng.randint(14, 26), rng.randint(30, 70)
        s.fill((25, 25, 45), (x, 106 - h, w, h))
        for wy in range(106 - h + 4, 104, 7):
            for wx in range(x + 3, x + w - 3, 6):
                if rng.random() < 0.5:
                    s.fill((255, 220, 120), (wx, wy, 2, 3))
        x += w + 2
    s.fill((70, 70, 80), (0, 106, LW, LH - 106))                    # the roof
    s.fill((150, 150, 160), (0, 106, LW, 3))
    pygame.draw.circle(s, (230, 200, 60), (LW // 2, 215), 30, 2)   # a helicopter pad
    draw_text(s, "H", 4, (230, 200, 60), LW // 2, 215)
    for x in (10, 170):
        pygame.draw.circle(s, (230, 50, 50), (x, 112), 3)
    return s


def make_lab():
    rng = random.Random(16)
    s = pygame.Surface((LW, LH))
    for y in range(110):                                           # deep blue water
        s.fill((10, 40 + y // 3, 80 + y // 2), (0, y, LW, 1))
    for cx in (40, 140):                                           # round windows
        pygame.draw.circle(s, (120, 130, 150), (cx, 50), 30)
        pygame.draw.circle(s, (20, 90, 150), (cx, 50), 26)
        for k in range(8):
            a = k * math.pi / 4
            s.fill((170, 175, 190), (cx + math.cos(a) * 28 - 1, 50 + math.sin(a) * 28 - 1, 3, 3))
    for x, y in ((30, 45), (150, 58)):                             # fish outside
        pygame.draw.ellipse(s, (255, 150, 60), (x, y, 12, 6))
        pygame.draw.polygon(s, (255, 150, 60), [(x, y + 3), (x - 4, y), (x - 4, y + 6)])
    for _ in range(25):                                            # bubbles
        x, y = rng.randrange(LW), rng.randrange(105)
        pygame.draw.circle(s, (150, 210, 240), (x, y), rng.randint(1, 2), 1)
    s.fill((70, 80, 100), (0, 100, LW, 10))                        # pipes
    s.fill((110, 120, 140), (0, 102, LW, 3))
    s.fill((60, 70, 90), (0, 110, LW, LH - 110))                   # metal floor
    for y in range(110, LH, 20):
        s.fill((52, 60, 80), (0, y, LW, 1))
    for x in range(0, LW, 30):
        s.fill((52, 60, 80), (x, 110, 1, LH - 110))
    for _ in range(12):                                            # little glowing lights
        s.fill((90, 220, 200), (rng.randrange(LW), rng.randrange(115, LH), 2, 1))
    return s


def _sky(s, top, bottom, h):
    for y in range(h):
        k = y / max(1, h - 1)
        s.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, bottom)), (0, y, LW, 1))


def make_candy():
    rng = random.Random(70)
    s = pygame.Surface((LW, LH))
    _sky(s, (255, 190, 230), (255, 235, 245), 110)
    for x in range(0, LW, 22):                                       # gumdrop hills
        pygame.draw.circle(s, rng.choice([(255, 120, 170), (150, 220, 140), (180, 140, 255)]),
                           (x + 8, 110), rng.randint(12, 20))
    s.fill((255, 245, 210), (0, 106, LW, LH - 106))                 # frosting ground
    for _ in range(40):                                              # sprinkles
        c = rng.choice([(255, 90, 140), (90, 180, 255), (255, 220, 70), (120, 220, 120)])
        x, y = rng.randrange(LW), rng.randrange(112, LH)
        s.fill(c, (x, y, 3, 1))
    for x, y in ((24, 150), (156, 260), (30, 290), (150, 140)):     # lollipops
        s.fill(WHITE, (x - 1, y, 2, 14))
        pygame.draw.circle(s, (255, 90, 140), (x, y), 7)
        pygame.draw.circle(s, WHITE, (x, y), 4, 1)
    return s


def make_castle():
    s = pygame.Surface((LW, LH))
    _sky(s, (120, 70, 160), (250, 160, 210), 110)
    for x in (20, 70, 120):                                          # candy towers
        s.fill((255, 170, 210), (x, 40, 40, 70))
        for y in range(44, 108, 8):
            s.fill((255, 120, 180), (x, y, 40, 3))
        pygame.draw.polygon(s, (190, 90, 220), [(x - 4, 42), (x + 44, 42), (x + 20, 14)])
    s.fill((120, 60, 50), (84, 80, 12, 30))                         # the door
    s.fill((200, 140, 110), (0, 106, LW, LH - 106))                 # cookie floor
    for y in range(110, LH, 24):
        for x in range(-12 + (y % 48), LW, 48):
            s.fill((170, 110, 80), (x, y, 24, 12))
    return s


def make_jungle():
    rng = random.Random(80)
    s = pygame.Surface((LW, LH))
    _sky(s, (120, 200, 240), (220, 240, 200), 100)
    pygame.draw.polygon(s, (110, 90, 80), [(110, 100), (150, 40), (190, 100)])   # a far volcano
    s.fill((60, 140, 60), (0, 96, LW, LH - 96))
    for _ in range(70):
        x, y = rng.randrange(LW), rng.randrange(100, LH)
        s.fill((40, 110, 45), (x, y, rng.randint(3, 8), 2))
    for x in (12, 168):                                              # palm trees
        s.fill((120, 80, 40), (x - 2, 60, 4, 50))
        for dx in (-14, -7, 7, 14):
            pygame.draw.line(s, (40, 150, 60), (x, 60), (x + dx, 66 + abs(dx) // 3), 3)
    return s


def make_cave():
    rng = random.Random(81)
    s = pygame.Surface((LW, LH))
    _sky(s, (40, 20, 20), (90, 40, 30), 110)
    for x in range(0, LW, 16):                                       # pointy rocks
        pygame.draw.polygon(s, (60, 40, 35), [(x, 0), (x + 16, 0), (x + 8, rng.randint(14, 30))])
    s.fill((80, 55, 45), (0, 106, LW, LH - 106))
    for _ in range(14):                                              # glowing lava cracks
        x, y = rng.randrange(LW), rng.randrange(115, LH)
        pygame.draw.line(s, (255, 120, 40), (x, y), (x + rng.randint(-10, 10), y + 6), 2)
    for x, y in ((30, 140), (150, 290)):                             # big bones
        s.fill((235, 225, 200), (x - 8, y, 16, 3))
        for ex in (x - 9, x + 8):
            pygame.draw.circle(s, (235, 225, 200), (ex, y + 1), 3)
    return s


def make_camp():
    rng = random.Random(90)
    s = pygame.Surface((LW, LH))
    _sky(s, (130, 200, 250), (210, 235, 250), 100)
    for x in range(-10, LW, 18):                                     # pine trees
        h = rng.randint(30, 50)
        pygame.draw.polygon(s, (30, 100, 60), [(x, 100), (x + 18, 100), (x + 9, 100 - h)])
    s.fill((110, 170, 80), (0, 98, LW, LH - 98))
    s.fill((70, 140, 220), (0, 270, LW, 50))                        # the lake
    for x in range(0, LW, 20):
        s.fill((150, 200, 250), (x + (x % 40) // 4, 285, 10, 1))
    pygame.draw.polygon(s, (230, 120, 50), [(18, 160), (58, 160), (38, 128)])    # a tent
    pygame.draw.polygon(s, (120, 50, 20), [(34, 160), (42, 160), (38, 146)])
    return s


def make_campfire():
    rng = random.Random(91)
    s = pygame.Surface((LW, LH))
    _sky(s, (10, 10, 40), (40, 30, 70), 110)
    for _ in range(50):
        s.fill(WHITE, (rng.randrange(LW), rng.randrange(80), 1, 1))
    for x in range(-10, LW, 16):
        pygame.draw.polygon(s, (10, 30, 25), [(x, 108), (x + 16, 108), (x + 8, 108 - rng.randint(28, 46))])
    s.fill((45, 60, 40), (0, 106, LW, LH - 106))
    for r, c in ((40, (70, 60, 40)), (24, (100, 70, 40))):           # the warm glow
        pygame.draw.circle(s, c, (LW // 2, 300), r)
    for dx in (-10, 0, 10):                                          # logs and fire
        pygame.draw.polygon(s, (255, 150, 40), [(LW // 2 + dx - 5, 304), (LW // 2 + dx + 5, 304),
                                                (LW // 2 + dx, 288)])
    s.fill((110, 60, 30), (LW // 2 - 14, 304, 28, 4))
    return s


def make_cup():
    rng = random.Random(100)
    s = pygame.Surface((LW, LH))
    _sky(s, (20, 20, 60), (60, 40, 110), 110)
    for row in range(5):                                             # a giant crowd
        for x in range(0, LW, 6):
            c = rng.choice([(255, 200, 150), (200, 140, 100), (140, 90, 60), (255, 220, 90),
                            (120, 200, 255)])
            s.fill(c, (x + row % 2 * 3, 50 + row * 11, 4, 5))
    for x in (20, 160):                                              # spotlights
        pygame.draw.polygon(s, (90, 80, 140), [(x - 3, 0), (x + 3, 0), (LW // 2 + 20, 106),
                                               (LW // 2 - 20, 106)])
    s.fill((30, 100, 180), (0, 106, LW, LH - 106))
    s.fill(YELLOW, (0, 106, LW, 2))
    draw_trophy(s, LW // 2, 30, 1)
    return s


def make_glitch():
    rng = random.Random(110)
    s = pygame.Surface((LW, LH))
    s.fill((10, 10, 20))
    for _ in range(140):                                             # broken pixels everywhere
        c = rng.choice([(60, 220, 220), (220, 60, 220), (40, 255, 120), (255, 255, 255), (30, 30, 60)])
        s.fill(c, (rng.randrange(LW), rng.randrange(LH), rng.randint(2, 30), rng.randint(1, 4)))
    for y in range(0, LH, 3):                                        # TV lines
        s.fill((0, 0, 0), (0, y, LW, 1))
    return s


def make_league():
    rng = random.Random(120)
    s = pygame.Surface((LW, LH))
    _sky(s, (40, 20, 60), (90, 50, 110), 110)
    for i, x in enumerate(range(8, LW, 34)):                         # hanging banners
        col = [(200, 50, 70), (60, 120, 220), (255, 200, 60), (90, 180, 90), (170, 90, 220)][i % 5]
        s.fill(col, (x, 0, 20, 50))
        pygame.draw.polygon(s, col, [(x, 50), (x + 20, 50), (x + 10, 60)])
        draw_trophy(s, x + 10, 24, 1)
    for row in range(3):                                             # the crowd
        for x in range(0, LW, 6):
            s.fill(rng.choice([(255, 200, 150), (200, 140, 100), (140, 90, 60), (255, 220, 90)]),
                   (x + row % 2 * 3, 72 + row * 10, 4, 5))
    s.fill((110, 40, 60), (0, 106, LW, LH - 106))                    # a red carpet floor
    for x in range(0, LW, 30):
        s.fill((130, 55, 75), (x, 106, 2, LH - 106))
    s.fill((255, 200, 60), (0, 106, LW, 2))
    return s


def make_hall():
    s = pygame.Surface((LW, LH))
    _sky(s, (60, 45, 20), (140, 105, 50), 110)
    for x in range(10, LW, 40):                                      # golden pillars
        s.fill((230, 190, 90), (x, 10, 12, 96))
        s.fill((255, 230, 140), (x + 2, 10, 3, 96))
        s.fill((200, 160, 70), (x - 3, 6, 18, 5))
    for x in (32, 72, 112, 152):                                     # famous paddles on the wall
        pygame.draw.circle(s, (120, 80, 40), (x, 52), 9)
        pygame.draw.circle(s, (255, 220, 90), (x, 52), 7)
    draw_trophy(s, LW // 2, 80, 2)
    s.fill((170, 130, 60), (0, 106, LW, LH - 106))                   # shiny gold floor
    for y in range(110, LH, 16):
        for x in range((y // 16) % 2 * 16, LW, 32):
            s.fill((190, 150, 75), (x, y, 16, 16))
    return s


def background(level):
    if level not in _backgrounds:
        maker = {"EASY": make_meadow, "MEDIUM": make_ocean, "HARD": make_space,
                 "PARK": make_park, "STADIUM": make_stadium, "SNOW": make_snow,
                 "BEACH": make_beach, "VOLCANO": make_volcano, "MOON": make_moon,
                 "FACTORY": make_factory, "LAB": make_lab, "POWER": make_power,
                 "THRONE": make_throne, "BACKYARD": make_backyard, "ARCADE": make_arcade,
                 "POOL": make_pool, "ROOFTOP": make_rooftop, "CANDY": make_candy,
                 "CASTLE": make_castle, "JUNGLE": make_jungle, "CAVE": make_cave,
                 "CAMP": make_camp, "CAMPFIRE": make_campfire, "CUP": make_cup,
                 "GLITCH": make_glitch, "LEAGUE": make_league, "HALL": make_hall}[level]
        _backgrounds[level] = maker()
    return _backgrounds[level]


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


# ---------------------------------------------------------------
# Menu music: a little 8-bit tune, written as notes
# ---------------------------------------------------------------
# Each song is 32 steps long and loops. "lead" is the tune (None = rest),
# "bass" notes last 2 steps each, drums: K = kick, H = hi-hat.
# "duty" changes the sound of the tune: 0.5 = bright, smaller = thinner.
SONGS = {
    # the menu: cheerful
    "menu": dict(step=0.2, duty=0.5, lead=[
        "E5", "G5", "C6", "G5", "E5", "G5", "A5", "G5",
        "F5", "A5", "C6", "A5", "F5", "A5", "D6", "C6",
        "E5", "G5", "C6", "E6", "D6", "C6", "B5", "G5",
        "A5", "B5", "C6", "D6", "C6", "B5", "C6", None],
        bass=["C3", "G3", "C3", "G3", "F2", "C3", "F2", "C3",
              "C3", "G3", "C3", "G3", "G2", "D3", "C3", "C3"],
        drums=["K", None, "H", None, "K", "K", "H", None] * 4),
    # Easy - grassy meadow: happy and skipping
    "EASY": dict(step=0.19, duty=0.5, lead=[
        "C6", "A5", "G5", "E5", "G5", "A5", "C6", None,
        "D6", "C6", "A5", "G5", "A5", None, "G5", None,
        "E5", "G5", "A5", "C6", "D6", "E6", "D6", "C6",
        "A5", "G5", "E5", "G5", "C6", None, None, None],
        bass=["C3", "G3", "C3", "G3", "F3", "C3", "F3", "C3",
              "A2", "E3", "A2", "E3", "G2", "D3", "C3", "C3"],
        drums=["K", None, "H", None, None, None, "H", None] * 4),
    # Medium - deep ocean: flowing waves going up and down
    "MEDIUM": dict(step=0.21, duty=0.25, lead=[
        "A4", "C5", "E5", "A5", "G5", "E5", "C5", "E5",
        "F4", "A4", "C5", "F5", "E5", "C5", "A4", "C5",
        "G4", "B4", "D5", "G5", "F5", "D5", "B4", "D5",
        "E5", "G#5", "B5", "E6", "D6", "B5", "G#5", "E5"],
        bass=["A2", "A2", "E3", "E3", "F2", "F2", "C3", "C3",
              "G2", "G2", "D3", "D3", "E2", "E2", "B2", "B2"],
        drums=["K", None, None, "H", "K", None, "H", None] * 4),
    # Hard - outer space: fast and exciting
    "HARD": dict(step=0.14, duty=0.125, lead=[
        "E5", "E5", "G5", "E5", "B5", "E5", "A5", "G5",
        "E5", "E5", "G5", "E5", "D6", "C6", "B5", "A5",
        "C5", "C5", "E5", "C5", "G5", "C5", "F#5", "E5",
        "D5", "D5", "F#5", "D5", "A5", "G5", "F#5", "D5"],
        bass=["E2", "E3", "E2", "E3", "E2", "E3", "E2", "E3",
              "C2", "C3", "C2", "C3", "D2", "D3", "D2", "D3"],
        drums=["K", "H", "H", "H", "K", "H", "K", "H"] * 4),
}


# ---------------------------------------------------------------
# 30 menu songs! The menu plays a different one every 5 minutes.
# Song 1 is the tune above; the other 29 are written by this little
# song maker, each from its own seed so they always sound the same.
# ---------------------------------------------------------------
MENU_SONG_NAMES = [
    "PADDLE PALS THEME", "SUNNY DAY", "PIXEL PARTY", "MOON BOUNCE", "TACO TUESDAY",
    "ROBOT DANCE", "OCEAN BREEZE", "TURBO TIME", "CANDY CLOUDS", "DINO STOMP",
    "STARLIGHT", "SNOWBALL FIGHT", "ROCKET RIDE", "LAZY RIVER", "BOSS BATTLE",
    "HAPPY FEET", "MIDNIGHT ARCADE", "BUBBLE POP", "JUNGLE DRUMS", "GOLDEN PADDLE",
    "SPACE TACOS", "RAINY WINDOW", "CAMPFIRE SONG", "LEVEL UP", "SPEEDY PANDA",
    "CRYSTAL CAVE", "SUPER HERO", "SILLY SOCKS", "VICTORY LAP", "SEE YOU SOON",
]
MENU_SONGS = ["menu"] + ["menu%d" % i for i in range(2, len(MENU_SONG_NAMES) + 1)]
MENU_SONG_SECONDS = 300            # a new song every 5 minutes

_SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "mixo": [0, 2, 4, 5, 7, 9, 10],
}
_PROGRESSIONS = {                  # chords, as steps of the scale (0 = home)
    "major": [[0, 4, 5, 3], [0, 3, 4, 0], [0, 5, 3, 4], [5, 3, 0, 4], [0, 3, 5, 4], [3, 4, 0, 0]],
    "minor": [[0, 5, 6, 4], [0, 3, 4, 0], [0, 6, 5, 6], [0, 3, 6, 4], [5, 6, 0, 0]],
    "dorian": [[0, 3, 0, 3], [0, 6, 3, 0], [0, 1, 0, 6]],
    "mixo": [[0, 6, 3, 0], [0, 3, 6, 0], [0, 4, 6, 3]],
}
_DRUMS = [
    ["K", None, "H", None, "K", "K", "H", None],
    ["K", None, "H", None, None, None, "H", None],
    ["K", "H", "H", "H", "K", "H", "K", "H"],
    ["K", None, None, "H", "K", None, "H", None],
    ["K", "H", None, "H", "K", "H", None, "H"],
    ["K", None, "K", "H", None, "K", "H", None],
    [None, None, "H", None, None, None, "H", None],
]
_NAMES12 = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _midi_name(m):
    return "%s%d" % (_NAMES12[m % 12], m // 12 - 1)


def make_menu_song(number):
    """Write a 32-step song from a seed: a key, chords, a tune, bass and drums."""
    rng = random.Random(1000 + number * 37)
    mode = rng.choice(["major", "major", "minor", "dorian", "mixo", "major", "minor"])
    scale = _SCALES[mode]
    root = 60 + rng.choice([0, 2, 4, 5, 7, 9, -3, -1])          # the key
    prog = rng.choice(_PROGRESSIONS[mode])
    style = rng.choice(["arp", "steps", "motif", "bouncy", "motif"])

    def deg(d, octave=0):
        """A note of the scale: d can go past 7 to climb higher."""
        return root + scale[d % 7] + 12 * (d // 7 + octave)

    motif = [rng.choice([0, 1, 2, 2, 4, -1, 3]) for _ in range(8)]
    rests = {i for i in range(8) if rng.random() < 0.18 and i not in (0, 4)}
    lead = []
    for bar, chord in enumerate(prog):
        tones = [chord, chord + 2, chord + 4, chord + 7]
        for i in range(8):
            if style == "arp":
                d = tones[[0, 1, 2, 3, 2, 1, 2, 1][i]]
            elif style == "bouncy":
                d = tones[0] + 7 if i % 2 else tones[rng.randrange(3)]
            elif style == "steps":
                d = (tones[0] if i == 0 else lead_deg + rng.choice([-1, 1, 1, 2, -2]))
            else:                                               # a little motif that follows the chords
                d = chord + motif[i]
            lead_deg = d
            last_bar = bar == len(prog) - 1
            if (i in rests and style != "arp") or (last_bar and i == 7):
                lead.append(None)
            else:
                m = deg(d, 0)
                while m < 72:                                   # keep the tune up high
                    m += 12
                while m > 91:
                    m -= 12
                lead.append(_midi_name(m))
    bass_style = rng.choice(["root5", "octave", "walk"])
    bass = []
    for chord in prog:
        r = deg(chord, -2)
        while r > 55:
            r -= 12
        if bass_style == "root5":
            pat = [r, r + 7, r, r + 7]
        elif bass_style == "octave":
            pat = [r, r + 12, r, r + 12]
        else:
            pat = [r, deg(chord + 2, -2), deg(chord + 4, -2), r + 12]
            pat = [p - 12 if p > 60 else p for p in pat]
        bass += [_midi_name(p) for p in pat]
    drums = rng.choice(_DRUMS) * 4
    step = rng.choice([0.14, 0.16, 0.17, 0.18, 0.19, 0.2, 0.22])
    duty = rng.choice([0.5, 0.5, 0.25, 0.125])
    return dict(step=step, duty=duty, lead=lead, bass=bass, drums=drums)


for _i, _name in enumerate(MENU_SONGS[1:], start=2):
    SONGS[_name] = make_menu_song(_i)


def menu_song_now(now=None):
    """Which menu song is on right now: it changes every 5 minutes."""
    now = time.time() if now is None else now
    return MENU_SONGS[int(now // MENU_SONG_SECONDS) % len(MENU_SONGS)]


TRACKS = ("lead", "bass", "drums")
NOTE_NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_freq(name):
    """'A4' -> 440.0. A '#' after the letter means a little higher (sharp)."""
    midi = 12 * (int(name[-1]) + 1) + NOTE_NAMES[name[0]] + (1 if "#" in name else 0)
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------------------------------------------------------------
# Beepy sounds, made from square waves in code
# ---------------------------------------------------------------
class Sounds:
    def __init__(self):
        self.ok = False
        self.bank = {}
        self.music = {}
        self.music_todo = []
        self.music_playing = False
        self.current_song = None
        self.music_volume = 1.0
        self.sfx_volume = 1.0
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            init = pygame.mixer.get_init()
            if not init:
                return
            self.rate, self.fmt, self.channels = init
            # The recipes for each beep. They are built a few at a time
            # (see tick) so the game never freezes while making them.
            self.recipes = {
                "click": ([(880, 0.03), (1320, 0.05)], 0.15),
                "beep": ([(587, 0.07)], 0.15),
                "go": ([(1175, 0.14)], 0.18),
                "wall": ([(392, 0.04)], 0.15),
                "score": ([(660, 0.08), (440, 0.08), (262, 0.18)], 0.2),
                "win": ([(523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.3)], 0.2),
            }
            self.recipes["coin"] = ([(988, 0.06), (1319, 0.14)], 0.18)
            # a big victory tune
            self.recipes["fanfare"] = ([(523, 0.12), (659, 0.12), (784, 0.12), (1047, 0.2), (1319, 0.06),
                                        (784, 0.1), (1047, 0.45)], 0.22)
            self.recipes["trick"] = ([(660, 0.05), (880, 0.05), (1175, 0.05), (1568, 0.15)], 0.2)
            self.recipes["bang"] = ([(1400, 0.04), (180, 0.08), (120, 0.12), (90, 0.16)], 0.25)
            self.recipes["meow"] = ([(950, 0.05), (820, 0.06), (700, 0.08), (560, 0.12)], 0.2)
            self.recipes["chest"] = ([(392, 0.08), (523, 0.08), (659, 0.08), (784, 0.08),
                                      (1047, 0.25)], 0.2)
            self.recipes["shake"] = ([(180, 0.04)], 0.15)
            # meme sounds: (start pitch, end pitch, seconds, wobble) - pitch 0 is a gap
            self.slides = {
                "meme_boom": ([(130, 38, 0.55, 0)], 0.32),
                "meme_bruh": ([(210, 150, 0.32, 14)], 0.25),
                "meme_horn": ([(466, 466, 0.13, 3), (0, 0, 0.04, 0), (466, 466, 0.13, 3),
                               (0, 0, 0.04, 0), (466, 470, 0.35, 3)], 0.2),
                "meme_slide": ([(380, 1700, 0.42, 0)], 0.18),
                "meme_bonk": ([(1100, 320, 0.09, 0)], 0.25),
                "meme_oof": ([(330, 190, 0.22, 0)], 0.25),
                "meme_sad": ([(392, 392, 0.25, 0), (370, 370, 0.25, 0), (349, 349, 0.25, 0),
                              (330, 320, 0.6, 9)], 0.18),
                "meme_boing": ([(200, 700, 0.12, 0), (700, 250, 0.25, 30)], 0.2),
            }
            for name in self.slides:
                self.recipes[name] = None
            for i in range(6):
                self.recipes["paddle%d" % i] = ([(523 * (1.12 ** i), 0.06)], 0.2)
            self.todo = list(self.recipes)
            # Music: 3 tracks (tune, bass, drums) on their own channels
            self.music = {}
            # build the menu song first, then the level songs
            self.music_todo = [(song, t) for song in SONGS if song not in MENU_SONGS[1:]
                               for t in TRACKS]
            self.music_playing = False
            pygame.mixer.set_reserved(3)
            self.music_channels = [pygame.mixer.Channel(i) for i in range(3)]
            self.ok = True
        except Exception as err:  # no sound is OK: the game still works
            print("Sound is off:", err)

    def build(self, name):
        try:
            if name in getattr(self, "slides", {}):
                parts, vol = self.slides[name]
                self.bank[name] = self.make_slides(parts, vol)
            else:
                notes, vol = self.recipes[name]
                self.bank[name] = self.make(notes, vol)
        except Exception as err:
            print("Sound", name, "is off:", err)
            self.bank[name] = None
        if name in self.todo:
            self.todo.remove(name)

    def tick(self):
        """Build one waiting sound or music track. Called once a frame."""
        if not self.ok:
            return
        if self.todo:
            self.build(self.todo[0])
        elif self.music_todo:
            song, track = self.music_todo.pop(0)
            try:
                self.music[(song, track)] = self.make_track(song, track)
                self.music[(song, track)].set_volume(self.music_volume)
            except Exception as err:
                print("Music", song, track, "is off:", err)
                self.music[(song, track)] = None

    def music_ready(self, song="menu"):
        return self.ok and all(self.music.get((song, t)) is not None for t in TRACKS)

    def want(self, song):
        """Get a menu song ready, and forget the other extra menu songs."""
        if not self.ok or song not in MENU_SONGS[1:]:
            return
        for name in MENU_SONGS[1:]:
            if name != song and name != self.current_song:
                for t in TRACKS:
                    self.music.pop((name, t), None)
                self.music_todo = [job for job in self.music_todo if job[0] != name]
        for t in TRACKS:
            if (song, t) not in self.music and (song, t) not in self.music_todo:
                self.music_todo.insert(0, (song, t))

    def set_volumes(self, music, sfx):
        """music and sfx go from 0.0 (silent) to 1.0 (loudest)."""
        self.music_volume = music
        self.sfx_volume = sfx
        for snd in self.music.values():
            if snd is not None:
                snd.set_volume(music)

    def start_music(self, song="menu"):
        """Play a song on a loop. Switching songs swaps straight over."""
        if self.music_playing and self.current_song == song:
            return
        if not self.music_ready(song):
            return
        for ch, t in zip(self.music_channels, TRACKS):
            snd = self.music[(song, t)]
            snd.set_volume(self.music_volume)
            ch.play(snd, loops=-1)
        self.music_playing = True
        self.current_song = song

    def stop_music(self):
        if self.ok and self.music_playing:
            for ch in self.music_channels:
                ch.fadeout(300)
            self.music_playing = False
            self.current_song = None

    def sample_format(self, vol):
        fmt = self.fmt
        if fmt in (32, -32) or abs(fmt) > 32:
            return "f", vol, 0.0
        if fmt == 8:
            return "B", 127 * vol, 128
        if fmt == -8:
            return "b", 127 * vol, 0
        if fmt == 16:
            return "H", 32767 * vol, 32768
        return "h", 32767 * vol, 0

    def square(self, kind, mid, amp, freq, n, duty=0.5):
        """n samples of a square wave, built quickly by repeating one wave."""
        period = max(2, int(round(self.rate / freq)))
        hi, lo = mid + amp, mid - amp
        if kind != "f":
            hi, lo = int(hi), int(lo)
        half = max(1, int(period * duty))
        one = [hi] * (half * self.channels) + [lo] * ((period - half) * self.channels)
        reps = n // period + 1
        return (array(kind, one) * reps)[:n * self.channels]

    def make_track(self, song_name, name):
        song = SONGS[song_name]
        step_n = int(self.rate * song["step"])
        vol = {"lead": 0.11, "bass": 0.15, "drums": 0.11}[name]
        kind, peak, mid = self.sample_format(vol)
        silence = array(kind, [mid if kind == "f" else int(mid)]) * self.channels
        out = array(kind)

        def note(freq, n, fades=(1.0, 0.8, 0.6, 0.4), duty=0.5):
            sound_n = int(n * 0.85)             # short gap so notes sound separate
            part = sound_n // len(fades)
            for f in fades:
                out.extend(self.square(kind, mid, peak * f, freq, part, duty))
            out.extend(silence * (n - part * len(fades)))

        if name == "lead":
            for n_ in song["lead"]:
                if n_ is None:
                    out.extend(silence * step_n)
                else:
                    note(note_freq(n_), step_n, duty=song["duty"])
        elif name == "bass":
            for n_ in song["bass"]:
                note(note_freq(n_), step_n * 2, fades=(1.0, 0.9, 0.8, 0.6))
        else:
            rng = random.Random(4)
            hat_n = int(self.rate * 0.03)
            hat = array(kind)
            for i in range(hat_n):
                v = mid + rng.choice((-1, 1)) * peak * 0.6 * (1 - i / hat_n)
                for _ in range(self.channels):
                    hat.append(v if kind == "f" else int(v))
            for d in song["drums"]:
                if d == "K":
                    kick_n = int(self.rate * 0.08)
                    for f in (150, 110, 80, 55):
                        out.extend(self.square(kind, mid, peak, f, kick_n // 4))
                    out.extend(silence * (step_n - (kick_n // 4) * 4))
                elif d == "H":
                    out.extend(hat)
                    out.extend(silence * (step_n - hat_n))
                else:
                    out.extend(silence * step_n)
        return pygame.mixer.Sound(buffer=out.tobytes())

    def make(self, notes, vol=0.2):
        kind, peak, mid = self.sample_format(vol)
        out = array(kind)
        for freq, dur in notes:
            n = int(self.rate * dur)
            period = self.rate / freq
            attack = max(1, int(self.rate * 0.004))
            env = 0.0
            for i in range(n):
                if i % 16 == 0:   # work out the fade every 16 samples (faster)
                    env = min(1.0, i / attack) * (1.0 - i / n) ** 1.5 * peak
                value = mid + (env if (i % period) < period / 2 else -env)
                if kind != "f":
                    value = int(value)
                for _ in range(self.channels):
                    out.append(value)
        return pygame.mixer.Sound(buffer=out.tobytes())

    def make_slides(self, parts, vol=0.2):
        """Sounds that slide up or down in pitch (for the silly meme sounds)."""
        kind, peak, mid = self.sample_format(vol)
        out = array(kind)
        phase = 0.0
        for f0, f1, dur, wobble in parts:
            n = int(self.rate * dur)
            attack = max(1, int(self.rate * 0.004))
            for i in range(n):
                if f0 <= 0:
                    value = mid
                else:
                    k = i / n
                    freq = f0 + (f1 - f0) * k + wobble * math.sin(i / self.rate * 40)
                    phase = (phase + freq / self.rate) % 1.0
                    env = min(1.0, i / attack) * (1.0 - k) ** 0.6 * peak
                    value = mid + (env if phase < 0.5 else -env)
                if kind != "f":
                    value = int(value)
                for _ in range(self.channels):
                    out.append(value)
        return pygame.mixer.Sound(buffer=out.tobytes())

    def play(self, name):
        if getattr(self, "listener", None):
            self.listener(name)                   # online: tell your friend's game too
        if not self.ok or name not in self.recipes:
            return
        if name not in self.bank:
            self.build(name)
        if self.bank.get(name) is not None and self.sfx_volume > 0:
            self.bank[name].set_volume(self.sfx_volume)
            self.bank[name].play()


class SilentSounds:
    ok = False
    music_playing = False

    def play(self, name):
        pass

    def tick(self):
        pass

    def start_music(self, song="menu"):
        pass

    def want(self, song):
        pass

    def music_ready(self, song="menu"):
        return False

    def stop_music(self):
        pass

    def set_volumes(self, music, sfx):
        pass


# ---------------------------------------------------------------
# Game pieces
# ---------------------------------------------------------------
class Button:
    def __init__(self, label, center_y, color, width=130, height=34, cx=LW // 2):
        self.label = label
        self.color = color
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.center = (cx, center_y)

    def hit(self, x, y):
        return self.rect.inflate(6, 6).collidepoint(x, y)

    def draw(self, surf):
        r = self.rect
        pygame.draw.rect(surf, DARK, r.move(3, 3))
        pygame.draw.rect(surf, self.color, r)
        light = tuple(min(255, c + 70) for c in self.color)
        dark = tuple(max(0, c - 80) for c in self.color)
        pygame.draw.rect(surf, light, (r.x, r.y, r.w, 2))
        pygame.draw.rect(surf, dark, (r.x, r.bottom - 3, r.w, 3))
        pygame.draw.rect(surf, WHITE, r, 1)
        draw_text(surf, self.label, fit_size(self.label, r.w - 2, (2, 1)), WHITE, r.centerx, r.centery)


def draw_mallet(surf, x, y, color, r=MALLET_R):
    """An 8-bit air hockey paddle seen from above."""
    x, y = int(round(x)), int(round(y))
    light = tuple(min(255, c + 90) for c in color)
    dark = tuple(max(0, c - 90) for c in color)
    pygame.draw.circle(surf, DARK, (x + 1, y + 2), r)
    pygame.draw.circle(surf, dark, (x, y), r)
    pygame.draw.circle(surf, color, (x, y - 1), r - 1)
    pygame.draw.circle(surf, dark, (x, y - 1), r - 4, 1)
    pygame.draw.circle(surf, light, (x, y - 2), max(2, r // 3))     # the handle knob
    surf.fill(WHITE, (x - r // 2, y - r // 2 - 1, 2, 2))             # shine


# paddle skins you can buy with coins: id -> (name, price)
SKINS = {
    "classic": ("CLASSIC", 0), "fire": ("FIRE", 3000), "ice": ("ICE", 3000),
    "melon": ("MELON", 5000), "smiley": ("SMILEY", 6000), "galaxy": ("GALAXY", 10000),
    "rainbow": ("RAINBOW", 8000), "cat": ("CAT", 12000), "gold": ("GOLD", 15000),
    "chicken": ("CHICKEN", 10000), "candycane": ("CANDY CANE", 7500),
}
SKIN_ORDER = ["classic", "fire", "ice", "melon", "smiley", "rainbow", "galaxy", "chicken", "cat",
              "gold", "candycane"]


def draw_skin(surf, x, y, skin, color, r=MALLET_R):
    """A paddle with a skin on it. CLASSIC is the plain paddle in its own color."""
    if skin in (None, "classic"):
        draw_mallet(surf, x, y, color, r)
        return
    x, y = int(round(x)), int(round(y))
    pygame.draw.circle(surf, DARK, (x + 1, y + 2), r)
    if skin == "fire":
        pygame.draw.circle(surf, (150, 30, 20), (x, y), r)
        pygame.draw.circle(surf, (240, 90, 30), (x, y - 1), r - 2)
        pygame.draw.circle(surf, (255, 200, 60), (x, y - 1), max(2, r // 2))
        for k in range(3):                                  # little flames
            a = k * 2.1 + pygame.time.get_ticks() / 300
            fx, fy = x + int(math.cos(a) * (r - 3)), y - 1 + int(math.sin(a) * (r - 3))
            surf.fill((255, 240, 120), (fx - 1, fy - 1, 2, 2))
    elif skin == "ice":
        pygame.draw.circle(surf, (90, 160, 220), (x, y), r)
        pygame.draw.circle(surf, (190, 235, 255), (x, y - 1), r - 2)
        pygame.draw.line(surf, WHITE, (x - r // 2, y - 1), (x + r // 2, y - 1))
        pygame.draw.line(surf, WHITE, (x, y - 1 - r // 2), (x, y - 1 + r // 2))
        pygame.draw.line(surf, WHITE, (x - r // 3, y - 1 - r // 3), (x + r // 3, y - 1 + r // 3))
        pygame.draw.line(surf, WHITE, (x + r // 3, y - 1 - r // 3), (x - r // 3, y - 1 + r // 3))
    elif skin == "melon":
        pygame.draw.circle(surf, (40, 120, 50), (x, y), r)
        pygame.draw.circle(surf, (240, 250, 220), (x, y - 1), r - 2)
        pygame.draw.circle(surf, (235, 70, 80), (x, y - 1), r - 3)
        for dx, dy in ((-3, -3), (3, -2), (0, 2), (-4, 2), (4, 3)):
            if dx * dx + dy * dy < (r - 4) ** 2:
                surf.fill(DARK, (x + dx, y - 1 + dy, 1, 2))
    elif skin == "smiley":
        pygame.draw.circle(surf, (200, 150, 20), (x, y), r)
        pygame.draw.circle(surf, (255, 220, 60), (x, y - 1), r - 1)
        surf.fill(DARK, (x - r // 3 - 1, y - r // 3, 2, 3))
        surf.fill(DARK, (x + r // 3, y - r // 3, 2, 3))
        pygame.draw.arc(surf, DARK, (x - r // 2, y - r // 2, r, r), math.pi * 1.15, math.pi * 1.85, 1)
    elif skin == "rainbow":
        for k, col in enumerate(((230, 50, 50), (255, 150, 60), (255, 220, 90), (90, 190, 90),
                                 (70, 120, 200), (170, 110, 230))):
            rr = r - k * max(1, r // 6)
            if rr > 0:
                pygame.draw.circle(surf, col, (x, y - 1), rr)
    elif skin == "galaxy":
        pygame.draw.circle(surf, (40, 20, 80), (x, y), r)
        pygame.draw.circle(surf, (70, 40, 130), (x, y - 1), r - 2)
        for dx, dy in ((-4, -3), (3, -5), (5, 2), (-2, 4), (1, -1), (-6, 1)):
            if dx * dx + dy * dy < (r - 3) ** 2:
                surf.fill(WHITE if (dx + dy) % 2 else (255, 220, 120), (x + dx, y - 1 + dy, 1, 1))
        pygame.draw.circle(surf, (200, 120, 255), (x, y - 1), max(2, r // 4))
    elif skin == "cat":
        for side in (-1, 1):                                # ears
            pygame.draw.polygon(surf, (230, 130, 40), [(x + side * (r - 2), y - r + 4),
                                                         (x + side * (r - 1), y - r - 3),
                                                         (x + side * (r // 3), y - r + 1)])
        pygame.draw.circle(surf, (200, 100, 30), (x, y), r)
        pygame.draw.circle(surf, (240, 150, 60), (x, y - 1), r - 1)
        surf.fill(DARK, (x - r // 3 - 1, y - r // 4, 2, 2))
        surf.fill(DARK, (x + r // 3, y - r // 4, 2, 2))
        surf.fill((255, 150, 170), (x - 1, y + 1, 2, 1))
        for side in (-1, 1):
            pygame.draw.line(surf, WHITE, (x + side * 3, y + 2), (x + side * (r - 2), y + 1))
    elif skin == "chicken":
        for k, dx in enumerate((-3, 0, 3)):               # the red comb on top
            pygame.draw.circle(surf, (220, 40, 40), (x + dx, y - r + 1 - (k == 1)), max(2, r // 4))
        pygame.draw.circle(surf, (190, 190, 200), (x, y), r)
        pygame.draw.circle(surf, WHITE, (x, y - 1), r - 1)
        surf.fill(DARK, (x - r // 3 - 1, y - r // 3, 2, 2))      # eyes
        surf.fill(DARK, (x + r // 3, y - r // 3, 2, 2))
        pygame.draw.polygon(surf, (255, 160, 40), [(x - 3, y), (x + 3, y), (x, y + 4)])   # beak
        pygame.draw.circle(surf, (220, 40, 40), (x + 1, y + 5), 2)                       # wattle
    elif skin == "candycane":
        pygame.draw.circle(surf, (170, 30, 40), (x, y), r)
        pygame.draw.circle(surf, WHITE, (x, y - 1), r - 1)
        spin = pygame.time.get_ticks() / 500
        for k in range(4):                                  # red candy stripes
            a = spin + k * math.pi / 2
            for d in range(2, r - 1):
                px = x + int(math.cos(a + d * 0.18) * d)
                py = y - 1 + int(math.sin(a + d * 0.18) * d)
                surf.fill((220, 30, 50), (px, py, 2, 2))
        pygame.draw.circle(surf, (40, 160, 70), (x, y - 1), 2)
    elif skin == "gold":
        pygame.draw.circle(surf, (170, 120, 20), (x, y), r)
        pygame.draw.circle(surf, (250, 200, 50), (x, y - 1), r - 1)
        pygame.draw.circle(surf, (200, 150, 30), (x, y - 1), r - 4, 1)
        pygame.draw.circle(surf, (255, 240, 160), (x, y - 2), max(2, r // 3))
        if (pygame.time.get_ticks() // 400) % 3 == 0:          # a twinkle
            surf.fill(WHITE, (x + r // 2 - 1, y - r // 2 - 2, 2, 2))
        surf.fill(WHITE, (x - r // 2, y - r // 2 - 1, 2, 2))
    else:
        draw_mallet(surf, x, y, color, r)


class Paddle:
    """A round air hockey paddle that can move anywhere in its own half."""

    def __init__(self, home_y, color):
        self.home_y = home_y
        self.color = color
        self.r = MALLET_R            # size (the big boss has a bigger paddle)
        self.skin = None             # a paddle skin (None = plain)
        self.top_side = home_y < LH / 2
        self.cx = LW / 2
        self.cy = home_y
        self.vx = self.vy = 0.0          # how fast it moved last frame
        self.prev = (self.cx, self.cy)
        self.score = 0
        self.err = 0.0
        self.target = None               # (x, y) a finger or mouse wants

    @property
    def center(self):
        return self.cx

    @property
    def y(self):
        return self.cy

    def limits(self):
        r = self.r
        if self.top_side:
            return r + 1, LH / 2 - r - 3
        return LH / 2 + r + 3, LH - r - 1

    def place(self, x, y):
        lo, hi = self.limits()
        self.cx = clamp(x, self.r + 1, LW - self.r - 1)
        self.cy = clamp(y, lo, hi)

    def move_to(self, x, y=None):
        self.place(x, self.home_y if y is None else y)
        self.target = None
        self.vx = self.vy = 0.0
        self.prev = (self.cx, self.cy)

    def head_to(self, tx, ty, max_step):
        # aim at the nearest spot the paddle is allowed to reach
        lo, hi = self.limits()
        tx = clamp(tx, self.r + 1, LW - self.r - 1)
        ty = clamp(ty, lo, hi)
        dx, dy = tx - self.cx, ty - self.cy
        dist = math.hypot(dx, dy)
        if dist > max_step:
            dx, dy = dx / dist * max_step, dy / dist * max_step
        self.place(self.cx + dx, self.cy + dy)

    def glide(self, dt):
        if self.target is not None:
            self.head_to(self.target[0], self.target[1], PLAYER_SPEED * dt)

    def nudge(self, dx, dy=0.0):
        self.place(self.cx + dx, self.cy + dy)

    def start_frame(self):
        self.prev = (self.cx, self.cy)

    def end_frame(self, dt):
        if dt > 0:
            self.vx = (self.cx - self.prev[0]) / dt
            self.vy = (self.cy - self.prev[1]) / dt

    def draw(self, surf):
        draw_skin(surf, self.cx, self.cy, self.skin, self.color, self.r)


# ---------------------------------------------------------------
# The game
# ---------------------------------------------------------------
FX_KEYS = ("freeze", "meow", "slow", "ghost", "shrink", "flash")


def _fx_top(key):
    """Older names for the effects on the top paddle (the computer, or your online friend)."""
    return property(lambda self: self.fx["top"][key],
                    lambda self, value: self.fx["top"].__setitem__(key, value))


class App:
    scare_until = _fx_top("freeze")
    scare_show_until = _fx_top("meow")
    slow_until = _fx_top("slow")
    ghost_until = _fx_top("ghost")
    shrink_until = _fx_top("shrink")
    flash_until = _fx_top("flash")

    def __init__(self, screen=None, sounds=None, storage=None):
        self.screen = screen
        self.canvas = pygame.Surface((LW, LH))
        self.sounds = sounds if sounds is not None else Sounds()
        self.storage = storage if storage is not None else Storage()
        saved = self.storage.load()
        self.coins = int(saved.get("coins", 0))
        self.owned = [p for p in saved.get("owned", ["classic"]) if p in PUCK_BY_ID]
        story = saved.get("story") or []
        self.story = []
        for i in range(STORY_SLOTS):
            slot = story[i] if i < len(story) else None
            if isinstance(slot, dict) and slot.get("hero") in HEROES:
                self.story.append({"hero": slot["hero"], "chapter": int(slot.get("chapter", 1)),
                                   "stage": int(slot.get("stage", 0)),
                                   "done": bool(slot.get("done", False)),
                                   "done2": bool(slot.get("done2", False)),
                                   "done3": bool(slot.get("done3", False)),
                                   "done4": bool(slot.get("done4", False)),
                                   "done5": bool(slot.get("done5", False)),
                                   "done6": bool(slot.get("done6", False)),
                                   "done7": bool(slot.get("done7", False)),
                                   "done8": bool(slot.get("done8", False)),
                                   "done9": bool(slot.get("done9", False)),
                                   "done10": bool(slot.get("done10", False)),
                                   "done11": bool(slot.get("done11", False)),
                                   "done12": bool(slot.get("done12", False)),
                                   "kid": slot.get("kid") if slot.get("kid") in KIDS else None,
                                   "octo_losses": int(slot.get("octo_losses", 0)),
                                   "paid": [int(c) for c in slot.get("paid", [])]})
                if self.story[-1]["done"] and 1 not in self.story[-1]["paid"]:
                    self.story[-1]["paid"].append(1)    # the tournament prize was already paid
            else:
                self.story.append(None)
        # exclusive pucks for people saves have already beaten
        for slot in self.story:
            if not slot:
                continue
            for who, puck in STORY_PUCKS.items():
                for ch, steps in CHAPTERS.items():
                    if ("match", who) in steps:
                        idx = steps.index(("match", who))
                        beaten = (slot["chapter"] > ch or
                                  (slot["chapter"] == ch and slot["stage"] > idx) or
                                  slot.get("done" if ch == 1 else "done%d" % ch))
                        if beaten and puck not in self.owned:
                            self.owned.append(puck)
        # prizes for chapters finished before they paid coins
        self.back_pay = 0
        for slot in self.story:
            if not slot:
                continue
            for ch in range(2, LAST_CHAPTER + 1):
                if (slot.get("done%d" % ch) or slot["chapter"] > ch) and ch not in slot["paid"]:
                    slot["paid"].append(ch)
                    self.coins += CHAPTER_PRIZES[ch]
                    self.back_pay += CHAPTER_PRIZES[ch]
        self.back_pay_saved = self.back_pay == 0
        self.story_slot = 0
        self.confirm_delete = None
        self.story_opp = None        # who you're playing in a story match
        self.rush = None             # the Boss Rush you're in, if any
        self.rush_best = 0
        self.taunt = False           # Octo teasing you after 5 losses in a row
        self.versus_opp = "robert"
        self.cut = None              # the cutscene being shown
        if "classic" not in self.owned:
            self.owned.insert(0, "classic")
        self.puck = saved.get("puck", "classic")
        self.skins = [k for k in saved.get("skins", ["classic"]) if k in SKINS] or ["classic"]
        self.skin = saved.get("skin", "classic")
        if self.skin not in self.skins:
            self.skin = "classic"
        self.skin_sel = None             # a skin you tapped in the shop
        stats = saved.get("stats") or {}
        self.stats = {k: int(stats.get(k, 0)) for k in STAT_NAMES}
        self.achieved = [a for a in saved.get("achieved", []) if a in ACH_BY_ID]
        self.toasts = []                 # achievement pop-ups waiting to show: [id, time left]
        self.trophy_rect = pygame.Rect(14, 3, 20, 17)
        self.ach_back = Button("BACK", 306, GREY, width=80, height=20)
        self.friend_skin = "classic"     # your online friend's skin
        if self.puck not in self.owned:
            self.puck = "classic"
        # volumes from 0.0 to 1.0 (an old "music off" setting becomes 0)
        self.music_vol = clamp(float(saved.get("music_vol", 0.6 if saved.get("music", True) else 0.0)), 0, 1)
        self.sfx_vol = clamp(float(saved.get("sfx_vol", 1.0)), 0, 1)
        self.last_music_vol = self.music_vol or 0.6
        self.sounds.set_volumes(self.music_vol, self.sfx_vol)
        self.music_rect = pygame.Rect(LW - 22, 3, 19, 17)
        self.version = game_version()
        self.sliders = {"music": pygame.Rect(22, 112, LW - 44, 8),
                        "sfx": pygame.Rect(22, 196, LW - 44, 8)}
        self.sound_back = Button("BACK", 296, GREY, width=80, height=22)
        self.voices_button = Button("VOICES: ON", 230, GREEN, width=80, height=24, cx=47)
        self.view_button = Button("3D: OFF", 230, GREY, width=80, height=24, cx=133)
        self.savecode_button = Button("SAVE CODE", 262, (60, 200, 200), width=130, height=24)
        self.code_copy = Button("SHOW MY CODE", 170, GREEN, width=150, height=26)
        self.code_enter = Button("ENTER A CODE", 206, ORANGE, width=150, height=26)
        self.code_yes = Button("YES, LOAD IT", 206, GREEN, width=72, height=26, cx=48)
        self.code_no = Button("NO", 206, GREY, width=72, height=26, cx=132)
        self.code_back = Button("BACK", 296, GREY, width=80, height=22)
        self.last_preview = 0.0
        self.reward = 0
        self.charge = {"bottom": 0.0, "top": 0.0}
        self.pow_until = 0.0
        self.pow_at = (0, 0)
        self.reveal = None              # (puck id, was it a duplicate?)
        self.fx = {side: dict.fromkeys(FX_KEYS, 0.0) for side in ("top", "bottom")}
        self.zig_until = 0.0
        self.roast_t = {"top": 0.0, "bottom": 0.0}
        self.running = True
        self.state = "menu"
        # the tutorial shows the first time you play (tests use memory saves: no tutorial)
        self.tutorial_seen = bool(saved.get("tutorial_seen")) or self.storage.memory
        # daily gift: the last day you claimed it, and how many days in a row
        self.daily_last = str(saved.get("daily_last", ""))
        self.daily_streak = int(saved.get("daily_streak", 0))
        self.daily_checked = self.storage.memory      # tests: don't pop up by itself
        self.daily_claim = Button("CLAIM!", 262, GREEN, width=130, height=32)
        # your username (can't be changed once made) and your friends
        name = str(saved.get("username", ""))
        self.username = name if split_username(name) else ""
        self.friends = [f for f in saved.get("friends", []) if split_username(f)][:MAX_FRIENDS]
        self.name_checked = self.storage.memory       # tests: don't pop up by itself
        self.holiday_got = int(saved.get("holiday_got", 0) or 0)
        self.rush_best = int(saved.get("rush_best", 0) or 0)
        self.rush_button = Button("BOSS RUSH", 266, (200, 50, 70), width=120, height=20)
        self.rush_go = Button("START!", 262, (200, 50, 70), width=120, height=28)
        self.holiday_checked = self.storage.memory
        self.newyear_got = int(saved.get("newyear_got", 0) or 0)
        self.newyear_checked = self.storage.memory
        self.newyear_claim = Button("CELEBRATE!", 270, (255, 90, 160), width=130, height=30)
        self.holiday_claim = Button("OPEN IT!", 270, (220, 40, 60), width=130, height=30)
        self.snow = [[random.uniform(0, LW), random.uniform(0, LH), random.uniform(8, 20)]
                     for _ in range(40)]
        self.name_pick = [None, None]
        self.name_number = random.randint(100, 999)
        self.name_sure = False
        self.name_go = Button("THIS IS ME!", 262, GREEN, width=130, height=28)
        self.name_yes = Button("YES!", 286, GREEN, width=70, height=26, cx=48)
        self.name_no = Button("NO", 286, GREY, width=70, height=26, cx=132)
        self.name_dice = pygame.Rect(LW - 46, 194, 40, 18)
        self.friends_factory = make_friends_net
        self.friends_net = None
        self.friends_online = []
        self.friends_check_at = 0.0
        self.friend_msg = ("", WHITE)
        self.friend_add = Button("ADD FRIEND", 262, GREEN, width=120, height=26)
        self.friends_back = Button("BACK", 294, GREY, width=80, height=22)
        self.invite_from = None
        self.invite_said_no = (None, 0.0)
        self.invite_yes = Button("PLAY!", 220, GREEN, width=70, height=30, cx=48)
        self.invite_no = Button("NO", 220, GREY, width=70, height=30, cx=132)
        self.online_friend = None
        self.said = None                 # the last thing a voice said (so it isn't repeated)
        self.voices = bool(saved.get("voices", True))
        VIEW["3d"] = bool(saved.get("view3d", False))
        picked = self.web_get("paddle-pals-view")          # picked on the start page
        if picked in ("3d", "arcade"):
            VIEW["3d"] = picked == "3d"
        self.code_msg = ("", WHITE)
        self.code_pending = None         # a save code waiting for YES / NO
        self.spoken = []
        self.tut_page = 0
        self.tut_next = Button("NEXT", 280, GREEN, width=96, height=30, cx=118)
        self.tut_skip = Button("SKIP", 280, GREY, width=56, height=30, cx=38)
        self.help_rect = pygame.Rect(LW - 46, 3, 20, 17)
        self.mode = 1
        self.level = "MEDIUM"
        self.apply_level()
        self.bottom_ai = False      # used by the automatic tests
        self.t = 0.0                # seconds spent in the current state
        self.clock_s = 0.0          # seconds since the game started
        self.last_finger = -10.0
        self.mouse_used = False          # has a real mouse been used?
        self.vmouse = (LW / 2, LH * 0.75)
        self.pointers = {}
        self.particles = []
        self.trail = []
        self.first_serve = True
        self.winner = None
        self.bottom = Paddle(BOTTOM_Y, BLUE)
        self.top = Paddle(TOP_Y, PINK)
        # two pretend players who keep a rally going behind the menu
        self.demo_top = Paddle(34, PINK)
        self.demo_bottom = Paddle(LH - 12, BLUE)
        self.demo_bottom.skin = None
        self.hits = 0
        self.top_speed = 0.0
        self.reset_ball(direction=random.choice((-1, 1)))
        # The menu has a demo ball bouncing around
        self.vx, self.vy = 1.0, 2.0

        self.menu_buttons = [
            Button("1 PLAYER", 160, BLUE, width=140, height=32),
            Button("2 PLAYERS", 200, PINK, width=140, height=32),
        ]
        self.story_button = Button("STORY", 248, GREEN, width=56, height=26, cx=30)
        self.online_button = Button("ONLINE", 248, (60, 200, 200), width=56, height=26, cx=90)
        self.friends_button = Button("FRIENDS", 248, (255, 150, 60), width=56, height=26, cx=150)
        self.chest_menu_button = Button("CHEST", 282, ORANGE, width=56, height=26, cx=30)
        self.pucks_menu_button = Button("PUCKS", 282, EPIC, width=56, height=26, cx=90)
        self.skins_menu_button = Button("SKINS", 282, (230, 80, 120), width=56, height=26, cx=150)
        # online play
        self.net_factory = make_net
        self.net = None
        self.net_role = None
        self.net_sounds = []
        self.online_text = ""
        self.online_msg = ("", WHITE)
        self.online_cancel = Button("CANCEL", 294, GREY, width=100, height=24)
        self.again_asked = False
        self.friend_again = False
        # voting for a map (2 players and online)
        self.vs_scene = None
        self.votes = {"bottom": None, "top": None}
        self.vote_win = None
        self.vote_flip = False
        self.vote_close = pygame.Rect(3, LH // 2 - 9, 18, 18)
        self.my_powers = False           # online: do you want puck powers on?
        self.friend_powers = False
        self.powers_on = False
        self.guest_puck = "classic"
        self.powers_rect = pygame.Rect(LW // 2 - 40, 102, 80, 24)
        # story mode screens
        self.slot_rects = [pygame.Rect(12, 50 + i * 70, LW - 24, 62) for i in range(STORY_SLOTS)]
        self.story_back = Button("BACK", 294, GREY, width=80, height=24)
        self.pick_buttons = {"emily": Button("EMILY", 222, PINK, width=72, height=30, cx=46),
                             "rod": Button("ROD", 222, BLUE, width=72, height=30, cx=134)}
        self.change_hero = Button("HERO", 258, ORANGE, width=72, height=24, cx=50)
        self.chapters_button = Button("CHAPTERS", 258, (60, 200, 200), width=80, height=24, cx=128)
        self.watch_ending = Button("WATCH THE ENDING", 262, PINK, width=150, height=24)
        self.chapters_back = Button("BACK", 296, GREY, width=80, height=22)
        self.kid_buttons = {"olive": Button("OLIVE", 222, (90, 190, 90), width=72, height=30, cx=46),
                            "jeffey": Button("JEFFEY", 222, ORANGE, width=72, height=30, cx=134)}
        self.story_play = Button("PLAY", 224, GREEN, width=136, height=30)
        self.versus_play = Button("PLAY!", 254, GREEN, width=120, height=32)
        self.versus_back = Button("BACK", 294, GREY, width=80, height=22)
        self.story_next = Button("NEXT", LH // 2 - 24, GREEN)
        self.story_retry = Button("TRY AGAIN", LH // 2 - 24, GREEN)
        self.story_quit = Button("STORY", LH // 2 + 24, ORANGE)
        self.skip_rect = pygame.Rect(LW - 34, 4, 30, 14)
        self.yes_button = Button("YES", 186, (230, 60, 60), width=60, height=28, cx=56)
        self.no_button = Button("NO", 186, GREY, width=60, height=28, cx=124)
        self.open_button = Button("OPEN!", 224, GREEN, width=110, height=30)
        self.chest_back = Button("BACK", 292, GREY, width=80, height=24)
        self.equip_button = Button("EQUIP", 260, GREEN, width=100, height=26)
        self.reveal_ok = Button("OK", 294, ORANGE, width=80, height=24)
        self.puck_scroll = 0.0
        self.puck_drag = {}
        self.meme = None
        self.secret_rect = pygame.Rect(2, 2, 9, 9)       # the tiny secret button
        self.code_text = ""
        self.code_msg = ("", WHITE)
        self.code_keys = []
        letters = "ABCDEFGHIJKLMNOPQRSTUVWX"
        for i, ch in enumerate(letters):
            self.code_keys.append((ch, pygame.Rect(6 + (i % 6) * 28, 84 + (i // 6) * 29, 26, 26)))
        self.code_keys.append(("Y", pygame.Rect(6, 84 + 4 * 29, 26, 26)))
        self.code_keys.append(("Z", pygame.Rect(34, 84 + 4 * 29, 26, 26)))
        self.code_keys.append(("SPACE", pygame.Rect(62, 84 + 4 * 29, 54, 26)))
        self.code_keys.append(("DEL", pygame.Rect(118, 84 + 4 * 29, 54, 26)))
        self.code_ok = Button("OK", 248, GREEN, width=110, height=28)
        self.code_back = Button("BACK", 292, GREY, width=80, height=22)
        self.pucks_back = Button("BACK", 300, GREY, width=70, height=22, cx=46)
        self.skins_button = Button("SKINS", 300, (255, 150, 60), width=80, height=22, cx=128)
        self.skin_buy = Button("BUY", 270, GREEN, width=140, height=26)
        self.skins_back = Button("BACK", 302, GREY, width=80, height=22)
        self.level_buttons = [
            Button("EASY", 128, GREEN),
            Button("MEDIUM", 174, ORANGE),
            Button("HARD", 220, PINK),
        ]
        self.back_button = Button("BACK", 274, GREY, width=80, height=26)
        self.over_buttons = [
            Button("PLAY AGAIN", LH // 2 - 24, GREEN),
            Button("MENU", LH // 2 + 24, ORANGE),
        ]
        self.pause_buttons = [
            Button("RESUME", LH // 2 - 24, GREEN),
            Button("MENU", LH // 2 + 24, ORANGE),
        ]
        self.pause_rect = pygame.Rect(3, LH // 2 - 9, 18, 18)

    # ---------- setup ----------
    def reset_ball(self, direction):
        """Put the puck, sitting still, in the middle of one player's side.
        direction 1 = the bottom player's side, -1 = the top player's side."""
        self.bx = LW / 2 - BALL / 2
        self.by = (LH * 0.75 if direction > 0 else LH * 0.25) - BALL / 2
        self.vx = self.vy = 0.0
        self.still_time = 0.0
        self.speed = START_SPEED
        self.serve_dir = direction
        self.trail = []
        self.last_hit_by = None          # who hit the puck last
        self.wall_hits = 0               # wall bounces since then (for trick shots)
        self.boost = 1.0                 # extra speed from a puck power...
        self.boosted_by = None           # ...and whose power it was
        self.zig_side = "top"            # the side a wiggle power works on
        self.slime_until = 0.0           # the slime puck: slowed down after a wall hit

    def start(self, mode, level=None, opp=None):
        self.mode = mode
        if level is not None:
            self.level = level
        self.story_opp = opp
        if opp is None:
            self.rush = None
        self.apply_level()
        self.bottom.score = self.top.score = 0
        self.bottom.move_to(LW / 2)
        self.top.move_to(LW / 2)
        self.winner = None
        self.first_serve = True
        self.hits = 0
        self.top_speed = 0.0
        self.pointers.clear()
        self.particles.clear()
        self.reward = 0
        self.charge = {"bottom": 0.0, "top": 0.0}
        self.pow_until = 0.0
        self.fx = {side: dict.fromkeys(FX_KEYS, 0.0) for side in ("top", "bottom")}
        self.zig_until = 0.0
        self.roast_t = {"top": 0.0, "bottom": 0.0}
        if mode == 3:
            self.top_r = self.top.r = MALLET_R           # online: same size paddles
            self.again_asked = False
            self.friend_again = False
            self.net_sounds[:] = []
        self.bottom.skin = self.skin                          # you always wear your skin
        self.top.skin = self.friend_skin if mode == 3 else None
        self.reset_ball(random.choice((-1, 1)))
        self.animals = [[name, random.uniform(0, LW), y, speed, random.uniform(0, 6)]
                        for name, y, speed in LEVEL_ANIMALS.get(self.scene_level(), [])]
        self.set_state("serve")
        self.sounds.play("click")

    def set_state(self, state):
        self.state = state
        self.t = 0.0

    def launch(self):
        # The puck stays still: whoever's side it is on hits it to start.
        self.vx = self.vy = 0.0
        self.still_time = 0.0
        self.top.err = random.uniform(-self.ai_aim, self.ai_aim)
        self.bottom.err = random.uniform(-self.ai_aim, self.ai_aim)
        self.set_state("play")
        self.sounds.play("go")

    # ---------- input ----------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.FINGERDOWN:
            self.last_finger = self.clock_s
            self.pointer_down(("f", e.touch_id, e.finger_id), *self.table_xy(e.x * LW, e.y * LH), True)
        elif e.type == pygame.FINGERMOTION:
            self.last_finger = self.clock_s
            self.pointer_move(("f", e.touch_id, e.finger_id), *self.table_xy(e.x * LW, e.y * LH), True)
        elif e.type == pygame.FINGERUP:
            self.last_finger = self.clock_s
            self.pointers.pop(("f", e.touch_id, e.finger_id), None)
            self.pointer_up(("f", e.touch_id, e.finger_id), e.x * LW, e.y * LH)
        elif e.type == pygame.MOUSEWHEEL:
            if self.state == "pucks":
                self.scroll_pucks(-e.y * 14)
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            # Phones also send pretend "mouse" events for each touch.
            # Skip those so a tap is not counted twice.
            if self.clock_s - self.last_finger < 0.6:
                return
            if getattr(e, "touch", False) and self.last_finger > -10.0:
                return
            self.mouse_used = True
            x, y = self.mouse_xy(e)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.pointer_down("mouse", x, y)
            elif e.type == pygame.MOUSEMOTION:
                if "mouse" in self.puck_drag:
                    self.pointer_move("mouse", x, y)
                elif "mouse" in self.pointers:
                    self.pointer_move("mouse", x, y)
                elif self.state in ("serve", "play"):
                    # On a computer the paddle follows the mouse, no click needed.
                    # (Two players: it moves the paddle on the half the mouse is in.)
                    self.steer(self.side_for(y), x, y)
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.pointers.pop("mouse", None)
                self.pointer_up("mouse", x, y)
        elif e.type == pygame.KEYDOWN:
            self.key_down(e.key)

    def key_down(self, key):
        if self.state == "credits":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.credits_tap(*self.skip_rect.center)
            return
        if self.state == "achievements":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.go_menu()
            return
        if self.state == "newyear":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.newyear_ready():
                    self.claim_newyear()
                else:
                    self.go_menu()
            return
        if self.state == "holiday":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.holiday_ready():
                    self.claim_holiday()
                else:
                    self.go_menu()
            return
        if self.state == "daily":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.daily_ready():
                    self.claim_daily()
                else:
                    self.go_menu()
            elif key == pygame.K_ESCAPE:
                self.go_menu()
            return
        if self.state in ("vote", "vote_result"):
            if key == pygame.K_ESCAPE:
                if self.mode == 3:
                    self.leave_online()
                else:
                    self.go_menu()
            elif self.state == "vote" and pygame.K_1 <= key <= pygame.K_9:
                self.cast_vote("bottom", MAPS[key - pygame.K_1][0])
            elif self.state == "vote" and key in (pygame.K_RETURN, pygame.K_SPACE):
                # a surprise: random picks for anyone who hasn't voted
                for side in (("bottom", "top") if self.mode == 2 else ("bottom",)):
                    if not self.votes[side]:
                        self.cast_vote(side, random.choice(MAPS)[0])
            return
        if self.state == "online_code":
            if key == pygame.K_ESCAPE:
                self.go_menu()
            elif key == pygame.K_BACKSPACE:
                self.online_type("DEL")
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.online_type("OK")
            elif pygame.K_a <= key <= pygame.K_z:
                self.online_type(chr(key).upper())
            return
        if self.mode == 3 and self.state in ("online_wait", "serve", "play", "over"):
            if key == pygame.K_ESCAPE:
                self.leave_online()
            elif key in (pygame.K_RETURN, pygame.K_SPACE) and self.state == "over" \
                    and self.t > 0.5 and not self.again_asked:
                self.online_again()
            return
        if self.state == "online_wait":
            if key == pygame.K_ESCAPE:
                self.leave_online()
            return
        if self.state == "tutorial":
            if key == pygame.K_ESCAPE:
                self.end_tutorial()
            elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT):
                self.tutorial_next()
            return
        if self.state == "code":                     # typing the secret code on a keyboard
            if key == pygame.K_ESCAPE:
                self.go_menu()
            elif key == pygame.K_BACKSPACE:
                self.code_type("DEL")
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.code_type("OK")
            elif key == pygame.K_SPACE:
                self.code_type("SPACE")
            elif pygame.K_a <= key <= pygame.K_z:
                self.code_type(chr(key).upper())
            return
        if key in (pygame.K_ESCAPE, pygame.K_p):
            if self.state in ("serve", "play"):
                self.pause()
            elif self.state == "paused":
                self.resume()
            elif self.state in ("level", "chest", "pucks", "sound", "story_slots"):
                self.go_menu()
            elif self.state == "opening":
                self.set_state("chest")
            elif self.state in ("story_pick", "story_home"):
                self.set_state("story_slots")
            elif self.state in ("cutscene", "versus"):
                self.enter_story_home()
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.state == "cutscene":
                self.next_page()
            elif self.state == "versus":
                self.start(1, opp=self.versus_opp)
            elif self.state == "menu":
                self.choose_level()
            elif self.state == "level":
                self.start(1, "MEDIUM")
            elif self.state == "over" and self.rush and self.t > 0.5:
                self.rush_continue()
            elif self.state == "over" and self.t > 0.5:
                self.start(self.mode)
            elif self.state == "paused":
                self.resume()
        elif key == pygame.K_1 and self.state == "menu":
            self.choose_level()
        elif key == pygame.K_2 and self.state == "menu":
            self.start_vote(2)
        elif key == pygame.K_m and self.state == "menu":
            # quick mute / unmute
            if self.music_vol > 0:
                self.last_music_vol = self.music_vol
                self.set_volume("music", 0.0)
            else:
                self.set_volume("music", self.last_music_vol)
            self.save()
        elif key in (pygame.K_LEFT, pygame.K_RIGHT) and self.state == "sound":
            step = 0.1 if key == pygame.K_RIGHT else -0.1
            self.set_volume("music", round(clamp(self.music_vol + step, 0, 1), 1))
            self.save()
        elif key == pygame.K_s and self.state == "menu":
            self.set_state("story_slots")
        elif key == pygame.K_c and self.state == "menu":
            self.set_state("chest")
        elif key == pygame.K_c and self.state == "chest":
            self.open_chest()
        elif self.state == "level" and key in (pygame.K_1, pygame.K_e):
            self.start(1, "EASY")
        elif self.state == "level" and key in (pygame.K_2, pygame.K_m):
            self.start(1, "MEDIUM")
        elif self.state == "level" and key in (pygame.K_3, pygame.K_h):
            self.start(1, "HARD")

    def scene_level(self):
        """Which background and music to use (story matches pick their own)."""
        opp = getattr(self, "story_opp", None)
        if opp:
            return OPPONENTS[opp]["scene"]
        if self.mode in (2, 3) and getattr(self, "vs_scene", None):
            return self.vs_scene                # the map the players voted for
        return self.level

    def apply_level(self):
        opp = getattr(self, "story_opp", None)
        if opp:
            cfg = OPPONENTS[opp]
        else:
            cfg = LEVELS[self.level] if self.mode == 1 else TWO_PLAYER
        self.top_r = cfg.get("r", MALLET_R)
        if hasattr(self, "top"):
            self.top.r = self.top_r
            self.top.color = cfg.get("color", PINK) if opp else PINK
        self.ai_speed = cfg["ai_speed"]
        self.ai_aim = cfg["aim"]
        self.ai_predict = cfg["predict"]
        self.ai_tricky = cfg["tricky"]
        self.max_speed = cfg["max"]
        self.speed_up = cfg["speed_up"]

    # ---------- coins, chests, pucks ----------
    def save(self):
        self.storage.save({"coins": self.coins, "owned": self.owned, "puck": self.puck,
                           "skins": self.skins, "skin": self.skin,
                           "story": self.story,
                           "music_vol": round(self.music_vol, 2),
                           "sfx_vol": round(self.sfx_vol, 2),
                           "tutorial_seen": self.tutorial_seen,
                           "daily_last": self.daily_last, "daily_streak": self.daily_streak,
                           "stats": self.stats, "achieved": self.achieved,
                           "voices": self.voices, "view3d": VIEW["3d"],
                           "username": self.username, "friends": self.friends,
                           "holiday_got": self.holiday_got, "newyear_got": self.newyear_got, "rush_best": self.rush_best})

    def open_chest(self, rng=random):
        if self.coins < CHEST_COST:
            return False
        self.coins -= CHEST_COST
        self.stat("chests")
        pid = roll_puck(rng)
        dup = pid in self.owned
        if dup:
            self.coins += DUPLICATE_REFUND
        else:
            self.owned.append(pid)
        self.reveal = (pid, dup)
        self.save()
        self.particles.clear()
        self.set_state("opening")
        self.sounds.play("click")
        return True

    # ---------- paddle skins ----------
    def skin_rect(self, i):
        return pygame.Rect(4 + (i % 4) * 44, 42 + (i // 4) * 70, 42, 66)

    def tap_skin(self, key):
        if key in self.skins:
            self.skin = key
            self.skin_sel = None
            self.save()
            self.sounds.play("click")
        else:
            self.skin_sel = key                   # show it with a BUY button
            self.sounds.play("beep")

    def buy_skin(self, key):
        price = SKINS[key][1]
        if key in self.skins or self.coins < price:
            self.sounds.play("wall")
            return False
        self.coins -= price
        self.skins.append(key)
        self.skin = key
        self.skin_sel = None
        self.save()
        self.sounds.play("chest")
        self.confetti()
        return True

    def equip(self, pid):
        if pid in self.owned:
            self.puck = pid
            self.save()
            self.sounds.play("click")

    def power(self):
        """Your puck's power (1 player, or online when you both picked POWERS ON)."""
        return self.power_of(self.bottom)

    def power_of(self, paddle):
        """The power of the puck belonging to whoever plays this paddle."""
        if self.mode == 1 and paddle is self.bottom:
            return self.puck
        if self.mode == 3 and getattr(self, "powers_on", False):
            return self.puck if paddle is self.bottom else self.guest_puck
        return "classic"

    def puck_row_rect(self, i):
        return pygame.Rect(6, 30 + i * 21 - int(round(self.puck_scroll)), LW - 12, 20)

    def shown_pucks(self):
        """Pucks on the MY PUCKS list. Secret ones stay hidden until you have them."""
        shown = [p for p in PUCKS if not p.get("secret") or p["id"] in self.owned]
        # sorted from most common to rarest; story and secret pucks at the end
        return sorted(shown, key=lambda p: (RARITY_ORDER.index(p["rarity"]), -p["chance"]))

    def max_puck_scroll(self):
        return max(0, 30 + len(self.shown_pucks()) * 21 - PUCK_LIST.bottom)

    def scroll_pucks(self, dy):
        self.puck_scroll = clamp(self.puck_scroll + dy, 0, self.max_puck_scroll())

    def pointer_up(self, pid, x, y):
        """A finger or the mouse let go."""
        drag = self.puck_drag.pop(pid, None)
        if drag and not drag[2] and self.state == "pucks" and PUCK_LIST.collidepoint(x, y):
            for i, p in enumerate(self.shown_pucks()):   # a tap (not a scroll) picks a puck
                if self.puck_row_rect(i).collidepoint(x, y) and p["id"] in self.owned:
                    self.equip(p["id"])

    def flashbang(self, target="top"):
        """The roast pot puck: BANG! The other player can't see for a moment."""
        self.roast_t[target] = 0.0
        self.fx[target]["flash"] = self.clock_s + FLASH_TIME
        self.sounds.play("bang")

    def boost_puck(self, factor, paddle):
        """A speed power: faster, but only until the other player touches it."""
        self.vx *= factor
        self.vy *= factor
        self.boost *= factor
        self.boosted_by = paddle

    def player_hit(self, paddle=None):
        """Someone hit the puck: use their puck's power on the other player."""
        paddle = paddle or self.bottom
        p = self.power_of(paddle)
        fx = self.fx["top" if paddle is self.bottom else "bottom"]
        now = self.clock_s
        if p == "ice":
            fx["slow"] = now + 1.0
        elif p == "zoom":
            self.boost_puck(1.15, paddle)
        elif p == "fireice":
            fx["slow"] = now + 1.0
            self.boost_puck(1.1, paddle)
        elif p == "ghost":
            fx["ghost"] = now + 0.6
        elif p == "zigzag":
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 1.2
        elif p == "globe":
            fx["shrink"] = now + 2.0        # the computer's paddle shrinks!
        elif p == "friends":
            self.boost_puck(1.1, paddle)
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 0.6
        elif p == "robot":
            self.boost_puck(1.15, paddle)
            fx["slow"] = now + 0.8
        elif p == "candy":
            self.boost_puck(1.12, paddle)
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 0.7
        elif p == "dino":
            self.boost_puck(1.12, paddle)
            fx["slow"] = now + 0.7
        elif p == "smores":
            fx["ghost"] = now + 0.5
        elif p == "crown":
            self.boost_puck(1.15, paddle)
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 0.8
        elif p == "legacy":
            self.boost_puck(1.2, paddle)
            fx["ghost"] = now + 0.4
        elif p == "firework":
            self.boost_puck(1.15, paddle)
            fx["flash"] = now + 0.15                         # a quick BOOM flash
        elif p == "present":
            self.boost_puck(1.1, paddle)
            if random.random() < 0.35:
                fx["ghost"] = now + 0.25
        elif p == "glitch":
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 1.0
            fx["ghost"] = now + 0.3
        elif p == "rainbow":                     # a surprise power every hit
            p = random.choice(("bubble", "pizza", "donut", "snowflake", "ghosty"))
            if p == "ghosty":
                fx["ghost"] = now + 0.6
        if p == "bubble":
            fx["slow"] = now + 0.6
        elif p == "pizza":
            self.boost_puck(1.08, paddle)
        elif p == "donut":
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 0.6
        elif p == "snowflake":
            fx["slow"] = now + 1.5
        elif p == "soccer":
            self.boost_puck(1.06, paddle)
            self.zig_side = "top" if paddle is self.bottom else "bottom"
            self.zig_until = now + 0.8
        elif p == "lightning":
            self.boost_puck(1.25, paddle)
        elif p == "airplane":
            self.boost_puck(1.18, paddle)                    # take off...
            fx["ghost"] = now + 0.35                         # ...and fly up into the clouds
        elif p == "alien":
            fx["ghost"] = now + 1.0
        elif p == "dragon":
            self.boost_puck(1.12, paddle)
            fx["slow"] = now + 1.0
            fx["shrink"] = now + 1.0
        elif p == "diamond":
            fx["freeze"] = now + 0.3         # frozen for a moment
            fx["shrink"] = now + 1.5
        elif p == "cat":
            # frozen for half a second (a quarter of a second in story mode)
            fx["freeze"] = now + (0.25 if self.story_opp else 0.5)
            fx["meow"] = now + 0.8
            self.sounds.play("meow")

    def choose_level(self):
        self.set_state("level")
        self.sounds.play("click")

    def open_code(self):
        self.code_text = ""
        self.code_msg = ("TYPE THE SECRET CODE", GREY)
        self.set_state("code")
        self.sounds.play("click")

    def code_type(self, key):
        """A letter, SPACE, DEL or OK on the secret code screen."""
        if key == "DEL":
            self.code_text = self.code_text[:-1]
        elif key == "OK":
            self.check_code()
            return
        elif len(self.code_text) < CODE_MAX:
            self.code_text += " " if key == "SPACE" else key
        self.sounds.play("beep")

    def check_code(self):
        if self.code_text.replace(" ", "") == SECRET_CODE:
            if "pals" in self.owned:
                self.code_msg = ("YOU ALREADY HAVE IT!", YELLOW)
            else:
                self.owned.append("pals")
                self.puck = "pals"
                self.save()
                self.code_msg = ("YOU GOT THE PALS PUCK!", GREEN)
                self.confetti()
            self.sounds.play(random.choice(MEME_SOUNDS))
        elif self.code_text.replace(" ", "") in GIFT_CODES:
            pid = GIFT_CODES[self.code_text.replace(" ", "")]
            name = PUCK_BY_ID[pid]["name"]
            if pid in self.owned:
                self.code_msg = ("YOU ALREADY HAVE IT!", YELLOW)
            else:
                self.owned.append(pid)
                self.puck = pid
                self.save()
                self.code_msg = ("YOU GOT THE %s PUCK!" % name, GREEN)
                self.confetti()
                self.sounds.play("chest")
        else:
            self.code_msg = ("NOPE! TRY AGAIN", (230, 50, 50))
            self.code_text = ""
            self.sounds.play("wall")

    def open_tutorial(self):
        self.tut_page = 0
        self.set_state("tutorial")
        self.sounds.play("click")

    def tutorial_next(self):
        self.tut_page += 1
        self.sounds.play("click")
        if self.tut_page >= len(TUTORIAL):
            self.end_tutorial()

    def end_tutorial(self):
        self.tutorial_seen = True
        self.save()
        self.go_menu()

    # ---------- online ----------
    def open_online(self, msg=None):
        self.online_friend = None
        self.online_text = ""
        self.online_msg = msg or ("PICK A SECRET CODE", GREY)
        self.set_state("online_code")
        self.sounds.play("click")

    def online_type(self, key):
        if key == "DEL":
            self.online_text = self.online_text[:-1]
        elif key == "OK":
            self.online_go()
            return
        elif key != "SPACE" and len(self.online_text) < CODE_MAX:
            self.online_text += key
        self.sounds.play("beep")

    def online_go(self):
        code = self.online_text
        if len(code) < ONLINE_MIN:
            self.online_msg = ("TYPE AT LEAST %d LETTERS" % ONLINE_MIN, ORANGE)
            self.sounds.play("wall")
            return
        net = self.net_factory()
        if net is None:
            self.online_msg = ("ONLINE ONLY WORKS IN A WEB BROWSER", ORANGE)
            return
        self.net = net
        self.net.start(code)
        self.set_state("online_wait")
        self.sounds.play("click")

    def leave_online(self, msg=None):
        """Stop playing online (you left, or your friend did)."""
        if self.net:
            self.net.stop()
        self.net = None
        self.net_role = None
        self.sounds.listener = None
        if msg:
            self.go_menu()
            self.open_online(msg)
        else:
            self.go_menu()

    def online_again(self):
        """You pressed PLAY AGAIN. The next match starts when you BOTH have."""
        if self.again_asked:
            return
        self.again_asked = True
        if self.net:
            self.net.send({"again": 1})
        self.sounds.play("click")
        self.check_rematch()

    def check_rematch(self):
        if self.net_role == "host" and self.again_asked and self.friend_again \
                and self.state == "over":
            self.start(3)

    def update_net(self, dt):
        if not self.net:
            return
        status = self.net.status()
        if self.state == "online_wait":
            if status == "connected":
                self.net_role = self.net.role()
                self.sounds.listener = self.net_sounds.append if self.net_role == "host" else None
                self.start_vote(3)
            elif status == "error":
                self.leave_online(("COULD NOT CONNECT - TRY AGAIN!", ORANGE))
            return
        if self.mode != 3 or self.state not in ("serve", "play", "over", "vote", "vote_result"):
            return
        if status in ("closed", "error"):
            self.leave_online(("YOUR FRIEND LEFT THE GAME", ORANGE))
            return
        for msg in self.net.poll():
            if self.net_role == "host":
                if "p" in msg:                       # where your friend's paddle is
                    x, y = msg["p"]
                    self.top.target = (LW - x, LH - y)
                if msg.get("again") and self.state == "over":
                    self.friend_again = True             # your friend wants a rematch
                    self.check_rematch()
                if "vote" in msg and msg["vote"] in MAP_NAMES:
                    self.votes["top"] = msg["vote"]
                    self.friend_powers = bool(msg.get("pw"))
                    puck = msg.get("puck")
                    self.guest_puck = puck if puck in PUCK_BY_ID else "classic"
                    self.friend_skin = msg.get("skin") if msg.get("skin") in SKINS else "classic"
                    self.check_votes()
            elif msg.get("again"):
                self.friend_again = True
            elif msg.get("voted") and self.state == "vote":
                self.votes["top"] = "voted"          # your friend picked (we don't know what)
            elif "bg" in msg:
                if msg.get("skin") in SKINS:
                    self.friend_skin = msg["skin"]
                self.show_vote_result(msg["bg"], msg["flip"], msg.get("pw", False))
            elif "s" in msg:
                self.apply_snapshot(msg)

    # ---------- achievements ----------
    def stat(self, name, n=1):
        self.stats[name] = self.stats.get(name, 0) + n

    def achievement_progress(self, aid):
        """(how far you are, the goal) for one achievement."""
        st = self.stats
        done = lambda flag: sum(1 for s in self.story if s and s.get(flag))
        return {
            "first_win": (st["wins"], 1), "win10": (st["wins"], 10), "win50": (st["wins"], 50),
            "hard": (st["hard_wins"], 1), "goals100": (st["goals"], 100), "pow": (st["pow"], 1),
            "trick": (st["trick"], 1), "chest1": (st["chests"], 1), "chest20": (st["chests"], 20),
            "pucks10": (len(self.owned), 10),
            "legend": (sum(1 for p in self.owned if PUCK_BY_ID[p]["rarity"] in ("LEGENDARY", "MYTHIC")), 1),
            "diamond": (1 if "diamond" in self.owned else 0, 1),
            "skin": (len(self.skins) - 1, 1),
            "octo": (1 if "octo" in self.owned else 0, 1),
            "world": (done("done4"), 1),
            "finale": (done("done5"), 1),
            "nextgen": (done("done6"), 1),
            "cupwin": (done("done10"), 1),
            "online": (st["online_wins"], 1),
            "daily7": (self.daily_streak, 7),
        }[aid]

    def check_achievements(self):
        """Give any achievements you've just earned (with their coins)."""
        new = False
        for aid, name, what, coins in ACHIEVEMENTS:
            if aid in self.achieved:
                continue
            have, goal = self.achievement_progress(aid)
            if have >= goal:
                self.achieved.append(aid)
                self.coins += coins
                self.toasts.append([aid, 3.0])
                new = True
        if new:
            self.save()
            self.sounds.play("coin")

    def you_lost(self):
        """Did the player (bottom) lose to the computer or an online friend?"""
        return self.mode in (1, 3) and self.winner == "top"

    def update_toasts(self, secs):
        if self.toasts:
            self.toasts[0][1] -= secs
            if self.toasts[0][1] <= 0:
                self.toasts.pop(0)

    def draw_toast(self, c):
        if not self.toasts:
            return
        aid, left = self.toasts[0]
        _, name, what, coins = ACH_BY_ID[aid]
        slide = min(1.0, (3.0 - left) * 5, left * 5)        # slides in and out from the top
        box = pygame.Rect(6, int(-40 + 46 * slide), LW - 12, 38)
        c.fill(DARK, box.move(2, 2))
        c.fill((60, 40, 110), box)
        pygame.draw.rect(c, YELLOW, box, 2)
        draw_trophy(c, box.x + 14, box.y + 20, 1)
        draw_text(c, "ACHIEVEMENT!", 1, YELLOW, box.centerx + 10, box.y + 8)
        draw_text(c, name, fit_size(name, box.w - 34, (2, 1)), WHITE, box.centerx + 10, box.y + 20)
        draw_text(c, "+%d COINS" % coins, 1, GREEN, box.centerx + 10, box.y + 31)

    def draw_achievements(self, c):
        got = len(self.achieved)
        draw_text(c, "ACHIEVEMENTS", 2, YELLOW, LW // 2, 10)
        draw_text(c, "%d OF %d" % (got, len(ACHIEVEMENTS)), 1, GREY, LW // 2, 22)
        for i, (aid, name, what, coins) in enumerate(ACHIEVEMENTS):
            r = pygame.Rect(4, 28 + i * 13, LW - 8, 12)
            done = aid in self.achieved
            c.fill((40, 70, 50) if done else (24, 20, 58), r)
            if done:
                pygame.draw.circle(c, YELLOW, (r.x + 7, r.centery), 5)
                pygame.draw.lines(c, DARK, False, [(r.x + 4, r.centery), (r.x + 6, r.centery + 2),
                                                   (r.x + 10, r.centery - 2)], 1)
            else:
                pygame.draw.circle(c, (70, 70, 110), (r.x + 7, r.centery), 5, 1)
            c.blit(text_surface(name, 1, YELLOW if done else WHITE), (r.x + 15, r.y + 1))
            c.blit(text_surface(what, 1, GREY), (r.x + 15, r.y + 7))
            have, goal = self.achievement_progress(aid)
            right = "+%d" % coins if done or goal == 1 else "%d/%d" % (min(have, goal), goal)
            t = text_surface(right, 1, GREEN if done else ORANGE)
            c.blit(t, (r.right - t.get_width() - 3, r.y + 3))
        self.ach_back.draw(c)

    # ---------- the daily gift ----------
    def daily_ready(self, day=None):
        return self.daily_last != str(day or today())

    def daily_next_streak(self, day=None):
        """Which day of the streak today's gift is (it starts over if you missed a day)."""
        day = day or today()
        yesterday = str(day - datetime.timedelta(days=1))
        return self.daily_streak + 1 if self.daily_last == yesterday else 1

    # ---------- boss rush ----------
    def start_rush(self, bosses=None):
        if bosses is None:
            bosses = random.sample(RUSH_BOSSES, RUSH_SIZE)
            bosses.sort(key=lambda k: OPPONENTS[k]["ai_speed"])     # easiest first
        self.start(1, opp=bosses[0])
        self.rush = {"list": list(bosses), "beat": 0, "coins": 0}
        self.sounds.play("click")

    def rush_continue(self, quit=False):
        r = self.rush
        if r and self.winner == "bottom" and r["beat"] < len(r["list"]) and not quit:
            nxt = r["list"][r["beat"]]
            self.start(1, opp=nxt)
            self.rush = r                                       # start() doesn't end the rush
            return
        self.rush = None
        self.story_opp = None
        self.set_state("story_slots")
        self.sounds.play("click")

    def draw_rush(self, c):
        draw_text(c, "BOSS", 4, (230, 60, 80), LW // 2, 26)
        draw_text(c, "RUSH!", 4, YELLOW, LW // 2, 56)
        for n, line in enumerate(wrap_text("BEAT %d BOSSES IN A ROW. LOSE ONCE AND IT'S OVER!"
                                           % RUSH_SIZE, 28)):
            draw_text(c, line, 1, WHITE, LW // 2, 84 + n * 10)
        for i in range(RUSH_SIZE):                            # mystery bosses
            x = 22 + i * 34
            bob = int(math.sin(self.t * 4 + i) * 2)
            pygame.draw.rect(c, (40, 30, 70), (x - 14, 116 + bob, 28, 34))
            pygame.draw.rect(c, (200, 50, 70), (x - 14, 116 + bob, 28, 34), 1)
            draw_text(c, "?", 3, (200, 50, 70), x, 133 + bob)
        draw_text(c, "+%d COINS FOR EACH BOSS" % RUSH_WIN, 1, YELLOW, LW // 2, 172)
        draw_text(c, "+%d MORE FOR ALL %d!" % (RUSH_BONUS, RUSH_SIZE), 1, YELLOW, LW // 2, 184)
        draw_text(c, "YOUR BEST: %d OF %d" % (self.rush_best, RUSH_SIZE), 2, GREEN, LW // 2, 214)
        self.rush_go.draw(c)
        self.story_back.draw(c)

    # ---------- new year's ----------
    def newyear_ready(self, day=None):
        year = new_year(day)
        return bool(year) and self.newyear_got != year

    def claim_newyear(self, day=None):
        year = new_year(day)
        if not year or self.newyear_got == year:
            return False
        self.newyear_got = year
        self.coins += NEWYEAR_COINS
        if "firework" not in self.owned:
            self.owned.append("firework")
        self.save()
        self.sounds.play("fanfare")
        for _ in range(5):
            self.confetti()
        return True

    def draw_fireworks(self, c, top=0, bottom=150):
        """Fireworks popping in the sky."""
        for i in range(4):
            period = 1.6 + i * 0.3
            k = (self.clock_s + i * 0.7) % period / period
            rng = random.Random(int((self.clock_s + i * 0.7) / period) * 7 + i)
            cx, cy = rng.randint(20, LW - 20), rng.randint(top + 20, bottom - 20)
            col = rng.choice([(255, 220, 90), (255, 90, 160), (90, 200, 255), (120, 240, 120)])
            if k < 0.3:                               # the rocket going up
                c.fill(WHITE, (cx, int(bottom - (bottom - cy) * k / 0.3), 1, 3))
            else:                                     # BOOM!
                r = int((k - 0.3) / 0.7 * 26)
                fade = 1 - (k - 0.3) / 0.7
                shade = tuple(int(v * (0.5 + 0.5 * fade)) for v in col)
                for a in range(16):
                    ang = a * math.pi / 8
                    for rr, size in ((r, 3), (r * 0.6, 2)):
                        c.fill(shade, (cx + int(math.cos(ang) * rr), cy + int(math.sin(ang) * rr), size, size))
                if k < 0.4:
                    pygame.draw.circle(c, WHITE, (cx, cy), 4)

    def draw_newyear(self, c):
        self.draw_fireworks(c, 0, 120)
        year = new_year() or (today().year + 1)
        draw_text(c, "HAPPY", 3, party_color(self.t), LW // 2, 40)
        draw_text(c, "NEW YEAR!", 3, YELLOW, LW // 2, 64)
        bounce = int(abs(math.sin(self.t * 4)) * 5)
        draw_text(c, str(year), 5, party_color(self.t + 0.5), LW // 2, 110 - bounce)
        if self.newyear_ready():
            draw_text(c, "A GIFT FOR THE NEW YEAR!", 1, WHITE, LW // 2, 160)
            draw_text(c, "TAP TO CELEBRATE!", 1, GREY, LW // 2, 176)
            self.newyear_claim.label = "CELEBRATE!"
        else:
            draw_text(c, "YOU GOT:", 2, WHITE, LW // 2, 150)
            draw_coin(c, 46, 180, 2)
            draw_text(c, "+%d COINS" % NEWYEAR_COINS, 2, YELLOW, 108, 180)
            draw_puck(c, 46, 212, "firework")
            draw_text(c, "FIREWORK PUCK", 1, WHITE, 108, 212)
            draw_text(c, "PICK IT IN PUCKS!", 1, GREY, LW // 2, 240)
            self.newyear_claim.label = "YAY!"
        self.newyear_claim.draw(c)

    def holiday_ready(self, day=None):
        year = holiday_season(day)
        return bool(year) and self.holiday_got != year

    def claim_holiday(self, day=None):
        year = holiday_season(day)
        if not year or self.holiday_got == year:
            return False
        self.holiday_got = year
        self.coins += HOLIDAY_COINS
        if "present" not in self.owned:
            self.owned.append("present")
        if "candycane" not in self.skins:
            self.skins.append("candycane")
        self.save()
        self.sounds.play("chest")
        for _ in range(4):
            self.confetti()
        return True

    def draw_holiday(self, c):
        draw_text(c, "HAPPY", 3, (230, 60, 70), LW // 2, 26)
        draw_text(c, "HOLIDAYS!", 3, (80, 200, 100), LW // 2, 50)
        if self.holiday_ready():
            shake = int(math.sin(self.t * 12) * 2)
            box = pygame.Rect(LW // 2 - 26 + shake, 90, 52, 44)    # a big present
            c.fill(DARK, box.move(3, 3))
            c.fill((210, 40, 60), box)
            c.fill((255, 220, 70), (box.centerx - 4, box.y, 8, box.h))
            c.fill((255, 220, 70), (box.x, box.centery - 4, box.w, 8))
            c.fill((170, 30, 50), (box.x - 3, box.y, box.w + 6, 10))
            c.fill((255, 220, 70), (box.centerx - 4, box.y, 8, 10))
            pygame.draw.circle(c, (255, 220, 70), (box.centerx - 7, box.y - 3), 6, 2)
            pygame.draw.circle(c, (255, 220, 70), (box.centerx + 7, box.y - 3), 6, 2)
            draw_text(c, "A PRESENT FOR YOU!", 2, WHITE, LW // 2, 160)
            draw_text(c, "WHAT'S INSIDE?", 1, GREY, LW // 2, 180)
            self.holiday_claim.label = "OPEN IT!"
        else:
            draw_text(c, "YOU GOT:", 2, WHITE, LW // 2, 84)
            draw_coin(c, 46, 112, 2)
            draw_text(c, "+%d COINS" % HOLIDAY_COINS, 2, YELLOW, 104, 112)
            draw_puck(c, 46, 146, "present")
            draw_text(c, "PRESENT PUCK", 1, WHITE, 104, 146)
            draw_skin(c, 46, 182, "candycane", WHITE)
            draw_text(c, "CANDY CANE SKIN", 1, WHITE, 104, 182)
            draw_text(c, "PICK THEM IN PUCKS!", 1, GREY, LW // 2, 220)
            self.holiday_claim.label = "YAY!"
        self.holiday_claim.draw(c)

    def claim_daily(self, day=None):
        day = day or today()
        if not self.daily_ready(day):
            return 0
        self.daily_streak = self.daily_next_streak(day)
        self.daily_last = str(day)
        prize = DAILY[min(self.daily_streak, len(DAILY)) - 1]
        self.coins += prize
        self.save()
        self.sounds.play("coin")
        for _ in range(3):
            self.confetti()
        return prize

    # ---------- voting for a map ----------
    def start_vote(self, mode):
        self.mode = mode
        self.story_opp = None
        self.votes = {"bottom": None, "top": None}
        self.vote_win = None
        self.friend_powers = False
        self.friend_skin = "classic"
        self.set_state("vote")
        self.sounds.play("click")

    def vote_rects(self):
        """Where each map's picture is, in a half of the screen (0..LH/2)."""
        return [(key, pygame.Rect(9 + (i % 3) * 56, 22 + (i // 3) * 44, 52, 40))
                for i, (key, name) in enumerate(MAPS)]

    def cast_vote(self, side, key):
        if self.votes[side] == key or self.state != "vote":
            return
        self.votes[side] = key
        self.sounds.play("beep")
        if self.mode == 3 and self.net_role == "guest":
            self.net.send({"vote": key, "pw": self.my_powers, "puck": self.puck, "skin": self.skin})
        else:
            if self.mode == 3 and self.net:
                self.net.send({"voted": 1})      # tell your friend you picked
            self.check_votes()

    def check_votes(self):
        """Both picked? Same map wins - or flip a coin between the two."""
        a, b = self.votes["bottom"], self.votes["top"]
        if not a or not b or self.state != "vote":
            return
        flip = a != b
        win = random.choice((a, b)) if flip else a
        pw = self.mode == 3 and self.my_powers and self.friend_powers
        if self.mode == 3 and self.net:
            self.net.send({"bg": win, "flip": flip, "pw": pw, "skin": self.skin})
        self.show_vote_result(win, flip, pw)

    def show_vote_result(self, win, flip, pw=False):
        self.vote_win, self.vote_flip = win, flip
        self.powers_on = bool(pw)
        self.vs_scene = win
        self.set_state("vote_result")
        self.sounds.play("chest")

    def update_votes(self):
        if self.state == "vote_result" and self.t >= VOTE_SHOW:
            if self.mode == 3 and self.net_role == "guest":
                return                       # wait for your friend's game to start
            self.start(self.mode)

    def vote_tap(self, x, y):
        if self.vote_close.inflate(8, 8).collidepoint(x, y):
            if self.mode == 3:
                self.leave_online()
            else:
                self.go_menu()
            return
        half = LH // 2
        if self.mode == 3 and self.powers_rect.inflate(8, 8).collidepoint(x, y):
            if not self.votes["bottom"]:              # you can change it until you pick a map
                self.my_powers = not self.my_powers
                self.sounds.play("click")
            return
        if y >= half:
            side, lx, ly = "bottom", x, y - half
        elif self.mode == 2:
            side, lx, ly = "top", LW - x, half - y          # the top player's picture is upside down
        else:
            return
        for key, r in self.vote_rects():
            if r.inflate(4, 4).collidepoint(lx, ly):
                self.cast_vote(side, key)

    def snapshot(self):
        """Everything your friend's game needs to draw this moment (host only)."""
        snd, self.net_sounds[:] = list(self.net_sounds), []
        return {"s": self.state, "t": round(self.t, 3),
                "b": [round(self.bx, 2), round(self.by, 2)], "v": [round(self.vx, 3), round(self.vy, 3)],
                "m": [round(self.bottom.cx, 2), round(self.bottom.cy, 2)],
                "sc": [self.bottom.score, self.top.score], "w": self.winner,
                "ch": round(self.charge.get("top", 0.0), 3), "f": self.first_serve, "snd": snd,
                "fx": [self.fx_left("top"), self.fx_left("bottom")],
                "r": [self.bottom.r, self.top.r]}

    def fx_left(self, side):
        """How many seconds each power effect has left on one side."""
        return [round(max(0.0, self.fx[side][k] - self.clock_s), 2) for k in FX_KEYS]

    def apply_snapshot(self, m):
        """Show the host's game, turned around so you're at the bottom (guest only)."""
        if self.state in ("vote", "vote_result"):
            self.start(3)
        if self.state != m["s"]:
            self.state = m["s"]
            if self.state == "serve":
                self.again_asked = self.friend_again = False
        self.t = m["t"]
        self.bx, self.by = LW - BALL - m["b"][0], LH - BALL - m["b"][1]
        self.vx, self.vy = -m["v"][0], -m["v"][1]
        self.top.move_to(LW - m["m"][0], LH - m["m"][1])
        self.bottom.score, self.top.score = m["sc"][1], m["sc"][0]
        self.winner = {"bottom": "top", "top": "bottom"}.get(m["w"])
        self.charge["bottom"] = m["ch"]
        if "fx" in m:
            # the host's "top" is you; the host's "bottom" is your friend
            for side, left in (("bottom", m["fx"][0]), ("top", m["fx"][1])):
                for k, secs in zip(FX_KEYS, left):
                    self.fx[side][k] = self.clock_s + secs if secs > 0 else 0.0
            self.top.r, self.bottom.r = m["r"][0], m["r"][1]
        self.first_serve = m["f"]
        for name in m["snd"]:
            self.sounds.play(name)

    def pointer_down(self, pid, x, y, finger=False):
        if self.state == "savecode":
            if self.code_pending:
                if self.code_yes.hit(x, y):
                    self.load_code()
                elif self.code_no.hit(x, y):
                    self.code_pending = None
            elif self.code_copy.hit(x, y):
                self.show_code()
            elif self.code_enter.hit(x, y):
                self.enter_code()
            if self.code_back.hit(x, y):
                self.code_pending = None
                self.set_state("sound")
                self.sounds.play("click")
            return
        if self.state == "chapters":
            self.chapters_tap(x, y)
            return
        if self.state == "pick_kid":
            for kid, b in self.kid_buttons.items():
                big = pygame.Rect(0, 0, 76, 150)
                big.midbottom = b.rect.midbottom
                if b.hit(x, y) or big.collidepoint(x, y):
                    self.pick_kid(kid)
                    return
            return
        if self.state == "credits":
            self.credits_tap(x, y)
            return
        if self.state == "achievements":
            if self.ach_back.hit(x, y):
                self.go_menu()
            return
        if self.state == "menu" and self.trophy_rect.inflate(6, 6).collidepoint(x, y):
            self.set_state("achievements")
            self.sounds.play("click")
            return
        if self.state == "skins":
            for i, key in enumerate(SKIN_ORDER):
                if self.skin_rect(i).collidepoint(x, y):
                    self.tap_skin(key)
                    return
            if self.skin_sel and self.skin_buy.hit(x, y):
                self.buy_skin(self.skin_sel)
            elif self.skins_back.hit(x, y):
                self.set_state("pucks")
                self.sounds.play("click")
            return
        if self.state == "newyear":
            if self.newyear_claim.hit(x, y):
                if self.newyear_ready():
                    self.claim_newyear()
                else:
                    self.go_menu()
            return
        if self.state == "holiday":
            if self.holiday_claim.hit(x, y):
                if self.holiday_ready():
                    self.claim_holiday()
                else:
                    self.go_menu()
            return
        if self.state == "daily":
            if self.daily_claim.hit(x, y):
                if self.daily_ready():
                    self.claim_daily()
                else:
                    self.go_menu()
            return
        if self.state == "vote":
            self.vote_tap(x, y)
            return
        if self.state == "vote_result":
            return
        if self.state == "online_code":
            for key, r in self.code_keys:
                if r.inflate(2, 2).collidepoint(x, y):
                    self.online_type(key)
                    return
            if self.code_ok.hit(x, y):
                self.online_type("OK")
            elif self.code_back.hit(x, y):
                self.go_menu()
            return
        if self.state == "online_wait":
            if self.online_cancel.hit(x, y):
                self.leave_online()
                self.open_online()
            return
        if self.mode == 3 and self.state == "over":
            if self.t < 0.5:
                return
            if self.over_buttons[0].hit(x, y) and not self.again_asked:
                self.online_again()
            elif self.over_buttons[1].hit(x, y):
                self.leave_online()
            return
        if self.mode == 3 and self.state in ("serve", "play") and \
                self.pause_rect.inflate(10, 10).collidepoint(x, y):
            self.leave_online()                          # online: the pause button leaves
            return
        if self.state == "tutorial":
            if self.tut_skip.hit(x, y):
                self.end_tutorial()
            elif self.tut_next.hit(x, y):
                self.tutorial_next()
        elif self.state == "menu" and self.help_rect.inflate(6, 6).collidepoint(x, y):
            self.open_tutorial()
        elif self.state == "menu" and self.secret_rect.inflate(6, 6).collidepoint(x, y):
            self.open_code()
        elif self.state == "code":
            for key, r in self.code_keys:
                if r.inflate(2, 2).collidepoint(x, y):
                    self.code_type(key)
                    return
            if self.code_ok.hit(x, y):
                self.code_type("OK")
            elif self.code_back.hit(x, y):
                self.go_menu()
        elif self.state == "menu" and self.music_rect.inflate(8, 8).collidepoint(x, y):
            self.set_state("sound")
            self.sounds.play("click")
        elif self.state == "story_slots":
            if self.confirm_delete is None and self.rush_button.hit(x, y):
                self.set_state("rush")
                self.sounds.play("click")
                return
            self.story_slots_tap(x, y)
        elif self.state == "rush":
            if self.rush_go.hit(x, y):
                self.start_rush()
            elif self.story_back.hit(x, y):
                self.set_state("story_slots")
                self.sounds.play("click")
        elif self.state == "story_pick":
            for hero, b in self.pick_buttons.items():
                big = pygame.Rect(0, 0, 76, 150)
                big.midbottom = b.rect.midbottom
                if b.hit(x, y) or big.collidepoint(x, y):
                    self.pick_hero(hero)
                    return
            if self.story_back.hit(x, y):
                self.set_state("story_slots")
                self.sounds.play("click")
        elif self.state == "story_home":
            if self.story_play.hit(x, y):
                slot = self.story[self.story_slot]
                if slot["stage"] >= len(self.steps()):
                    if slot["chapter"] < LAST_CHAPTER:
                        slot["chapter"] += 1             # the next chapter unlocked!
                    slot["stage"] = 0                    # (or play the last one again)
                    self.save()
                self.run_story_step()
            elif self.change_hero.hit(x, y):
                self.set_state("story_pick")
                self.sounds.play("click")
            elif self.chapters_button.hit(x, y):
                self.set_state("chapters")
                self.sounds.play("click")
            elif self.story_back.hit(x, y):
                self.set_state("story_slots")
                self.sounds.play("click")
        elif self.state == "cutscene":
            if self.skip_rect.inflate(8, 8).collidepoint(x, y):
                self.end_cutscene()
            else:
                self.next_page()
        elif self.state == "versus":
            if self.versus_play.hit(x, y):
                self.start(1, opp=self.versus_opp)
            elif self.versus_back.hit(x, y):
                self.enter_story_home()
        elif self.state == "sound":
            for name, r in self.sliders.items():
                if r.inflate(16, 28).collidepoint(x, y):
                    self.pointers[pid] = name          # this finger now drags that slider
                    self.slide(name, x)
            if self.sound_back.hit(x, y):
                self.save()
                self.go_menu()
            elif self.voices_button.hit(x, y):
                self.voices = not self.voices
                self.save()
                self.sounds.play("click")
            elif self.view_button.hit(x, y):
                self.set_view(not VIEW["3d"])
                self.sounds.play("click")
            elif self.savecode_button.hit(x, y):
                self.code_msg = ("", WHITE)
                self.code_pending = None
                self.set_state("savecode")
                self.sounds.play("click")
        elif self.state == "menu":
            if self.menu_buttons[0].hit(x, y):
                self.choose_level()
            elif self.menu_buttons[1].hit(x, y):
                self.start_vote(2)
            elif self.chest_menu_button.hit(x, y):
                self.set_state("chest")
                self.sounds.play("click")
            elif self.online_button.hit(x, y):
                self.open_online()
            elif self.story_button.hit(x, y):
                self.confirm_delete = None
                self.set_state("story_slots")
                self.sounds.play("click")
            elif self.pucks_menu_button.hit(x, y):
                self.set_state("pucks")
                self.sounds.play("click")
            elif self.friends_button.hit(x, y):
                self.open_friends()
            elif self.skins_menu_button.hit(x, y):
                self.skin_sel = None
                self.set_state("skins")
                self.sounds.play("click")
        elif self.state == "username":
            self.username_tap(x, y)
        elif self.state == "friends":
            self.friends_tap(x, y)
        elif self.state == "invite":
            if self.invite_yes.hit(x, y):
                who, self.invite_from = self.invite_from, None
                self.play_friend(who, invite=False)
            elif self.invite_no.hit(x, y):
                self.invite_said_no = (self.invite_from, self.clock_s)
                self.invite_from = None
                self.go_menu()
        elif self.state == "chest":
            if self.open_button.hit(x, y):
                if not self.open_chest():
                    self.sounds.play("wall")
            elif self.chest_back.hit(x, y):
                self.go_menu()
        elif self.state == "opening":
            if self.t < 1.0:
                self.t = 1.0                     # tap to skip the shaking
            elif self.t > 1.3:
                pid = self.reveal[0]
                if self.puck != pid and self.equip_button.hit(x, y):
                    self.equip(pid)
                elif self.reveal_ok.hit(x, y):
                    self.set_state("chest")
                    self.sounds.play("click")
        elif self.state == "pucks":
            if PUCK_LIST.collidepoint(x, y):
                # start of a tap or a scroll: [start y, start scroll, moved?]
                self.puck_drag[pid] = [y, self.puck_scroll, False]
            if self.pucks_back.hit(x, y):
                self.go_menu()
            elif self.skins_button.hit(x, y):
                self.skin_sel = None
                self.set_state("skins")
                self.sounds.play("click")
        elif self.state == "level":
            for b in self.level_buttons:
                if b.hit(x, y):
                    self.start(1, b.label)
            if self.back_button.hit(x, y):
                self.go_menu()
        elif self.state == "over" and self.rush:
            if self.t >= 0.5 and (self.story_next.hit(x, y) or self.story_quit.hit(x, y)):
                self.rush_continue(quit=self.story_quit.hit(x, y))
        elif self.state == "over" and self.story_opp:
            if self.t < 0.5:
                return
            if self.winner == "bottom" and self.story_next.hit(x, y):
                self.story_advance()
            elif self.winner == "top" and self.story_retry.hit(x, y):
                self.start(1, opp=self.story_opp)        # same person again, no restart
            elif self.winner == "top" and self.story_quit.hit(x, y):
                self.enter_story_home()
        elif self.state == "over":
            if self.t < 0.5:   # stops a stray tap skipping the winner screen
                return
            if self.over_buttons[0].hit(x, y):
                self.start(self.mode)
            elif self.over_buttons[1].hit(x, y):
                self.go_menu()
        elif self.state == "paused":
            if self.pause_buttons[0].hit(x, y):
                self.resume()
            elif self.pause_buttons[1].hit(x, y):
                if self.rush:
                    self.rush = None
                    self.story_opp = None
                    self.set_state("story_slots")
                elif self.story_opp:
                    self.enter_story_home()
                else:
                    self.go_menu()
        elif self.state in ("serve", "play"):
            if self.pause_rect.inflate(10, 10).collidepoint(x, y):
                self.pause()
                return
            side = self.side_for(y)
            self.pointers[pid] = side
            self.steer(side, x, y, finger)

    def pointer_move(self, pid, x, y, finger=False):
        drag = self.puck_drag.get(pid)
        if drag and self.state == "pucks":
            if abs(y - drag[0]) > 4:
                drag[2] = True                       # it's a scroll, not a tap
            if drag[2]:
                self.puck_scroll = drag[1]
                self.scroll_pucks(drag[0] - y)
            return
        side = self.pointers.get(pid)
        if side in self.sliders and self.state == "sound":
            self.slide(side, x)
            return
        if side and self.state in ("serve", "play"):
            self.steer(side, x, y, finger)

    def goal_target(self, paddle):
        """How many goals this side needs to win. On Hard you only need 2!"""
        if self.story_opp:
            return STORY_WIN
        if self.mode == 1 and self.level == "HARD" and paddle is self.bottom:
            return HARD_GOALS
        return WIN_SCORE

    def song(self):
        """Which song should be playing now (None = quiet)."""
        if self.music_vol <= 0:
            return None
        if self.state == "cutscene" and self.cut and self.cut["id"] in BOSS_SCENES:
            return "HARD"              # spooky boss music
        if self.state in MENU_STATES:
            return menu_song_now()
        if self.mode == 1:
            lvl = self.scene_level()   # each level has its own song
            return lvl if lvl in SONGS else "HARD"
        return "menu"

    # ---------- story mode ----------
    def delete_rect(self, i):
        r = self.slot_rects[i]
        return pygame.Rect(r.right - 24, r.y + 4, 20, 16)

    def story_slots_tap(self, x, y):
        if self.confirm_delete is not None:
            if self.yes_button.hit(x, y):
                self.story[self.confirm_delete] = None
                self.save()
                self.sounds.play("wall")
                self.confirm_delete = None
            elif self.no_button.hit(x, y):
                self.confirm_delete = None
                self.sounds.play("click")
            return
        for i, r in enumerate(self.slot_rects):
            if self.story[i] is not None and self.delete_rect(i).inflate(6, 6).collidepoint(x, y):
                self.confirm_delete = i
                self.sounds.play("click")
                return
            if r.collidepoint(x, y):
                self.story_slot = i
                self.set_state("story_pick" if self.story[i] is None else "story_home")
                self.sounds.play("click")
                return
        if self.story_back.hit(x, y):
            self.go_menu()

    def enter_story_home(self):
        self.story_opp = None
        self.cut = None
        self.pointers.clear()
        self.particles.clear()
        self.set_state("story_home")

    def steps(self, slot=None):
        slot = slot or self.story[self.story_slot]
        boss = "boss_" + (slot.get("hero") if slot.get("hero") in ("emily", "rod") else "emily")
        return [(kind, boss if k == "parent" else k) for kind, k in CHAPTERS[slot.get("chapter", 1)]]

    def matches(self, slot=None):
        return [k for kind, k in self.steps(slot) if kind == "match"]

    def run_story_step(self):
        """Go to whatever comes next in this save's chapter."""
        slot = self.story[self.story_slot]
        if slot["stage"] >= len(self.steps()):
            self.enter_story_home()
            return
        kind, key = self.steps()[slot["stage"]]
        self.particles.clear()
        if kind == "pick":
            self.set_state("pick_kid")
            return
        if kind == "scene":
            self.cut = {"id": key, "page": 0}
            self.set_state("cutscene")
            self.sounds.play("click")
        else:
            self.versus_opp = key
            self.story_opp = None
            self.set_state("versus")
            self.sounds.play("click")

    def story_advance(self):
        """This step is done: save it and go on to the next one."""
        slot = self.story[self.story_slot]
        steps = self.steps()
        kind, key = steps[min(slot["stage"], len(steps) - 1)]
        if kind == "match" and key in STORY_PUCKS and STORY_PUCKS[key] not in self.owned:
            self.owned.append(STORY_PUCKS[key])  # an exclusive puck for beating them
        slot["stage"] += 1
        if slot["stage"] >= len(steps):
            ch = slot["chapter"]
            slot["done" if ch == 1 else "done%d" % ch] = True
            paid = slot.setdefault("paid", [])
            if ch not in paid:
                paid.append(ch)
                self.coins += CHAPTER_PRIZES.get(ch, 0)   # the chapter prize, once
                self.sounds.play("coin")
        self.save()
        self.story_opp = None
        if slot["stage"] >= len(steps) and slot["chapter"] == CREDITS_CHAPTER:
            self.start_credits()                     # THE END (or is it?)
        elif slot["stage"] >= len(steps):
            self.enter_story_home()
        else:
            self.run_story_step()

    def next_page(self):
        if self.cut is None:
            return
        here = CUTSCENES[self.cut["id"]][self.cut["page"]][0]
        if here == "the_end_real" and self.t - self.cut.get("since", 0.0) < 5.5:
            return                                # wait for "NO, LIKE FOR REAL THIS TIME!"
        self.cut["page"] += 1
        self.cut["since"] = self.t
        self.sounds.play("click")
        self.particles.clear()
        if self.cut["page"] >= len(CUTSCENES[self.cut["id"]]):
            self.end_cutscene()

    def end_cutscene(self):
        self.cut = None
        self.story_advance()

    def player_key(self, slot=None):
        """Who you play as: Emily or Rod - or their kid, in Chapter 6."""
        if slot is None and self.story_slot is not None:
            slot = self.story[self.story_slot]
        slot = slot or next((s for s in self.story if s), None)
        if not slot:
            return "emily"                       # Boss Rush with no story save yet
        if slot.get("chapter", 1) >= 6 and slot.get("kid") in HEROES:
            return slot["kid"]
        return slot["hero"]

    def story_text(self, text):
        slot = self.story[self.story_slot]
        return (text.replace("{HERO}", HEROES[self.player_key(slot)]["name"])
                    .replace("{PARENT}", HEROES[slot["hero"]]["name"]))

    def pick_kid(self, kid):
        slot = self.story[self.story_slot]
        slot["kid"] = kid
        self.sounds.play("chest")
        self.story_advance()

    def pick_hero(self, hero):
        slot = self.story[self.story_slot]
        if slot is None:
            self.story[self.story_slot] = {"hero": hero, "chapter": 1, "stage": 0,
                                           "done": False, "done2": False, "done3": False,
                                           "done4": False, "done5": False, "done6": False,
                                           "done7": False, "done8": False, "done9": False,
                                           "done10": False, "done11": False, "done12": False,
                                           "kid": None, "paid": []}
        else:
            slot["hero"] = hero
        self.save()
        self.sounds.play("coin")
        self.sparks(LW / 2, 80, HEROES[hero]["color"], 30)
        self.set_state("story_home")

    def set_volume(self, name, value):
        value = clamp(value, 0.0, 1.0)
        if name == "music":
            self.music_vol = value
        else:
            self.sfx_vol = value
        self.sounds.set_volumes(self.music_vol, self.sfx_vol)

    def slide(self, name, x):
        """Move a volume slider to finger position x."""
        r = self.sliders[name]
        value = round(clamp((x - r.x) / r.w, 0.0, 1.0) * 20) / 20     # steps of 5%
        self.set_volume(name, value)
        if name == "sfx" and self.clock_s - self.last_preview > 0.15:
            self.last_preview = self.clock_s
            self.sounds.play("beep")        # let you hear how loud the beeps are
        self.save()

    # ---------- mouse ----------
    # While playing, the mouse can't pull your paddle off your side of the table.
    def mouse_area(self):
        top = LH / 2 if self.mode == 1 else 0
        return top, LH - 1

    def table_xy(self, x, y):
        """In 3D, a tap on the tilted table means a spot on the flat table."""
        if VIEW["3d"] and self.state in ("serve", "play"):
            return unproject(x, y)
        return x, y

    def mouse_xy(self, e):
        """Where the mouse is, in game pixels (kept inside the playing area)."""
        x, y = self.table_xy(e.pos[0] / SCALE, e.pos[1] / SCALE)
        if self.state in ("serve", "play"):
            top, bottom = self.mouse_area()
            x, y = clamp(x, 0, LW - 1), clamp(y, top, bottom)
        self.vmouse = (x, y)
        return x, y

    def side_for(self, y):
        if self.mode in (1, 3):
            return "bottom"          # one player: drag anywhere
        return "bottom" if y >= LH / 2 else "top"

    def steer(self, side, x, y=None, finger=False):
        """Point a paddle at a spot. y=None keeps its height."""
        paddle = self.bottom if side == "bottom" else self.top
        if y is None:
            y = paddle.target[1] if paddle.target else paddle.cy
        elif finger:
            # keep the paddle just in front of the finger so it isn't hidden
            y += FINGER_GAP if paddle.top_side else -FINGER_GAP
        paddle.target = (x, y)

    def pause(self):
        self.paused_from = self.state
        self.paused_t = self.t
        self.pointers.clear()
        self.set_state("paused")
        self.sounds.play("click")

    def resume(self):
        self.state = self.paused_from
        self.t = self.paused_t
        self.sounds.play("click")

    def go_menu(self):
        self.story_opp = None
        self.cut = None
        self.pointers.clear()
        self.particles.clear()
        self.reset_ball(1)
        self.vx, self.vy = 1.0, 2.0
        self.set_state("menu")
        self.sounds.play("click")

    # ---------- update ----------
    def step(self, dt, events=()):
        """dt is measured in frames (1.0 = one 60th of a second)."""
        secs = dt / FPS
        self.clock_s += secs
        self.sounds.tick()
        song = self.song()
        if song in MENU_SONGS[1:]:
            self.sounds.want(song)
        if song and song != "menu" and not self.sounds.music_ready(song):
            song = "menu"            # level song not built yet: keep the menu tune going
        if song:
            self.sounds.start_music(song)
        else:
            self.sounds.stop_music()
        for e in events:
            self.handle_event(e)
        if not self.username and not self.name_checked and self.state == "menu":
            self.name_checked = True
            self.open_username()                     # first, make a username
        elif not self.tutorial_seen and self.state == "menu":
            self.open_tutorial()                     # first time playing: show how!
        elif not self.daily_checked and self.state == "menu":
            self.daily_checked = True
            if self.daily_ready():
                self.set_state("daily")              # today's gift is waiting!
        elif not self.newyear_checked and self.state == "menu":
            self.newyear_checked = True
            if self.newyear_ready():
                self.set_state("newyear")            # happy new year!
        elif not self.holiday_checked and self.state == "menu":
            self.holiday_checked = True
            if self.holiday_ready():
                self.set_state("holiday")            # a holiday present!
        self.update_net(dt)
        if holiday_season():
            for f in self.snow:                      # falling snow on the menus
                f[1] += f[2] * dt
                f[0] += math.sin(self.clock_s + f[2]) * 4 * dt
                if f[1] > LH:
                    f[0], f[1] = random.uniform(0, LW), -2
        self.update_friends()
        self.update_votes()
        self.update_toasts(secs)
        self.update_voices()
        if self.state in MENU_STATES or self.state in ("over", "story_home", "cutscene"):
            if int(self.clock_s * 2) != int((self.clock_s - secs) * 2):
                self.check_achievements()            # twice a second, not during a game
        if not self.back_pay_saved:
            self.back_pay_saved = True
            self.save()                              # keep the chapter prizes you were given
        if self.mode == 3 and self.net_role == "guest" and self.state in ("serve", "play", "over"):
            self.t += secs
            self.update_particles(dt)
            if self.state != "over":
                # the guest only moves its own paddle; your friend's game does the rest
                self.bottom.start_frame()
                self.keyboard(dt)
                self.human_glide(self.bottom, "bottom", dt)
                self.bottom.end_frame(dt)
                if self.net:
                    self.net.send({"p": [round(self.bottom.cx, 2), round(self.bottom.cy, 2)]})
            elif self.you_lost():
                if random.random() < 0.6 * dt:
                    self.particles.append([random.uniform(0, LW), -4, -0.2,
                                           random.uniform(2.5, 3.5), 200, (120, 130, 160)])
            elif random.random() < 0.5 * dt:
                self.confetti()
                if random.random() < 0.15:
                    self.sparks(random.uniform(20, LW - 20), random.uniform(30, LH - 60),
                                random.choice((YELLOW, PINK, GREEN, BLUE, ORANGE)), 28)
            return
        if self.state == "paused":
            return
        self.t += secs
        if self.state in ("serve", "play") and self.mode in (1, 3):
            for paddle, side, base in ((self.top, "top", getattr(self, "top_r", MALLET_R)),
                                       (self.bottom, "bottom", MALLET_R)):
                if side == "bottom" and self.mode != 3:
                    continue
                small = self.clock_s < self.fx[side]["shrink"]
                paddle.r = max(5, int(base * 0.55)) if small else base
        if self.state == "play":
            for owner, target in ((self.bottom, "top"), (self.top, "bottom")):
                if self.power_of(owner) == "roast":
                    self.roast_t[target] += secs
                    if self.roast_t[target] >= ROAST_EVERY:
                        self.flashbang(target)
        self.update_particles(dt)
        if self.state == "cutscene" and self.cut:
            scene = CUTSCENES[self.cut["id"]][self.cut["page"]][0]
            if scene in ("cheer", "trophy", "signup", "world_trophy", "party", "party_octo",
                         "legend", "family") and random.random() < 0.5 * dt:
                self.confetti()
        for a in getattr(self, "animals", ()):
            a[1] += a[3] * dt
            a[4] += dt / 20
            if a[1] > LW + 12:
                a[1] = -30
            elif a[1] < -30:
                a[1] = LW + 12

        if self.state in MENU_STATES and self.state != "opening":
            self.update_demo(dt)
            return
        if self.state == "opening":
            if self.t < 1.0 and int(self.t * 8) != int((self.t - secs) * 8):
                self.sounds.play("shake")
            if self.t >= 1.0 and not getattr(self, "burst_done", False):
                self.burst_done = True
                self.sounds.play("chest")
                pid = self.reveal[0]
                color = RARITY_COLORS[PUCK_BY_ID[pid]["rarity"]]
                self.sparks(LW / 2, 110, color, 40)
                self.sparks(LW / 2, 110, YELLOW, 20)
            elif self.t < 1.0:
                self.burst_done = False
            if self.t > 1.0 and PUCK_BY_ID[self.reveal[0]]["rarity"] in ("EPIC", "LEGENDARY") \
                    and random.random() < 0.3 * dt:
                self.confetti()
            return
        if self.state == "over":
            if self.you_lost():
                for _ in range(2):                       # a sad grey rain
                    if random.random() < 0.6 * dt:
                        self.particles.append([random.uniform(0, LW), -4, -0.2,
                                               random.uniform(2.5, 3.5), 200, (120, 130, 160)])
            else:
                if random.random() < 0.5 * dt:
                    self.confetti()
                if random.random() < 0.06 * dt:          # fireworks!
                    self.sparks(random.uniform(20, LW - 20), random.uniform(30, LH - 60),
                                random.choice((YELLOW, PINK, GREEN, BLUE, ORANGE)), 28)
                    self.sounds.play("wall")
            self.send_snapshot()
            return

        self.bottom.start_frame()
        self.top.start_frame()
        self.keyboard(dt)
        if not self.bottom_ai:
            self.human_glide(self.bottom, "bottom", dt)
        if self.mode in (2, 3):
            self.human_glide(self.top, "top", dt)
        if self.mode == 1:
            self.ai(self.top, dt, coming=self.vy < 0)
        if self.bottom_ai:
            self.ai(self.bottom, dt, coming=self.vy > 0)
        self.bottom.end_frame(dt)
        self.charge_power(dt)
        self.top.end_frame(dt)

        if self.state == "serve":
            before = int((SERVE_TIME - (self.t - secs)) / 0.4)
            after = int((SERVE_TIME - self.t) / 0.4)
            if after != before and 0 <= after <= 2:
                self.sounds.play("beep")
            if self.t >= SERVE_TIME:
                self.first_serve = False
                self.launch()
            self.send_snapshot()
            return

        if self.vx == 0 and self.vy == 0:
            # nobody has hit the puck yet: after 3 seconds it slides off by itself
            self.still_time = getattr(self, "still_time", 0.0) + secs
            if self.still_time > 3.0:
                away = -1 if self.by + BALL / 2 > LH / 2 else 1
                self.vx = random.uniform(-0.6, 0.6)
                self.vy = away * START_SPEED
        self.move_ball(dt)
        self.send_snapshot()

    def send_snapshot(self):
        if self.mode == 3 and self.net_role == "host" and self.net:
            self.net.send(self.snapshot())

    def human_glide(self, paddle, side, dt):
        """Move a real player's paddle. Online, puck powers can freeze or slow it."""
        if self.mode == 3:
            fx = self.fx[side]
            if self.clock_s < fx["freeze"] or self.clock_s < fx["flash"] - FLASH_TIME / 3:
                return
            if self.clock_s < fx["slow"]:
                dt *= 0.5
        paddle.glide(dt)

    def is_human(self, paddle):
        """Only real players get a power bar - never the computer."""
        if paddle is self.bottom:
            return not self.bottom_ai
        return self.mode in (2, 3)

    def charge_power(self, dt):
        """Pulling your paddle back (towards your own goal) fills your power bar."""
        if self.state != "play" or not hasattr(self, "charge"):
            return
        for side, paddle in (("bottom", self.bottom), ("top", self.top)):
            if not self.is_human(paddle):
                continue
            back = -paddle.vy if paddle.top_side else paddle.vy
            if back > 0:
                self.charge[side] = min(1.0, self.charge[side] + back * dt / POWER_PULL)

    def keyboard(self, dt):
        try:
            keys = pygame.key.get_pressed()
        except pygame.error:
            return
        arrows = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT], keys[pygame.K_DOWN] - keys[pygame.K_UP])
        wasd = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
        if self.mode in (1, 3):
            arrows = (arrows[0] + wasd[0], arrows[1] + wasd[1])
            wasd = (0, 0)
        for paddle, (kx, ky) in ((self.bottom, arrows), (self.top, wasd)):
            if kx or ky:
                paddle.target = None
                paddle.nudge(kx * KEY_SPEED * dt, ky * KEY_SPEED * dt)

    def ai(self, paddle, dt, coming):
        """The computer's paddle: guards its goal, then rushes out to hit the ball."""
        speed = self.ai_speed
        if paddle is self.top and self.mode == 1:
            if self.clock_s < self.scare_until:
                return                               # scared stiff by the cat!
            if self.clock_s < self.flash_until - FLASH_TIME / 3:
                return                               # blinded by the flashbang!
            if self.clock_s < self.ghost_until:
                return                               # can't see the ghost puck
            if self.clock_s < self.slow_until:
                speed *= 0.5                         # chilled by the ice puck
        goal = -1 if paddle.top_side else 1        # which way its own goal is
        bxc, byc = self.bx + BALL / 2, self.by + BALL / 2
        aim = paddle.err * 0.55
        if self.vx == 0 and self.vy == 0:
            aim = clamp(aim, -4, 4)        # serving a still puck: hit it near the middle
        if self.state != "play":
            tx, ty = LW / 2, paddle.home_y
        elif (byc - LH / 2) * goal > 0 and (coming or abs(self.vy) < 1.2):
            # Ball is on its side: go and hit it from behind
            lead = 5 if self.ai_predict else 0
            px, py = bxc + self.vx * lead, byc + self.vy * lead
            if (paddle.cy - byc) * goal < 3:
                # paddle is in front of the ball: go round it first
                side = 1 if paddle.cx < bxc else -1
                tx, ty = bxc - side * (paddle.r + 8), byc + goal * (paddle.r + 6)
            else:
                tx, ty = px + aim, py + goal * 4
        elif coming:
            # Ball heading its way: stand in front of the goal where it will arrive
            x = self.landing_x(paddle) if self.ai_predict else bxc
            tx, ty = x + aim, paddle.home_y
        else:
            tx, ty = LW / 2 + (bxc - LW / 2) * 0.3, paddle.home_y
        paddle.head_to(tx, ty, speed * dt)

    def landing_x(self, paddle):
        """Where the ball will be when it reaches this paddle (counting wall bounces)."""
        if paddle.top_side:
            dist = self.by - (paddle.cy + paddle.r)
        else:
            dist = (paddle.cy - paddle.r - BALL) - self.by
        if self.vy == 0 or dist < 0:
            return self.bx + BALL / 2
        x = self.bx + self.vx * dist / abs(self.vy)
        width = LW - BALL
        x %= 2 * width
        if x > width:
            x = 2 * width - x
        return x + BALL / 2

    def slime_wall(self):
        """The slime puck hit a wall. On its owner's side, it goes slow for a moment."""
        on_top = self.by + BALL / 2 < LH / 2
        for owner in (self.bottom, self.top):
            if self.power_of(owner) == "slime" and on_top == owner.top_side:
                self.slime_until = self.clock_s + 0.5
                self.sparks(self.bx + BALL / 2, self.by + BALL / 2, (120, 220, 90), 8)

    def move_ball(self, dt):
        if self.clock_s < self.slime_until:
            dt *= 0.5                                # slimy and slow, giving you time
        self.trail.append((self.bx, self.by))
        if len(self.trail) > 4:
            self.trail.pop(0)
        # each puck leaves its own sparkly trail
        if random.random() < 0.6 * dt:
            col = random.choice(PUCK_BY_ID[self.puck]["trail"])
            self.particles.append([self.bx + BALL / 2 + random.uniform(-2, 2),
                                   self.by + BALL / 2 + random.uniform(-2, 2),
                                   random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3),
                                   random.uniform(8, 16), col])
        on_top = self.by + BALL / 2 < LH / 2
        if self.clock_s < self.zig_until and on_top == (self.zig_side == "top"):
            self.vx += math.cos(self.clock_s * 14) * 0.45 * dt   # only wiggles on THEIR side
        for owner, other in ((self.bottom, self.top), (self.top, self.bottom)):
            # magnet: the puck slides away from the other player's paddle
            if self.power_of(owner) != "magnet":
                continue
            on_their_side = (self.by + BALL / 2 < LH / 2) == (other is self.top)
            if on_their_side:
                dx = (self.bx + BALL / 2) - other.cx
                dy = (self.by + BALL / 2) - other.cy
                if abs(dx) < 34 and abs(dy) < 60:
                    self.vx += (0.12 if dx >= 0 else -0.12) * dt
        self.vx = clamp(self.vx, -self.max_speed, self.max_speed)
        # Move in small steps so a fast ball never skips through a paddle
        steps = max(1, int(math.ceil(max(abs(self.vx), abs(self.vy)) * dt)))
        for _ in range(steps):
            self.bx += self.vx * dt / steps
            self.by += self.vy * dt / steps
            if self.bx < 0:
                self.bx = 0
                self.vx = abs(self.vx)
                self.wall_hits += 1
                self.slime_wall()
                self.sounds.play("wall")
            elif self.bx > LW - BALL:
                self.bx = LW - BALL
                self.vx = -abs(self.vx)
                self.wall_hits += 1
                self.slime_wall()
                self.sounds.play("wall")
            self.collide(self.bottom)
            self.collide(self.top)
            if self.by > LH:
                self.point(self.top, loser=self.bottom)
                return
            if self.by + BALL < 0:
                self.point(self.bottom, loser=self.top)
                return

    def collide(self, paddle):
        """Bounce the ball off a round paddle."""
        bxc, byc = self.bx + BALL / 2, self.by + BALL / 2
        dx, dy = bxc - paddle.cx, byc - paddle.cy
        reach = paddle.r + BALL / 2 + PUCK_BY_ID[self.puck].get("big", 0)
        dist = math.hypot(dx, dy)
        if dist >= reach:
            return
        if dist < 0.01:
            dx, dy, dist = 0.0, (1.0 if paddle.top_side else -1.0), 1.0
        nx, ny = dx / dist, dy / dist
        # push the ball out so it is just touching
        self.bx = paddle.cx + nx * reach - BALL / 2
        self.by = paddle.cy + ny * reach - BALL / 2
        # The paddle's own speed is NOT added: the ball just bounces off,
        # so swinging the paddle doesn't make the ball super fast.
        dot = self.vx * nx + self.vy * ny
        if dot < 0:
            self.vx -= 2 * dot * nx
            self.vy -= 2 * dot * ny
        elif paddle.vx * nx + paddle.vy * ny > 0:
            # the paddle pushed into the ball (or hit the still puck): send it
            # the direction it was pushed
            speed = max(math.hypot(self.vx, self.vy), START_SPEED)
            self.vx, self.vy = nx * speed, ny * speed
        else:
            return                       # already moving apart
        self.bounce(paddle)

    def bounce(self, paddle):
        if self.boost != 1.0 and self.boosted_by is not paddle:
            # the other player's speed power stops when you touch the puck
            self.vx /= self.boost
            self.vy /= self.boost
            self.boost, self.boosted_by = 1.0, None
        side_hit = "top" if paddle.top_side else "bottom"
        if side_hit == getattr(self, "zig_side", None):
            self.zig_until = 0.0                 # and so does their wiggle
        hit_speed = math.hypot(self.vx, self.vy)
        self.speed = min(max(self.speed * self.speed_up, hit_speed), self.max_speed)
        self.top_speed = max(self.top_speed, self.speed)
        if hit_speed > 0:
            self.vx *= self.speed / hit_speed
            self.vy *= self.speed / hit_speed
        # never let the ball crawl sideways forever
        min_vy = 0.3 * self.speed
        if abs(self.vy) < min_vy:
            away = 1 if paddle.top_side else -1
            self.vy = math.copysign(min_vy, self.vy) if self.vy else away * min_vy
            self.vx = math.copysign(math.sqrt(self.speed ** 2 - min_vy ** 2), self.vx or 1)
        self.hits += 1
        self.last_hit_by = paddle
        self.wall_hits = 0
        side = "top" if paddle.top_side else "bottom"
        if self.is_human(paddle) and self.charge.get(side, 0) > 0.05:
            # let the power go: a harder hit, then the bar is empty again
            p = self.charge[side]
            boost = 1 + POWER_BOOST * p
            fast = math.hypot(self.vx, self.vy) * boost
            limit = self.max_speed * POWER_LIMIT
            if fast > limit:
                boost *= limit / fast
            self.vx *= boost
            self.vy *= boost
            self.charge[side] = 0.0
            if p > 0.6 and paddle is self.bottom:
                self.stat("pow")
            if p > 0.6:
                self.pow_until = self.clock_s + 0.6
                self.pow_at = (self.bx + BALL / 2, self.by + BALL / 2)
                self.sparks(self.bx + BALL / 2, self.by + BALL / 2, YELLOW, 16)
                self.sounds.play("go")
        self.player_hit(paddle)
        # the other paddle's computer brain aims a little differently each time
        other = self.top if paddle is self.bottom else self.bottom
        other.err = random.uniform(-self.ai_aim, self.ai_aim)
        if random.random() < self.ai_tricky:
            # Tricky shot: hit the ball off-centre so it flies off at an
            # angle, away from where the player is.
            away = -1 if paddle.center < LW / 2 else 1
            other.err = away * random.uniform(12, 19) + random.uniform(-1, 1) * self.ai_aim / 2
        level = int((self.speed - START_SPEED) / (MAX_SPEED - START_SPEED) * 5.99)
        if self.puck == "pals":
            self.meme = random.choice(MEME_SOUNDS)   # the PALS puck: a silly sound!
            self.sounds.play(self.meme)
        else:
            self.sounds.play("paddle%d" % clamp(level, 0, 5))
        self.sparks(self.bx + BALL / 2, self.by + BALL / 2, paddle.color, 8)

    def point(self, scorer, loser):
        scorer.score += 1
        # trick shot: you hit it, it bounced off a wall, and went in!
        if getattr(self, "last_hit_by", None) is scorer and self.wall_hits >= 1 and \
                (self.is_human(scorer) or self.mode == 3):
            self.trick_until = self.clock_s + 1.5
            self.trick_side = "bottom" if scorer is self.bottom else "top"
            self.sounds.play("trick")
            self.sparks(self.bx + BALL / 2, clamp(self.by, 4, LH - 4), YELLOW, 30)
            if scorer is self.bottom and self.mode in (1, 3):
                self.stat("trick")
                if self.mode == 1:
                    self.coins += TRICK_COINS
                    self.save()
        if scorer is self.bottom and self.is_human(self.bottom) and self.mode in (1, 3):
            self.stat("goals")
        self.sparks(self.bx + BALL / 2, clamp(self.by, 4, LH - 4), scorer.color, 18)
        if scorer.score >= self.goal_target(scorer):
            self.winner = "bottom" if scorer is self.bottom else "top"
            self.pointers.clear()
            self.set_state("over")
            self.sounds.play("meme_sad" if self.you_lost() else "fanfare")
            self.reward = 0
            if self.winner == "bottom" and not self.bottom_ai:
                if self.mode == 1:
                    self.stat("wins")
                    if self.level == "HARD" and not self.story_opp:
                        self.stat("hard_wins")
                elif self.mode == 3:
                    self.stat("online_wins")
            self.taunt = False
            if self.rush and self.winner == "bottom":
                self.rush["beat"] += 1
                self.rush["coins"] += RUSH_WIN
                self.coins += RUSH_WIN
                if self.rush["beat"] >= len(self.rush["list"]):
                    self.rush["coins"] += RUSH_BONUS
                    self.coins += RUSH_BONUS
                    for _ in range(4):
                        self.confetti()
                self.rush_best = max(self.rush_best, self.rush["beat"])
                self.save()
            if self.story_opp == "octo" and not self.rush:
                slot = self.story[self.story_slot]
                if self.winner == "top":
                    slot["octo_losses"] = slot.get("octo_losses", 0) + 1
                    self.taunt = slot["octo_losses"] % 5 == 0     # every 5 losses in a row
                else:
                    slot["octo_losses"] = 0
                self.save()
            if self.mode == 1 and self.winner == "bottom" and not self.story_opp:
                self.reward = COIN_REWARD[self.level]
                if self.puck == "diamond":
                    self.reward *= 2             # the diamond puck: double coins!
                self.coins += self.reward
                self.save()
                self.sounds.play("coin")
            for _ in range(20):
                self.confetti()
        else:
            self.sounds.play("score")
            # the player who got scored on gets the puck on their side,
            # and both paddles go back to their starting spots
            self.reset_ball(1 if loser is self.bottom else -1)
            self.bottom.move_to(LW / 2)
            self.top.move_to(LW / 2)
            self.charge = {"bottom": 0.0, "top": 0.0}
            self.set_state("serve")

    def update_demo(self, dt):
        """The menu's pretend air hockey match (no sounds, never ends)."""
        self.bx += self.vx * dt
        self.by += self.vy * dt
        if self.bx < 0 or self.bx > LW - BALL:
            self.vx = -self.vx
            self.bx = clamp(self.bx, 0, LW - BALL)
        bxc, byc = self.bx + BALL / 2, self.by + BALL / 2
        reach = MALLET_R + BALL / 2
        for paddle, toward in ((self.demo_top, self.vy < 0), (self.demo_bottom, self.vy > 0)):
            # chase the puck when it's coming, otherwise drift back to the middle
            if toward:
                tx = bxc + paddle.err
            else:
                tx = LW / 2 + (bxc - LW / 2) * 0.3
            paddle.head_to(tx, paddle.home_y, 2.6 * dt)
            dx, dy = bxc - paddle.cx, byc - paddle.cy
            if toward and math.hypot(dx, dy) < reach:
                # bounce off at an angle that depends where it hit
                direction = 1 if paddle.top_side else -1
                vx = dx / reach * 2.4 + random.uniform(-0.3, 0.3)
                self.vx, self.vy = vx, direction * 2.2
                self.by = paddle.cy + direction * reach - BALL / 2
                other = self.demo_bottom if paddle is self.demo_top else self.demo_top
                other.err = random.uniform(-6, 6)
                self.sparks(bxc, byc, paddle.color, 6)
        # a missed puck just bounces off the end
        if self.by < 0 or self.by > LH - BALL:
            self.vy = -self.vy
            self.by = clamp(self.by, 0, LH - BALL)
        # sparkly trail in the equipped puck's colours (only where the puck is shown)
        if self.state in ("menu", "level") and random.random() < 0.5 * dt:
            col = random.choice(PUCK_BY_ID[self.puck]["trail"])
            self.particles.append([bxc + random.uniform(-2, 2), byc + random.uniform(-2, 2),
                                   random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3),
                                   random.uniform(8, 14), col])

    # ---------- sparkly bits ----------
    def sparks(self, x, y, color, n):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(0.5, 2.2)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s,
                                   random.uniform(12, 26), color])

    def confetti(self):
        color = random.choice((YELLOW, BLUE, PINK, GREEN, ORANGE, WHITE))
        self.particles.append([random.uniform(0, LW), -4, random.uniform(-0.4, 0.4),
                               random.uniform(0.6, 1.6), 400, color])

    def update_particles(self, dt):
        alive = []
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] > 0 and -10 < p[1] < LH + 10:
                alive.append(p)
        self.particles = alive[-300:]

    # ---------- drawing ----------
    def draw(self):
        c = self.canvas
        half = LH // 2
        if self.state in MENU_STATES:
            c.fill(BG_BOTTOM)
            if holiday_season():                 # snowflakes behind the menus
                for x, y, sp in self.snow:
                    c.fill((200, 210, 240) if sp > 14 else (110, 120, 170), (int(x), int(y), 1 + (sp > 16), 1 + (sp > 16)))
        elif self.mode == 1 or (self.mode in (2, 3) and self.vs_scene):
            c.blit(background(self.scene_level()), (0, 0))       # the level's map, or the one you voted for
            for name, x, y, speed, phase in getattr(self, "animals", ()):
                bob = int(round(math.sin(phase) * 2))
                c.blit(sprite(name, speed < 0), (int(x), y + bob))
        else:
            c.fill(BG_TOP, (0, 0, LW, half))
            c.fill(BG_BOTTOM, (0, half, LW, LH - half))
        # side walls
        c.fill(NET, (0, 0, 1, LH))
        c.fill(NET, (LW - 1, 0, 1, LH))

        if self.state == "menu":
            self.draw_menu(c)
        elif self.state == "level":
            self.draw_level(c)
        elif self.state == "chest":
            self.draw_chest_screen(c)
        elif self.state == "opening":
            self.draw_opening(c)
        elif self.state == "pucks":
            self.draw_pucks(c)
        elif self.state == "code":
            self.draw_code(c)
        elif self.state == "tutorial":
            self.draw_tutorial(c)
        elif self.state == "daily":
            self.draw_daily(c)
        elif self.state == "skins":
            self.draw_skins(c)
        elif self.state == "achievements":
            self.draw_achievements(c)
        elif self.state == "credits":
            self.draw_credits(c)
        elif self.state == "savecode":
            self.draw_savecode(c)
        elif self.state == "username":
            self.draw_username(c)
        elif self.state == "holiday":
            self.draw_holiday(c)
        elif self.state == "newyear":
            self.draw_newyear(c)
        elif self.state == "rush":
            self.draw_rush(c)
        elif self.state == "friends":
            self.draw_friends(c)
        elif self.state == "invite":
            self.draw_invite(c)
        elif self.state == "chapters":
            self.draw_chapters(c)
        elif self.state == "pick_kid":
            draw_text(c, "WHO DO YOU", 3, YELLOW, LW // 2, 24)
            draw_text(c, "WANT TO BE?", 3, YELLOW, LW // 2, 46)
            for i, (kid, b) in enumerate(self.kid_buttons.items()):
                bob = int(math.sin(self.t * 4 + i * 1.6) * 3)
                pygame.draw.circle(c, (30, 30, 70), (b.rect.centerx, 140), 40)
                draw_hero(c, kid, b.rect.centerx, 136 + bob, scale=2)
                b.draw(c)
            parent = HEROES[self.story[self.story_slot]["hero"]]["name"]
            draw_text(c, parent + "'S KIDS", 1, GREY, LW // 2, 262)
        elif self.state == "vote":
            self.draw_vote(c)
        elif self.state == "vote_result":
            self.draw_vote_result(c)
        elif self.state == "online_code":
            self.draw_online_code(c)
        elif self.state == "online_wait":
            self.draw_online_wait(c)
        elif self.state == "sound":
            self.draw_sound(c)
        elif self.state == "story_slots":
            self.draw_story_slots(c)
        elif self.state == "story_pick":
            self.draw_story_pick(c)
        elif self.state == "story_home":
            self.draw_story_home(c)
        elif self.state == "cutscene":
            self.draw_cutscene(c)
        elif self.state == "versus":
            self.draw_versus(c)
        else:
            if VIEW["3d"]:
                self.draw_field(c, pieces=False)
                warp_table(c.copy(), c)
                self.draw_3d_pieces(c)
            else:
                self.draw_field(c)
            if self.state == "serve":
                self.draw_serve(c)
            elif self.state == "over":
                self.draw_over(c)
            elif self.state == "paused":
                self.draw_paused(c)

        on_table = VIEW["3d"] and self.state in ("serve", "play", "over", "paused")
        for p in self.particles:
            if on_table:
                sx, sy, _ = project(p[0], p[1])
                c.fill(p[5], (int(sx), int(sy), 2, 2))
            else:
                c.fill(p[5], (int(p[0]), int(p[1]), 2, 2))
        self.draw_toast(c)

    def draw_3d_pieces(self, c):
        """The paddles and puck, as 3D pieces on the tilted table (far ones first)."""
        pieces = [(self.top.cy, lambda: draw_3d_paddle(c, self.top)),
                  (self.bottom.cy, lambda: draw_3d_paddle(c, self.bottom))]
        if self.state in ("play", "paused", "serve"):
            alpha = 255
            if self.clock_s < self.fx["bottom"]["ghost"]:
                alpha = 25
            elif self.clock_s < self.ghost_until:
                alpha = 190
            pieces.append((self.by + BALL / 2,
                           lambda: draw_3d_puck(c, self.bx + BALL / 2, self.by + BALL / 2, self.puck, alpha,
                                                spin=self.clock_s * 3 + self.bx * 0.15)))
        for _, draw in sorted(pieces, key=lambda item: item[0]):
            draw()

    def draw_field(self, c, pieces=True):
        half = LH // 2
        for x in range(4, LW, 10):
            c.fill(NET, (x, half - 1, 6, 2))
        if self.story_opp:
            # who you're playing (top right) and you (bottom left)
            opp = OPPONENTS[self.story_opp]
            draw_portrait(c, self.story_opp, pygame.Rect(LW - 48, 3, 45, 46),
                          short_name(self.story_opp), opp["color"])
            hero = self.player_key()
            draw_portrait(c, hero, pygame.Rect(3, LH - 49, 45, 46),
                          HEROES[hero]["name"], HEROES[hero]["color"])
        flip = self.mode == 2
        draw_text(c, str(self.top.score), 4, self.top.color, LW - 22, half - 18, flip=flip)
        draw_text(c, str(self.bottom.score), 4, BLUE, LW - 22, half + 18)
        if self.state != "over":
            # pause button
            r = self.pause_rect
            pygame.draw.rect(c, DARK, r.move(1, 1))
            pygame.draw.rect(c, GREY, r)
            c.fill(DARK, (r.x + 5, r.y + 4, 3, 10))
            c.fill(DARK, (r.x + 10, r.y + 4, 3, 10))
        if pieces:
            self.top.draw(c)
            self.bottom.draw(c)
        if pieces and self.state in ("play", "paused", "serve"):
            alpha = 255
            if self.clock_s < self.fx["bottom"]["ghost"]:
                alpha = 25                      # your friend's ghost puck: you can hardly see it!
            elif self.clock_s < self.ghost_until:
                alpha = 190                     # your ghost puck: only the other side can't see it
            draw_puck(c, self.bx + BALL / 2, self.by + BALL / 2, self.puck, alpha=alpha)
        if self.state in ("serve", "play", "paused"):
            if self.is_human(self.bottom):
                self.draw_power_bar(c, pygame.Rect(LW - 9, LH - 112, 6, 100), self.charge["bottom"])
            if self.is_human(self.top):
                self.draw_power_bar(c, pygame.Rect(3, 12, 6, 100), self.charge["top"], flip=True)
        if self.clock_s < self.pow_until:
            draw_text(c, "POW!", 3, YELLOW, self.pow_at[0], clamp(self.pow_at[1] - 20, 20, LH - 20))
        self.draw_flash(c)
        if self.clock_s < getattr(self, "trick_until", 0.0) and self.state in ("play", "serve"):
            left = self.trick_until - self.clock_s
            grow = 3
            flip = self.trick_side == "top" and self.mode == 2
            y = LH // 2 + (40 if self.trick_side == "bottom" else -40)
            draw_text(c, "TRICK SHOT!", grow, party_color(left), LW // 2, y, flip=flip)
            if self.trick_side == "bottom" and self.mode == 1:
                draw_text(c, "+%d COINS" % TRICK_COINS, 1, YELLOW, LW // 2, y + 18)
        if self.clock_s < self.scare_show_until and self.state == "play":
            # the jump-scare cat!
            grow = min(1.0, (self.scare_show_until - self.clock_s) / 0.7 * 4)
            size = 2 + int(grow * 2)
            cat = pixel_art(CAT_SCARE, size)
            c.blit(cat, cat.get_rect(center=(int(self.top.cx), 70)))
            draw_text(c, "MEOW!", 3, WHITE, LW // 2, 112)
        meow = self.fx["bottom"]["meow"]
        if self.clock_s < meow and self.state == "play":
            # your friend's cat puck scares YOU
            grow = min(1.0, (meow - self.clock_s) / 0.7 * 4)
            cat = pixel_art(CAT_SCARE, 2 + int(grow * 2))
            c.blit(cat, cat.get_rect(center=(int(self.bottom.cx), LH - 70)))
            draw_text(c, "MEOW!", 3, WHITE, LW // 2, LH - 112)

    def draw_flash(self, c):
        if self.state != "play":
            return
        for side, y0, text_y in (("top", 0, 70), ("bottom", LH // 2, LH - 70)):
            left = self.fx[side]["flash"] - self.clock_s
            if left <= 0:
                continue
            fade = min(1.0, left / (FLASH_TIME * 0.6))
            glare = pygame.Surface((LW, LH // 2), pygame.SRCALPHA)
            glare.fill((255, 255, 240, int(235 * fade)))
            c.blit(glare, (0, y0))                   # only the flashbanged side goes white
            if left > FLASH_TIME * 0.4:
                draw_text(c, "BANG!", 4, (255, 150, 60), LW // 2, text_y)

    def draw_serve(self, c):
        left = SERVE_TIME - self.t
        num = int(left / 0.4) + 1
        if num <= 3:
            draw_text(c, str(num), 5, WHITE, LW // 2, LH // 2 - 26)
            if self.mode == 2:
                draw_text(c, str(num), 5, WHITE, LW // 2, LH // 2 + 26, flip=True)
        if self.first_serve:
            if self.mode == 1:
                draw_text(c, "YOU", 2, BLUE, LW // 2, BOTTOM_Y - 40)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, BOTTOM_Y - 26)
                if self.story_opp:
                    opp = OPPONENTS[self.story_opp]
                    draw_text(c, opp["name"], fit_size(opp["name"], LW - 60, (2, 1)), opp["color"],
                              LW // 2, TOP_Y + 30 + opp.get("r", 11) - 11)
                    draw_text(c, "FIRST TO %d WINS" % STORY_WIN, 1, WHITE, LW // 2, LH // 2 - 50)
                else:
                    draw_text(c, "COMPUTER", 2, PINK, LW // 2, TOP_Y + 30)
                if not self.story_opp and self.goal_target(self.bottom) == HARD_GOALS \
                        and self.level == "HARD":
                    draw_text(c, "SCORE %d TO WIN!" % HARD_GOALS, 2, YELLOW, LW // 2, LH // 2 - 56)
            elif self.mode == 3:
                draw_text(c, "YOU", 2, BLUE, LW // 2, BOTTOM_Y - 40)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, BOTTOM_Y - 26)
                draw_text(c, "YOUR FRIEND", 2, PINK, LW // 2, TOP_Y + 30)
                draw_text(c, "ONLINE!", 1, (60, 200, 200), LW // 2, LH // 2 - 50)
            else:
                draw_text(c, "PLAYER 1", 2, BLUE, LW // 2, BOTTOM_Y - 40)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, BOTTOM_Y - 26)
                draw_text(c, "PLAYER 2", 2, PINK, LW // 2, TOP_Y + 40, flip=True)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, TOP_Y + 26, flip=True)

    def draw_over(self, c):
        if self.you_lost():
            gloom = pygame.Surface((LW, LH), pygame.SRCALPHA)
            gloom.fill((30, 30, 50, 120))                  # everything goes grey and gloomy
            c.blit(gloom, (0, 0))
            shake = int(math.sin(self.t * 45) * 3) if self.t < 1.5 else 0
            draw_text(c, "NOOOO!", 4, (190, 190, 215), LW // 2 + shake, 104)
        else:
            bounce = int(abs(math.sin(self.t * 5)) * 4)
            word = "AMAZING!" if self.mode != 2 else "WHAT A GAME!"
            draw_text(c, word, 3 if len(word) < 10 else 2, party_color(self.t), LW // 2, 108 - bounce)
        if self.rush:
            beat, total = self.rush["beat"], len(self.rush["list"])
            if self.winner == "bottom" and beat >= total:
                draw_text(c, "BOSS RUSH", 3, party_color(self.t), LW // 2, LH - 92)
                draw_text(c, "COMPLETE!", 3, GREEN, LW // 2, LH - 70)
                draw_text(c, "+%d COINS!" % self.rush["coins"], 2, YELLOW, LW // 2, LH - 48)
            elif self.winner == "bottom":
                draw_text(c, "BOSS %d OF %d BEATEN!" % (beat, total), 2, GREEN, LW // 2, LH - 84)
                draw_text(c, "+%d COINS" % RUSH_WIN, 2, YELLOW, LW // 2, LH - 62)
            else:
                draw_text(c, "RUSH OVER!", 3, ORANGE, LW // 2, LH - 92)
                draw_text(c, "YOU BEAT %d BOSS%s" % (beat, "" if beat == 1 else "ES"), 2, WHITE,
                          LW // 2, LH - 70)
                draw_text(c, "+%d COINS" % self.rush["coins"], 2, YELLOW, LW // 2, LH - 48)
            if self.t >= 0.5:
                more = self.winner == "bottom" and beat < total
                self.story_next.label = "NEXT BOSS" if more else "DONE"
                self.story_next.draw(c)
                if more:
                    self.story_quit.label = "STOP"
                    self.story_quit.draw(c)
            return
        if self.story_opp:
            self.story_next.label = "NEXT"
            self.story_quit.label = "STORY"
            opp = OPPONENTS[self.story_opp]
            if self.winner == "bottom":
                draw_text(c, "YOU BEAT", 3, party_color(self.t), LW // 2, LH - 84)
                draw_text(c, opp["name"] + "!", fit_size(opp["name"] + "!", LW - 8), GREEN,
                          LW // 2, LH - 62)
            else:
                wins = opp["name"] + " WINS"
                draw_text(c, wins, fit_size(wins, LW - 8), ORANGE, LW // 2, LH - 84)
                draw_text(c, "YOU CAN DO IT - TRY AGAIN!", 1, WHITE, LW // 2, LH - 62)
                if self.taunt:
                    self.draw_taunt(c)
            if self.t >= 0.5:
                if self.winner == "bottom":
                    self.story_next.draw(c)
                else:
                    self.story_retry.draw(c)
                    self.story_quit.draw(c)
            return
        if self.mode == 1:
            if self.winner == "bottom":
                draw_text(c, "YOU WIN!", 4, party_color(self.t + 0.3), LW // 2, LH - 70)
            else:
                draw_text(c, "SO CLOSE!", 3, ORANGE, LW // 2, LH - 76)
                draw_text(c, "THE COMPUTER WINS THIS TIME", 1, WHITE, LW // 2, LH - 58)
            draw_text(c, self.level + " LEVEL", 1, GREY, LW // 2, LH - 44)
            if self.reward:
                draw_coin(c, 46, 60, 2)
                draw_text(c, "+%d COINS!" % self.reward, 2, YELLOW, LW // 2 + 10, 60)
                draw_text(c, "YOU HAVE %d" % self.coins, 1, WHITE, LW // 2, 80)
                if self.coins >= CHEST_COST and int(self.t * 3) % 2 == 0:
                    draw_text(c, "OPEN A CHEST IN THE MENU!", 1, ORANGE, LW // 2, 94)
        elif self.mode == 3:
            if self.winner == "bottom":
                draw_text(c, "YOU WIN!", 4, party_color(self.t + 0.3), LW // 2, LH - 70)
            else:
                draw_text(c, "SO CLOSE!", 3, ORANGE, LW // 2, LH - 76)
                draw_text(c, "YOUR FRIEND WINS", 1, WHITE, LW // 2, LH - 58)
            if self.again_asked:
                draw_text(c, "WAITING FOR YOUR FRIEND...", 1, YELLOW, LW // 2, 70)
            elif self.friend_again and int(self.t * 2) % 2 == 0:
                draw_text(c, "YOUR FRIEND WANTS", 2, YELLOW, LW // 2, 62)
                draw_text(c, "TO PLAY AGAIN!", 2, YELLOW, LW // 2, 80)
        else:
            top_won = self.winner == "top"
            draw_text(c, "YOU WIN!" if top_won else "GOOD GAME!", 3,
                      GREEN if top_won else ORANGE, LW // 2, 70, flip=True)
            draw_text(c, "GOOD GAME!" if top_won else "YOU WIN!", 3,
                      ORANGE if top_won else GREEN, LW // 2, LH - 70)
        if self.t >= 0.5:
            for b in self.over_buttons:
                b.draw(c)

    def draw_taunt(self, c):
        """Octo teases you after you lose to him 5 times in a row."""
        bubble = pygame.Rect(6, 54, LW - 12, 56)
        pygame.draw.rect(c, DARK, bubble.move(2, 2))
        pygame.draw.rect(c, WHITE, bubble)
        pygame.draw.rect(c, (120, 70, 170), bubble, 2)
        # little tail pointing up to him in the corner
        for k in range(6):
            c.fill(WHITE, (bubble.right - 30 + k, bubble.y - 6 + k, 12 - 2 * k, 1))
        draw_portrait(c, "octo", pygame.Rect(bubble.x + 5, bubble.y + 5, 45, 46),
                      OPPONENTS["octo"]["name"], (120, 70, 170))
        shake = int(math.sin(self.t * 20) * 1)
        draw_text(c, "HA HA HA!", 2, (120, 70, 170), bubble.x + 108 + shake, bubble.y + 17)
        draw_text(c, "YOU'RE TRASH!", 2, (220, 50, 60), bubble.x + 108, bubble.y + 37)

    def draw_power_bar(self, c, r, power, flip=False):
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, (40, 35, 70), r)
        h = int((r.h - 2) * power)
        if h:
            # fills from the bottom (or the top for the flipped player); yellow then red
            col = (255, int(220 - 160 * power), int(80 - 60 * power))
            if flip:
                pygame.draw.rect(c, col, (r.x + 1, r.y + 1, r.w - 2, h))
            else:
                pygame.draw.rect(c, col, (r.x + 1, r.bottom - 1 - h, r.w - 2, h))
        pygame.draw.rect(c, WHITE if power >= 1 else GREY, r, 1)
        label = text_surface("POWER", 1, GREY)
        label = pygame.transform.rotate(label, 90 if not flip else -90)
        c.blit(label, (r.x - label.get_width() - 1, r.centery - label.get_height() // 2))

    def draw_paused(self, c):
        shade = pygame.Surface((LW, LH), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        c.blit(shade, (0, 0))
        draw_text(c, "PAUSED", 3, WHITE, LW // 2, LH // 2 - 70)
        for b in self.pause_buttons:
            b.draw(c)

    def draw_menu(self, c):
        self.demo_bottom.skin = self.skin
        # demo puck
        if VIEW["3d"]:
            draw_tilted_puck(c, self.bx + BALL / 2, self.by + BALL / 2, self.puck, self.clock_s * 3)
        else:
            draw_puck(c, self.bx + BALL / 2, self.by + BALL / 2, self.puck)
        # decorative paddles
        self.demo_top.draw(c)
        self.demo_bottom.draw(c)
        self.draw_coins_bar(c, 12)
        self.draw_music_button(c)
        # the help button: see the tutorial again
        r = self.help_rect
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, GREEN, r)
        draw_text(c, "HOW", 1, DARK, r.centerx + 1, r.centery)
        # the achievements button: a little trophy
        r = self.trophy_rect
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, (120, 80, 170), r)
        draw_trophy(c, r.centerx, r.centery + 1, 1)
        # the tiny secret button in the top left corner
        r = self.secret_rect
        pygame.draw.rect(c, (60, 60, 110), r)
        draw_text(c, "?", 1, (140, 140, 190), r.centerx + 1, r.centery)
        for i in range(14):                          # twinkly stars behind the title
            sx = (i * 47 + 13) % (LW - 8) + 4
            sy = 30 + (i * 29) % 110
            if int(self.t * 2 + i) % 4:
                c.fill((90, 90, 150) if i % 3 else (255, 220, 90), (sx, sy, 1 + i % 2, 1 + i % 2))
        bob = int(math.sin(self.t * 3) * 3)
        festive = holiday_season()
        draw_text(c, "PADDLE", 5, (120, 60, 20), LW // 2 + 2, 68 + bob)     # a chunky shadow
        draw_text(c, "PALS", 5, (110, 30, 70), LW // 2 + 2, 100 + bob)
        draw_text(c, "PADDLE", 5, YELLOW, LW // 2, 66 + bob)
        draw_text(c, "PALS", 5, PINK, LW // 2, 98 + bob)
        if festive:                                       # a holiday hat on the P
            hx, hy = 40, 50 + bob
            pygame.draw.polygon(c, (210, 40, 60), [(hx - 9, hy + 6), (hx + 9, hy + 6), (hx + 12, hy - 8)])
            c.fill(WHITE, (hx - 10, hy + 4, 20, 4))
            pygame.draw.circle(c, WHITE, (hx + 12, hy - 8), 3)
        shine = int(self.t * 60) % 260 - 40               # a shine sweeps across the title
        for k in range(4):
            c.fill(WHITE, (shine + k, 52 + bob, 1, 2))
        if new_year():
            self.draw_fireworks(c, 24, 140)
            hi = "HAPPY NEW YEAR %d!" % new_year()
            draw_text(c, hi, fit_size(hi, LW - 10, (1,)), party_color(self.t), LW // 2, 128)
        elif self.username:
            hi = "HI, %s!" % self.username
            draw_text(c, hi, fit_size(hi, LW - 10, (1,)), party_color(self.t), LW // 2, 128)
        else:
            draw_text(c, "FIRST TO 5 WINS!", 1, WHITE, LW // 2, 128)
        if self.back_pay and self.clock_s < 15:
            # coins for chapters you finished before chapters paid prizes
            box = pygame.Rect(8, 112, LW - 16, 30)
            c.fill(DARK, box)
            pygame.draw.rect(c, YELLOW, box, 2)
            draw_coin(c, box.x + 12, box.centery, 1)
            draw_text(c, "+%d COINS!" % self.back_pay, 2, YELLOW, LW // 2 + 6, box.y + 10)
            draw_text(c, "FOR CHAPTERS YOU BEAT", 1, WHITE, LW // 2 + 6, box.y + 22)
        for b in self.menu_buttons:
            b.draw(c)
        draw_text(c, "2 PLAYERS: ONE AT EACH END", 1, GREY, LW // 2, 224)
        for b in (self.story_button, self.online_button, self.friends_button,
                  self.chest_menu_button, self.pucks_menu_button, self.skins_menu_button):
            b.draw(c)
        for b, icon in ((self.menu_buttons[0], "one"), (self.menu_buttons[1], "two")):
            r = b.rect                                    # little paddles on the big buttons
            draw_mallet(c, r.x + 12, r.centery + 1, YELLOW if icon == "one" else WHITE, 6)
            if icon == "two":
                draw_mallet(c, r.right - 12, r.centery + 1, YELLOW, 6)
        if self.music_vol > 0:                        # which song is playing
            name = MENU_SONG_NAMES[MENU_SONGS.index(menu_song_now())]
            tag = text_surface("MUSIC: " + name, 1, (110, 110, 160))
            c.blit(tag, (LW - tag.get_width() - 4, LH - 9))
        if self.invite_from is None and self.friends_online:
            r = self.friends_button.rect                  # a friend is online!
            pygame.draw.circle(c, GREEN, (r.right - 2, r.top + 1), 4)
        if self.version:
            c.blit(text_surface(self.version, 1, (90, 90, 130)), (3, LH - 8))
        if self.coins >= CHEST_COST and int(self.t * 3) % 2 == 0:
            r = self.chest_menu_button.rect
            pygame.draw.circle(c, YELLOW, (r.right - 2, r.top + 1), 6)
            draw_text(c, "!", 1, DARK, r.right - 2, r.top + 1)

    def draw_skins(self, c):
        draw_text(c, "PADDLE SKINS", 2, (255, 150, 60), LW // 2, 12)
        self.draw_coins_bar(c, 28)
        for i, key in enumerate(SKIN_ORDER):
            r = self.skin_rect(i)
            name, price = SKINS[key]
            owned = key in self.skins
            pygame.draw.rect(c, (24, 20, 58), r)
            border = YELLOW if key == self.skin else (WHITE if key == self.skin_sel else (60, 60, 110))
            pygame.draw.rect(c, border, r, 2 if border != (60, 60, 110) else 1)
            draw_skin(c, r.centerx, r.y + 22, key, BLUE, 14)
            draw_text(c, name, 1, WHITE, r.centerx, r.y + 46)
            if key == self.skin:
                draw_text(c, "USING", 1, YELLOW, r.centerx, r.y + 58)
            elif owned:
                draw_text(c, "TAP", 1, GREY, r.centerx, r.y + 58)
            else:
                draw_coin(c, r.x + 8, r.y + 58, 1)
                draw_text(c, str(price), 1, YELLOW if self.coins >= price else (150, 150, 150),
                          r.centerx + 4, r.y + 58)
        if self.skin_sel:
            price = SKINS[self.skin_sel][1]
            if self.coins >= price:
                self.skin_buy.label = "BUY %s" % SKINS[self.skin_sel][0]
                self.skin_buy.color = GREEN
            else:
                self.skin_buy.label = "NEED %d MORE" % (price - self.coins)
                self.skin_buy.color = GREY
            self.skin_buy.draw(c)
        else:
            draw_text(c, "TAP A SKIN TO USE OR BUY IT", 1, GREY, LW // 2, 270)
        self.skins_back.draw(c)

    def draw_daily(self, c):
        ready = self.daily_ready()
        day = self.daily_next_streak() if ready else self.daily_streak
        draw_text(c, "DAILY GIFT!", 3, YELLOW, LW // 2, 22)
        draw_text(c, "DAY %d IN A ROW" % day, 2, WHITE, LW // 2, 44)
        for i, prize in enumerate(DAILY):
            r = pygame.Rect(0, 0, 38, 44)
            if i < 4:
                r.topleft = (8 + i * 42, 62)
            else:
                r.topleft = (29 + (i - 4) * 42, 112)
            n = i + 1
            got = n < day or (n == day and not ready) or (day > len(DAILY) and n == len(DAILY) and not ready)
            now = (n == min(day, len(DAILY))) and ready
            color = (60, 60, 110)
            if got:
                color = (40, 120, 70)
            elif now:
                color = ORANGE
            bob = int(math.sin(self.t * 6) * 2) if now else 0
            r.move_ip(0, bob)
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, color, r)
            pygame.draw.rect(c, YELLOW if now else WHITE, r, 1)
            draw_text(c, "DAY %d" % n, 1, WHITE, r.centerx, r.y + 7)
            draw_coin(c, r.centerx, r.y + 20, 1)
            amount = "%dK" % (prize // 1000) if prize >= 1000 and prize % 1000 == 0 else str(prize)
            draw_text(c, amount, 1, YELLOW if not got else WHITE, r.centerx, r.y + 35)
            if got:                                     # a check mark for days you got
                pygame.draw.lines(c, WHITE, False, [(r.x + 4, r.bottom - 10), (r.x + 7, r.bottom - 6),
                                                    (r.x + 13, r.bottom - 15)], 2)
        if ready:
            prize = DAILY[min(day, len(DAILY)) - 1]
            draw_chest(c, LW // 2, 190, 3, shake=int(math.sin(self.t * 10) * 2))
            draw_text(c, "+%d COINS!" % prize, 2, YELLOW, LW // 2, 238)
            self.daily_claim.label = "CLAIM!"
        else:
            draw_chest(c, LW // 2, 190, 3, opened=True)
            draw_text(c, "COME BACK TOMORROW!", 1, YELLOW, LW // 2, 236)
            self.daily_claim.label = "OK"
        self.daily_claim.draw(c)
        draw_text(c, "MISS A DAY AND YOU", 1, GREY, LW // 2, 290)
        draw_text(c, "START AGAIN AT DAY 1", 1, GREY, LW // 2, 300)

    def draw_vote_half(self, side):
        """One player's half of the vote screen, drawn the right way up for them."""
        half = pygame.Surface((LW, LH // 2))
        half.fill((22, 18, 52) if side == "bottom" else (40, 18, 46))
        pick = self.votes[side]
        if pick:
            draw_text(half, "YOU PICKED " + MAP_NAMES[pick] + "!", 1, YELLOW, LW // 2, 11)
        else:
            draw_text(half, "PICK A MAP!", 2, WHITE, LW // 2, 11)
        for key, r in self.vote_rects():
            half.blit(map_thumb(key), r)
            if pick == key:
                pygame.draw.rect(half, YELLOW, r.inflate(4, 4), 2)
            else:
                pygame.draw.rect(half, (90, 90, 140), r, 1)
            label = text_surface(MAP_NAMES[key], 1, WHITE)
            lr = label.get_rect(midbottom=(r.centerx, r.bottom - 2))
            half.fill(DARK, lr.inflate(2, 2))
            half.blit(label, lr)
        return half

    def draw_vote(self, c):
        half = LH // 2
        c.blit(self.draw_vote_half("bottom"), (0, half))
        if self.mode == 2:
            c.blit(pygame.transform.rotate(self.draw_vote_half("top"), 180), (0, 0))
        else:
            c.fill((40, 18, 46), (0, 0, LW, half))
            draw_text(c, "YOUR FRIEND", 2, PINK, LW // 2, 18)
            if self.votes["top"] or self.vote_win:
                draw_text(c, "PICKED A MAP!", 2, GREEN, LW // 2, 38)
                if not self.votes["bottom"] and int(self.t * 2) % 2 == 0:
                    draw_text(c, "THEY'RE WAITING FOR YOU!", 1, YELLOW, LW // 2, 56)
                    draw_text(c, "PICK A MAP BELOW", 1, YELLOW, LW // 2, 66)
            else:
                dots = "." * (1 + int(self.t * 2) % 3)
                draw_text(c, "IS PICKING" + dots, 1, WHITE, LW // 2, 38)
                if self.votes["bottom"] and int(self.t * 2) % 2 == 0:
                    draw_text(c, "WAITING FOR YOUR FRIEND", 1, YELLOW, LW // 2, 58)
            # puck powers: on only if you BOTH pick ON
            draw_text(c, "PUCK POWERS?", 1, WHITE, LW // 2, 92)
            r = self.powers_rect
            on = self.my_powers
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, GREEN if on else GREY, r)
            pygame.draw.rect(c, WHITE, r, 1)
            draw_text(c, "ON" if on else "OFF", 2, DARK if on else WHITE, r.centerx, r.centery)
            draw_text(c, "BOTH PICK ON TO USE THEM", 1, GREY, LW // 2, 136)
        c.fill(NET, (0, half - 1, LW, 2))
        r = self.vote_close                              # an X to go back
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, GREY, r)
        pygame.draw.line(c, DARK, (r.x + 5, r.y + 5), (r.right - 6, r.bottom - 6), 2)
        pygame.draw.line(c, DARK, (r.right - 6, r.y + 5), (r.x + 5, r.bottom - 6), 2)

    def draw_vote_result(self, c):
        c.blit(background(self.vote_win), (0, 0))
        name = MAP_NAMES[self.vote_win]
        for flip in ((False, True) if self.mode == 2 else (False,)):
            y = LH // 2 + 50 if not flip else LH // 2 - 50
            box = pygame.Rect(0, 0, LW - 20, 50)
            box.center = (LW // 2, y)
            c.fill(DARK, box)
            pygame.draw.rect(c, YELLOW, box, 2)
            top_line = "COIN FLIP!" if self.vote_flip else "YOU BOTH PICKED"
            draw_text(c, top_line, 1, WHITE, LW // 2, y - 10 if not flip else y + 10, flip=flip)
            draw_text(c, name + "!", 3, YELLOW, LW // 2, y + 8 if not flip else y - 8, flip=flip)
        if self.mode == 3:
            box = pygame.Rect(0, 0, 120, 20)
            box.center = (LW // 2, LH // 2 + 90)
            c.fill(DARK, box)
            draw_text(c, "POWERS ON!" if self.powers_on else "NO POWERS", 1,
                      GREEN if self.powers_on else GREY, LW // 2, box.centery)

    def draw_online_code(self, c):
        draw_text(c, "ONLINE", 3, (60, 200, 200), LW // 2, 14)
        draw_text(c, "BOTH OF YOU TYPE THE SAME CODE", 1, WHITE, LW // 2, 29)
        box = pygame.Rect(8, 36, LW - 16, 24)
        pygame.draw.rect(c, (24, 20, 58), box)
        pygame.draw.rect(c, (60, 200, 200), box, 1)
        draw_text(c, self.online_text, 2, WHITE, LW // 2, box.centery)
        if int(self.t * 2) % 2 == 0:
            end = LW // 2 + max(0, len(self.online_text) * 8 - 2) // 2 + 3
            c.fill(YELLOW, (end, box.centery + 5, 6, 2))
        text, color = self.online_msg
        draw_text(c, text, 1, color, LW // 2, 71)
        for key, r in self.code_keys:
            if key == "SPACE":
                continue
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, (40, 80, 100), r)
            pygame.draw.rect(c, WHITE, r, 1)
            draw_text(c, key, 2 if len(key) == 1 else 1, WHITE, r.centerx, r.centery)
        self.code_ok.label = "PLAY!"
        self.code_ok.draw(c)
        self.code_ok.label = "OK"
        self.code_back.draw(c)

    def draw_online_wait(self, c):
        draw_text(c, "ONLINE", 3, (60, 200, 200), LW // 2, 24)
        if self.online_friend:
            draw_text(c, "PLAYING WITH", 1, GREY, LW // 2, 60)
            draw_text(c, self.online_friend, fit_size(self.online_friend, LW - 10), YELLOW, LW // 2, 80)
        else:
            draw_text(c, "YOUR CODE:", 1, GREY, LW // 2, 60)
            draw_text(c, self.online_text, fit_size(self.online_text, LW - 10), YELLOW, LW // 2, 80)
        dots = "." * (1 + int(self.t * 2) % 3)
        joining = self.net and self.net.status() == "joining"
        draw_text(c, ("CONNECTING" if joining else "WAITING FOR YOUR FRIEND") + dots, 1, WHITE,
                  LW // 2, 120)
        # two paddles bouncing a puck while you wait
        k = math.sin(self.t * 3)
        draw_mallet(c, LW // 2, 150, PINK)
        draw_mallet(c, LW // 2, 230, BLUE)
        draw_puck(c, LW // 2 + int(math.sin(self.t * 5) * 20), 190 + int(k * 26), self.puck)
        tip = ("YOUR FRIEND GETS AN INVITE. THEY TAP PLAY!" if self.online_friend else
               "YOUR FRIEND OPENS PADDLE PALS, TAPS ONLINE AND TYPES THE SAME CODE.")
        for n, line in enumerate(wrap_text(tip, (LW - 16) // 6)):
            draw_text(c, line, 1, GREY, LW // 2, 250 + n * 9)
        self.online_cancel.draw(c)

    def draw_tutorial(self, c):
        title, words, pic = TUTORIAL[self.tut_page]
        t = self.t
        draw_text(c, "HOW TO PLAY", 1, GREY, LW // 2, 10)
        draw_text(c, title, fit_size(title, LW - 10), YELLOW, LW // 2, 28)
        box = pygame.Rect(20, 44, LW - 40, 140)               # the picture
        pygame.draw.rect(c, (24, 20, 58), box)
        pygame.draw.rect(c, (70, 70, 120), box, 1)
        c.set_clip(box.inflate(-2, -2))
        cx = box.centerx
        if pic in ("table", "move", "score", "power"):
            c.fill(NET, (box.x + 4, box.centery, box.w - 8, 1))            # the middle line
            c.fill(YELLOW, (cx - 22, box.y + 2, 44, 3))                       # the goal at the top
            c.fill(YELLOW, (cx - 22, box.bottom - 5, 44, 3))
        if pic == "table":
            draw_mallet(c, cx, box.y + 30, PINK)
            draw_mallet(c, cx + int(math.sin(t * 2) * 30), box.bottom - 28, BLUE)
            draw_puck(c, cx + int(math.sin(t * 3) * 40), box.centery + int(math.cos(t * 2) * 30),
                      self.puck, scale=2)
            draw_text(c, "YOU", 1, BLUE, cx, box.bottom - 10)
        elif pic == "move":
            px = cx + int(math.sin(t * 2) * 40)
            py = box.bottom - 34 + int(math.sin(t * 3) * 12)
            draw_mallet(c, px, py, BLUE)
            # a finger pressing on the paddle
            c.fill((250, 200, 160), (px + 6, py + 4, 6, 18))
            pygame.draw.circle(c, (250, 200, 160), (px + 9, py + 4), 3)
            c.fill((255, 235, 225), (px + 7, py + 2, 4, 2))
        elif pic == "score":
            k = (t * 0.7) % 1.0
            py = box.bottom - 40 - k * (box.h - 46)
            draw_mallet(c, cx, box.bottom - 26, BLUE)
            draw_puck(c, cx, py, self.puck, scale=2)
            if k > 0.85:
                draw_text(c, "GOAL!", 3, YELLOW, cx, box.centery)
        elif pic == "power":
            k = (t * 0.6) % 1.0
            back = min(1.0, k * 1.6)
            swing = k > 0.62
            py = box.bottom - 40 + (back * 26 if not swing else 0)
            draw_mallet(c, cx, py, BLUE)
            draw_puck(c, cx, box.bottom - 56 - (k - 0.62) * 200 if swing else box.bottom - 56,
                      self.puck, scale=2)
            bar = pygame.Rect(box.right - 14, box.y + 30, 6, 90)
            pygame.draw.rect(c, DARK, bar)
            fill = int(bar.h * (back if not swing else 0))
            c.fill(ORANGE, (bar.x, bar.bottom - fill, bar.w, fill))
            pygame.draw.rect(c, WHITE, bar, 1)
            if swing and k < 0.8:
                draw_text(c, "POW!", 3, YELLOW, cx, box.centery - 10)
        elif pic == "chest":
            draw_chest(c, cx, box.centery + 10, 3, shake=int(math.sin(t * 8) * 2))
            for n in range(5):
                a = t * 2 + n * 1.25
                draw_coin(c, cx + int(math.cos(a) * 50), box.centery + int(math.sin(a) * 40), 1)
        elif pic == "story":
            draw_hero(c, "emily", cx - 30, box.centery + 4 + int(math.sin(t * 4) * 2), scale=2)
            draw_hero(c, "rod", cx + 30, box.centery + 4 - int(math.sin(t * 4) * 2), scale=2)
        c.set_clip(None)
        for n, line in enumerate(wrap_text(words, (LW - 24) // 8)):
            draw_text(c, line, 2, WHITE, LW // 2, 200 + n * 14)
        for n in range(len(TUTORIAL)):                         # little page dots
            col = YELLOW if n == self.tut_page else (70, 70, 120)
            c.fill(col, (LW // 2 - len(TUTORIAL) * 5 + n * 10, 256, 6, 6))
        self.tut_next.label = "PLAY!" if self.tut_page == len(TUTORIAL) - 1 else "NEXT"
        self.tut_next.draw(c)
        self.tut_skip.draw(c)

    def draw_code(self, c):
        draw_text(c, "SECRET CODE", 3, PINK, LW // 2, 18)
        box = pygame.Rect(8, 36, LW - 16, 24)
        pygame.draw.rect(c, (24, 20, 58), box)
        pygame.draw.rect(c, YELLOW, box, 1)
        draw_text(c, self.code_text, 2, WHITE, LW // 2, box.centery)
        if int(self.t * 2) % 2 == 0:                  # blinking cursor
            end = LW // 2 + max(0, len(self.code_text) * 8 - 2) // 2 + 3
            c.fill(YELLOW, (end, box.centery + 5, 6, 2))
        text, color = self.code_msg
        draw_text(c, text, 1, color, LW // 2, 71)
        for key, r in self.code_keys:
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, (60, 60, 120), r)
            pygame.draw.rect(c, WHITE, r, 1)
            draw_text(c, key, 2 if len(key) == 1 else 1, WHITE, r.centerx, r.centery)
        self.code_ok.draw(c)
        self.code_back.draw(c)
        if "pals" in self.owned:
            draw_puck(c, LW - 18, 248, "pals", scale=2)

    def draw_music_button(self, c):
        r = self.music_rect
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, GREY if self.music_vol > 0 else (90, 90, 120), r)
        # a little music note
        c.fill(DARK, (r.x + 5, r.y + 10, 4, 3))
        c.fill(DARK, (r.x + 8, r.y + 3, 1, 8))
        c.fill(DARK, (r.x + 8, r.y + 3, 5, 2))
        c.fill(DARK, (r.x + 12, r.y + 3, 1, 7))
        c.fill(DARK, (r.x + 10, r.y + 9, 3, 2))
        if self.music_vol <= 0:
            pygame.draw.line(c, (230, 50, 50), (r.x + 2, r.bottom - 3), (r.right - 3, r.y + 2), 2)

    def draw_slider(self, c, name, label, value, color):
        r = self.sliders[name]
        draw_text(c, label, 2, WHITE, LW // 2, r.y - 18)
        # the bar: filled part shows how loud
        pygame.draw.rect(c, DARK, r.move(1, 1))
        pygame.draw.rect(c, (50, 50, 90), r)
        filled = int(r.w * value)
        if filled:
            pygame.draw.rect(c, color, (r.x, r.y, filled, r.h))
        pygame.draw.rect(c, WHITE, r, 1)
        # the knob you drag
        kx = r.x + filled
        knob = pygame.Rect(0, 0, 12, 20)
        knob.center = (kx, r.centery)
        pygame.draw.rect(c, DARK, knob.move(1, 2))
        pygame.draw.rect(c, WHITE, knob)
        pygame.draw.rect(c, color, knob.inflate(-4, -4))
        text = "OFF" if value <= 0 else "%d%%" % round(value * 100)
        draw_text(c, text, 2, color if value > 0 else GREY, LW // 2, r.bottom + 20)

    def draw_story_slots(self, c):
        draw_text(c, "STORY", 4, GREEN, LW // 2, 24)
        for i, r in enumerate(self.slot_rects):
            slot = self.story[i]
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, (24, 20, 58), r)
            pygame.draw.rect(c, GREEN if slot else (70, 70, 120), r, 1)
            c.blit(text_surface("SAVE %d" % (i + 1), 1, GREY), (r.x + 5, r.y + 5))
            if slot is None:
                draw_text(c, "+ NEW GAME", 2, WHITE, r.centerx, r.centery + 3)
            else:
                hero = HEROES[slot["hero"]]
                draw_hero(c, slot["hero"], r.x + 26, r.centery + 3, scale=1)
                c.blit(text_surface(hero["name"], 2, hero["color"]), (r.x + 48, r.y + 18))
                c.blit(text_surface("CHAPTER %d" % slot["chapter"], 1, WHITE), (r.x + 48, r.y + 34))
                c.blit(text_surface(self.progress_text(slot), 1, GREY), (r.x + 48, r.y + 44))
                d = self.delete_rect(i)
                pygame.draw.rect(c, (200, 50, 60), d)
                pygame.draw.rect(c, WHITE, d, 1)
                draw_text(c, "X", 1, WHITE, d.centerx, d.centery)
        self.story_back.draw(c)
        self.rush_button.draw(c)
        if self.confirm_delete is not None:
            shade = pygame.Surface((LW, LH), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            c.blit(shade, (0, 0))
            panel = pygame.Rect(14, 120, LW - 28, 88)
            pygame.draw.rect(c, (40, 30, 70), panel)
            pygame.draw.rect(c, WHITE, panel, 1)
            draw_text(c, "DELETE SAVE %d?" % (self.confirm_delete + 1), 2, WHITE, LW // 2, 140)
            draw_text(c, "IT CAN'T COME BACK!", 1, ORANGE, LW // 2, 158)
            self.yes_button.draw(c)
            self.no_button.draw(c)

    def draw_story_pick(self, c):
        draw_text(c, "WHO DO YOU", 3, YELLOW, LW // 2, 24)
        draw_text(c, "WANT TO BE?", 3, YELLOW, LW // 2, 46)
        for i, (hero, b) in enumerate(self.pick_buttons.items()):
            bob = int(math.sin(self.t * 4 + i * 1.6) * 3)
            pygame.draw.circle(c, (30, 30, 70), (b.rect.centerx, 140), 40)
            draw_hero(c, hero, b.rect.centerx, 136 + bob, scale=2)
            b.draw(c)
        draw_text(c, "SAVE %d" % (self.story_slot + 1), 1, GREY, LW // 2, 256)
        self.story_back.draw(c)

    def progress_text(self, slot):
        stage = slot.get("stage", 0)
        steps = self.steps(slot)
        if stage >= len(steps):
            return "COMPLETE!"
        beaten = sum(1 for kind, k in steps[:stage] if kind == "match")
        if stage == 0:
            return "NEW STORY" if slot["chapter"] == 1 else "CHAPTER START"
        return "BEAT %d OF %d" % (beaten, len(self.matches(slot)))

    def draw_story_home(self, c):
        slot = self.story[self.story_slot]
        if slot is None:
            self.set_state("story_slots")
            return
        hero = HEROES[self.player_key(slot)]
        stage = slot.get("stage", 0)
        chapter = slot.get("chapter", 1)
        steps = self.steps(slot)
        complete = stage >= len(steps)
        draw_text(c, "STORY - SAVE %d" % (self.story_slot + 1), 1, GREY, LW // 2, 8)
        bob = int(math.sin(self.t * 3) * 2)
        draw_hero(c, self.player_key(slot), 40, 58 + bob, scale=2)
        c.blit(text_surface("CHAPTER %d" % chapter, 2, YELLOW), (72, 22))
        c.blit(text_surface(CHAPTER_TITLES[chapter], 1, WHITE), (72, 36))
        c.blit(text_surface(hero["name"], 2, hero["color"]), (72, 52))
        if slot.get("done"):
            c.blit(text_surface("TROPHY WON!", 1, YELLOW), (72, 61))
            draw_trophy(c, 160, 64, 1)
        if slot.get("done2"):
            c.blit(text_surface("WORLD CHAMPIONSHIP!", 1, (200, 120, 255)), (72, 68))
        if slot.get("done3"):
            c.blit(text_surface("STADIUM CHAMP!", 1, (150, 210, 255)), (72, 75))
        if slot.get("done4"):
            c.blit(text_surface("WORLD TOUR CHAMP!", 1, (90, 190, 90)), (72, 82))
        if slot.get("done5"):
            c.blit(text_surface("PADDLE PALS LEGEND!", 1, party_color(self.t)), (72, 89))
        badges = {6: "NEXT GENERATION!", 7: "CANDY CHAMP!", 8: "DINO CHAMP!",
                  9: "GOLDEN PADDLE!", 10: "CUP WINNER!", 11: "A TRUE LEGEND!",
                  12: "THE BEST EVER!"}
        best = max([ch for ch in badges if slot.get("done%d" % ch)] or [0])
        if best:
            c.blit(text_surface(badges[best], 1, (255, 150, 190)), (72, 96))
        # the tournament ladder
        who = self.matches(slot)
        row_h = 18 if len(who) <= 5 else 16
        panel = pygame.Rect(16, 102, LW - 32, 8 + row_h * len(who))
        pygame.draw.rect(c, (24, 20, 58), panel)
        pygame.draw.rect(c, (70, 70, 120), panel, 1)
        for n, key in enumerate(who):
            opp = OPPONENTS[key]
            step_index = steps.index(("match", key))
            beaten = stage > step_index
            y = panel.y + 6 + n * row_h
            full = opp["name"]
            fits = len(full) * 8 - 2 <= 96
            name = full if fits else short_name(key)
            if key == "octo":
                name = "OCTO" if slot.get("done") or stage > step_index else "?????"
            col = opp["color"] if beaten or stage == step_index else (90, 90, 130)
            c.blit(text_surface("%d" % (n + 1), 1, GREY), (panel.x + 6, y + 2))
            if not fits and key != "octo" and not full.startswith(name):
                c.blit(text_surface(full, 1, col), (panel.x + 16, y + 3))   # small letters
                extra = ""
            else:
                big = text_surface(name, 2, col)
                c.blit(big, (panel.x + 16, y))
                extra = full[len(name):].strip() if key != "octo" and full.startswith(name) else ""
            if extra:                                   # e.g. "THE GIGACHAD"
                c.blit(text_surface(extra, 1, col), (panel.x + 20 + big.get_width(), y + 3))
            if beaten:
                # a green tick
                for k in range(3):
                    c.fill(GREEN, (panel.right - 22 + k, y + 5 + k, 2, 2))
                for k in range(5):
                    c.fill(GREEN, (panel.right - 19 + k, y + 7 - k, 2, 2))
            elif stage == step_index or (stage == step_index - 1 and n == 0):
                if int(self.t * 3) % 2 == 0:
                    c.blit(text_surface("NEXT", 1, YELLOW), (panel.right - 26, y + 3))
        if complete and chapter < LAST_CHAPTER:
            self.story_play.label = "PLAY CHAPTER %d" % (chapter + 1)
            if int(self.t * 3) % 2 == 0:
                draw_text(c, "CHAPTER %d UNLOCKED!" % (chapter + 1), 1, YELLOW, LW // 2, 206)
        elif complete:
            self.story_play.label = "PLAY AGAIN"
            draw_text(c, "THE END!" if slot.get("done%d" % LAST_CHAPTER) else "TO BE CONTINUED...",
                      1, YELLOW, LW // 2, 206)
        else:
            self.story_play.label = "START" if stage == 0 else "CONTINUE"
        self.story_play.draw(c)
        self.change_hero.draw(c)
        self.chapters_button.draw(c)
        self.story_back.draw(c)

    # ---------- cutscenes ----------
    # ---------- THE END ----------
    def web_get(self, key):
        if sys.platform != "emscripten":
            return None
        try:
            import platform as web
            value = web.window.localStorage.getItem(key)
            return None if value is None else str(value)
        except Exception:
            return None

    def set_view(self, three_d):
        VIEW["3d"] = bool(three_d)
        if sys.platform == "emscripten":
            try:
                import platform as web
                web.window.localStorage.setItem("paddle-pals-view", "3d" if three_d else "arcade")
            except Exception:
                pass
        self.save()

    # ---------- username ----------
    def open_username(self):
        self.name_pick = [None, None]
        self.name_sure = False
        self.set_state("username")

    def name_chip(self, row, i):
        y0 = 46 if row == 0 else 122
        return pygame.Rect(6 + (i % 3) * 57, y0 + (i // 3) * 17, 54, 15)

    def username_tap(self, x, y):
        if self.name_sure:
            if self.name_yes.hit(x, y):
                self.set_username(make_username(self.name_pick[0], self.name_pick[1], self.name_number))
            elif self.name_no.hit(x, y):
                self.name_sure = False
                self.sounds.play("click")
            return
        for row in (0, 1):
            for i in range(12):
                if self.name_chip(row, i).collidepoint(x, y):
                    self.name_pick[row] = i
                    self.sounds.play("beep")
                    return
        if self.name_dice.inflate(6, 6).collidepoint(x, y):
            self.name_number = random.randint(100, 999)
            self.sounds.play("beep")
        elif self.name_go.hit(x, y):
            if None in self.name_pick:
                self.sounds.play("wall")
            else:
                self.name_sure = True
                self.sounds.play("click")

    def set_username(self, name):
        if self.username or not split_username(name):
            return False                         # a username can never be changed
        self.username = name
        self.save()
        self.start_friends()
        self.sounds.play("chest")
        self.confetti()
        self.go_menu()
        return True

    def draw_username(self, c):
        draw_text(c, "MAKE YOUR USERNAME!", 2, YELLOW, LW // 2, 16)
        for row, words, label in ((0, NAME_WORDS_A, "PICK WORD 1"), (1, NAME_WORDS_B, "PICK WORD 2")):
            draw_text(c, label, 1, GREY, LW // 2, 38 if row == 0 else 114)
            for i, w in enumerate(words):
                r = self.name_chip(row, i)
                on = self.name_pick[row] == i
                c.fill((40, 170, 80) if on else (40, 40, 90), r)
                pygame.draw.rect(c, YELLOW if on else (90, 90, 140), r, 1)
                draw_text(c, w, 1, WHITE, r.centerx, r.centery)
        a = NAME_WORDS_A[self.name_pick[0]] if self.name_pick[0] is not None else "???"
        b = NAME_WORDS_B[self.name_pick[1]] if self.name_pick[1] is not None else "???"
        name = "%s%s%d" % (a, b, self.name_number)
        draw_text(c, "YOUR NUMBER:", 1, GREY, 60, 203)
        r = self.name_dice
        c.fill((60, 60, 120), r)
        pygame.draw.rect(c, WHITE, r, 1)
        draw_text(c, "NEW #", 1, WHITE, r.centerx, r.centery)
        draw_text(c, name, fit_size(name, LW - 8), party_color(self.t), LW // 2, 226)
        if self.name_sure:
            draw_text(c, "ARE YOU SURE? YOU CAN'T", 1, ORANGE, LW // 2, 252)
            draw_text(c, "EVER CHANGE IT!", 1, ORANGE, LW // 2, 262)
            self.name_yes.draw(c)
            self.name_no.draw(c)
        else:
            draw_text(c, "YOU CAN'T CHANGE IT LATER!", 1, ORANGE, LW // 2, 244)
            self.name_go.color = GREEN if None not in self.name_pick else GREY
            self.name_go.draw(c)
            draw_text(c, "NO REAL NAMES - JUST FUN WORDS", 1, GREY, LW // 2, 292)

    # ---------- friends ----------
    def start_friends(self, restart=False):
        if not self.username:
            return
        if self.friends_net is None:
            self.friends_net = self.friends_factory()
        if self.friends_net is not None:
            self.friends_net.start(self.username)
            self.friends_check_at = 0.0

    def update_friends(self):
        if self.friends_net is None:
            if self.username and self.clock_s > 2:
                self.start_friends()
            if self.friends_net is None:
                return
        if self.friends and self.clock_s >= self.friends_check_at:
            self.friends_check_at = self.clock_s + (6 if self.state == "friends" else 20)
            self.friends_net.check(self.friends)
        self.friends_online = [f for f in self.friends_net.online() if f in self.friends]
        for who in self.friends_net.poll():
            who = str(who).upper()
            # only friends can invite you, and only when you're on a menu
            said_no = self.invite_said_no[0] == who and self.clock_s - self.invite_said_no[1] < 20
            if who in self.friends and not said_no and self.state in (
                    "menu", "friends", "pucks", "chest", "skins", "achievements", "level"):
                self.invite_from = who
                self.set_state("invite")
                self.sounds.play("chest")

    def open_friends(self):
        if not self.username:
            self.open_username()
            return
        self.friend_msg = ("", WHITE)
        self.friends_check_at = 0.0
        self.set_state("friends")
        self.sounds.play("click")

    def friend_rows(self):
        return [(f, pygame.Rect(6, 52 + i * 24, LW - 12, 21)) for i, f in enumerate(self.friends)]

    def add_friend(self, name=None):
        if name is None:
            name = self.ask_browser("Type your friend's Paddle Pals username:")
        if name is None:
            return False
        parts = split_username(name)
        if not parts:
            self.friend_msg = ("THAT ISN'T A USERNAME", (230, 50, 50))
        else:
            name = make_username(*parts)
            if name == self.username:
                self.friend_msg = ("THAT'S YOU, SILLY!", ORANGE)
            elif name in self.friends:
                self.friend_msg = ("ALREADY YOUR FRIEND", ORANGE)
            elif len(self.friends) >= MAX_FRIENDS:
                self.friend_msg = ("YOU HAVE %d FRIENDS ALREADY" % MAX_FRIENDS, ORANGE)
            else:
                self.friends.append(name)
                self.save()
                self.friend_msg = ("NEW FRIEND!", GREEN)
                self.friends_check_at = 0.0
                self.sounds.play("coin")
                return True
        self.sounds.play("wall")
        return False

    def play_friend(self, who, invite=True):
        """Start an online match with a friend: the same code on both devices."""
        net = self.net_factory()
        if net is None:
            self.friend_msg = ("ONLINE ONLY WORKS IN A WEB BROWSER", ORANGE)
            if self.state != "friends":
                self.set_state("friends")
            return
        if invite and self.friends_net is not None:
            self.friends_net.invite(who)
        self.online_friend = who
        self.online_text = friend_code(self.username, who)
        self.net = net
        self.net.start(self.online_text)
        self.set_state("online_wait")
        self.sounds.play("click")

    def friends_tap(self, x, y):
        for f, r in self.friend_rows():
            if pygame.Rect(r.right - 16, r.y, 16, r.h).collidepoint(x, y):
                self.friends.remove(f)              # the little X
                self.save()
                self.friend_msg = ("REMOVED %s" % f, GREY)
                self.sounds.play("click")
                return
            if pygame.Rect(r.right - 60, r.y, 42, r.h).collidepoint(x, y):
                self.play_friend(f)
                return
        if self.friend_add.hit(x, y):
            self.add_friend()
        elif self.friends_back.hit(x, y):
            self.go_menu()
            self.sounds.play("click")

    def draw_friends(self, c):
        draw_text(c, "FRIENDS", 3, (255, 150, 60), LW // 2, 14)
        draw_text(c, "YOUR USERNAME:", 1, GREY, LW // 2, 30)
        draw_text(c, self.username, fit_size(self.username, LW - 8), YELLOW, LW // 2, 41)
        if not self.friends:
            for n, line in enumerate(wrap_text("NO FRIENDS YET! TELL A FRIEND YOUR USERNAME, "
                                               "THEN TAP ADD FRIEND AND TYPE THEIRS.", 28)):
                draw_text(c, line, 1, WHITE, LW // 2, 100 + n * 10)
        for f, r in self.friend_rows():
            on = f in self.friends_online
            c.fill((24, 20, 58), r)
            pygame.draw.rect(c, (70, 70, 120), r, 1)
            pygame.draw.circle(c, GREEN if on else (90, 90, 110), (r.x + 7, r.centery), 3)
            c.blit(text_surface(f, 1, WHITE), (r.x + 13, r.y + 4))
            c.blit(text_surface("ONLINE" if on else "OFFLINE", 1, GREEN if on else GREY),
                   (r.x + 13, r.y + 12))
            play = pygame.Rect(r.right - 60, r.y + 2, 42, r.h - 4)
            c.fill(GREEN if on else (60, 100, 70), play)
            draw_text(c, "PLAY", 1, WHITE, play.centerx, play.centery)
            draw_text(c, "X", 1, (230, 90, 90), r.right - 8, r.centery)
        msg, col = self.friend_msg
        if msg:
            draw_text(c, msg, 1, col, LW // 2, 246)
        self.friend_add.draw(c)
        self.friends_back.draw(c)

    def draw_invite(self, c):
        draw_text(c, "GAME INVITE!", 3, YELLOW, LW // 2, 60)
        who = self.invite_from or ""
        draw_text(c, who, fit_size(who, LW - 8), (255, 150, 60), LW // 2, 110)
        draw_text(c, "WANTS TO PLAY!", 2, WHITE, LW // 2, 134)
        k = math.sin(self.t * 4)
        draw_mallet(c, 50, 175, PINK)
        draw_mallet(c, 130, 175, BLUE)
        draw_puck(c, LW // 2 + int(k * 30), 175, self.puck)
        self.invite_yes.draw(c)
        self.invite_no.draw(c)

    # ---------- save codes ----------
    def ask_browser(self, message, default=""):
        """A browser box to show or type text (web only)."""
        if sys.platform != "emscripten":
            return None
        try:
            import platform as web
            answer = web.window.prompt(message, default)
            return None if answer is None else str(answer)
        except Exception:
            return None

    def show_code(self):
        code = make_save_code(self)
        self.ask_browser("Your Paddle Pals save code. Copy it and keep it safe!", code)
        self.code_msg = ("COPY IT OR WRITE IT DOWN!", YELLOW)

    def enter_code(self, code=None):
        if code is None:
            code = self.ask_browser("Type or paste your Paddle Pals save code:")
        if not code:
            return
        got = read_save_code(code)
        if got is None:
            self.code_msg = ("THAT CODE DIDN'T WORK", (230, 50, 50))
            self.sounds.play("wall")
        else:
            self.code_pending = got
            self.code_msg = ("", WHITE)

    def load_code(self):
        got, self.code_pending = self.code_pending, None
        if not got:
            return
        self.coins = got["coins"]
        self.owned = [k for k in got["owned"] if k in PUCK_BY_ID] or ["classic"]
        self.puck = got["puck"] if got["puck"] in self.owned else "classic"
        self.skins = [k for k in got["skins"] if k in SKINS] or ["classic"]
        self.skin = got["skin"] if got["skin"] in self.skins else "classic"
        self.achieved = list(got["achieved"])
        self.daily_streak = got["daily_streak"]
        self.story = got["story"]
        self.tutorial_seen = True
        if got.get("username"):
            self.username = got["username"]        # your username comes back too
            self.start_friends(restart=True)
        self.save()
        self.code_msg = ("SAVE LOADED! WELCOME BACK!", GREEN)
        self.sounds.play("chest")
        self.confetti()

    def draw_savecode(self, c):
        draw_text(c, "SAVE CODE", 3, (60, 200, 200), LW // 2, 22)
        if self.code_pending:
            got = self.code_pending
            draw_text(c, "LOAD THIS SAVE?", 2, YELLOW, LW // 2, 70)
            draw_text(c, "%d COINS, %d PUCKS" % (got["coins"], len(got["owned"])), 1, WHITE, LW // 2, 96)
            stories = sum(1 for s in got["story"] if s)
            draw_text(c, "%d STORY SAVE%s" % (stories, "" if stories == 1 else "S"), 1, WHITE, LW // 2, 108)
            draw_text(c, "IT REPLACES THE PROGRESS", 1, ORANGE, LW // 2, 140)
            draw_text(c, "ON THIS DEVICE", 1, ORANGE, LW // 2, 150)
            self.code_yes.draw(c)
            self.code_no.draw(c)
        else:
            for n, line in enumerate(("YOUR COINS, PUCKS, SKINS AND", "STORY ARE SAVED IN THIS", "BROWSER. USE A SAVE CODE TO",
                                      "MOVE THEM TO ANOTHER DEVICE", "OR KEEP THEM SAFE.")):
                draw_text(c, line, 1, WHITE, LW // 2, 50 + n * 11)
            self.code_copy.draw(c)
            self.code_enter.draw(c)
            code = make_save_code(self)
            for n in range(0, len(code), 25):            # the code itself, in small letters
                draw_text(c, code[n:n + 25], 1, GREY, LW // 2, 236 + n // 25 * 10)
        text, color = self.code_msg
        if text:
            draw_text(c, text, 1, color, LW // 2, 128 if not self.code_pending else 182)
        self.code_back.draw(c)

    # ---------- voices ----------
    def say(self, text, who="narrator"):
        """A character says something out loud (in the web browser)."""
        if not self.voices:
            return
        self.spoken.append((who, text))
        del self.spoken[:-20]
        if self.sfx_vol <= 0 or sys.platform != "emscripten":
            return
        pitch, rate, kind = VOICES.get(who, VOICES["narrator"])
        try:
            import platform as web
            web.window.PPVOICE.say(speakable(text), pitch, rate, kind, round(min(1.0, self.sfx_vol), 2))
        except Exception:
            pass

    def hush(self):
        if sys.platform == "emscripten":
            try:
                import platform as web
                web.window.PPVOICE.hush()
            except Exception:
                pass

    def update_voices(self):
        """Say each cutscene page and each part of the ending movie once."""
        said = None
        if self.state == "cutscene" and self.cut:
            said = ("cut", self.cut["id"], self.cut["page"])
            if said != self.said:
                scene, text = CUTSCENES[self.cut["id"]][self.cut["page"]]
                name, words = split_speaker(self.story_text(text))
                self.say(words, speaker_key(name) if name else "narrator")
        elif self.state == "credits":
            t = self.t
            if t < 0.8:
                said = None
            elif t < CREDIT_STAR:
                said = ("star",)
                if said != self.said:
                    self.say("Starring... Rod and Emily!")
            elif t < CREDITS_MOVIE_AT:
                i = int((t - CREDIT_STAR) / CAST_EACH) * 2
                said = ("cast", i)
                if said != self.said:
                    names = ["Octo" if w == "octo" else OPPONENTS[w]["name"] for w in CAST[i:i + 2]]
                    self.say(" and ".join(names))
            elif t < CREDITS_END_AT:
                n = int((t - CREDITS_MOVIE_AT) / SLIDE_TIME)
                said = ("movie", n)
                if said != self.said:
                    self.say(self.story_text(MOVIE[n][2]))
            elif t < CREDITS_END_AT + OR_IS_IT_AFTER:
                said = ("end",)
                if said != self.said:
                    self.say("The end.")
            else:
                said = ("or is it",)
                if said != self.said:
                    self.say("Or is it?", "octo")         # spooky!
        if said is None and self.said is not None and self.said[0] != "star":
            self.hush()
        if said is not None or self.state not in ("credits",):
            self.said = said

    # ---------- choose a chapter ----------
    def chapter_unlocked(self, slot, ch):
        if ch == 1 or slot.get("chapter", 1) >= ch:
            return True
        return bool(slot.get("done" if ch == 2 else "done%d" % (ch - 1)))

    def chapter_rects(self):
        return [(ch, pygame.Rect(5 + (ch - 1) % 3 * 58, 30 + (ch - 1) // 3 * 54, 54, 50))
                for ch in range(1, LAST_CHAPTER + 1)]

    def play_chapter(self, ch):
        slot = self.story[self.story_slot]
        slot["chapter"] = ch
        slot["stage"] = 0
        self.save()
        self.run_story_step()

    def chapters_tap(self, x, y):
        slot = self.story[self.story_slot]
        for ch, r in self.chapter_rects():
            if r.collidepoint(x, y):
                if self.chapter_unlocked(slot, ch):
                    self.sounds.play("click")
                    self.play_chapter(ch)
                else:
                    self.sounds.play("wall")
                return
        if slot.get("done5") and self.watch_ending.hit(x, y):
            self.start_credits()
        elif self.chapters_back.hit(x, y):
            self.set_state("story_home")
            self.sounds.play("click")

    def draw_chapters(self, c):
        slot = self.story[self.story_slot]
        draw_text(c, "CHAPTERS", 3, YELLOW, LW // 2, 16)
        for ch, r in self.chapter_rects():
            open_ = self.chapter_unlocked(slot, ch)
            done = slot.get("done" if ch == 1 else "done%d" % ch)
            pygame.draw.rect(c, DARK, r.move(2, 2))
            pygame.draw.rect(c, (40, 70, 50) if done else ((40, 40, 90) if open_ else (30, 30, 40)), r)
            pygame.draw.rect(c, YELLOW if ch == slot.get("chapter") else (90, 90, 140), r, 1)
            c.blit(text_surface("CH %d" % ch, 1, YELLOW if open_ else GREY), (r.x + 4, r.y + 4))
            words = CHAPTER_TITLES[ch].split() if open_ else ["LOCKED"]
            lines, line = [], ""
            for w in words:                                  # wrap the title onto 2 lines
                if line and len(line) + 1 + len(w) > 11:
                    lines.append(line)
                    line = w
                else:
                    line = (line + " " + w).strip()
            lines.append(line)
            for n, ln in enumerate(lines[:4]):
                c.blit(text_surface(ln, 1, WHITE if open_ else GREY), (r.x + 4, r.y + 14 + n * 8))
            if done:
                c.blit(text_surface("DONE", 1, GREEN), (r.right - 20, r.y + 4))
        if slot.get("done5"):
            self.watch_ending.draw(c)
        self.chapters_back.draw(c)

    def start_credits(self):
        self.particles.clear()
        self.set_state("credits")

    def credits_tap(self, x, y):
        if self.t < CREDITS_END_AT:
            if self.skip_rect.inflate(8, 8).collidepoint(x, y):
                self.t = CREDITS_END_AT             # skip to THE END
                self.particles.clear()
        elif self.t > CREDITS_END_AT + OR_IS_IT_AFTER + 1.0:
            self.enter_story_home()

    def draw_credits(self, c):
        t = self.t
        slot = self.story[self.story_slot] if self.story_slot is not None else None
        hero = slot["hero"] if slot else "emily"
        c.fill((8, 6, 20))
        if t < CREDIT_STAR:
            # STARRING ROD AND EMILY
            draw_text(c, "PADDLE PALS", 3, YELLOW, LW // 2, 40)
            draw_text(c, "STARRING", 1, GREY, LW // 2, 80)
            for k, (who, x) in enumerate((("rod", 55), ("emily", 125))):
                if t > 1.0 + k * 0.8:
                    draw_hero(c, who, x, 160, scale=2)
                    draw_text(c, HEROES[who]["name"], 2, HEROES[who]["color"], x, 214)
        elif t < CREDITS_MOVIE_AT:
            # every character, two at a time
            i = int((t - CREDIT_STAR) / CAST_EACH) * 2
            draw_text(c, "AND", 1, GREY, LW // 2, 30)
            for k, who in enumerate(CAST[i:i + 2]):
                x = 52 if k == 0 else 128
                if len(CAST[i:i + 2]) == 1:
                    x = LW // 2
                draw_hero(c, who, x, 150, scale=2)
                name = OPPONENTS[who]["name"]
                draw_text(c, name if who != "octo" else "OCTO", fit_size(name, 76, (2, 1)),
                          OPPONENTS[who].get("color", WHITE), x, 210)
        elif t < CREDITS_END_AT:
            # the story movie
            n = int((t - CREDITS_MOVIE_AT) / SLIDE_TIME)
            part = (t - CREDITS_MOVIE_AT) / SLIDE_TIME - n
            where, cast, caption = MOVIE[n]
            if where == "arena":
                self.draw_arena(c)
            elif where == "trophy":
                self.draw_arena(c)
                draw_trophy(c, LW // 2, 110, 3)
            else:
                c.blit(background(where), (0, 0))
            people = [hero if who == "HERO" else who for who in cast]
            gap = LW // (len(people) + 1)
            for k, who in enumerate(people):
                wide = len(person_art(who)[0]) > 20
                scale = 1 if (wide and len(people) > 2) else 2
                draw_hero(c, who, gap * (k + 1), 160 + int(math.sin(t * 4 + k) * 2), scale=scale)
            # fade in and out
            fade = min(1.0, part * 6, (1 - part) * 6)
            if fade < 1:
                dark = pygame.Surface((LW, 228), pygame.SRCALPHA)
                dark.fill((0, 0, 0, int(255 * (1 - fade))))
                c.blit(dark, (0, 0))
            box = pygame.Rect(4, 232, LW - 8, 80)
            pygame.draw.rect(c, (20, 16, 48), box)
            pygame.draw.rect(c, WHITE, box, 1)
            y = box.y + 10
            for line in wrap_text(self.story_text(caption) if slot else caption, (box.w - 16) // 8):
                draw_text(c, line, 2, WHITE, LW // 2, y)
                y += 16
            draw_text(c, "THE STORY OF PADDLE PALS", 1, GREY, LW // 2, 8)
        else:
            # THE END ... OR IS IT????
            draw_text(c, "THE END", 4, YELLOW, LW // 2, LH // 2 - 30)
            if t > CREDITS_END_AT + OR_IS_IT_AFTER:
                shake = int(math.sin(t * 30) * 2) if t < CREDITS_END_AT + OR_IS_IT_AFTER + 1 else 0
                draw_text(c, "OR IS IT????", 3, (230, 50, 50), LW // 2 + shake, LH // 2 + 20)
                if t > CREDITS_END_AT + OR_IS_IT_AFTER + 1.0 and int(t * 2) % 2 == 0:
                    draw_text(c, "TAP TO GO ON", 1, GREY, LW // 2, LH - 30)
        if t < CREDITS_END_AT:
            pygame.draw.rect(c, (60, 60, 100), self.skip_rect)
            draw_text(c, "SKIP", 1, WHITE, self.skip_rect.centerx, self.skip_rect.centery)

    def draw_party(self, c, hero, scene, t):
        """The big party for winning everything (and the claw that grabs you)."""
        c.blit(background("STADIUM"), (0, 0))
        for k in range(7):                                   # party balloons
            bx = 12 + k * 26
            by = 40 + int(math.sin(t * 2 + k) * 4)
            pygame.draw.circle(c, (YELLOW, PINK, GREEN, BLUE, ORANGE)[k % 5], (bx, by), 6)
            c.fill(WHITE, (bx, by + 6, 1, 12))
        guests = ["gary", "max", "yeti", "sunny", "chicken"]
        if scene == "party_octo":
            guests = ["gary", "max", "octo", "yeti", "chicken"]
        for k, who in enumerate(guests):
            draw_hero(c, who, 18 + k * 36, 202 - int(abs(math.sin(t * 5 + k)) * 3), scale=1)
        hero_y = 150
        if scene == "grab_away":
            hero_y = 150 - int(t * 60)                       # up, up and away!
        if scene != "grab_away" or hero_y > -40:
            jump = int(abs(math.sin(t * 6)) * 5) if scene in ("party", "party_octo") else 0
            draw_hero(c, hero, LW // 2, hero_y - jump, scale=2)
        if scene in ("grab", "grab_away"):
            # the giant robot claw comes down from the sky
            reach = min(hero_y - 40, int(t * 70)) if scene == "grab" else hero_y - 40
            cx = LW // 2
            c.fill((140, 140, 155), (cx - 4, 0, 8, max(0, reach)))
            c.fill((90, 90, 105), (cx - 12, reach - 4, 24, 8))
            for side in (-1, 1):
                pygame.draw.line(c, (90, 90, 105), (cx + side * 10, reach), (cx + side * 16, reach + 18), 4)
                pygame.draw.line(c, (90, 90, 105), (cx + side * 16, reach + 18), (cx + side * 8, reach + 28), 4)
            if scene == "grab" and int(t * 3) % 2 == 0:
                draw_text(c, "!", 3, YELLOW, 40, 120)
                draw_text(c, "!", 3, YELLOW, 140, 120)

    def draw_arena(self, c, dark=False):
        c.fill((30, 20, 55))
        c.fill((45, 30, 80), (0, 0, LW, 70))
        rng = random.Random(9)
        for _ in range(70):                       # the crowd
            x, y = rng.randrange(0, LW), rng.randrange(8, 64)
            col = rng.choice(((200, 120, 120), (120, 160, 220), (230, 200, 120), (160, 220, 160)))
            c.fill(col, (x, y, 3, 3))
        c.fill((70, 50, 110), (0, 70, LW, 3))
        glow = pygame.Surface((120, 60), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 240, 180, 50), glow.get_rect())
        c.blit(glow, (LW // 2 - 60, 150))
        if dark:
            shade = pygame.Surface((LW, LH), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 120))
            c.blit(shade, (0, 0))

    def draw_cutscene(self, c):
        if self.cut is None:
            return
        scene, text = CUTSCENES[self.cut["id"]][self.cut["page"]]
        hero = self.player_key()
        parent = self.story[self.story_slot]["hero"]
        if scene == "visit:parent":
            scene = "visit:boss_" + parent
        t = self.t
        page_t = t - self.cut.get("since", 0.0)
        bob = int(math.sin(t * 4) * 2)
        if scene == "walk":
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            x = 20 + (t * 28) % (LW - 20)
            step_bob = int(abs(math.sin(t * 8)) * 3)
            draw_hero(c, hero, x, 150 - step_bob, scale=2)
        elif scene == "sign":
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            sign = pygame.Rect(40, 40, 130, 84)
            for px in (sign.x + 20, sign.right - 24):
                c.fill((95, 55, 30), (px, sign.bottom, 5, 70))
            pygame.draw.rect(c, DARK, sign.move(2, 2))
            pygame.draw.rect(c, (150, 90, 45), sign)
            pygame.draw.rect(c, (95, 55, 30), sign, 2)
            draw_text(c, "COME TO THE", 1, WHITE, sign.centerx, sign.y + 12)
            draw_text(c, "PADDLE PALS", 2, YELLOW, sign.centerx, sign.y + 30)
            draw_text(c, "TOURNAMENT!", 2, YELLOW, sign.centerx, sign.y + 46)
            draw_text(c, "SIGN UP TODAY!", 1, WHITE, sign.centerx, sign.y + 66)
            draw_hero(c, hero, 26, 168 + bob, scale=2)
            if int(t * 3) % 2 == 0:
                draw_text(c, "!", 3, YELLOW, 26, 112)
        elif scene == "signup":
            self.draw_arena(c)
            table = pygame.Rect(84, 150, 80, 34)
            pygame.draw.rect(c, (150, 90, 45), table)
            pygame.draw.rect(c, (95, 55, 30), table, 2)
            c.fill((95, 55, 30), (table.x + 6, table.bottom, 4, 26))
            c.fill((95, 55, 30), (table.right - 10, table.bottom, 4, 26))
            c.fill(WHITE, (table.x + 30, table.y - 10, 20, 14))            # sign-up sheet
            for k in range(3):
                c.fill(GREY, (table.x + 33, table.y - 7 + k * 4, 14, 1))
            draw_text(c, "SIGN UP", 2, WHITE, table.centerx, table.y - 24)
            draw_hero(c, hero, 50, 160 + bob, scale=2)
        elif scene == "lineup":
            self.draw_arena(c)
            for n, key in enumerate(("robert", "trevor", "samantha", "gary")):
                x = 26 + n * 43
                draw_hero(c, key, x, 150 + int(math.sin(t * 4 + n) * 2), scale=1)
                draw_text(c, short_name(key), 1, OPPONENTS[key]["color"], x, 182)
            draw_text(c, "THE PLAYERS", 2, YELLOW, LW // 2, 96)
        elif scene == "cheer":
            self.draw_arena(c)
            jump = int(abs(math.sin(t * 6)) * 10)
            draw_hero(c, hero, LW // 2, 160 - jump, scale=2)
            draw_text(c, "YAY!", 3, YELLOW, LW // 2, 96)
        elif scene == "shake":
            shake = (random.randint(-3, 3), random.randint(-3, 3))
            self.draw_arena(c, dark=True)
            draw_hero(c, hero, LW // 2 + shake[0], 160 + shake[1], scale=2)
            draw_text(c, "RUMBLE!", 3, ORANGE, LW // 2 + shake[0], 100 + shake[1])
        elif scene in ("boss", "boss_beaten", "reveal"):
            self.draw_arena(c, dark=(scene == "boss"))
            big = 3 if scene != "boss_beaten" else 3
            sag = 6 if scene == "boss_beaten" else 0
            draw_hero(c, "octo", 112, 140 + sag + (bob if scene != "boss_beaten" else 0), scale=big)
            draw_hero(c, hero, 30, 180 + bob, scale=1)
            name = "OCTO" if scene == "reveal" else "?????"
            tag = text_surface(name, 2, YELLOW if scene == "reveal" else WHITE)
            tr = tag.get_rect(center=(112, 216 - 4))
            c.fill(DARK, tr.inflate(8, 6))
            c.blit(tag, tr)
            if scene == "reveal" and self.cut["page"] == 1:
                for _ in range(2):
                    self.sparks(112, 80, (150, 95, 215), 1)
        elif scene.startswith("puck:"):
            pid = scene.split(":")[1]
            self.draw_arena(c)
            ray = tuple(v // 2 for v in PUCK_BY_ID[pid]["trail"][0])
            for i in range(8):
                a = t * 1.5 + i * math.pi / 4
                end = (LW / 2 + math.cos(a) * 56, 120 + math.sin(a) * 56)
                pygame.draw.line(c, ray, (LW / 2, 120), end, 3)
            draw_puck(c, LW // 2, 120 + bob, pid, scale=6)
            draw_text(c, "NEW PUCK!", 3, (200, 120, 255), LW // 2, 30)
            draw_text(c, PUCK_BY_ID[pid]["name"] + " - EXCLUSIVE", 1, YELLOW, LW // 2, 196)
        elif scene.startswith("meet:"):
            who = scene.split(":")[1]
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            draw_hero(c, hero, 44, 150 + bob, scale=2)
            draw_hero(c, who, 136, 150 - bob, scale=2)
            name = text_surface(OPPONENTS[who]["name"], 1, WHITE)
            nr = name.get_rect(center=(136, 200))
            c.fill(DARK, nr.inflate(6, 4))
            c.blit(name, nr)
        elif scene == "fans":
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            draw_hero(c, hero, LW // 2, 150 + bob, scale=2)
            rng = random.Random(5)
            for k in range(10):                      # excited fans with hearts
                fx = 12 + k * 17
                fy = 196 + (k % 2) * 8 + int(math.sin(t * 6 + k) * 2)
                col = rng.choice(((250, 160, 120), (120, 160, 230), (230, 120, 160), (160, 220, 120)))
                pygame.draw.circle(c, (250, 205, 165), (fx, fy - 6), 3)
                c.fill(col, (fx - 3, fy - 3, 7, 8))
                if int(t * 2 + k) % 3 == 0:
                    c.fill((255, 90, 120), (fx - 1, fy - 16, 3, 3))
            draw_text(c, "WE LOVE YOU!", 2, PINK, LW // 2, 70)
        elif scene in ("quake", "fall"):
            shake = (random.randint(-4, 4), random.randint(-3, 3)) if scene == "quake" else (0, 0)
            c.blit(background("PARK"), shake)
            draw_clouds(c, t)
            shade = pygame.Surface((LW, LH), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 90))
            c.blit(shade, (0, 0))
            if scene == "quake":
                draw_hero(c, hero, LW // 2 + shake[0], 150 + shake[1], scale=2)
                draw_text(c, "RUMBLE!", 3, ORANGE, LW // 2 + shake[0], 70 + shake[1])
            else:
                lying = pygame.transform.rotate(pixel_art(person_art(hero), 2), 90)
                c.blit(lying, lying.get_rect(center=(LW // 2, 186)))
                draw_text(c, "OOF!", 3, WHITE, LW // 2, 120)
                for k in range(3):                    # dizzy stars
                    a = t * 4 + k * 2.1
                    c.fill(YELLOW, (LW // 2 + 30 + int(math.cos(a) * 12), 166 + int(math.sin(a) * 5), 3, 3))
        elif scene == "poof":
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            draw_hero(c, "hazel", 112, 150, scale=2)
            draw_hero(c, hero, 36, 160 + bob, scale=1)
            rng = random.Random(int(t * 6))
            for k in range(14):                        # puffs of smoke
                px = 112 + rng.randint(-34, 34)
                py = 150 + rng.randint(-44, 44)
                pygame.draw.circle(c, (210, 210, 220), (px, py), rng.randint(5, 12))
            draw_text(c, "POOF!", 3, WHITE, 112, 64)
        elif scene == "reveal_park":
            c.blit(background("PARK"), (0, 0))
            draw_clouds(c, t)
            draw_hero(c, "octo", 112, 146 + bob, scale=3)
            draw_hero(c, hero, 30, 180 + bob, scale=1)
            tag = text_surface("OCTO", 2, YELLOW)
            tr = tag.get_rect(center=(112, 212))
            c.fill(DARK, tr.inflate(8, 6))
            c.blit(tag, tr)
        elif scene == "famous":
            self.draw_arena(c)
            jump = int(abs(math.sin(t * 6)) * 8)
            draw_hero(c, hero, LW // 2, 158 - jump, scale=2)
            if int(t * 5) % 2 == 0:                     # camera flashes
                rng = random.Random(int(t * 5))
                for _ in range(4):
                    fx, fy = rng.randrange(10, LW - 10), rng.randrange(80, 210)
                    c.fill(WHITE, (fx - 1, fy - 4, 3, 9))
                    c.fill(WHITE, (fx - 4, fy - 1, 9, 3))
            draw_text(c, "SUPERSTAR!", 3, YELLOW, LW // 2, 30)
        elif scene == "glitch":
            c.blit(background("GLITCH"), (int(math.sin(t * 40) * 3), 0))
            draw_hero(c, hero, LW // 2 + int(math.sin(t * 31) * 4), 160 + bob, scale=2)
            if int(t * 8) % 2:
                c.fill((60, 220, 220), (0, int(t * 200) % LH, LW, 3))
        elif scene == "the_end_real":
            c.fill((10, 8, 24))
            if page_t < 5:
                draw_text(c, "THE END", 4, party_color(t), LW // 2, 90)
                draw_trophy(c, LW // 2, 130, 2)
                draw_hero(c, parent, 50, 196, scale=2)
                draw_hero(c, hero, 128, 196 + bob, scale=2)
            else:                                 # 5 seconds later...
                shake = int(math.sin(t * 30) * 2) if page_t < 5.6 else 0
                draw_text(c, "NO, LIKE", 3, YELLOW, LW // 2 + shake, 60)
                draw_text(c, "FOR REAL", 3, YELLOW, LW // 2 - shake, 86)
                draw_text(c, "THIS TIME!", 3, party_color(t), LW // 2 + shake, 112)
                draw_hero(c, "octojr", 40, 196 - bob, scale=2)
                draw_hero(c, hero, 90, 196 + bob, scale=2)
                draw_hero(c, parent, 140, 196 - bob, scale=2)
        elif scene == "the_end":
            c.fill((10, 8, 24))
            draw_text(c, "THE END", 4, party_color(t), LW // 2, 70)
            draw_trophy(c, LW // 2, 104, 2)
            draw_hero(c, parent, 28, 160, scale=1)
            draw_hero(c, "octo", 152, 156, scale=1)
            draw_hero(c, hero, 70, 170 + bob, scale=2)
            draw_hero(c, "octojr", 112, 170 - bob, scale=2)
        elif scene == "continued":
            c.fill((10, 8, 24))
            draw_text(c, "TO BE", 4, YELLOW, LW // 2, 90)
            draw_text(c, "CONTINUED...", 3, YELLOW, LW // 2, 124)
            draw_hero(c, hero, LW // 2, 182 + bob, scale=1)
        elif scene in ("stadium", "stadium_walk", "cheer_stadium"):
            c.blit(background("STADIUM"), (0, 0))
            if scene == "stadium_walk":
                x = 20 + (t * 26) % (LW - 20)
                draw_hero(c, hero, x, 158 - int(abs(math.sin(t * 8)) * 3), scale=2)
            else:
                jump = int(abs(math.sin(t * 6)) * 8) if scene == "cheer_stadium" else 0
                draw_hero(c, hero, LW // 2, 158 - jump, scale=2)
            if int(t * 4) % 2 == 0:                       # camera flashes in the crowd
                rng = random.Random(int(t * 4))
                for _ in range(5):
                    c.fill(WHITE, (rng.randrange(LW), rng.randrange(48, 118), 2, 2))
        elif scene.startswith("announce"):
            c.blit(background("STADIUM"), (0, 0))
            who = scene.split(":")[1] if ":" in scene else hero
            draw_hero(c, "dj", 40, 158 + bob, scale=2)
            # his megaphone
            mx, my = 58, 140 + bob
            pygame.draw.polygon(c, (200, 200, 220), [(mx, my), (mx + 14, my - 7), (mx + 14, my + 7)])
            pygame.draw.polygon(c, DARK, [(mx, my), (mx + 14, my - 7), (mx + 14, my + 7)], 1)
            if int(t * 4) % 2 == 0:
                for k in range(3):
                    c.fill(YELLOW, (mx + 18 + k * 5, my - 6 + k * 6, 3, 1))
            scale = 3 if who == "chicken" else 2
            draw_hero(c, who, 136, 158 - bob, scale=scale)
            if who in OPPONENTS:
                name = text_surface(short_name(who), 1, WHITE)
                nr = name.get_rect(center=(136, 206))
                c.fill(DARK, nr.inflate(6, 4))
                c.blit(name, nr)
        elif scene == "chicken_in":
            c.blit(background("STADIUM"), (0, 0))
            x = min(130, 60 + t * 30)
            hop = int(abs(math.sin(t * 9)) * 5)
            draw_hero(c, "chicken", x, 176 - hop, scale=3)
            draw_hero(c, hero, 36, 158 + bob, scale=2)
            if int(t * 3) % 2 == 0:
                draw_text(c, "BAWK!", 2, WHITE, x, 128)
        elif scene in ("shack", "pot", "pot_eat"):
            self.draw_cluck_shack(c)
            pot_x, pot_y = 128, 180
            if scene == "shack":
                draw_hero(c, hero, 40 + min(40, t * 20), 168 + bob, scale=2)
                draw_hero(c, "chicken", 72 + min(40, t * 20), 186, scale=2)
            else:
                self.draw_pot(c, pot_x, pot_y, t)
                draw_hero(c, hero, 50, 168 + bob, scale=2)
                if scene == "pot":
                    p = min(1.0, (t % 2.4) / 1.2)
                    if p < 1:                               # flying through the air!
                        cx = 70 + (pot_x - 70) * p
                        cy = 140 + (pot_y - 30 - 140) * p - math.sin(math.pi * p) * 50
                        draw_hero(c, "chicken", cx, cy, scale=2)
                    else:
                        draw_text(c, "SPLASH!", 2, (150, 210, 255), pot_x, pot_y - 54)
                else:
                    draw_text(c, "DELICIOUS!", 3, YELLOW, LW // 2, 28)
                    for k in range(3):
                        hx = 30 + k * 60 + int(math.sin(t * 3 + k) * 4)
                        c.fill(PINK, (hx, 90 - int((t * 20 + k * 15) % 30), 4, 4))
        elif scene == "postcard":
            self.draw_arena(c)
            card = pygame.Rect(22, 40, LW - 44, 120)
            pygame.draw.rect(c, DARK, card.move(3, 3))
            pygame.draw.rect(c, (250, 240, 215), card)
            pygame.draw.rect(c, (200, 60, 60), card, 3)
            pygame.draw.circle(c, (70, 140, 230), (card.centerx, card.y + 40), 20)   # a globe
            for dx, dy, r in ((-7, -5, 7), (6, 7, 6), (9, -9, 4)):
                pygame.draw.circle(c, (90, 190, 90), (card.centerx + dx, card.y + 40 + dy), r)
            draw_text(c, "PADDLE PALS", 2, (200, 60, 60), card.centerx, card.y + 76)
            draw_text(c, "WORLD TOUR!", 2, (40, 95, 180), card.centerx, card.y + 94)
            draw_text(c, "YOU'RE INVITED", 1, DARK, card.centerx, card.y + 110)
            draw_hero(c, hero, 30, 196 + bob, scale=1)
        elif scene.startswith("plane:") or scene == "rocket":
            where = "MOON" if scene == "rocket" else scene.split(":")[1]
            c.blit(background(where), (0, 0))
            x = (t * 50) % (LW + 80) - 40
            y = 70 + int(math.sin(t * 3) * 4)
            if scene == "rocket":
                pygame.draw.polygon(c, WHITE, [(x - 16, y + 6), (x + 12, y + 6), (x + 22, y), (x + 12, y - 6),
                                               (x - 16, y - 6)])
                pygame.draw.polygon(c, (230, 50, 50), [(x + 12, y + 6), (x + 22, y), (x + 12, y - 6)])
                c.fill((230, 50, 50), (x - 16, y - 10, 6, 20))
                pygame.draw.circle(c, (70, 140, 230), (int(x + 2), y), 3)
                for k in range(4):                    # fire!
                    c.fill((255, 150 + k * 20, 40), (x - 20 - k * 4, y - 2 + random.randint(-1, 1), 4, 4))
            else:
                c.fill(WHITE, (x - 18, y - 4, 36, 9))                      # the plane
                pygame.draw.circle(c, WHITE, (int(x + 18), y), 4)
                pygame.draw.polygon(c, (200, 200, 220), [(x - 4, y), (x + 4, y), (x - 6, y + 14)])
                pygame.draw.polygon(c, (230, 50, 50), [(x - 18, y - 4), (x - 12, y - 4), (x - 18, y - 13)])
                for k in range(5):
                    c.fill((70, 140, 230), (x - 10 + k * 6, y - 2, 3, 3))  # windows
            draw_text(c, "OFF TO...", 1, WHITE, LW // 2, 132)
            draw_text(c, PLACE_NAMES[where], 2, YELLOW, LW // 2, 146)
        elif scene.startswith("place:"):
            where = scene.split(":")[1]
            c.blit(background(where), (0, 0))
            draw_hero(c, hero, LW // 2, 160 + bob, scale=2)
            label = text_surface(PLACE_NAMES[where], 2, YELLOW)
            lr = label.get_rect(center=(LW // 2, 100))
            c.fill(DARK, lr.inflate(10, 8))
            c.blit(label, lr)
        elif scene.startswith("visit:"):
            who = scene.split(":")[1]
            c.blit(background(OPPONENTS[who]["scene"]), (0, 0))
            draw_hero(c, hero, 44, 160 + bob, scale=2)
            draw_hero(c, who, 136, 160 - bob, scale=2)
            name = text_surface(OPPONENTS[who]["name"], 1, WHITE)
            nr = name.get_rect(center=(136, 210))
            c.fill(DARK, nr.inflate(6, 4))
            c.blit(name, nr)
        elif scene == "rocket_land":
            c.blit(background("MOON"), (0, 0))
            draw_hero(c, hero, 40, 170 + bob, scale=2)
            y = min(150, int(t * 50))                 # a rocket coming down
            x = 130
            pygame.draw.polygon(c, (255, 220, 90), [(x - 8, y - 20), (x + 8, y - 20), (x, y - 34)])
            c.fill((255, 220, 90), (x - 8, y - 20, 16, 30))
            c.fill((230, 50, 50), (x - 12, y, 6, 12))
            c.fill((230, 50, 50), (x + 6, y, 6, 12))
            pygame.draw.circle(c, (70, 140, 230), (x, y - 10), 4)
            if y < 150:
                for k in range(3):
                    c.fill((255, 150 + k * 30, 40), (x - 3, y + 12 + k * 4 + random.randint(0, 2), 6, 4))
            if int(t * 3) % 2 == 0:
                draw_text(c, "!", 3, YELLOW, 40, 112)
        elif scene == "world_trophy":
            c.blit(background("MOON"), (0, 0))
            lift = int(abs(math.sin(t * 3)) * 4)
            draw_hero(c, hero, 60, 166 - lift, scale=2)
            draw_hero(c, "max", 140, 170, scale=2)
            gx, gy = 60, 112 - lift                   # a golden globe trophy, held up high
            c.fill((200, 150, 40), (gx - 6, gy + 10, 12, 4))
            c.fill((230, 180, 60), (gx - 2, gy + 4, 4, 7))
            pygame.draw.circle(c, (255, 210, 70), (gx, gy), 8)
            pygame.draw.circle(c, (255, 240, 160), (gx - 3, gy - 3), 2)
            if random.random() < 0.3:
                self.sparks(gx + random.uniform(-10, 10), gy, YELLOW, 1)
            draw_text(c, "WORLD CHAMP!", 3, YELLOW, LW // 2, 30)
        elif scene == "thirty":
            c.fill((8, 6, 20))
            draw_text(c, "30 YEARS", 4, YELLOW, LW // 2, 90)
            draw_text(c, "LATER...", 4, YELLOW, LW // 2, 130)
        elif scene in ("bbq", "bbq_kids"):
            c.blit(background("BACKYARD"), (0, 0))
            if scene == "bbq":
                draw_hero(c, parent, 52, 160 + bob, scale=2)
                draw_hero(c, "octo", 128, 156 - bob, scale=2)
            else:
                for k, who in enumerate(("olive", "jeffey")):
                    draw_hero(c, who, 22 + k * 30, 190 - int(abs(math.sin(t * 5 + k)) * 3), scale=1)
                for k, who in enumerate(("inky", "squirt", "bubbles", "octojr")):
                    draw_hero(c, who, 90 + k * 24, 190 - int(abs(math.sin(t * 5 + k + 2)) * 3), scale=1)
                draw_hero(c, parent, 30, 140, scale=1)
                draw_hero(c, "octo", 150, 136, scale=1)
        elif scene == "family":
            c.blit(background("ROOFTOP"), (0, 0))
            draw_hero(c, parent, 30, 150, scale=1)
            draw_hero(c, "octo", 150, 146, scale=1)
            draw_hero(c, hero, 66, 168 + bob, scale=2)
            draw_hero(c, "octojr", 116, 168 - bob, scale=2)
            for k in range(3):                               # little hearts
                hx = 70 + k * 20
                hy = 100 - int((t * 20 + k * 15) % 40)
                pygame.draw.circle(c, (255, 110, 170), (hx - 2, hy), 3)
                pygame.draw.circle(c, (255, 110, 170), (hx + 2, hy), 3)
                pygame.draw.polygon(c, (255, 110, 170), [(hx - 5, hy + 1), (hx + 5, hy + 1), (hx, hy + 6)])
        elif scene in ("party", "party_octo", "grab", "grab_away"):
            self.draw_party(c, hero, scene, t)
        elif scene.startswith("at:"):
            _, where, who = scene.split(":")
            c.blit(background(where), (0, 0))
            draw_hero(c, hero, 44, 160 + bob, scale=2)
            draw_hero(c, who, 130, 156 - bob, scale=2)
            name = text_surface("OCTO" if who == "octo" else OPPONENTS[who]["name"], 1, WHITE)
            nr = name.get_rect(center=(130, 212))
            c.fill(DARK, nr.inflate(6, 4))
            c.blit(name, nr)
        elif scene == "sub":
            c.blit(background("LAB"), (0, 0))
            x = (t * 40) % (LW + 80) - 40
            y = 70 + int(math.sin(t * 2) * 5)
            pygame.draw.ellipse(c, (255, 210, 50), (x - 22, y - 9, 44, 18))       # a yellow submarine
            c.fill((255, 210, 50), (x - 4, y - 16, 10, 8))
            c.fill((200, 160, 30), (x + 2, y - 22, 2, 7))
            for k in range(3):
                pygame.draw.circle(c, (120, 200, 240), (int(x - 10 + k * 10), y), 3)
            for k in range(4):
                pygame.draw.circle(c, (180, 230, 255), (int(x - 26 - k * 6), y - 2 + (k % 2) * 4), 2, 1)
            draw_text(c, "TO THE...", 1, WHITE, LW // 2, 132)
            draw_text(c, "SECRET LAB", 2, YELLOW, LW // 2, 146)
        elif scene == "octobot_reveal":
            c.blit(background("THRONE"), (0, 0))
            if int(t * 4) % 2 == 0:
                glow = pygame.Surface((LW, 228), pygame.SRCALPHA)
                glow.fill((255, 0, 0, 50))                   # red alarm lights
                c.blit(glow, (0, 0))
            shake = int(math.sin(t * 30) * 2)
            draw_hero(c, "octobot", 112 + shake, 130, scale=3)
            draw_hero(c, hero, 30, 186 + bob, scale=2)
            if int(t * 3) % 2 == 0:
                draw_text(c, "!", 3, YELLOW, 30, 136)
        elif scene == "octobot_down":
            c.blit(background("THRONE"), (0, 0))
            bot = pygame.transform.rotate(pixel_art(person_art("octobot"), 2), 90)
            c.blit(bot, bot.get_rect(center=(110, 182)))     # lying on the floor
            draw_hero(c, "octo", 150, 150, scale=1)
            draw_hero(c, hero, 36, 160 + bob, scale=2)
            if random.random() < 0.3:
                self.sparks(110 + random.uniform(-30, 30), 175, YELLOW, 2)
            draw_text(c, "CLANK!", 2, ORANGE, 110, 120 + int(math.sin(t * 6) * 3))
        elif scene == "friends":
            c.blit(background("LAB"), (0, 0))
            draw_hero(c, hero, 66, 160 + bob, scale=2)
            draw_hero(c, "octo", 118, 156 - bob, scale=2)
            for k in range(3):                               # little hearts
                hx = 70 + k * 20
                hy = 90 - int((t * 20 + k * 15) % 40)
                pygame.draw.circle(c, (255, 110, 170), (hx - 2, hy), 3)
                pygame.draw.circle(c, (255, 110, 170), (hx + 2, hy), 3)
                pygame.draw.polygon(c, (255, 110, 170), [(hx - 5, hy + 1), (hx + 5, hy + 1), (hx, hy + 6)])
        elif scene == "legend":
            c.blit(background("STADIUM"), (0, 0))
            lift = int(abs(math.sin(t * 3)) * 4)
            draw_hero(c, hero, LW // 2, 166 - lift, scale=2)
            draw_trophy(c, LW // 2, 110 - lift, 4)
            draw_hero(c, "octo", 150, 176, scale=1)
            draw_text(c, "LEGEND!", 3, party_color(t), LW // 2, 30)
            if random.random() < 0.4:
                self.sparks(LW // 2 + random.uniform(-20, 20), 100 - lift, YELLOW, 1)
        elif scene == "trophy":
            self.draw_arena(c)
            lift = int(abs(math.sin(t * 3)) * 3)
            draw_hero(c, hero, LW // 2, 160 - lift, scale=2)
            draw_trophy(c, LW // 2, 166 - lift, 3)       # held in both hands!
            if random.random() < 0.3:
                self.sparks(LW // 2 + random.uniform(-14, 14), 150 - lift, YELLOW, 1)
            draw_text(c, "CHAMPION!", 3, YELLOW, LW // 2, 30)
        # the words
        box = pygame.Rect(4, 228, LW - 8, 88)
        pygame.draw.rect(c, DARK, box.move(2, 2))
        pygame.draw.rect(c, (20, 16, 48), box)
        pygame.draw.rect(c, WHITE, box, 1)
        text = self.story_text(text)
        speaker, text = split_speaker(text)
        y = box.y + 8
        if speaker:
            c.blit(text_surface(speaker, 2, YELLOW), (box.x + 8, y))
            y += 16
        for line in wrap_text(text, (box.w - 16) // 4):
            c.blit(text_surface(line, 1, WHITE), (box.x + 8, y))
            y += 10
        if int(t * 3) % 2 == 0:
            c.blit(text_surface("TAP >", 1, GREY), (box.right - 28, box.bottom - 10))
        # skip button
        pygame.draw.rect(c, (60, 60, 100), self.skip_rect)
        draw_text(c, "SKIP", 1, WHITE, self.skip_rect.centerx, self.skip_rect.centery)

    def draw_cluck_shack(self, c):
        """A made-up chicken restaurant."""
        c.fill((140, 200, 245))
        c.fill((170, 170, 180), (0, 196, LW, 32))              # sidewalk
        for x in range(0, LW, 20):
            c.fill((150, 150, 160), (x, 196, 1, 32))
        shop = pygame.Rect(70, 92, 104, 104)
        c.fill((250, 245, 235), shop)
        for k, x in enumerate(range(shop.x, shop.right, 8)):    # striped roof
            c.fill((220, 50, 60) if k % 2 == 0 else WHITE, (x, shop.y - 16, 8, 16))
        c.fill(DARK, (shop.x, shop.y - 17, shop.w, 1))
        sign = pygame.Rect(shop.x + 6, shop.y - 40, shop.w - 12, 20)
        c.fill((220, 50, 60), sign)
        c.fill(WHITE, sign.inflate(-4, -4))
        draw_text(c, "CLUCK SHACK", 1, (220, 50, 60), sign.centerx, sign.centery)
        c.fill((150, 90, 45), (shop.x + 10, shop.bottom - 40, 20, 40))   # door
        c.fill((150, 200, 240), (shop.x + 44, shop.y + 20, 50, 30))      # window
        c.fill(WHITE, (shop.x + 68, shop.y + 20, 2, 30))

    def draw_pot(self, c, x, y, t):
        """A big cooking pot with a fire under it and steam on top."""
        for k in range(5):                                       # flames
            fh = 6 + int(abs(math.sin(t * 9 + k)) * 6)
            fx = x - 16 + k * 8
            pygame.draw.polygon(c, (255, 140, 40), [(fx, y + 22), (fx + 4, y + 22 - fh), (fx + 8, y + 22)])
            pygame.draw.polygon(c, YELLOW, [(fx + 2, y + 22), (fx + 4, y + 22 - fh // 2), (fx + 6, y + 22)])
        body = pygame.Rect(x - 24, y - 20, 48, 34)
        pygame.draw.rect(c, (70, 70, 85), body)
        pygame.draw.rect(c, DARK, body, 1)
        pygame.draw.ellipse(c, (110, 110, 125), (x - 28, y - 26, 56, 12))
        pygame.draw.ellipse(c, (120, 180, 230), (x - 22, y - 24, 44, 8))      # water
        c.fill((70, 70, 85), (x - 32, y - 14, 6, 4))
        c.fill((70, 70, 85), (x + 26, y - 14, 6, 4))
        for k in range(4):                                       # steam
            sy = y - 34 - int((t * 18 + k * 10) % 40)
            sx = x - 12 + k * 8 + int(math.sin(t * 2 + k) * 3)
            pygame.draw.circle(c, (235, 240, 250), (sx, sy), 4)

    def draw_versus(self, c):
        key = self.versus_opp
        opp = OPPONENTS[key]
        slot = self.story[self.story_slot]
        self.draw_arena(c)
        who = self.matches(slot)
        n = who.index(key) + 1
        draw_text(c, "MATCH %d OF %d" % (n, len(who)), 2, WHITE, LW // 2, 12)
        bob = int(math.sin(self.t * 4) * 2)
        me = self.player_key(slot)
        draw_hero(c, me, 42, 150 + bob, scale=2)
        draw_hero(c, key, 132, 150 - bob, scale=2 if key != "octo" else 2)
        draw_text(c, "VS", 4, YELLOW, LW // 2, 120)
        draw_text(c, HEROES[me]["name"], 1, HEROES[me]["color"], 42, 198)
        size = fit_size(opp["name"], 92, (2, 1))
        if size == 2:
            draw_text(c, opp["name"], 2, opp["color"], 132, 198)
        elif opp["name"].startswith(short_name(key)):
            draw_text(c, short_name(key), 2, opp["color"], 132, 194)
            draw_text(c, opp["name"][len(short_name(key)):].strip(), 1, opp["color"], 132, 206)
        else:
            draw_text(c, opp["name"], 1, opp["color"], 132, 198)
        draw_text(c, opp["tag"], 1, WHITE, LW // 2, 216)
        draw_text(c, "FIRST TO %d WINS" % STORY_WIN, 1, GREY, LW // 2, 232)
        self.versus_play.draw(c)
        self.versus_back.draw(c)

    def draw_sound(self, c):
        draw_text(c, "SOUND", 4, YELLOW, LW // 2, 40)
        self.draw_slider(c, "music", "MUSIC", self.music_vol, PINK)
        self.draw_slider(c, "sfx", "BEEPS", self.sfx_vol, BLUE)
        self.voices_button.label = "VOICES" if self.voices else "NO VOICES"
        self.voices_button.color = GREEN if self.voices else GREY
        self.voices_button.draw(c)
        self.view_button.label = "3D: ON" if VIEW["3d"] else "3D: OFF"
        self.view_button.color = (60, 200, 200) if VIEW["3d"] else GREY
        self.view_button.draw(c)
        self.savecode_button.draw(c)
        self.sound_back.draw(c)

    def draw_coins_bar(self, c, y):
        label = "%d" % self.coins
        width = len(label) * 8 + 14
        x0 = LW // 2 - width // 2
        draw_coin(c, x0 + 4, y, 1)
        draw_text(c, label, 2, YELLOW, x0 + 14 + (len(label) * 8) // 2, y)

    def draw_chest_screen(self, c):
        draw_text(c, "MYSTERY", 3, ORANGE, LW // 2, 26)
        draw_text(c, "CHEST", 3, ORANGE, LW // 2, 46)
        self.draw_coins_bar(c, 70)
        wobble = int(math.sin(self.t * 4) * 2) if self.coins >= CHEST_COST else 0
        draw_chest(c, LW // 2, 130 + wobble, 3)
        draw_text(c, "COSTS %d COINS" % CHEST_COST, 1, WHITE, LW // 2, 184)
        draw_text(c, "WIN A RANDOM PUCK!", 1, GREY, LW // 2, 196)
        self.open_button.color = GREEN if self.coins >= CHEST_COST else GREY
        self.open_button.draw(c)
        if self.coins < CHEST_COST:
            draw_text(c, "NEED %d MORE" % (CHEST_COST - self.coins), 1, ORANGE, LW // 2, 250)
            draw_text(c, "WIN GAMES TO GET COINS!", 1, GREY, LW // 2, 262)
        self.chest_back.draw(c)

    def draw_opening(self, c):
        pid, dup = self.reveal
        info = PUCK_BY_ID[pid]
        color = RARITY_COLORS[info["rarity"]]
        if self.t < 1.0:
            shake = int(math.sin(self.t * 60) * (1 + self.t * 4))
            draw_chest(c, LW // 2, 140, 3, shake=shake)
            draw_text(c, "OPENING...", 2, WHITE, LW // 2, 220)
            draw_text(c, "TAP TO SKIP", 1, GREY, LW // 2, 240)
            return
        draw_chest(c, LW // 2, 140, 2, opened=True)
        # rays of light behind the puck
        for i in range(8):
            a = self.t * 1.5 + i * math.pi / 4
            end = (LW / 2 + math.cos(a) * 40, 58 + math.sin(a) * 40)
            pygame.draw.line(c, tuple(v // 2 for v in color), (LW / 2, 58), end, 2)
        bob = int(math.sin(self.t * 3) * 3)
        draw_puck(c, LW // 2, 58 + bob, pid, scale=5)
        draw_text(c, info["name"] + " PUCK", 3, color, LW // 2, 180)
        draw_text(c, info["odds"] or info["rarity"], 1, color, LW // 2, 196)
        draw_text(c, info["desc"][0], 1, WHITE, LW // 2, 209)
        draw_text(c, info["desc"][1], 1, WHITE, LW // 2, 219)
        if dup:
            draw_text(c, "YOU HAD IT: +%d COINS" % DUPLICATE_REFUND, 1, YELLOW, LW // 2, 233)
        else:
            draw_text(c, "NEW!", 2, GREEN, LW // 2, 234)
        if self.t > 1.3:
            if self.puck != pid:
                self.equip_button.draw(c)
            else:
                draw_text(c, "EQUIPPED!", 2, GREEN, LW // 2, 260)
            self.reveal_ok.draw(c)

    def draw_pucks(self, c):
        draw_text(c, "MY PUCKS", 3, EPIC, LW // 2, 16)
        c.set_clip(PUCK_LIST)                         # the list scrolls inside this box
        for i, p in enumerate(self.shown_pucks()):
            r = self.puck_row_rect(i)
            if r.bottom < PUCK_LIST.top or r.top > PUCK_LIST.bottom:
                continue
            owned = p["id"] in self.owned
            color = RARITY_COLORS[p["rarity"]]
            pygame.draw.rect(c, (24, 20, 58), r)
            pygame.draw.rect(c, YELLOW if p["id"] == self.puck else (60, 60, 110), r, 1)
            if owned:
                draw_puck(c, r.x + 14, r.centery, p["id"], scale=2)
                c.blit(text_surface(p["name"], 2, WHITE), (r.x + 30, r.y + 2))
                c.blit(text_surface(p["rarity"], 1, color), (r.x + 30, r.y + 13))
                label, col = ("USING", YELLOW) if p["id"] == self.puck else ("TAP", GREY)
                t = text_surface(label, 1, col)
                c.blit(t, (r.right - t.get_width() - 5, r.centery - 2))
            else:
                pygame.draw.circle(c, (50, 50, 80), (r.x + 14, r.centery), 8)
                draw_text(c, "?", 2, GREY, r.x + 14, r.centery)
                c.blit(text_surface("? ? ?", 2, (90, 90, 130)), (r.x + 30, r.y + 2))
                c.blit(text_surface(p["odds"], 1, color), (r.x + 30, r.y + 13))
        c.set_clip(None)
        top = self.max_puck_scroll()
        if top:
            # a little scroll bar, plus arrows when there's more to see
            bar = pygame.Rect(LW - 4, PUCK_LIST.top, 3, PUCK_LIST.h)
            pygame.draw.rect(c, (40, 40, 80), bar)
            knob_h = max(16, bar.h * PUCK_LIST.h // (PUCK_LIST.h + top))
            knob_y = bar.y + int((bar.h - knob_h) * self.puck_scroll / top)
            pygame.draw.rect(c, YELLOW, (bar.x, knob_y, 3, knob_h))
            ax = LW - 12
            if self.puck_scroll > 1:                 # more above
                y = PUCK_LIST.top + 1
                pygame.draw.polygon(c, YELLOW, [(ax - 5, y + 5), (ax + 5, y + 5), (ax, y)])
            if self.puck_scroll < top - 1:           # more below
                y = PUCK_LIST.bottom - 1
                pygame.draw.polygon(c, YELLOW, [(ax - 5, y - 5), (ax + 5, y - 5), (ax, y)])
        info = PUCK_BY_ID[self.puck]
        panel = pygame.Rect(6, 226, LW - 12, 60)
        pygame.draw.rect(c, (24, 20, 58), panel)
        pygame.draw.rect(c, YELLOW, panel, 1)
        draw_text(c, "USING: " + info["name"], 2, YELLOW, LW // 2, 237)
        draw_text(c, info["desc"][0], 1, WHITE, LW // 2, 253)
        draw_text(c, info["desc"][1], 1, WHITE, LW // 2, 263)
        draw_text(c, "POWERS: 1 PLAYER + ONLINE", 1, GREY, LW // 2, 276)
        self.skins_button.draw(c)
        self.pucks_back.draw(c)

    def draw_level(self, c):
        draw_puck(c, self.bx + BALL / 2, self.by + BALL / 2, self.puck)
        draw_text(c, "HOW HARD?", 4, YELLOW, LW // 2, 50)
        draw_text(c, "PICK HOW GOOD THE", 1, WHITE, LW // 2, 80)
        draw_text(c, "COMPUTER IS", 1, WHITE, LW // 2, 90)
        for b in self.level_buttons:
            b.draw(c)
            caption = MAP_NAMES[b.label]
            if b.label == "HARD":
                caption += " - SCORE %d TO WIN" % HARD_GOALS
            draw_text(c, caption, 1, GREY, LW // 2, b.rect.bottom + 7)
        self.back_button.draw(c)

    def render(self):
        self.draw()
        if self.screen is not None:
            pygame.transform.scale(self.canvas, (W, H), self.screen)
            pygame.display.flip()


async def main():
    try:
        pygame.mixer.pre_init(44100, -16, 1, 512)
    except Exception:
        pass
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Paddle Pals")
    app = App(screen)
    clock = pygame.time.Clock()
    while app.running:
        ms = clock.tick(FPS)
        dt = min(ms / (1000 / FPS), 3.0)
        app.step(dt, pygame.event.get())
        app.render()
        await asyncio.sleep(0)
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())

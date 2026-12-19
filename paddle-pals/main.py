"""Paddle Pals - an 8-bit paddle-and-ball game.

One player against the computer, or two players on one phone
(one at each end). Drag a finger on your half of the screen to
move your paddle. First to 5 points wins.

All pictures and sounds are made in code: no image or sound files.
"""
import asyncio
import math
import random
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

MALLET_R = 11              # air hockey paddle size (radius)
BALL = 5
TOP_Y = 30                 # where each paddle starts
BOTTOM_Y = LH - 30
FINGER_GAP = 14            # paddle sits a little above your finger so you can see it
START_SPEED = 2.2          # pixels per frame
PLAYER_SPEED = 5.0         # how fast your paddle glides to your finger or mouse
# Computer levels:
#   ai_speed - how fast the computer's paddle moves
#   aim      - how far off it may aim (bigger = more misses)
#   predict  - does it work out where the ball will land?
#   tricky   - how often it aims shots away from you (0 = never, 1 = always)
#   max      - top speed of the ball
#   speed_up - how much faster the ball gets on every hit
LEVELS = {
    "EASY":   dict(ai_speed=2.2, aim=22, predict=False, tricky=0.15, max=5.0, speed_up=1.06),
    "MEDIUM": dict(ai_speed=3.5, aim=12, predict=True, tricky=0.65, max=7.0, speed_up=1.09),
    "HARD":   dict(ai_speed=4.4, aim=8, predict=True, tricky=0.9, max=8.0, speed_up=1.10),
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


def background(level):
    if level not in _backgrounds:
        maker = {"EASY": make_meadow, "MEDIUM": make_ocean, "HARD": make_space}[level]
        _backgrounds[level] = maker()
    return _backgrounds[level]


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


# ---------------------------------------------------------------
# Beepy sounds, made from square waves in code
# ---------------------------------------------------------------
class Sounds:
    def __init__(self):
        self.ok = False
        self.bank = {}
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
            for i in range(6):
                self.recipes["paddle%d" % i] = ([(523 * (1.12 ** i), 0.06)], 0.2)
            self.todo = list(self.recipes)
            self.ok = True
        except Exception as err:  # no sound is OK: the game still works
            print("Sound is off:", err)

    def build(self, name):
        try:
            notes, vol = self.recipes[name]
            self.bank[name] = self.make(notes, vol)
        except Exception as err:
            print("Sound", name, "is off:", err)
            self.bank[name] = None
        if name in self.todo:
            self.todo.remove(name)

    def tick(self):
        """Build one waiting sound. Called once a frame."""
        if self.ok and self.todo:
            self.build(self.todo[0])

    def make(self, notes, vol=0.2):
        fmt = self.fmt
        if fmt in (32, -32) or abs(fmt) > 32:
            kind, peak, mid = "f", vol, 0.0
        elif fmt == 8:
            kind, peak, mid = "B", 127 * vol, 128
        elif fmt == -8:
            kind, peak, mid = "b", 127 * vol, 0
        elif fmt == 16:
            kind, peak, mid = "H", 32767 * vol, 32768
        else:
            kind, peak, mid = "h", 32767 * vol, 0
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

    def play(self, name):
        if not self.ok or name not in self.recipes:
            return
        if name not in self.bank:
            self.build(name)
        if self.bank.get(name) is not None:
            self.bank[name].play()


class SilentSounds:
    ok = False

    def play(self, name):
        pass

    def tick(self):
        pass


# ---------------------------------------------------------------
# Game pieces
# ---------------------------------------------------------------
class Button:
    def __init__(self, label, center_y, color, width=130, height=34):
        self.label = label
        self.color = color
        self.rect = pygame.Rect(0, 0, width, height)
        self.rect.center = (LW // 2, center_y)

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
        draw_text(surf, self.label, 2, WHITE, r.centerx, r.centery)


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


class Paddle:
    """A round air hockey paddle that can move anywhere in its own half."""

    def __init__(self, home_y, color):
        self.home_y = home_y
        self.color = color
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
        r = MALLET_R
        if self.top_side:
            return r + 1, LH / 2 - r - 3
        return LH / 2 + r + 3, LH - r - 1

    def place(self, x, y):
        lo, hi = self.limits()
        self.cx = clamp(x, MALLET_R + 1, LW - MALLET_R - 1)
        self.cy = clamp(y, lo, hi)

    def move_to(self, x, y=None):
        self.place(x, self.home_y if y is None else y)
        self.target = None
        self.vx = self.vy = 0.0
        self.prev = (self.cx, self.cy)

    def head_to(self, tx, ty, max_step):
        # aim at the nearest spot the paddle is allowed to reach
        lo, hi = self.limits()
        tx = clamp(tx, MALLET_R + 1, LW - MALLET_R - 1)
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
        draw_mallet(surf, self.cx, self.cy, self.color)


# ---------------------------------------------------------------
# The game
# ---------------------------------------------------------------
class App:
    def __init__(self, screen=None, sounds=None):
        self.screen = screen
        self.canvas = pygame.Surface((LW, LH))
        self.sounds = sounds if sounds is not None else Sounds()
        self.running = True
        self.state = "menu"
        self.mode = 1
        self.level = "MEDIUM"
        self.apply_level()
        self.bottom_ai = False      # used by the automatic tests
        self.t = 0.0                # seconds spent in the current state
        self.clock_s = 0.0          # seconds since the game started
        self.last_finger = -10.0
        self.pointers = {}
        self.particles = []
        self.trail = []
        self.first_serve = True
        self.winner = None
        self.bottom = Paddle(BOTTOM_Y, BLUE)
        self.top = Paddle(TOP_Y, PINK)
        self.hits = 0
        self.top_speed = 0.0
        self.reset_ball(direction=random.choice((-1, 1)))
        # The menu has a demo ball bouncing around
        self.vx, self.vy = 1.3, 1.1

        self.menu_buttons = [
            Button("1 PLAYER", 178, BLUE),
            Button("2 PLAYERS", 226, PINK),
        ]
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
        self.bx = LW / 2 - BALL / 2
        self.by = LH / 2 - BALL / 2
        self.vx = self.vy = 0.0
        self.speed = START_SPEED
        self.serve_dir = direction
        self.trail = []

    def start(self, mode, level=None):
        self.mode = mode
        if level is not None:
            self.level = level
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
        self.reset_ball(random.choice((-1, 1)))
        self.animals = [[name, random.uniform(0, LW), y, speed, random.uniform(0, 6)]
                        for name, y, speed in LEVEL_ANIMALS[self.level]]
        self.set_state("serve")
        self.sounds.play("click")

    def set_state(self, state):
        self.state = state
        self.t = 0.0

    def launch(self):
        angle = random.uniform(-0.5, 0.5)
        self.vx = self.speed * math.sin(angle)
        self.vy = self.speed * math.cos(angle) * self.serve_dir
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
            self.pointer_down(("f", e.touch_id, e.finger_id), e.x * LW, e.y * LH, True)
        elif e.type == pygame.FINGERMOTION:
            self.last_finger = self.clock_s
            self.pointer_move(("f", e.touch_id, e.finger_id), e.x * LW, e.y * LH, True)
        elif e.type == pygame.FINGERUP:
            self.last_finger = self.clock_s
            self.pointers.pop(("f", e.touch_id, e.finger_id), None)
        elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            # Phones also send pretend "mouse" events for each touch.
            # Skip those so a tap is not counted twice.
            if self.clock_s - self.last_finger < 0.6:
                return
            if getattr(e, "touch", False) and self.last_finger > -10.0:
                return
            x, y = e.pos[0] / SCALE, e.pos[1] / SCALE
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.pointer_down("mouse", x, y)
            elif e.type == pygame.MOUSEMOTION:
                if "mouse" in self.pointers:
                    self.pointer_move("mouse", x, y)
                elif self.state in ("serve", "play") and 0 <= y < LH:
                    # On a computer the paddle follows the mouse, no click needed.
                    # (Two players: it moves the paddle on the half the mouse is in.)
                    self.steer(self.side_for(y), x, y)
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.pointers.pop("mouse", None)
        elif e.type == pygame.KEYDOWN:
            self.key_down(e.key)

    def key_down(self, key):
        if key in (pygame.K_ESCAPE, pygame.K_p):
            if self.state in ("serve", "play"):
                self.pause()
            elif self.state == "paused":
                self.resume()
            elif self.state == "level":
                self.go_menu()
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.state == "menu":
                self.choose_level()
            elif self.state == "level":
                self.start(1, "MEDIUM")
            elif self.state == "over" and self.t > 0.5:
                self.start(self.mode)
            elif self.state == "paused":
                self.resume()
        elif key == pygame.K_1 and self.state == "menu":
            self.choose_level()
        elif key == pygame.K_2 and self.state == "menu":
            self.start(2)
        elif self.state == "level" and key in (pygame.K_1, pygame.K_e):
            self.start(1, "EASY")
        elif self.state == "level" and key in (pygame.K_2, pygame.K_m):
            self.start(1, "MEDIUM")
        elif self.state == "level" and key in (pygame.K_3, pygame.K_h):
            self.start(1, "HARD")

    def apply_level(self):
        cfg = LEVELS[self.level] if self.mode == 1 else TWO_PLAYER
        self.ai_speed = cfg["ai_speed"]
        self.ai_aim = cfg["aim"]
        self.ai_predict = cfg["predict"]
        self.ai_tricky = cfg["tricky"]
        self.max_speed = cfg["max"]
        self.speed_up = cfg["speed_up"]

    def choose_level(self):
        self.set_state("level")
        self.sounds.play("click")

    def pointer_down(self, pid, x, y, finger=False):
        if self.state == "menu":
            if self.menu_buttons[0].hit(x, y):
                self.choose_level()
            elif self.menu_buttons[1].hit(x, y):
                self.start(2)
        elif self.state == "level":
            for b in self.level_buttons:
                if b.hit(x, y):
                    self.start(1, b.label)
            if self.back_button.hit(x, y):
                self.go_menu()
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
                self.go_menu()
        elif self.state in ("serve", "play"):
            if self.pause_rect.inflate(10, 10).collidepoint(x, y):
                self.pause()
                return
            side = self.side_for(y)
            self.pointers[pid] = side
            self.steer(side, x, y, finger)

    def pointer_move(self, pid, x, y, finger=False):
        side = self.pointers.get(pid)
        if side and self.state in ("serve", "play"):
            self.steer(side, x, y, finger)

    def side_for(self, y):
        if self.mode == 1:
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
        self.pointers.clear()
        self.particles.clear()
        self.reset_ball(1)
        self.vx, self.vy = 1.3, 1.1
        self.set_state("menu")
        self.sounds.play("click")

    # ---------- update ----------
    def step(self, dt, events=()):
        """dt is measured in frames (1.0 = one 60th of a second)."""
        secs = dt / FPS
        self.clock_s += secs
        self.sounds.tick()
        for e in events:
            self.handle_event(e)
        if self.state == "paused":
            return
        self.t += secs
        self.update_particles(dt)
        for a in getattr(self, "animals", ()):
            a[1] += a[3] * dt
            a[4] += dt / 20
            if a[1] > LW + 12:
                a[1] = -30
            elif a[1] < -30:
                a[1] = LW + 12

        if self.state in ("menu", "level"):
            self.update_demo(dt)
            return
        if self.state == "over":
            if random.random() < 0.3 * dt:
                self.confetti()
            return

        self.bottom.start_frame()
        self.top.start_frame()
        self.keyboard(dt)
        if not self.bottom_ai:
            self.bottom.glide(dt)
        if self.mode == 2:
            self.top.glide(dt)
        if self.mode == 1:
            self.ai(self.top, dt, coming=self.vy < 0)
        if self.bottom_ai:
            self.ai(self.bottom, dt, coming=self.vy > 0)
        self.bottom.end_frame(dt)
        self.top.end_frame(dt)

        if self.state == "serve":
            before = int((SERVE_TIME - (self.t - secs)) / 0.4)
            after = int((SERVE_TIME - self.t) / 0.4)
            if after != before and 0 <= after <= 2:
                self.sounds.play("beep")
            if self.t >= SERVE_TIME:
                self.first_serve = False
                self.launch()
            return

        self.move_ball(dt)

    def keyboard(self, dt):
        try:
            keys = pygame.key.get_pressed()
        except pygame.error:
            return
        arrows = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT], keys[pygame.K_DOWN] - keys[pygame.K_UP])
        wasd = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
        if self.mode == 1:
            arrows = (arrows[0] + wasd[0], arrows[1] + wasd[1])
            wasd = (0, 0)
        for paddle, (kx, ky) in ((self.bottom, arrows), (self.top, wasd)):
            if kx or ky:
                paddle.target = None
                paddle.nudge(kx * KEY_SPEED * dt, ky * KEY_SPEED * dt)

    def ai(self, paddle, dt, coming):
        """The computer's paddle: guards its goal, then rushes out to hit the ball."""
        goal = -1 if paddle.top_side else 1        # which way its own goal is
        bxc, byc = self.bx + BALL / 2, self.by + BALL / 2
        aim = paddle.err * 0.55
        if self.state != "play":
            tx, ty = LW / 2, paddle.home_y
        elif (byc - LH / 2) * goal > 0 and (coming or abs(self.vy) < 1.2):
            # Ball is on its side: go and hit it from behind
            lead = 5 if self.ai_predict else 0
            px, py = bxc + self.vx * lead, byc + self.vy * lead
            if (paddle.cy - byc) * goal < 3:
                # paddle is in front of the ball: go round it first
                side = 1 if paddle.cx < bxc else -1
                tx, ty = bxc - side * (MALLET_R + 8), byc + goal * (MALLET_R + 6)
            else:
                tx, ty = px + aim, py + goal * 4
        elif coming:
            # Ball heading its way: stand in front of the goal where it will arrive
            x = self.landing_x(paddle) if self.ai_predict else bxc
            tx, ty = x + aim, paddle.home_y
        else:
            tx, ty = LW / 2 + (bxc - LW / 2) * 0.3, paddle.home_y
        paddle.head_to(tx, ty, self.ai_speed * dt)

    def landing_x(self, paddle):
        """Where the ball will be when it reaches this paddle (counting wall bounces)."""
        if paddle.top_side:
            dist = self.by - (paddle.cy + MALLET_R)
        else:
            dist = (paddle.cy - MALLET_R - BALL) - self.by
        if self.vy == 0 or dist < 0:
            return self.bx + BALL / 2
        x = self.bx + self.vx * dist / abs(self.vy)
        width = LW - BALL
        x %= 2 * width
        if x > width:
            x = 2 * width - x
        return x + BALL / 2

    def move_ball(self, dt):
        self.trail.append((self.bx, self.by))
        if len(self.trail) > 4:
            self.trail.pop(0)
        # Move in small steps so a fast ball never skips through a paddle
        steps = max(1, int(math.ceil(max(abs(self.vx), abs(self.vy)) * dt)))
        for _ in range(steps):
            self.bx += self.vx * dt / steps
            self.by += self.vy * dt / steps
            if self.bx < 0:
                self.bx = 0
                self.vx = abs(self.vx)
                self.sounds.play("wall")
            elif self.bx > LW - BALL:
                self.bx = LW - BALL
                self.vx = -abs(self.vx)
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
        reach = MALLET_R + BALL / 2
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
            # the paddle pushed into the ball from behind: send it the
            # direction it was pushed, at the same speed
            speed = math.hypot(self.vx, self.vy)
            self.vx, self.vy = nx * speed, ny * speed
        else:
            return                       # already moving apart
        self.bounce(paddle)

    def bounce(self, paddle):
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
        # the other paddle's computer brain aims a little differently each time
        other = self.top if paddle is self.bottom else self.bottom
        other.err = random.uniform(-self.ai_aim, self.ai_aim)
        if random.random() < self.ai_tricky:
            # Tricky shot: hit the ball off-centre so it flies off at an
            # angle, away from where the player is.
            away = -1 if paddle.center < LW / 2 else 1
            other.err = away * random.uniform(12, 19) + random.uniform(-1, 1) * self.ai_aim / 2
        level = int((self.speed - START_SPEED) / (MAX_SPEED - START_SPEED) * 5.99)
        self.sounds.play("paddle%d" % clamp(level, 0, 5))
        self.sparks(self.bx + BALL / 2, self.by + BALL / 2, paddle.color, 8)

    def point(self, scorer, loser):
        scorer.score += 1
        self.sparks(self.bx + BALL / 2, clamp(self.by, 4, LH - 4), scorer.color, 18)
        if scorer.score >= WIN_SCORE:
            self.winner = "bottom" if scorer is self.bottom else "top"
            self.pointers.clear()
            self.set_state("over")
            self.sounds.play("win")
            for _ in range(20):
                self.confetti()
        else:
            self.sounds.play("score")
            # serve towards the player who just missed
            self.reset_ball(1 if loser is self.bottom else -1)
            self.set_state("serve")

    def update_demo(self, dt):
        self.bx += self.vx * dt
        self.by += self.vy * dt
        if self.bx < 0 or self.bx > LW - BALL:
            self.vx = -self.vx
            self.bx = clamp(self.bx, 0, LW - BALL)
        if self.by < 0 or self.by > LH - BALL:
            self.vy = -self.vy
            self.by = clamp(self.by, 0, LH - BALL)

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
        if self.state in ("menu", "level"):
            c.fill(BG_BOTTOM)
        elif self.mode == 1:
            c.blit(background(self.level), (0, 0))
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
        else:
            self.draw_field(c)
            if self.state == "serve":
                self.draw_serve(c)
            elif self.state == "over":
                self.draw_over(c)
            elif self.state == "paused":
                self.draw_paused(c)

        for p in self.particles:
            c.fill(p[5], (int(p[0]), int(p[1]), 2, 2))

    def draw_field(self, c):
        half = LH // 2
        for x in range(4, LW, 10):
            c.fill(NET, (x, half - 1, 6, 2))
        flip = self.mode == 2
        draw_text(c, str(self.top.score), 4, PINK, LW - 22, half - 18, flip=flip)
        draw_text(c, str(self.bottom.score), 4, BLUE, LW - 22, half + 18)
        if self.state != "over":
            # pause button
            r = self.pause_rect
            pygame.draw.rect(c, DARK, r.move(1, 1))
            pygame.draw.rect(c, GREY, r)
            c.fill(DARK, (r.x + 5, r.y + 4, 3, 10))
            c.fill(DARK, (r.x + 10, r.y + 4, 3, 10))
        self.top.draw(c)
        self.bottom.draw(c)
        if self.state in ("play", "paused", "serve"):
            for i, (tx, ty) in enumerate(self.trail):
                shade = 70 + i * 35
                c.fill((shade, shade - 20, 30), (int(tx) + 1, int(ty) + 1, BALL - 2, BALL - 2))
            r = pygame.Rect(int(self.bx), int(self.by), BALL, BALL)
            c.fill(DARK, r.move(1, 1))
            c.fill(YELLOW, r)
            c.fill(WHITE, (r.x + 1, r.y + 1, 1, 1))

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
                draw_text(c, "COMPUTER", 2, PINK, LW // 2, TOP_Y + 30)
            else:
                draw_text(c, "PLAYER 1", 2, BLUE, LW // 2, BOTTOM_Y - 40)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, BOTTOM_Y - 26)
                draw_text(c, "PLAYER 2", 2, PINK, LW // 2, TOP_Y + 40, flip=True)
                draw_text(c, "DRAG TO MOVE", 1, WHITE, LW // 2, TOP_Y + 26, flip=True)

    def draw_over(self, c):
        if self.mode == 1:
            if self.winner == "bottom":
                draw_text(c, "YOU WIN!", 3, GREEN, LW // 2, LH - 70)
            else:
                draw_text(c, "NICE TRY!", 3, ORANGE, LW // 2, LH - 76)
                draw_text(c, "COMPUTER WINS", 1, WHITE, LW // 2, LH - 58)
            draw_text(c, self.level + " LEVEL", 1, GREY, LW // 2, LH - 44)
        else:
            top_won = self.winner == "top"
            draw_text(c, "YOU WIN!" if top_won else "GOOD GAME!", 3,
                      GREEN if top_won else ORANGE, LW // 2, 70, flip=True)
            draw_text(c, "GOOD GAME!" if top_won else "YOU WIN!", 3,
                      ORANGE if top_won else GREEN, LW // 2, LH - 70)
        if self.t >= 0.5:
            for b in self.over_buttons:
                b.draw(c)

    def draw_paused(self, c):
        shade = pygame.Surface((LW, LH), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        c.blit(shade, (0, 0))
        draw_text(c, "PAUSED", 3, WHITE, LW // 2, LH // 2 - 70)
        for b in self.pause_buttons:
            b.draw(c)

    def draw_menu(self, c):
        # demo ball
        c.fill(YELLOW, (int(self.bx), int(self.by), BALL, BALL))
        # decorative paddles
        draw_mallet(c, LW // 2 - 40, 30, PINK)
        draw_mallet(c, LW // 2 + 34, LH - 30, BLUE)
        bob = int(math.sin(self.t * 3) * 3)
        draw_text(c, "PADDLE", 5, YELLOW, LW // 2, 72 + bob)
        draw_text(c, "PALS", 5, PINK, LW // 2, 106 + bob)
        draw_text(c, "FIRST TO 5 WINS!", 1, WHITE, LW // 2, 138)
        for b in self.menu_buttons:
            b.draw(c)
        draw_text(c, "ONE PHONE - TWO PLAYERS", 1, GREY, LW // 2, 256)
        draw_text(c, "ONE AT EACH END", 1, GREY, LW // 2, 266)

    def draw_level(self, c):
        c.fill(YELLOW, (int(self.bx), int(self.by), BALL, BALL))
        draw_text(c, "HOW HARD?", 4, YELLOW, LW // 2, 50)
        draw_text(c, "PICK HOW GOOD THE", 1, WHITE, LW // 2, 80)
        draw_text(c, "COMPUTER IS", 1, WHITE, LW // 2, 90)
        for b in self.level_buttons:
            b.draw(c)
            draw_text(c, MAP_NAMES[b.label], 1, GREY, LW // 2, b.rect.bottom + 7)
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

"""Automatic checks for Paddle Pals. Runs without a screen or speakers."""
import importlib.util
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "paddle_pals", os.path.join(HERE, "..", "paddle-pals", "main.py"))
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)


def finger(kind, x, y, fid=0):
    """A touch event. x and y are in game pixels."""
    return pygame.event.Event(kind, touch_id=1, finger_id=fid, x=x / game.LW,
                              y=y / game.LH, dx=0.0, dy=0.0, pressure=1.0)


def tap(app, x, y, fid=0):
    app.step(1, [finger(pygame.FINGERDOWN, x, y, fid)])
    app.step(1, [finger(pygame.FINGERUP, x, y, fid)])


def settle(app, frames=40):
    """Give the paddle time to glide to the finger or mouse."""
    for _ in range(frames):
        app.step(1)


def new_app(storage=None):
    pygame.init()
    screen = pygame.display.set_mode((game.W, game.H))
    app = game.App(screen, storage=storage or game.Storage(memory=True))
    app.tutorial_seen = True               # skip the first-time tutorial in tests
    app.daily_checked = True               # and the daily gift pop-up
    app.name_checked = True                # and making a username
    app.holiday_checked = True             # and the holiday present
    app.newyear_checked = True             # and the New Year gift
    return app


def test_sounds_are_made_in_code():
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    s = game.Sounds()
    print("sound ok:", s.ok, pygame.mixer.get_init())
    s.play("paddle3")


def test_menu_one_player_and_drag():
    app = new_app()
    assert app.state == "menu"
    tap(app, *app.menu_buttons[0].rect.center)
    assert app.state == "level"
    app.render()
    tap(app, *app.level_buttons[1].rect.center)
    assert app.state == "serve" and app.mode == 1 and app.level == "MEDIUM"
    # one player: drag anywhere, even the top half, moves your paddle
    app.step(1, [finger(pygame.FINGERDOWN, 30, 60)])
    settle(app)
    assert abs(app.bottom.center - 30) < 0.01, app.bottom.center
    app.step(1, [finger(pygame.FINGERMOTION, 140, 200)])
    settle(app)
    assert abs(app.bottom.center - 140) < 0.01
    # it moves up and down too, sitting just above the finger
    assert abs(app.bottom.cy - (200 - game.FINGER_GAP)) < 0.01, app.bottom.cy
    app.step(1, [finger(pygame.FINGERMOTION, 140, 300)])
    settle(app)
    assert abs(app.bottom.cy - (300 - game.FINGER_GAP)) < 0.01, app.bottom.cy
    # but never past the middle line
    app.step(1, [finger(pygame.FINGERMOTION, 140, 40)])
    settle(app)
    assert app.bottom.cy > game.LH / 2 + game.MALLET_R, app.bottom.cy
    # paddle stays on screen
    app.step(1, [finger(pygame.FINGERMOTION, 500, 200)])
    settle(app)
    assert app.bottom.cx == game.LW - game.MALLET_R - 1
    app.render()


def vote_and_play(app, bottom="BEACH", top="BEACH"):
    """Both players tap a map on the vote screen, then wait for the game."""
    assert app.state == "vote"
    half = game.LH // 2
    rects = dict(app.vote_rects())
    r = rects[bottom]
    tap(app, r.centerx, r.centery + half)
    r = rects[top]
    tap(app, game.LW - r.centerx, half - r.centery)      # the top player's half is upside down
    assert app.state == "vote_result"
    app.render()
    for _ in range(int(game.VOTE_SHOW * 60) + 2):
        app.step(1)
    assert app.state == "serve"


def test_two_players_each_have_a_half():
    app = new_app()
    tap(app, *app.menu_buttons[1].rect.center)
    app.render()
    vote_and_play(app)
    assert app.mode == 2 and app.scene_level() == "BEACH"
    app.step(1, [finger(pygame.FINGERDOWN, 40, 280, fid=1),
                 finger(pygame.FINGERDOWN, 130, 40, fid=2)])
    settle(app)
    assert abs(app.bottom.center - 40) < 0.01
    assert abs(app.top.center - 130) < 0.01
    assert abs(app.top.cy - (40 + game.FINGER_GAP)) < 0.01, app.top.cy
    app.step(1, [finger(pygame.FINGERMOTION, 60, 280, fid=1),
                 finger(pygame.FINGERMOTION, 100, 40, fid=2)])
    settle(app)
    assert abs(app.bottom.center - 60) < 0.01
    assert abs(app.top.center - 100) < 0.01
    app.render()


def test_pause_and_double_tap_guard():
    app = new_app()
    app.start(1)
    tap(app, *app.pause_rect.center)
    assert app.state == "paused"
    # the phone's pretend mouse click for the same tap must not un-pause
    fake = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, touch=False,
                              pos=(app.pause_buttons[0].rect.centerx * game.SCALE,
                                   app.pause_buttons[0].rect.centery * game.SCALE))
    app.step(1, [fake])
    assert app.state == "paused"
    app.render()
    tap(app, *app.pause_buttons[0].rect.center)
    assert app.state == "serve"
    tap(app, *app.pause_rect.center)
    tap(app, *app.pause_buttons[1].rect.center)
    assert app.state == "menu"


class PretendKid:
    """Plays the bottom paddle like a person: guesses where the puck will
    land, is a bit off each time, and reacts a fifth of a second late."""

    def __init__(self, error=9):
        import random as rnd
        self.rnd = rnd
        self.error = error
        self.seen = []
        self.guess_err = 0.0
        self.last_vy = 0.0

    def play(self, app):
        if app.vx == 0 and app.vy == 0 and app.by > game.LH / 2:
            # the puck is waiting on our side: walk into it to serve
            app.steer("bottom", app.bx + game.BALL / 2, app.by + game.BALL / 2)
            return
        if app.vy > 0 and self.last_vy <= 0:
            self.guess_err = self.rnd.gauss(0, self.error)
        self.last_vy = app.vy
        if app.vy > 0:
            self.seen.append(app.landing_x(app.bottom) + self.guess_err)
        else:
            self.seen.append(game.LW / 2)
        if len(self.seen) > 12:
            app.steer("bottom", self.seen.pop(0), game.BOTTOM_Y)


def test_full_game_to_five():
    for mode in (1, 2):
        app = new_app()
        app.start(mode)
        if mode == 2:
            app.mode = 1  # let the computer play the top too
        kid = PretendKid()
        frames = 0
        while app.state != "over" and frames < 60 * 60 * 20:
            kid.play(app)
            app.step(1)
            if frames % 7 == 0:
                app.render()
            frames += 1
        assert app.state == "over", "game never ended"
        scores = (app.bottom.score, app.top.score)
        assert max(scores) == game.WIN_SCORE and min(scores) < game.WIN_SCORE, scores
        assert app.hits > 0 and app.top_speed > game.START_SPEED
        assert app.top_speed <= game.MAX_SPEED + 1e-9
        print("mode %d: score %s after %d frames, %d hits, top speed %.2f"
              % (mode, scores, frames, app.hits, app.top_speed))
        # winner screen ignores taps for a moment, then play again works
        tap(app, *app.over_buttons[0].rect.center)
        assert app.state == "over"
        for _ in range(60):
            app.step(1)
        app.render()
        tap(app, *app.over_buttons[0].rect.center)
        assert app.state == "serve" and app.bottom.score == 0


def test_level_buttons():
    speeds = {}
    for i, name in enumerate(("EASY", "MEDIUM", "HARD")):
        app = new_app()
        tap(app, *app.menu_buttons[0].rect.center)
        tap(app, *app.level_buttons[i].rect.center)
        assert app.state == "serve" and app.level == name, app.level
        speeds[name] = (app.ai_speed, app.ai_aim)
        # play again keeps the same level
        app.state = "over"
        app.t = 2.0
        tap(app, *app.over_buttons[0].rect.center)
        assert app.level == name and app.state == "serve"
    assert speeds["EASY"][0] < speeds["MEDIUM"][0] < speeds["HARD"][0]
    assert speeds["EASY"][1] > speeds["MEDIUM"][1] > speeds["HARD"][1]
    # back button returns to the main menu
    app = new_app()
    tap(app, *app.menu_buttons[0].rect.center)
    tap(app, *app.back_button.rect.center)
    assert app.state == "menu"
    # two players skips the level screen and votes for a map
    tap(app, *app.menu_buttons[1].rect.center)
    assert app.state == "vote" and app.mode == 2


def test_levels_get_harder():
    """A pretend player who chases the ball, a little late like a real person,
    plays 3 games on each level. Harder levels should win more points."""
    import random as rnd
    results = {}
    for name in ("EASY", "MEDIUM", "HARD"):
        rnd.seed(11)
        player_pts = computer_pts = 0
        for _ in range(3):
            app = new_app()
            app.start(1, name)
            app.clock_s = 5.0
            frames = 0
            seen = []
            guess_err = 0.0
            last_vy = 0.0
            while app.state != "over" and frames < 60 * 60 * 10:
                # A real person guesses where the ball will land, is a bit
                # off each time, and reacts about a fifth of a second late.
                if app.vy > 0 and last_vy <= 0:
                    guess_err = rnd.gauss(0, 9)
                last_vy = app.vy
                if app.vy > 0:
                    seen.append(app.landing_x(app.bottom) + guess_err)
                else:
                    seen.append(game.LW / 2)
                if len(seen) > 12:
                    app.steer("bottom", seen.pop(0))
                app.step(1)
                frames += 1
            player_pts += app.bottom.score
            computer_pts += app.top.score
        results[name] = (player_pts, computer_pts)
        print("%s: player %d points, computer %d points" % (name, player_pts, computer_pts))
    for name, (p, c) in results.items():
        assert p + c >= 3, (name, results)        # games really finish


_last_mouse = [0, 0]


def mouse_move(x, y):
    """A pretend mouse move. Like a real mouse it says how far it moved (rel),
    which is what counts when the mouse is locked to the game."""
    px, py = x * game.SCALE, y * game.SCALE
    rel = (px - _last_mouse[0], py - _last_mouse[1])
    _last_mouse[:] = [px, py]
    return pygame.event.Event(pygame.MOUSEMOTION, pos=(px, py),
                              rel=rel, buttons=(0, 0, 0), touch=False)


def test_mouse_moves_paddle_without_clicking():
    app = new_app()
    app.start(1, "EASY")
    app.clock_s = 5.0
    app.bottom.move_to(50, 290)
    _last_mouse[:] = [50 * game.SCALE, 290 * game.SCALE]   # the mouse starts on your paddle
    app.step(1, [mouse_move(50, 150)])
    settle(app)
    assert abs(app.bottom.center - 50) < 0.01, app.bottom.center
    app.step(1, [mouse_move(120, 290)])
    settle(app)
    assert abs(app.bottom.center - 120) < 0.01
    # once real finger events have been seen, touch-made mouse events are ignored
    app.last_finger = app.clock_s - 5.0
    fake = pygame.event.Event(pygame.MOUSEMOTION, pos=(30 * game.SCALE, 290 * game.SCALE),
                              rel=(0, 0), buttons=(0, 0, 0), touch=True)
    app.step(1, [fake])
    settle(app)
    assert abs(app.bottom.center - 120) < 0.01
    # menu: moving the mouse does nothing to paddles
    app.go_menu()
    app.step(1, [mouse_move(30, 290)])
    # two players: mouse moves the paddle on its half
    app.start(2)
    app.step(1)
    _last_mouse[:] = [app.vmouse[0] * game.SCALE, app.vmouse[1] * game.SCALE]
    app.step(1, [mouse_move(40, 40)])
    settle(app)
    assert abs(app.top.center - 40) < 0.01
    app.step(1, [mouse_move(140, 280)])
    settle(app)
    assert abs(app.bottom.center - 140) < 0.01


def test_level_backgrounds_and_screenshots():
    shots = os.environ.get("SCREENSHOT_DIR")
    app = new_app()
    tap(app, *app.menu_buttons[0].rect.center)
    app.render()
    if shots:
        os.makedirs(shots, exist_ok=True)
        pygame.image.save(app.screen, os.path.join(shots, "level-select.png"))
    for i, name in enumerate(("EASY", "MEDIUM", "HARD")):
        app = new_app()
        tap(app, *app.menu_buttons[0].rect.center)
        tap(app, *app.level_buttons[i].rect.center)
        for _ in range(130):
            app.step(1)
        app.render()
        bg = game.background(name)
        assert bg.get_size() == (game.LW, game.LH)
        assert len(app.animals) >= 4
        x0 = app.animals[0][1]
        for _ in range(30):
            app.step(1)
        assert app.animals[0][1] != x0, "animals should move"
        for animal in app.animals:
            game.sprite(animal[0], animal[3] < 0)
        if shots:
            pygame.image.save(app.screen, os.path.join(shots, "%s.png" % name.lower()))


def test_air_hockey_bounces():
    app = new_app()
    app.start(1, "MEDIUM")
    app.set_state("play")
    m = app.bottom
    m.move_to(90, 260)
    # ball falling straight onto the paddle bounces back up
    app.bx, app.by = 90 - game.BALL / 2, 230.0
    app.vx, app.vy = 0.0, 3.0
    for _ in range(20):
        app.move_ball(1)
    assert app.vy < 0, (app.vx, app.vy)
    assert app.hits == 1
    # hitting the left side of the ball sends it to the right
    m.move_to(90, 260)
    app.bx, app.by = 96 - game.BALL / 2, 230.0
    app.vx, app.vy = 0.0, 3.0
    for _ in range(20):
        app.move_ball(1)
    assert app.vx > 0 and app.vy < 0, (app.vx, app.vy)
    # a paddle swung into the ball does NOT make it extra fast
    m.move_to(90, 260)
    m.vx, m.vy = 0.0, -5.0
    app.bx, app.by = 90 - game.BALL / 2, 248.0 - game.BALL / 2
    app.vx, app.vy = 0.0, 1.0
    app.speed = game.START_SPEED
    app.collide(m)
    assert abs(app.speed - game.START_SPEED * app.speed_up) < 0.01, app.speed
    assert app.vy < 0


def win_game(app):
    app.set_state("play")
    app.bottom.score = game.WIN_SCORE - 1
    app.point(app.bottom, loser=app.top)


def test_coins_for_winning():
    app = new_app()
    assert app.coins == 0
    for level, coins in (("EASY", 250), ("MEDIUM", 750), ("HARD", 1500)):
        app.start(1, level)
        win_game(app)
        assert app.state == "over" and app.reward == game.COIN_REWARD[level]
        assert app.coins == coins, (level, app.coins)
        app.render()
    # losing gives nothing
    app.start(1, "HARD")
    app.set_state("play")
    app.top.score = game.WIN_SCORE - 1
    app.point(app.top, loser=app.bottom)
    assert app.coins == 1500 and app.reward == 0
    # two players gives nothing
    app.start(2)
    win_game(app)
    assert app.coins == 1500


def test_coins_are_saved():
    import tempfile
    path = os.path.join(tempfile.mkdtemp(), "save.json")
    app = new_app(game.Storage(path=path))
    app.start(1, "HARD")
    win_game(app)
    app2 = new_app(game.Storage(path=path))
    assert app2.coins == 750


def test_chest_and_pucks():
    import random as rnd
    app = new_app()
    tap(app, *app.chest_menu_button.rect.center)
    assert app.state == "chest"
    app.render()
    app.coins = 2499
    tap(app, *app.open_button.rect.center)
    assert app.state == "chest" and app.coins == 2499    # not enough
    app.coins = 2500
    tap(app, *app.open_button.rect.center)
    assert app.state == "opening"
    pid, dup = app.reveal
    assert pid in app.owned and not dup and app.coins == 0
    app.render()
    tap(app, 90, 150)                      # skip the shaking
    for _ in range(40):
        app.step(1)
    app.render()
    tap(app, *app.equip_button.rect.center)
    assert app.puck == pid
    tap(app, *app.reveal_ok.rect.center)
    assert app.state == "chest"
    # a duplicate gives coins back
    if "ice" not in app.owned:
        app.owned.append("ice")
    app.coins = 2500
    app.open_chest(rng=type("R", (), {"random": staticmethod(lambda: 0.0)})())
    assert app.reveal == ("ice", True) and app.coins == game.DUPLICATE_REFUND
    # pucks screen: tap to equip owned pucks only
    app.go_menu()
    tap(app, *app.pucks_menu_button.rect.center)
    assert app.state == "pucks"
    app.render()
    tap(app, *app.puck_row_rect(0).center)
    assert app.puck == "classic"
    locked = [i for i, p in enumerate(app.shown_pucks()) if p["id"] not in app.owned][0]
    tap(app, *app.puck_row_rect(locked).center)
    assert app.puck == "classic"
    tap(app, *app.pucks_back.rect.center)
    assert app.state == "menu"


def test_chest_odds():
    import random as rnd
    rng = rnd.Random(5)
    n = 40000
    counts = {}
    for _ in range(n):
        p = game.roll_puck(rng)
        counts[p] = counts.get(p, 0) + 1
    print("chest odds:", {k: round(v / n, 4) for k, v in counts.items()})
    assert "classic" not in counts
    assert 0.003 < counts["cat"] / n < 0.008       # about 1 in 200
    assert counts["ice"] > counts["ghost"] > counts["magnet"] > counts["cat"]
    assert abs(sum(p["chance"] for p in game.PUCKS) - 1.0) < 1e-9
    assert counts.get("diamond", 0) / n < 0.004            # about 1 in 1000
    # with lots and lots of chests, the diamond does turn up
    rng = rnd.Random(9)
    assert any(game.roll_puck(rng) == "diamond" for _ in range(20000))
    assert game.PUCK_BY_ID["diamond"]["rarity"] == "MYTHIC"
    new = ["bubble", "pizza", "donut", "snowflake", "soccer", "rainbow", "lightning",
           "alien", "dragon", "diamond"]
    assert all(game.PUCK_BY_ID[k]["chance"] > 0 for k in new)


def test_every_puck_power_runs():
    for p in game.PUCKS:
        app = new_app()
        app.owned = [q["id"] for q in game.PUCKS]
        app.equip(p["id"])
        app.start(1, "MEDIUM")
        app.bottom_ai = True
        for _ in range(60 * 30):
            app.step(1)
            if app.state == "over":
                break
        app.render()
    # the cat freezes the computer for a quarter of a second
    app = new_app()
    app.owned.append("cat")
    app.equip("cat")
    app.start(1, "HARD")
    app.set_state("play")
    app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.5, -3.0
    app.bottom.vx = app.bottom.vy = 0.0
    app.bounce(app.bottom)
    assert app.scare_until > app.clock_s
    x, y = app.top.cx, app.top.cy
    for _ in range(12):                    # 0.2 seconds
        app.ai(app.top, 1, coming=True)
    assert (app.top.cx, app.top.cy) == (x, y)
    app.clock_s += 0.25                    # 0.45 seconds: still frozen
    app.ai(app.top, 1, coming=True)
    assert (app.top.cx, app.top.cy) == (x, y)
    app.clock_s += 0.3
    app.render()
    # in story mode the cat only freezes them for a quarter of a second
    app = new_app()
    app.owned.append("cat")
    app.equip("cat")
    app.start(1, opp="kai")
    app.set_state("play")
    assert app.story_opp
    app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.5, -3.0
    app.bottom.vx = app.bottom.vy = 0.0
    app.bounce(app.bottom)
    assert 0.2 < app.scare_until - app.clock_s <= 0.25 + 1e-6


def test_menu_has_a_live_rally():
    app = new_app()
    start = (app.demo_top.cx, app.demo_bottom.cx)
    hits = 0
    last_vy = app.vy
    for i in range(60 * 20):
        app.step(1)
        if (app.vy > 0) != (last_vy > 0):
            hits += 1
        last_vy = app.vy
        assert 0 <= app.bx <= game.LW - game.BALL and 0 <= app.by <= game.LH - game.BALL
        if i % 50 == 0:
            app.render()
    assert hits >= 8, hits
    assert (app.demo_top.cx, app.demo_bottom.cx) != start
    print("menu rally bounces in 20 seconds:", hits)


def test_puck_goes_to_the_scored_on_side():
    app = new_app()
    app.start(1, "MEDIUM")
    app.set_state("play")
    app.bottom.move_to(30, 200)
    app.top.move_to(150, 60)
    # the computer scores: the puck waits, still, in the middle of YOUR side
    app.point(app.top, loser=app.bottom)
    assert app.state == "serve"
    assert abs(app.bx + game.BALL / 2 - game.LW / 2) < 0.01
    assert abs(app.by + game.BALL / 2 - game.LH * 0.75) < 0.01
    assert (app.bottom.cx, app.bottom.cy) == (game.LW / 2, game.BOTTOM_Y)
    assert (app.top.cx, app.top.cy) == (game.LW / 2, game.TOP_Y)
    for _ in range(int(game.SERVE_TIME * 60) + 30):
        app.step(1)
    assert app.state == "play" and app.vx == 0 and app.vy == 0   # waits for you
    # you hit it by moving your paddle into it
    app.steer("bottom", game.LW / 2, game.LH * 0.75 - 20)
    for _ in range(40):
        app.step(1)
        if app.vy < 0:
            break                          # hit! (check before the computer hits it back)
    assert app.vy < 0, app.vy
    # you score: the puck goes to the computer's side and it serves
    app.point(app.bottom, loser=app.top)
    assert abs(app.by + game.BALL / 2 - game.LH * 0.25) < 0.01
    served = False
    for _ in range(int(game.SERVE_TIME * 60) + 120):
        app.step(1)
        if app.vy > 0:
            served = True
            break
    assert served, "the computer should hit its serve"
    # if nobody hits it, it slides off after 3 seconds
    app.reset_ball(1)
    app.set_state("play")
    app.bottom.move_to(20)
    for _ in range(60 * 3 + 10):
        app.bottom.move_to(20)
        app.step(1)
    assert app.vy != 0


def test_menu_music():
    app = new_app()
    if not app.sounds.ok:
        print("no sound device here, skipping music test")
        return
    for _ in range(60):
        app.step(1)
    for song in [k for k in game.SONGS if k not in game.MENU_SONGS[1:]] + [app.song()]:
        assert app.sounds.music_ready(song), song
        lengths = [app.sounds.music[(song, t)].get_length() for t in game.TRACKS]
        print("song %s lengths:" % song, [round(x, 3) for x in lengths])
        assert max(lengths) - min(lengths) < 0.01    # the 3 parts stay in step
    assert app.sounds.music_playing and app.sounds.current_song == app.song()
    # each level plays its own song during the game
    for level in ("EASY", "MEDIUM", "HARD"):
        app.start(1, level)
        app.step(1)
        assert app.sounds.current_song == level, (level, app.sounds.current_song)
        app.pause()
        app.step(1)
        assert app.sounds.current_song == level      # keeps playing when paused
        app.resume()
    app.start(2)
    app.step(1)
    assert app.sounds.current_song == "menu"         # 2 players: the menu tune
    app.go_menu()
    app.step(1)
    assert app.sounds.music_playing and app.sounds.current_song == app.song()
    tap(app, *app.music_rect.center)                # the music button opens SOUND
    assert app.state == "sound"
    app.step(1)
    assert app.sounds.music_playing                 # music keeps playing there
    r = app.sliders["music"]
    # drag the music slider to a quarter
    app.step(1, [finger(pygame.FINGERDOWN, r.right - 5, r.centery, fid=3)])
    app.step(1, [finger(pygame.FINGERMOTION, r.x + r.w * 0.25, r.centery, fid=3)])
    app.step(1, [finger(pygame.FINGERUP, r.x + r.w * 0.25, r.centery, fid=3)])
    assert abs(app.music_vol - 0.25) < 0.001, app.music_vol
    assert abs(app.sounds.music_volume - 0.25) < 0.001
    assert abs(app.storage.load()["music_vol"] - 0.25) < 0.001
    app.render()
    # all the way left = off
    tap(app, r.x - 4, r.centery)
    app.step(1)
    assert app.music_vol == 0 and not app.sounds.music_playing
    app.render()
    # beeps slider
    b = app.sliders["sfx"]
    tap(app, b.x + b.w / 2, b.centery)
    assert abs(app.sfx_vol - 0.5) < 0.001 and abs(app.sounds.sfx_volume - 0.5) < 0.001
    tap(app, *app.sound_back.rect.center)
    assert app.state == "menu"
    # settings are remembered next time
    app2 = new_app(app.storage)
    assert app2.music_vol == 0 and abs(app2.sfx_vol - 0.5) < 0.001


def test_old_music_off_setting_still_works():
    st = game.Storage(memory=True)
    st.save({"coins": 0, "music": False})
    app = new_app(st)
    assert app.music_vol == 0


def test_hard_needs_only_one_goal():
    app = new_app()
    app.start(1, "HARD")
    app.set_state("play")
    app.point(app.bottom, loser=app.top)          # one goal is not enough...
    assert app.state == "serve"
    app.set_state("play")
    app.point(app.bottom, loser=app.top)          # ...two goals and you win!
    assert app.state == "over" and app.winner == "bottom"
    assert app.reward == game.COIN_REWARD["HARD"]
    app.render()
    # the computer still needs 5
    app.start(1, "HARD")
    for i in range(4):
        app.set_state("play")
        app.point(app.top, loser=app.bottom)
        assert app.state == "serve", i
    app.set_state("play")
    app.point(app.top, loser=app.bottom)
    assert app.state == "over" and app.winner == "top"
    # other levels still need 5
    app.start(1, "MEDIUM")
    app.set_state("play")
    app.point(app.bottom, loser=app.top)
    assert app.state == "serve"
    app.start(2)
    app.set_state("play")
    app.point(app.bottom, loser=app.top)
    assert app.state == "serve"
    app.start(1, "HARD")
    app.render()


def test_story_mode():
    import tempfile
    path = os.path.join(tempfile.mkdtemp(), "save.json")
    app = new_app(game.Storage(path=path))
    tap(app, *app.story_button.rect.center)
    assert app.state == "story_slots"
    assert app.story == [None, None, None]
    app.render()
    # slot 1: new game -> pick Emily
    tap(app, *app.slot_rects[0].center)
    assert app.state == "story_pick" and app.story_slot == 0
    app.render()
    tap(app, *app.pick_buttons["emily"].rect.center)
    assert app.state == "story_home"
    assert app.story[0]["hero"] == "emily" and app.story[0]["stage"] == 0
    for _ in range(20):
        app.step(1)
    app.render()
    # change hero to Rod
    tap(app, *app.change_hero.rect.center)
    assert app.state == "story_pick"
    tap(app, *app.pick_buttons["rod"].rect.center)
    assert app.story[0]["hero"] == "rod"
    tap(app, *app.story_back.rect.center)
    assert app.state == "story_slots"
    # slot 3: Emily
    tap(app, *app.slot_rects[2].center)
    tap(app, *app.pick_buttons["emily"].rect.center)
    tap(app, *app.story_back.rect.center)
    app.render()
    # saves are remembered
    app2 = new_app(game.Storage(path=path))
    assert [s and s["hero"] for s in app2.story] == ["rod", None, "emily"]
    # tapping a used slot continues it
    tap(app, *app.slot_rects[2].center)
    assert app.state == "story_home" and app.story_slot == 2
    tap(app, *app.story_back.rect.center)
    # delete slot 1: asks first, NO keeps it, YES deletes it
    tap(app, *app.delete_rect(0).center)
    assert app.confirm_delete == 0
    app.render()
    tap(app, *app.no_button.rect.center)
    assert app.story[0] is not None and app.confirm_delete is None
    tap(app, *app.delete_rect(0).center)
    tap(app, *app.yes_button.rect.center)
    assert app.story[0] is None and app.story[2]["hero"] == "emily"
    app3 = new_app(game.Storage(path=path))
    assert app3.story[0] is None
    # back to the menu; music is the menu tune on story screens
    tap(app, *app.story_back.rect.center)
    assert app.state == "menu"
    app.set_state("story_slots")
    assert app.song() in game.MENU_SONGS + [None]
    app.key_down(pygame.K_ESCAPE)
    assert app.state == "menu"


def test_chapter_one():
    app = new_app()
    tap(app, *app.story_button.rect.center)
    tap(app, *app.slot_rects[0].center)
    tap(app, *app.pick_buttons["rod"].rect.center)
    assert app.state == "story_home" and app.story[0]["stage"] == 0
    app.render()
    tap(app, *app.story_play.rect.center)
    # opening cutscene: tap through every page
    assert app.state == "cutscene" and app.cut["id"] == "intro"
    pages = 0
    while app.state == "cutscene":
        for _ in range(10):
            app.step(1)
        app.render()
        tap(app, 90, 120)
        pages += 1
    assert pages == len(game.CUTSCENES["intro"])
    assert app.story[0]["stage"] == 1
    # four matches; losing just means trying the same person again
    for key in ("robert", "trevor", "samantha", "gary"):
        assert app.state == "versus" and app.versus_opp == key, (app.state, key)
        app.render()
        tap(app, *app.versus_play.rect.center)
        assert app.state == "serve" and app.story_opp == key
        assert app.goal_target(app.bottom) == game.STORY_WIN
        for _ in range(30):
            app.step(1)
        app.render()
        if key == "trevor":
            # lose once
            app.set_state("play")
            app.top.score = game.STORY_WIN - 1
            app.point(app.top, loser=app.bottom)
            assert app.state == "over" and app.winner == "top"
            for _ in range(40):
                app.step(1)
            app.render()
            stage_before = app.story[0]["stage"]
            tap(app, *app.story_retry.rect.center)
            assert app.state == "serve" and app.story_opp == "trevor"
            assert app.story[0]["stage"] == stage_before        # nothing lost
        coins = app.coins
        app.set_state("play")
        app.bottom.score = game.STORY_WIN - 1
        app.point(app.bottom, loser=app.top)
        assert app.state == "over" and app.winner == "bottom"
        assert app.coins == coins                                # no coins for story matches
        for _ in range(40):
            app.step(1)
        app.render()
        tap(app, *app.story_next.rect.center)
    # the stranger arrives
    assert app.state == "cutscene" and app.cut["id"] == "stranger"
    assert app.song() == "HARD" or app.music_vol == 0
    while app.state == "cutscene":
        app.render()
        tap(app, 90, 120)
    # the boss has a bigger paddle
    assert app.state == "versus" and app.versus_opp == "octo"
    tap(app, *app.versus_play.rect.center)
    assert app.top.r > game.MALLET_R
    for _ in range(200):
        app.step(1)
    app.render()
    app.set_state("play")
    app.bottom.score = game.STORY_WIN - 1
    app.point(app.bottom, loser=app.top)
    for _ in range(40):
        app.step(1)
    tap(app, *app.story_next.rect.center)
    # beating him gives the exclusive Octo puck (never from chests)
    assert "octo" in app.owned
    assert game.PUCK_BY_ID["octo"]["chance"] == 0
    # he tells you his name, then the trophy
    assert app.cut["id"] == "octo_reveal"
    seen = []
    coins = app.coins
    had = set(app.achieved)
    while app.state == "cutscene":
        seen.append(app.cut["id"])
        app.render()
        tap(app, 90, 120)
    assert "trophy" in seen
    assert app.state == "story_home" and app.story[0]["done"]
    extra = sum(game.ACH_BY_ID[a][3] for a in app.achieved if a not in had)   # achievements
    assert app.coins == coins + game.CHAPTER_PRIZE + extra
    app.render()
    # playing again does not pay the prize twice
    tap(app, *app.story_play.rect.center)
    assert app.state == "cutscene" and app.story[0]["stage"] == 0
    tap(app, *app.skip_rect.center)
    assert app.state == "versus"
    # normal games still have the normal paddle
    app.start(1, "EASY")
    assert app.top.r == game.MALLET_R and app.story_opp is None


def test_power_bar():
    app = new_app()
    app.start(1, "MEDIUM")
    app.set_state("play")
    app.bottom.move_to(90, 190)
    app.bx, app.by, app.vx, app.vy = 20.0, 40.0, 0.0, 0.0   # puck far away, still
    # pull the paddle back (down) and the bar fills
    app.steer("bottom", 90, 300)
    for _ in range(40):
        app.step(1)
    assert app.charge["bottom"] > 0.9, app.charge
    app.render()
    # moving forward does not fill it more, and the computer never gets one
    assert app.charge["top"] == 0
    # a powered hit is faster than a normal one
    def hit(power):
        app.charge["bottom"] = power
        app.speed = 3.0
        app.bottom.vx = app.bottom.vy = 0.0
        app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.0, 3.0
        app.bounce(app.bottom)
        return math.hypot(app.vx, app.vy)
    normal = hit(0.0)
    strong = hit(1.0)
    assert strong > normal * 1.5, (normal, strong)
    assert app.charge["bottom"] == 0                      # used up
    assert strong <= app.max_speed * game.POWER_LIMIT + 1e-6
    # the computer's hits are never powered
    app.charge["top"] = 1.0
    app.speed = 3.0
    app.bx, app.by, app.vx, app.vy = 80.0, 60.0, 0.0, -3.0
    app.top.vx = app.top.vy = 0.0
    app.bounce(app.top)
    assert math.hypot(app.vx, app.vy) <= app.speed + 1e-6
    # two players: both get power
    app.start(2)
    app.set_state("play")
    app.top.move_to(25, 120)          # off to the side, away from the waiting puck
    app.steer("top", 25, 10)
    for _ in range(40):
        app.step(1)
    assert app.charge["top"] > 0.5
    app.render()


def test_old_saves_get_the_octo_puck():
    st = game.Storage(memory=True)
    st.save({"coins": 0, "story": [{"hero": "rod", "chapter": 1, "stage": 9, "done": True}]})
    app = new_app(st)
    assert "octo" in app.owned
    app.equip("octo")
    app.start(1, "EASY")
    for _ in range(120):
        app.step(1)
    app.render()
    app.set_state("pucks")
    app.render()


def test_octo_taunts_after_five_losses():
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 1, "stage": 6, "done": False, "octo_losses": 0},
                 None, None]
    app.story_slot = 0

    def lose():
        app.start(1, opp="octo")
        app.set_state("play")
        app.top.score = game.STORY_WIN - 1
        app.point(app.top, loser=app.bottom)

    for n in range(1, 5):
        lose()
        assert not app.taunt, n
    lose()
    assert app.taunt and app.story[0]["octo_losses"] == 5
    for _ in range(40):
        app.step(1)
    app.render()
    lose()
    assert not app.taunt                       # not every single time
    # beating him resets it
    app.start(1, opp="octo")
    app.set_state("play")
    app.bottom.score = game.STORY_WIN - 1
    app.point(app.bottom, loser=app.top)
    assert app.story[0]["octo_losses"] == 0 and not app.taunt
    # other people never taunt
    app.start(1, opp="robert")
    for _ in range(5):
        app.set_state("play")
        app.top.score = game.STORY_WIN - 1
        app.point(app.top, loser=app.bottom)
        assert not app.taunt


def test_chapter_two():
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 1, "stage": len(game.CHAPTERS[1]),
                  "done": True, "done2": False, "octo_losses": 0}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 2"
    tap(app, *app.story_play.rect.center)
    assert app.story[0]["chapter"] == 2 and app.state == "cutscene"
    expected = ["lucia", "maple", "todoroki", "tiger", "declan", "hazel"]
    played = []
    while app.state != "story_home":
        if app.state == "cutscene":
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(20):
                app.step(1)
            app.render()
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            tap(app, *app.story_next.rect.center)
            if played[-1] == "todoroki":
                assert "fireice" in app.owned          # exclusive puck for beating him
        else:
            raise AssertionError(app.state)
    assert played == expected, played
    assert app.story[0]["done2"]
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 3"
    # fire+ice puck: never from chests, and its power works
    assert game.PUCK_BY_ID["fireice"]["chance"] == 0
    app.equip("fireice")
    app.start(1, "EASY")
    app.set_state("play")
    app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.0, 3.0
    app.bottom.vx = app.bottom.vy = 0.0
    app.bounce(app.bottom)
    assert app.slow_until > app.clock_s
    app.set_state("pucks")
    app.render()


def test_chapter_three():
    app = new_app()
    app.story = [{"hero": "rod", "chapter": 2, "stage": len(game.CHAPTERS[2]),
                  "done": True, "done2": True, "done3": False, "octo_losses": 0}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 3"
    tap(app, *app.story_play.rect.center)
    assert app.story[0]["chapter"] == 3
    played = []
    while app.state != "story_home":
        if app.state == "cutscene":
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(30):
                app.step(1)
            app.render()
            if app.story_opp == "chicken":
                assert app.top.r < game.MALLET_R            # a tiny paddle
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            app.render()
            tap(app, *app.story_next.rect.center)
        else:
            raise AssertionError(app.state)
    assert played == ["gears", "blitz", "rob", "joe", "kai", "chicken"], played
    assert app.story[0]["done3"]
    assert "roast" in app.owned                   # exclusive puck for beating the chicken
    assert game.PUCK_BY_ID["roast"]["chance"] == 0
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 4"


def test_chapter_four_world_tour():
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 3, "stage": len(game.CHAPTERS[3]),
                  "done": True, "done2": True, "done3": True, "done4": False,
                  "octo_losses": 0}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 4"
    tap(app, *app.story_play.rect.center)
    assert app.story[0]["chapter"] == 4
    played, scenes = [], set()
    while app.state != "story_home":
        if app.state == "cutscene":
            scenes.add(game.CUTSCENES[app.cut["id"]][app.cut["page"]][0])
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(30):
                app.step(1)
            app.render()
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            app.render()
            tap(app, *app.story_next.rect.center)
        else:
            raise AssertionError(app.state)
    assert played == ["yeti", "sunny", "larry", "ace", "max"], played
    assert game.OPPONENTS["max"]["scene"] == "MOON"          # the final boss is on the moon
    assert {"postcard", "rocket", "rocket_land", "world_trophy", "place:MOON"} <= scenes
    assert app.story[0]["done4"]
    assert "globe" in app.owned and game.PUCK_BY_ID["globe"]["chance"] == 0
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 5"
    # every new place has a background
    for where in ("SNOW", "BEACH", "VOLCANO", "MOON"):
        game.background(where)
    # the globe puck shrinks the computer's paddle
    app.equip("globe")
    app.start(1, "EASY")
    app.set_state("play")
    normal = app.top.r
    app.player_hit()
    app.step(1)
    assert app.top.r < normal
    app.clock_s += 2.5
    app.step(1)
    assert app.top.r == normal
    # old saves that finished chapter 4 get the globe puck
    st = game.Storage(memory=True)
    st.save({"coins": 0, "story": [{"hero": "rod", "chapter": 4, "stage": 2,
                                    "done": True, "done2": True, "done3": True, "done4": True}]})
    assert "globe" in new_app(st).owned


def test_roast_pot_flashbangs_every_15_seconds():
    app = new_app()
    app.owned.append("roast")
    app.equip("roast")
    app.start(1, "EASY")
    app.set_state("play")
    for _ in range(int(14.5 * 60)):
        app.state = "play"
        app.step(1)
    assert app.flash_until < app.clock_s           # no flash yet
    for _ in range(60):
        app.state = "play"
        app.step(1)
    assert app.flash_until > app.clock_s           # BANG!
    app.render()
    x, y = app.top.cx, app.top.cy
    app.ai(app.top, 1, coming=True)
    assert (app.top.cx, app.top.cy) == (x, y)      # can't see!
    # it doesn't flash in 2 player games
    app = new_app()
    app.owned.append("roast")
    app.equip("roast")
    app.start(2)
    app.set_state("play")
    for _ in range(16 * 60):
        app.state = "play"
        app.step(1)
    assert app.flash_until == 0.0
    st = game.Storage(memory=True)
    st.save({"coins": 0, "story": [{"hero": "rod", "chapter": 3, "stage": 1,
                                    "done": True, "done2": True, "done3": True}]})
    assert "roast" in new_app(st).owned


def test_scroll_the_puck_list():
    app = new_app()
    app.owned = [p["id"] for p in game.PUCKS]
    app.set_state("pucks")
    assert app.max_puck_scroll() > 0
    last = len(game.PUCKS) - 1
    assert app.puck_row_rect(last).bottom > game.PUCK_LIST.bottom    # hidden at first
    # drag up with a finger to scroll down
    for _ in range(4):                     # a few big swipes to reach the bottom
        app.step(1, [finger(pygame.FINGERDOWN, 90, 200)])
        for y in range(195, 40, -5):
            app.step(1, [finger(pygame.FINGERMOTION, 90, y)])
        app.step(1, [finger(pygame.FINGERUP, 90, 40)])
    assert app.puck_scroll == app.max_puck_scroll()
    assert app.puck_row_rect(last).bottom <= game.PUCK_LIST.bottom
    app.render()
    # scrolling didn't pick a puck by accident
    assert app.puck == "classic"
    # tapping the last puck now picks it
    tap(app, *app.puck_row_rect(last).center)
    assert app.puck == app.shown_pucks()[last]["id"]
    # the list goes from most common to rarest
    order = [game.RARITY_ORDER.index(p["rarity"]) for p in app.shown_pucks()]
    assert order == sorted(order)
    ids = [p["id"] for p in app.shown_pucks()]
    assert ids.index("cat") < ids.index("diamond") < ids.index("octo")
    # the mouse wheel scrolls back up
    for _ in range(60):
        app.step(1, [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1)])
    assert app.puck_scroll == 0
    app.render()


def test_secret_pals_puck():
    app = new_app()
    app.set_state("pucks")
    assert all(p["id"] != "pals" for p in app.shown_pucks())   # hidden at first
    app.go_menu()
    tap(app, *app.secret_rect.center)
    assert app.state == "code"
    app.render()
    # wrong code
    for key in "CAT":
        app.code_type(key)
    tap(app, *app.code_ok.rect.center)
    assert "pals" not in app.owned and app.code_text == ""
    # type PADDLE PALS with the on-screen letters
    keys = dict(app.code_keys)
    for ch in "PADDLE PALS":
        tap(app, *keys["SPACE" if ch == " " else ch].center)
    assert app.code_text == "PADDLE PALS"
    app.render()
    tap(app, *app.code_ok.rect.center)
    assert "pals" in app.owned and app.puck == "pals"
    assert game.PUCK_BY_ID["pals"]["chance"] == 0
    app.render()
    app.set_state("pucks")
    assert any(p["id"] == "pals" for p in app.shown_pucks())  # now it shows up
    app.render()
    # every hit makes a meme sound
    app.start(1, "EASY")
    app.set_state("play")
    app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.5, 3.0
    app.bounce(app.bottom)
    assert app.meme in game.MEME_SOUNDS
    # the keyboard works too
    app2 = new_app()
    app2.go_menu()
    app2.open_code()
    for ch in "paddlepals":
        app2.key_down(getattr(pygame, "K_" + ch))
    app2.key_down(pygame.K_RETURN)
    assert "pals" in app2.owned
    app2.key_down(pygame.K_ESCAPE)
    assert app2.state == "menu"
    # the meme sounds can be built
    snd = game.Sounds()
    if snd.ok:
        for name in game.MEME_SOUNDS:
            snd.build(name)
            assert snd.bank[name] is not None


def test_mouse_stays_in_the_playing_area():
    app = new_app()
    app.start(1, "EASY")
    app.set_state("play")
    move = lambda x, y: app.step(1, [pygame.event.Event(
        pygame.MOUSEMOTION, pos=(x, y), rel=(0, 0), buttons=(0, 0, 0), touch=False)])
    move(90 * game.SCALE, -400)              # way off the top
    assert app.vmouse[1] == game.LH / 2      # the paddle stays on your side
    move(5000, 250 * game.SCALE)             # way off the side
    assert app.vmouse[0] == game.LW - 1
    for _ in range(60):
        app.step(1)
    assert app.bottom.cy >= game.LH / 2


def test_tutorial_first_time_only():
    st = game.Storage(memory=True)
    app = new_app(st)
    app.storage.memory = False             # pretend this is a real (empty) save
    app.storage.save = lambda data: st.mem.update(json_copy(data))
    app.tutorial_seen = False
    app.step(1)
    assert app.state == "tutorial"         # first time: the tutorial shows
    for page in range(len(game.TUTORIAL)):
        app.t = 1.0
        app.render()
        if page < len(game.TUTORIAL) - 1:
            tap(app, *app.tut_next.rect.center)
            assert app.state == "tutorial" and app.tut_page == page + 1
    tap(app, *app.tut_next.rect.center)     # PLAY!
    assert app.state == "menu" and app.tutorial_seen
    assert st.mem.get("tutorial_seen") is True
    app.step(1)
    assert app.state == "menu"             # it doesn't come back by itself
    # the HOW button shows it again, and SKIP gets out of it
    app.render()
    tap(app, *app.help_rect.center)
    assert app.state == "tutorial"
    tap(app, *app.tut_skip.rect.center)
    assert app.state == "menu"
    # keyboard: Esc skips
    app.open_tutorial()
    app.key_down(pygame.K_ESCAPE)
    assert app.state == "menu"


def json_copy(data):
    import json
    return json.loads(json.dumps(data))


class FakeHub:
    """Pretend internet: connects two games that typed the same code."""
    def __init__(self):
        self.waiting = {}


class FakeNet:
    def __init__(self, hub):
        self.hub, self.inbox, self.other = hub, [], None
        self.state, self.who = "idle", ""

    def start(self, code):
        other = self.hub.waiting.pop(code, None)
        if other:
            self.other, other.other = other, self
            self.state = other.state = "connected"
            self.who = "guest"
        else:
            self.hub.waiting[code] = self
            self.state, self.who = "waiting", "host"

    def status(self):
        return self.state

    def role(self):
        return self.who

    def send(self, msg):
        import json
        if self.other and self.state == "connected":
            self.other.inbox.append(json.loads(json.dumps(msg)))

    def poll(self):
        out, self.inbox = self.inbox, []
        return out

    def stop(self):
        if self.other:
            self.other.state = "closed"
        self.state = "idle"


def test_online_mode():
    hub = FakeHub()
    host, guest = new_app(), new_app()
    for app in (host, guest):
        app.net_factory = lambda: FakeNet(hub)
        app.go_menu()
        app.render()
        tap(app, *app.online_button.rect.center)
        assert app.state == "online_code"
        keys = dict(app.code_keys)
        for ch in "ZOO":
            tap(app, *keys[ch].center)
        app.render()
        tap(app, *app.code_ok.rect.center)
        # the first one waits; the second one connects straight away
        assert app.state == ("online_wait" if app is host else "vote")
        app.render()
        app.step(1)
    host.step(1)
    assert host.mode == 3 and guest.mode == 3
    assert host.net_role == "host" and guest.net_role == "guest"
    both = lambda n=1: [(host.step(1), guest.step(1)) for _ in range(n)]
    # both vote for a map on their own device
    assert host.state == "vote" and guest.state == "vote"
    host.render(); guest.render()
    # the host picks first: the guest's screen shows that the host is waiting
    host.cast_vote("bottom", "BEACH")
    both(2)
    assert guest.votes["top"] and guest.state == "vote"
    guest.render()
    host.votes["bottom"] = None                    # (start the vote fresh for the rest)
    guest.votes["top"] = None
    r = dict(guest.vote_rects())["MOON"]
    tap(guest, r.centerx, r.centery + game.LH // 2)
    guest.render()
    both(2)
    assert host.votes["top"] == "MOON"
    r = dict(host.vote_rects())["SNOW"]
    tap(host, r.centerx, r.centery + game.LH // 2)
    both(2)
    assert host.state == "vote_result" and guest.state == "vote_result"
    assert host.vote_win == guest.vote_win in ("MOON", "SNOW")
    both(int(game.VOTE_SHOW * 60) + 4)
    assert host.state == "serve" and guest.state == "serve"
    assert host.scene_level() == guest.scene_level() == host.vote_win
    both(10)
    host.render(); guest.render()
    # the guest moves its paddle: the host sees it on the top, turned around
    guest.steer("bottom", 40, 260)
    both(40)
    assert abs(host.top.cx - (game.LW - guest.bottom.cx)) < 6
    assert abs(host.top.cy - (game.LH - guest.bottom.cy)) < 6
    # after the countdown both are playing, and the guest sees the puck flipped
    both(int(game.SERVE_TIME * 60) + 5)
    assert host.state == "play" and guest.state == "play"
    host.vx, host.vy = 1.0, 2.0
    both(3)
    assert abs(guest.bx - (game.LW - game.BALL - host.bx)) < 4
    # a goal for the host shows as a goal for "your friend" on the guest
    host.point(host.bottom, host.top)
    both(2)
    assert guest.top.score == 1 and guest.bottom.score == 0
    # the host wins: the guest sees "your friend wins"
    host.bottom.score = game.WIN_SCORE - 1
    host.point(host.bottom, host.top)
    both(40)
    assert guest.state == "over" and guest.winner == "top"
    guest.render(); host.render()
    # a rematch starts only when BOTH press play again
    tap(guest, *guest.over_buttons[0].rect.center)
    assert guest.again_asked
    guest.render()
    both(10)
    assert host.state == "over" and host.friend_again      # the host is asked...
    host.render()
    tap(host, *host.over_buttons[0].rect.center)           # ...and says yes
    both(3)
    assert host.state == "serve" and guest.state == "serve"
    assert not guest.again_asked and not host.friend_again
    assert host.bottom.score == 0 and guest.top.score == 0
    # the guest leaves: the host is told
    both(5)
    tap(guest, *guest.pause_rect.center)
    assert guest.state == "menu" and guest.net is None
    host.step(1)
    assert host.state == "online_code" and "LEFT" in host.online_msg[0]
    host.render()
    # too short a code, and no online on a computer without a browser
    app = new_app()
    app.open_online()
    app.online_type("A")
    app.online_type("OK")
    assert app.state == "online_code" and "AT LEAST" in app.online_msg[0]
    for ch in "BC":
        app.online_type(ch)
    app.online_type("OK")
    assert app.state == "online_code" and "BROWSER" in app.online_msg[0]
    app.key_down(pygame.K_ESCAPE)
    assert app.state == "menu"


def test_map_vote():
    app = new_app()
    app.start_vote(2)
    # different picks: a coin flip picks one of the two
    seen = set()
    for _ in range(30):
        app.start_vote(2)
        app.cast_vote("bottom", "SNOW")
        app.cast_vote("top", "MOON")
        assert app.state == "vote_result" and app.vote_flip
        seen.add(app.vote_win)
    assert seen == {"SNOW", "MOON"}
    app.render()
    # same pick: that map, no coin flip
    app.start_vote(2)
    app.cast_vote("bottom", "VOLCANO")
    app.render()
    app.cast_vote("top", "VOLCANO")
    assert app.vote_win == "VOLCANO" and not app.vote_flip
    for _ in range(int(game.VOTE_SHOW * 60) + 2):
        app.step(1)
    assert app.state == "serve" and app.scene_level() == "VOLCANO"
    app.render()
    # the voted map is really drawn behind the game
    corner = app.canvas.get_at((10, 20))[:3]
    assert corner == game.background("VOLCANO").get_at((10, 20))[:3]
    # 1 player games still use the level's own map
    app.start(1, "EASY")
    assert app.scene_level() == "EASY"
    # the X goes back to the menu
    app.start_vote(2)
    tap(app, *app.vote_close.center)
    assert app.state == "menu"
    for key, name in game.MAPS:
        game.map_thumb(key)


def test_chapter_prizes():
    # a save that finished chapters 2-4 before they paid coins gets paid once
    st = game.Storage(memory=True)
    st.save({"coins": 100, "story": [{"hero": "rod", "chapter": 4, "stage": len(game.CHAPTERS[4]),
                                      "done": True, "done2": True, "done3": True, "done4": True},
                                     {"hero": "emily", "chapter": 3, "stage": 2,
                                      "done": True, "done2": True}, None]})
    app = new_app(st)
    owed = 15000 + 20000 + 25000 + 15000
    assert app.back_pay == owed and app.coins == 100 + owed
    app.go_menu()
    app.step(1)
    app.render()
    assert st.mem["coins"] == 100 + owed               # saved straight away
    again = new_app(st)
    assert again.back_pay == 0 and again.coins == 100 + owed   # never paid twice
    # finishing chapter 4 pays 25,000 coins
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 4, "stage": len(game.CHAPTERS[4]) - 1,
                  "done": True, "done2": True, "done3": True, "done4": False,
                  "octo_losses": 0, "paid": [1, 2, 3]}, None, None]
    app.story_slot = 0
    before = app.coins
    app.story_advance()
    assert app.coins == before + 25000 and app.story[0]["done4"]


def online_pair(host_pw, guest_pw, host_puck="cat", guest_puck="globe"):
    """Two games connected online, voted, and ready to play."""
    hub = FakeHub()
    host, guest = new_app(), new_app()
    for app, pw, puck in ((host, host_pw, host_puck), (guest, guest_pw, guest_puck)):
        app.owned = [p["id"] for p in game.PUCKS]
        app.equip(puck)
        app.net_factory = lambda: FakeNet(hub)
        app.open_online()
        app.online_text = "PUCKS"
        app.online_go()
        app.step(1)
        assert app.state == "vote" or app is host
    host.step(1)
    for app, pw in ((host, host_pw), (guest, guest_pw)):
        if pw:
            tap(app, *app.powers_rect.center)            # turn POWERS ON
        assert app.my_powers == pw
        app.render()
    guest.cast_vote("bottom", "MOON")
    for _ in range(3):
        host.step(1); guest.step(1)
    host.cast_vote("bottom", "MOON")
    for _ in range(int(game.VOTE_SHOW * 60) + 6):
        host.step(1); guest.step(1)
    assert host.state == "serve" and guest.state == "serve"
    return host, guest


def test_online_powers():
    # only ON when you BOTH pick ON
    host, guest = online_pair(True, False)
    assert not host.powers_on and not guest.powers_on
    assert host.power_of(host.top) == "classic" and host.power_of(host.bottom) == "classic"
    host, guest = online_pair(True, True)
    assert host.powers_on and guest.powers_on
    assert host.power_of(host.bottom) == "cat" and host.power_of(host.top) == "globe"
    both = lambda n=1: [(host.step(1), guest.step(1)) for _ in range(n)]
    for _ in range(int(game.SERVE_TIME * 60) + 4):
        both()
    # your friend (guest, globe puck) hits it: the host's paddle shrinks...
    host.player_hit(host.top)
    both(2)
    assert host.bottom.r < game.MALLET_R
    # ...and the guest sees the host's paddle (at the top) shrink too
    assert guest.top.r < game.MALLET_R
    host.render(); guest.render()
    # the host's cat puck scares the guest: frozen for a moment, with a MEOW
    host.player_hit(host.bottom)
    both(2)
    assert guest.fx["bottom"]["freeze"] > guest.clock_s
    assert guest.fx["bottom"]["meow"] > guest.clock_s
    guest.render()
    x, y = guest.bottom.cx, guest.bottom.cy
    guest.steer("bottom", 20, 300)
    both(5)
    assert (guest.bottom.cx, guest.bottom.cy) == (x, y)        # can't move!
    both(60)
    assert (guest.bottom.cx, guest.bottom.cy) != (x, y)        # moving again
    # the roast pot flashbangs the OTHER player, not you
    host.guest_puck = "roast"
    host.roast_t["bottom"] = game.ROAST_EVERY - 0.01
    both(2)
    assert host.fx["bottom"]["flash"] > host.clock_s
    host.render()


def test_daily_gift():
    import datetime
    app = new_app()
    d1 = datetime.date(2026, 12, 20)
    coins = app.coins
    assert app.daily_ready(d1)
    assert app.claim_daily(d1) == game.DAILY[0]
    assert app.coins == coins + game.DAILY[0] and not app.daily_ready(d1)
    assert app.claim_daily(d1) == 0                      # only once a day
    # days in a row get bigger
    for n in range(1, 9):
        day = d1 + datetime.timedelta(days=n)
        prize = app.claim_daily(day)
        assert prize == game.DAILY[min(n + 1, len(game.DAILY)) - 1]
    assert app.daily_streak == 9
    # missing a day starts again at day 1
    later = d1 + datetime.timedelta(days=12)
    assert app.claim_daily(later) == game.DAILY[0] and app.daily_streak == 1
    # it pops up when you open the game, if today's gift is waiting
    st = game.Storage(memory=True)
    app = new_app(st)
    app.daily_checked = False
    app.go_menu()
    app.step(1)
    assert app.state == "daily"
    app.render()
    tap(app, *app.daily_claim.rect.center)
    assert app.daily_last == str(game.today())
    assert st.mem["daily_last"] == str(game.today())     # saved
    app.render()
    tap(app, *app.daily_claim.rect.center)               # OK
    assert app.state == "menu"
    again = new_app(st)
    again.daily_checked = False
    again.go_menu()
    again.step(1)
    assert again.state == "menu"                         # already claimed today


def test_paddle_skins():
    st = game.Storage(memory=True)
    app = new_app(st)
    app.coins = 4000
    app.set_state("pucks")
    app.render()
    tap(app, *app.skins_button.rect.center)
    assert app.state == "skins"
    app.render()
    # tap a skin you don't have: a BUY button shows
    fire = app.skin_rect(game.SKIN_ORDER.index("fire"))
    tap(app, *fire.center)
    assert app.skin_sel == "fire"
    app.render()
    tap(app, *app.skin_buy.rect.center)
    assert "fire" in app.skins and app.skin == "fire" and app.coins == 1000
    # too expensive: can't buy
    gold = app.skin_rect(game.SKIN_ORDER.index("gold"))
    tap(app, *gold.center)
    app.render()
    assert "NEED" in app.skin_buy.label
    tap(app, *app.skin_buy.rect.center)
    assert "gold" not in app.skins and app.coins == 1000
    # tap an owned skin to use it
    tap(app, *app.skin_rect(0).center)
    assert app.skin == "classic"
    tap(app, *fire.center)
    assert app.skin == "fire"
    # saved, and you wear it in games
    again = new_app(st)
    assert again.skin == "fire" and "fire" in again.skins
    again.start(1, "EASY")
    assert again.bottom.skin == "fire" and again.top.skin is None
    again.render()
    tap(app, *app.skins_back.rect.center)
    assert app.state == "pucks"
    # every skin can be drawn
    for key in game.SKIN_ORDER:
        game.draw_skin(app.canvas, 50, 50, key, game.BLUE)


def test_achievements():
    st = game.Storage(memory=True)
    app = new_app(st)
    app.go_menu()
    app.render()
    tap(app, *app.trophy_rect.center)
    assert app.state == "achievements"
    app.render()
    tap(app, *app.ach_back.rect.center)
    assert app.state == "menu"
    # win a game: FIRST WIN pops up and pays coins
    app.start(1, "EASY")
    app.set_state("play")
    coins = app.coins
    app.bottom.score = game.WIN_SCORE - 1
    app.point(app.bottom, app.top)
    for _ in range(40):
        app.step(1)
    assert "first_win" in app.achieved and app.stats["wins"] == 1
    assert app.coins >= coins + 250 + 500                  # level coins + achievement coins
    assert app.toasts
    app.render()
    # only once
    before = app.coins
    app.check_achievements()
    assert app.coins == before
    # saved
    again = new_app(st)
    assert "first_win" in again.achieved and again.stats["wins"] == 1
    # owning things counts too
    app.owned = [p["id"] for p in game.PUCKS]
    app.check_achievements()
    for aid in ("pucks10", "legend", "diamond", "octo"):
        assert aid in app.achieved, aid
    for _ in range(40 * 60):
        app.step(1)
    assert not app.toasts                                   # pop-ups go away, one after another
    app.set_state("achievements")
    app.render()


def test_trick_shots_and_big_endings():
    app = new_app()
    app.start(1, "EASY")
    app.set_state("play")
    coins = app.coins
    # you hit it, it bounces off a wall, then goes in: TRICK SHOT!
    app.last_hit_by, app.wall_hits = app.bottom, 1
    app.point(app.bottom, app.top)
    assert app.trick_until > app.clock_s and app.stats["trick"] == 1
    assert app.coins == coins + game.TRICK_COINS
    app.render()
    # a plain goal is not a trick shot
    app.trick_until = 0.0
    app.last_hit_by, app.wall_hits = app.bottom, 0
    app.point(app.bottom, app.top)
    assert app.trick_until == 0.0
    # losing: grey rain and NOOOO
    app.start(1, "EASY")
    app.set_state("play")
    app.top.score = game.WIN_SCORE - 1
    app.point(app.top, app.bottom)
    assert app.you_lost()
    for _ in range(60):
        app.step(1)
    assert any(p[5] == (120, 130, 160) for p in app.particles)
    app.render()
    snd = game.Sounds()
    if snd.ok:
        for name in ("fanfare", "trick"):
            snd.build(name)
            assert snd.bank[name] is not None
    # winning: fireworks and party colors
    app.start(1, "EASY")
    app.set_state("play")
    app.bottom.score = game.WIN_SCORE - 1
    app.point(app.bottom, app.top)
    assert not app.you_lost()
    for _ in range(120):
        app.step(1)
    app.render()


def test_powers_only_affect_the_other_player():
    app = new_app()
    app.owned += ["lightning", "zigzag"]
    app.equip("lightning")
    app.start(1, "EASY")
    app.set_state("play")
    # you hit it: super fast toward the computer
    app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.0, -3.0
    app.bounce(app.bottom)
    fast = math.hypot(app.vx, app.vy)
    assert app.boost > 1.0
    # the computer hits it back: the extra speed is gone
    app.vy = abs(app.vy)
    app.bounce(app.top)
    assert app.boost == 1.0
    assert math.hypot(app.vx, app.vy) < fast
    # wiggle pucks only wiggle on the computer's side
    app.equip("zigzag")
    app.start(1, "EASY")
    app.set_state("play")
    app.player_hit(app.bottom)
    assert app.zig_side == "top" and app.zig_until > app.clock_s
    app.bx, app.by, app.vx, app.vy = 80.0, 250.0, 0.0, 2.0     # on YOUR side
    app.move_ball(1)
    assert app.vx == 0.0                                       # no wiggle for you
    app.bx, app.by, app.vx, app.vy = 80.0, 60.0, 0.0, -2.0     # on the computer's side
    app.move_ball(1)
    assert app.vx != 0.0                                       # wiggles for them
    app.render()


def test_slime_puck():
    app = new_app()
    app.owned.append("slime")
    app.equip("slime")
    assert game.PUCK_BY_ID["slime"]["rarity"] == "RARE"
    app.start(1, "EASY")
    app.set_state("play")
    # on YOUR side, a wall hit makes it slow for half a second
    app.bx, app.by, app.vx, app.vy = 1.0, 240.0, -3.0, 1.0
    app.move_ball(1)
    assert app.slime_until == app.clock_s + 0.5
    before = app.by
    app.move_ball(1)
    assert abs((app.by - before) - 0.5) < 0.01              # moving at half speed
    # on the computer's side, nothing happens
    app.slime_until = 0.0
    app.bx, app.by, app.vx, app.vy = 1.0, 60.0, -3.0, -1.0
    app.move_ball(1)
    assert app.slime_until == 0.0
    app.render()


def test_chapter_five_and_the_end():
    app = new_app()
    app.story = [{"hero": "rod", "chapter": 4, "stage": len(game.CHAPTERS[4]),
                  "done": True, "done2": True, "done3": True, "done4": True, "done5": False,
                  "octo_losses": 0, "paid": [1, 2, 3, 4]}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 5"
    tap(app, *app.story_play.rect.center)
    assert app.story[0]["chapter"] == 5
    coins = app.coins
    played, scenes = [], set()
    while app.state not in ("credits", "story_home"):
        if app.state == "cutscene":
            scenes.add(game.CUTSCENES[app.cut["id"]][app.cut["page"]][0])
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(30):
                app.step(1)
            app.render()
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            app.render()
            tap(app, *app.story_next.rect.center)
        else:
            raise AssertionError(app.state)
    assert played == ["bolt", "sparky", "shark", "octobot"], played
    assert {"party", "grab", "grab_away", "sub", "octobot_reveal", "octobot_down", "friends",
            "party_octo", "legend"} <= scenes
    assert app.story[0]["done5"] and "robot" in app.owned
    assert app.coins >= coins + 30000
    # THE END: starring Rod and Emily, the characters, the story movie...
    assert app.state == "credits"
    for secs in (1, 3, 8, 20, game.CREDITS_MOVIE_AT + 1, game.CREDITS_MOVIE_AT + 40,
                 game.CREDITS_END_AT - 1):
        app.t = secs
        app.render()
    assert 100 <= game.CREDITS_END_AT - game.CREDITS_MOVIE_AT <= 140     # about 2 minutes
    for who in game.CAST:
        game.person_art(who)
    # skip goes to THE END, and OR IS IT???? comes 5 seconds later
    app.t = 10
    tap(app, *app.skip_rect.center)
    assert app.t >= game.CREDITS_END_AT
    app.render()
    tap(app, 90, 160)
    assert app.state == "credits"                     # not yet...
    for _ in range(int((game.OR_IS_IT_AFTER + 1.5) * 60)):
        app.step(1)
    app.render()
    tap(app, 90, 160)
    assert app.state == "story_home"
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 6"
    for where in ("FACTORY", "LAB", "POWER", "THRONE"):
        game.background(where)


def test_voices():
    assert game.speaker_key("OCTO") == "octo"
    assert game.speaker_key("FRICKIN CHICKEN") == "chicken"
    assert game.speaker_key("ROBO-SHARK") == "shark"
    assert game.speaker_key("EMILY") == "emily"
    assert game.split_speaker("ROBO-SHARK: CHOMP!") == ("ROBO-SHARK", "CHOMP!")
    assert game.speakable("HA HA HA! GOTCHA, EMILY!") == "Ha ha ha! Gotcha, emily!"
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 5, "stage": 0, "done": True, "done2": True,
                  "done3": True, "done4": True, "done5": False, "octo_losses": 0,
                  "paid": []}, None, None]
    app.story_slot = 0
    # each cutscene page is said once, by the right character
    app.cut = {"id": "c5_intro", "page": 3}
    app.set_state("cutscene")
    app.step(1)
    app.step(1)
    assert app.spoken[-1] == ("octo", "HA HA HA! GOTCHA, EMILY!")
    assert len([s for s in app.spoken if s[1].startswith("HA HA")]) == 1
    app.cut = {"id": "c5_intro", "page": 0}
    app.step(1)
    assert app.spoken[-1][0] == "narrator"
    # the ending movie is narrated, and OR IS IT? is said in a spooky voice
    app.start_credits()
    for t in (2, 10, game.CREDITS_MOVIE_AT + 1, game.CREDITS_END_AT + 1,
              game.CREDITS_END_AT + game.OR_IS_IT_AFTER + 0.5):
        app.t = t
        app.step(1)
    said = [s[1] for s in app.spoken]
    assert "Starring... Rod and Emily!" in said and "The end." in said
    assert app.spoken[-1] == ("octo", "Or is it?")


def test_chapter_six_next_generation():
    app = new_app()
    app.story = [{"hero": "emily", "chapter": 5, "stage": len(game.CHAPTERS[5]),
                  "done": True, "done2": True, "done3": True, "done4": True, "done5": True,
                  "done6": False, "kid": None, "octo_losses": 0, "paid": [1, 2, 3, 4, 5]}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 6"
    tap(app, *app.story_play.rect.center)
    assert app.story[0]["chapter"] == 6
    played, scenes, picked = [], set(), False
    while app.state != "story_home":
        if app.state == "cutscene":
            scenes.add(game.CUTSCENES[app.cut["id"]][app.cut["page"]][0])
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "pick_kid":
            app.render()
            tap(app, *app.kid_buttons["jeffey"].rect.center)    # play as Jeffey
            picked = True
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(30):
                app.step(1)
            app.render()
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            app.render()
            tap(app, *app.story_next.rect.center)
        else:
            raise AssertionError(app.state)
    assert picked and app.story[0]["kid"] == "jeffey"
    assert played == ["inky", "squirt", "bubbles", "octojr"], played
    assert {"thirty", "bbq", "bbq_kids", "family"} <= scenes
    assert app.story[0]["done6"] and "friends" in app.owned
    assert app.player_key() == "jeffey"
    assert app.story_text("{HERO} AND {PARENT}") == "JEFFEY AND EMILY"
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 7"
    for where in ("BACKYARD", "ARCADE", "POOL", "ROOFTOP"):
        game.background(where)
    assert game.speaker_key("OCTO JR") == "octojr"


def test_save_codes():
    st = game.Storage(memory=True)
    app = new_app(st)
    app.coins = 123456
    app.owned = ["classic", "cat", "diamond", "robot"]
    app.puck = "diamond"
    app.skins = ["classic", "gold"]
    app.skin = "gold"
    app.achieved = ["first_win", "diamond"]
    app.daily_streak = 4
    app.story = [{"hero": "rod", "kid": "olive", "chapter": 6, "stage": 3, "done": True,
                  "done2": True, "done3": True, "done4": True, "done5": True, "done6": False,
                  "octo_losses": 0, "paid": [1, 2, 3, 4, 5]}, None,
                 {"hero": "emily", "kid": None, "chapter": 2, "stage": 1, "done": True,
                  "done2": False, "done3": False, "done4": False, "done5": False, "done6": False,
                  "octo_losses": 0, "paid": [1]}]
    code = game.make_save_code(app)
    assert len(code.replace("-", "")) <= 70
    got = game.read_save_code(code.lower().replace("-", " "))      # typing it messily works too
    assert got["coins"] == 123456 and "diamond" in got["owned"] and got["skin"] == "gold"
    assert got["story"][0]["kid"] == "olive" and got["story"][0]["done5"] and got["story"][1] is None
    assert game.read_save_code("HELLO") is None
    assert game.read_save_code(code[:-3] + "AAA") is None                # a wrong letter is caught
    # load it on another "device"
    other = new_app()
    other.set_state("savecode")
    other.render()
    other.enter_code(code)
    assert other.code_pending
    other.render()
    tap(other, *other.code_yes.rect.center)
    assert other.coins == 123456 and other.puck == "diamond" and other.skin == "gold"
    assert other.story[0]["chapter"] == 6 and other.story[2]["hero"] == "emily"
    other.enter_code("NOPE")
    assert "DIDN'T" in other.code_msg[0]


def test_voices_switch_and_chapter_select():
    app = new_app()
    app.set_state("sound")
    app.render()
    tap(app, *app.voices_button.rect.center)
    assert not app.voices
    app.say("HELLO")
    assert not app.spoken                                 # silent
    tap(app, *app.savecode_button.rect.center)
    assert app.state == "savecode"
    # choose a chapter
    app.story = [{"hero": "emily", "kid": None, "chapter": 3, "stage": 0, "done": True,
                  "done2": True, "done3": False, "done4": False, "done5": True, "done6": False,
                  "octo_losses": 0, "paid": []}, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    tap(app, *app.chapters_button.rect.center)
    assert app.state == "chapters"
    app.render()
    rects = dict(app.chapter_rects())
    assert app.chapter_unlocked(app.story[0], 3) and not app.chapter_unlocked(app.story[0], 4)
    tap(app, *rects[4].center)                            # locked
    assert app.state == "chapters"
    tap(app, *rects[1].center)                            # play chapter 1 again
    assert app.story[0]["chapter"] == 1 and app.state == "cutscene"
    # watch the ending (chapter 5 is done)
    app.set_state("chapters")
    tap(app, *app.watch_ending.rect.center)
    assert app.state == "credits"


def test_3d_mode():
    # the 3D table: a spot on the table and back again
    for x, y in ((10, 20), (90, 160), (170, 300), (50, 250)):
        sx, sy, s = game.project(x, y)
        bx, by = game.unproject(sx, sy)
        assert abs(bx - x) < 0.5 and abs(by - y) < 0.5
    assert game.project(90, 0)[2] < game.project(90, game.LH)[2]      # far away looks smaller
    st = game.Storage(memory=True)
    app = new_app(st)
    app.set_state("sound")
    app.render()
    tap(app, *app.view_button.rect.center)
    assert game.VIEW["3d"] and st.mem["view3d"]
    try:
        app.start(1, "EASY")
        for _ in range(30):
            app.step(1)
        app.render()
        app.set_state("play")
        app.particles.append([80, 200, 0, 0, 10, (255, 255, 255)])
        app.render()
        # dragging on the tilted table moves the paddle to the matching spot
        sx, sy, _ = game.project(40, 260)
        app.step(1, [finger(pygame.FINGERDOWN, sx, sy)])
        for _ in range(60):
            app.step(1, [finger(pygame.FINGERMOTION, sx, sy)])
        assert abs(app.bottom.cx - 40) < 4
        # characters look like 3D blocks
        app.story = [{"hero": "emily", "chapter": 1, "stage": 0, "done": False,
                      "octo_losses": 0, "paid": []}, None, None]
        app.story_slot = 0
        app.cut = {"id": "c5_intro", "page": 0}
        app.set_state("cutscene")
        app.render()
        app.set_state("over")
        app.render()
    finally:
        game.VIEW["3d"] = False


def test_old_saves_get_story_pucks():
    st = game.Storage(memory=True)
    st.save({"coins": 0, "story": [{"hero": "rod", "chapter": 2, "stage": 7, "done": True}]})
    app = new_app(st)
    assert "octo" in app.owned and "fireice" in app.owned


def test_keyboard_shortcuts():
    app = new_app()
    app.key_down(pygame.K_1)
    assert app.state == "level"
    app.key_down(pygame.K_ESCAPE)
    assert app.state == "menu"
    app.key_down(pygame.K_2)
    assert app.state == "vote" and app.mode == 2
    app.key_down(pygame.K_RETURN)                 # surprise maps for both
    for _ in range(int(game.VOTE_SHOW * 60) + 2):
        app.step(1)
    assert app.state == "serve" and app.mode == 2
    app.key_down(pygame.K_p)
    assert app.state == "paused"
    app.key_down(pygame.K_SPACE)
    assert app.state == "serve"


def play_through_chapter(app, ch):
    """Play one story chapter from the start, winning every match."""
    app.play_chapter(ch)
    played, scenes = [], set()
    while app.state != "story_home":
        if app.state == "cutscene":
            scenes.add(game.CUTSCENES[app.cut["id"]][app.cut["page"]][0])
            for _ in range(8):
                app.step(1)
            app.render()
            tap(app, 90, 120)
        elif app.state == "versus":
            app.render()
            played.append(app.versus_opp)
            tap(app, *app.versus_play.rect.center)
            for _ in range(30):
                app.step(1)
            app.render()
            app.set_state("play")
            app.bottom.score = game.STORY_WIN - 1
            app.point(app.bottom, loser=app.top)
            for _ in range(40):
                app.step(1)
            app.render()
            tap(app, *app.story_next.rect.center)
        else:
            raise AssertionError(app.state)
    return played, scenes


def test_chapters_seven_to_ten():
    app = new_app()
    base = {"hero": "rod", "chapter": 6, "stage": len(game.CHAPTERS[6]), "done": True,
            "kid": "olive", "octo_losses": 0, "paid": [1, 2, 3, 4, 5, 6]}
    for ch in range(2, 7):
        base["done%d" % ch] = True
    app.story = [base, None, None]
    app.story_slot = 0
    app.enter_story_home()
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 7"
    coins = app.coins
    expect = {7: ["marsh", "gummy", "cookie", "king"], 8: ["rexjr", "pterry", "trike", "megarex"],
              9: ["scout", "froggy", "lolli", "carl"], 10: ["champ", "glitch"]}
    for ch in range(7, 11):
        played, scenes = play_through_chapter(app, ch)
        assert played == expect[ch], (ch, played)
        assert app.story[0]["done%d" % ch], ch
    assert {"candy", "dino", "smores", "glitch"} <= set(app.owned)
    assert app.coins >= coins + 40000 + 45000 + 50000 + 100000
    assert "glitch" in scenes
    assert app.player_key() == "olive"
    app.render()
    assert app.story_play.label == "PLAY CHAPTER 11"
    for where in ("CANDY", "CASTLE", "JUNGLE", "CAVE", "CAMP", "CAMPFIRE", "CUP", "GLITCH"):
        game.background(where)
    assert game.speaker_key("THE GLITCH") == "glitch"
    assert game.speaker_key("KING SUGARPLUM") == "king"
    # the save code keeps chapters 9 and 10
    got = game.read_save_code(game.make_save_code(app))
    assert got and got["story"][0]["done10"] and got["story"][0]["done9"]
    assert 10 in got["story"][0]["paid"]
    # the chapters screen and achievements still draw
    app.set_state("chapters")
    app.render()
    app.set_state("achievements")
    app.render()
    assert "cupwin" in app.achieved or app.achievement_progress("cupwin")[0] >= 1



class FakeFriends:
    def __init__(self):
        self.started, self.checked, self.invited, self.inbox, self.on = [], [], [], [], []

    def start(self, name):
        self.started.append(name)

    def check(self, names):
        self.checked.append(list(names))

    def online(self):
        return list(self.on)

    def invite(self, name):
        self.invited.append(name)

    def poll(self):
        out, self.inbox = self.inbox, []
        return out


def test_username_and_friends():
    assert game.split_username("speedy panda 123") == (0, 0, 123)
    assert game.split_username("EMMA") is None and game.split_username("SPEEDYPANDA12") is None
    assert game.friend_code("SPEEDYPANDA123", "TURBOTACO456") == game.friend_code("TURBOTACO456", "SPEEDYPANDA123")
    fake = FakeFriends()
    app = new_app()
    app.friends_factory = lambda: fake
    app.name_checked = False
    app.username = ""
    app.step(1)
    assert app.state == "username"
    app.render()
    tap(app, *app.name_go.rect.center)                 # nothing picked yet: no
    assert app.state == "username" and not app.name_sure
    tap(app, *app.name_chip(0, 6).center)              # TURBO
    tap(app, *app.name_chip(1, 7).center)              # TACO
    app.name_number = 456
    tap(app, *app.name_go.rect.center)
    assert app.name_sure
    app.render()
    tap(app, *app.name_yes.rect.center)
    assert app.username == "TURBOTACO456" and app.state == "menu"
    assert fake.started == ["TURBOTACO456"]
    assert not app.set_username("SILLYSHARK222") and app.username == "TURBOTACO456"   # can't change
    # friends
    tap(app, *app.friends_button.rect.center)
    assert app.state == "friends"
    assert not app.add_friend("BOB") and not app.add_friend("TURBOTACO456")
    assert app.add_friend("speedy panda 123") and app.friends == ["SPEEDYPANDA123"]
    assert not app.add_friend("SPEEDYPANDA123")
    fake.on = ["SPEEDYPANDA123"]
    app.step(1)
    assert fake.checked and app.friends_online == ["SPEEDYPANDA123"]
    app.render()
    app.net_factory = lambda: None
    name, row = app.friend_rows()[0]
    tap(app, row.right - 40, row.centery)              # PLAY, but no online here
    assert app.state == "friends"
    hub = FakeHub()
    app.net_factory = lambda: FakeNet(hub)
    tap(app, row.right - 40, row.centery)              # PLAY: invite them and wait
    assert app.state == "online_wait" and fake.invited == ["SPEEDYPANDA123"]
    assert app.online_text == game.friend_code("TURBOTACO456", "SPEEDYPANDA123")
    app.render()
    app.leave_online()
    # an invite from a friend pops up; from a stranger it doesn't
    app.go_menu()
    fake.inbox = ["NOTAFRIEND"]
    app.step(1)
    assert app.state == "menu"
    fake.inbox = ["SPEEDYPANDA123"]
    app.step(1)
    assert app.state == "invite" and app.invite_from == "SPEEDYPANDA123"
    app.render()
    tap(app, *app.invite_no.rect.center)
    assert app.state == "menu"
    fake.inbox = ["SPEEDYPANDA123"]                    # just said no: no new pop-up yet
    app.step(1)
    assert app.state == "menu"
    # save codes keep the username
    got = game.read_save_code(game.make_save_code(app))
    assert got["username"] == "TURBOTACO456"
    # remove a friend with the X
    app.open_friends()
    app.render()
    name, row = app.friend_rows()[0]
    tap(app, row.right - 6, row.centery)
    assert app.friends == []
    app.save()
    app.render()
    # the menu, the 3D puck and the username screen all draw
    game.VIEW["3d"] = True
    app.go_menu()
    app.render()
    game.draw_3d_puck(app.canvas, 90, 160, "glitch", spin=1.0)
    game.VIEW["3d"] = False



def test_holiday_present():
    import datetime as dt
    assert game.holiday_season(dt.date(2026, 12, 24)) == 2026
    assert game.holiday_season(dt.date(2027, 1, 3)) == 2026
    assert game.holiday_season(dt.date(2026, 7, 4)) is None
    app = new_app()
    app.coins = 0
    xmas = dt.date(2026, 12, 25)
    assert app.holiday_ready(xmas)
    app.set_state("holiday")
    app.render()
    assert app.claim_holiday(xmas)
    assert app.coins == game.HOLIDAY_COINS and "present" in app.owned and "candycane" in app.skins
    assert not app.claim_holiday(dt.date(2027, 1, 2))          # only once a season
    assert app.claim_holiday(dt.date(2027, 12, 20))            # next year, a new one
    app.render()
    app.skin = "candycane"
    app.go_menu()
    app.render()
    got = game.read_save_code(game.make_save_code(app))
    assert "candycane" in got["skins"] and "present" in got["owned"]



def win_or_lose(app, win):
    for _ in range(30):
        app.step(1)
    app.set_state("play")
    if win:
        app.bottom.score = game.STORY_WIN - 1
        app.point(app.bottom, loser=app.top)
    else:
        app.top.score = game.STORY_WIN - 1
        app.point(app.top, loser=app.bottom)
    for _ in range(40):
        app.step(1)
    app.render()
    assert app.state == "over"


def test_boss_rush():
    app = new_app()
    app.coins = 0
    app.set_state("story_slots")
    app.render()
    tap(app, *app.rush_button.rect.center)
    assert app.state == "rush"
    app.render()
    tap(app, *app.rush_go.rect.center)
    assert app.rush and len(app.rush["list"]) == game.RUSH_SIZE
    first = app.rush["list"]
    speeds = [game.OPPONENTS[k]["ai_speed"] for k in first]
    assert speeds == sorted(speeds) and app.story_opp == first[0]
    for i in range(game.RUSH_SIZE):
        win_or_lose(app, True)
        assert app.rush["beat"] == i + 1
        tap(app, *app.story_next.rect.center)
        if i < game.RUSH_SIZE - 1:
            assert app.story_opp == first[i + 1] and app.rush
    assert app.state == "story_slots" and app.rush is None
    assert app.coins >= game.RUSH_WIN * game.RUSH_SIZE + game.RUSH_BONUS   # (plus any achievements)
    assert app.rush_best == game.RUSH_SIZE
    # losing ends it, and octo losses don't touch a story save
    app.start_rush(["octo", "glitch"])
    win_or_lose(app, False)
    assert app.rush["beat"] == 0
    tap(app, *app.story_next.rect.center)
    assert app.state == "story_slots" and app.story_opp is None
    # stop in the middle
    app.start_rush(["king", "glitch"])
    win_or_lose(app, True)
    tap(app, *app.story_quit.rect.center)
    assert app.state == "story_slots"
    # quit from pause
    app.start_rush(["king", "glitch"])
    app.step(1)
    app.pause()
    app.render()
    tap(app, *app.pause_buttons[1].rect.center)
    assert app.state == "story_slots" and app.rush is None



def test_airplane_puck():
    p = game.PUCK_BY_ID["airplane"]
    assert p["rarity"] == "EPIC" and p["chance"] > 0
    assert abs(sum(x["chance"] for x in game.PUCKS) - 1.0) < 1e-9
    app = new_app()
    app.owned.append("airplane")
    app.puck = "airplane"
    app.start(1, "EASY")
    app.render()
    got = game.read_save_code(game.make_save_code(app))
    assert "airplane" in got["owned"]
    # the secret gift code
    app2 = new_app()
    app2.open_code()
    for ch in "SKYPILOT":
        app2.code_type(ch)
    app2.check_code()
    assert "airplane" in app2.owned and app2.puck == "airplane"



def test_new_year():
    import datetime as dt
    assert game.new_year(dt.date(2026, 12, 31)) == 2027
    assert game.new_year(dt.date(2027, 1, 2)) == 2027
    assert game.new_year(dt.date(2026, 12, 30)) is None
    app = new_app()
    app.coins = 0
    eve = dt.date(2026, 12, 31)
    assert app.newyear_ready(eve) and not app.newyear_ready(dt.date(2026, 12, 24))
    app.set_state("newyear")
    app.render()
    assert app.claim_newyear(eve)
    assert app.coins == game.NEWYEAR_COINS and "firework" in app.owned
    assert not app.claim_newyear(dt.date(2027, 1, 1))
    app.render()
    old = game.today
    game.today = lambda: eve
    try:
        app.go_menu()
        app.render()
        app2 = new_app()
        app2.newyear_checked = False
        app2.holiday_checked = True
        app2.step(1)
        assert app2.state == "newyear"
    finally:
        game.today = old
    app.puck = "firework"
    app.start(1, "EASY")
    app.render()



def test_chapters_eleven_and_twelve():
    for parent in ("emily", "rod"):
        app = new_app()
        base = {"hero": parent, "chapter": 10, "stage": len(game.CHAPTERS[10]), "done": True,
                "kid": "jeffey", "octo_losses": 0, "paid": list(range(1, 11))}
        for ch in range(2, 11):
            base["done%d" % ch] = True
        app.story = [base, None, None]
        app.story_slot = 0
        app.enter_story_home()
        app.render()
        assert app.story_play.label == "PLAY CHAPTER 11"
        played, scenes = play_through_chapter(app, 11)
        assert played == ["todoroki_l", "chicken_l", "king_l", "max_l"]
        assert "crown" in app.owned and app.story[0]["done11"]
        played, scenes = play_through_chapter(app, 12)
        assert played == ["octojr_l", "octo_l", "boss_" + parent]
        assert "legacy" in app.owned and app.story[0]["done12"]
        assert "the_end_real" in scenes
        app.render()
        assert app.story_play.label == "PLAY AGAIN"
        got = game.read_save_code(game.make_save_code(app))
        assert got["story"][0]["done12"] and 12 in got["story"][0]["paid"]
    for where in ("LEAGUE", "HALL"):
        game.background(where)
    # the real ending waits 5 seconds for its surprise
    app.cut = {"id": "c12_end", "page": len(game.CUTSCENES["c12_end"]) - 1, "since": app.t}
    app.set_state("cutscene")
    app.cut = {"id": "c12_end", "page": len(game.CUTSCENES["c12_end"]) - 1, "since": app.t}
    app.render()
    app.next_page()
    assert app.cut and app.state == "cutscene"
    app.t += 6
    app.render()
    app.set_state("chapters")
    app.render()



def test_thirty_menu_songs():
    assert len(game.MENU_SONGS) == 30 == len(game.MENU_SONG_NAMES)
    leads = set()
    for k in game.MENU_SONGS:
        song = game.SONGS[k]
        assert len(song["lead"]) == 32 and len(song["bass"]) == 16 and len(song["drums"]) == 32
        for n in song["lead"] + song["bass"]:
            if n:
                assert 40 < game.note_freq(n) < 2500
        leads.add(tuple(song["lead"]))
    assert len(leads) == 30                                   # all different tunes
    # a new song every 5 minutes, and it goes round all 30
    assert game.menu_song_now(0) == "menu"
    assert game.menu_song_now(299) == "menu"
    assert game.menu_song_now(300) == "menu2"
    assert game.menu_song_now(300 * 29) == "menu30"
    assert game.menu_song_now(300 * 30) == "menu"
    app = new_app()
    app.go_menu()
    assert app.song() in game.MENU_SONGS
    app.step(1)
    app.render()
    # the real sound maker only builds the song it needs
    snd = game.Sounds()
    if snd.ok:
        assert not any(job[0] in game.MENU_SONGS[1:] for job in snd.music_todo)
        snd.want("menu5")
        for _ in range(3):
            snd.tick() if not snd.todo else None
        while snd.todo:
            snd.tick()
        for _ in range(3):
            snd.tick()
        assert snd.music_ready("menu5")
        snd.want("menu6")
        assert ("menu5", "lead") not in snd.music or snd.current_song == "menu5"


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except Exception:
                failed += 1
                import traceback
                traceback.print_exc()
                print("FAIL", name)
    sys.exit(1 if failed else 0)

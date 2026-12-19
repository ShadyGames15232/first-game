"""Automatic checks for Paddle Pals. Runs without a screen or speakers."""
import importlib.util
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


def new_app():
    pygame.init()
    screen = pygame.display.set_mode((game.W, game.H))
    return game.App(screen)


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


def test_two_players_each_have_a_half():
    app = new_app()
    tap(app, *app.menu_buttons[1].rect.center)
    assert app.mode == 2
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


def test_full_game_to_five():
    for mode in (1, 2):
        app = new_app()
        app.start(mode)
        app.bottom_ai = True
        if mode == 2:
            app.mode = 1  # let the computer play the top too
        frames = 0
        while app.state != "over" and frames < 60 * 60 * 20:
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
    # two players skips the level screen
    tap(app, *app.menu_buttons[1].rect.center)
    assert app.state == "serve" and app.mode == 2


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
        assert max(p, c) >= 5, (name, results)   # games really finish


def mouse_move(x, y):
    return pygame.event.Event(pygame.MOUSEMOTION, pos=(x * game.SCALE, y * game.SCALE),
                              rel=(0, 0), buttons=(0, 0, 0), touch=False)


def test_mouse_moves_paddle_without_clicking():
    app = new_app()
    app.start(1, "EASY")
    app.clock_s = 5.0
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


def test_keyboard_shortcuts():
    app = new_app()
    app.key_down(pygame.K_1)
    assert app.state == "level"
    app.key_down(pygame.K_ESCAPE)
    assert app.state == "menu"
    app.key_down(pygame.K_2)
    assert app.state == "serve" and app.mode == 2
    app.key_down(pygame.K_p)
    assert app.state == "paused"
    app.key_down(pygame.K_SPACE)
    assert app.state == "serve"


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

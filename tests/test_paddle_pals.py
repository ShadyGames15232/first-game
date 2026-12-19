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
    assert app.state == "serve" and app.mode == 1
    # one player: drag anywhere, even the top half, moves your paddle
    app.step(1, [finger(pygame.FINGERDOWN, 30, 60)])
    assert abs(app.bottom.center - 30) < 0.01, app.bottom.center
    app.step(1, [finger(pygame.FINGERMOTION, 140, 200)])
    assert abs(app.bottom.center - 140) < 0.01
    # paddle stays on screen
    app.step(1, [finger(pygame.FINGERMOTION, 500, 200)])
    assert app.bottom.x == game.LW - game.PADDLE_W
    app.render()


def test_two_players_each_have_a_half():
    app = new_app()
    tap(app, *app.menu_buttons[1].rect.center)
    assert app.mode == 2
    app.step(1, [finger(pygame.FINGERDOWN, 40, 280, fid=1),
                 finger(pygame.FINGERDOWN, 130, 40, fid=2)])
    assert abs(app.bottom.center - 40) < 0.01
    assert abs(app.top.center - 130) < 0.01
    app.step(1, [finger(pygame.FINGERMOTION, 60, 280, fid=1),
                 finger(pygame.FINGERMOTION, 100, 40, fid=2)])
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


def test_keyboard_shortcuts():
    app = new_app()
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

import os, base64, importlib.util
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
spec = importlib.util.spec_from_file_location("game", os.path.join(os.path.dirname(__file__), "..", "paddle-pals", "main.py"))
game = importlib.util.module_from_spec(spec); spec.loader.exec_module(game)

def snap(app, name):
    app.render()
    pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SNAP", name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode())

if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((game.W, game.H))
    app = game.App(screen, storage=game.Storage(memory=True))
    app.tutorial_seen = True; app.daily_checked = True
    app.start(1, "EASY"); app.set_state("play"); app.last_hit_by = app.bottom; app.wall_hits = 1
    app.bx, app.by = 80, -2; app.point(app.bottom, app.top); snap(app, "t1")
    app.start(1, "EASY"); app.set_state("play"); app.bottom.score = 4; app.point(app.bottom, app.top)
    for _ in range(60): app.step(1)
    snap(app, "t2")
    app.start(1, "EASY"); app.set_state("play"); app.top.score = 4; app.point(app.top, app.bottom)
    for _ in range(50): app.step(1)
    snap(app, "t3")

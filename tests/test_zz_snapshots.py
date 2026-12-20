import os, sys, base64, io, importlib.util
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
spec = importlib.util.spec_from_file_location("game", os.path.join(os.path.dirname(__file__), "..", "paddle-pals", "main.py"))
game = importlib.util.module_from_spec(spec); spec.loader.exec_module(game)

def snap(app, name):
    app.render()
    buf = io.BytesIO(); pygame.image.save(app.screen, buf, "x.png") if False else None
    path = "/tmp/%s.png" % name
    pygame.image.save(app.screen, path)
    print("SNAP", name, base64.b64encode(open(path, "rb").read()).decode())

def test_snaps():
    pygame.init()
    screen = pygame.display.set_mode((game.W, game.H))
    app = game.App(screen, storage=game.Storage(memory=True))
    app.go_menu(); app.step(1); snap(app, "menu")
    app.open_code()
    for ch in "PADDLE PAL": app.code_type("SPACE" if ch == " " else ch)
    snap(app, "code")
    app.code_type("S"); app.code_type("OK"); app.step(1); snap(app, "code_ok")
    app.set_state("pucks"); app.puck_scroll = app.max_puck_scroll(); snap(app, "pucks")


if __name__ == "__main__":
    test_snaps()

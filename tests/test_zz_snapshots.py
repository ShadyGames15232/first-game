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
    app.coins = 12000; app.skins = ["classic", "chicken"]; app.skin = "chicken"
    app.set_state("skins"); app.skin_sel = "gold"; snap(app, "c1")
    app.start(1, "EASY"); app.set_state("play"); snap(app, "c2")

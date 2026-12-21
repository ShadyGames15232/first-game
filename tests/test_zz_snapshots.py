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
    app.tutorial_seen = True
    app.start_vote(2); snap(app, "v2")
    app.cast_vote("bottom", "BEACH"); snap(app, "v2b")
    app.cast_vote("top", "SNOW"); snap(app, "v2r")
    app.start_vote(3); app.net_role = "host"; app.votes["bottom"] = "MOON"; app.t = 0.1; snap(app, "v3")

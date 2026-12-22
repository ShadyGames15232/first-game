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
    app.story = [{"hero": "rod", "chapter": 5, "stage": 0, "done": True, "done2": True,
                  "done3": True, "done4": True, "done5": False, "octo_losses": 0, "paid": []}, None, None]
    app.story_slot = 0
    for opp in ("bolt", "sparky", "shark", "octobot"):
        app.start(1, opp=opp); app.set_state("play"); snap(app, opp)

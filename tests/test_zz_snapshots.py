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
    game.VIEW["3d"] = True
    app.skin = "cat"
    app.start(1, "EASY"); app.set_state("play"); app.bx, app.by = 100, 120; snap(app, "e")
    app.start(1, "HARD"); app.set_state("play"); app.bx, app.by = 60, 230; snap(app, "h")
    app.story = [{"hero": "emily", "chapter": 1, "stage": 0, "done": False, "octo_losses": 0, "paid": []}, None, None]
    app.story_slot = 0
    app.cut = {"id": "c4_beach", "page": 2}; app.set_state("cutscene"); app.t = 1; snap(app, "cut")
    app.start(1, opp="gary"); app.set_state("play"); snap(app, "story")
    app.set_state("sound"); snap(app, "settings")

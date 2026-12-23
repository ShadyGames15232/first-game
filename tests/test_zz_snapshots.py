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
    app.story = [{"hero": "rod", "chapter": 6, "stage": 0, "done": True, "done2": True, "done3": True,
                  "done4": True, "done5": True, "done6": False, "kid": "olive", "octo_losses": 0,
                  "paid": []}, None, None]
    app.story_slot = 0
    for cid, page in (("c6_intro", 0), ("c6_intro", 1), ("c6_intro", 3), ("c6_end", 1)):
        app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = 1.0
        snap(app, "%s_%d" % (cid, page))
    app.set_state("pick_kid"); snap(app, "pick")
    for opp in ("inky", "squirt", "bubbles", "octojr"):
        app.start(1, opp=opp); app.set_state("play"); snap(app, opp)

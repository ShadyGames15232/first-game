import os, base64, importlib.util
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
spec = importlib.util.spec_from_file_location("game", os.path.join(os.path.dirname(__file__), "..", "paddle-pals", "main.py"))
game = importlib.util.module_from_spec(spec); spec.loader.exec_module(game)

def snap(app, name):
    app.render()
    path = "/tmp/%s.png" % name
    pygame.image.save(app.canvas, path)
    print("SNAP", name, base64.b64encode(open(path, "rb").read()).decode())

def test_snaps():
    pygame.init()
    screen = pygame.display.set_mode((game.W, game.H))
    app = game.App(screen, storage=game.Storage(memory=True))
    app.story = [{"hero": "emily", "chapter": 4, "stage": 0, "done": True, "done2": True,
                  "done3": True, "done4": False, "octo_losses": 0}, None, None]
    app.story_slot = 0
    for cid, page in (("c4_intro", 2), ("c4_intro", 3), ("c4_intro", 5), ("c4_beach", 2),
                      ("c4_volcano", 2), ("c4_moon", 0), ("c4_max", 1), ("c4_end", 0)):
        app.cut = {"id": cid, "page": page}
        app.set_state("cutscene")
        app.t = 1.0
        snap(app, "%s_%d" % (cid, page))
    for opp in ("yeti", "sunny", "larry", "ace", "max"):
        app.start(1, opp=opp)
        app.set_state("play")
        snap(app, "play_" + opp)


if __name__ == "__main__":
    test_snaps()

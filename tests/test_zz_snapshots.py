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
    app.owned = [p["id"] for p in game.PUCKS]
    app.puck = "diamond"
    app.set_state("pucks")
    for n, k in enumerate((0, 150, 300)):
        app.puck_scroll = min(k, app.max_puck_scroll()); snap(app, "list%d" % n)
    app.reveal = ("diamond", False); app.set_state("opening"); app.t = 3.0; snap(app, "open")
    print({p["id"]: round(p["chance"], 4) for p in game.PUCKS if p["chance"]})

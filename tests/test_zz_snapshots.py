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
    app.start_vote(3); app.net_role = "host"; app.t = 0.1; snap(app, "a")
    app.my_powers = True; app.votes["top"] = "SNOW"; snap(app, "b")
    app.show_vote_result("SNOW", False, True); snap(app, "c")
    app.start(3); app.set_state("play"); app.powers_on = True
    app.fx["bottom"]["meow"] = app.clock_s + 0.6; app.fx["bottom"]["flash"] = app.clock_s + 1.0
    snap(app, "d")

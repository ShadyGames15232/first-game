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
    app.story = [{"hero": "emily", "chapter": 5, "stage": 0, "done": True, "done2": True,
                  "done3": True, "done4": True, "done5": False, "octo_losses": 0, "paid": []}, None, None]
    app.story_slot = 0
    for cid, page, tt in (("c5_intro", 0, 1.0), ("c5_intro", 3, 2.0), ("c5_intro", 4, 1.0),
                          ("c5_intro", 6, 1.0), ("c5_lab", 0, 1.5), ("c5_boss", 1, 1.0),
                          ("c5_end", 0, 1.0), ("c5_end", 3, 1.0), ("c5_end", 5, 1.0)):
        app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = tt
        snap(app, "%s_%d" % (cid, page))
    app.start_credits()
    for name, tt in (("cr_star", 5), ("cr_cast", 12), ("cr_movie", game.CREDITS_MOVIE_AT + 3),
                     ("cr_movie2", game.CREDITS_MOVIE_AT + 16 * game.SLIDE_TIME + 3),
                     ("cr_end", game.CREDITS_END_AT + 6.2)):
        app.t = tt; snap(app, name)
    app.start(1, opp="octobot"); app.set_state("play"); snap(app, "play_bot")

import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "emily", "chapter": 2, "stage": 1, "done": True, "done2": False, "octo_losses": 0}, None, None]
app.story_slot = 0
for cid, page in (("c2_intro", 0), ("c2_walk1", 1), ("c2_hazel", 2), ("intro", 1)):
    app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = 3.0
    shot(app, "%s_%d" % (cid, page))

import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "rod", "chapter": 2, "stage": 7, "done": True, "done2": False, "octo_losses": 0}, None, None]
app.story_slot = 0
app.set_state("story_home"); app.t = 0.1; shot(app, "home2")
for cid, page in (("c2_intro", 2), ("c2_walk3", 0), ("c2_walk3", 2), ("c2_hazel", 2), ("c2_reveal", 1), ("c2_invite", 2), ("c2_invite", 3)):
    app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = 0.4
    shot(app, "%s_%d" % (cid, page))
app.owned = [p["id"] for p in game.PUCKS]; app.set_state("pucks"); shot(app, "pucks9")

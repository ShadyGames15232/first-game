import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "emily", "chapter": 3, "stage": 5, "done": True, "done2": True, "done3": False, "octo_losses": 0}, None, None]
app.story_slot = 0
app.set_state("story_home"); app.t = 0.1; shot(app, "home3")
for cid, page, tt in (("c3_intro", 2, 0.4), ("c3_3", 0, 0.4), ("c3_chicken", 2, 3.0), ("c3_end", 1, 2.0), ("c3_end", 2, 0.7), ("c3_end", 3, 0.4)):
    app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = tt
    shot(app, "%s_%d" % (cid, page))
app.versus_opp = "rob"; app.set_state("versus"); shot(app, "vs3")
app.start(1, opp="chicken")
for _ in range(110): app.step(1)
shot(app, "chickmatch")

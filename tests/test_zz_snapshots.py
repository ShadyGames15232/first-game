import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "emily", "chapter": 1, "stage": 3, "done": False}, None, None]
app.story_slot = 0
app.set_state("story_home"); app.t = 0.1; shot(app, "home")
for cid, page in (("intro", 1), ("intro", 3), ("intro", 4), ("stranger", 3), ("octo_reveal", 1), ("trophy", 0)):
    app.cut = {"id": cid, "page": page}; app.set_state("cutscene"); app.t = 0.4
    shot(app, "%s%d" % (cid, page))
app.versus_opp = "octo"; app.set_state("versus"); shot(app, "versus")
app.start(1, opp="octo")
for _ in range(60): app.step(1)
shot(app, "bossmatch")

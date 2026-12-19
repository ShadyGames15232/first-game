import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "emily", "chapter": 1, "stage": 7, "done": False}, None, None]
app.story_slot = 0
app.cut = {"id": "octo_reveal", "page": 3}; app.set_state("cutscene"); app.t = 0.3; shot(app, "scene")
app.owned = [p["id"] for p in game.PUCKS]; app.equip("octo")
app.set_state("pucks"); shot(app, "pucks")
app.start(1, "MEDIUM")
for _ in range(100): app.step(1)
shot(app, "game")

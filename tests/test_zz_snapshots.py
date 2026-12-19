import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
app.story = [{"hero": "emily", "chapter": 1, "stage": 4, "done": False}, None, None]
app.story_slot = 0
app.set_state("story_home"); shot(app, "home")
app.versus_opp = "gary"; app.set_state("versus"); shot(app, "versus")
app.start(1, opp="gary")
for _ in range(20): app.step(1)
shot(app, "serve")
app.set_state("play"); app.top.score = 2; app.point(app.top, app.bottom)
for _ in range(40): app.step(1)
shot(app, "over")

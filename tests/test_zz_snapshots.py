import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
app = new_app()
app.story = [{"hero": "emily", "chapter": 1, "stage": 2, "done": False}, None, None]
app.story_slot = 0
for key in ("trevor", "octo"):
    app.start(1, opp=key)
    for _ in range(130): app.step(1)
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % key)
    print("SHOT %s %s" % (key, base64.b64encode(open("/tmp/%s.png" % key, "rb").read()).decode()))

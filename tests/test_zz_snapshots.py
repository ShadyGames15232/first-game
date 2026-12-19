import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
app = new_app()
app.story = [{"hero": "rod", "chapter": 1, "stage": 8, "done": False}, None, None]
app.story_slot = 0
app.cut = {"id": "trophy", "page": 0}; app.set_state("cutscene"); app.t = 0.0
app.render(); pygame.image.save(app.canvas, "/tmp/t.png")
print("SHOT t " + base64.b64encode(open("/tmp/t.png", "rb").read()).decode())

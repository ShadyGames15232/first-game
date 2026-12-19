import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
app = new_app()
app.story = [{"hero": "emily", "chapter": 1, "stage": 6, "done": False, "octo_losses": 4}, None, None]
app.story_slot = 0
app.start(1, opp="octo"); app.set_state("play"); app.top.score = 2; app.point(app.top, app.bottom)
for _ in range(40): app.step(1)
app.render(); pygame.image.save(app.canvas, "/tmp/tt.png")
print("SHOT tt " + base64.b64encode(open("/tmp/tt.png", "rb").read()).decode())

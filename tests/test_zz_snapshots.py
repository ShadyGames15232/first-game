"""Temporary: print a screenshot of a game into the build log."""
import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
app = new_app(); app.owned = [p["id"] for p in game.PUCKS]; app.equip("cat")
app.start(1, "MEDIUM")
for _ in range(100): app.step(1)
app.bx, app.by = 60, 120
app.render(); pygame.image.save(app.canvas, "/tmp/g.png")
print("SHOT game " + base64.b64encode(open("/tmp/g.png", "rb").read()).decode())

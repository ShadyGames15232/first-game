import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
app = new_app(); app.set_state("sound"); app.set_volume("music", 0.6); app.set_volume("sfx", 0.0)
for _ in range(30): app.step(1)
app.render(); pygame.image.save(app.canvas, "/tmp/s.png")
print("SHOT s " + base64.b64encode(open("/tmp/s.png", "rb").read()).decode())
app.go_menu(); app.render(); pygame.image.save(app.canvas, "/tmp/m.png")
print("SHOT m " + base64.b64encode(open("/tmp/m.png", "rb").read()).decode())

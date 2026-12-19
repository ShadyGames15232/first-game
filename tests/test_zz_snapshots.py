"""Temporary: print small screenshots of the new screens into the build log."""
import base64, io, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame, tap

def shot(app, name):
    app.render()
    path = "/tmp/%s.png" % name
    pygame.image.save(app.canvas, path)
    print("SHOT %s %s" % (name, base64.b64encode(open(path, "rb").read()).decode()))

app = new_app()
app.coins = 3100
shot(app, "menu")
app.set_state("chest"); shot(app, "chest")
app.owned = ["classic", "ice", "ghost"]
app.coins = 2500
app.open_chest(rng=type("R", (), {"random": staticmethod(lambda: 0.999)})())
app.t = 0.5; shot(app, "opening")
for _ in range(80): app.step(1)
shot(app, "reveal_cat")
app.set_state("pucks"); shot(app, "pucks")
app.equip("cat"); app.start(1, "HARD")
for _ in range(100): app.step(1)
app.bx, app.by, app.vx, app.vy = 80.0, 200.0, 0.5, -3.0
app.player_hit()
for _ in range(3): app.step(1)
shot(app, "cat_scare")
app2 = new_app(); app2.start(1, "EASY"); app2.bottom.score = 4; app2.set_state("play"); app2.point(app2.bottom, app2.top)
for _ in range(40): app2.step(1)
shot(app2, "win_coins")

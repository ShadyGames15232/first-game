import base64, io, os, sys, datetime
sys.path.insert(0, os.path.dirname(__file__))
import test_paddle_pals as T
import pygame
game = T.game


def snap(app, name):
    app.render()
    buf = io.BytesIO()
    pygame.image.save(app.canvas, buf, "snap.png")
    print("SNAP", name, base64.b64encode(buf.getvalue()).decode())


if __name__ == "__main__":
    game.today = lambda: datetime.date(2026, 12, 31)
    app = T.new_app()
    app.username = "COSMICPENGUIN123"
    for _ in range(40):
        app.step(1 / 30)
    snap(app, "menu")
    app.set_state("newyear")
    app.t = 0.4
    snap(app, "gift")
    app.claim_newyear()
    snap(app, "opened")

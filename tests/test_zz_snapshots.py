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
    game.today = lambda: datetime.date(2026, 12, 24)
    app = T.new_app()
    app.username = "COSMICPENGUIN123"
    app.skin = "candycane"
    app.skins.append("candycane")
    for _ in range(90):
        app.step(1 / 30)
    app.t = 1.3
    snap(app, "menu")
    app.set_state("holiday")
    snap(app, "present")
    app.claim_holiday()
    snap(app, "opened")
    app.set_state("skins")
    snap(app, "skins")

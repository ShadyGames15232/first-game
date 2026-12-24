import base64, io, os, sys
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
    app = T.new_app()
    app.set_state("story_slots")
    snap(app, "slots")
    app.set_state("rush")
    snap(app, "rush")
    app.start_rush(["king", "megarex", "glitch"])
    for _ in range(30):
        app.step(1)
    snap(app, "match")
    T.win_or_lose(app, True)
    app.t = 1
    snap(app, "won1")
    app.rush["beat"] = 3
    snap(app, "complete")

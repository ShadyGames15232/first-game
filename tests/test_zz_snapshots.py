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
    base = {"hero": "emily", "chapter": 12, "stage": 0, "done": True, "kid": "olive",
            "octo_losses": 0, "paid": list(range(1, 12))}
    for ch in range(2, 12):
        base["done%d" % ch] = True
    app.story = [base, None, None]
    app.story_slot = 0
    app.set_state("chapters")
    snap(app, "chapters")
    for cid, page, dt in (("c11_intro", 1, 0), ("c11_boss", 1, 0), ("c12_boss", 2, 0),
                          ("c12_end", 4, 1), ("c12_end", 4, 6)):
        app.set_state("cutscene")
        app.t = 10 + dt
        app.cut = {"id": cid, "page": page, "since": 10}
        snap(app, "%s_%d" % (cid, dt))
    app.start(1, opp="boss_emily")
    for _ in range(30):
        app.step(1)
    snap(app, "match")

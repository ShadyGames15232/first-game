import base64, io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import test_paddle_pals as T
import pygame
game = T.game


def snap(app, name):
    app.render()
    surf = app.canvas
    buf = io.BytesIO()
    pygame.image.save(surf, buf, "snap.png")
    print("SNAP", name, base64.b64encode(buf.getvalue()).decode())


if __name__ == "__main__":
    app = T.new_app()
    base = {"hero": "rod", "chapter": 10, "stage": 0, "done": True, "kid": "olive",
            "octo_losses": 0, "paid": list(range(1, 11))}
    for ch in range(2, 10):
        base["done%d" % ch] = True
    app.story = [base, None, None]
    app.story_slot = 0
    app.set_state("chapters")
    snap(app, "chapters")
    for cid, page in (("c7_intro", 2), ("c7_boss", 1), ("c8_boss", 1), ("c9_boss", 1),
                      ("c10_glitch", 2), ("c10_end", 4), ("c7_end", 1)):
        app.cut = {"id": cid, "page": page}
        app.set_state("cutscene")
        app.cut = {"id": cid, "page": page}
        app.t = 1.0
        snap(app, cid)
    app.set_state("achievements")
    snap(app, "ach")

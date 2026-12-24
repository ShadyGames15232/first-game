import base64, io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import test_paddle_pals as T
import pygame
game = T.game


def snap(surf, name):
    buf = io.BytesIO()
    pygame.image.save(surf, buf, "snap.png")
    print("SNAP", name, base64.b64encode(buf.getvalue()).decode())


if __name__ == "__main__":
    app = T.new_app()
    game.VIEW["3d"] = True
    T.tap(app, *app.menu_buttons[0].rect.center)
    app.render()
    T.tap(app, *app.level_buttons[0].rect.center)
    for _ in range(20):
        app.step(1)
    for pid in ("ice", "pizza", "airplane", "cat"):
        app.puck = pid
        app.bx, app.by = 60, 230
        app.render()
        snap(app.canvas, "play_" + pid)
    sheet = pygame.Surface((180, 120))
    sheet.fill((30, 60, 120))
    for i, pid in enumerate(("ice", "pizza", "airplane", "cat", "glitch", "present")):
        game.draw_3d_puck(sheet, 20 + i * 28, 60 + (i % 2) * 120, pid, spin=1.0)
        game.draw_3d_puck(sheet, 20 + i * 28, 260, pid, spin=1.0)
    snap(sheet, "sheet")

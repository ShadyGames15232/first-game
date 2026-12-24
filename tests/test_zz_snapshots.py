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
    app.username = "COSMICPENGUIN123"
    app.t = 1.3
    snap(app, "menu")
    app.username = ""
    app.open_username()
    app.name_pick = [6, 7]
    snap(app, "username")
    app.name_sure = True
    snap(app, "username_sure")
    app.username = "COSMICPENGUIN123"
    app.friends = ["SPEEDYPANDA123", "TURBOTACO456", "LUCKYDRAGON789"]
    app.friends_online = ["TURBOTACO456"]
    app.set_state("friends")
    snap(app, "friends")
    app.invite_from = "TURBOTACO456"
    app.set_state("invite")
    snap(app, "invite")
    game.VIEW["3d"] = True
    app.go_menu()
    snap(app, "menu3d")
    T.tap(app, *app.menu_buttons[0].rect.center)
    app.render()
    T.tap(app, *app.level_buttons[1].rect.center)
    for _ in range(20):
        app.step(1)
    app.bx, app.by = 80, 150
    snap(app, "play3d")

import base64, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_paddle_pals import new_app, game, pygame
def shot(app, name):
    app.render(); pygame.image.save(app.canvas, "/tmp/%s.png" % name)
    print("SHOT %s %s" % (name, base64.b64encode(open("/tmp/%s.png" % name, "rb").read()).decode()))
app = new_app()
for _ in range(20): app.step(1)
shot(app, "menu")
app.story = [{"hero": "emily", "chapter": 1}, None, {"hero": "rod", "chapter": 1}]
app.set_state("story_slots"); shot(app, "slots")
app.story_slot = 1; app.set_state("story_pick"); app.t = 0.3; shot(app, "pick")
app.story_slot = 0; app.set_state("story_home"); shot(app, "home")
app.set_state("story_slots"); app.confirm_delete = 2; shot(app, "delete")

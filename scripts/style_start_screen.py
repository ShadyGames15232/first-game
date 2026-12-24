"""Gives a pygbag game's web page a nicer loading and "tap to start" screen.

pygbag makes a plain page (light blue, green box). This swaps in a dark
arcade look with the game's title, matching the arcade start page.

Usage: python scripts/style_start_screen.py <path to index.html> <game folder name>
"""
import sys

path, folder = sys.argv[1], sys.argv[2]
title = folder.replace("-", " ").replace("_", " ").upper()
words = title.split()
first, rest = (words[0], " ".join(words[1:])) if len(words) > 1 else (title, "")

html = open(path, encoding="utf-8").read()


def swap(old, new, why):
    global html
    if old in html:
        html = html.replace(old, new)
    else:
        print("style_start_screen: could not change %s (pygbag page changed?)" % why)


# Always download the newest game: put this build's number on the game file's
# address so browsers can't reuse an old saved copy.
import os
build = os.environ.get("GITHUB_RUN_NUMBER") or os.environ.get("GITHUB_SHA", "")[:8] or "dev"
for ext in ("tar.gz", "apk"):
    swap('platform.fopen("%s.%s", "rb")' % (folder, ext),
         'platform.fopen("%s.%s?v=%s", "rb")' % (folder, ext, build), "fresh download (%s)" % ext)

# Friendlier words
swap('msg  = "Ready to start ! Please click/touch page"', 'msg  = "TAP TO PLAY!"', "start message")
swap('<div id="infobox">Loading, please wait ...</div>', '<div id="infobox">LOADING...</div>',
     "loading message")
swap('<title>%s</title>' % folder, '<title>%s</title>' % title.title(), "page title")
# Phones: stop pinch/double-tap zoom, which can swallow taps and look like a freeze
swap('<meta name="viewport" content="width=device-width, initial-scale=1.0">',
     '<meta name="viewport" content="width=device-width, initial-scale=1.0, '
     'maximum-scale=1.0, user-scalable=no, viewport-fit=cover">', "phone zoom")
swap('<meta name="viewport" content="height=device-height, initial-scale=1.0">', '',
     "second viewport line")
# Dark sides around the game instead of grey
swap('platform.document.body.style.background = "#7f7f7f"',
     'platform.document.body.style.background = "#120c26"', "game background")
# Hide the title screen once the player taps
swap("    # start async top level machinery",
     "    platform.window.splash.style.display = \"none\"\n"
     "    platform.document.getElementById(\"pp-mode\").style.display = \"none\"\n\n"
     "    # start async top level machinery",
     "hiding the title screen")

STYLE = """
<style id="arcade-style">
  html, body, canvas {
    /* no zooming, scrolling, text selecting or long-press menus on phones,
       so every tap goes straight to the game */
    touch-action: none; -webkit-user-select: none; user-select: none;
    -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent;
    overscroll-behavior: none;
  }
  body {
    background-color: #120c26 !important;
    background-image: radial-gradient(#2a2160 1px, transparent 1px) !important;
    background-size: 12px 12px !important;
    font-family: "Courier New", ui-monospace, monospace !important;
    overflow: hidden;
  }
  #splash {
    position: fixed; inset: 0; z-index: 1; color: #fff; text-align: center;
    pointer-events: none;
  }
  #splash .sp-title {
    position: absolute; top: 9vh; left: 0; right: 0; font-weight: bold;
    font-size: clamp(2.6rem, 14vw, 5rem); line-height: 1.05; letter-spacing: 4px;
  }
  #splash .sp-title span { display: block; text-shadow: 5px 5px 0 #000; }
  #splash .sp-title .a { color: #ffe040; }
  #splash .sp-title .b { color: #ff6096; }
  #splash .sp-court {
    position: absolute; top: 62vh; left: 50%; transform: translateX(-50%);
    width: min(70vw, 280px); height: 22vh; max-height: 170px;
    border: 3px solid #6e6eaa; background: #10183a; box-shadow: 6px 6px 0 #000;
  }
  #splash .sp-court i { position: absolute; display: block; }
  #splash .sp-court .p1 { width: 26px; height: 26px; border-radius: 50%; background: #ff6096; top: 8px;
    box-shadow: inset 0 0 0 5px #b03060;
    animation: slide1 2.4s steps(12) infinite alternate; }
  #splash .sp-court .p2 { width: 26px; height: 26px; border-radius: 50%; background: #40c8ff; bottom: 8px;
    box-shadow: inset 0 0 0 5px #1a7aa8;
    animation: slide2 2s steps(12) infinite alternate; }
  #splash .sp-court .ball { width: 10px; height: 10px; background: #ffe040;
    animation: bx 1.3s steps(13) infinite alternate, by 0.9s steps(9) infinite alternate; }
  #splash .sp-court .net { left: 6px; right: 6px; top: 50%; height: 0;
    border-top: 3px dashed #6e6eaa; }
  @keyframes slide1 { from { left: 8%; } to { left: 64%; } }
  @keyframes slide2 { from { left: 60%; } to { left: 10%; } }
  @keyframes bx { from { left: 10%; } to { left: 86%; } }
  @keyframes by { from { top: 18px; } to { top: calc(100% - 28px); } }
  #splash .sp-hint {
    position: absolute; bottom: 6vh; left: 0; right: 0; color: #b8b8e0;
    font-size: 1.1rem; font-weight: bold;
  }
  #infobox {
    left: 50% !important; top: 44vh !important; transform: translate(-50%, -50%);
    background: #ffe040 !important; color: #120c26 !important;
    border: 4px solid #fff; box-shadow: 6px 6px 0 #000;
    font: bold clamp(1.3rem, 6vw, 2rem) "Courier New", ui-monospace, monospace !important;
    letter-spacing: 3px; padding: 16px 30px !important; white-space: nowrap;
    animation: pulse 0.9s ease-in-out infinite alternate;
  }
  @keyframes pulse { from { transform: translate(-50%, -50%) scale(1); }
                     to { transform: translate(-50%, -50%) scale(1.07); } }
  #transfer {
    position: fixed; left: 0; right: 0; top: 52vh; z-index: 2;
  }
  #status { color: #b8b8e0 !important; margin: 0 !important; display: block !important;
    font-family: inherit; }
  #progress { width: min(60vw, 260px) !important; height: 14px !important; accent-color: #ffe040; }
</style>
"""

SPLASH = """
<div id="splash">
  <div class="sp-title"><span class="a">%s</span><span class="b">%s</span></div>
  <div class="sp-court"><i class="p1"></i><i class="net"></i><i class="ball"></i><i class="p2"></i></div>
  <div class="sp-hint">Tap the screen to start!</div>
</div>
""" % (first, rest)

# Online play: a small helper the game talks to. It uses the free PeerJS service to
# find the friend who typed the same code, then sends messages straight between
# the two devices. The first one to arrive "hosts" (runs the game).
ONLINE = """
<script src="https://cdn.jsdelivr.net/npm/peerjs@1/dist/peerjs.min.js"></script>
<script>
window.PPNET = (function () {
  var peer = null, conn = null, inbox = [], state = "idle", role = "", timer = null, gen = 0;
  function clear() {
    if (timer) { clearTimeout(timer); timer = null; }
    try { if (conn) conn.close(); } catch (e) {}
    try { if (peer) peer.destroy(); } catch (e) {}
    conn = null; peer = null; inbox = [];
  }
  function use(c, g) {
    conn = c;
    c.on("open", function () { if (g === gen) { state = "connected"; if (timer) { clearTimeout(timer); timer = null; } } });
    c.on("data", function (d) { if (g === gen) inbox.push(d); });
    c.on("close", function () { if (g === gen && state === "connected") state = "closed"; });
    c.on("error", function () { if (g === gen && state === "connected") state = "closed"; });
  }
  function host(id, g) {
    role = "host"; state = "waiting";
    peer = new Peer(id);
    peer.on("connection", function (c) { if (g !== gen) return; if (conn) { c.close(); return; } use(c, g); });
    peer.on("disconnected", function () { if (g === gen && state === "waiting") { try { peer.reconnect(); } catch (e) {} } });
    peer.on("error", function (err) {
      if (g !== gen) return;
      if (err.type === "unavailable-id") { clear(); join(id, g); }      // someone is already waiting: join them
      else if (state !== "connected") { state = "error"; }
    });
  }
  function join(id, g) {
    role = "guest"; state = "joining";
    peer = new Peer();
    peer.on("open", function () {
      if (g !== gen) return;
      use(peer.connect(id), g);
      timer = setTimeout(function () { if (g === gen && state !== "connected") { clear(); host(id, g); } }, 9000);
    });
    peer.on("error", function (err) {
      if (g !== gen) return;
      if (err.type === "peer-unavailable") { clear(); host(id, g); }   // nobody there after all: wait for them
      else if (state !== "connected") { state = "error"; }
    });
  }
  return {
    start: function (id) {
      clear(); gen += 1;
      if (typeof Peer === "undefined") { state = "error"; return; }
      try { host(id, gen); } catch (e) { state = "error"; }
    },
    status: function () { return state; },
    role: function () { return role; },
    send: function (text) { try { if (conn && state === "connected") conn.send(text); } catch (e) {} },
    poll: function () { var out = JSON.stringify(inbox); inbox = []; return out; },
    stop: function () { gen += 1; clear(); state = "idle"; role = ""; }
  };
})();
</script>
"""

# Friends: shows which friends have the game open and sends "let's play!" invites.
# Each player listens under their username. Only an invite is ever sent: no chat.
FRIENDS = """
<script>
window.PPFRIEND = (function () {
  var me = null, name = "", online = {}, invites = [], ready = false;
  function pid(n) { return "paddlepals-user-" + String(n).toLowerCase(); }
  function listen(n) {
    try { if (me) me.destroy(); } catch (e) {}
    ready = false; name = n;
    try { me = new Peer(pid(n)); } catch (e) { me = null; return; }
    me.on("open", function () { ready = true; });
    me.on("connection", function (c) {
      c.on("data", function (d) {
        if (typeof d === "string" && d.indexOf("invite:") === 0 && invites.length < 5) invites.push(d.slice(7, 30));
      });
      setTimeout(function () { try { c.close(); } catch (e) {} }, 5000);
    });
    me.on("disconnected", function () { try { me.reconnect(); } catch (e) {} });
    me.on("error", function (err) {
      if (err && err.type === "unavailable-id") {
        try { me.destroy(); } catch (e) {}
        me = new Peer(); me.on("open", function () { ready = true; });
      }
    });
  }
  function reach(n, msg) {
    if (!me || !ready) return;
    var c, done = false;
    try { c = me.connect(pid(n)); } catch (e) { return; }
    c.on("open", function () {
      done = true; online[n] = Date.now();
      if (msg) { try { c.send(msg); } catch (e) {} }
      setTimeout(function () { try { c.close(); } catch (e) {} }, 1500);
    });
    setTimeout(function () { if (!done) { delete online[n]; try { c.close(); } catch (e) {} } }, 6000);
  }
  return {
    start: function (n) { if (typeof Peer === "undefined") return; if (n !== name || !me) listen(n); },
    check: function (list) { try { JSON.parse(list).forEach(function (n) { reach(n, null); }); } catch (e) {} },
    online: function () {
      var out = [], now = Date.now();
      for (var k in online) if (now - online[k] < 30000) out.push(k);
      return JSON.stringify(out);
    },
    invite: function (n) {
      if (!me || !ready) return;
      var tries = 0;
      (function go() { reach(n, "invite:" + name); if (++tries < 3) setTimeout(go, 4000); })();
    },
    poll: function () { var out = JSON.stringify(invites); invites = []; return out; }
  };
})();
</script>
"""

# Voices: the game asks the device's built-in voice to say the story out loud,
# with a different pitch, speed and voice for each character.
VOICE = """
<script>
window.PPVOICE = (function () {
  var ok = ("speechSynthesis" in window);
  var FEMALE = /(female|samantha|victoria|karen|zira|susan|moira|tessa|fiona|allison|ava|serena|kate|libby|aria|jenny|sonia|natasha|google us english$)/i;
  var MALE = /(\bmale|daniel|alex|david|fred|mark|george|guy|ryan|tom|aaron|arthur|james|rishi|thomas)/i;
  function pick(kind) {
    var all = speechSynthesis.getVoices().filter(function (v) { return /^en/i.test(v.lang); });
    if (!all.length) return null;
    for (var i = 0; i < all.length; i++) {
      var n = all[i].name;
      if (kind === "f" && FEMALE.test(n)) return all[i];
      if (kind === "m" && MALE.test(n) && !FEMALE.test(n)) return all[i];
    }
    return all[0];
  }
  return {
    say: function (text, pitch, rate, kind, vol) {
      if (!ok) return;
      try {
        speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance(text);
        u.pitch = pitch; u.rate = rate; u.volume = vol;
        var v = pick(kind); if (v) u.voice = v;
        speechSynthesis.speak(u);
      } catch (e) {}
    },
    hush: function () { try { if (ok) speechSynthesis.cancel(); } catch (e) {} }
  };
})();
// phones only allow talking after a tap, so wake the voice up on the first tap
document.addEventListener("pointerdown", function wake() {
  try { var u = new SpeechSynthesisUtterance(" "); u.volume = 0; speechSynthesis.speak(u); } catch (e) {}
  document.removeEventListener("pointerdown", wake, true);
}, true);
</script>
"""

# Pick how to play on the start page: ARCADE (flat) or 3D. The game reads it.
MODES = """
<div id="pp-mode">
  <div class="pp-label">PICK A MODE</div>
  <button data-v="arcade">ARCADE</button><button data-v="3d">3D</button>
</div>
<style>
  #splash .sp-court { display: none; }
  #pp-mode { position: fixed; left: 0; right: 0; top: 64vh; z-index: 2147483647; text-align: center;
    pointer-events: auto; font-family: "Courier New", ui-monospace, monospace; }
  #pp-mode .pp-label { color: #b8b8e0; font-weight: bold; margin-bottom: 6px; }
  #pp-mode button { font: bold 1.2rem "Courier New", ui-monospace, monospace; margin: 0 8px;
    padding: 10px 18px; border: 3px solid #fff; box-shadow: 4px 4px 0 #000; cursor: pointer;
    background: #3a3a6a; color: #fff; }
  #pp-mode button.on { background: #40c8c8; color: #120c26; }
</style>
<script>
(function () {
  var box = document.getElementById("pp-mode");
  var pick = "arcade";
  try { pick = localStorage.getItem("paddle-pals-view") || "arcade"; } catch (e) {}
  function show() {
    box.querySelectorAll("button").forEach(function (b) {
      b.classList.toggle("on", b.getAttribute("data-v") === pick); });
  }
  box.querySelectorAll("button").forEach(function (b) {
    b.addEventListener("pointerdown", function () {
      pick = b.getAttribute("data-v");
      try { localStorage.setItem("paddle-pals-view", pick); } catch (e) {}
      show();
    }, true);
  });
  show();
})();
</script>
"""

if "</head>" not in html or "<body>" not in html:
    sys.exit("style_start_screen: page has no <head>/<body>, cannot style it")
html = html.replace("</head>", STYLE + ONLINE + FRIENDS + VOICE + "</head>", 1)
html = html.replace("<body>", "<body>" + SPLASH + MODES, 1)
open(path, "w", encoding="utf-8").write(html)
print("style_start_screen: styled", path)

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
     "    platform.window.splash.style.display = \"none\"\n\n    # start async top level machinery",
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

if "</head>" not in html or "<body>" not in html:
    sys.exit("style_start_screen: page has no <head>/<body>, cannot style it")
html = html.replace("</head>", STYLE + "</head>", 1)
html = html.replace("<body>", "<body>" + SPLASH, 1)
open(path, "w", encoding="utf-8").write(html)
print("style_start_screen: styled", path)

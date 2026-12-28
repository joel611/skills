"""Record a demo clip with a visible cursor, click ring and scroll indicator (Playwright, Python).

Copy to the temp folder, fill the CONFIG block and the FLOW section, run with a Python that has
Playwright installed. Never commit the copy. Playwright video does not draw the pointer, so the
overlay is injected into every page with add_init_script.
"""
import re
from playwright.sync_api import sync_playwright

# CONFIG
BASE = "http://127.0.0.1:8000"
OUT = "<tmp>/video"                  # the .webm lands here when the context closes
STATE = "<tmp>/state.json"           # saved login, outside the repo
VIEWPORT = {"width": 1280, "height": 900}

# The cursor is fixed: use these shapes as they are, never redraw or restyle them. The white shapes
# are the border that keeps the black arrow visible on dark pages.
CURSOR_SVG = """
<svg width="28" height="28" viewBox="0 0 28 28">
  <polygon fill="#FFFFFF" points="8.2,20.9 8.2,4.9 19.8,16.5 13,16.5 12.6,16.6 "/>
  <polygon fill="#FFFFFF" points="17.3,21.6 13.7,23.1 9,12 12.7,10.5 "/>
  <rect x="12.5" y="13.6" transform="matrix(0.9221 -0.3871 0.3871 0.9221 -5.7605 6.5909)" width="2" height="8"/>
  <polygon points="9.2,7.3 9.2,18.5 12.2,15.6 12.6,15.5 17.4,15.5 "/>
</svg>
"""

# Shown beside the cursor while something scrolls, with only the arrow for that direction visible.
# Fixed like the cursor: never redraw or restyle it.
SCROLL_SVG = """
<svg width="96" height="96" viewBox="26 32 156 156" fill="none" stroke="#000000" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="104" cy="110" r="77" fill="#FFFFFF" fill-opacity=".92" stroke-opacity=".15" stroke-width="2"/>
  <rect x="79" y="74" width="50" height="71" rx="25"/>
  <path d="M104 97v6"/>
  <path data-dir="up" d="M93 53l11-9 11 9"/>
  <path data-dir="down" d="M93 167l11 9 11-9"/>
  <path data-dir="left" d="M47 101l-9 11 9 11"/>
  <path data-dir="right" d="M161 101l9 11-9 11"/>
</svg>
"""

CURSOR_JS = """
(() => {
  const mk = () => {
    if (document.getElementById('__cur')) return;
    const c = document.createElement('div');
    c.id = '__cur';
    c.style.cssText = 'position:fixed;left:0;top:0;margin:-4.9px 0 0 -8.2px;width:28px;height:28px;z-index:2147483647;pointer-events:none;transform:translate(-100px,-100px)';
    c.innerHTML = `__CURSOR_SVG__`;
    document.documentElement.appendChild(c);
    const r = document.createElement('div');
    r.style.cssText = 'position:fixed;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;background:rgba(59,130,246,.45);z-index:2147483646;pointer-events:none;opacity:0;transition:opacity .25s, transform .25s';
    document.documentElement.appendChild(r);
    const s = document.createElement('div');
    s.style.cssText = 'position:fixed;width:96px;height:96px;z-index:2147483646;pointer-events:none;opacity:0;transition:opacity .2s';
    s.innerHTML = `__SCROLL_SVG__`;
    document.documentElement.appendChild(s);
    // Right and below the cursor, flipped to the other side near the viewport edge.
    const place = (x, y) => {
      s.style.left = (x + 124 > innerWidth ? x - 116 : x + 20) + 'px';
      s.style.top = (y + 124 > innerHeight ? y - 116 : y + 20) + 'px';
    };
    place(innerWidth / 2, innerHeight / 2);
    const last = new WeakMap();
    const dirOf = (dx, dy) => Math.abs(dy) >= Math.abs(dx) ? (dy > 0 ? 'down' : 'up') : (dx > 0 ? 'right' : 'left');
    let hide, wheelDir, wheelAt = -Infinity;
    window.addEventListener('wheel', e => { wheelDir = dirOf(e.deltaX, e.deltaY); wheelAt = performance.now(); }, { capture: true, passive: true });
    // Shown on 'scroll', so only when content really moved. Marquees and carousels scroll themselves:
    // after a wheel, accept only its direction. Without one, accept only the page (a scroll_into_view jump).
    window.addEventListener('scroll', e => {
      const el = e.target === document ? document.scrollingElement : e.target;
      const [x0, y0] = last.get(el) || [0, 0];
      const dx = el.scrollLeft - x0, dy = el.scrollTop - y0;
      last.set(el, [el.scrollLeft, el.scrollTop]);
      if (!dx && !dy) return;
      const dir = dirOf(dx, dy);
      if (performance.now() - wheelAt < 700 ? dir !== wheelDir : e.target !== document) return;
      s.querySelectorAll('[data-dir]').forEach(a => a.setAttribute('opacity', a.dataset.dir === dir ? 1 : 0));
      s.style.opacity = 1;
      clearTimeout(hide);
      hide = setTimeout(() => { s.style.opacity = 0; }, 700);
    }, true);
    window.addEventListener('mousemove', e => { window.__pos = [e.clientX, e.clientY]; place(e.clientX, e.clientY); c.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; }, true);
    window.addEventListener('mousedown', () => { r.style.opacity = 1; r.style.transform = 'scale(1.3)'; }, true);
    window.addEventListener('mouseup', () => { r.style.opacity = 0; r.style.transform = 'scale(1)'; }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mk); else mk();
})();
""".replace("__CURSOR_SVG__", CURSOR_SVG).replace("__SCROLL_SVG__", SCROLL_SVG)

with sync_playwright() as p:
    # Full Chromium renders on the GPU. The default headless shell renders in software and drops frames.
    b = p.chromium.launch(channel="chromium")

    # Log in in a throwaway context with no video, so the clip starts on the page under test.
    login = b.new_context(viewport=VIEWPORT)
    pg = login.new_page()
    pg.goto(BASE + "/<login-path>")
    pg.fill("input[type=email]", "<email>")
    pg.fill("input[type=password]", "<password>")
    pg.get_by_role("button", name="Sign in").click()
    pg.wait_for_url(re.compile(r"<post-login-path>"))
    login.storage_state(path=STATE)
    login.close()

    ctx = b.new_context(viewport=VIEWPORT, storage_state=STATE,
                        record_video_dir=OUT, record_video_size=VIEWPORT, record_video_fps=60)
    ctx.add_init_script(CURSOR_JS)
    pg = ctx.new_page()
    pg.goto(BASE + "/<page-under-test>")
    pg.get_by_role("button", name="<ready-control>").wait_for()
    pg.mouse.move(VIEWPORT["width"] / 2, VIEWPORT["height"] / 2)
    pg.wait_for_timeout(800)

    def go(loc, pause=450):
        """Glide the cursor to the element, pause, click. This is what makes the cursor visibly travel."""
        loc.scroll_into_view_if_needed()
        box = loc.bounding_box()
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=30)
        pg.wait_for_timeout(pause)
        pg.mouse.down()
        pg.wait_for_timeout(120)
        pg.mouse.up()
        pg.wait_for_timeout(500)

    cdp = ctx.new_cdp_session(pg)

    def scroll(dy=0, dx=0, speed=600):
        """Scroll whatever is under the cursor at `speed` px/s. Positive is down/right.
        For a nested pane, pg.mouse.move() over it first. Chromium's own scroll gesture moves on
        every frame. A loop of mouse.wheel() calls does not, and the clip stutters."""
        x, y = pg.evaluate("window.__pos")
        cdp.send("Input.synthesizeScrollGesture", {
            "x": x, "y": y, "xDistance": -dx, "yDistance": -dy, "speed": speed,
            "gestureSourceType": "mouse", "preventFling": True})
        pg.wait_for_timeout(500)

    # FLOW: one go() per click, scroll(600) to scroll, keyboard.type(text, delay=90) for typing, wait_for() on UI state
    # between steps, and end on the result for a few seconds.
    go(pg.get_by_role("button", name="<first-control>"))
    pg.get_by_text("<state after the click>").wait_for()
    pg.wait_for_timeout(3000)

    ctx.close()  # flushes the .webm into OUT
    b.close()

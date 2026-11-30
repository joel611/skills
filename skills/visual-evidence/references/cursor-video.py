"""Record a demo clip with a visible cursor and click ring (Playwright, Python).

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
    window.addEventListener('mousemove', e => { c.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; }, true);
    window.addEventListener('mousedown', () => { r.style.opacity = 1; r.style.transform = 'scale(1.3)'; }, true);
    window.addEventListener('mouseup', () => { r.style.opacity = 0; r.style.transform = 'scale(1)'; }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mk); else mk();
})();
""".replace("__CURSOR_SVG__", CURSOR_SVG)

with sync_playwright() as p:
    b = p.chromium.launch()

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
                        record_video_dir=OUT, record_video_size=VIEWPORT)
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

    # FLOW: one go() per click, keyboard.type(text, delay=90) for typing, wait_for() on UI state
    # between steps, and end on the result for a few seconds.
    go(pg.get_by_role("button", name="<first-control>"))
    pg.get_by_text("<state after the click>").wait_for()
    pg.wait_for_timeout(3000)

    ctx.close()  # flushes the .webm into OUT
    b.close()

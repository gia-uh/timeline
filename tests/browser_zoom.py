"""Run with Playwright and Chromium: python tests/browser_zoom.py [site URL]."""

import math
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


DAY = 86400000
URL = sys.argv[1] if len(sys.argv) > 1 else (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def bounds(page):
    return page.evaluate("() => {const {lo,hi}=currentView();return [lo,hi]}")


def plot_point(page, fraction):
    plot = page.locator(".railbox")
    plot.scroll_into_view_if_needed()
    box = plot.bounding_box()
    return box["x"] + fraction * box["width"], box["y"] + 85


def wheel(page, dy, fraction):
    before = bounds(page)
    page.mouse.move(*plot_point(page, fraction))
    page.mouse.wheel(0, dy)
    page.wait_for_function("old => currentView().hi-currentView().lo!==old", arg=before[1]-before[0])
    page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    return bounds(page)


def test_zoom(page):
    page.goto(URL + "#anio=2026")
    expect(page.locator("#heading")).to_have_text("2026")
    years = page.locator(".railbox")
    assert len(years.locator('[data-ids~="claude-ship"]').get_attribute("data-ids").split()) > 1
    fraction = .84
    lo, hi = bounds(page)
    anchor = lo + fraction * (hi-lo)
    lo2, hi2 = wheel(page, -28, fraction)
    assert .88 < (hi2-lo2)/(hi-lo) < 1
    assert abs(lo2 + fraction*(hi2-lo2)-anchor) < (hi2-lo2)*.003
    for _ in range(7):
        a,b = wheel(page, -100, fraction)
    assert 20 < (b-a)/DAY < 40
    a2,b2 = wheel(page, 35, fraction)
    assert b2-a2 > b-a
    page.get_by_role("link", name="Últimos 6 meses").click()
    expect(page.locator("#heading")).to_have_text("Últimos seis meses")
    nov = page.locator('#months a[href="#mes=2026-11"]')
    nov.click()
    expect(page.locator("#heading")).to_have_text("Noviembre de 2026")
    assert (bounds(page)[1]-bounds(page)[0])/DAY == 30
    expect(years.locator(".rail")).to_have_count(3)
    assert any("nov" in s for s in years.locator(".ruler").all_text_contents())
    assert len(years.locator('[data-ids~="claude-ship"]').get_attribute("data-ids").split()) < 4
    page.locator("#forward-window").click()
    expect(page.locator("#heading")).to_have_text("Diciembre de 2026")
    assert page.url.endswith("#mes=2026-12") and (bounds(page)[1]-bounds(page)[0])/DAY == 31
    page.locator("#back-window").click()
    expect(page.locator("#heading")).to_have_text("Noviembre de 2026")
    page.locator("#windows select").select_option("claude-ship")
    expect(page.locator("#event-title")).to_contain_text("Claude Ship")
    expect(page.locator("#heading")).to_have_text("Noviembre de 2026")
    page.locator("#lens").select_option("agentes")
    page.locator("#forward-window").click()
    expect(page.locator("#heading")).to_have_text("Diciembre de 2026")
    expect(page.locator("#lens")).to_have_value("agentes")
    page.goto(URL+"#mes=2024-02")
    expect(page.locator("#heading")).to_have_text("Febrero de 2024")
    assert (bounds(page)[1]-bounds(page)[0])/DAY == 29
    a,b = wheel(page,-18,.4)
    assert b-a<29*DAY
    page.locator("#forward-window").click()
    page.wait_for_function("old=>currentView().lo>old+86400000",arg=a)
    a2,b2=bounds(page)
    assert math.isclose(b2-a2,b-a,abs_tol=1)
    page.goto(URL+"#hito=turing")
    expect(page.locator("#heading")).to_have_text("1950")
    expect(page.locator("#event-title")).to_contain_text("Turing")
    print("Desktop: wheel at pointer, arbitrary widths, grouping, filters, leap month, paging, permalinks")


def test_touch(page):
    page.goto(URL+"#mes=2026-11")
    expect(page.locator("#heading")).to_have_text("Noviembre de 2026")
    x,y=plot_point(page,.5)
    cdp=page.context.new_cdp_session(page)
    def touch(kind,points):
        cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":[{"x":px,"y":y,"id":j+1} for j,px in enumerate(points)]})
    touch("touchStart",[x-38,x+38])
    for gap in (41,46,54,62,70):
        touch("touchMove",[x-gap,x+gap])
    touch("touchEnd",[])
    page.wait_for_function("currentView().hi-currentView().lo < 20*86400000")
    assert 15 < (bounds(page)[1]-bounds(page)[0])/DAY < 18
    assert page.evaluate("document.documentElement.scrollWidth===document.documentElement.clientWidth")
    page.goto(URL+"#mes=2026-10")
    expect(page.locator("#heading")).to_have_text("Octubre de 2026")
    x,y=plot_point(page,.5)
    touch("touchStart",[x+75])
    for distance in (65,40,15,-18,-50,-85):
        touch("touchMove",[x+distance])
    touch("touchEnd",[])
    expect(page.locator("#heading")).to_have_text("Noviembre de 2026")
    cdp.detach()
    print("Mobile: proportional two-finger pinch and one-finger calendar-month swipe")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, run in ((1400,test_zoom),(390,test_touch)):
            page = browser.new_page(viewport={"width":width,"height":920},has_touch=width==390,is_mobile=width==390,reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            run(page)
            assert not errors,errors
            page.close()
        browser.close()
    print("2 viewport sizes verified")

"""Verify the fullscreen timeline in Chromium. Pass an optional deployed URL."""
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else (Path(__file__).resolve().parents[1] / 'index.html').as_uri()
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for mobile in (False, True):
        page = browser.new_page(viewport={'width': 390 if mobile else 1280, 'height': 844 if mobile else 720},
                                has_touch=mobile, is_mobile=mobile)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        title = page.locator('.content h1')
        expect(title).to_have_text('Crecimiento de Internet')
        if mobile:
            cdp = page.context.new_cdp_session(page)
            for kind, x in [('touchStart', 290), ('touchMove', 235), ('touchMove', 140), ('touchEnd', 0)]:
                points = [{'x': x, 'y': 420}] if x else []
                cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': points})
        else:
            page.mouse.move(800, 390)
            page.mouse.down()
            page.mouse.move(510, 390, steps=6)
            page.mouse.up()
            initial = page.evaluate('span')
            page.mouse.move(800, 90)
            page.mouse.wheel(0, -110)
            page.wait_for_function('previous => span < previous', arg=initial)
        expect(title).to_have_text('Big data')
        page.goto(url + '#hito=turing')
        expect(title).to_contain_text('Turing')
        page.goto(url + '#semestre')
        page.wait_for_function('span === 184 * day')
        assert page.evaluate('events.length') >= 171
        assert not errors, errors
        page.close()
    browser.close()
print('2 viewport sizes verified')

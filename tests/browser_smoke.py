"""Safe offline browser checks for the statistical calculator; contacts no retailer."""
import os, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]/'site'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
try:
    with sync_playwright() as p:
        opts={'headless':True}
        if os.environ.get('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
        browser=p.chromium.launch(**opts)
        page=browser.new_page()
        external=[];page.on('request',lambda r:external.append(r.url) if not r.url.startswith(url) else None)
        page.goto(url)
        expect(page.locator('#decision')).to_have_text('ACCEPTED')
        expect(page.locator('#additional')).to_have_text('0')
        page.locator('#pass').fill('28')
        expect(page.locator('#decision')).to_have_text('Not calculated')
        expect(page.locator('#rate')).to_have_text('-')
        expect(page.locator('#additional')).to_have_text('-')
        page.get_by_role('button',name='Calculate').click()
        expect(page.locator('#decision')).to_have_text('INCONCLUSIVE')
        expect(page.locator('#additional')).to_have_text('1')
        page.locator('#fail').fill('-1')
        page.get_by_role('button',name='Calculate').click()
        expect(page.locator('#decision')).to_have_text('Invalid input')
        expect(page.locator('#error')).to_contain_text('nonnegative integer')
        expect(page.locator('#lower')).to_have_text('-')
        page.get_by_role('button',name='10 + 4 blocked').click()
        expect(page.locator('#decision')).to_have_text('INCONCLUSIVE')
        expect(page.locator('#excluded')).to_have_text('4')
        expect(page.locator('#completed')).to_have_text('10')
        expect(page.locator('#additional')).to_have_text('19')
        page.locator('#pass').fill('28')
        page.locator('#blocked').fill('972')
        page.get_by_role('button',name='Calculate').click()
        expect(page.locator('#additional')).to_have_text('Not reachable within 1,000 total')
        page.get_by_role('button',name='29 passes + 71 blocked').click()
        expect(page.locator('#decision')).to_have_text('ACCEPTED')
        expect(page.locator('#coverage')).to_have_text('29 / 100 (29.000%)')
        expect(page.locator('#sensitivity')).to_have_text('29.000% to 100.000%')
        page.locator('#pass').fill('0')
        expect(page.locator('#sensitivity')).to_have_text('-')
        expect(page.locator('#coverage')).to_have_text('-')
        page.get_by_role('button',name='Calculate').click()
        expect(page.locator('#rate')).to_have_text('N/A')
        expect(page.locator('#sensitivity')).to_have_text('0.000% to 100.000%')
        page.locator('#blocked').fill('0')
        page.get_by_role('button',name='Calculate').click()
        expect(page.locator('#coverage')).to_have_text('No attempts')
        expect(page.locator('#sensitivity')).to_have_text('N/A')
        mobile=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
        mobile.goto(url)
        assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not external,external
        browser.close()
    print('PASS: stale result invalidation, invalid inputs, blocked exclusion, mobile width and no external requests')
finally:
    server.shutdown()

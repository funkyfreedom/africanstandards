"""Save every view of the site as its own HTML page, plus sitemap.xml and robots.txt.

The site is one app (src/index.html) that draws each view in the browser. This script
opens it in headless Chrome, visits every view reachable by a link, and writes what it
shows to <path>/index.html at the repository root, for example states/kenya/index.html.
Search engines and link previews then get a real page with its own title, description
and canonical address. When a visitor opens a page, the app takes over as before.

Run from the repository root after changing src/index.html or the data files:
    pip install playwright && python3 -m playwright install chromium
    python3 pipeline/prerender.py
"""
import http.server, os, shutil, socketserver, sys, threading, urllib.parse
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'src', 'index.html')
SITE = 'https://africanstandards.org'
GENERATED = ['explore', 'states', 'sessions', 'mechanisms', 'topics', 'themes', 'types', 'standards', 'about', 'gaps', 'inventory', 'missing']
CHROME = os.environ.get('CHROME')  # optional path to a Chrome binary


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serve the data files and assets, and the app template for every page address."""
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.endswith('/') or path.endswith('/index.html'):
            body = open(TEMPLATE, 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()

    def log_message(self, *a):
        pass


def main():
    srv = socketserver.TCPServer(('127.0.0.1', 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{port}'

    for d in GENERATED:
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(**({'executable_path': CHROME} if CHROME else {}))
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(base + '/', wait_until='load')
        page.wait_for_function('window.AS && document.querySelector("#app h1, #app h2")', timeout=60000)
        k2p = page.evaluate('window.AS.K2P')

        todo, seen, written = ['home'], {'home'}, []
        while todo:
            key = todo.pop(0)
            page.evaluate('(k) => window.AS.go(k)', key)
            page.wait_for_function('!document.querySelector("#app .empty") || !/Opening/.test(document.querySelector("#app .empty").textContent)')
            if page.evaluate('window.AS.curKey()') != key:
                print('skipped (did not open):', key)
                continue
            if page.evaluate('/not in the record/.test(document.querySelector("#app").textContent)'):
                print('skipped (not in the record):', key)
                continue
            for k in page.evaluate('[...new Set([...document.querySelectorAll("a[data-k]")].map((a) => a.dataset.k))]'):
                if k not in seen and k in k2p:
                    seen.add(k)
                    todo.append(k)
            html = '<!DOCTYPE html>\n' + page.evaluate('document.documentElement.outerHTML')
            out = os.path.join(ROOT, k2p[key].strip('/'), 'index.html')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8').write(html)
            written.append(k2p[key])
        browser.close()
    srv.shutdown()

    order = sorted(written, key=lambda u: (u.count('/'), u))
    urls = ''.join(f'<url><loc>{SITE}{u}</loc></url>' for u in order)
    # the /caselaw section is written by caselaw_build.py, which lists its pages in caselaw/sitemap.txt
    cl = os.path.join(ROOT, 'caselaw', 'sitemap.txt')
    if os.path.exists(cl):
        urls += ''.join(f'<url><loc>{u.strip()}</loc></url>' for u in open(cl) if u.strip())
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    open(os.path.join(ROOT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    print(f'{len(written)} pages written, sitemap.xml and robots.txt updated')
    if errors:
        print('Script errors while rendering:', *errors[:10], sep='\n  ')
        sys.exit(1)


if __name__ == '__main__':
    main()

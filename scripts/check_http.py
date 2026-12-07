#!/usr/bin/env python3
"""Exercise the declared local static-serving contract, never a SPA fallback.

This finite loopback server uses port 0, explicit public/_redirects mappings,
known canonical routes and validated local assets only. It shuts down in a
finally block on success/failure. It is NOT proof of published Cloudflare Pages
routing, headers, caching, or deployment behavior. No browser or pip is needed.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import xml.etree.ElementTree as ET
import subprocess
import struct
import zlib

# Importing a read-only checker must not leave an incidental __pycache__.
sys.dont_write_bytecode = True
from check_site import (  # noqa: E402
    DIST, DOMAIN, ROUTES, Document, Project, check_404_document, content_checks,
    forbidden_path, links_and_resources, local_file, metadata_checks,
    normalized, output_path, require, schema_checks, sitemap_checks,
    validate_bytes,
)

MIME = {
    '.html': 'text/html; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.xml': 'application/xml; charset=utf-8',
    '.txt': 'text/plain; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.mjs': 'application/javascript; charset=utf-8',
    '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp',
    '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.ico': 'image/x-icon',
    '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf',
}


def content_type(path):
    return MIME.get(path.suffix.lower(), mimetypes.guess_type(path.name)[0] or 'application/octet-stream')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def handler_for(project, resources):
    # Freeze the allowlist up front: no arbitrary filesystem/directory serving.
    assets = {path: local_file(path) for path in resources}
    missing = (DIST / '404.html').read_bytes()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        server_version = 'ThreadfindsAcceptance/1.0'
        sys_version = ''

        def log_message(self, format, *args):
            pass

        def do_GET(self):
            self.respond(head=False)

        def do_HEAD(self):
            self.respond(head=True)

        def send_body(self, status, body, mime='text/html; charset=utf-8', head=False, headers=None):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
            self.send_header('Connection', 'close')
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            if not head:
                self.wfile.write(body)
            self.close_connection = True

        def not_found(self, head):
            self.send_body(404, missing, head=head, headers={'X-Robots-Tag': 'noindex, follow'})

        def respond(self, head):
            try:
                request = urlsplit(self.path)
                path = unquote(request.path, errors='strict')
            except (ValueError, UnicodeError):
                self.not_found(head)
                return
            if (request.scheme or request.netloc or not path.startswith('/') or
                    path.startswith('//') or '//' in path or '\x00' in path or '\\' in path or
                    any(part in {'.', '..'} or part.startswith('.') for part in path.strip('/').split('/')) or
                    forbidden_path(path)):
                self.not_found(head)
                return
            if path in project.redirects:
                destination, status = project.redirects[path]
                if request.query:
                    destination += '?' + request.query  # Ordinary queries are not tracking-filtered.
                self.send_body(status, b'', head=head, headers={'Location': destination})
                return
            if path in project.routes:
                file = output_path(path)
            elif path in assets:
                file = assets[path]
            else:
                # /404.html itself is also a true404, not a second 200 route.
                self.not_found(head)
                return
            self.send_body(200, file.read_bytes(), content_type(file), head=head)

    return Handler


class Client:
    def __init__(self, base):
        self.base = base
        self.requests = 0
        # Loopback must never be sent to an environment-configured outbound proxy.
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def get(self, path, agent='ThreadfindsAcceptance/1.0', method='GET'):
        require(path.startswith('/') and not path.startswith('//'), f'Unsafe probe path {path!r}')
        request = Request(self.base + path, method=method, headers={
            'User-Agent': agent, 'Accept': '*/*', 'Accept-Encoding': 'identity',
        })
        try:
            response = self.opener.open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            body = response.read()
            headers, status = response.headers, response.status
        self.requests += 1
        if method == 'HEAD':
            require(not body, f'{path}: HEAD must not send a body')
        else:
            require(headers.get('Content-Length') == str(len(body)), f'{path}: incorrect Content-Length')
        return status, headers, body

    def follow_known(self, alias, project):
        current = alias
        for _ in range(3):
            status, headers, body = self.get(current)
            if status not in {301, 302, 303, 307, 308}:
                return current, status, headers, body
            parsed = urlsplit(current)
            require(parsed.path in project.redirects, f'Undeclared redirect {current}')
            canonical, expected_status = project.redirects[parsed.path]
            expected = canonical + ('?' + parsed.query if parsed.query else '')
            require(status == expected_status and headers.get('Location') == expected, f'{current}: incorrect canonical mapping/query preservation')
            require(not urlsplit(expected).netloc and expected.startswith('/'), f'{current}: mapping left local origin')
            current = expected
        raise AssertionError(f'Redirect loop at {alias}')


def assert_mime(headers, mime, label):
    require(headers.get_content_type() == mime, f'{label}: MIME {headers.get("Content-Type")!r}, expected {mime}')
    require(headers.get('X-Content-Type-Options') == 'nosniff', f'{label}: missing nosniff')


def assert_head(client, path, status, body_length, mime):
    actual, headers, body = client.get(path, method='HEAD')
    require(actual == status and not body and headers.get('Content-Length') == str(body_length), f'{path}: incorrect HEAD status/length/body')
    assert_mime(headers, mime, path + ' HEAD')
    return headers


def verify_routes(client, project):
    agents = (
        'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
        'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)',
        'Twitterbot/1.0',
        'ThreadfindsAcceptance-NoJavaScript/1.0',
    )
    for route in sorted(ROUTES):
        expected = output_path(route).read_bytes()
        status, headers, body = client.get(route)
        require(status == 200 and body == expected, f'{route}: missing/wrong canonical raw HTTP document')
        assert_mime(headers, 'text/html', route)
        doc = Document(body.decode('utf-8'), 'HTTP ' + route)
        require(normalized(doc.one('title').text()) == project.sources[route]['title'], f'{route}: incorrect raw HTTP title')
        require(doc.one('link', rel='canonical').attrs.get('href') == DOMAIN + route, f'{route}: wrong raw HTTP canonical')
        content_checks(doc, route, project.sources[route])
        assert_head(client, route, 200, len(expected), 'text/html')
        for agent in agents:
            status, headers, body = client.get(route, agent=agent)
            require(status == 200 and body == expected, f'{route}: bot/social/no-JS client received different or empty SSR: {agent}')
            assert_mime(headers, 'text/html', route + ' bot/no-JS')
        status, headers, body = client.get(route + '?q=size&ordinary=keep%20this&x=1&x=2')
        require(status == 200 and body == expected, f'{route}: ordinary query unexpectedly changes canonical SSR or route status')


def verify_redirects(client, project):
    query = 'q=fit%20review&ordinary=keep%2Bthis&x=1&x=2'
    for alias, (canonical, expected_status) in sorted(project.redirects.items()):
        for suffix in ('', '?' + query):
            probe = alias + suffix
            destination = canonical + suffix
            status, headers, body = client.get(probe)
            require(status == expected_status and headers.get('Location') == destination and not body, f'{probe}: incorrect declared canonical redirect')
            head = assert_head(client, probe, expected_status, 0, 'text/html')
            require(head.get('Location') == destination, f'{probe}: HEAD loses canonical target/query')
            final, status, headers, body = client.follow_known(probe, project)
            require(final == destination and status == 200 and body == output_path(canonical).read_bytes(), f'{probe}: mapping did not terminate at its exact canonical document')


def verify_assets(client, project, resources):
    for resource in sorted(resources):
        path = local_file(resource)
        validate_bytes(path)
        expected = path.read_bytes()
        status, headers, body = client.get(resource)
        require(status == 200 and body == expected and (body or resource == '/vp-icons.css'), f'{resource}: missing/empty/changed HTTP asset')
        mime = content_type(path).split(';', 1)[0]
        assert_mime(headers, mime, resource)
        assert_head(client, resource, 200, len(expected), mime)
        if resource == '/manus-routes.json':
            require(json.loads(body) == project.manifest, 'HTTP JSON manifest does not exactly match public source')
        elif resource == '/sitemap.xml':
            root = ET.fromstring(body)
            urls = [n.text for n in root.iter() if n.tag.rsplit('}', 1)[-1] == 'loc']
            require(len(urls) == len(set(urls)) == len(ROUTES) and set(urls) == {DOMAIN + r for r in ROUTES}, 'HTTP sitemap has extra/missing/noncanonical/noindex URLs')
        elif resource == '/robots.txt':
            text = body.decode('utf-8')
            require(re.findall(r'^Sitemap:\s*(\S+)\s*$', text, re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'HTTP robots has wrong sitemap')
            require(re.search(r'^Allow:\s*/\s*$', text, re.M | re.I), 'HTTP robots does not allow public content')
    # Asset query strings must not turn a real asset into a route/HTML fallback.
    sample = '/images/sugargoo-category-cover.webp'
    status, headers, body = client.get(sample + '?ordinary=1')
    require(status == 200 and body == local_file(sample).read_bytes(), 'Image query changed asset bytes/status')
    assert_mime(headers, 'image/webp', sample + ' query')


def verify_missing(client, project):
    paths = {
        '/does-not-exist', '/does-not-exist/', '/does-not-exist.html',
        '/posts/does-not-exist', '/posts/does-not-exist/', '/posts/does-not-exist.html',
        '/posts/reading-a-spreadsheet/missing', '/404', '/404.html', '/404/',
        '/assets/missing.js', '/images/missing.webp', '/fonts/missing.woff2',
        '/manus-routes.json/', '/images/threadfinds-mark.png/',
        '/scripts/check_site.py', '/scripts/check_http.py', '/.vitepress/config.mjs',
        '/node_modules/vitepress/package.json', '/.git/config', '/_redirects', '/_headers',
        '/%2e%2e/plan.md', '/images/%2e%2e/plan.md', '/images%5c..%5cplan.md',
        '/about//', '/about/index.html', '/posts/', '/images/', '/assets/',
        '/missing?ordinary=keep%20this', '/index.htm',
    }
    for stem in ('README', 'plan', 'TODO', 'research', 'research-notes', 'ASSET-SOURCES'):
        paths.update('/' + stem + suffix for suffix in ('', '/', '.html', '.md'))
    expected = (DIST / '404.html').read_bytes()
    for path in sorted(paths):
        status, headers, body = client.get(path)
        require(status == 404 and not headers.get('Location'), f'{path}: missing/internal path must be a true404, never SPA200/redirect')
        require(body == expected and body != output_path('/').read_bytes(), f'{path}: must serve exact built 404, never homepage fallback')
        assert_mime(headers, 'text/html', path)
        require('noindex' in (headers.get('X-Robots-Tag') or '').lower(), f'{path}: noindex response header is missing')
        check_404_document(Document(body.decode('utf-8'), 'HTTP ' + path))
        head = assert_head(client, path, 404, len(expected), 'text/html')
        require('noindex' in (head.get('X-Robots-Tag') or '').lower(), f'{path}: HEAD loses noindex')
    for agent in ('Googlebot/2.1', 'ThreadfindsAcceptance-NoJavaScript/1.0'):
        status, headers, body = client.get('/posts/no-script-missing', agent=agent)
        require(status == 404 and body == expected, 'Missing-page bot/no-JS response must be the same true404')
        check_404_document(Document(body.decode('utf-8'), 'no-JS/bot HTTP 404'))
    return len(paths)


def main():
    project = Project()
    metadata_checks(project)
    schema_checks(project)
    sitemap_checks(project)
    check_404_document(project.not_found)
    _, resources = links_and_resources(project)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(project, resources))
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05},
                    name='finite-threadfinds-http-check', daemon=True)
    started = False
    try:
        thread.start()
        started = True
        host, port = server.server_address[:2]
        client = Client(f'http://{host}:{port}')
        verify_routes(client, project)
        verify_redirects(client, project)
        verify_assets(client, project, resources)
        missing_count = verify_missing(client, project)
        print(f'PASS: {len(ROUTES)} canonical raw-HTML routes, HEAD, identical Googlebot/Facebook/Twitter/no-JS SSR; {len(project.redirects)} explicit aliases preserve ordinary queries.')
        print(f'PASS: {len(resources)} exact-byte/MIME local resources including JSON manifest/sitemap/robots; {missing_count} internal/missing true404 probes with no-JS fallback, noindex and HEAD.')
        print(f'Completed {client.requests} bounded loopback HTTP requests. The finite server is shut down on success/failure.')
        print('Scope: declared LOCAL static-serving contract only; this is NOT proof of published Cloudflare Pages routing, headers, caching, or deployment behavior.')
    finally:
        if started:
            server.shutdown()
        server.server_close()
        if started:
            thread.join(timeout=5)
            require(not thread.is_alive(), 'Finite HTTP checker thread failed to stop')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, TypeError, AttributeError,
            ET.ParseError, zlib.error, struct.error, subprocess.SubprocessError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)

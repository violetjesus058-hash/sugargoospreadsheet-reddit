#!/usr/bin/env python3
"""Validate Threadfinds' actual VitePress build using Python's standard library.

Run after ``pnpm build``. One bounded Node import reads the project's own trusted
ES modules; downloaded HTML/JavaScript is never evaluated. Source guards are
read-only signals, not browser/layout, image-semantic, or interaction tests.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import fnmatch
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / '.vitepress' / 'dist'
DOMAIN = 'https://sugargoospreadsheet-reddit.com'
SITE_NAME = 'Sugargoo Spreadsheet Reddit'
PRODUCT_HOST = 'productsite-8wf.pages.dev'
DISCORD = 'https://discord.gg/jtc399kUQV'
ROUTES = frozenset({
    '/', '/posts/reading-a-spreadsheet', '/posts/when-fit-reviews-disagree',
    '/posts/shipping-screenshots-need-context', '/community-guide', '/about',
    '/privacy-policy',
})
CAMPAIGNS = frozenset({
    'nav', 'nav_category', 'hero', 'category', 'sidebar', 'sidebar_category',
    'post_sheet', 'post_fit', 'post_shipping', 'guide', 'footer_cta',
    'footer_category', 'footer_brand', 'comments_category',
})
INTERNAL_DOCS = {'README', 'plan', 'TODO', 'research-notes', 'ASSET-SOURCES'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
        'meta', 'param', 'source', 'track', 'wbr'}
BLOCK = {'article', 'aside', 'blockquote', 'br', 'details', 'div', 'figcaption',
         'figure', 'footer', 'h1', 'h2', 'h3', 'h4', 'header', 'li', 'main',
         'nav', 'ol', 'p', 'section', 'summary', 'ul'}
ASSET_SUFFIXES = {'.css', '.js', '.mjs', '.json', '.xml', '.txt', '.svg', '.png',
                  '.webp', '.jpg', '.jpeg', '.ico', '.woff', '.woff2', '.ttf', '.otf'}
INVISIBLE = str.maketrans('', '', '\u200b\u200c\u200d\ufeff')


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def normalized(value):
    return ' '.join(str(value).translate(INVISIBLE).split())


@dataclass(eq=False)
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    parent: Element | None = None

    def walk(self, tag=None):
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.walk(tag)

    def has_class(self, name):
        return name in (self.attrs.get('class') or '').split()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def text(self, include_noscript=False, raw=False):
        if not raw:
            if self.tag in {'script', 'style', 'template'}:
                return ''
            if self.tag == 'noscript' and not include_noscript:
                return ''
            if self.has_class('header-anchor') or 'hidden' in self.attrs or self.attrs.get('aria-hidden') == 'true':
                return ''
            if re.search(r'(?:display\s*:\s*none|visibility\s*:\s*hidden)', self.attrs.get('style') or '', re.I):
                return ''
        result = []
        for child in self.children:
            if isinstance(child, str):
                result.append(child)
            else:
                text = child.text(include_noscript, raw)
                result.append((' ' + text + ' ') if child.tag in BLOCK else text)
        return ''.join(result)


def ordinary(node):
    return not any(n.tag in {'noscript', 'template', 'script', 'style'} for n in node.ancestors())


class Document(HTMLParser):
    def __init__(self, html, label='<HTML>'):
        super().__init__(convert_charrefs=True)
        self.label = label
        self.root = Element('document')
        self.stack = [self.root]
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        keys = [key for key, _ in attrs]
        require(len(keys) == len(set(keys)), f'{self.label}: duplicate attributes on <{tag}>')
        node = Element(tag, dict(attrs), parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def all(self, tag=None):
        return list(self.root.walk(tag))

    def one(self, tag=None, **attrs):
        nodes = [n for n in self.all(tag) if all(n.attrs.get(k.replace('_', '-')) == v for k, v in attrs.items())]
        require(len(nodes) == 1, f'{self.label}: expected one {tag or "element"} {attrs}, found {len(nodes)}')
        return nodes[0]

    def by_class(self, name):
        return [n for n in self.all() if n.has_class(name)]


def one_class(doc, name):
    nodes = doc.by_class(name)
    require(len(nodes) == 1, f'{doc.label}: expected one .{name}, found {len(nodes)}')
    return nodes[0]


def output_path(route):
    return DIST / ('index.html' if route == '/' else route.lstrip('/') + '.html')


def forbidden_path(path):
    stems = {s.casefold() for s in INTERNAL_DOCS} | {'research'}
    for part in unquote(path).strip('/').split('/'):
        lower = part.casefold()
        if lower in {'scripts', '.vitepress', 'node_modules', '.git', 'research'}:
            return True
        if any(lower == s or lower.startswith(s + '.') for s in stems):
            return True
    return False


def frontmatter(path):
    text = path.read_text(encoding='utf-8')
    match = re.match(r'\A---\s*\n(.*?)\n---(?:\s*\n|$)', text, re.S)
    if match is None:
        raise AssertionError(f'{path.relative_to(ROOT)}: missing frontmatter')
    values = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, colon, value = line.partition(':')
        require(colon and key.strip() not in values, f'{path.name}: invalid/duplicate frontmatter field')
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        values[key.strip()] = value
    for key in ('title', 'description'):
        require(isinstance(values.get(key), str) and normalized(values[key]), f'{path.name}: missing {key}')
    values['body'] = text[match.end():]
    return values


def source_checks():
    config = (ROOT / '.vitepress/config.mjs').read_text(encoding='utf-8')
    match = re.search(r'srcExclude\s*:\s*\[([^\]]*)\]', config, re.S)
    if match is None:
        raise AssertionError('config: srcExclude must explicitly exclude internal documents')
    excludes = re.findall(r"['\"]([^'\"]+)['\"]", match.group(1))
    for stem in INTERNAL_DOCS:
        require(any(fnmatch.fnmatchcase(stem + '.md', p) for p in excludes), f'config: {stem}.md is not excluded')
    sources = {}
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in {'node_modules', 'public', 'scripts', 'tests'}]
        for filename in files:
            if not filename.endswith('.md'):
                continue
            path = Path(folder) / filename
            relative = path.relative_to(ROOT).as_posix()
            if any(fnmatch.fnmatchcase(relative, p) for p in excludes):
                continue
            route = '/' if relative == 'index.md' else '/' + re.sub(r'(?:/index)?\.md$', '', relative).rstrip('/')
            require(route not in sources, f'Duplicate Markdown route {route}')
            sources[route] = frontmatter(path)
    require(set(sources) == ROUTES, f'Source route set differs: {sorted(set(sources) ^ ROUTES)}')
    return sources


def read_redirects(routes=ROUTES):
    expected = {'/index.html': '/'}
    expected.update({route + suffix: route for route in routes if route != '/' for suffix in ('/', '.html')})
    mappings = {}
    for line in (ROOT / 'public/_redirects').read_text(encoding='utf-8').splitlines():
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        require(len(parts) == 3, f'_redirects: expected explicit three-column mapping: {line}')
        alias, target, status = parts
        require(alias not in mappings and expected.get(alias) == target and status == '301', f'_redirects: unexpected/duplicate mapping: {line}')
        mappings[alias] = (target, int(status))
    require(set(mappings) == set(expected), f'_redirects: missing canonical aliases: {sorted(set(expected) - set(mappings))}')
    return mappings


def load_theme_data():
    # Trusted checked-in modules only; do not eval raw downloaded website code.
    program = """
import * as desk from './.vitepress/theme/desk-data.js';
import * as catalog from './.vitepress/theme/catalog-data.js';
import {categoryComments} from './.vitepress/theme/category-comments.js';
console.log(JSON.stringify({domain:desk.domain,siteName:desk.siteName,faq:desk.faq,posts:desk.posts,
  categories:catalog.categories,brands:catalog.brands,brandName:catalog.siteName,
  discord:catalog.discord,productRel:catalog.productRel,categoryComments}));
"""
    result = subprocess.run(['node', '--input-type=module', '-e', program], cwd=ROOT,
                            capture_output=True, text=True, timeout=20, check=True)
    return json.loads(result.stdout)


class Project:
    def __init__(self):
        require(DIST.is_dir(), 'Missing .vitepress/dist; run pnpm build before either checker.')
        self.routes = ROUTES
        self.sources = source_checks()
        self.redirects = read_redirects()
        self.manifest = json.loads((ROOT / 'public/manus-routes.json').read_text(encoding='utf-8'))
        require(isinstance(self.manifest, dict) and set(self.manifest) == {'routes'}, 'Manifest must contain the routes array only')
        entries = self.manifest['routes']
        require(isinstance(entries, list) and len(entries) == len(ROUTES), 'Manifest must contain exactly seven routes')
        require(all(isinstance(e, dict) and set(e) == {'path', 'title'} for e in entries), 'Manifest entries need path and title only')
        paths = [e['path'] for e in entries]
        require(all(isinstance(p, str) for p in paths) and len(set(paths)) == len(ROUTES) and set(paths) == ROUTES, 'Manifest route set must be exactly the seven declared clean routes')
        for entry in entries:
            require(isinstance(entry['title'], str) and len(normalized(entry['title']).split()) >= 2, f'Manifest: missing meaningful navigation title for {entry["path"]}')
        for route in ROUTES:
            require(output_path(route).is_file(), f'Missing built HTML for {route}; run pnpm build')
        self.html = {r: output_path(r).read_text(encoding='utf-8') for r in sorted(ROUTES)}
        self.docs = {r: Document(html, r) for r, html in self.html.items()}
        self.not_found_html = (DIST / '404.html').read_text(encoding='utf-8')
        self.not_found = Document(self.not_found_html, '/404.html')
        self.data = load_theme_data()


def word_count(node):
    return len(re.findall(r"\b\w+(?:[’'-]\w+)*\b", node.text(), re.UNICODE))


def check_ids(doc):
    ids = [n.attrs['id'] for n in doc.all() if 'id' in n.attrs]
    require(all(isinstance(i, str) and i.strip() for i in ids) and len(ids) == len(set(ids)), f'{doc.label}: empty/duplicate IDs: {[i for i, count in Counter(ids).items() if count > 1]}')
    for node in doc.all():
        for attr in ('aria-labelledby', 'aria-describedby', 'aria-controls'):
            for target in (node.attrs.get(attr) or '').split():
                require(target in ids, f'{doc.label}: broken {attr} reference {target}')
        if node.tag == 'label' and node.attrs.get('for'):
            require(node.attrs['for'] in ids, f'{doc.label}: label references missing input')


def content_checks(doc, route, source):
    brand = one_class(doc, 'brand')
    require(brand.tag == 'a' and brand.attrs.get('href') == '/', f'{route}: header wordmark must link to the site home')
    require(normalized(brand.text()) == SITE_NAME and brand.attrs.get('aria-label') == SITE_NAME + ' home', f'{route}: header wordmark must display the repository-related site name')
    marks = list(brand.walk('img'))
    require(len(marks) == 1 and marks[0].attrs.get('alt') == SITE_NAME + ' independent site mark', f'{route}: header mark needs an accurate accessible name')
    headings = [n for n in doc.all('h1') if ordinary(n)]
    require(len(headings) == 1 and normalized(headings[0].text()), f'{route}: exactly one meaningful initial-HTML H1 is required')
    mains = [n for n in doc.all('main') if ordinary(n)]
    require(len(mains) == 1 and headings[0] in list(mains[0].walk()), f'{route}: expected one main containing the H1')
    main = mains[0]
    require(any(normalized(n.text()) for n in main.walk('h2')), f'{route}: main content needs actual H2 sections')
    for level in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
        for heading in doc.all(level):
            require(normalized(heading.text()), f'{route}: empty {level} heading')
    if route == '/':
        require(SITE_NAME in normalized(headings[0].text()), 'Homepage H1 must identify the site')
        require(word_count(main) >= 450, 'Homepage SSR content is too short; footer/sidebar text does not count')
        for target in ('start-here', 'topics', 'faq-heading'):
            doc.one(id=target)
        require(len(doc.by_class('feed-post')) == 3, 'All three original reading notes must exist before hydration/search')
        for post in doc.by_class('feed-post'):
            require(word_count(post) >= 35, 'SSR reading-note card lacks real copy')
    else:
        require(normalized(headings[0].text()) == normalized(source['title']), f'{route}: H1 differs from source title')
        article = one_class(doc, 'article-content')
        minimum = 400 if route.startswith('/posts/') else 160
        require(word_count(article) >= minimum, f'{route}: only {word_count(article)} article words; need {minimum}, excluding shared chrome')
        require(len(list(article.walk('p'))) >= 4 and len(list(article.walk('h2'))) >= 2, f'{route}: lacks substantive article paragraphs/sections')
        if route.startswith('/posts/'):
            citations = [n for n in article.walk('a') if urlsplit(n.attrs.get('href') or '').scheme == 'https'
                         and urlsplit(n.attrs['href']).netloc not in {urlsplit(DOMAIN).netloc, PRODUCT_HOST, 'discord.gg'}]
            require(len(citations) >= 2, f'{route}: needs actual linked factual sources')
    check_ids(doc)
    text = normalized(doc.root.text())
    require(not re.search(r'\b(?:lorem ipsum|coming soon|placeholder image|insert content here)\b', text, re.I), f'{route}: placeholder content remains')
    require(not re.search(r'\b\d[\d,.]*\s*[kKmM]?\s+(?:upvotes?|downvotes?|votes?|comments?|members?|online users?)\b|\b(?:votes?|comments?|members?)\s*:\s*\d', text, re.I), f'{route}: fabricated forum activity/counts are not allowed')
    for control in doc.all('button') + doc.all('summary'):
        label = normalized(control.attrs.get('aria-label') or control.text()).casefold()
        require(label and label not in {'menu', 'open menu', 'close menu', 'toggle menu', 'navigation menu'}, f'{route}: empty or forbidden outer Menu control')
        require(not re.search(r'\b(?:upvote|downvote|log in|sign in|submit post|post comment)\b', label), f'{route}: unsupported fake forum control {label!r}')
    for detail in doc.all('details'):
        require(not any(n.tag == 'details' for n in detail.ancestors()), f'{route}: nested disclosure/Menu structure')
    for form in doc.all('form'):
        require((form.attrs.get('method') or 'get').lower() == 'get' and form.attrs.get('role') == 'search', f'{route}: unsupported submission form')


def meta_value(doc, key, property=False):
    node = doc.one('meta', **({'property': key} if property else {'name': key}))
    value = node.attrs.get('content')
    require(isinstance(value, str) and normalized(value), f'{doc.label}: empty metadata {key}')
    return value


def metadata_checks(project):
    values = {key: [] for key in ('title', 'description', 'canonical', 'og:title', 'og:description', 'og:url', 'twitter:title', 'twitter:description')}
    for route, doc in project.docs.items():
        title = normalized(doc.one('title').text())
        description = meta_value(doc, 'description')
        canonical = doc.one('link', rel='canonical').attrs.get('href')
        require(title == project.sources[route]['title'], f'{route}: wrong route-level title {title!r}')
        require(description == project.sources[route]['description'] and len(description.split()) >= 12, f'{route}: wrong/insubstantial description')
        require(canonical == DOMAIN + route, f'{route}: wrong canonical {canonical!r}')
        for key, value, prop in [('og:title', title, True), ('og:description', description, True),
                                 ('og:url', canonical, True), ('twitter:title', title, False),
                                 ('twitter:description', description, False)]:
            actual = meta_value(doc, key, prop)
            require(actual == value, f'{route}: {key} mismatch')
            values[key].append(actual)
        require(meta_value(doc, 'og:type', True) == ('website' if route == '/' else 'article'), f'{route}: wrong OG type')
        require(meta_value(doc, 'og:site_name', True) == SITE_NAME, f'{route}: wrong OG site identity')
        require(meta_value(doc, 'twitter:card') in {'summary', 'summary_large_image'}, f'{route}: unsupported Twitter card')
        image = meta_value(doc, 'og:image', True)
        require(image == meta_value(doc, 'twitter:image') and image.startswith(DOMAIN + '/'), f'{route}: social image must be the same real local asset')
        require(len(meta_value(doc, 'og:image:alt', True).split()) >= 4, f'{route}: missing descriptive social image alt')
        require(doc.one('html').attrs.get('lang', '').lower().startswith('en'), f'{route}: missing English language')
        require(doc.one('meta', name='viewport').attrs.get('content'), f'{route}: missing viewport')
        verification = [node for node in doc.all('meta') if node.attrs.get('name') == 'google-site-verification']
        if route == '/':
            require(len(verification) == 1, 'Homepage must have exactly one Google verification meta')
            require(verification[0].attrs.get('content') == 'uk8chnzT8gWnFdG99MCQiI4rMCBz97byPyt5gB0Hy0A', 'Wrong Google verification value')
            require(verification[0].parent.tag == 'head', 'Google verification must be inside head')
            html = project.html[route]
            require(html.index('name="google-site-verification"') < html.index('</head>') < html.index('<body'), 'Google verification must precede the first body')
        else:
            require(not verification, f'{route}: homepage-only Google verification leaked to an inner page')
        for node in doc.all('meta'):
            if (node.attrs.get('name') or '').lower() in {'robots', 'googlebot'}:
                require('noindex' not in (node.attrs.get('content') or '').lower(), f'{route}: indexable content is noindex')
        values['title'].append(title)
        values['description'].append(description)
        values['canonical'].append(canonical)
    for key, items in values.items():
        require(len(set(items)) == len(ROUTES), f'All seven content routes must have unique {key}')
    require(normalized(project.docs['/'].one('title').text()) == SITE_NAME + ' — Community Finds 2027', 'Wrong homepage title/edition')
    require(not any(node.attrs.get('name') == 'google-site-verification' for node in project.not_found.all('meta')), '404 must not contain homepage Google verification')


def schema_objects(doc):
    def flatten(value):
        if isinstance(value, list):
            for child in value:
                yield from flatten(child)
        elif isinstance(value, dict):
            if '@type' in value:
                yield value
            for child in value.values():
                if isinstance(child, (list, dict)):
                    yield from flatten(child)
    objects = []
    for script in doc.all('script'):
        if (script.attrs.get('type') or '').lower() == 'application/ld+json':
            objects.extend(flatten(json.loads(script.text(raw=True))))
    return objects


def schema_checks(project):
    expected = [(normalized(x['question']), normalized(x['answer'])) for x in project.data['faq']]
    require(len(expected) == len(set(q for q, _ in expected)) == 6, 'desk-data.js must define exactly six distinct FAQ questions')
    home = project.docs['/']
    area = one_class(home, 'desk-faq')
    details = list(area.walk('details'))
    require(len(details) == 6, 'Homepage must expose exactly six native FAQ disclosures')
    visible = []
    for detail in details:
        questions = list(detail.walk('summary'))
        answers = [n for n in detail.children if isinstance(n, Element) and n.tag != 'summary']
        require(len(questions) == 1 and answers, 'FAQ lacks a visible question/answer')
        visible.append((normalized(questions[0].text()), normalized(' '.join(n.text() for n in answers))))
        for node in detail.walk():
            require('hidden' not in node.attrs and not re.search(r'display\s*:\s*none', node.attrs.get('style') or '', re.I), 'FAQ may not be a hidden schema-only copy')
    require(visible == expected, 'Visible homepage FAQ differs from the six desk-data.js entries')
    schemas = [s for s in schema_objects(home) if s.get('@type') == 'FAQPage']
    require(len(schemas) == 1, 'Homepage must have exactly one FAQPage schema')
    entities = schemas[0].get('mainEntity', [])
    require(isinstance(entities, list) and len(entities) == 6, 'FAQPage must contain exactly six questions')
    actual = []
    for entity in entities:
        answer = entity.get('acceptedAnswer', {})
        require(entity.get('@type') == 'Question' and answer.get('@type') == 'Answer', 'Invalid FAQ Question/Answer schema types')
        actual.append((normalized(entity.get('name', '')), normalized(Document(answer.get('text', '')).root.text())))
    require(actual == visible == expected, 'FAQ schema, rendered FAQ and source data must match exactly in order')
    for route, doc in project.docs.items():
        if route == '/':
            continue
        objects = schema_objects(doc)
        require(not any(o.get('@type') == 'FAQPage' for o in objects), f'{route}: copied homepage FAQ schema')
        crumbs = [o for o in objects if o.get('@type') == 'BreadcrumbList']
        require(len(crumbs) == 1, f'{route}: expected one BreadcrumbList')
        items = crumbs[0].get('itemListElement', [])
        require(all(isinstance(x, dict) and x.get('@type') == 'ListItem' for x in items), f'{route}: invalid breadcrumb items')
        actual = [(x.get('position'), x.get('name'), x.get('item')) for x in items]
        require(actual == [(1, SITE_NAME, DOMAIN + '/'), (2, project.sources[route]['title'], DOMAIN + route)], f'{route}: incorrect breadcrumb schema')
        visible = one_class(doc, 'breadcrumbs')
        require(any(n.attrs.get('href') == '/' and normalized(n.text()) for n in visible.walk('a')), f'{route}: no visible linked home breadcrumb')
        current = project.sources[route].get('topic', project.sources[route]['title'])
        require(normalized(current) in normalized(visible.text()) or normalized(project.sources[route]['title']) in normalized(visible.text()), f'{route}: no meaningful current breadcrumb')


def check_404_document(doc):
    robots = [(n.attrs.get('content') or '').lower() for n in doc.all('meta') if (n.attrs.get('name') or '').lower() == 'robots']
    require(any('noindex' in re.split(r'[\s,]+', value) for value in robots), '404 actual HTML must contain robots noindex')
    headings = [n for n in doc.all('h1') if ordinary(n)]
    require(len(headings) <= 1, '404 contains multiple ordinary H1 headings')
    if headings:
        require(normalized(headings[0].text()), '404 rendered H1 is empty')
    else:
        # VitePress 1.6.4 may deliberately emit an empty native client 404 shell.
        require(not normalized(doc.one('div', id='app').text()), '404 without SSR H1 must use the native empty app shell')
    fallbacks = doc.all('noscript')
    require(len(fallbacks) == 1, '404 needs exactly one explicit no-JS fallback')
    fallback = fallbacks[0]
    h1s = list(fallback.walk('h1'))
    require(len(h1s) == 1 and normalized(h1s[0].text()), '404 noscript needs one meaningful H1')
    text = normalized(fallback.text(include_noscript=True))
    require(len(text.split()) >= 15 and re.search(r'not found|no page|does not exist|no reading note|no page at', text, re.I), '404 noscript lacks a useful missing-page explanation')
    require(any(n.attrs.get('href') == '/' and normalized(n.text()) for n in fallback.walk('a')), '404 noscript needs a text home link')
    check_ids(doc)


def sitemap_checks(project):
    expected = {output_path(r).relative_to(DIST).as_posix() for r in ROUTES} | {'404.html'}
    actual = {p.relative_to(DIST).as_posix() for p in DIST.rglob('*.html')}
    require(actual == expected, f'Unexpected/missing built HTML: {sorted(actual ^ expected)}')
    for path in DIST.rglob('*'):
        require(not forbidden_path(path.relative_to(DIST).as_posix()), f'Internal document/artifact leaked: {path.relative_to(DIST)}')
        if path.is_file():
            require(path.suffix.lower() not in {'.md', '.py', '.vue', '.map'}, f'Source artifact leaked: {path.relative_to(DIST)}')
    root = ET.parse(DIST / 'sitemap.xml').getroot()
    require(root.tag.rsplit('}', 1)[-1] == 'urlset', 'Sitemap must be a direct urlset')
    urls = [n.text for n in root.iter() if n.tag.rsplit('}', 1)[-1] == 'loc']
    require(len(urls) == len(set(urls)) == len(ROUTES) and set(urls) == {DOMAIN + r for r in ROUTES}, f'Sitemap must contain exactly seven canonical URLs, no 404/internal docs: {urls}')
    built_manifest = json.loads((DIST / 'manus-routes.json').read_text(encoding='utf-8'))
    require(built_manifest == project.manifest, 'Built manifest differs from the exact public manifest')
    robots = (DIST / 'robots.txt').read_text(encoding='utf-8')
    require(re.search(r'^User-agent:\s*\*\s*$', robots, re.M | re.I) and re.search(r'^Allow:\s*/\s*$', robots, re.M | re.I), 'robots.txt must allow public content')
    require(not re.search(r'^Disallow:\s*/\s*$', robots, re.M | re.I), 'robots.txt blocks all routes')
    require(re.findall(r'^Sitemap:\s*(\S+)\s*$', robots, re.M | re.I) == [DOMAIN + '/sitemap.xml'], 'robots.txt advertises the wrong sitemap')
    for name in ('_redirects', '_headers', 'robots.txt', 'manus-routes.json'):
        require((DIST / name).read_bytes() == (ROOT / 'public' / name).read_bytes(), f'Built {name} differs from public source')


def local_url(value, route='/'):
    parts = urlsplit(urljoin(DOMAIN + route, value))
    if parts.scheme != 'https' or parts.netloc != urlsplit(DOMAIN).netloc:
        return None
    return parts


def local_file(path):
    decoded = unquote(path)
    require(decoded.startswith('/') and '\\' not in decoded and '\x00' not in decoded and '..' not in decoded.split('/'), f'Unsafe local asset path {path!r}')
    file = (DIST / decoded.lstrip('/')).resolve()
    require(file.is_relative_to(DIST.resolve()) and file.is_file() and not forbidden_path(decoded), f'Missing/forbidden local asset {path}')
    require(file.stat().st_size > 0 or file == (DIST / 'vp-icons.css').resolve(), f'Empty asset {path}; only framework /vp-icons.css may be empty')
    return file


def webp_dimensions(data, label):
    require(len(data) > 32 and data[:4] == b'RIFF' and data[8:12] == b'WEBP', f'{label}: invalid WebP signature')
    require(struct.unpack('<I', data[4:8])[0] + 8 == len(data), f'{label}: truncated WebP RIFF')
    offset, dimensions, image_chunks = 12, None, 0
    while offset + 8 <= len(data):
        kind = data[offset:offset + 4]
        size = struct.unpack('<I', data[offset + 4:offset + 8])[0]
        payload = data[offset + 8:offset + 8 + size]
        require(size > 0 and len(payload) == size, f'{label}: invalid/truncated WebP chunk')
        if kind == b'VP8X':
            require(size == 10, f'{label}: invalid extended WebP header')
            dimensions = (int.from_bytes(payload[4:7], 'little') + 1, int.from_bytes(payload[7:10], 'little') + 1)
        elif kind == b'VP8 ':
            require(size >= 10 and payload[3:6] == b'\x9d\x01\x2a', f'{label}: invalid lossy WebP frame')
            frame_dims = tuple(v & 0x3fff for v in struct.unpack('<HH', payload[6:10]))
            require(dimensions is None or dimensions == frame_dims, f'{label}: inconsistent WebP dimensions')
            dimensions = frame_dims
            image_chunks += 1
        elif kind == b'VP8L':
            require(size >= 5 and payload[0] == 0x2f, f'{label}: invalid lossless WebP frame')
            bits = int.from_bytes(payload[1:5], 'little')
            frame_dims = ((bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1)
            require(dimensions is None or dimensions == frame_dims, f'{label}: inconsistent WebP dimensions')
            dimensions = frame_dims
            image_chunks += 1
        offset += 8 + size + (size & 1)
    require(offset == len(data) and image_chunks == 1 and dimensions and all(dimensions), f'{label}: incomplete/non-static WebP image')
    return dimensions


def validate_bytes(path):
    data = path.read_bytes()
    if not data and path.resolve() == (DIST / 'vp-icons.css').resolve():
        return
    require(data, f'Empty asset {path.name}')
    suffix = path.suffix.lower()
    if suffix == '.webp':
        require(len(data) > 1024, f'{path.name}: WebP is suspiciously small')
        webp_dimensions(data, path.name)
    elif suffix == '.png':
        require(data[:8] == b'\x89PNG\r\n\x1a\n', f'{path.name}: invalid PNG signature')
        offset, chunks, compressed = 8, [], []
        dimensions = None
        while offset + 12 <= len(data):
            size = struct.unpack('>I', data[offset:offset + 4])[0]
            kind = data[offset + 4:offset + 8]
            end = offset + 8 + size
            require(end + 4 <= len(data), f'{path.name}: truncated PNG chunk')
            require(zlib.crc32(data[offset + 4:end]) & 0xffffffff == struct.unpack('>I', data[end:end + 4])[0], f'{path.name}: PNG CRC mismatch')
            chunks.append(kind)
            if kind == b'IHDR':
                require(size == 13, f'{path.name}: invalid PNG IHDR')
                dimensions = struct.unpack('>II', data[offset + 8:offset + 16])
            elif kind == b'IDAT':
                compressed.append(data[offset + 8:end])
            offset = end + 4
        require(chunks and chunks[0] == b'IHDR' and chunks.count(b'IHDR') == 1 and chunks[-1] == b'IEND' and chunks.count(b'IEND') == 1 and offset == len(data) and dimensions and all(dimensions) and compressed, f'{path.name}: incomplete PNG')
        require(zlib.decompress(b''.join(compressed)), f'{path.name}: empty PNG pixels')
    elif suffix == '.svg':
        root = ET.fromstring(data)
        require(root.tag.rsplit('}', 1)[-1] == 'svg' and list(root), f'{path.name}: invalid/empty SVG')
        require(root.get('viewBox') or (root.get('width') and root.get('height')), f'{path.name}: SVG lacks dimensions')
        require(any(n.tag.rsplit('}', 1)[-1] in {'path', 'rect', 'circle', 'polygon', 'polyline', 'ellipse', 'line', 'text', 'use'} for n in root.iter()), f'{path.name}: SVG has no visible geometry')
        for node in root.iter():
            require(node.tag.rsplit('}', 1)[-1] not in {'script', 'foreignObject'}, f'{path.name}: executable SVG not allowed')
            for key, value in node.attrib.items():
                if key.rsplit('}', 1)[-1] in {'href', 'src'}:
                    require(value.startswith(('#', 'data:')), f'{path.name}: external SVG resource {value}')
    elif suffix in {'.woff', '.woff2'}:
        require(len(data) >= 48 and data[:4] == (b'wOFF' if suffix == '.woff' else b'wOF2') and struct.unpack('>I', data[8:12])[0] == len(data), f'{path.name}: invalid/truncated webfont')
    elif suffix in {'.ttf', '.otf'}:
        require(len(data) > 1024 and data[:4] in {b'\0\1\0\0', b'OTTO', b'true'}, f'{path.name}: invalid font')
        count = struct.unpack('>H', data[4:6])[0]
        require(count > 0 and 12 + count * 16 <= len(data), f'{path.name}: invalid font directory')
        for index in range(count):
            offset, size = struct.unpack('>II', data[20 + index * 16:28 + index * 16])
            require(offset + size <= len(data), f'{path.name}: truncated font table')
    elif suffix in {'.jpg', '.jpeg'}:
        require(len(data) > 100 and data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'), f'{path.name}: invalid JPEG')
    elif suffix == '.ico':
        require(len(data) > 22 and data[:4] == b'\0\0\1\0' and struct.unpack('<H', data[4:6])[0] > 0, f'{path.name}: invalid icon')
    elif suffix == '.json':
        json.loads(data)
    elif suffix == '.xml':
        ET.fromstring(data)
    elif suffix in {'.css', '.js', '.mjs', '.txt'}:
        data.decode('utf-8')


def css_references(text):
    # Extract quoted URLs before unquoted ones: data SVGs can contain parentheses.
    pattern = r'''url\(\s*(?:"([^"]*)"|'([^']*)'|([^\s)]+))\s*\)'''
    for match in re.finditer(pattern, text, re.I):
        yield next(x for x in match.groups() if x is not None).strip()
    yield from re.findall(r'''@import\s+["']([^"']+)["']''', text, re.I)


def resource_references(doc):
    for node in doc.all():
        if node.tag != 'a' and node.attrs.get('src'):
            yield node.attrs['src']
        if node.tag == 'link' and set((node.attrs.get('rel') or '').split()) & {'stylesheet', 'icon', 'apple-touch-icon', 'preload', 'modulepreload', 'prefetch', 'manifest'}:
            yield node.attrs.get('href') or ''
        if node.attrs.get('poster'):
            yield node.attrs['poster']
        if node.attrs.get('srcset'):
            for candidate in node.attrs['srcset'].split(','):
                if candidate.strip():
                    yield candidate.strip().split()[0]
        if node.tag == 'meta' and (node.attrs.get('property') == 'og:image' or node.attrs.get('name') == 'twitter:image'):
            yield node.attrs.get('content') or ''
        yield from css_references(node.attrs.get('style') or '')
        if node.tag == 'style':
            yield from css_references(node.text(raw=True))


def links_and_resources(project):
    resources, anchors = set(), 0
    documents = dict(project.docs)
    documents['/404.html'] = project.not_found

    def add_resource(value, base):
        require(isinstance(value, str) and value.strip(), f'{base}: empty resource URL')
        if value.startswith(('data:', '#')):
            return
        parts = local_url(value, base)
        if parts is None:
            raise AssertionError(f'{base}: remote/insecure resource load {value!r}; fonts/images must be self-hosted')
        path = unquote(parts.path)
        require(Path(path).suffix.lower() in ASSET_SUFFIXES, f'{base}: unsupported asset URL {value!r}')
        local_file(path)
        resources.add(path)

    for route, doc in documents.items():
        for anchor in doc.all('a'):
            href = anchor.attrs.get('href')
            require(isinstance(href, str) and href.strip(), f'{route}: anchor lacks a destination')
            label = normalized(anchor.text())
            image_labels = [normalized(n.attrs.get('alt') or '') for n in anchor.walk('img')]
            # VitePress's zero-width heading permalinks are labelled decoration.
            require(label or any(image_labels) or (anchor.has_class('header-anchor') and normalized(anchor.attrs.get('aria-label') or '')), f'{route}: link has no real text/alt {href!r}')
            parts = local_url(href, route)
            if parts is None:
                external = urlsplit(href)
                require(external.scheme in {'https', 'mailto', 'tel'}, f'{route}: unsafe/insecure link {href!r}')
                if anchor.attrs.get('target') == '_blank':
                    require({'noopener', 'noreferrer'} <= set((anchor.attrs.get('rel') or '').split()), f'{route}: unsafe external blank-target link')
                continue
            anchors += 1
            path = unquote(parts.path or '/')
            path = project.redirects.get(path, (path,))[0]
            require(not forbidden_path(path), f'{route}: internal-document link {href!r}')
            if path in project.docs:
                if parts.fragment:
                    target = unquote(parts.fragment)
                    require(any(n.attrs.get('id') == target or (n.tag == 'a' and n.attrs.get('name') == target) for n in project.docs[path].all()), f'{route}: unresolved internal fragment {href!r}')
            else:
                require(Path(path).suffix.lower() in ASSET_SUFFIXES and not path.endswith('.html'), f'{route}: unknown internal route {href!r}')
                asset = local_file(path)
                resources.add(path)
                if parts.fragment:
                    require(asset.suffix == '.svg' and unquote(parts.fragment) in {n.get('id') for n in ET.parse(asset).iter()}, f'{route}: unresolved asset fragment {href!r}')
        for reference in resource_references(doc):
            add_resource(reference, route)
        for image in doc.all('img'):
            alt = normalized(image.attrs.get('alt') or '')
            require(len(alt.split()) >= 4 and not re.fullmatch(r'(?:image|photo|picture|artwork|placeholder)(?:\s+\d+)?', alt, re.I), f'{route}: image needs meaningful alt text')
            require(local_url(image.attrs.get('src') or '', route) is not None, f'{route}: image must be a real local file')
        for node in doc.all():
            # Inline SVG fragment references are links too, but are not anchors.
            if node.tag in {'use', 'image'}:
                value = node.attrs.get('href') or node.attrs.get('xlink:href')
                if value and value.startswith('#'):
                    require(any(n.attrs.get('id') == unquote(value[1:]) for n in doc.all()), f'{route}: broken inline SVG fragment {value}')
                elif value:
                    add_resource(value, route)
    # All generated chunks are part of the deployed module graph, including lazy
    # route chunks not module-preloaded by the first page. Check every one.
    for folder in ('assets', 'images', 'fonts'):
        for path in (DIST / folder).rglob('*'):
            if path.is_file():
                require(path.suffix.lower() in ASSET_SUFFIXES, f'Unexpected deployment asset {path.relative_to(DIST)}')
                resources.add('/' + path.relative_to(DIST).as_posix())
    resources.update({'/favicon.png', '/manus-routes.json', '/sitemap.xml', '/robots.txt'})
    checked = set()
    while resources - checked:
        value = sorted(resources - checked)[0]
        checked.add(value)
        path = local_file(value)
        validate_bytes(path)
        public = ROOT / 'public' / value.lstrip('/')
        if public.is_file():
            require(path.read_bytes() == public.read_bytes(), f'{value}: built public asset differs byte-for-byte from source')
        if path.suffix == '.css':
            for reference in css_references(path.read_text(encoding='utf-8')):
                add_resource(reference, value)
        elif path.suffix in {'.js', '.mjs'}:
            text = path.read_text(encoding='utf-8')
            # Read literal module dependencies, never execute generated JS.
            refs = re.findall(r'''(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s*)["']([^"']+)["']''', text)
            for ref in refs:
                if ref.startswith(('.', '/', 'http:', 'https:')):
                    add_resource(ref, value)
            # Vite's preload dependency table uses root-relative assets/... names.
            for ref in re.findall(r'''["']((?:/)?assets/[^"'\s]+\.(?:js|mjs|css|woff2?|ttf|otf|png|svg|webp)(?:\?[^"']*)?)["']''', text):
                add_resource('/' + ref.lstrip('/'), '/')
    return anchors, resources


def catalog_query(anchor, route, data):
    href = anchor.attrs.get('href') or ''
    parts = urlsplit(href)
    require(parts.scheme == 'https' and parts.netloc == PRODUCT_HOST and parts.path == '/' and not parts.fragment and not parts.username and not parts.password, f'{route}: incorrect ProductSite destination {href!r}')
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    query = dict(pairs)
    require(len(pairs) == len(query), f'{route}: duplicate ProductSite parameters')
    required = {'view': 'styles', 'platform': 'sugargoo', 'utm_source': 'sugargoo_reddit_desk', 'utm_medium': 'referral'}
    require(all(query.get(k) == v for k, v in required.items()), f'{route}: ProductSite loses required view/platform/referral attribution')
    require(set(required) | {'utm_campaign'} <= set(query) <= set(required) | {'utm_campaign', 'category', 'brand'}, f'{route}: unsupported/missing ProductSite query parameters')
    require(query['utm_campaign'] in CAMPAIGNS, f'{route}: campaign is not allowlisted: {query["utm_campaign"]!r}')
    for key, plural in [('category', 'categories'), ('brand', 'brands')]:
        require(key not in query or query[key] in {x['value'] for x in data[plural]}, f'{route}: unsupported {key} filter')
    require(anchor.attrs.get('target') == '_blank' and {'nofollow', 'sponsored', 'noopener', 'noreferrer'} <= set((anchor.attrs.get('rel') or '').split()), f'{route}: ProductSite needs _blank and all four rel tokens')
    return query


def catalog_checks(project):
    data = project.data
    require(data['domain'] == DOMAIN and data['siteName'] == SITE_NAME and data['brandName'] == 'Threadfinds' and data['discord'] == DISCORD, 'Theme identity/domain/Discord differs from the declared site')
    require(set(data['productRel'].split()) == {'nofollow', 'sponsored', 'noopener', 'noreferrer'}, 'Source catalog rel contract differs')
    for key, size in [('categories', 10), ('brands', 24)]:
        entries = data[key]
        require(len(entries) == size and len({x['value'] for x in entries}) == size and len({x['label'] for x in entries}) == size and all(normalized(x['label']) and x['value'] for x in entries), f'Expected {size} distinct source {key}')
    counts = Counter()
    for route, doc in list(project.docs.items()) + [('/404.html', project.not_found)]:
        for anchor in doc.all('a'):
            parts = urlsplit(anchor.attrs.get('href') or '')
            candidate = ('productsite' in parts.netloc.casefold() or anchor.has_class('catalog-link') or anchor.has_class('header-catalog') or anchor.has_class('desk-footer-cta') or dict(parse_qsl(parts.query)).get('utm_source') == 'sugargoo_reddit_desk')
            if candidate:
                query = catalog_query(anchor, route, data)
                counts[query['utm_campaign']] += 1
        if route == '/404.html':
            continue
        footer = doc.one('footer')
        require('threadfinds' in footer.text().casefold(), f'{route}: missing footer identity')
        groups = [('footer_category', doc.one('nav', aria_labelledby='desk-footer-categories'), 'categories', 'category'),
                  ('footer_brand', one_class(doc, 'desk-footer-brand-grid'), 'brands', 'brand'),
                  ('nav_category', one_class(doc, 'category-navigation'), 'categories', 'category')]
        if route == '/':
            groups.append(('category', one_class(doc, 'inline-categories'), 'categories', 'category'))
        for campaign, scope, key, parameter in groups:
            actual = []
            for anchor in scope.walk('a'):
                query = catalog_query(anchor, route, data)
                require(query['utm_campaign'] == campaign and (('brand' not in query) if parameter == 'category' else ('category' not in query)), f'{route}: wrong {campaign} group campaign/filter')
                actual.append((normalized(anchor.text()), query.get(parameter)))
            require(actual == [(x['label'], x['value']) for x in data[key]], f'{route}: {campaign} labels/filters/order differ from catalog-data.js')
        disclosures = one_class(doc, 'desk-footer-disclosures')
        paragraphs = list(disclosures.walk('p'))
        require(len(paragraphs) == 2 and all(12 <= word_count(p) <= 65 for p in paragraphs), f'{route}: footer needs exactly two short disclosure paragraphs')
        text = normalized(disclosures.text()).casefold()
        require(all(word in text for word in ('independent', 'reddit', 'sugargoo', 'referral', 'discord', 'support')), f'{route}: disclosures omit independence/referral/discussion boundaries')
        legal = one_class(doc, 'desk-footer-legal')
        require([(normalized(a.text()), a.attrs.get('href')) for a in legal.walk('a')] == [('About', '/about'), ('Privacy', '/privacy-policy')], f'{route}: footer legal links differ')
        require('©' in one_class(doc, 'desk-footer-copyright').text(), f'{route}: missing copyright')
    require(CAMPAIGNS <= set(counts), f'Missing actual section-specific catalog anchors: {sorted(CAMPAIGNS - set(counts))}')
    return sum(counts.values())


def artwork_checks(project):
    images = sorted((DIST / 'images').glob('*.webp'))
    require(len(images) == 1 and images[0].name == 'sugargoo-category-cover.webp', 'Expected exactly one completed original category WebP cover')
    cover = images[0]
    validate_bytes(cover)
    require(webp_dimensions(cover.read_bytes(), cover.name) == (1600, 900), 'Concept cover must actually be 1600 x 900 pixels')
    home_images = [n for n in project.docs['/'].all('img') if n.attrs.get('src') == '/images/sugargoo-category-cover.webp']
    require(len(home_images) == 1 and home_images[0].attrs.get('width') == '1600' and home_images[0].attrs.get('height') == '900', 'Homepage must use the completed cover exactly once with intrinsic dimensions')
    link = one_class(project.docs['/'], 'cover-catalog')
    require(link.tag == 'a' and home_images[0] in list(link.walk('img')), 'Cover must link to the real catalog')
    require(link.attrs.get('aria-label') == 'Open the Sugargoo product catalog (external site)', 'Cover link needs its explicit external catalog accessible name')
    query = dict(parse_qsl(urlsplit(link.attrs.get('href') or '').query))
    require(query.get('utm_campaign') == 'hero' and not ({'category', 'brand'} & set(query)), 'Cover must open the attributed unfiltered catalog')
    require('concept' in normalized(one_class(project.docs['/'], 'pinned-artwork').text()).casefold(), 'Artwork must be identified as a concept, not listing/QC evidence')
    for name in ('threadfinds-mark.svg', 'threadfinds-mark.png'):
        validate_bytes(local_file('/images/' + name))
    validate_bytes(local_file('/favicon.png'))


def source_guards():
    theme = ROOT / '.vitepress/theme'
    files = list(theme.glob('*.vue')) + list(theme.glob('*.css')) + list(theme.glob('*.js')) + list(theme.glob('*.mjs'))
    sources = {p.name: p.read_text(encoding='utf-8') for p in files}
    css = '\n'.join(sources[n] for n in sources if n.endswith('.css'))
    css += '\n' + '\n'.join(re.findall(r'<style\b[^>]*>(.*?)</style>', '\n'.join(sources.values()), re.S))
    breakpoints = [int(n) for n in re.findall(r'max-width\s*:\s*(\d+)px', css)]
    require(any(n <= 600 for n in breakpoints) and any(600 < n <= 1000 for n in breakpoints), 'Source guard: missing mobile/tablet responsive rules')
    require('minmax(0,' in css and re.search(r'min-width\s*:\s*0', css) and re.search(r'flex-wrap\s*:\s*wrap', css), 'Source guard: missing flexible/min-width safeguards')
    require(':focus-visible' in css and re.search(r'outline\s*:\s*(?!0\b|none\b)[^;}]+', css), 'Source guard: missing visible keyboard focus')
    require('prefers-reduced-motion' in css and re.search(r'animation\s*:\s*none', css) and re.search(r'transition\s*:\s*none', css), 'Source guard: missing reduced-motion overrides')
    require('skip-link' in sources.get('Layout.vue', '') and 'main-content' in sources.get('Layout.vue', ''), 'Source guard: missing skip-to-main link')
    for name, source in sources.items():
        require(not re.search(r'<(?:Menu|Dialog|Drawer)\b|aria-label\s*=\s*["\'](?:Open |Close |Toggle )?Menu["\']', source, re.I), f'{name}: outer/nested Menu pattern is forbidden')
        require(not re.search(r'@click\s*=\s*["\'][^"\']*\b(?:upvote|downvote|submitComment|submitPost)\b', source, re.I), f'{name}: unsupported forum handler')
        require(not re.search(r'fonts\.(?:googleapis|gstatic)\.com|@import[^;]*(?:https?:)?//', source, re.I), f'{name}: remote font/stylesheet loading')
        require(not re.search(r'<img\b[^>]*\bsrc\s*=\s*["\'](?:https?:)?//', source, re.I), f'{name}: remote source image')
        if name.endswith(('.css', '.vue')):
            for ref in css_references(source):
                require(not ref.startswith(('http:', 'https:', '//')), f'{name}: remote CSS image/font')
    # These are presence/read-only guards; real Vue state tests live separately.
    require('aria-pressed' in sources.get('PostFeed.vue', '') and 'aria-live' in sources.get('PostFeed.vue', '') and 'empty-state' in sources.get('PostFeed.vue', ''), 'Source guard: filter state/empty results are not accessible')
    require('manual-copy' in sources.get('ShareLink.vue', '') and 'aria-live' in sources.get('ShareLink.vue', ''), 'Source guard: missing copy status/manual failure fallback')


def category_comment_checks(project):
    home = project.docs['/']
    root = one_class(home, 'category-comments')
    notes = [node for node in root.walk('article') if node.has_class('category-note')]
    source = project.data['categoryComments']
    require(len(source) == len(notes) == 10, 'Expected ten real editorial category notes')
    require([note['category'] for note in source] == [item['value'] for item in project.data['categories']], 'Editorial category coverage differs from catalog')
    for node, data in zip(notes, source):
        require(normalized(data['title']) in normalized(node.text()) and normalized(data['description']) in normalized(node.text()), 'Missing initial-HTML category explanation')
        anchors = [a for a in node.walk('a') if a.has_class('category-browse')]
        require(len(anchors) == 1, 'Each editorial category note needs one browse link')
        query = dict(parse_qsl(urlsplit(anchors[0].attrs['href']).query))
        require(query.get('category') == data['category'] and query.get('utm_campaign') == 'comments_category', 'Comment category link does not match its explanation')
    require('Editorial category notes — not user reviews' in root.text() and 'Your reaction only' in root.text(), 'Missing editorial/visit-only disclosures')
    require(normalized(one_class(home, 'reaction-count').text()) == '0', 'New visits must not show a fabricated public score')
    require(any(a.attrs.get('aria-expanded') == 'true' and normalized(a.text()) == '10 category notes' for a in root.walk('button')), 'Category notes must default expanded with the real data count')
    require(not list(root.walk('form')) and not list(root.walk('textarea')), 'Editorial comment guide must not pretend to accept visitor submissions')


def main():
    project = Project()
    source_guards()
    category_comment_checks(project)
    for route, doc in project.docs.items():
        content_checks(doc, route, project.sources[route])
    metadata_checks(project)
    schema_checks(project)
    check_404_document(project.not_found)
    sitemap_checks(project)
    anchor_count, resources = links_and_resources(project)
    product_count = catalog_checks(project)
    artwork_checks(project)
    print(f'PASS: {len(ROUTES)} substantive initial-HTML routes; unique metadata/canonical/OG/Twitter; six exact visible/source/schema FAQs and inner breadcrumbs.')
    print(f'PASS: exact sitemap/manifest, excluded internal documents, native noindex 404 with meaningful no-JS fallback; {anchor_count} resolving local links and {product_count} compliant ProductSite anchors.')
    print(f'PASS: {len(resources)} real local assets, completed 1600x900 WebP, SVG/PNG mark, exact footer groups/two short disclosures, read-only accessibility/responsive/source guards.')
    print('Scope: static/source acceptance only; not a browser interaction, pixel-layout, image-semantic, or published-host verification.')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError, zlib.error, struct.error, subprocess.SubprocessError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        sys.exit(1)

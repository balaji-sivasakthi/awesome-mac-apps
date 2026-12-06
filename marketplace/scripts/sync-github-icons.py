#!/usr/bin/env python3
"""Use only app-icon assets explicitly shown in a catalog-linked GitHub README.

The repository must be listed as the app's source, the README heading must
match the catalog name, and the linked image filename/alt text must identify
an icon. Repository social cards, screenshots, badges, and arbitrary images
are ignored.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
import hashlib
import html
import json
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / 'marketplace' / 'dist'
CATALOG = DIST / 'catalog.json'
MANIFEST = ROOT / 'marketplace' / 'icon-manifest.json'
ICON_DIR = DIST / 'app-icons'
USER_AGENT = 'CuratedMacAppsIconSync/1.0 (+https://github.com/balaji-sivasakthi/curated-mac-apps)'
MAX_README_BYTES = 2_000_000
MAX_ICON_BYTES = 2_000_000
MAX_NEW_ASSET_BYTES = 100_000_000
WORKERS = 16

manifest_lock = Lock()
host_lock_guard = Lock()
host_locks = {}
last_request_by_host = {}


def title_key(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def repo_parts(url):
    parsed = urlsplit(url or '')
    if parsed.scheme != 'https' or parsed.hostname != 'github.com':
        return None
    parts = [part for part in parsed.path.strip('/').split('/') if part]
    if len(parts) < 2:
        return None
    owner, repo = parts[:2]
    repo = repo.removesuffix('.git')
    if not owner or not repo:
        return None
    return owner, repo


def title_matches(app_name, title):
    app, heading = title_key(app_name), title_key(title)
    return len(app) >= 4 and (app in heading or SequenceMatcher(None, app, heading).ratio() >= 0.76)


class ReadmeImages(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'img':
            attributes = dict(attrs)
            if attributes.get('src'):
                self.images.append((attributes.get('alt', ''), attributes['src']))


def icon_name_candidate(path, alt, app_name):
    filename = PurePosixPath(urlsplit(path).path).name.casefold()
    stem = filename.rsplit('.', 1)[0]
    explicit = bool(re.search(r'(?:^|[-_.])(?:app[-_]?icon|icon)(?:[-_.]|$)', stem))
    logo_with_app_alt = 'logo' in stem and title_key(app_name) in title_key(alt)
    return explicit or logo_with_app_alt


def image_candidates(readme, app_name, readme_url):
    references = {}
    for match in re.finditer(r'^\s*\[([^]]+)\]:\s*<?([^\s>]+)>?', readme, re.M):
        references[match.group(1).strip().casefold()] = match.group(2)

    markdown = []
    for match in re.finditer(r'!\[([^]]*)\]\(([^)\s]+)(?:\s+[^)]*)?\)', readme):
        markdown.append((match.group(1), match.group(2)))
    for match in re.finditer(r'!\[([^]]*)\]\[([^]]*)\]', readme):
        key = (match.group(2) or match.group(1)).strip().casefold()
        if key in references:
            markdown.append((match.group(1), references[key]))

    html_images = ReadmeImages()
    html_images.feed(readme)
    entries = markdown + html_images.images
    found = []
    for alt, target in entries:
        if not icon_name_candidate(target, alt, app_name):
            continue
        url = urljoin(readme_url, html.unescape(target))
        parts = urlsplit(url)
        path = parts.path.lower()
        ext = PurePosixPath(path).suffix
        if ext not in {'.png', '.jpg', '.jpeg', '.webp'}:
            continue
        if parts.scheme != 'https' or parts.hostname not in {
            'raw.githubusercontent.com', 'github.com', 'user-images.githubusercontent.com',
            'private-user-images.githubusercontent.com',
        }:
            continue
        if parts.hostname == 'github.com' and '/user-attachments/' not in parts.path:
            match = re.match(r'^/([^/]+)/([^/]+)/blob/([^/]+)/(.*)$', parts.path)
            if not match:
                continue
            url = 'https://raw.githubusercontent.com/' + '/'.join(match.groups())
        priority = 0 if re.search(r'app[-_]?icon', PurePosixPath(path).stem) else 1
        found.append((priority, url, alt or ''))
    return sorted(set(found))


def request(url, accept, timeout=10, limit=MAX_README_BYTES):
    host = urlsplit(url).hostname
    if urlsplit(url).scheme != 'https' or not host:
        raise ValueError('Only HTTPS sources are accepted')
    with host_lock_guard:
        lock = host_locks.setdefault(host, Lock())
    with lock:
        delay = 0.1 - (time.monotonic() - last_request_by_host.get(host, 0))
        if delay > 0:
            time.sleep(delay)
        last_request_by_host[host] = time.monotonic()
        req = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': accept})
        with urlopen(req, timeout=timeout) as response:
            data = response.read(limit + 1)
            content_type = response.headers.get_content_type()
            final_url = response.geturl()
    if len(data) > limit:
        raise ValueError('Response exceeds size limit')
    if urlsplit(final_url).scheme != 'https':
        raise ValueError('Redirected to a non-HTTPS source')
    return data, content_type, final_url


def fetch_icon(url):
    data, content_type, _ = request(url, 'image/png, image/jpeg, image/webp', timeout=15, limit=MAX_ICON_BYTES)
    if content_type == 'image/png' and data.startswith(b'\x89PNG\r\n\x1a\n'):
        if len(data) >= 24:
            width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
            if min(width, height) < 128:
                raise ValueError('PNG icon is smaller than 128 pixels')
        return data, 'png'
    if content_type in {'image/jpeg', 'image/jpg'} and data.startswith(b'\xff\xd8\xff'):
        return data, 'jpg'
    if content_type == 'image/webp' and data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return data, 'webp'
    raise ValueError(f'Unsupported or invalid app icon format: {content_type}')


def save_manifest(icons, scanned):
    current = json.loads(MANIFEST.read_text())
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(
        {
            'schemaVersion': 1,
            'icons': icons,
            'websiteScanned': current.get('websiteScanned', []),
            'websiteFaviconScanned': current.get('websiteFaviconScanned', []),
            'githubScanned': sorted(scanned),
        },
        ensure_ascii=False, indent=2,
    ) + '\n')
    temporary.replace(MANIFEST)


def main():
    apps = json.loads(CATALOG.read_text()).get('apps', [])
    manifest = json.loads(MANIFEST.read_text())
    icons = manifest.get('icons', {})
    scanned = set(manifest.get('githubScanned', []))
    candidates = []
    for app in apps:
        if app['id'] in icons or app['id'] in scanned:
            continue
        repo = repo_parts(app.get('source'))
        # The catalog's source field is the explicit repository provenance.
        if repo:
            candidates.append((app, repo))

    budget_lock = Lock()
    new_bytes = 0
    added = skipped = failed = completed = 0

    def process(app, repo):
        nonlocal new_bytes
        owner, name = repo
        readme_url = f'https://raw.githubusercontent.com/{owner}/{name}/HEAD/README.md'
        try:
            readme_bytes, content_type, final_url = request(
                readme_url, 'text/plain, text/markdown', timeout=12, limit=MAX_README_BYTES
            )
            if content_type not in {'text/plain', 'text/markdown', 'text/x-markdown'}:
                return ('skip', app['name'], 'repository README is not text', app['id'])
            readme = readme_bytes.decode('utf-8', 'replace')
            heading_match = re.search(r'^\s*#\s+(.+?)\s*#*\s*$', readme, re.M)
            heading = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', heading_match.group(1)).strip() if heading_match else ''
            if not title_matches(app['name'], heading):
                return ('skip', app['name'], f'README title not verified: {heading[:80]!r}', app['id'])
            for _, image_url, alt in image_candidates(readme, app['name'], final_url):
                try:
                    image, extension = fetch_icon(image_url)
                except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError):
                    continue
                with budget_lock:
                    if new_bytes + len(image) > MAX_NEW_ASSET_BYTES:
                        return ('skip', app['name'], 'repository icon asset budget reached', app['id'])
                    relative = f'app-icons/{app["id"]}.{extension}'
                    ICON_DIR.mkdir(parents=True, exist_ok=True)
                    (DIST / relative).write_bytes(image)
                    icons[app['id']] = {
                        'path': relative,
                        'source': app['source'],
                        'iconUrl': image_url,
                        'method': 'github-readme-icon',
                        'pageTitle': heading,
                        'alt': alt,
                        'sha256': hashlib.sha256(image).hexdigest(),
                    }
                    new_bytes += len(image)
                    with manifest_lock:
                        save_manifest(icons, scanned)
                return ('added', app['name'], image_url, app['id'])
            return ('skip', app['name'], 'README has no identified app icon', app['id'])
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
            return ('failed', app['name'], str(exc)[:120], app['id'])

    print(f'Checking {len(candidates)} source repositories…', flush=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(process, app, repo): app for app, repo in candidates}
        for future in as_completed(futures):
            app = futures[future]
            try:
                status, name, detail, app_id = future.result()
            except Exception as exc:
                status, name, detail, app_id = 'failed', app['name'], str(exc)[:120], app['id']
            if status == 'added':
                added += 1
                print(f'Added {name} from its repository README', flush=True)
            elif status == 'failed':
                failed += 1
                print(f'Failed {name}: {detail}', file=sys.stderr, flush=True)
            else:
                skipped += 1
            if status != 'failed':
                with manifest_lock:
                    scanned.add(app_id)
            completed += 1
            if completed % 20 == 0:
                with budget_lock, manifest_lock:
                    save_manifest(icons, scanned)
                print(f'Progress: {added} repository icons cached; {completed}/{len(candidates)} repositories reviewed.', flush=True)

    with budget_lock, manifest_lock:
        save_manifest(icons, scanned)
    print(
        f'GitHub icon sync complete: {added} added, {len(icons)} total cached, '
        f'{len(candidates)-added} kept on fallback, {failed} repositories failed, {new_bytes:,} bytes added.',
        flush=True,
    )


if __name__ == '__main__':
    main()

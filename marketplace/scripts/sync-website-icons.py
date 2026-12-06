#!/usr/bin/env python3
"""Find app icons explicitly published by each app's official website.

Only high-resolution app-touch icons, or icons explicitly listed in a web-app
manifest, are accepted. Generic favicons, social preview images, and repository
pages are deliberately ignored.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
import hashlib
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
MAX_PAGE_BYTES = 2_000_000
MAX_ICON_BYTES = 2_000_000
MAX_NEW_ASSET_BYTES = 100_000_000
WORKERS = 16

manifest_lock = Lock()
host_lock_guard = Lock()
host_locks = {}
last_request_by_host = {}


def title_key(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def title_matches(app_name, page_title):
    app = title_key(app_name)
    page = title_key(page_title)
    return len(app) >= 4 and (app in page or SequenceMatcher(None, app, page).ratio() >= 0.76)


def ignored_host(host):
    host = (host or '').lower()
    return (
        host == 'github.com' or host.endswith('.github.com') or
        host == 'gitlab.com' or host.endswith('.gitlab.com') or
        host == 'apps.apple.com' or host.endswith('.apps.apple.com') or
        host == 'itunes.apple.com' or host.endswith('.itunes.apple.com')
    )


class PageMetadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self.in_title = False
        self.links = []
        self.images = []
        self.meta_images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'title':
            self.in_title = True
        if tag == 'link':
            rel = set((attrs.get('rel') or '').lower().split())
            href = attrs.get('href')
            if not href:
                return
            sizes = []
            for size in (attrs.get('sizes') or '').lower().split():
                match = re.fullmatch(r'(\d+)x(\d+)', size)
                if match:
                    sizes.append(min(int(match.group(1)), int(match.group(2))))
            if 'apple-touch-icon' in rel:
                self.links.append((0, href, 'apple-touch-icon'))
            elif 'manifest' in rel:
                self.links.append((1, href, 'manifest'))
            elif 'icon' in rel and 'svg' not in (attrs.get('type') or '').lower():
                large = max(sizes or [0]) >= 128
                self.links.append((2 if large else 3, href, 'large-site-icon' if large else 'favicon'))
        if tag == 'img' and attrs.get('src'):
            label = ' '.join(str(attrs.get(key) or '') for key in ('alt', 'class', 'id'))
            self.images.append((attrs.get('src'), attrs.get('srcset', ''), label))
        if tag == 'meta':
            key = (attrs.get('property') or attrs.get('name') or '').lower()
            value = attrs.get('content')
            if value and key in {'og:image', 'og:image:url', 'twitter:image', 'twitter:image:src'}:
                self.meta_images.append((value, key))

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def polite_request(url, accept, timeout=8, limit=MAX_PAGE_BYTES):
    current_url = url
    for redirect in range(4):
        parsed = urlsplit(current_url)
        if parsed.scheme != 'https' or not parsed.hostname:
            raise ValueError('Only HTTPS sources are accepted')
        host = parsed.hostname.lower()
        with host_lock_guard:
            lock = host_locks.setdefault(host, Lock())
        try:
            with lock:
                wait = 0.35 - (time.monotonic() - last_request_by_host.get(host, 0))
                if wait > 0:
                    time.sleep(wait)
                last_request_by_host[host] = time.monotonic()
                request = Request(current_url, headers={'User-Agent': USER_AGENT, 'Accept': accept})
                with urlopen(request, timeout=timeout) as response:
                    if response.status != 200:
                        raise RuntimeError(f'HTTP {response.status}')
                    final_url = response.geturl()
                    data = response.read(limit + 1)
                    content_type = response.headers.get_content_type()
        except HTTPError as exc:
            location = exc.headers.get('Location') if exc.code == 308 else None
            if not location or redirect == 3:
                raise
            destination = urljoin(current_url, location)
            destination_parts = urlsplit(destination)
            if destination_parts.scheme != 'https':
                raise ValueError('Permanent redirect targeted a non-HTTPS source')
            current_url = destination
            continue
        break
    else:
        raise ValueError('Too many permanent redirects')
    if len(data) > limit:
        raise ValueError('Response exceeds size limit')
    if urlsplit(final_url).scheme != 'https':
        raise ValueError('Redirected to a non-HTTPS source')
    return data, content_type, final_url


def page_icon_candidates(page_url, metadata, allow_favicons=False):
    candidates = []
    for priority, href, method in sorted(metadata.links, key=lambda item: item[0]):
        absolute = urljoin(page_url, href)
        if urlsplit(absolute).scheme == 'https':
            candidates.append((priority, absolute, method))
    for _, manifest_url, _ in [item for item in candidates if item[2] == 'manifest']:
        try:
            data, content_type, final_url = polite_request(
                manifest_url, 'application/manifest+json, application/json', limit=MAX_PAGE_BYTES
            )
            if 'json' not in content_type:
                continue
            webmanifest = json.loads(data)
            for icon in webmanifest.get('icons', []):
                if icon.get('purpose', 'any') not in {'any', 'any maskable', 'maskable any'}:
                    continue
                sizes = []
                for size in (icon.get('sizes') or '').lower().split():
                    match = re.fullmatch(r'(\d+)x(\d+)', size)
                    if match:
                        sizes.append(min(int(match.group(1)), int(match.group(2))))
                if allow_favicons or max(sizes or [0]) >= 128:
                    absolute = urljoin(final_url, icon.get('src', ''))
                    if urlsplit(absolute).scheme == 'https':
                        candidates.append((1 if max(sizes or [0]) >= 128 else 3, absolute, 'web-manifest-icon'))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError, json.JSONDecodeError):
            continue
    # A manifest reference is metadata, not an image candidate.
    candidates = [item for item in sorted(candidates, key=lambda item: item[0]) if item[2] != 'manifest']
    if allow_favicons:
        candidates.extend([
            (4, urljoin(page_url, '/favicon.ico'), 'favicon'),
            (5, urljoin(page_url, '/favicon.png'), 'favicon'),
        ])
        return candidates
    return [item for item in candidates if item[2] != 'favicon']


def fetch_icon(url):
    data, content_type, _ = polite_request(url, 'image/png, image/jpeg, image/webp, image/x-icon, image/vnd.microsoft.icon', timeout=4, limit=MAX_ICON_BYTES)
    if content_type == 'image/png' and data.startswith(b'\x89PNG\r\n\x1a\n'):
        return data, 'png'
    if content_type in {'image/jpeg', 'image/jpg'} and data.startswith(b'\xff\xd8\xff'):
        return data, 'jpg'
    if content_type == 'image/webp' and data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return data, 'webp'
    if content_type in {'image/x-icon', 'image/vnd.microsoft.icon', 'image/ico', 'application/octet-stream'} and data.startswith(b'\x00\x00\x01\x00'):
        return data, 'ico'
    raise ValueError(f'Unsupported or invalid app icon format: {content_type}')


def image_dimensions(data, extension):
    if extension == 'png' and data.startswith(b'\x89PNG\r\n\x1a\n'):
        return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
    if extension == 'webp' and data[12:16] == b'VP8X':
        return int.from_bytes(data[24:27], 'little') + 1, int.from_bytes(data[27:30], 'little') + 1
    if extension == 'jpg':
        i = 2
        while i + 4 < len(data):
            if data[i] != 255:
                i += 1; continue
            marker = data[i + 1]; i += 2
            if marker in {192, 193, 194, 195, 197, 198, 199, 201, 202, 203, 205, 206, 207}:
                return int.from_bytes(data[i + 5:i + 7], 'big'), int.from_bytes(data[i + 3:i + 5], 'big')
            length = int.from_bytes(data[i:i + 2], 'big')
            i += max(length, 2)
    return None


def large_logo_candidates(page_url, metadata, app_name, broad=False):
    """Find named logos/icons first, then app-like images and social metadata."""
    app_key = title_key(app_name)
    candidates = []
    for src, srcset, label in metadata.images:
        label_key = title_key(label)
        named_logo = any(word in label_key for word in ('logo', 'icon', 'appicon'))
        if not named_logo and not broad:
            continue
        choices = [(src, 0)]
        for item in srcset.split(','):
            fields = item.strip().split()
            if fields:
                size = int(fields[-1][:-1]) if len(fields) > 1 and fields[-1].endswith('w') and fields[-1][:-1].isdigit() else 0
                choices.append((fields[0], size))
        for url, size in choices:
            absolute = urljoin(page_url, url)
            if urlsplit(absolute).scheme == 'https':
                named_app = app_key in label_key or app_key in title_key(urlsplit(absolute).path)
                priority = 0 if named_app or 'appicon' in label_key else 1 if named_logo else 5
                candidates.append((priority, -size, absolute, 'site-logo' if named_logo else 'site-image'))
    if broad:
        for index, (url, key) in enumerate(metadata.meta_images):
            absolute = urljoin(page_url, url)
            if urlsplit(absolute).scheme == 'https':
                candidates.append((2 + index, 0, absolute, 'site-image'))
    for priority, absolute, method in page_icon_candidates(page_url, metadata):
        candidates.append((2 + priority, 0, absolute, method))
    return [(url, method) for _, _, url, method in sorted(set(candidates))[:8]]


def save_manifest(icons, scanned=None, favicon_scanned=None, logo_scanned=None):
    current = json.loads(MANIFEST.read_text())
    if scanned is not None:
        current['websiteScanned'] = sorted(scanned)
    if favicon_scanned is not None:
        current['websiteFaviconScanned'] = sorted(favicon_scanned)
    if logo_scanned is not None:
        current['websiteLogoScanned'] = sorted(logo_scanned)
    current['icons'] = icons
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(MANIFEST)


def main():
    apps = json.loads(CATALOG.read_text()).get('apps', [])
    manifest = json.loads(MANIFEST.read_text())
    icons = manifest.get('icons', {})
    allow_favicons = '--favicons' in sys.argv
    allow_logos = '--logos' in sys.argv
    allow_smart = '--smart' in sys.argv
    scanned = set(manifest.get('websiteScanned', []))
    favicon_scanned = set(manifest.get('websiteFaviconScanned', []))
    logo_scanned = set(manifest.get('websiteLogoScanned', []))
    page_scanned = favicon_scanned if allow_favicons else logo_scanned if (allow_logos or allow_smart) else scanned
    candidates = [
        app for app in apps
        if (app['id'] not in icons or
            (allow_logos and icons[app['id']].get('method') == 'website-favicon') or
            (allow_smart and icons[app['id']].get('method') in {'website-site-logo', 'website-site-image'}))
        and app['id'] not in page_scanned and not ignored_host(urlsplit(app.get('url') or '').hostname)
    ]
    total_existing_bytes = sum(
        (DIST / entry['path']).stat().st_size
        for entry in icons.values()
        if entry.get('path') and (DIST / entry['path']).is_file()
    )
    budget_lock = Lock()
    new_bytes = 0
    downloaded = skipped = failed = completed = 0

    def process(app):
        nonlocal new_bytes
        page_url = app.get('url') or ''
        parsed_url = urlsplit(page_url)
        if (allow_favicons or allow_logos or allow_smart) and parsed_url.scheme == 'http':
            page_url = parsed_url._replace(scheme='https').geturl()
            parsed_url = urlsplit(page_url)
        if parsed_url.scheme != 'https' or ignored_host(parsed_url.hostname):
            return ('skip', app['name'], 'not an app website', app['id'])
        try:
            html, content_type, final_url = polite_request(
                page_url, 'text/html,application/xhtml+xml', limit=MAX_PAGE_BYTES
            )
            if content_type not in {'text/html', 'application/xhtml+xml'}:
                return ('skip', app['name'], 'website did not return HTML', app['id'])
            final_host = (urlsplit(final_url).hostname or '').lower()
            initial_host = (parsed_url.hostname or '').lower()
            if final_host != initial_host and final_host.removeprefix('www.') != initial_host.removeprefix('www.'):
                return ('skip', app['name'], 'website redirected to another organization', app['id'])
            metadata = PageMetadata()
            metadata.feed(html.decode('utf-8', 'replace'))
            if not allow_favicons and not title_matches(app['name'], metadata.title.strip()):
                return ('skip', app['name'], f'page title not verified: {metadata.title.strip()[:80]!r}', app['id'])
            icon_candidates = (
                large_logo_candidates(final_url, metadata, app['name'], broad=allow_smart) if (allow_logos or allow_smart) else
                page_icon_candidates(final_url, metadata, allow_favicons)
            )
            for candidate in icon_candidates:
                image_url, method = candidate if (allow_logos or allow_smart) else (candidate[1], candidate[2])
                try:
                    image, extension = fetch_icon(image_url)
                    if allow_logos or allow_smart:
                        dimensions = image_dimensions(image, extension)
                        if not dimensions or min(dimensions) < 128 or max(dimensions) / min(dimensions) > 2.0:
                            continue
                        if allow_smart and method == 'site-image' and max(dimensions) / min(dimensions) > 1.35:
                            continue
                except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError):
                    continue
                with budget_lock:
                    if new_bytes + len(image) > MAX_NEW_ASSET_BYTES:
                        return ('skip', app['name'], 'website icon asset budget reached', app['id'])
                    relative = f'app-icons/{app["id"]}.{extension}'
                    ICON_DIR.mkdir(parents=True, exist_ok=True)
                    (DIST / relative).write_bytes(image)
                    previous_entry = icons.get(app['id'])
                    if previous_entry and previous_entry.get('path') != relative:
                        previous_path = DIST / previous_entry.get('path', '')
                        if previous_path.is_file():
                            previous_path.unlink()
                    record = {
                        'path': relative,
                        'source': app['url'],
                        'iconUrl': image_url,
                        'method': 'website-' + method,
                        'pageTitle': metadata.title.strip(),
                        'sha256': hashlib.sha256(image).hexdigest(),
                    }
                    icons[app['id']] = record
                    new_bytes += len(image)
                    with manifest_lock:
                        if allow_favicons:
                            save_manifest(icons, favicon_scanned=favicon_scanned)
                        elif allow_logos or allow_smart:
                            save_manifest(icons, logo_scanned=logo_scanned)
                        else:
                            save_manifest(icons, scanned)
                return ('added', app['name'], method, app['id'])
            return ('skip', app['name'], 'no usable website icon', app['id'])
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
            return ('failed', app['name'], str(exc)[:120], app['id'])

    print(f'Checking {len(candidates)} remaining official website pages…', flush=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(process, app): app for app in candidates}
        for future in as_completed(futures):
            app = futures[future]
            try:
                status, name, detail, app_id = future.result()
            except Exception as exc:
                status, name, detail, app_id = 'failed', app['name'], str(exc)[:120], app['id']
            if status == 'added':
                downloaded += 1
                print(f'Added {name} ({detail})', flush=True)
            elif status == 'failed':
                failed += 1
                print(f'Failed {name}: {detail}', file=sys.stderr, flush=True)
            else:
                skipped += 1
            if status != 'failed':
                with manifest_lock:
                    page_scanned.add(app_id)
            completed += 1
            if completed % 20 == 0:
                with budget_lock, manifest_lock:
                    if allow_favicons:
                        save_manifest(icons, favicon_scanned=favicon_scanned)
                    elif allow_logos or allow_smart:
                        save_manifest(icons, logo_scanned=logo_scanned)
                    else:
                        save_manifest(icons, scanned)
                print(f'Progress: {downloaded} website icons cached; {completed}/{len(candidates)} pages reviewed.', flush=True)

    with budget_lock, manifest_lock:
        if allow_favicons:
            save_manifest(icons, favicon_scanned=favicon_scanned)
        elif allow_logos or allow_smart:
            save_manifest(icons, logo_scanned=logo_scanned)
        else:
            save_manifest(icons, scanned)
    print(
        f'Website icon sync complete: {downloaded} added, {len(icons)} total cached, '
        f'{len(candidates) - downloaded} kept on fallback, {failed} pages failed, {new_bytes:,} bytes added '
        f'(existing icon data {total_existing_bytes:,} bytes).',
        flush=True,
    )


if __name__ == '__main__':
    main()

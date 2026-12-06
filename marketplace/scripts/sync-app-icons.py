#!/usr/bin/env python3
"""Download verified Mac App Store icons for catalog entries with store links.

Only explicit apps.apple.com links with an App Store ID are considered. The
lookup response must return that exact ID, a software record, a close title
match, and an HTTPS Apple image host before the image is saved.
"""
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, parse_qs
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
LOOKUP = 'https://itunes.apple.com/lookup'
USER_AGENT = 'CuratedMacAppsIconSync/1.0 (https://github.com/balaji-sivasakthi/curated-mac-apps)'


def title_key(value):
    return re.sub(r'[^a-z0-9]+', '', value.casefold())


def store_id(app):
    url = app.get('store') or ''
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in {'apps.apple.com', 'itunes.apple.com'}:
        return None
    match = re.search(r'/id(\d+)(?:$|[/?])', parsed.path)
    if not match:
        return None
    country = parsed.path.strip('/').split('/')[0].lower()
    language_prefixes = {'en', 'fr', 'de', 'es', 'it', 'ja', 'ko', 'zh', 'pt', 'nl', 'ru', 'uk', 'ar', 'he', 'da', 'fi', 'nb'}
    if not re.fullmatch(r'[a-z]{2}', country) or country in language_prefixes:
        country = 'us'
    return match.group(1), country


def fetch_json(url):
    request = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    with urlopen(request, timeout=25) as response:
        if response.status != 200:
            raise RuntimeError(f'Apple lookup returned HTTP {response.status}')
        return json.load(response)


def fetch_bytes(url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not (parsed.hostname or '').endswith('.mzstatic.com'):
        raise ValueError('Artwork URL is not on Apple’s HTTPS image host')
    request = Request(url, headers={'User-Agent': USER_AGENT})
    with urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f'Artwork request returned HTTP {response.status}')
        data = response.read(8_000_001)
        if len(data) > 8_000_000:
            raise ValueError('Artwork exceeds the 8 MB safety limit')
        kind = response.headers.get_content_type()
    if kind == 'image/png' and data.startswith(b'\x89PNG\r\n\x1a\n'):
        return data, 'png'
    if kind in {'image/jpeg', 'image/jpg'} and data.startswith(b'\xff\xd8\xff'):
        return data, 'jpg'
    raise ValueError(f'Unsupported or invalid artwork format: {kind}')


def save_manifest(icons):
    current = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'schemaVersion': 1}
    current['schemaVersion'] = 1
    current['icons'] = icons
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(MANIFEST)


def main():
    apps = json.loads(CATALOG.read_text()).get('apps', [])
    existing = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'schemaVersion': 1, 'icons': {}}
    icons = existing.setdefault('icons', {})
    candidates = {}
    for app in apps:
        parsed = store_id(app)
        if parsed:
            apple_id, country = parsed
            candidates.setdefault((country, apple_id), []).append(app)

    groups = {}
    for (country, apple_id), matches in candidates.items():
        groups.setdefault(country, []).append((apple_id, matches))

    added = failed = 0
    for country, items in groups.items():
        # Apple documents comma-separated ID lookup. Keep each request bounded.
        for offset in range(0, len(items), 10):
            batch = items[offset:offset + 10]
            ids = ','.join(item[0] for item in batch)
            try:
                response = fetch_json(f'{LOOKUP}?id={ids}&entity=software&country={country}')
                results = {str(item.get('trackId')): item for item in response.get('results', [])}
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
                failed += len(batch)
                print(f'Lookup failed for {country} batch: {exc}', file=sys.stderr)
                continue

            for apple_id, records in batch:
                listing = results.get(apple_id)
                if not listing or listing.get('kind') not in {'software', 'mac-software'}:
                    continue
                title = listing.get('trackCensoredName') or listing.get('trackName') or ''
                artwork = listing.get('artworkUrl512') or listing.get('artworkUrl100')
                if not artwork:
                    continue
                for app in records:
                    cached = icons.get(app['id'])
                    if cached:
                        cached_path = DIST / cached.get('path', '')
                        if cached_path.is_file() and hashlib.sha256(cached_path.read_bytes()).hexdigest() == cached.get('sha256'):
                            continue
                    # Store links are the catalog's explicit app-to-store mapping.
                    # The returned title is an additional guard against stale or
                    # accidentally mismatched links; uncertain aliases stay fallback.
                    ratio = SequenceMatcher(None, title_key(app['name']), title_key(title)).ratio()
                    if ratio < 0.68 and title_key(app['name']) not in title_key(title):
                        print(f'Skip title mismatch: {app["name"]!r} vs {title!r}')
                        continue
                    try:
                        image, extension = fetch_bytes(artwork)
                    except (HTTPError, URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
                        failed += 1
                        print(f'Artwork failed for {app["name"]}: {exc}', file=sys.stderr)
                        continue
                    relative = f'app-icons/{app["id"]}.{extension}'
                    ICON_DIR.mkdir(parents=True, exist_ok=True)
                    (DIST / relative).write_bytes(image)
                    icons[app['id']] = {
                        'path': relative,
                        'method': 'app-store',
                        'source': app['store'],
                        'appleId': apple_id,
                        'appleTitle': title,
                        'sha256': hashlib.sha256(image).hexdigest(),
                    }
                    save_manifest(icons)
                    added += 1
                    print(f'Added {app["name"]}')
            time.sleep(0.5)

    save_manifest(icons)
    candidate_ids = {app['id'] for app in apps if store_id(app)}
    covered = candidate_ids.intersection(icons)
    print(f'Icon sync complete: {added} downloaded, {len(covered)} cached total, {len(candidate_ids - covered)} left on fallback, {failed} failed.')


if __name__ == '__main__':
    main()

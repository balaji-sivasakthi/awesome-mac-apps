# Curated Mac Apps marketplace

A local app-discovery site built from this repository's catalog, with search, categories, filters, saved favorites, app details, and developer submissions through GitHub.

## Run locally

From the repository root:

```sh
python3 -m http.server 4173 --bind 127.0.0.1 --directory marketplace/dist
```

Open [http://127.0.0.1:4173](http://127.0.0.1:4173). Stop the server with Ctrl+C.

The site uses plain HTML, CSS, and JavaScript. No package installation or build step is required to run it. Saved apps stay in the current browser; app downloads and purchases take place on developers' websites.

## Refresh the app catalog

The site lists whatever is in `marketplace/dist/catalog.json`. After editing `README.md`, `command-line-apps.md`, or `editor-plugin.md`, regenerate that file and commit it with the list change. Pull requests that skip this step do not update the marketplace. From the repository root, run:

```sh
python3 marketplace/scripts/build-catalog.py
python3 marketplace/scripts/sync-app-icons.py
python3 marketplace/scripts/sync-website-icons.py
python3 marketplace/scripts/sync-website-icons.py --favicons
python3 marketplace/scripts/sync-github-icons.py
python3 marketplace/scripts/check-site.py
node --check marketplace/dist/app.js
```

Commit the updated `marketplace/dist/catalog.json` with the list changes. Deployment metadata is local and excluded from this GitHub repository.

The icon sync downloads artwork only for catalog entries with a direct Mac App Store link and ID. It verifies Apple's returned app ID and title, records the listing and image checksum in `marketplace/icon-manifest.json`, and stores the image in `marketplace/dist/app-icons/`. Apps without a confident match keep the generated letter-and-color fallback. Re-run it after rebuilding the catalog to add icons for new store-linked apps.

The website icon sync checks the remaining entries' listed official websites. It accepts only high-resolution `apple-touch-icon` images or icons declared in a web app manifest, and requires the page title to match the app name. Generic favicons, social preview images, GitHub/GitLab repository pages, mismatched titles, and failed downloads remain on the existing fallback. Website icon downloads have a 100 MB total size cap.

Run the website sync with `--favicons` to use a remaining site's declared favicon or its `/favicon.ico` as the app's site logo. This pass records its own page checkpoints in the icon manifest and keeps the fallback for sites it cannot reach or whose icon format is unsupported.

The repository icon sync uses the repository explicitly listed in an app's `Source` link. It requires the repository README title to match the app and an image whose filename identifies it as an app icon. It ignores social cards, screenshots, badges, and repository logos, and resumes from the checked-page IDs recorded in the icon manifest.

## Sponsored placements

Paid placements live in `marketplace/dist/sponsors.json` and only affect this site; they never change the Markdown lists.

- `spotlight` is the large hero card. Set `app` to a name in the catalog, `disclosure` to `sponsored` for a paid slot (shown as "Sponsored") or `house` for the maintainer's own pick, and optionally `tagline`, `image`, `imageAlt`, and `icon` (files in `dist/`).
- `featured` is a list of `{"app": "Name", "until": "YYYY-MM-DD"}` entries pinned to the top of Discover and of the app's category, each labelled "Sponsored".
- `until` is the last day shown. Expired entries drop off automatically; `null` means no end date.

Plans, prices, and checkout links for the [Advertise page](dist/advertise.html) are in `site.json` under `advertise.plans`. A plan without a `checkout` URL (for example a Stripe Payment Link) opens an email to `advertise.email` with the plan and the details needed prefilled; if no email is set, it opens the sponsorship request form on GitHub instead. The address is public on the page and in this repository. Prices are left blank until you set them.

## Analytics

Analytics is off by default. GoatCounter doesn't count visits from localhost, so check it on the live site. To turn it on, create a site on [GoatCounter](https://www.goatcounter.com/) and put its code (the `mysite` in `mysite.goatcounter.com`) in `site.json` under `analytics.goatcounter`. GoatCounter uses no cookies. The site then counts page views by path only (search terms are not sent), clicks to developer websites as `click/<app>`, sponsored clicks as `sponsored-click/<app>`, and Advertise plan clicks as `advertise/<plan>`.

## Security headers

Each page carries a Content Security Policy in a `<meta>` tag, and `dist/vercel.json` sends the same policy as a header along with `frame-ancestors 'none'`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, and `Permissions-Policy`. The policy allows scripts only from this site and GoatCounter, styles from this site and Google Fonts, and no inline scripts or styles; `check-site.py` fails if a page adds either. The GoatCounter script is pinned to `count.v4.js` with a Subresource Integrity hash, so a changed copy will not run. To add another external service, update the policy in all three HTML pages and `vercel.json`.

## Privacy and sponsor terms

`dist/privacy.html` describes what the site collects. Sponsor terms are on the Advertise page under `#terms`. Update both if you change analytics, hosting, or how sponsorship is sold.

## New apps

`build-catalog.py` stores an `added` date on each record: the date it was first built into the catalog, carried over on every rebuild. The home page shows apps added in the last `newWindowDays` days (from `site.json`), and the **New** filter and **Newest first** sort use the same date.

## Source and licensing

Catalog content uses the terms documented in [catalog license](../LICENSES/CATALOG.md) and [source notices](../ATTRIBUTION.md). Original marketplace code uses the repository's [MIT license](../LICENSE). Public copies of the site should use their own name and logo; see [TRADEMARK.md](../TRADEMARK.md).

from pathlib import Path
import json,re
import hashlib
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'dist/catalog.json').read_text())
apps=data['apps']
assert len(apps)>2700
assert len({a['id'] for a in apps})==len(apps)
assert sum(a['name']=='NotchDude' for a in apps)==1
assert next(a for a in apps if a['name']=='Obsidian')['category']=='Writing & notes'
assert next(a for a in apps if a['name']=='Bitwarden')['category']=='Security & privacy'
excluded={'NotchMuse','Sonar','Agent Island','Atoll','CodexIsland','Boring Notch','DynamicHorizon','HeyMate','ILoveNotch','NotchNook','Notchly','Peninsula','Brink','Metrune'}
assert not excluded.intersection(a['name'] for a in apps)
icon_manifest=json.loads((root/'icon-manifest.json').read_text())
assert icon_manifest.get('schemaVersion')==1
icon_records=icon_manifest.get('icons',{})
website_favicon_ids=set(icon_manifest.get('websiteFaviconScanned',[]))
def logo_dimensions(data):
 if data.lstrip().startswith((b'<svg',b'<?xml')):
  try:root=ET.fromstring(data)
  except ET.ParseError:return None
  if root.tag.rsplit('}',1)[-1]!='svg':return None
  values=re.split(r'[ ,]+',root.get('viewBox','').strip())
  if len(values)==4:
   try:return float(values[2]),float(values[3])
   except ValueError:return None
  def number(value):
   match=re.match(r'\s*(\d+(?:\.\d+)?)',value or '')
   return float(match.group(1)) if match else 0
  return number(root.get('width')),number(root.get('height'))
 if data.startswith(b'\x89PNG\r\n\x1a\n'):return int.from_bytes(data[16:20],'big'),int.from_bytes(data[20:24],'big')
 if data.startswith(b'RIFF') and data[8:12]==b'WEBP' and data[12:16]==b'VP8X':return int.from_bytes(data[24:27],'little')+1,int.from_bytes(data[27:30],'little')+1
 if data.startswith(b'\xff\xd8\xff'):
  i=2
  while i+4<len(data):
   if data[i]!=255:i+=1;continue
   marker=data[i+1];i+=2
   if marker in {192,193,194,195,197,198,199,201,202,203,205,206,207}:return int.from_bytes(data[i+5:i+7],'big'),int.from_bytes(data[i+3:i+5],'big')
   i+=max(int.from_bytes(data[i:i+2],'big'),2)
 return None
assert len({a['id'] for a in apps if a.get('icon')})==sum(bool(a.get('icon')) for a in apps)
for app in apps:
 if not app.get('icon'):continue
 record=icon_records.get(app['id'])
 assert record and record.get('path')==app['icon'] and record.get('sha256'),('missing icon provenance',app['name'])
 if record.get('method')=='app-store' or (record.get('appleId') and record.get('appleTitle')):
  assert record.get('appleId') and record.get('appleTitle'),('incomplete App Store provenance',app['name'])
  assert (record.get('source') or '').startswith('https://apps.apple.com/'),('icon source must be an App Store listing',app['name'])
 elif record.get('method')=='website-favicon':
  assert record.get('iconUrl'),('missing website favicon URL',app['name'])
  assert record.get('source')==app['url'],('website icon must come from the listed official site',app['name'])
 elif (record.get('method') or '').startswith('website-'):
  assert record.get('iconUrl'),('missing website icon URL',app['name'])
  if app['id'] not in website_favicon_ids:
   assert record.get('pageTitle'),('missing website title provenance',app['name'])
  assert record.get('source')==app['url'],('website icon must come from the listed official site',app['name'])
 elif record.get('method')=='github-readme-icon':
  assert record.get('iconUrl') and record.get('pageTitle'),('incomplete repository icon provenance',app['name'])
  assert record.get('source')==app.get('source'),('repository icon must come from the listed source',app['name'])
  assert urlsplit(record['source']).hostname=='github.com',('repository icon source must be GitHub',app['name'])
 else:raise AssertionError(('unknown icon source',app['name'],record.get('method')))
 icon=(root/'dist'/app['icon']).resolve()
 assert icon.is_relative_to((root/'dist').resolve()) and icon.is_file(),('missing or unsafe icon path',app['name'])
 data_bytes=icon.read_bytes()
 assert hashlib.sha256(data_bytes).hexdigest()==record['sha256'],('icon checksum mismatch',app['name'])
 is_svg=data_bytes.lstrip().startswith((b'<svg',b'<?xml')) and logo_dimensions(data_bytes)
 assert data_bytes.startswith(b'\x89PNG\r\n\x1a\n') or data_bytes.startswith(b'\xff\xd8\xff') or (data_bytes.startswith(b'RIFF') and data_bytes[8:12]==b'WEBP') or data_bytes.startswith(b'\x00\x00\x01\x00') or is_svg,('invalid icon image',app['name'])
 if record.get('method') in {'website-site-logo','website-site-image'}:
  dimensions=logo_dimensions(data_bytes)
  max_ratio=2.0 if record.get('method')=='website-site-logo' else 1.35
  min_size=24 if is_svg else 128
  assert dimensions and min(dimensions)>=min_size and max(dimensions)/min(dimensions)<=max_ratio,('site image must be high resolution and app-like',app['name'])
for app in apps:
 assert app['name'] and app['description'] and app['category']
 assert urlsplit(app['url']).scheme in ('https','http')
 assert not re.search(r'[?&](?:via|ref|utm_\w+)=',app['url'])
names={a['name'] for a in apps}
for app in apps:
 assert re.fullmatch(r'\d{4}-\d{2}-\d{2}',app.get('added') or ''),('missing added date',app['name'])
sponsors=json.loads((root/'dist/sponsors.json').read_text())
def check_entry(entry,where):
 assert entry['app'] in names,(where,'app not in catalog',entry['app'])
 assert entry.get('until') is None or re.fullmatch(r'\d{4}-\d{2}-\d{2}',entry['until']),(where,'until must be YYYY-MM-DD or null')
spot=sponsors.get('spotlight')
if spot:
 check_entry(spot,'spotlight')
 assert spot.get('disclosure') in ('house','sponsored'),'spotlight disclosure must be house or sponsored'
 for key in ('image','icon'):
  if spot.get(key):assert (root/'dist'/spot[key]).is_file(),('spotlight '+key,spot[key])
assert isinstance(sponsors.get('featured'),list),'sponsors.featured must be a list'
for entry in sponsors['featured']:check_entry(entry,'featured')
site=json.loads((root/'dist/site.json').read_text())
assert re.fullmatch(r'[a-z0-9-]*',site['analytics'].get('goatcounter','')),'goatcounter must be a site code like "mysite"'
assert site['advertise'].get('email','').endswith('@junglebirds.in') or not site['advertise'].get('email'),'advertise.email must be a junglebirds.in address'
assert not site['advertise'].get('email') or re.fullmatch(r'[^\s@<>"]+@[^\s@<>"]+\.[A-Za-z]{2,}',site['advertise']['email']),'advertise.email must be an email address'
for plan in site['advertise']['plans']:
 assert plan['id'] and plan['name'] and plan['summary'],plan
 # Only Dodo Payments product links are accepted, so a pull request can't swap in someone else's checkout.
 assert not plan.get('checkout') or re.fullmatch(r'https://checkout\.dodopayments\.com/buy/pdt_[A-Za-z0-9]+(\?quantity=1)?',plan['checkout']),('checkout must be a https://checkout.dodopayments.com/buy/pdt_… link',plan['id'])
for asset in ['index.html','styles.css','app.js','logo.svg','notchdude-logo.webp','notchdude-app.jpg','advertise.html','advertise.js','sponsors.json','site.json','pages.css','privacy.html','vercel.json']:
 assert (root/'dist'/asset).is_file(),asset
for page in ['index.html','advertise.html','privacy.html']:
 html=(root/'dist'/page).read_text()
 assert 'Content-Security-Policy' in html,(page,'missing CSP meta')
 assert '<style' not in html and ' style="' not in html and not re.search(r'<script(?![^>]*\bsrc=)',html),(page,'inline style or script would break the CSP')
print(f'Site checks passed: {len(apps)} records, unique IDs, added dates, preserved exclusions, clean URLs, sponsor and site config, and complete assets.')

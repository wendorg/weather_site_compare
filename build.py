import json
from pathlib import Path
from server import cities, get

output = Path('dist')
output.mkdir(exist_ok=True)
for i in range(len(cities)):
    data = json.loads(get(i))
    print(i, list(map(len, data['rows'])), list(map(len, data['hourly'])))
    if not any(data['rows']):
        raise RuntimeError('No forecasts')
    (output / f'{i}.json').write_text(json.dumps(data, ensure_ascii=False))
page = Path('index.html').read_text().replace('const stations=null', 'const stations='+json.dumps([c[-2:] for c in cities]))
page = page.replace('<!-- production-adsense -->', """<meta name="google-adsense-account" content="ca-pub-6905715547700089">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6905715547700089" crossorigin="anonymous"></script>""")
(output / 'index.html').write_text(page)

(output / 'municipalities.json').write_bytes(Path('municipalities.json').read_bytes())

from concurrent.futures import ThreadPoolExecutor
from server import regions
import time

def publish_region(code):
    time.sleep(1)
    data = json.loads(get(code))
    if not all(data['rows'][:4]):
        time.sleep(3)
        data = json.loads(get(code))
    print(code, list(map(len, data['rows'][:4])), len(data['hourly'][0]), flush=True)
    (output / f'{code}.json').write_text(json.dumps(data, ensure_ascii=False))
    return all(data['rows'][:4])

with ThreadPoolExecutor(max_workers=3) as pool:
    coverage = sum(pool.map(publish_region, regions))
print('Complete regions:', coverage, '/', len(regions))
if coverage < len(regions)*0.90:
    raise RuntimeError('Forecast coverage too low')

from history import build_archive
build_archive(output)

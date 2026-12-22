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
(output / 'index.html').write_text(page)

(output / 'municipalities.json').write_bytes(Path('municipalities.json').read_bytes())

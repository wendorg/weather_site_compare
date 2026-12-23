"""Daily archive by representative forecast area. Dates and retrieval times are JST."""
import concurrent.futures as futures
import datetime as dt
import html
import json
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REGIONS = json.loads((ROOT/'regions.json').read_text())
SHORTCUTS = ['4610','5010','4410','6200','5110','8210']
JST = dt.timezone(dt.timedelta(hours=9))
PUBLIC = 'https://wendorg.github.io/weather_site_compare/history.json'

def fetch(url):
    return subprocess.check_output(['curl','-fsSL','--max-time','15',url]).decode()

def observations(task):
    date, path = task
    base = 'https://tenki.jp/past/'+date.replace('-','/')+'/'
    def rows(kind):
        time.sleep(.45)
        try:
            page = fetch(base+kind+'/'+path+'/')
        except subprocess.CalledProcessError:
            return []
        return re.findall(r'<tr\b[^>]*>(.*?)</tr>',page,re.S)
    sky = {}
    for tr in rows('weather'):
        name = re.search(r'class="name-entry".*?>([^<>]+)</a>',tr)
        label = re.search(r'class="weather-entry-telop">([^<>]+)<',tr)
        if name and label:
            temps=re.findall(r'class="(?:temp-entry-telop (?:red|blue)|precip-entry-telop)">(-?\d+(?:\.\d+)?)',tr)
            sky[name[1]]=[label[1],*map(float,temps)]
    by_station = {}
    for tr in rows('amedas'):
        station = re.search(r'class="point-name".*?/(\d+)\.html">([^<>]+)</a>',tr)
        if not station:
            continue
        cells = re.findall(r'<td\b[^>]*>(.*?)</td>',tr,re.S)
        def number(cell):
            m=re.match(r'-?\d+(?:\.\d+)?',html.unescape(re.sub('<[^>]+>','',cell)).strip())
            return float(m[0]) if m else None
        if len(cells)>=4:
            name=station[2]
            report=sky.get(name,[None])
            nums=list(map(number,cells[1:4]))
            if all(n is None for n in nums) and len(report)==4:
                by_station[station[1]]=[name,*report,'weather']
            else:
                by_station[station[1]]=[name,report[0],*nums]
    return date, path, by_station

def fill(history,today):
    days=[str(today-dt.timedelta(days=k)) for k in range(1,8)]
    groups={}
    for code,r in REGIONS.items():
        groups.setdefault(r['t'],[]).append(code)
    tasks=[]
    for date in days:
        day=history.setdefault(date,{})
        for path,codes in groups.items():
            if any('obs' not in day.get(code,{}) for code in codes):
                tasks.append((date,path))
    with futures.ThreadPoolExecutor(3) as pool:
        for date,path,stations in pool.map(observations,tasks):
            for code in groups[path]:
                obs=stations.get(REGIONS[code]['station'])
                if obs and any(v is not None for v in obs[2:5]):
                    history[date].setdefault(code,{})['obs']=obs
    return history

def meteo(codes, target):
    """Get tomorrow's forecast at fixed public reference points, never user coordinates."""
    results={}
    for offset in range(0,len(codes),35):
        group=codes[offset:offset+35]
        lat,lon=[','.join(str(REGIONS[k][field]) for k in group) for field in ('lat','lon')]
        keys=['weather_code','temperature_2m_max','temperature_2m_min','precipitation_probability_max']
        url=f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&timezone=Asia%2FTokyo&forecast_days=2&daily='+','.join(keys)
        try:
            items=json.loads(fetch(url))
            if isinstance(items,dict):items=[items]
            if len(items)!=len(group):continue
            for k,item in zip(group,items):
                d=item['daily']
                i=d['time'].index(target)
                code,h,l,r=(d[f][i] for f in keys)
                if code is None:continue
                w='晴れ' if code<2 else '曇り' if code<4 else '霧' if code<50 else '雪' if 71<=code<=77 or code in (85,86) else '雷雨' if code>=95 else '雨'
                results[k]=[w,h,l,r]
        except (subprocess.CalledProcessError,KeyError,IndexError,ValueError,TypeError):
            print('Open-Meteo history batch unavailable',offset)
        time.sleep(.25)
    return results

def build_archive(output):
    today=dt.datetime.now(JST).date()
    target=str(today+dt.timedelta(days=1))
    seed=json.loads((ROOT/'history-seed.json').read_text())
    # Preserve the last successful deployment even on transient download errors.
    for attempt in range(3):
        try:
            previous=json.loads(fetch(PUBLIC+'?build='+str(int(time.time()))))
            if not isinstance(previous,dict) or not previous:raise ValueError()
            seed.update(previous)
            break
        except (subprocess.CalledProcessError,ValueError):
            if attempt==2:
                if str(today)>max(seed):raise
            else: time.sleep(2)
    archive={k:v for k,v in seed.items() if str(today-dt.timedelta(days=7))<=k<=target}
    fill(archive,today)
    future=archive.setdefault(target,{})
    # Prefer a complete snapshot taken closest to 18:00 JST on the preceding day.
    candidates={}
    for code in REGIONS:
        key=str(SHORTCUTS.index(code)) if code in SHORTCUTS else code
        d=json.loads((output/(key+'.json')).read_text())
        if d['dates'][1]!=target:continue
        prior=future.get(code)
        def distance(clock):
            h,m=map(int,clock[-5:].split(':'))
            return abs(18*60-h*60-m)
        if prior and all(prior['rows']) and distance(prior['asof'])<=distance(d['time']):continue
        candidates[code]=dict(asof=d['dates'][0]+' '+d['time'],rows=[r[1] if len(r)>1 else None for r in d['rows']])
    extra=meteo([k for k in candidates if k not in SHORTCUTS],target)
    for code,entry in candidates.items():
        if code in extra:entry['rows'][4]=extra[code]
        if sum(map(bool,entry['rows']))>=sum(map(bool,future.get(code,{}).get('rows',[]))):
            future[code]=entry
    print('Archived tomorrow:',sum(all(x['rows']) for x in future.values()),'complete')
    (output/'history.json').write_text(json.dumps(archive,ensure_ascii=False,separators=(',',':')))

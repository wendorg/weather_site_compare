import datetime as dt, json, re, subprocess, html, time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
cities=[
('14/4610','3/17','14104','kanagawa','140000',35.44,139.64),
('22/5010','5/25','22101','shizuoka','220000',34.98,138.38),
('13/4410','3/16','13101','tokyo','130000',35.69,139.75),
('27/6200','6/30','27127','osaka','270000',34.70,135.50),
('23/5110','5/26','23106','aichi','230000',35.17,136.90),
('40/8210','9/43','40133','fukuoka','400000',33.59,130.40)]
regions=json.loads(Path(__file__).with_name('regions.json').read_text())
cache={}
def get(i,point=None):
    region=regions.get(i)
    if region:
        y,t,c,j,a,b=[region[k] for k in ('y','t','c','office','lat','lon')]
        p=''
    else:
        y,t,c,p,j,a,b=cities[i]
    nearby=None
    if point:
        import math
        a,b=point
        distances=[111*math.hypot(a-x,(b-y)*math.cos(math.radians(a))) for *_,x,y in cities]
        if min(distances)<=10:
            nearby=distances.index(min(distances))
            y,t,c,p,j,_,_=cities[nearby]
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    if not point and i in cache and (now-cache[i][0]).total_seconds()<600 and cache[i][0].date()==now.date():return cache[i][1]
    urls=[f'https://weather.yahoo.co.jp/weather/jp/{y}.html',f'https://tenki.jp/forecast/{t}/{y.split("/")[1]}/{c}/',f'https://weathernews.jp/onebox/tenki/{p}/{c}/',f'https://www.jma.go.jp/bosai/forecast/data/forecast/{j}.json',f'https://api.open-meteo.com/v1/forecast?latitude={a}&longitude={b}&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=Asia%2FTokyo']
    if region:
        urls[2]=f'https://weathernews.jp/onebox/{a}/{b}/'
    days=[now.date()+dt.timedelta(days=k) for k in range(7)]
    hourly=[{},{}]
    urls.append(urls[1]+'1hour.html')
    urls[4]+='&hourly=weather_code,temperature_2m,precipitation_probability'
    def weather(code):
        if code is None:return '—'
        return '晴れ' if code<2 else '曇り' if code<4 else '霧' if code<50 else '雪' if 71<=code<=77 or code in (85,86) else '雷雨' if code>=95 else '雨'
    def symbol(code):
        return {'101':'晴時々曇','102':'晴一時雨','110':'晴のち曇','111':'晴のち曇','201':'曇時々晴','202':'曇一時雨','203':'曇時々雨','210':'曇のち晴','211':'曇のち晴','212':'曇のち雨','214':'曇のち雨','313':'雨のち曇'}.get(code,{'1':'晴れ','2':'曇り','3':'雨','4':'雪'}.get(code[0],'—'))
    def read(n):
        if region and n==4:return []
        if point and nearby is None and n!=4:return []
        out=[]
        try:
            raw=subprocess.check_output(['curl','-fsSL','--max-time','10',urls[n]]).decode()
            if n==3 and region:
                reports=json.loads(raw)
                for period,report in enumerate(reports):
                    for series in report['timeSeries']:
                        code=region['station'] if 'temps' in series['areas'][0] or 'tempsMax' in series['areas'][0] else region['zone']
                        candidates=series['areas']
                        match=next((a for a in candidates if a['area']['code']==code),None)
                        if match:
                            series['areas']=[match]
                        elif not period:
                            series['areas']=[]
                raw=json.dumps(reports)
            if n<3 or n==5:
                s=re.sub(r'<(script|style)\b.*?</\1>',' ',raw,flags=re.S|re.I)
                s=' '.join(html.unescape(re.sub('<[^>]+>',' ',s)).replace('％','%').split())
            if n==5:
                for date,w,t,r in re.findall(r'(\d+年\d+月\d+日).{0,120}?01 02 03 .{0,85}?24 天気 (.*?) 気温 \(℃\) (.*?) 降水確率 \(%\) (.*?) 降水量',s):
                    base=dt.datetime.strptime(date,'%Y年%m月%d日')
                    for k,(wx,temp,pop) in enumerate(zip(w.split(),t.split()[-24:],r.split()),1):
                        hourly[0][(base+dt.timedelta(hours=k)).strftime('%Y-%m-%dT%H:00')]=[wx,float(temp) if temp!='---' else None,int(pop) if pop.isdigit() else None]
                return []
            if n==4:
                hour=json.loads(raw)['hourly']
                for key,code,temp,pop in zip(hour['time'],hour['weather_code'],hour['temperature_2m'],hour['precipitation_probability']):
                    hourly[1][key]=[weather(code),temp,pop]
            for idx,day in enumerate(days):
                date=str(day)
                if idx>=2 and n in (0,1):
                    dates,ws,ts,rs=re.search(r'日付 (\d+月[^天]{10,260}) 天気 (.*?) 気温 *[（(]℃[）)] (.*?) 降水 確率(?:（[%％]）)? ([\d %]+)',s).groups()
                    k=[(int(m),int(d)) for m,d in re.findall(r'(\d+)月(\d+)日',dates)].index((day.month,day.day))
                    w=ws.split()[k]
                    h,l=map(int,ts.split()[2*k:2*k+2])
                    r=int(rs.replace('%','').split()[k])
                elif idx>=2 and n==2:
                    table=' '.join(re.sub('<[^>]+>',' ',re.sub(r'<img[^>]*wxicon/(\d+).png[^>]*>',r' W\1 ',raw)).split())
                    code,h,l,r=re.search(rf' 0?{day.day} \(.\) (?:[A-E] )?W(\d+) (-?\d+) ℃ (-?\d+) ℃ (\d+) %',table).groups()
                    w,h,l,r=symbol(code),int(h),int(l),int(r)
                elif idx>=2 and n==3:
                    f,g=json.loads(raw)[1]['timeSeries']
                    def item(series,key):
                        return series['areas'][0][key][next(k for k,x in enumerate(series['timeDefines']) if x.startswith(date))]
                    w=symbol(item(f,'weatherCodes'))
                    h,l,r=[int(v) if v else None for v in (item(g,'tempsMax'),item(g,'tempsMin'),item(f,'pops'))]
                elif n==4:
                    d=json.loads(raw)['daily']
                    k=d['time'].index(date)
                    code,h,l,r=[d[x][k] for x in ('weather_code','temperature_2m_max','temperature_2m_min','precipitation_probability_max')]
                    w=weather(code)
                elif n==3:
                    f,g,u=json.loads(raw)[0]['timeSeries']
                    def values(z,key):
                        if not z['areas']:return []
                        return [(x[11:13],int(v)) for x,v in zip(z['timeDefines'],z['areas'][0][key]) if x.startswith(date) and v]
                    w=next(v for x,v in zip(f['timeDefines'],f['areas'][0]['weathers']) if x.startswith(date)).replace('　','')
                    r=max((v for _,v in values(g,'pops')),default=None)
                    pairs=values(u,'temps')
                    temps=dict(pairs)
                    h,l=temps.get('09'),temps.get('00')
                    # A daytime-only bulletin can repeat the high in a trailing 00 slot.
                    if pairs and pairs[0][0]=='09' and h==l:l=None
                else:
                    prefix=rf'{day.month}月0?{day.day}日 *\( *[月火水木金土日] *\) '
                    pattern=prefix+r'.{0,75}?(\S+) (?:(?:真冬日|冬日|夏日|真夏日|猛暑日|酷暑日|熱帯夜) )*(?:最高 )?(-?\d+) *℃.{0,22}? (?:最低 )?(-?\d+) *℃.{0,70}?降水(?:確率)? ([\d% \-]+)'
                    w,h,l,pop=re.search(pattern,s).groups()
                    r=max(map(int,re.findall(r'(\d+) *%',pop)),default=None)
                    h,l=int(h),int(l)
                out.append([w,h,l,r])
        except Exception as e:print(n,type(e).__name__,flush=True)
        return out
    with ThreadPoolExecutor(6) as pool: rows=list(pool.map(read,range(6)))[:5]
    urls[3]='https://www.jma.go.jp/bosai/forecast/#area_type=offices&area_code='+j
    urls[4]='https://open-meteo.com/'
    data=json.dumps(dict(region=region,nearby=nearby,hourly=hourly,rows=rows,urls=urls,dates=list(map(str,days)),time=now.strftime('%H:%M')),ensure_ascii=False).encode()
    if not point and all(len(row)==7 for row in (rows[:4] if region else rows)):cache[i]=(now,data)
    return data
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/api/location':return self.send_error(404)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=100:raise ValueError
            a,b=map(float,json.loads(self.rfile.read(size)))
            if not (-90<=a<=90 and -180<=b<=180):raise ValueError
        except (ValueError,TypeError,OverflowError):return self.send_error(400)
        body=get(0,(round(a,2),round(b,2)))
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        self.path=self.path.split('?',1)[0]
        if self.path in ('/accuracy.html','/services.html','/about.html','/guide.css','/2026-12-24.csv'):
            import tempfile
            from publish import guides
            with tempfile.TemporaryDirectory() as folder:
                guides(Path(folder))
                body=(Path(folder)/self.path[1:]).read_bytes()
            mime={'.csv':'text/csv','.css':'text/css'}.get(Path(self.path).suffix,'text/html')
        elif self.path=='/municipalities.json':body=Path(__file__).with_name('municipalities.json').read_bytes();mime='application/json'
        elif self.path=='/history.json':
            from history import PUBLIC, fetch
            try:
                body=fetch(PUBLIC).encode()
            except subprocess.CalledProcessError:
                body=Path(__file__).with_name('history-seed.json').read_bytes()
            mime='application/json'
        elif self.path=='/':body=Path(__file__).with_name('index.html').read_bytes();mime='text/html'
        elif self.path.startswith('/api/region/') and self.path[12:] in regions:body=get(self.path[12:]);mime='application/json'
        elif re.fullmatch('/api/[0-5]',self.path):body=get(int(self.path[-1]));mime='application/json'
        else:return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()

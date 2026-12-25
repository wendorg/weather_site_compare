"""Build a readable first page and reproducible editorial tables."""
import csv
import json
import os
import re
import shutil
from decimal import Decimal
from pathlib import Path
from html import escape

SRC = Path('editorial')
NAMES = ['Yahoo!天気','tenki.jp','ウェザーニュース','気象庁','Open-Meteo']
META = '<meta name="google-adsense-account" content="ca-pub-6905715547700089">'
AD = '<script async crossorigin="anonymous" src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6905715547700089"></script>'
TITLES = {'accuracy':'過去の予報と実測値から見る各サイトの精度','services':'天気予報5サイトの特徴と違い','about':'そらくらべについて'}
CSV = '2026-12-24.csv'

def results(text):
    with (SRC/CSV).open(encoding='utf-8-sig') as stream:
        raw=list(csv.reader(stream))[1:]
    data={r[1]:list(map(Decimal,r[3:])) for r in raw}
    assert len(raw)==len(data)==140 and all(len(r)==12 for r in data.values())
    assert all(r[2][:10]=='2026-12-23' for r in raw)
    assert sum(all(r[0]<v for v in r[2::2]) for r in data.values())==35
    assert sum(all(r[0]>v for v in r[2::2]) for r in data.values())==21
    table='<figure><div class="scroll"><table><thead><tr><th>サイト</th><th>最高の誤差</th><th>最低の誤差</th></tr></thead><tbody>'
    examples='<figure><div class="scroll"><table><thead><tr><th>地点別の気温</th><th>大阪・最高</th><th>大阪・最低</th><th>東京・最高</th></tr></thead><tbody>'
    for i,name in enumerate(['観測値']+NAMES):
        examples+=f'<tr><td>{name}</td><td>{data["大阪"][2*i]}℃</td><td>{data["大阪"][2*i+1]}℃</td><td>{data["東京"][2*i]}℃</td></tr>'
        if not i:continue
        table+=f'<tr><td>{name}</td>'
        for k in [0,1]:
            err=[abs(r[2*i+k]-r[k]) for r in data.values()]
            mean=sum(err)/len(err)
            table+=f'<td>{mean:.2f}℃<em style="width:{mean*50:.2f}%"></em></td>'
        table+='</tr>'
    end='</tbody></table></div>'
    return text.replace('<!-- results -->',table+end+'<figcaption>2026年12月24日、140地点の平均絶対誤差。棒の目盛りは共通で、右端が2℃です。</figcaption></figure>').replace('<!-- examples -->',examples+end+'</figure>')

def guides(output):
    for asset in [CSV,'guide.css']:
        shutil.copy(SRC/asset,output/asset)
    for key,title in TITLES.items():
        content=(SRC/(key+'.html')).read_text()
        if key=='accuracy':content=results(content)
        ads=AD if key in ('accuracy','services') and os.getenv('EDITORIAL_ADS')=='enabled' else ''
        page=f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | そらくらべ</title>{META}{ads}<link rel="stylesheet" href="guide.css">
</head><body><nav><div><a href="./">🌤️ そらくらべ</a><a href="./">予報を比較</a><a href="about.html">サイト情報</a></div></nav>
<main><article>{content}</article></main><footer><a href="accuracy.html">精度検証</a><a href="services.html">5サイトの違い</a><a href="about.html#contact">お問い合わせ</a><a href="about.html#privacy">プライバシー</a></footer></body></html>"""
        (output/(key+'.html')).write_text(page)

def snapshot(output):
    cards=[]
    for i,name in enumerate(['横浜','静岡','東京','大阪','名古屋','福岡']):
        d=json.loads((output/f'{i}.json').read_text())
        rows=[r[0] if r and r[0] else [None]*4 for r in d['rows']]
        highs=[r[1] for r in rows if r[1] is not None]
        rain=[r[3] for r in rows if r[3] is not None]
        def spread(values,unit):
            if len(values)<2:return '比較データ不足'
            return f'{min(values):g}〜{max(values):g}{unit}' if min(values)!=max(values) else f'全件{values[0]:g}{unit}'
        def fmt(x,u):
            return '—' if x is None else escape(str(x))+u
        count=sum(bool(re.search('雨|雪|みぞれ|あめ|ゆき',r[0] or '')) for r in rows)
        n=sum(bool(r[0] and r[0]!='—') for r in rows)
        wet=f'{n}件のうち{count}件が雨や雪に言及。' if n else ''
        label=escape(d['dates'][0]+' '+d['time'])
        lines=''.join(f'<tr><td>{site}</td><td>{fmt(w,"")}</td><td>{fmt(h,"℃")}</td><td>{fmt(l,"℃")}</td><td>{fmt(p,"%")}</td></tr>' for site,(w,h,l,p) in zip(NAMES[:4]+['MET Norway'],rows))
        cards.append(f"""<details {'open' if not i else ''}><summary>{name}　{label} 取得</summary>
<p>{wet}最高気温は{spread(highs,'℃')}、降水確率は{spread(rain,'%')}です。</p>
<table><thead><tr><th>サイト</th><th>天気</th><th>最高</th><th>最低</th><th>降水確率</th></tr></thead><tbody>{lines}</tbody></table></details>""")
    return '<h2>主要6都市の予報比較</h2><small>日本時間・掲載日の予報です。都市名を押すと内訳が開きます。</small>'+''.join(cards)

def publish(output,cities):
    guides(output)
    page=Path('index.html').read_text().replace('const stations=null','const stations='+json.dumps([c[-2:] for c in cities]))
    page=page.replace('<!-- production-adsense -->',META).replace('<!-- fallback-forecast -->',snapshot(output))
    (output/'index.html').write_text(page)

"""MET Norway Locationforecast, grouped by Japan local day."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))


def convert(payload, days):
    hourly = {}
    temps = defaultdict(list)
    weights = defaultdict(Counter)
    for step in payload['properties']['timeseries']:
        stamp = datetime.fromisoformat(step['time'].replace('Z', '+00:00')).astimezone(JST)
        day = stamp.date()
        data = step['data']
        temp = data['instant']['details'].get('air_temperature')
        if temp is not None:
            temps[day].append(temp)
        duration = 1 if data.get('next_1_hours') else 6
        period = data.get(f'next_{duration}_hours', {})
        code = period.get('summary', {}).get('symbol_code', '')
        label = next((v for k,v in [('snow','雪'),('sleet','みぞれ'),('thunder','雷雨'),
                      ('rain','雨'),('cloudy','曇り'),('fog','霧'),('fair','晴れ'),('clearsky','晴れ')]
                      if k in code), '—')
        if label != '—':
            weights[day][label] += min(duration, 24-stamp.hour)
        if duration == 1:
            hourly[stamp.isoformat()[:16]] = [label,temp,None,period['details'].get('precipitation_amount')]
    rows = []
    for day in days:
        if not temps[day]:
            rows.append([])
            continue
        label = weights[day].most_common(1)[0][0] if weights[day] else '—'
        rows.append([label,max(temps[day]),min(temps[day]),None])
    return rows if any(rows) else [], hourly

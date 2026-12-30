"""Builds passage.json from the published daily fish ladder counts.

Usage: pip install -r requirements.txt && python3 update.py [old.json [new.json]]
It starts from old.json, because the sites drop old years, and checks the result against it. Both default to
passage.json. .github/workflows/update.yml runs it every week.

- PGE, North Fork adult trap on the Clackamas: one spreadsheet a year, from 2022.
- ODFW, Willamette Falls fishway: one PDF a year, from 2021.
"""
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import openpyxl
import pdfplumber

PGE_PAGE = 'https://portlandgeneral.com/about/recreation-fish-wildlife/fish-counts/clackamas-fish-counts'
PGE_DATA = 'https://portlandgeneral.com/page-data/about/recreation-fish-wildlife/fish-counts/clackamas-fish-counts/page-data.json'
ODFW_PAGE = 'https://myodfw.com/willamette-falls-fish-counts'
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

# Run: first and last day of its season (month-day). A season that ends earlier in the year than it starts runs past New Year.
SEASONS = {
    'winterSteelhead': ('11-01', '05-31'), 'summerSteelhead': ('03-01', '10-31'), 'springChinook': ('04-01', '11-15'),
    'fallChinook': ('08-16', '12-31'), 'coho': ('08-15', '01-31'),
}
# The Falls closes its spring Chinook count on August 15.
FALLS_SEASONS = {**SEASONS, 'springChinook': ('02-15', '08-15')}

# Adults only. (group, column) -> (run, hatchery fish?). None where the sheet does not say.
PGE_COLUMNS = {
    ('Spring Chinook', 'Hatch. AD'): ('springChinook', True), ('Spring Chinook', 'Wild'): ('springChinook', False),
    ('Winter Steelhead', 'Hatch. AD'): ('winterSteelhead', True), ('Winter Steelhead', 'Wild'): ('winterSteelhead', False),
    ('Summer Steelhead', 'Hatch.'): ('summerSteelhead', True), ('Summer Steelhead', 'Wild'): ('summerSteelhead', False),
    ('Early Run Coho', 'Early Coho'): ('coho', False), ('Early Run Coho', 'AD Clip'): ('coho', True),
    ('Late Run Coho', 'Late Coho'): ('coho', False),
}


def fetch(url):
    for wait in (5, 30, None):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def number(text):
    text = (text or '').strip()
    return int(text.replace(',', '')) if re.fullmatch(r'-?[\d,]+', text) else None


def north_fork():
    """{run: {day: [all, hatchery]}} and the last day with a count."""
    page = json.dumps(json.loads(fetch(PGE_DATA)))
    counts, last = defaultdict(dict), ''
    for url in sorted(set(re.findall(r'//assets\.ctfassets\.net/[^"]+daily-fish-counts-20\d\d\.xlsx', page))):
        year = int(url[-9:-5])
        book = openpyxl.load_workbook(io.BytesIO(fetch('https:' + url)), data_only=True)
        for sheet in book:
            rows = list(sheet.iter_rows(values_only=True))
            month = MONTHS.index(sheet.title.split()[0]) + 1
            head = next(i for i, r in enumerate(rows) if r[0] == 'Day')
            columns, group = {}, None
            for i, (a, b) in enumerate(zip(rows[head - 1], rows[head])):
                group = a.strip() if a else group
                if (group, (b or '').strip()) in PGE_COLUMNS:
                    columns[i] = PGE_COLUMNS[group, b.strip()]
            if len(columns) != len(PGE_COLUMNS):
                raise SystemExit(f'{sheet.title}: columns changed, found {sorted(columns.values())}')
            total = [0, 0]
            for r in rows[head + 1:]:
                if not str(r[0] or '').strip().isdigit():
                    continue
                day = f'{year}-{month:02}-{int(r[0]):02}'
                counted = isinstance(r[1], datetime) or str(r[1] or '').strip().lower() == 'no fish'
                if not counted and not any(isinstance(r[i], (int, float)) for i in columns):
                    continue
                last = max(last, day)
                for i, (run, hatchery) in columns.items():
                    n = int(r[i]) if isinstance(r[i], (int, float)) else 0
                    at = counts[run].setdefault(day, [0, 0])
                    at[0] += n
                    at[1] += n if hatchery else 0
    return counts, last


def falls():
    page = fetch(ODFW_PAGE).decode()
    links = {}
    for url in re.findall(r'href="([^"]+\.pdf)"', page):
        name = urllib.parse.unquote(url)
        found = re.search(r'(20\d\d)[ _]Monthly', name)
        if found:
            links.setdefault(int(found[1]), urllib.parse.urljoin(ODFW_PAGE, url))
    counts, last = defaultdict(dict), ''
    for year, url in sorted(links.items()):
        with pdfplumber.open(io.BytesIO(fetch(url))) as pdf:
            for sheet in pdf.pages:
                month = MONTHS.index(re.search(r'Month:\s*(\w+)', sheet.extract_text())[1]) + 1
                table = max(sheet.extract_tables(), key=len)
                fish = kind = None
                columns = {}
                for i in range(len(table[0])):
                    fish = (table[0][i] or '').strip() or fish
                    kind = (table[1][i] or '').strip() or kind
                    if not (table[2][i] or '').startswith('Daily') or not kind:
                        continue
                    if kind.startswith(('Winter', 'Summer')):
                        columns[i] = kind.split()[0].lower() + 'Steelhead'
                    elif kind == 'Adult':
                        columns[i] = 'coho' if fish == 'Coho' else 'chinook'
                if len(columns) != 4:
                    raise SystemExit(f'{year}-{month}: columns changed, found {columns}')
                # ODFW marks August 15, the last day of spring Chinook, as "*15".
                rows = {number((r[0] or '').replace('*', '')): r for r in table}
                missing = [d for d in range(1, monthrange(year, month)[1] + 1) if d not in rows]
                if missing:
                    raise SystemExit(f'{year}-{month}: no row for day {missing}')
                for d in range(1, monthrange(year, month)[1] + 1):
                    r = rows[d]
                    day = f'{year}-{month:02}-{d:02}'
                    for i, run in columns.items():
                        n, clipped = number(r[i]), number(r[i + 1])
                        if n is None:
                            continue
                        last = max(last, day)
                        if run == 'chinook':
                            run = 'springChinook' if day[5:] <= '08-15' else 'fallChinook'
                        # ODFW corrects earlier days with negative counts. Keep them, so totals match.
                        counts[run][day] = [n, clipped or 0]
    return counts, last


def seasons(counts, last, spans):
    """{run: {from, to, years: {start year: {counts: daily, hatchery: share}}}}, full seasons and the current one."""
    out = {}
    for run, days in counts.items():
        start, end = spans[run]
        first = min(days)
        years = {}
        for y in range(int(first[:4]) - 1, int(last[:4]) + 1):
            a = date.fromisoformat(f'{y}-{start}')
            b = date.fromisoformat(f'{y + (end < start)}-{end}')
            if a.isoformat() < first[:8] + '01' or a.isoformat() > last:
                continue
            b = min(b, date.fromisoformat(last))
            span = [(a + timedelta(n)).isoformat() for n in range((b - a).days + 1)]
            daily = [days.get(d) for d in span]
            total = sum(d[0] for d in daily if d)
            years[y] = {'hatchery': round(sum(d[1] for d in daily if d) / total, 3) if total > 0 else None, 'counts': [d[0] if d else None for d in daily]}
        out[run] = {'from': start, 'to': end, 'years': years}
    return out


def merge(old, new):
    """Keeps seasons that the sites no longer list."""
    for run, r in new.items():
        years = {**old.get(run, {}).get('years', {}), **{str(y): v for y, v in r['years'].items()}}
        r['years'] = dict(sorted(years.items()))
    return new


def fish(counts):
    """Adults counted. Days that nobody counted are None."""
    return sum(n or 0 for n in counts)


def check(old, new, today):
    """Problems that should stop these counts from reaching anyone."""
    wrong = []
    for id_, place in new.items():
        was = old[id_]
        if place['through'] < was['through']:
            wrong.append(f"{place['name']}: counts go back from {was['through']} to {place['through']}")
        if place['through'] > today:
            wrong.append(f"{place['name']}: counted through {place['through']}, which has not happened yet")
        for run, r in was['runs'].items():
            for year, v in r['years'].items():
                now = place['runs'].get(run, {}).get('years', {}).get(year)
                if not now or len(now['counts']) < len(v['counts']):
                    wrong.append(f"{place['name']}, {run} {year}: days are missing")
                    continue
                # Both agencies correct recent counts, but never by much.
                a, b = fish(v['counts']), fish(now['counts'][:len(v['counts'])])
                if abs(a - b) > max(100, 0.1 * abs(a)):
                    wrong.append(f"{place['name']}, {run} {year}: the count for the same days went from {a} to {b}")
        for run, r in place['runs'].items():
            for year, v in r['years'].items():
                if fish(v['counts']) < -50 or max((n or 0 for n in v['counts']), default=0) > 20000:
                    wrong.append(f"{place['name']}, {run} {year}: impossible counts")
    return wrong


if __name__ == '__main__':
    source = sys.argv[1] if len(sys.argv) > 1 else 'passage.json'
    target = sys.argv[2] if len(sys.argv) > 2 else 'passage.json'
    with open(source) as f:
        old = json.load(f)['places']
    pge, pge_last = north_fork()
    odfw, odfw_last = falls()
    data = {
        'about': 'Adult fish counted each day of each season, null where no count was taken. Years are the year a season starts. Sources: PGE and ODFW, linked below. Built by https://github.com/MrAlias/tailout-counts.',
        'places': {
            'northFork': {'name': 'North Fork Dam, Clackamas', 'by': 'PGE', 'url': PGE_PAGE, 'through': pge_last, 'runs': merge(old['northFork']['runs'], seasons(pge, pge_last, SEASONS))},
            'falls': {'name': 'Willamette Falls', 'by': 'ODFW', 'url': ODFW_PAGE, 'through': odfw_last, 'runs': merge(old['falls']['runs'], seasons(odfw, odfw_last, FALLS_SEASONS))},
        },
    }
    wrong = check(old, data['places'], datetime.now(ZoneInfo('America/Los_Angeles')).date().isoformat())
    if wrong:
        raise SystemExit('Nothing was saved:\n' + '\n'.join(wrong))
    text = json.dumps(data, indent=1)
    text = re.sub(r'\[[^\[\]{}]*\]', lambda m: re.sub(r'\s+', '', m[0]), text)
    with open(target, 'w') as f:
        f.write(text + '\n')
    for p in data['places'].values():
        print(p['name'], 'through', p['through'])
        for run, r in p['runs'].items():
            print(' ', run, {y: (fish(v['counts']), v['hatchery']) for y, v in r['years'].items()})

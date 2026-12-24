"""Collect only the aggregate statistics published by Surrey Police Service."""
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import time

from source_io import fetch

URL = 'https://surreypolice.ca/extortions'
TARGET = Path(__file__).resolve().parents[1] / 'web/data/surrey.json'
FIELDS = {'reports':r'(?:reported )?extortions?', 'shots':r'(?:related )?shots? fired',
          'arsons':r'arsons?', 'victims':r'victims?'}


def text(s):
    return ' '.join(unescape(re.sub('<[^>]*>', ' ', s)).split())


def numbers(heading, html):
    year = int(heading[-4:])
    full = heading.lower().startswith('historical')
    before, _, items = html.partition('<ul>')
    if full:
        end = str(year)+'-12-31'
    else:
        m = re.search(r'as of ([A-Za-z]+\.? \d{1,2}, \d{4})', text(before), re.I)
        if not m or not m[1].endswith(str(year)):
            raise ValueError('Missing or mismatched police reporting date')
        month, rest = m[1].split(' ', 1)
        end = datetime.strptime(month[:3]+' '+rest, '%b %d, %Y').date().isoformat()
    row = dict(end=end, year=year, coverage='annual' if full else 'ytd',
               reports=None, shots=None, arsons=None, victims=None, repeat=None)
    for item in re.findall(r'<li\b[^>]*>(.*?)</li>', items.split('</ul>',1)[0], re.S|re.I):
        value = text(item).lower().replace('extortion-related ', '').replace('-', ' ')
        repeat = re.search(r'\(([\d,]+) repeat(?: victims?)?\)',value)
        if repeat:
            row['repeat'] = int(repeat[1].replace(',', ''))
            value = value[:repeat.start()].strip()
        for field, label in FIELDS.items():
            m = re.fullmatch(r'(?:([\d,]+) '+label+'|'+label+r': *([\d,]+))', value)
            if m:
                if row[field] is not None:
                    raise ValueError('Duplicate statistic')
                row[field] = int((m[1] or m[2]).replace(',', ''))
                break
        else:
            raise ValueError('Review the new statistics format')
    if row['reports'] is None or row['shots'] is None:
        raise ValueError('Incomplete police data')
    if row['repeat'] is not None and (row['victims'] is None or row['repeat'] > row['victims']):
        raise ValueError('Invalid repeat count')
    return row


def parse(html):
    blocks = re.split(r'<h4\b[^>]*>',html,flags=re.I)[1:]
    rows = []
    for block in blocks:
        title, _, detail = block.partition('</h4>')
        heading = text(title)
        if re.fullmatch(r'(?:Extortion Stats for Surrey|Historical Stats)\s*[-–]\s*20\d{2}', heading, re.I):
            rows.append(numbers(heading, detail))
    if not rows or len({r['year'] for r in rows}) != len(rows):
        raise ValueError('Missing or repeated year')
    return sorted(rows,key=lambda r:r['year'])


def merge(book, rows, stamp, digest):
    history = book['history']
    if history and max(r['end'] for r in rows) < max(r['end'] for r in history):
        raise ValueError('Reporting date moved backwards')
    for row in rows:
        old = next((r for r in reversed(history) if r['end']==row['end']), None)
        if old and all(old.get(k)==v for k,v in row.items()):
            continue
        if old and any(old[k] is not None and row[k] is None for k in [*FIELDS,'repeat']):
            raise ValueError('A previously supplied measure disappeared')
        history.append(dict(row, captured=stamp, sha256=digest))
    book.update(checked_at=stamp, source=URL, latest=max(r['end'] for r in history), count=len(history))
    return book


def collect():
    for i in range(3):
        try:
            raw = fetch(URL)
            break
        except OSError:
            if i == 2:
                raise
            time.sleep(4)
    rows = parse(raw.decode('utf-8-sig'))
    book = json.loads(TARGET.read_text()) if TARGET.exists() else {'history':[]}
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    merge(book, rows, stamp, sha256(raw).hexdigest())
    tmp = TARGET.with_suffix('.tmp')
    tmp.write_text(json.dumps(book,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(TARGET)
    print('Surrey Police Service',book['latest'],len(book['history']),'archived records')


if __name__ == '__main__':
    collect()

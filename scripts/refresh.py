"""Discover Halifax joint police reports and preserve each report's comparison baseline."""
from html import unescape
from urllib.parse import urljoin, urlsplit
import json
import re
import subprocess
from source_io import EDITION, fetch, publish

BASE = "https://www.halifax.ca"
INDEX = BASE + "/city-hall/agendas-meetings-reports?category=150"
INITIAL = [BASE + "/media/91695", BASE + "/media/93532",
           BASE + "/sites/default/files/documents/city-hall/boards-committees-commissions/261202bopc1031.pdf"]
AGENCIES = ["Combined", "HRP", "RCMP"]
DISTRICTS = {"HRP": ["Central Division", "East Division", "West Division"],
             "RCMP": ["Lower Sackville", "Cole Harbour", "Tantallon", "Musquodoboit Harbour", "Sheet Harbour", "North Central"]}
GROUPS = {
    "Service": ["Public-generated calls", "Officer proactive calls", "Online reports"],
    "Persons": ["Homicide", "Attempted homicide", "Robbery", "Assaults", "Sexual violations"],
    "Property": ["Break and enter", "Break and enter (residence)", "Break and enter (business)",
                 "Theft of motor vehicle", "Theft > $5,000", "Theft < $5,000", "Theft from motor vehicle",
                 "Shoplifting", "Possession/trafficking stolen goods", "Fraud"],
    "Other offences": ["Arson", "Bail violations", "Drug offences", "Offensive weapons"],
    "Traffic": ["Motor vehicle accidents", "MVA injuries", "MVA fatalities", "Tickets issued", "Impaired driving"]
}


def clean(text):
    return " ".join(text.replace("–", "-").split())


def links(html):
    for href, body in re.findall(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S):
        url = urljoin(BASE, unescape(href))
        if urlsplit(url).netloc in ("www.halifax.ca", "cdn.halifax.ca") and url.startswith("https://"):
            yield url, clean(unescape(re.sub("<[^>]+>", "", body)))


def discover(read):
    # The most recent 15 meetings span many monthly checks. Keep older reports from the last edition.
    meetings = {url for url, label in links(read(INDEX)) if label == "Agenda" and "police-commissioners" in url}
    if not meetings:
        raise ValueError("Halifax police agenda index changed")
    for meeting in sorted(meetings):
        for url, label in links(read(meeting)):
            if re.search(r"crime (?:and|&) traffic statistics", label, re.I) and "presentation" not in label.lower():
                yield url


def normal(label):
    return clean(label).lower().replace(",", "").replace(" (all types)", "").replace(" (mva)", "").removeprefix("motor vehicle act ").removeprefix("officer ")


def pairs(block, expected):
    # A few labels wrap across the numeric row in the first report.
    block = re.sub(r'Motor Vehicle Accidents\s+(?=\d)', 'Motor Vehicle Accidents ', block)
    block = re.sub(r'Motor Vehicle Act Tickets\s+(?=\d)', 'Tickets issued ', block)
    rows = []
    for line in block.splitlines():
        match = re.fullmatch(r'\s*(.+?)\s+([\d,]+)\s+([\d,]+)\s+(-?[\d,]+)\s+(?:-|-?\d+%?)\s*', line)
        if not match:
            continue
        name = expected[len(rows)]
        if normal(match[1]) != normal(name):
            raise ValueError(f"Expected {name}, found {match[1]}")
        current, previous, change = (int(n.replace(",", "")) for n in match.groups()[1:])
        if current - previous != change:
            raise ValueError(f"Invalid change for {name}")
        rows.append([previous, current])
        if len(rows) == len(expected):
            return rows
    raise ValueError(f"Missing rows for {expected}")


def district_rates(block):
    # Keep this table independent of the detailed breakdown. Some printed
    # numerators differ, including Sheet Harbour and North Central in 2026.
    text = clean(block.split("Figure 3")[0])
    date = re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) .{0,110}?(20\d\d)\b", text)
    if not date or "Rate per 1,000" not in text:
        raise ValueError("Check population reference date and rate units")
    rows = {"HRP": {}, "RCMP": {}}
    pattern = r"\b(HRP|HRD) (Central|East|West|Sackville|Cole Harbour|Tantallon|Musquodoboit(?: Harbour)?|North Central|Sheet Harbour) ([0-9,]+) ([0-9,]+) (\d+(?:\.\d+)?)"
    for prefix, name, population, total, rate in re.findall(pattern,text):
        agency = "HRP" if prefix == "HRP" else "RCMP"
        if agency == "HRP":
            name += " Division"
        elif name == "Sackville":
            name = "Lower Sackville"
        elif name == "Musquodoboit":
            name += " Harbour"
        pop = int(population.replace(",", ""))
        count = int(total.replace(",", ""))
        tolerance = 0.5 * 10 ** -len(rate.partition(".")[2])
        if name in rows[agency] or pop <= 0 or abs(1000 * count / pop - float(rate)) > tolerance + 1e-8:
            raise ValueError(f"Check district population and rate for {name}")
        rows[agency][name] = dict(population=pop, count=count, rate=rate)
    if any(set(rows[a]) != set(names) for a, names in DISTRICTS.items()):
        raise ValueError("Incomplete district population table")
    return dict(reference=date[1] + " " + date[2], rows=rows)


def extract(text, source):
    text = text.replace("–", "-")
    # Later PDFs append entire older reports. Only parse the first set of tables.
    start = re.search(r"^(Figure|Table) 1 - HRP and RCMP HRD Calls for Service", text, re.M)
    if not start:
        raise ValueError(f"Missing joint service table in {source}")
    tables = {}
    pages = {}
    for match in re.finditer(rf"^ *{start[1]} (\d+)(?: \d+)? - (.+)$", text[start.start():], re.M):
        pos = start.start() + match.start()
        number = int(match[1])
        if number in tables:
            break
        tables[number] = text[pos:].split("\f")[0]
        pages[number] = text[:pos].count("\f") + 1
    header = clean(tables[1].split("Public-Generated Calls")[0])
    years = [int(y) for y in re.findall(r"20\d\d", header)]
    half = 1 if "January - June" in header else 2 if "July - December" in header else None
    if not half or len(years) != 2 or years[0] != years[1] + 1:
        raise ValueError(f"Unrecognized comparison dates in {header}")
    values = {a: {} for a in AGENCIES}
    service = pairs(tables[1], [label for name in GROUPS["Service"] for label in [name, "HRP", "RCMP"]])
    traffic = 17 if start[1] == "Figure" else 16
    for i, agency in enumerate(AGENCIES):
        values[agency].update(zip(GROUPS["Service"], service[i::3]))
        for first, group in [(2, "Persons"), (5, "Property"), (8, "Other offences"), (traffic, "Traffic")]:
            block = tables[first + i]
            if ["Halifax Regional Municipality", "HRP", "RCMP"][i] not in block.splitlines()[0]:
                raise ValueError(f"Unexpected agency for {group}")
            names = GROUPS[group]
            values[agency].update(zip(names, pairs(block, names)))
    districts = {}
    for i, (agency, places) in enumerate(DISTRICTS.items()):
        block = tables[traffic - 2 + i]
        districts[agency] = {}
        for place in places:
            label = "Musquodoboit(?: Harbour)?" if place == "Musquodoboit Harbour" else place
            match = re.search(r"^\s*" + label + r"\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+\d+%", block, re.M)
            if not match:
                raise ValueError(f"Missing district {place}")
            row = [int(n.replace(",", "")) for n in match.groups()]
            if sum(row[:3]) != row[3]:
                raise ValueError(f"Check district row {place}")
            districts[agency][place] = row
    sections = dict(service=pages[1], crime=pages[2], districts=pages[traffic-2], traffic=pages[traffic])
    detail_pages = {a: {group:pages[n + (0 if n == 1 else i)] for group,n in
                        zip(GROUPS,[1,2,5,8,traffic])} for i,a in enumerate(AGENCIES)}
    report = dict(id=f"{years[0]}-H{half}", source=source, values=values, districts=districts,
                  pages=sections, detail_pages=detail_pages)
    if start[1] == "Table":
        report["rates"] = district_rates(tables[13])
        sections["rates"] = pages[13]
    return report


def collect(urls, read):
    reports = {}
    for url in dict.fromkeys(urls):
        report = extract(read(url), url)
        key = report["id"]
        if key in reports and dict(report, source="") != dict(reports[key], source=""):
            raise ValueError(f"Conflicting board editions for {key}")
        reports.setdefault(key, report)
    ordered = [reports[k] for k in sorted(reports, reverse=True)]
    latest = ordered[0]
    return dict(reports=ordered, groups=GROUPS, start=f"{int(ordered[-1]['id'][:4])-1}-01",
                end=latest["id"][:4] + ("-06" if latest["id"].endswith("1") else "-12"),
                districts=latest["districts"], source=latest["source"],
                calls={a: {n: row[n] for n in GROUPS["Service"]} for a, row in latest["values"].items()})


def pdf_text(url):
    return subprocess.run(["pdftotext", "-layout", "-", "-"], input=fetch(url),
                          capture_output=True, check=True).stdout.decode()


if __name__ == "__main__":
    previous = json.loads(EDITION.read_text()).get("reports", [])
    urls = INITIAL + [r["source"] for r in previous] + list(discover(lambda url: fetch(url).decode()))
    edition = collect(urls, pdf_text)
    if {r["id"] for r in previous} - {r["id"] for r in edition["reports"]}:
        raise ValueError("Lost a previously published period")
    publish(edition)

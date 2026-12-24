"""Source-linked examples tied to one dated report, readable without scripts."""
from html import escape as h
from urllib.parse import urlencode

BASE = "https://coolcode.ca/dispatchledger/"
TITLES = {
    "traffic-tickets": "Which police agency accounted for most of the extra traffic tickets?",
    "public-calls": "How often does the public call Halifax police?",
    "district-rates": "Why do two tables give different totals for Sheet Harbour?",
}


def link(report, anchor, **filters):
    return "../../?" + h(urlencode(dict(report=report["id"], **filters))) + "#" + anchor


def table(head, rows):
    titles = "".join(f'<th scope="col">{h(x)}</th>' for x in head)
    body = ""
    for name, *values in rows:
        cells = "".join(f'<td data-label="{h(k)}">{h(v)}</td>' for k,v in zip(head[1:],values,strict=True))
        body += f'<tr><th scope="row">{h(name)}</th>{cells}</tr>'
    return f'<div class="scroll"><table><thead><tr>{titles}</tr></thead><tbody>{body}</tbody></table></div>'


def render(title, description, body, path, prefix, tool):
    return f'''<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Dispatch Ledger</title><meta name="description" content="{h(description)}">
<link rel="canonical" href="{BASE}{path}"><link rel="stylesheet" href="{prefix}style.css?v=4">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body class="story" data-tool="dispatchledger"><main>
<nav><a href="{prefix}">← Dispatch Ledger</a><a href="https://coolcode.ca/">CoolCode.ca</a></nav>
<header><h1>{h(title)}</h1><p>{h(description)}</p></header>{body}
<footer><a href="{prefix}">Compare all measures</a><a href="{h(tool["source"])}">Code and sources</a></footer>
</main></body></html>'''


def write_guides(stage, tool, data):
    reports = {r["id"]:r for r in data["reports"]}
    r, old = reports["2026-H1"], reports["2025-H1"]
    values = r["values"]
    source = h(r["source"])
    def pdf(page, label):
        return f'<a href="{source}#page={page}">{label} (PDF)</a>'
    def counts(name):
        rows = []
        for key, label in [("HRP","Halifax Regional Police"),("RCMP","Halifax RCMP"),("Combined","Both agencies")]:
            a,b = values[key][name]
            rows.append([label,f"{a:,}",f"{b:,}",f"{b-a:+,}"])
        return table(["Agency","Jan–Jun 2025","Jan–Jun 2026","Change"],rows)
    tickets = "Tickets issued"
    calls = "Public-generated calls"
    before, after = values["Combined"][tickets]
    a,b = values["RCMP"][tickets]
    c,d = values["Combined"]["Motor vehicle accidents"]
    x,y = values["Combined"][calls]
    original = old["values"]["Combined"][calls][1]
    populations = r["rates"]["rows"]
    rows = []
    for agency,places in populations.items():
        for name,v in places.items():
            total = r["districts"][agency][name][3]
            rows.append([name,f'{v["population"]:,}',f'{v["count"]:,}',v["rate"],f'{total:,}'])
    conflicts = sum(row[2]!=row[4] for row in rows)
    sheet = next(row for row in rows if row[0]=="Sheet Harbour")
    stories = {
      "traffic-tickets": (
        f'Halifax RCMP accounted for {b-a:,} of the {after-before:,} additional tickets, or {(b-a)/(after-before):.1%} of the increase.',
        f'<p>Across both agencies, Motor Vehicle Act tickets rose from {before:,} to {after:,} between the first six months of 2025 and the same months of 2026. That works out to about {before/181:.0f} and {after/181:.0f} tickets a day.</p>'
        + counts(tickets)
        + f'<h2>Did collisions rise as quickly?</h2><p>No. Recorded collisions went from {c:,} to {d:,}, a rise of {(d-c)/c:.1%}. Tickets rose {(after-before)/before:.1%}. The report does not link individual tickets to crashes or tell us how far people drove. Enforcement activity can change too.</p>'
        + f'<p>{pdf(r["pages"]["traffic"],"Check the combined and agency traffic tables")}</p>',
        link(r,"detail",measure=tickets,group="Traffic"),"Compare tickets and collisions"),
      "public-calls": (
        f'In the first 181 days of 2026, police recorded {y:,} calls from the public. That averages {y/181:.0f} a day, or {y/(181*24):.1f} an hour.',
        '<p>People, businesses and other agencies can all generate a call. The board lists online submissions and police-initiated activity separately. Multiple calls can concern the same incident. The report gives no hourly breakdown, response times or count of distinct callers.</p>'
        + counts(calls)
        + f'<h2>Why are there two figures for 2025?</h2><p>The first report listed {original:,} public calls in January through June 2025. The next comparison used {x:,} for those same months, a difference of {x-original:,}. Using the two numbers that Halifax published together gives an increase of {y-x:,} calls ({(y-x)/x:.1%}).</p>'
        + f'<p>The board describes a change in its data extract and how it counts offences. It does not trace each revised call to a specific cause. Read the <a href="{h(old["source"])}#page={old["pages"]["service"]}">original calls table (PDF)</a>, the {pdf(2,"method note")} and the {pdf(r["pages"]["service"],"later comparison")}.</p>',
        link(r,"detail",measure=calls,group="Service"),"Explore public calls"),
      "district-rates": (
        f'The January–June 2026 population table lists {sheet[2]} selected offences in Sheet Harbour. The detailed breakdown lists {sheet[4]}. The report leaves the exact cause unresolved.',
        f'<p>The two tables disagree in {conflicts} divisions. Look at North Central as well. Its two counts run the other way. The board says extracts can differ in date, location information and later classifications. We keep both figures exactly where the board printed them.</p>'
        + table(["Division","Estimated residents","Rate table count","Per 1,000","Detailed total"],rows)
        + f'<h2>Which number goes into the rate?</h2><p>Use the count from the population table. Divide {sheet[2]} by {sheet[1]} estimated residents and multiply by 1,000. That gives {sheet[3]} selected offences per 1,000 residents over six months. Halifax uses its {h(r["rates"]["reference"])} population estimates.</p>'
        + '<p>Visitors and repeat incidents can contribute to the count. A rate cannot tell you the probability that an individual resident experienced an offence.</p>'
        + f'<p>{pdf(r["pages"]["rates"],"Read the rate table")} · {pdf(r["pages"]["districts"],"Check the detailed totals and footnote")}</p>',
        link(r,"places",basis="rate"),"Switch between counts and rates")
    }
    folder = stage / "results"
    folder.mkdir()
    cards, listings = [], []
    for slug,(answer,body,href,action) in stories.items():
        title = TITLES[slug]
        label = {"traffic-tickets":"Traffic tickets", "public-calls":"Public calls","district-rates":"District rates"}[slug]
        brief = {"traffic-tickets":f'{after-before:,} more tickets. Which agency drove the rise?',
                 "public-calls":f'{y/181:.0f} calls a day. What counts as a call?',
                 "district-rates":f'{sheet[2]} or {sheet[4]} offences in Sheet Harbour?'}[slug]
        cards.append(f'<a href="./results/{slug}/"><strong>{label}</strong><small>{h(brief)}</small></a>')
        listings.append(f'<h2><a href="./{slug}/">{h(title)}</a></h2><p>{h(answer)}</p>')
        directory = folder / slug
        directory.mkdir()
        path = f'results/{slug}/'
        content = f'<p class="small">Halifax · January–June 2026</p>{body}<p><a class="action" href="{href}">{action}</a></p><p><a href="../">More questions about the reports</a></p>'
        (directory / "index.html").write_text(render(title,answer,content,path,"../../",tool))
    (folder / "index.html").write_text(render("Halifax police reports explained","Three questions from the January–June 2026 board report. Follow each calculation back to the tables.","".join(listings),"results/","../",tool))
    paths = ["","results/","surrey/"] + [f"results/{s}/" for s in stories]
    (stage/"sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
        ''.join(f'<url><loc>{BASE}{path}</loc></url>' for path in paths) + '</urlset>\n')
    return ''.join(cards)

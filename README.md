# Dispatch Ledger

Compare Halifax police calls, recorded offences and traffic. [Open the tool](https://coolcode.ca/dispatchledger/).

<!-- coolcode:guide -->
Open Same period in two reports to see where Halifax changed a count. Select either figure to check its PDF page. Try traffic tickets in January–June 2026. The RCMP accounted for 2,433 of the 3,971 extra tickets. In the district chart, switch to rates per 1,000 residents and see why two tables disagree about Sheet Harbour.
<!-- /coolcode:guide -->

## Sources and interpretation

The first three joint reports cover [January–June 2025](https://www.halifax.ca/media/91695), [July–December 2025](https://www.halifax.ca/media/93532) and [January–June 2026](https://www.halifax.ca/sites/default/files/documents/city-hall/boards-committees-commissions/261202bopc1031.pdf). Each includes the prior year's matching half. The first report uses Figures 1–10 and 15–19. The next two use Tables 1–10 and 14–18.

Halifax describes its revised crime counting method on pages 2–3 of the 2026 report. The new extract includes all applicable violations on a file. The tool preserves the comparison printed in each report, including any differences between the combined counts and the two agency lines. For example, the original first-half 2025 public call count was 89,905. The 2026 report compares 99,125 against 90,992 for the prior period. The [same-period comparison](https://coolcode.ca/dispatchledger/?repeat=2025-H1&repeatAgency=Combined&repeatGroup=Service#revisions) shows the difference of +1,087 between editions. It pairs the same agency, measure and half-year, skips missing and unchanged pairs, and shows the selected measure first. Other rows follow in order of absolute difference. The annual chart still uses the two printed counts from a single report.

District rows count recorded offences for the report period. The board extracts these separately and some records lack a division. Call priority, response time and dispatch counts by district are unavailable here.

[Three worked examples](https://coolcode.ca/dispatchledger/results/) link to the exact PDF tables and remain readable without JavaScript. The interactive [change chart](https://coolcode.ca/dispatchledger/?report=2026-H1&group=Traffic&unit=percent&measure=Tickets+issued#changes) orders rows by the size of the change in either direction. A zero starting count leaves percentage change undefined. Daily averages divide each count by the number of calendar days in that half, including February 29 when applicable. They say nothing about how calls were distributed within a day. The agency split is shown only when the printed agency rows reconcile. Opposite movements are flagged separately.

The two most recent reports include a population table. Its numerator is stored separately from the district breakdown and rates retain the precision printed by Halifax. In January–June 2026, Central, North Central and Sheet Harbour have different totals in the two tables. The chart shows those differences explicitly. The first edition lacks district population figures. No denominators are borrowed across reports. These six-month counts and rates cannot measure individual risk.

## Data and maintenance

Each monthly run scans the latest page of [board agendas](https://www.halifax.ca/city-hall/agendas-meetings-reports?category=150) for joint crime and traffic statistics reports. It also rechecks earlier PDFs retained in the edition. Compatible new reports are included automatically. A changed agenda title or a long gap between successful checks may require adding a report URL to INITIAL. Unrecognized table layouts, missing periods, changed agency order, incorrect printed differences or inconsistent district row sums stop publication for review. Embedded older reports are excluded. The retrieval date is separate from the months covered. The offline build uses the last validated snapshot in `web/data/edition.json`. The page stores no selections outside the URL.

For an additional question page, add the example and slug in `scripts/guides.py`, register its path in `tool.json`, and test the source figures. The build writes the results index, pages and sitemap. New compatible reports appear in the interactive view independently of the dated examples.

Run `python3 scripts/refresh.py` to rebuild the data from source. Install Poppler for pdftotext first.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests` and `python3 scripts/build.py`. Serve the generated `dist/` directory to preview. The Pages workflow tests desktop and mobile browser views before deployment.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/dispatchledger/actions) with the [published freshness data](https://coolcode.ca/dispatchledger/data/edition.json).
<!-- /schedule-reliability -->

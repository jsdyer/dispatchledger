# Dispatch Ledger

Compare Halifax police calls, recorded offences and traffic. [Open the tool](https://coolcode.ca/dispatchledger/).

<!-- coolcode:guide -->
Choose a six-month Halifax police board report, an agency and one of 27 measures. Each pair of bars compares the same months a year apart using that report’s own figures. The January–June 2026 edition recalculates its 2025 comparison, so the original and later counts remain visible. Explore recorded crime across nine patrol divisions, open the source tables or download all comparisons as CSV.
<!-- /coolcode:guide -->

## Sources and interpretation

The first three joint reports cover [January–June 2025](https://www.halifax.ca/media/91695), [July–December 2025](https://www.halifax.ca/media/93532) and [January–June 2026](https://www.halifax.ca/sites/default/files/documents/city-hall/boards-committees-commissions/261202bopc1031.pdf). Each includes the prior year's matching half. The first report uses Figures 1–10 and 15–19. The next two use Tables 1–10 and 14–18.

Halifax describes its revised crime counting method on pages 2–3 of the 2026 report. The new extract includes all applicable violations on a file. The tool preserves the comparison printed in each report, including any differences between the combined counts and the two agency lines. For example, the original first-half 2025 public call count was 89,905. The 2026 report compares 99,125 against 90,992 for the prior period. Changes are calculated within each report from its printed counts.

District rows count recorded offences for the report period. The board extracts these separately and some records lack a division. Call priority, response time and dispatch counts by district are unavailable here.

## Data and maintenance

Each monthly run scans the latest page of [board agendas](https://www.halifax.ca/city-hall/agendas-meetings-reports?category=150) for joint crime and traffic statistics reports. It also rechecks earlier PDFs retained in the edition. Compatible new reports are included automatically. A changed agenda title or a long gap between successful checks may require adding a report URL to INITIAL. Unrecognized table layouts, missing periods, changed agency order, incorrect printed differences or inconsistent district row sums stop publication for review. Embedded older reports are excluded. The retrieval date is separate from the months covered. The offline build uses the last validated snapshot in `web/data/edition.json`. The page stores no selections outside the URL.

Run `python3 scripts/refresh.py` to rebuild the data from source. Install Poppler for pdftotext first.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests` and `python3 scripts/build.py`. Serve the generated `dist/` directory to preview. The Pages workflow tests desktop and mobile browser views before deployment.

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

This is an interim mitigation, not a scheduling guarantee: GitHub does not document active-workflow renewal as a permanent exemption, and scheduled runs can be delayed or dropped. A scheduler on our own Linux server is the planned independent trigger. The guard does not collect data, create dummy commits, or change source/check timestamps; successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->

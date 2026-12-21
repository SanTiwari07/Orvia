# Evidence and methods

Research cutoff and access date are 21 December 2026. Start with the [searchable register](Source_Register.html) or its [CSV edition](Source_Register.csv). The [local analysis index](Analysis_Register.csv) has relative paths for A01 through A08. The headline count of 184 refers only to unique external source URLs. Original X links accompanying a public copy are excluded from that count.

## Retrieval and scope

The research began with the event page, binding rules, resources, updates, dates and public discussion. Sponsor documentation and the event roster supplied names and products. Searches then covered professional articles, older public exchanges, previous competitions, user workflows, government data, scholarly research, community reports and implementation examples. Candidate designs were compared against alternatives before the final choice.

The [topic log](search_topics.json) preserves grouped search prompts. It is a working record, not a bibliometric census. Direct opens, link navigation, follow-ups and the public data API queries below do not each have their own search entry. Results can change. The selected evidence is limited to public professional and product material. No private message archive, conversation history, Discord login or personal file was consulted. No person or organization was contacted.

- **H** covers official contest material and public discussions. Public replies can be useful, but are subordinate to the specific rules. The formal judging start conflicts with the schedule widget by one hour.
- **O** covers partner and sponsor material. **J** covers public work connected to a named judge. The event page establishes the roster and titles. Published work shows interests, never the marks a person will award.
- **W** covers awards, rules and project pages from other contests. No completed prior edition of this specific event was verified. A video link establishes a demonstration was presented or offered. No scoring transcript is implied.
- **C** covers products, project pages, implementations and adjacent workflows. A vendor claim or listing is not an independent test. The 49 comparison rows are alternatives across eight ideas. The 52 C sources include multiple pieces of evidence about some of the same products. Some comparisons also use U sources.
- **U** covers workflows, research, alternatives and user reports. A post can suggest an edge case, never a prevalence estimate. The two issue threads at U33 and U34 involve another software stack.
- **T** covers technical behavior and prices. **L** covers terms, licenses and privacy. Re-read them in the actual deployment context. This is research, not a legal or contractual determination.
- **A** means our own analysis. The code can be checked and changed. Synthetic outcomes and assumptions do not establish demand.

The companion [judge briefing](../strategy/Judge_Brief.html) distinguishes four professional accounts with traceable Twitter or X posts. J26 is an embedded tweet from a contemporaneous article. J27, J29, J30, J32, J33, J34, J36 and J37 are public third-party copies. Direct viewing on X was unavailable. Each copy has its own source link plus the corresponding original URL in the register. For untitled posts, text in brackets is a supplied description. One post’s last-edit date is used. Matching professional affiliation, cross-links and separate project material increase attribution confidence, but these are not authenticated archives. J32 is encouragement, not technical advice. Six separately dated LinkedIn posts are J04, J13, J14, J18, J19 and J24. Sign-in requirements and availability may change. No claim of exhaustive coverage is made for any person.

## A01 | Transit operations

The [monthly snapshot](nyct_monthly.csv) uses MTA data on NY Open Data from [the call table](https://data.ny.gov/resource/6r5t-chrj.json) and [the complaint table](https://data.ny.gov/resource/re4e-8rv8.json). [U07](https://data.ny.gov/Transportation/MTA-NYCT-Paratransit-Call-Center-Performance-2016-/6r5t-chrj) and U08 in the register identify the data owners and fields. Inspect [the script](../source/analyze_calls.py) for the exact queries. The refresh command checks for revisions without overwriting the research snapshot.

1. Take January through November 2026, the eleven complete months in scope. Match exactly one record per month for Reservations and Transit Control separately. Use calls received, calls picked up and the supplied average speed of answer in seconds.
2. Divide the sum of calls picked up by the sum of calls received, without averaging percentages. Reservations total 6,983,275 out of 7,313,437. Transit Control totals 4,392,068 out of 4,874,780. The differences are 330,162 and 482,712 calls respectively. No explanation for those differences can be inferred from this calculation alone.
3. Separately select complaint ticket dates from 2026-01-01 inclusive to 2026-12-01 exclusive. Sum the complaints field for the two exact category labels in the script. Exclude other categories and 43 records lacking a category, representing 141 complaints at extraction. The result for Travel Planning (Res) is 1,776 and for Travel Services (Same Day) is 1,856.
4. Do not join complaint counts to calls. Neither table establishes a unique rider, a cancellation count or a wrong-leg error rate. Review [the state data terms](Source_Register.html#L05) before redistribution. This folder includes monthly aggregate calculations only.

## A02 | Selection model

[Inputs and results](scores.csv), [all 64 explanations](score_reasons.csv), [full concept guide](../strategy/Field_Guide.html) and [adjustable model](../strategy/Decision_Lab.html).

The planning model uses the supplied weights in order of official fit, significance and evidence, novelty, demo, feasibility, implementation depth, adoption and trust. The sequence is 20, 15, 15, 15, 15, 10, 5 and 5. For each project, sum each 1-10 mark times its weight and divide by 10. These are subjective forecasts assuming the proposed minimum scope works. A 5 is plausible with a material unresolved weakness, 7 is credible within limits, 9 is unusually strong for this demo and 10 is reserved for exceptional clarity. Marks for adjacent factors may correlate. They are neither independent observations nor probabilities.

A second illustrative model uses 20% each for technology, design, impact, innovation and presentation. It starts with its own explicitly hypothetical marks. For equal totals its display sorts by the listed criteria in sequence. In the real event the sponsor and judges control the outcome. An apparent fit with a public interest adds no special points.

## A03 | Sensitivity

[The 56 rows](weight_shifts.csv) transfer five percentage points from each of the eight weights to each different weight. No weight becomes negative. All rows sum to 100. The baseline marks remain fixed. A leads by 2.5 to 5.0 points in those cases. B beats C in 38, ties in 9 and trails in 9. The separate poor-validation scenario changes A to 8, 6, 7, 9, 8, 9, 5, 8. This yields 76.5, below both B and C. This is a stress case, not new survey evidence.

## A04 | Post-extraction reference model

[Code](../source/bench.py) runs on Python 3.12 using the standard library. [Case results](offline_cases.csv) and [summary](offline_summary.json) are supplied. Any mismatch stops the run.

- A uses one synthetic route with 8 existing and 4 protected units. A 13 by 13 grid covers both observed counts from 0 through 12. The total is their sum. All 169 pairs are already labelled. Eight combinations have 0-7 for this route and exactly four protected. One is exactly as planned, one is empty, and 159 go to review. The grid is not a probability distribution.
- Fourteen directed invalid or missing-input checks and sixteen event/transaction checks test disarming a revision, late results, rollback, a repeated key, a conflicting new count and a changed manifest. This simplified model receives structured fields. It has no speech system or live review inbox.
- B enumerates four targets times two choices for each of permission, confirmation, valid version and repeat. Only the resulting four-row states are asserted. It does not call a transport system, model a real clock or verify external side effects.
- C checks the number of solutions for zero facts, either fact and both facts together, including reversing the fact order. No room or audio service is implied.
- Some expectations encode the same business rules as the implementation. These are regression and consistency checks with deliberately simple fixtures. They do not establish independent real-world correctness.

## A05 | Dollar model

Using the sources T07, T08, T12, T17 and T20, the base scenario is 240 billed minutes times $0.0785, plus $2.30 number rent, plus $14.50 compute and storage, plus $0.42 text-model use. The model assumes 120 calls, each consuming 8,000 cumulative input and 1,000 output tokens at $0.25 and $1.50 per million tokens. The calculator rounds calls up when total minutes are odd. Per two-minute conversation the variable amount is $0.1605 before extras. The two-month US illustration totals $36.06. The default includes no promo.

If an available $25 balance pays the whole $21.14 Twilio subtotal, the remaining amount is $14.92. If it pays the $18.84 metered minutes only, the remaining amount is $17.22. No credit is cash. Some plan types, regions, regulatory checks, currency conversion, billing rounding, call forwarding, carrier costs, taxes, recording, optional add-ons, support or a longer uptime window may increase actual costs. Labor and the caller’s carrier charges are excluded. Pricing and buyer willingness in the dossiers are experiments, not offers from real organizations.

## A06 | Team capacity and time

[The work plan](../team/Work_Plan.csv) uses 8 hours per person in each of four blocks. There are 54 planned person-hours plus 10 hours of contingency across both people. The last block has extra calendar days, without increasing its 16-hour capacity. The Jan 23, 20:00 IST internal cutoff precedes the formal Jan 26, 06:30 IST cutoff by 58 hours 30 minutes. The account application and upkeep after submission are separate obligations. Recheck time zones and rules before acting.

## A07 | Concentration of feedback by donor

[RescueLens, U02](https://ojs.aaai.org/index.php/AAAI/article/download/41444/45405#page=8), PDF page 8, Figure 7, is the basis for this independent chart reading. The study reports a retrospective process for monitoring volunteer feedback. [The saved measurements](rescue_fig7.csv) contain only numeric lengths and ranks. [The analysis](../source/analyze_rescue.py) uses the PDF’s native vector rectangles. It checks for four chart panels and five bars per panel. The vertical span is 0-20% in each panel. Divide each bar’s height by the axis height, multiply by 20 percentage points and sum within a panel. Round for presentation.

| Feedback category | Approximate share of category comments attributed to the five highest-volume donors |
|---|---:|
| Update contact | 28.0% |
| Inadequate food | 38.3% |
| Earlier pickup | 34.0% |
| Donor problem | 31.2% |

The caption ranks donors by category, so do not assume identical donors across panels or sum the percentages across categories. These are approximate shares of classified comments. They are not the proportion of trips, the probability that anyone took another lot or a proven avoidable cost. The paper’s discussion uses several aggregate descriptions of concentration. The report uses this narrower figure-specific reading and recommends testing where repeat reports exist.

## A08 | Separate contention check

[Code](../source/race_check.py) creates two sessions, each with a separate SQLite connection to the same local file. A thread barrier releases both just before the confirm operation. Half of 100 trials use the same proposal twice. Half use different confirmed observations of the same run. The test requires one report, one corresponding event, a consistent winner, an unchanged 8 and 4 manifest and a successful integrity check. [Results](concurrent_writes.csv) include the disposition of each writer. Timing can affect which writer wins.

This exercises local serialization and uniqueness. It is not a performance benchmark, a WebSocket race, an authorization test, an external queue guarantee or a proof under all schedules. A conflicting subsequent observation must reach a human in the proposed product. The script returns a conflict flag only. No real dispatcher was contacted.


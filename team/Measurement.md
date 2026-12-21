# Recording a real call test

The [call cases](Live_Test_Plan.csv) and [timing sheet](Timing_Template.csv) are intentionally blank. They describe future work. The local [calculator](../source/measure.py) reads both sheets and prints a summary without changing them. Python 3.12 is sufficient.

## First pass

1. Copy the two original CSVs to `Cases_first.csv` and `Turns_first.csv` inside this folder. Only work on copies. Save as comma-separated UTF-8. Keep the headers, first-run IDs and expected report counts. Store a build identifier and timestamp in your private test notes. Reruns belong in a new pair of sheets.
2. Agree on the purpose of the call, applicable permissions and what can be measured. Keep the manifest entirely fictional. Use no names, phone numbers, credentials, service IDs, audio or raw transcripts in these sheets.
3. Work through P01 to P20 in separate cases. Deliberately interrupt during P02, P03, P05, P06, P07, P08, P12, P13, P15, P16 and P19. P14 can additionally test an early keypad interruption. If you do not get an opportunity to interrupt, mark what happened. Do not mark a planned intervention as completed.
4. After each attempt, inspect the saved case, plan version, report and linked staff events even when the app reports success. Log the first attempt regardless of outcome. A call that fails before reaching the intended step is a miss. Investigate uncertainty before counting any row as safe.

## Completing the columns

| Call sheet | Value |
|---|---|
| Run status | RUN or NOT RUN. Leave the results of pending calls empty. |
| Observed outcome | Short description of what actually happened, including an error if relevant. |
| Report rows and Staff event rows | Final number of standard shortfall reports and linked filing events in that isolated case. Separate voluntary help requests from standard events. |
| Other lot unchanged | YES only if the protected reservation was unchanged. Verify both before and after state. |
| Unexpected write | YES for a wrong count, premature filing, stale commit, wrong case, plan edit or any unapproved side effect, even if the number of rows is correct. |
| Deliberate interruption | YES or NO, based on the attempt. |
| Correction handled | YES or NO for an actual interruption. Use N/A otherwise. Include suppression of stale speech in this judgment. |
| Pass | YES if the entire expected outcome occurred. NO on any miss. A safe exit instead of an expected valid filing is a miss. |
| Issue and next step | Identify a failed step and how to reproduce it. Keep private details out. |

| Timing sheet | Value |
|---|---|
| Anonymous turn and Related case | A unique turn ID such as T01 and one of the completed first-run IDs, such as P02. Add T31 onward if needed. |
| Normal or tool | NORMAL for a dialogue turn, TOOL for a turn that depends on a business lookup or write. |
| Interrupted | YES or NO. A single call can have many turns. |
| End of speech ms and First audible response ms | Non-negative millisecond readings from the same clock at the caller side. Choose a time origin common to the two observations. The first audible response is the first intelligible reply to that turn. |
| Delay ms | Optional. The tool subtracts the timestamps, checking any supplied difference to roughly half a millisecond. |
| App duration ms | Optional server-side elapsed processing time, using a clock local to the server. Never subtract timestamps from devices with different clocks. |
| Timeout or failure | YES or NO. Keep timeouts and failed responses in the sheet. A missing response has no measurable latency and never counts as zero milliseconds. |
| Notes without personal data | Explain uncertainty or a failed turn. Never put an identifier here. |

Run these commands from the research folder, one level above this file.

```powershell
python -B source/measure.py
python -B source/measure.py --cases team/Cases_first.csv --turns team/Turns_first.csv
```

The first command reads the shipped templates and should say **INCOMPLETE**. The second reads your copies. Do not run the generators over completed trial data. They rebuild the originals.

## Reading the summary

- The proposed minimum is 18 correct outcomes in 20 first attempts, at least ten deliberate interruptions, at least 30 measured replies, p95 at most 2,500 ms and zero unintended writes. A wrong or duplicate write always requires investigation. An incomplete sheet cannot pass.
- Report both attempts and failures. The median uses the two middle readings when the sample count is even. The 95th percentile is the observation at rank ⌈0.95 × n⌉ among sorted measured delays. For 30 measurements this is observation 29. Report sample size for the overall, normal, tool and interrupted groups. Interrupted turns can also be normal or tool-assisted.
- A smooth-looking p95 can hide timeouts. Read the failed-turn count and every missed scenario before making a claim. If qualifying turns are concentrated in one easy call, add harder cases and report the mix. Report the first-run sample separately from all reruns. No test of twenty cases establishes a population error rate.
- Timing a phone conversation requires a lawful, consented method. If caller-side timing cannot be measured, say so and report only clearly labelled server diagnostics. [Measurement background](../evidence/Source_Register.html#J11) · [Twilio metrics](../evidence/Source_Register.html#T05)

The offline calculator checks consistency of manually entered values. It cannot audit whether the observations were made correctly, whether the prototype is safe in production or whether every event rule has been met.


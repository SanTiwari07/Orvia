# If data leaks

What to do if someone may have seen, copied or changed data they should not have. Read it once now, so it is not new on the day.

This is a working plan, not legal advice. Have a lawyer check it before real customers use Orvia.

## Fill this in before hosting

| Role | Who | How to reach them at night |
|---|---|---|
| Decides and speaks for us | | |
| Fixes the server | | |
| Lawyer | | |
| Hosting company support | | |

The server cannot check this table. **Do not host Orvia while it is empty.**

## The first hour

Write down the time you noticed. The legal clocks below start then.

1. **Stop it, without destroying the evidence.**
   - One business is misusing calls: suspend it under **Admin, Businesses**. It stops at once.
   - Someone is inside an account, or you are not sure: `python3 run.py sign-out-everyone`
   - Someone is inside the server: take it off the internet from the hosting company's page. Do not delete it. Its disk and logs show what happened.
2. **Save what you need to investigate.** Run `python3 run.py backup`, then copy that file and the server's logs somewhere the attacker cannot reach.
3. **Change every key that may have been seen**, at the company that issued it, then in the server's settings, then restart.

| Key | Where | Also |
|---|---|---|
| `GEMINI_API_KEY` | aistudio.google.com/api-keys | Check usage for requests we did not make |
| `DEEPGRAM_API_KEY` | console.deepgram.com | Check how much credit is left, and usage we did not make |
| `ANTHROPIC_API_KEY`, if one is ever set | platform.claude.com | Check usage for calls we did not make |
| Twilio keys, once added | Twilio's console | Check for calls and charges we did not make |
| `BACKUP_KEY` | `python3 run.py backup-key` | Copies made with the old key still need the old key. Delete them if both the key and the files may have leaked |
| Admin authenticator keys | `python3 run.py two-step`, for every admin | They are stored readable in the database, so replace them if the database leaked |
| Passwords | `python3 run.py password` | Stored scrambled, but replace them if the database leaked |

4. **Start a diary.** Every step, with the time and who did it.

## The first six hours

**Report it to CERT-In**, India's cyber emergency team. Data leaks are on its list of incidents that must be reported **within six hours of noticing**. You do not need every answer first. Send what you know and add the rest later. The form and contact details are on [cert-in.org.in](https://www.cert-in.org.in).

## Find out what was seen

| Question | Where to look |
|---|---|
| Who signed in, and when? | **Admin, History** |
| Which admin read which conversation? | **Admin, History**, "Read a conversation" |
| What did a business hold? | Calls of the last 30 days, bookings, messages and tickets. Older ones have no names or numbers |
| What was in a backup? | The same, up to 14 days earlier |

The database never holds call recordings. Card numbers, codes and passwords that callers say are removed before saving, but the rules can miss some, so do not promise that none are there.

## Tell people

**Tell the business owners first, then help them tell their callers.** The callers are their customers.

India's data protection rules ask for two things: tell the affected people and the Data Protection Board without delay, then send the Board the details within 72 hours. These rules start in stages. Check with the lawyer whether this part applies yet, and tell people either way.

Use plain words. Never guess, and never say "no data was misused" unless you can prove it.

> **Subject: Your callers' details may have been seen by someone else**
>
> On [date and time] we found that [what happened, in one sentence].
>
> **What was seen:** [for example, names and phone numbers of callers from 1 to 14 March].
> **What was not:** [only what you have checked].
> **What we have done:** [for example, closed the hole and signed everyone out].
> **What you should do:** [one or two clear steps].
>
> Be careful with anyone who calls and mentions this. We will never ask for a password, a code or money.
>
> We will write again by [date]. Questions: [name and contact].

## Before turning it back on

- [ ] We know how they got in, and a test proves that way is closed
- [ ] Every key in the table was changed
- [ ] If a backup was restored, everything the command listed was done again, **starting with suspensions and deletions**. An old copy brings back people who asked to be deleted
- [ ] Someone who did not write the fix has checked it

## Within two weeks

Write one page: what happened, why, what we changed. No blame. Add the missing test. Correct this plan.

## Practise

Once before hosting, and then every three months: make a backup, restore it on another computer, and time it. **A backup nobody has restored is only a hope.**

## Where the rules come from

Checked on 25 December 2026.

- Six hours, and data leaks on the list: [Government of India press note on CERT-In](https://pib.gov.in/PressReleasePage.aspx?PRID=1826388), [Linklaters](https://www.linklaters.com/en/insights/blogs/digilinks/2022/may/india-new-and-onerous-cyber-security-framework-and-breach-reporting-obligations), [Khaitan](https://khaitanco.com/sites/default/files/2022-04/Ergo_30042022.pdf)
- 72 hours: [Government of India on the data protection rules](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655), [DPDPA.com](https://www.dpdpa.com/cdpo/module-10.html)
- **Not confirmed:** we did not read the law itself. One industry note says the 72-hour part starts in [May 2027](https://www.dsci.in/files/content/knowledge-centre/2025/Insight-Brief-on-DPDP-Rules.pdf). Rules for callers in the US were not checked at all.

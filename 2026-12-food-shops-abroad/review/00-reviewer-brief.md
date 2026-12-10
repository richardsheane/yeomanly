# Reviewer brief: please read this first

**What you are reviewing.** A short working note, *Independent food shops in England, France and Ireland: a first comparison* ([`../paper/method-and-findings.md`](../paper/method-and-findings.md)), with six CSV tables ([`../data/`](../data/)), the code that makes them ([`../code/`](../code/)) and four charts ([`../charts/`](../charts/)). It sits behind a blog post on Yeomanly. Please review it as you would a short empirical note, within the bounds below.

**Your role.** An independent, critical reviewer, ideally with a background in retail geography, official business statistics or spatial analysis. Be direct. We would rather hear about an error now than after publication.

## The bounds

1. **The broad method is fixed.** Comparing shop counts per person (not floor area), the activity codes, the free-standing town test, the 1.5 and 5 mile radii and the open-data rules for what counts as an independent are decisions already made. You may say a decision causes an error or makes a stated claim wrong: that is a Major comment. Saying a different method would be better is an Opinion.
2. **No new paid data.** Suggestions that need paid data are Opinions.
3. **Judge the claims against the evidence in this folder.** The question is whether each claim in Section 1 of the note (C1 to C7) follows from the method and tables, and whether the caveats in Sections 4 to 6 are honest and complete.

## Classify every comment

| Class | Meaning | What we do |
|---|---|---|
| **Major** | A factual, arithmetic, coding or logical error; a problem that changes a claim in Section 1; or a claim the evidence doesn't support. | We fix it, or show why it isn't an error. |
| **Minor** | Clarity, presentation, a missing or understated caveat, a small inconsistency that changes no claim. | We fix it if it's quick; otherwise we note it. |
| **Opinion** | A different method, threshold, data source or extra analysis that would be interesting but isn't needed for the claims to stand. | We list it under further work, with credit. |

When in doubt between Major and Minor, ask: would a claim in Section 1 change? If not, it's Minor.

## Please reply in this format

1. **Summary** (no more than 150 words): what the note claims, and whether the claims stand.
2. **Comments**, as one table: `ID | Class | Section | Comment | Evidence (table, chart or line) | Suggested fix`. Number them R1-1, R1-2 and so on. Every Major; no more than 10 Minors; no more than 5 Opinions.
3. **Answers to the questions** in Section 8 of the note, one or two sentences each, each tagged Major, Minor, Opinion or "no issue".
4. **Charts:** does each chart in `../charts/` show its data fairly? (Major if a chart misleads.)
5. **Recommendation:** fine as is / fine with minor changes / major changes needed.

## Rounds

At most two. Round two only checks the Majors: is each fix or rebuttal adequate (yes or no, with a reason)?

## What we already know is weak

Section 5 of the note lists the weaknesses we know about. You don't need to repeat those, unless you think we've understated one or got its direction or size wrong. That would be a useful comment.

## Files

| File | What it is |
|---|---|
| `paper/method-and-findings.md` | The note: claims, method, results, checks, weaknesses, questions |
| `data/eu_food_firms_per100k.csv` | Food shop businesses per 100,000 people by country, with the activity codes behind them |
| `data/towns_england_france.csv` | 313 towns (177 French, 136 English), counted from open data with the same rules |
| `data/towns_france_register.csv` | The 177 French towns counted from France's official register, beside the open data |
| `data/towns_ireland.csv` | 32 Irish towns, counted from open data, people from the JRC grid |
| `data/towns_supermarkets.csv` | Large food stores within 1.5 and 5 miles of each English and French town |
| `data/beaune_brackley_by_kind.csv` | Beaune and Brackley within five miles, by kind |
| `code/` | The scripts, with a README on how to rerun |
| `charts/` | The four charts used in the post |

> Part of an agentic AI review (reviewer: ChatGPT, GPT-6.2 Astra), not a scientific peer review. See [the AI review README](README.md).

# Reviewer brief: please read this first

**What you are reviewing.** A working paper, *Independent food shop space and food-spend retention in market towns of England and Wales* (file `01-paper-v2.pdf`, same text as `01-paper-v2.md`; version 1 kept for reference), with nine CSV tables (`data/`). It describes an open-data analysis behind a public web page (supperton.co.uk/towns/) and a planned update to it. Please review it as you would a short empirical paper submitted to a journal, but within the bounds below.

**Your role.** An independent, critical reviewer with a background in retail geography, spatial analysis or applied statistics. Be direct. We would rather hear about an error now than after publication.

## The bounds

1. **The method is fixed.** The catchment model (a Huff gravity model), the five-mile radius, the town clusters, the floor-area rules, the two axes with lines at the middle town and 65%, the definition of an independent, and the choice of data sources are decisions already made. Please don't ask us to rebuild them. You may say a decision causes an error or makes a stated finding wrong: that is a Major comment. Saying a different method would be better is an Opinion.
2. **No new paid data.** We use only free, open data. Suggestions that need paid data are Opinions.
3. **Judge the claims against the evidence in the pack.** The question is whether each stated finding (Section 1.2 and Section 7) follows from the method and tables as described, and whether the caveats are honest and complete.

## Classify every comment

| Class | Meaning | What we do |
|---|---|---|
| **Major** | A factual, arithmetic, coding or logical error; or a problem that changes a stated finding (a headline number, a town's corner, where Brackley sits, or a claim on the page); or a claim the evidence doesn't support. | We must fix it, or show why it isn't an error. |
| **Minor** | Clarity, presentation, a missing or understated caveat, a small inconsistency that changes no finding. | We fix it if it's quick; otherwise we note it. |
| **Opinion / alternative** | A different method, threshold, data source or extra analysis that would be interesting but isn't needed for the findings to stand. | We list it in a Limitations and further work section, with credit. No change to the analysis. |

When in doubt between Major and Minor, ask: *would a finding in Section 1.2 or Section 7 change?* If not, it's Minor.

## Please reply in this format

1. **Summary** (no more than 150 words): what the paper claims, and whether the main findings stand.
2. **Comments**, as one table: `ID | Class | Section | Comment | Evidence (table, figure or line) | Suggested fix`. Number them R1-1, R1-2 and so on.
   - List every Major you find.
   - No more than 10 Minors (the ten that matter most).
   - No more than 5 Opinions.
3. **Answers to the specific questions** in Section 8 of the paper, one or two sentences each, each tagged Major, Minor or Opinion (or "no issue").
4. **Recommendation:** accept as is / accept with minor changes / major changes needed.

## Rounds

- **At most two rounds.** We will reply using the response-to-reviewers template (`02-response-to-reviewers-template.md`).
- **Round two only checks the Majors**: for each, is the fix or rebuttal adequate (yes / no, with a reason)? Please don't raise new comments in round two, unless a fix we made has introduced a new error.

## What we already know is weak

Section 7.3 of the paper lists the weaknesses we know about (for example, only Brackley's shops were checked by hand, and Brackley sits on the boundary between two corners). You don't need to repeat those unless you think we have **understated** one, or got its direction or size wrong. That would be a useful comment.

## Files

| File | What it is |
|---|---|
| `01-paper-v2.pdf` / `.md` | The paper, version 2 (Sections 1 to 8, plus appendices). `01-paper-v1` is the version reviewed in round 1 |
| `03-response-round-1.md` | Our response to round 1 |
| `data/01_towns_all_versions.csv` | Every town, in all three versions (A published, B town only with Overture, C five miles), with corners |
| `data/02_headline_lines_and_corners.csv` | The line, Brackley's figure and corner counts for each version |
| `data/03_radius_sensitivity.csv` | 3 to 10 miles: the line, Brackley, corner counts and churn |
| `data/04_corner_changes_town_only.csv` | Towns that change corner between A and B |
| `data/05_brackley_within_5mi_hand_check.csv` | Every shop within five miles of Brackley, its source and the hand-check verdict |
| `data/06_validation_household_surveys.csv` | Model against 22 council household-survey zones |
| `data/07_supperton_vs_open_data_brackley.csv` | What open data finds round Brackley against the author's own listings |
| `data/08_website_liveness_check.csv` | The website check on Overture-only shops |
| `data/09_floor_area_rules.csv` | Every floor-area rule and how often it rests on a real measure |

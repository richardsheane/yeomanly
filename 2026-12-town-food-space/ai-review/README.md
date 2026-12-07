# The AI review

**This was not a scientific peer review.** It was an agentic AI review: the reviewer was an AI model (OpenAI's ChatGPT, GPT-6.2 Astra) working from a written brief, the paper and the data tables. No human expert has reviewed this work. It followed the shape of a peer review (a reviewer brief, comments classed Major, Minor or Opinion, written responses, two rounds) but it doesn't carry the weight of one. The author isn't a social scientist or a retail geographer, and the analysis was done with the help of AI tools. The method, data and code are all here so anyone can check it.

## What it didn't cover

The review covered versions 1 to 3 of the paper. The update in version 4 (every town cleaned by rule, towns compared with others of their size, and "Satellite town" renamed "Food commuter town") came afterwards and has not been reviewed.

## How it was run

- The reviewer was asked to act as a critical reviewer with a background in retail geography, spatial analysis or applied statistics, and to review the paper as it would a short paper sent to a journal. That was a role given to an AI model, not a description of a person.
- The rules were set before it started ([`00-reviewer-brief.md`](00-reviewer-brief.md)): the method was fixed; every comment was classed Major (an error, or a finding the evidence doesn't support), Minor or Opinion; only Majors had to be fixed; at most two rounds, and round 2 checked the Majors only.
- Round 1 raised seven Majors. All were accepted. Two were mistakes in how the paper described the data; every corner of the grid reproduces as before. Round 2 accepted the paper with minor changes.
- The responses (written with AI help) say what changed for each comment.

## Files

| File | What it is |
|---|---|
| [`00-reviewer-brief.md`](00-reviewer-brief.md) | The brief the reviewer worked from |
| [`reviews/round-1-review.md`](reviews/round-1-review.md) | Round 1 review |
| [`03-response-round-1.md`](03-response-round-1.md) | Our response to round 1 |
| [`reviews/round-2-review.md`](reviews/round-2-review.md) | Round 2 review (Majors only) |
| [`04-response-round-2.md`](04-response-round-2.md) | Our response to round 2 |
| [`02-response-to-reviewers-template.md`](02-response-to-reviewers-template.md) | The blank response template |

File names in these documents (`01-paper-v1`, `01-paper-v2`, `csv/`) refer to the original review pack. Only the final version of the paper is published here, in [`../paper/`](../paper/), and the tables are in [`../data/`](../data/).

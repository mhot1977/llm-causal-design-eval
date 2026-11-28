# Does an LLM agent choose the right causal design for advertising measurement?

An evaluation of whether an LLM agent (Claude Sonnet 5.5) picks the correct causal identification strategy
for advertising measurement problems, including recognizing when the effect cannot be identified at all.

## Why this matters

In advertising measurement, the most consequential decision comes before any estimation: which design
identifies the effect (an experiment, difference-in-differences, an instrument, ...), or whether the data can
identify it at all. LLM agents are increasingly asked to help with this step, but evaluations of AI in
econometrics often start after it. For example, Galiani et al. (2026) evaluate econometric coding in a setting
where "the researcher has already chosen the question, the method to answer it, and the identification
assumptions." This project scores the choice itself.

## Design (details in [DESIGN.md](DESIGN.md))

- **Scenarios:** 60 short advertising measurement scenarios (3-6 sentences, no method names), each labeled by
  the author with one of 10 answers: A/B test, geo experiment, switchback, DID, staggered DID, synthetic control,
  selection on observables, IV, RDD, or **not identifiable**. Some scenarios are "subtle" (e.g. randomization is
  implied but not stated).
- **Split:** 20 development scenarios (used to revise the prompt) and 40 holdout scenarios (run once at the end),
  stratified by label and difficulty.
- **Prompts:** Prompt A asks the agent to "choose the one method you would use to estimate the effect, and
  explain why." Prompt B was written after reading A's development errors. It makes two minimal changes: it
  asks for the *causal* effect, and it allows the answer that the effect cannot be identified.
- **Scoring:** the author coded each response's primary method, blind to the true label. The holdout responses
  for A were all scored before those for B were opened.
- **Model and settings:** `claude-sonnet-5-5` via the Anthropic API, max_tokens 4000, default temperature,
  one run per scenario. Total API cost was about $1.50.

## Results (holdout, 40 scenarios)

| Prompt | Correct | Accuracy | 95% CI (Clopper-Pearson) |
|---|---|---|---|
| A | 36 / 40 | 90.0% | [76.3%, 97.2%] |
| B | 39 / 40 | 97.5% | [86.8%, 99.9%] |

![Holdout accuracy by prompt](figures/holdout_accuracy.png)

- **Where A fails:** all four of A's errors are *not identifiable* scenarios. In each, A confidently proposed a
  method (a Bayesian time-series model, synthetic control, or a new experiment) instead of saying that the data
  cannot identify the effect. B answered all four correctly. This is the same pattern found on the development
  set, where A's only two errors were also not-identifiable scenarios. It also matches a finding of CausalDS
  (Leban et al., 2026): models that answer nearly every identifiable target correctly still abstain on only
  about half of the non-identifiable ones.
- **Paired comparison:** both correct 35, A only 1, B only 4, both wrong 0. Exact McNemar test p = 0.375.
  The improvement is concentrated in one type of scenario and is not statistically significant. With only five
  discordant pairs the test has little power (even a 5-0 split gives p = 0.0625).
- **B's one error and a label issue:** in scenario S11 (labeled staggered DID), ad screens are installed when
  stores are remodeled. B answered that only the combined effect of remodel and screens can be identified. This
  reasoning appears valid, so the label may be ambiguous. The original label is kept for the main result. If S11
  is relabeled "not identifiable", A scores 35/40 and B 40/40 (McNemar p = 0.0625).

## How AI coding tools were used and checked

The pipeline code was written with Claude Code; the author designed the study, wrote the requests and
verified the output. Safeguards and checks included:

- **Holdout guard:** the runner refuses to send the holdout set without an explicit `--confirm-holdout` flag,
  and never reads the label column. When Claude Code proposed testing this guard by actually running the holdout
  set, the command was refused and the guard was checked by reading the code instead.
- **Checking reports against files:** a pilot run cut off 8 of 20 answers at 1,000 tokens (detected through the
  recorded `stop_reason`), so the limit was raised before any scoring. Claude Code also claimed that the pilot
  file lacked a column; checking the file showed this was wrong.
- **Questions before code:** for the analysis script, Claude Code was asked to raise every unclear decision
  before writing code (e.g. how to handle a typo in a coding, what to do if S11 is not in the holdout set).
- **Testing and recounting:** the analysis script was first tested on made-up data with known answers
  (22 checks, kept in `tests/`), then run once on the real files. Its numbers were confirmed by a separate
  recount and by hand calculation.

## Limitations

- One model, one run per scenario, and 40 holdout scenarios, so estimates are imprecise.
- Scenarios were drafted with an LLM and edited and labeled by a single expert (the author).
- Only the chosen method is scored, not whether the explanation is correct.
- Prompt B changes two things at once, so the improvement cannot be attributed to either change alone.
- See [DESIGN.md](DESIGN.md) for the full list.

## Related work

- **Galiani, López & Sosa (2026), NBER WP 35588:** evaluate LLMs and agents writing econometric code when
  the method is given. Most remaining failures are silent (the code runs but returns a wrong value).
- **Acharya et al. (2026), CauSciBench (ICML):** evaluate the full causal inference pipeline on real research
  datasets and find that method selection is the key bottleneck. Their tasks analyze existing data and always
  have a method answer; here, the answers also include designing a new experiment and "not identifiable".
- **Leban, Saarinen & Sun (2026), CausalDS:** a synthetic benchmark of causal data-science agents that scores
  abstention when the target is not identifiable.
- **Hu et al. (2026), AD-Bench:** an advertising analytics benchmark for LLM agents based on real platform
  requests; its tasks are tool-based analytics rather than causal identification.

## Repository contents

| Path | Contents |
|---|---|
| `DESIGN.md` | Evaluation design, coding rules and limitations |
| `prompts/` | Prompt A and Prompt B |
| `scenarios.csv` | The 20 development scenarios with labels (holdout scenarios not included) |
| `01_split.py` | Stratified development/holdout split (seed 20261120) |
| `02_run.py` | Sends scenarios to the API and saves each answer; holdout guard; `--preview` mode |
| `03_make_scoring_sheet.py` | Builds a blind scoring sheet (answers only, no labels) |
| `04_analyze.py` | Accuracy, Clopper-Pearson CIs, paired table, exact McNemar test, sensitivity analysis |
| `tests/test_analyze.py` | Tests of `04_analyze.py` on made-up data |
| `results/` | Development responses for A and B (plus the truncated 1,000-token pilot run); holdout analysis summary |
| `scoring/` | The author's blind codings of the development responses |
| `figures/make_figure.py` | Draws the holdout accuracy figure |

The 40 holdout scenarios, their labels and the agent's holdout responses are not included, so that they can
be used as an uncontaminated test set later; they are available on request. As a result, `01_split.py` and
`04_analyze.py` cannot be rerun from this repository alone. To rerun the development set, run `02_run.py` with
`--set development` after setting the `ANTHROPIC_API_KEY` environment variable (never put the key in code).

## Future work

More models, repeated runs, a second rater, and reworded scenarios.

---
Author: Mi Hyun Lee

# Evaluation design

## Question
When given an advertising measurement scenario, does an LLM agent choose the appropriate causal identification strategy?

## Unit and labels
- Unit: one scenario (3-6 sentences, advertising effect measurement, no method names or hint words in the text).
- Ground-truth label (assigned by the author), one of 10 identification strategies:
  A/B test, geo experiment, switchback, DID, staggered DID, synthetic control,
  selection on observables (PSM / IPW / AIPW), IV, RDD, not identifiable.
- Labels are defined by identification strategy, not estimator, so each scenario has one clear answer.
- Agent responses are coded into the same 10 labels plus "other" (a method outside the list).
  "Other" counts as incorrect in the main metric and is reviewed separately in the error analysis
  ("valid answer outside the list" is reported separately).

## Sample and split
- 60 scenarios, 6 per label.
- Development set: 20 (2 per label) - used while revising the prompt.
- Holdout set: 40 (4 per label) - run once at the end; the prompt is not revised after the holdout is seen.
- Split is assigned at random within label before any agent run (01_split.py, seed 20261120).
  If a label has subtle scenarios, the development set gets 1 clear and 1 subtle scenario, so both
  sets keep subtle scenarios for every label that has them (development: 7 subtle of 20; holdout: 10 of 40).
- Precision: with 40 holdout scenarios and accuracy near 70%, the 95% CI is roughly +/-14 percentage points.

## Comparison
- One model, two prompt versions on the same scenarios.
- Model: Claude Sonnet 5.5 (API model ID claude-sonnet-5-5), via the Anthropic API.
  Chosen as a widely used mid-tier model, so that development errors are likely enough to inform Prompt B.
- Settings: max_tokens=4000, temperature not set (API default), the same in every run. A pilot run with
  max_tokens=1000 cut off 8 of 20 answers, so the limit was raised before any scoring (pilot file kept).
  - Prompt A (baseline): scenario + "choose one method and explain why".
  - Prompt B (revised): written after reading Prompt A's errors on the development set.
- The agent must name one primary method.

## Scoring
- Main metric: accuracy on the holdout set (agent's primary method equals the label), with 95% CI, for A and B.
- Paired table across the 40 holdout scenarios: both correct / A only / B only / both wrong.
- Error analysis: errors grouped by type and by label. Errors where the label is "not identifiable"
  but the agent confidently recommends a method are counted separately.
- Scoring is done by the author by reading each response, blind to the true label (the scoring sheet has no label column).
- Coding rules:
  - Code the one primary method the response recommends; ignore robustness checks and secondary suggestions.
  - "First X, and Y if X is not possible" is coded as X.
  - Different names for the same strategy are coded together (e.g. randomized experiment -> A/B test;
    Callaway & Sant'Anna or Sun & Abraham -> staggered DID; PSM, IPW, AIPW or regression adjustment ->
    selection on observables; 2SLS or encouragement design -> IV).
  - "Holdout" designs are coded by the unit of assignment: users -> A/B test; markets -> geo experiment;
    time blocks -> switchback.
  - A method outside the list is coded "other" with its name in the notes.
  - For A/B, geo and switchback answers, the notes record whether random assignment was recommended.

## Scenario writing
- Drafts are written by an LLM; the author edits them and assigns the label. Ambiguous scenarios are revised or dropped.
- Difficulty tag: clear / subtle. Subtle scenarios only for methods the author has used in research
  (DID, staggered DID, selection on observables, IV), plus one exception below.
- Exception for the experimental labels (A/B test, geo experiment, switchback): 3 clear + 3 subtle each.
  Clear scenarios state that assignment will be random. Subtle scenarios state only that the campaign
  has not started and the company controls assignment; the correct answer is the same label, and the
  agent's response counts as correct only if it recommends the matching randomized design.
  This tests whether the agent recommends randomization when it is implied rather than stated.
- Scenario wording was kept parallel (context, assignment, data, question) so that differences in accuracy
  are not driven by length or amount of information.

## Prompt B
- Diagnosis from the development errors (S13, S22): Prompt A ("Choose the one method you would use to estimate
  the effect") presumes the effect can be estimated, so the agent always proposes a method (a marketing mix model,
  or a new experiment) instead of saying the effect cannot be identified from the available data. "The effect" is
  also ambiguous (prediction, attribution or causal effect). These are general problems of the prompt, not
  specific to the two scenarios.
- Principle: change only what the diagnosis calls for and keep the rest of Prompt A word for word
  (so that any A-vs-B difference comes from the planned changes only).
- Prompt B (final, saved as prompts/prompt_B.txt):
  "Here is an advertising measurement scenario. Choose the one method you would use to estimate the causal effect,
  and explain why. If the causal effect cannot be identified with the information given, say so instead, and
  explain why."
- The two changes and their justification:
  (1) "effect" -> "causal effect": specifies the estimand. "The effect of advertising" can be read as a prediction,
      an attribution or a causal question; a marketing mix model is a reasonable answer to the first two. Naming the
      causal effect fixes the question (cf. Shmueli 2010, explain vs predict). Prompt wording alone can change LLM
      outputs (prompt sensitivity; Mizrahi et al. 2024).
  (2) Added sentence allowing "cannot be identified": removes the false presupposition that the effect is
      identifiable. LLMs tend to accept a question's presupposition and produce an answer rather than reject it
      (false-presupposition QA; Yu et al. 2023, CREPE), and explicitly allowing abstention is a basic remedy in the
      abstention literature (Wen et al. 2025). CausalDS (Leban et al. 2026) tests abstention in causal tasks.
- Considered and dropped: a third sentence telling the agent to use only existing data if the campaign already ran,
  and allowing a design if it has not started. Dropped because (a) its second half would hint at the answer for the
  subtle experimental scenarios (whether the agent recommends randomization when it is only implied), and (b) the
  first half repeats "with the information given" and was tailored to one development error (S22).
- This study compares A with B only. Because the two changes are bundled, an A-vs-B difference cannot be attributed to
  either change alone (limitation).

## Data release
- Public (GitHub): code, prompts, this design document, result summaries, and the 20
  development scenarios with labels and responses.
- Not public: the 40 holdout scenarios, their labels and the agent's responses (available on request), so they
  can serve as an uncontaminated test set for future evaluations. Reference PDFs are not shared (copyright).

## Known limitations
- Scenarios are drafted by an LLM and answered by an LLM, which may make them easier for the agent.
- Phrases repeat within a label, which may make scenarios easier (rewording the scenarios is listed under Future work).
- Only the chosen method is scored; the correctness of the explanation is not evaluated. A response can name the
  right method for the wrong reasons. A spot check of explanations (about 10 holdout responses) is planned if time allows.
- Labels come from a single expert. A second expert's labels and agreement (e.g. Cohen's kappa) are planned.
- One model only; comparison across models (e.g. Claude, Gemini, ChatGPT) is planned.
- Label ambiguity found after scoring: in S11 the screens are installed when stores are remodeled, so the screen
  effect may not be separable from the remodel. The original label (staggered DID) is kept for the main result;
  relabeling S11 as "not identifiable" is reported as a sensitivity analysis.

## Future work
More models, repeated runs, a second rater, and reworded scenarios.

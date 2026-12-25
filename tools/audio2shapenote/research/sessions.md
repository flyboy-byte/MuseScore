# Running a research session with agents

Working agreement proposed 2026-12-24. Use this when the task authorizes investigation. Respect narrower requests such as review only. This guide grants no permission to change the engine, delegate, publish files or commit.

## Start with the decision

Write one sentence naming the choice this work can change. “Should we investigate shared attacks or earlier pitch flicker?” is actionable. “Get the score closer” needs a smaller question. Check [GAPS](../GAPS.md) for closures and [the review](2026-12-24-review.md) for earlier baselines. Check local reports only for the relevant claim. Avoid spending a session rereading every log.

Choose a bounded first pass. A useful default is one diagnostic comparison, one control and one independent challenge. Expand only when the first result changes the next decision. A review of existing evidence needs no conversion. A missing asset is a reason to limit the claim. Never silently substitute a different engine or score.

### Before starting an experiment

Copy this into a local report under `lab/out/`. Keep the original text when recording outcomes.

```text
Date/time/zone · owner · question · decision this changes:
Scope and exclusions · stop condition · resource budget:
Baseline commit + local diff · input/score/model IDs · actual engine:
Prior attempt checked · what is new · why this is allowed:
Hypothesis · strongest rival · observation distinguishing them:
Cases and split · exclusions · control · known confounders:
Measure, units, denominator, tolerance, predicted direction:
Adoption gates in force · falsifier · inconclusive outcome:
Command or probe version · output location · reviewer check:
```

Freeze before looking at evaluation outcomes. If a rule, threshold, sample or scoring window changes, date the reason and start a separate comparison. Retain the earlier verdict. Never tune against a reserved case and continue calling it independent.

## If several agents are working

When delegation is authorized, assign by question. One agent can also do these roles in sequence. Label a self-review honestly.

| Responsibility | Deliverable | Boundary |
|---|---|---|
| Coordinator | Baseline identity, distinct assignments, budget, final decision | Only one writer for promoted files and the shared status |
| Investigator | Evidence for and against one causal explanation | Separate local output path, unchanged baseline |
| Reviewer | Attempt to invalidate the conclusion using source evidence, controls or independent counts | Repeating the same report checks transcription of numbers only |
| Integrator, if changes are authorized | Reconciled candidate, reconversion and comparison with the prediction | No promotion from a probe alone |

Share immutable inputs. Give each attempt a unique output directory. Check scripts for fixed filenames before concurrent execution. Serialize jobs that share caches, hard-coded output names or the promoted score. Use four CPU threads per conversion and account for total concurrent load. Do not launch duplicate full conversions for different readers of the same evidence.

**Resolve disagreement in this order.** Check exact files and decoder order, input units and alignment, eligible examples, then scoring rules. Compare the first row where outcomes diverge. If both reports share a faulty helper, agreement offers no protection. Preserve both observations and document which one governs. Unresolved differences block the disputed claim.

### Stop when another run cannot change the decision

- A proposed repair already failed on this unchanged score. Link its verdict and move on.
- Different approaches return the same disputed examples with the same conflicting evidence. Name the missing observation.
- A gain comes only from moving the denominator, losing a difficult case or replacing the baseline. Reconcile the comparison first.
- A test needs unavailable ground truth. Bound the claim and identify what can still be established from existing references.
- A new hypothesis emerges. Log it separately with a falsifier before spending another round on it.

## Close the session

Use the verdicts in [AUDIT-PROCEDURE.md](../AUDIT-PROCEDURE.md). A diagnostic result can be useful with NO RULE. KEEP in a local experiment is provisional until all applicable gates, repeated probes and reconversion agree. Record promotion explicitly. Listening and transfer remain separate claims.

```text
Date · scope · baseline → candidate · exact evidence source:
TESTED / READ / INFERRED / REFUTED per claim:
Expected → observed, with counts and exclusions:
Counterexample · uncertainty · shared dependencies:
Verdict (KEEP / REJECTED / NO RULE / GAP) and reason:
Promoted output or unchanged · listening status · transfer scope:
Reopen only if · next discriminating question · where to resume:
```

For this research series distinguish a fresh test from a previously reported number even when an older log calls both TESTED. Use READ for the latter and name the original measurement. Record the exact claim refuted. An unresolved hypothesis remains INFERRED.

### Worked handoff from the December review

> 2026-12-24 · G-17 · unchanged score. READ from HYMN-eighth.md. The song has 999 eighths among 1199 notes. Repeated pitches occur within the hymn range. INFERRED that shared attacks may split some sustained pitches. Counterexample to a simple merge strategy from LOOP.md — an earlier merge reduced synchronized starts. GAP — surviving boundary origins unknown. No promotion or new listening result. Next, trace contiguous repeats across stages under R1.

## Where the record belongs

| Location | What belongs there |
|---|---|
| [GAPS.md](../GAPS.md) | Current verified state, every confirmed audit gap, gates, superseded decisions and rejected repairs with reasons |
| [AUDIT-PROCEDURE.md](../AUDIT-PROCEDURE.md) | How to reproduce a measurement, including caveats discovered during review |
| [Research index](README.md) and dated reviews | Current research priority and durable reasoning when a result changes direction |
| Local `lab/out/` and optional HANDOFF | Run artifacts, full attempt records, private inputs, exact commands and restart pointers |
| Root AGENTS.md and engine README | Short navigation and usage instructions |

Keep one authoritative current gate list. Reference it from plans. A stale local status line cannot override a newer verified baseline. Preserve prior negative results, including which input they apply to. A new checkout should understand the decision even when every local artifact is missing.

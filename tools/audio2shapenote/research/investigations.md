# Investigation plan for the quartet engine

Proposed on 2026-12-24. **No experiment in this file has been run as part of this review.** These are diagnostic assignments. [Adoption rules](../GAPS.md#current-gates) remain in force. Before executing, check the [rejected work](../GAPS.md#do-not-remeasure-unless-the-score-changes), [audit procedure](../AUDIT-PROCEDURE.md) and local attempt history. If another session has answered the question, review its evidence instead of running it again.

## R1 · Where do the short notes originate?

**Decision.** Which stage, if any, warrants a rhythm experiment? An eighth note is a duration. It does not say why the preceding note ended.

**Competing explanations and observations that distinguish them**

| Explanation | What should be visible | What weakens it |
|---|---|---|
| One singer's attack splits other held parts | New adjacent equal-pitch starts appear at shared attack slots in multiple parts | Those starts already existed or disappear before final output |
| Pitch estimates flicker | Short pitch excursions or voiced gaps exist before sharing | Long stable runs become short only after sharing |
| Later edits leave redundant boundaries | Adjacent distinct pitches become equal during a named correction, with both starts retained | Boundaries remain between distinct pitches throughout |
| Beat mapping distorts duration | Errors concentrate near pickup, tempo drift or mismatched pulse, across voices together | Anchor times remain aligned in both dense and sparse passages |
| The singers really articulate quickly | Multiple independent attack cues and audible syllables coincide with the written starts | Sustained passages acquire the same dense starts without corresponding sound |

### First pass, unchanged output

1. **Establish identity.** Record input, stem, beat map, decoder revision, weights, actual report engine, score hash and render identity. Confirm the current baseline by the audit procedure. Distinguish a historic score from a new conversion. Use existing development hymns for diagnosis. Keep the eight regression hymns for the established check.
2. **Classify final starts per part.** For each note in onset order, classify first entry, return after a gap, contiguous pitch change, contiguous same-pitch restart or overlap. Check totals against JSON. Tabulate durations separately for each group. For example, an eighth before a rest and an eighth between two identical contiguous pitches pose different questions. Do not count a tied MusicXML continuation as a new attack.
3. **Trace boundaries.** Use a separate local diagnostic run if authorized. Compare `notes_to_grid`, `share_rhythm`, the subsequent corrections in the actual order in `decode_voices`, and final JSON. Key a boundary by case, part and slot. Track creation, deletion, recreation and changes to either neighboring pitch. Reconcile the final trace to the unchanged output. A mismatch stops attribution.
4. **Check against sound and controls.** Select examples by a written rule before inspecting audio, such as the earliest eligible example per category in each half plus a similar unchanged passage. Include a held chord, a real repeated articulation and a staggered entrance where available. For reference hymns compare the starts in the actual part after accounting for lead-in and beat units. For the quartet distinguish clear attack, clear continuation and uncertain. An onset detector cannot validate its own decision.
5. **Report the decision.** Give counts by part and stage, affected passages, a counterexample, and the fraction left uncertain. Distinguish boundaries introduced from boundaries surviving. Only recommend work on a stage if the excess survives and independent evidence challenges it. If examples disagree, split the hypothesis or report GAP.

One compact local table is enough. Use seconds for the listening reference and keep grid coordinates separately.

```text
case | part | slot | seconds | before→after | stage | survives | reference or cue | uncertainty
```

**Exit.** A ranked account of surviving boundaries with controls, or a documented inability to attribute them. No target eighth share. No global merge. Existing gates require a leap reduction or the specified attack-class exception. A duration-only result outside those conditions remains diagnostic. Propose a dated, prospective change of criteria separately before evaluating a future candidate under different rules.

## V1 · What can we establish about the other three singers?

**Decision.** Is the main failure missing pitch evidence, assigning evidence to the wrong singer, or timing? Start with existing reference material where the answer can be checked.

| Observation | Next discriminating check |
|---|---|
| Any-part pitch F1 holds while part F1 falls | Count correct pitches assigned to the wrong voice. Inspect crossings and doubled pitches separately. |
| Both F1 scores fall while frames stay high | Separate extra attacks, missed attacks and displaced starts. Check releases and reference rests. |
| Bass improves while Lead gets worse | Compare matched passages per part and listen to the full arrangement. Preserve the losing example. |
| A strong peak is missing on an apparent match | Check persistence, harmonic relation, separation artifacts and neighboring voice motion. A peak is a candidate, not a singer label. |
| Several parts coincide on one pitch | Report how many singers the evidence can distinguish. A pitch set loses multiplicity. |

On reference material, use one-to-one event matches and retain the existing metrics for comparability. Include per-part misses and extras. Compare onset and release errors separately on matched events. State tolerance and alignment, and whether each rate is per note, per second or per song. At unisons record ambiguity before calling a swap.

On a real mix without aligned truth, report **supported, contradicted or unresolved** for a particular passage and part. Record the reason, including any competing interpretation. Listen in context. Solo playback of the decoded part can reveal an awkward jump but cannot establish what that singer sang. Keep full mix and isolated vocal comparisons distinct. Agreement among methods sharing the same stem can inherit the same error.

**Exit.** Show at least one failure hidden by a headline measure and one case where that measure agrees with the richer check, or report the available evidence cannot separate them. Never convert these judgements into a four-part correctness percentage.

## D1 · When is a decoder redesign justified?

**Decision.** Locate the earliest loss of a plausible phrase before proposing a replacement for the correction chain.

1. Follow a disputed phrase from observations to available pitch candidates, selected path, grid, sharing, corrections and rendered score. Include rests and neighboring beats.
2. Locate the first divergence. A missing candidate calls for a different investigation from a candidate discarded by sequence scoring. A good decoded line changed later calls for a pass-by-pass trace. Correct JSON with incorrect playback calls for a rendering audit.
3. For each correction, record which notes it changes, which later pass undoes or depends on it, and the effect on all parts. Include a successful passage the pass protects. A code path firing once is a reason to check transfer.
4. If several cases show the same interaction, propose one controlled comparison against the frozen sequence. Specify inputs, order, counterexamples and failure conditions in advance. Removing a pass can change downstream inputs, so distinguish immediate effects from final output.

**Exit.** Name the stage and the smallest comparison that could falsify the diagnosis. A longer file alone cannot justify a rewrite. Leave model searches and settings sweeps closed.

## Choosing the next assignment

If R1 finds credible excess attacks, test detection against known starts before discussing merging. If it finds pitch flicker, route examples to V1. If V1 finds consistent reassignment after good earlier choices, pursue D1. If the only evidence comes from Passed All Sorrow, prioritize [another quartet case](quartets.md) before designing a general rule. If a prerequisite is missing, record the limitation and move to an independent question.

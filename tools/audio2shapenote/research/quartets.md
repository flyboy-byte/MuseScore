# Evaluating other songs with the same quartet roles

Proposed study design · 2026-12-24 · **No new recordings evaluated.**

The first transfer question is narrow. Given another male quartet with Tenor, Lead, Baritone and Bass, can the same frozen workflow produce recognizable lines and rhythm without per-song repairs? Document the actual arrangement. Four audible pitches alone cannot identify the roles.

## Build evidence in stages

| Case | Hold as steady as possible | What changes | Claim supported if successful |
|---|---|---|---|
| Passed All Sorrow | Existing local baseline | One proposed intervention | Improvement on the development recording |
| Another take of the same arrangement, if available | Tune, arrangement and roles | Performance or mix | Robustness to that recording change |
| Different song by the same group | Roles and performers | Melody, diction, rhythm and harmony | Transfer beyond one composition for this group |
| Different group, same roles | Quartet structure and comparable style | Ranges, timbres and blend | Transfer beyond the original performers in these cases |
| Contrasting quartet example | Same four roles | A specific challenge such as staggered entrances, pickup, sparse backing or changing tempo | A limit or demonstrated strength under that condition |

These are sampling priorities, not required purchases or a promise that each case exists. Prefer an eligible different song before another take when testing generalization. If only one additional recording exists, decide **before opening its results** whether to use it for diagnosis or independent evaluation. Report a single comparison as a case study.

### Assign each input a role before use

- **Development** includes Passed All Sorrow and any song whose failures guide a rule. Use freely within project constraints.
- **Regression** includes the eight repeatedly consulted holdout hymns. Keep their existing split names and gates. Repeated use in decisions reduces the strength of a claim about unseen music. Their known notes and rendered sound serve different purposes from real singing.
- **Reserved evaluation** uses previously unexamined real songs. Freeze the candidate, comparison, selection rules and failure conditions before opening results. Once a result guides a fix, retain the case for regression and use a fresh case for the next independent claim.
- **Unknown provenance** stays exploratory. Check overlap with training material, prior probes and score sources where records permit. Record uncertainty.

Keep excerpts, stems, remasters, duplicate encodings and takes of one arrangement in one family. Group related arrangements of the same tune together for a claim about unseen songs. Count distinct songs and groups as well as files. Never split one performance across development and independent evaluation. A different-group claim needs a group excluded from development.

## Intake record for each case

Use existing authorized local material. Keep media, lyrics, raw reports, private paths and hashes local under the ignored lab output directory. Never ask the owner to sing parts or correct notes. Follow [project restrictions](../AUDIT-PROCEDURE.md#constraints) on data and dependencies. A reference score may describe a different arrangement or verse. Check that before treating it as truth.

```text
Local ID / tune family / arrangement / performer group / take:
Source and permitted use / prior exposure / split / assignment date:
Input hash / usable interval / full mix, stem or both:
Roles and confidence / accompaniment / likely confounders:
Meter, pickup, tempo changes, key changes / how established:
Reference source / role mapping / alignment / deviations / confidence:
Question this case tests / what would count against the claim:
```

Use “unknown” where necessary. A transposed score needs a declared mapping. A different ending, repeat or harmony can invalidate only part of a reference. Mark comparable regions in advance and report excluded duration. With no verified reference, use the listening and diagnostic columns below.

## Run a paired comparison

1. Freeze the baseline and candidate identifiers, actual engine, model and settings, processing stages, rendering setup and listening sample rule. Decide which result would reject the candidate before inspecting it. Keep the same input within each pair.
2. Use the same quartet mode for both sides. Log automatic key, meter, pickup and timing errors as outcomes. If a diagnostic run supplies corrected metadata, label it separately. Never replace the automatic result with the assisted one.
3. Align by musical events with a stated time origin. Check early, middle and late anchors. Preserve native beat maps when tempo varies. Report alignment failures, changed voiced sets and skipped cases. Finer alignment used for pitch analysis must not erase the timing error from the report.
4. Compare per song first, then report the number improved, tied, worse and unresolved. Include the worst regression and missing runs. Give each song equal weight in a song average. Label pooled event figures separately and retain raw denominators.
5. Record the narrowest defensible claim. The existing 148 heard beats, 14 leaps and specific key belong to one case. Keep its gates intact. For other songs report rates alongside counts, using each song's own length, heard set and key. Freeze new criteria prospectively.

| Dimension | With verified, aligned parts | With a real mix alone |
|---|---|---|
| Melody and role identity | Per-part event matches, misses, extras, swaps | Recognizable Lead contour and phrase continuity, disputed part labels |
| Chord and register | Per-part pitches, octave errors, multiplicity | Supported or missing pitch evidence, tracker coverage, register uncertainty |
| Rhythm and diction | Extra or missed starts, release errors, rest leakage | Audible attacks, holds, breath gaps and staggered entrances |
| Musical movement | Compare leaps against the actual reference | Large jumps per eligible transition, quoted with counts and passage context |
| End-to-end result | Confirm the same arrangement and compare playback | Owner recognition and specific audible regressions, or listening pending |

### Low-effort listening check

Agents prepare the comparison. Choose a representative phrase and a challenge phrase by a fixed rule before comparing renders. Include a previously successful passage when testing a fix. Match playback levels and instruments, conceal candidate order, preserve the mapping locally and use the same musical interval including a little context. Keep the original recording available as the reference. Never publish the clips.

Ask one question at a time. **“Which version follows the singers more closely here — A, B, both equally, or neither?”** Accept “unsure.” Capture an optional timestamp or description in the listener's own terms. Record the decision before revealing the order. Preference between two weak versions cannot establish recognition. Check the full song separately before claiming success. No response means listening pending.

## Compact comparison for the next agent

```text
Frozen claim / baseline / candidate / date:
Cases planned / attempted / comparable / excluded with reasons:
Case | role | reference quality | timing | Lead | other voices | listening | regression
Strongest counterexample and where it occurs:
What transferred / what remains unknown / cases now exposed:
```

A useful outcome might be “the improvement survived a new song by the same group, but staggered entrances worsened.” Keep that boundary visible. Expanding to different ensemble types is a separate decision.

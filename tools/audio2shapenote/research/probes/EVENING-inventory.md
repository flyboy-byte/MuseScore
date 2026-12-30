# Evening inventory: 2026-12-24 audio-to-shape-note

Written 2026-12-24 22:10 MST from the markdown reports in this folder, `LOOP.md`, and the status header of `<repo>/HANDOFF.md`. File times are `ls -l --time-style=+%H:%M` mtimes. Nested markdown under `.multif0-venv`, `.pawct`, `.pawct-venv`, `.pitch-venv`, and `.tmp` was not read. This inventory does not resolve contradictions.

Sources read: every top-level `*.md` in this folder except this file. `LOOP.md` mtime 22:10. `HANDOFF.md` mtime 22:10. `EVENING.md` mtime 22:10. `BP-peak-cover.md` mtime 22:09. Current listen files, lyric MusicXML tag count, and `passed-octave.convert.log` were checked only to confirm the claimed score identity.

## 1. Current score identity

The current passed-studio score is the heard-Bass-class reconversion. These files are byte-identical to the matching `passed-octave.*` files, all mtime 21:58:

- `passed-studio.json`
- `passed-studio.musicxml`
- `passed-studio.mscz`
- `passed-studio.mp3`
- `passed-studio.lyrics.musicxml`
- `passed-studio.listen.fixed.txt`
- `passed-studio.listen.fixed.json`

`passed-studio.json` has 1199 notes, E major, 78 BPM, 4/4, pickup 1, male quartet, engine v2. Its `output` field still names `lab/out/audio-import-run/passed-octave.musicxml`.

Numbers the current reports claim for that score:

| Check | Claimed value | Where claimed |
|---|---|---|
| Notes | 1199 | `HANDOFF.md` status 22:08; `LOOP.md` status 22:08; `EVENING.md`; `CLASS-remain-824.md`; `LEAP-14-match.md`; `passed-octave.convert.log` |
| Key, tempo, meter | E major, 78 BPM, 4/4, pickup 1, male quartet | `HANDOFF.md`; `EVENING.md`; convert log |
| Whole-beat class in the written chord | 122/148 | `HANDOFF.md`; `LOOP.md`; `EVENING.md`; `CLASS-remain-824.md`; `LEAP-heard-source.md`; `LEAP-14-match.md` |
| Listen class | 82.4% of 148 heard beats | `HANDOFF.md`; `EVENING.md`; `passed-studio.listen.fixed.txt` |
| Bass match within 1.5 semitones | 90/148 | `HANDOFF.md`; `LOOP.md`; `EVENING.md`; `CLASS-remain-824.md` |
| Listen Bass within 1.5 | 60.8% | `EVENING.md`; `passed-studio.listen.fixed.txt`; `LOOP.md` keep line for `follow_heard_bass_class` |
| Real leaps | 14 | `HANDOFF.md`; `LOOP.md`; `EVENING.md`; `LEAP-14-match.md` |
| Clash | 4.5 | `HANDOFF.md`; `EVENING.md`; convert log `not a chord 4.5%` |
| Held-out hymn frames | 94.05 | `HANDOFF.md`; `EVENING.md`; `CLASS-bass-octave.md` |
| Lyrics | 218/218: 203 Lead, 11 Tenor, 4 Baritone | `HANDOFF.md` status; `LOOP.md`; `EVENING.md` |
| Lyric tags on the promoted MusicXML | 203 `<lyric>` tags | `EVENING.md` 22:10; counted on `passed-studio.lyrics.musicxml` |
| Listen lag and chroma | lag -50 frames, chroma 0.824 | `EVENING.md`; `passed-studio.listen.fixed.txt` |
| Weak listen measures | m.11, m.43, m.37, m.27, m.17, m.2 | `EVENING.md`; `passed-studio.listen.fixed.txt` |
| Convert-log page card | not a chord 4.5%, outside key 1.3%, leaps of a 6th+ 1.2%, all parts 90.3%, together 89.7% | `passed-octave.convert.log` |
| Remaining real downbeat class misses | beats 7, 43, 68, 85, 93, 107, 150, 154, 178 | `HANDOFF.md`; `CLASS-remain-824.md`; `EVENING.md` |

The reports also say the score still does not match the recording, and that nothing from this evening was committed. Listen file named by `HANDOFF.md` and `EVENING.md`: `passed-studio.mp3`.

Older `passed-studio` artifacts that are not the current score: `passed-studio.analysis.json` 17:07, `passed-studio.bass-correct.json` 17:08, `passed-studio.listen.json` 17:05, `passed-studio.listen.rerun.*` 17:06, `passed-studio.listen.window.*` 20:03, `passed-studio.lyrics-small.musicxml` 21:42, `passed-studio.pyin.npz` 20:20.

## 2. Chronological table of tonight's attempts

One row per top-level report, plus `LOOP.md` entries that have no dedicated report. `LOOP.md` itself is the log, not a separate attempt. Times are report mtimes unless a report or `LOOP.md` names a clock time. Verdicts use only KEPT, REJECTED, NOT ADOPTED, NO RULE, STOPPED, lab only.

| Time | Report or LOOP entry | Question being tested | Why it was tried | Command or probe | Result numbers | Verdict |
|---|---|---|---|---|---|---|
| 17:08 | `PAGE-studio.md` | Does the studio page look like a quartet song? | Studio conversion needed a page check against classic and printed hymns | `lab/music.py` parse of `passed-studio.musicxml` | 1205 notes; clash 4.5; leaps 5.5%; real leaps 66; Lead=Baritone 21.0%; page 1 eighths 86.2% | lab only |
| 17:08 | `PARTS-studio.md` | Which staff carries the sung line? | A bass-lead reading had to be checked against the written parts | Existing `vocals.wav` first 20 s and `v2-cache.npz` | 1205 notes; yin MAE Bass 2.49; opening moving line on Tenor and Lead | lab only |
| 17:13 | `BASS-studio.md` | How far is written Bass from the tracked line? | Listen Bass match needed a miss split | `passed-studio.pyin.npz` vs `passed-studio.json` | Bass 84/148 = 56.8%; 64 misses: 10 octave, 18 neighbour, 36 other; octave fold 84 to 72 | lab only |
| 17:14 | `LEAPS-studio.md` | What are the 66 leaps, eighths, and unisons? | Page diagnosis proposed a weak-leap hold | Cache decode of `v2-cache.npz` | 66 real leaps; 83.7% eighths; Lead=Baritone 21.0%; weak-leap hold unimplemented | lab only |
| 17:17 | `UPSTREAM-studio.md` | How far is the fork from upstream? | Rebase status before evening engine work | Local git; later GitHub compare correction | GitHub compare 900; local 2458 incomplete; tree dirty; 15G free | lab only |
| LOOP, time not named | Weak-leap hold, floor 0.3 | Does refusing weak leap destinations cut leaps? | `LEAPS-studio.md` proposed it | LOOP entry; no dedicated report | Frames 93.0 to 92.8; leaps 66 to 52; clash 4.5 to 5.3; Bass stayed 84/148 | REJECTED |
| LOOP, time not named | Unison split onto another chord tone | Does splitting unisons help the page? | Lead=Baritone unison was high | LOOP entry | Frames 93.0 to 92.9; song unison 21.0 to 4.8; clash 4.5 to 5.6; leaps 66 to 68 | REJECTED |
| LOOP, time not named | Voice-leading staff reassignment | Does reassigning staves cut leaps? | Parts still leap | LOOP entry | Frames 93.0 to 91.6; Bass 84/148 to 72/148; clash 4.5 to 3.3; leaps 66 to 67 | REJECTED |
| LOOP, time not named | Bass replacement from the lowest Basic Pitch tone | Does lowest BP Bass raise Bass match? | Bass misses remained | LOOP entry | Frames 93.0 to 92.6; Bass 84/148 to 82/148; leaps 66 to 95 | REJECTED |
| LOOP, time not named | Three-part unison break | Does breaking three-part unisons stay inside the gates? | Three-part slots were common | LOOP entry | Frames stayed 93.0; three-part slots 37 to 3; Bass stayed 84/148; leaps 66 to 67 | KEPT |
| LOOP, time not named | Baritone wide-leap hold | Does holding a wide Baritone leap cut leaps? | Baritone octave-plus leaps | `bari_wide_probe.py` | Frames stayed 93.0; leaps 67 to 64; clash 4.5 to 4.0; Bass stayed 84/148; 10 holds | KEPT |
| LOOP, time not named | Weak-support pitch swap | Does swapping weakly supported pitches help? | Written-note support was incomplete | `support_swap_probe.py` | Frames 93.0 to 86.7; leaps 64 to 239; Bass 84/148 to 77/148 | REJECTED |
| LOOP, time not named | Onset merge, floor 0.5 | Does merging onsets cut eighths without losing togetherness? | Page is eighth-heavy | `onset_merge_probe.py` | Frames stayed 93.0; parts start together 90.0 to 67.3 | REJECTED |
| LOOP, time not named | Slow Bass contour hold | Does holding Bass contour raise Bass match? | Bass still misses the tracker | `bass_hold_probe.py` | Frames 93.0 to 91.6; clash 4.0 to 4.3; leaps 64 to 65; Bass 84/148 to 81/148 | REJECTED |
| LOOP, time not named | Full audio lock and hybrid audio lock | Does locking pitches to audio raise coverage? | Decoder drops heard pitches | `audio_lock_probe.py` | Full lock frames 93.0 to 17.1; hybrid frames 91.9; leaps 64 to 111 | REJECTED |
| LOOP, time not named | Raw CQT peaks, cancellation, envelopes | Can spectrum peaks separate four singers? | Vocal stem is fused | `spectrum_audit.py`, `cancel_audit.py` | CQT top-8 cover 68.7%; Basic Pitch top-8 95.5%; envelopes split into 17 groups | REJECTED |
| LOOP, time not named | pyin Bass lock | Does locking Bass to pyin raise Bass match? | Tracker follows a bass-range line | `pyin_bass_probe.py` | Bass 84/148 to 85/148; 48 of 66 misses have BP below 0.35 | REJECTED |
| LOOP, time not named | Louder Bass fundamental | Does moving Bass to a louder fundamental help? | Written Bass fundamental often louder than pyin | `fundamental_bass_probe.py` | Frames stayed 93.7; leaps 64 to 63; Bass 84/148 to 85/148; 5 slots | KEPT |
| LOOP, time not named | Missing pitch-class repair on a doubled part | Does filling a missing class on a doubled part raise class cover? | Sung class missing on many beats | `class_repair_probe.py` | Frames stayed 93.7; class 114/148 to 115/148; 20 slots | REJECTED |
| 19:07 | `ADJUST-pipeline.md` | Can a person change a decision and rewrite the score? | Conversion was one shot | Proposal only | Current score then: 1209 notes, class 77.0%, real leaps 63, clash 4.0 | lab only |
| 19:15 | `LYRICS-engines.md` | Which local lyric engine can run here? | Lyrics were missing from the engine | Survey; later correction 19:15 | Whisper base 145217532 bytes; 218 words; then 202/218 placed | lab only |
| 19:17 | `NOTE-match.md` | Does spectrum-explained chord rewrite match the song? | Peak picking had failed | `explain_chord_probe.py` | Frames 93.7 to 90.4; Bass 85/148 to 69/148; leaps 63 to 44; class 114 to 117 | REJECTED |
| 19:17 | `LYRICS-place.md` | Where do Whisper words land on Lead notes? | Placement rule needed a check | `lyric_place_probe.py` | Survey: 202 placed, 16 unplaced; later note 19:20: 203 words on 188 Lead notes | lab only |
| 19:20 | LOOP follow-on in `NOTE-match.md` | Insert-only chroma cover, louder Bass leap hold, leap-destination pick | Whole-line Bass rewrite had failed | `--insert-only`; `bass_leap_loud_probe.py`; `leap_dest_probe.py` | Insert-only leaps 63 to 66; leap hold Bass 85 to 80; dest pick frames 93.7 to 93.0 | REJECTED |
| 19:21 | `PITCH-engines.md` | Is there a local multi-singer pitch method worth a trial? | Basic Pitch may miss inner lines | Survey | Recommended Essentia lab trial; Cuesta blocked by TensorFlow size | lab only |
| 19:24 | `CLASS-gap.md` | Why does the decoder drop a heard class? | Class cover was 114/148 | `class_gap_probe.py` | Class 114 to 127; frames 93.7 to 92.8; leaps stayed 63 | REJECTED |
| 19:28 | `BASS-miss.md` | Can Bass leave a high unison after a wide leap? | 63 Bass misses on the 18:32 score | `bass_miss_probe.py` | Frames stayed 93.7; leaps 63 to 61; Bass 85/148 to 87/148; report says KEEP and do not edit engine in that pass | KEPT |
| LOOP, time not named | Missing-pitch unison repair | Does lifting a doubled part onto an absent pitch help? | Doubled parts left strong pitches unwritten | `absent_unison_probe.py` | Frames 93.0 to 93.7; Lead=Baritone 21.3 to 18.0; 12 slots | KEPT |
| LOOP, time not named | Strongest absent-class repair, keep-weak heads, off-key snap | Does writing the strongest absent class help? | Class misses remained | LOOP entry | Frames or leaps failed; strongest absent class often not the tracked class | REJECTED |
| LOOP, time not named | Half-beat tracked-class cover, floor 0.25 | Does half-beat class cover raise song class? | 0.2 s slots dropped class | LOOP entry | Class 114 to 117; leaps stayed 63 | REJECTED |
| LOOP, time not named | Beat-window tracked-class cover with silent fill | Does a wider window raise class? | Half-beat cover left leaps unchanged | LOOP entry | Class 114 to 130; leaps 63 to 60; frames 93.68 to 93.40 | REJECTED |
| LOOP, time not named | Rank-1 tracked-class cover on the old decoder | Does rank-1 cover raise class without a hymn drop? | Rank-1 class was often present | LOOP entry | Hymns unmoved; class 114 to 119; leaps stayed 63 | NOT ADOPTED |
| LOOP, time not named | Viterbi coverage bonus 0.35 | Does a coverage bonus keep class in the path? | Viterbi path dropped the tracked class | LOOP entry | Frames 93.68 to 93.80; clash 4.0 to 4.8; later chord-safe frames 93.53 | REJECTED |
| LOOP, time not named | Half-beat slots alone | Do half-beat slots cut leaps? | 0.2 s slots left 63 leaps | LOOP entry | Frames 93.68 to 94.03; leaps 63 to 27; class 114 to 111; clash 4.5 | REJECTED |
| LOOP, 19:40 reconversion | Half-beat slots plus rank-1 tracked-class cover | Do half-beat slots plus rank-1 cover pass the gates? | Half-beat alone dropped class | `beat_slot_probe.py` | Frames 93.68 to 94.03; leaps 63 to 26; class 114 to 116; Bass stayed 85/148 | KEPT |
| LOOP, 19:40 | Bass explained-unison reassignment on the half-beat score | Does the earlier Bass repair still pass on half-beat slots? | Half-beat score still had Bass wide leaps | `bass_miss_probe.py` | Frames stayed 94.03; leaps 26 to 24; Bass 85/148 to 87/148; class stayed 116/148 | KEPT |
| LOOP, 19:40 | Reconverted half-beat score | Does the kept decoder reconvert cleanly? | Kept changes needed a new listen | Reconversion; `test_engine.py`, `test_shapes.py`, `test_adjust.py` | 1197 notes; listen class 78.4%; Bass within 1.5 58.8%; lyrics then 203/218 | KEPT |
| 19:47 | `PITCH-trial.md` | Do Essentia multi-pitch methods hear four lines? | Survey recommended a lab trial | `essentia_slice_trial.py` on 10–20 s | Melodia cover 19.5% vs Basic Pitch 63.1%; never 4 pitches | STOPPED |
| 19:47 | `CLASS-gap-half.md` | Can a one-slot class-hole fill raise class on the 19:40 score? | 32 class misses remained | `class_gap_half_probe.py` | Class 116 to 121; frames 94.03 to 93.94; leaps stayed 24 | REJECTED |
| 19:50 | `BASS-miss-half.md` | Can Bass doubling raise Bass match on the 19:40 score? | 61 Bass misses remained | `bass_miss_half_probe.py` | Bass 87/148 to 90/148; frames 94.03 to 93.94 | REJECTED |
| LOOP, time not named | Rank-2/3 tracked-class cover, floor 0.30 | Does rank 2-3 cover raise class? | Rank-1 cover was almost exhausted | `rank3_cover_probe.py` | Class 116 to 123; frames 94.03 to 93.88; leaps stayed 24 | REJECTED |
| LOOP, time not named | Neighbor class-hole hold, no pyin | Does holding a neighbor class fill holes? | Hole fill had dropped frames | `neighbor_hold_probe.py` | Class 116 to 117; frames 94.03 to 93.19; leaps 24 to 23 | REJECTED |
| LOOP, time not named | Pull offbeat chord onto the downbeat | Does a late sung class belong on the downbeat? | Some misses write the class on the offbeat | `pull_offbeat_probe.py` | Class 116 to 124; Bass 87 to 89; frames 94.03 to 93.11 | REJECTED |
| LOOP, time not named | Full half-beat observation window | Does a full half-beat window help decode? | Slot window may be too narrow | `full_slot_obs_probe.py` | Frames 94.03 to 94.36; clash 4.5 to 5.0; leaps 24 to 26 | REJECTED |
| LOOP, time not named | Raw half-beat decode path vs remaining class misses | Does the raw path already contain the sung class? | Needed to know whether decode or later rewrite drops class | LOOP entry | Class in raw path on 0 of 32 misses; still a slot candidate on 21 of 32 | lab only |
| LOOP, time not named | Model-margin pitch switch, margin 0.15 | Does switching on model margin raise class? | Model and audio sometimes disagree | `model_margin_probe.py` | Frames 94.03 to 93.78; class 116 to 114 | REJECTED |
| LOOP, time not named | Basic Pitch and model agreement cover | Does agreeing BP and model class raise class? | One-beat class gains were being measured | `agree_cover_probe.py` | Probe printed KEEP; frames 94.03 to 94.04; class 116 to 117; leaps stayed 24 | NOT ADOPTED |
| 19:56 | `BANDPASS-trial.md` | Does band-pass Basic Pitch hear missed pitches? | Inner and bass lines may be masked | `bandpass_bp_trial.py` | Union cover 89.5% vs full-mix 80.6%; 0 class-miss beats in the window | STOPPED |
| 19:57 | `CHROMA-measure.md` | Are low listen-chroma measures real harmony misses? | Listen chroma flagged many measures | `chroma_measure_probe.py` | 17 measures below 0.80 recover to window chroma ≥ 0.831; m.19 window 0.907 | lab only |
| 19:59 | `PAWCT-trial.md` | Does PawCT beat Basic Pitch on a quartet slice? | Choral AMT might separate parts | `pawct_slice_trial.py` | S/A wrote 0 notes; cover 84.7% vs 80.6%; sung class 5/6 vs score 6/6 | STOPPED |
| 20:00 | `PAGCT-trial.md` | Does PagCT hear class-miss beat 59? | PawCT slice had no class miss | `pagct_slice_trial.py` | Silent at beat midpoint; cover 36.9% vs 72.8% | STOPPED |
| LOOP, 20:04 | Listen chroma re-run with beat-window chroma | Does window chroma change the weak-measure list? | Beat-start chroma smeared measure 19 | `listen.py` | Class still 78.4%; Bass 58.8%; lag -49; m.19 left the weak list | lab only |
| 20:05 | `LISTEN-studio.md` | Does the studio score match the recording? | Listen check after timing fix | `listen.py` | Header: 19:40 score, 1197 notes, 78.4%, lag -49, chroma 0.825; body is older 18:32 77.0% | lab only |
| 20:05 | `LEAD-rest.md` | Can a silent Lead take a missing sung class? | 27 Lead-silent half-beats | `lead_rest_probe.py` | Frames stayed 94.03; class 116 to 117; leaps stayed 24 | NOT ADOPTED |
| 20:05 | `MULTIF0-stop-rule.md` | What stop rule applies to Cuesta multif0? | Model search needed a frozen rule | Written before transcription | Stop if fewer than 3 pitches on most frames, or extra notes mostly octaves | lab only |
| LOOP, 20:06 | Lyric placement when Lead is silent | Can chorus words land when Lead rests? | 15 words had been unplaced | `lyrics.py`; `test_lyrics.py` | 218/218: 203 Lead, 11 Tenor, 4 Baritone; notes unchanged | KEPT |
| 20:06 | `TWO-PART-class.md` | Can a two-part rewrite put a missing class on the page? | One-part covers left leaps unchanged | `two_part_class_probe.py` | Class 116 to 117; frames 94.03 to 93.49; leaps stayed 24 | REJECTED |
| 20:07 | `CQT-loud-cover.md` | Can the loudest vocal CQT class fill a miss? | Loudest class was the sung class on 6 misses | `cqt_loud_cover_probe.py` | Frames stayed 94.03; class 116 to 121; leaps stayed 24 | NOT ADOPTED |
| 20:08 | `CLASS-cqt.md` | How do class misses sit against vocal CQT? | Needed to freeze the loudest-CQT cover | Measurement only | 32 misses; loudest class already written on 13; loudest equals sung on 6 | lab only |
| 20:11 | `LEAP-24.md` | Which of the 24 leaps can be held? | Leap count was still 24 | Diagnosis of `passed-studio.json` | 24 leaps; 2 Bass A2 to G3 holds legal | lab only |
| 20:12 | `LEAP-loud-hold.md` | Does holding a leap that left the loudest CQT class cut leaps? | `LEAP-24.md` named two holds | `leap_loud_hold_probe.py` | Frames 94.03 to 94.05; leaps 24 to 22; class stayed 116/148; report says `v2.py` was not edited | KEPT |
| 20:13 | `MODEL-search.md` | Is there a shippable multi-pitch model? | Essentia, PawCT, PagCT had stopped | Lab search; Cuesta slice | Cuesta CONTINUE on the slice; cover 53.8% vs Basic Pitch 61.5%; not shipped | lab only |
| 20:20 | `CQT-after-hold.md` | Does loudest-CQT cover still only raise class after the leap hold? | Decoder baseline changed | `cqt_cover_after_hold_probe.py` | Frames stayed 94.05; class 116 to 121; leaps stayed 22 | NOT ADOPTED |
| 20:20 | `OFFBEAT-downbeat.md` | Can an offbeat class be copied onto the downbeat? | Some misses write the class after the beat start | `offbeat_downbeat_probe.py` | Class 116 to 124; frames 94.05 to 93.84; leaps stayed 22 | REJECTED |
| 20:21 | `LEAP-sung-hold.md` | Does holding a leap whose source is the sung class cut leaps? | Sung class left the page on some leaps | `leap_sung_hold_probe.py` | Class 116 to 118; leaps stayed 22 | NOT ADOPTED |
| 20:24 | `MULTIF0-song.md` | Does Cuesta multif0 hear class misses Basic Pitch misses? | Slice verdict was CONTINUE | `multif0_song_trial.py` | Multif0 26/32; Basic Pitch 24/32; multif0-only beats 40 and 126 | lab only |
| 20:24 | `LEAP-22.md` | Why did the sung-class hold leave leaps at 22? | Pair-hold needed a legality check | Diagnosis | Pair-hold at beats 146 and 170 is not a legal chord | lab only |
| 20:25 | `CLASS-32.md` | Which remaining class miss can drop a leap? | 32 class misses on the 22-leap score | `class32_diag.py` | 32 misses; 1 legal leap-removing rewrite | lab only |
| 20:25 | `LEAP-pair-hold.md` | Does pair-hold make the sung-class leap hold legal? | Dest-only hold created a new leap | `leap_pair_hold_probe.py` | Class 116 to 118; leaps stayed 22; pair-hold did not fire | NOT ADOPTED |
| 20:29 | `CLASS-32-repair.md` | Can a leaping note take the sung class and drop a leap? | `CLASS-32.md` froze that rewrite | `class32_repair_probe.py` | First hymn score frames 94.05 to 93.78; after Hz fix frames stayed 94.05; leaps 22 to 21; class 116 to 117 | KEPT |
| 20:34 | `LEAP-unheard-hold.md` | Can an unheard leap destination be held? | Some destinations match neither pyin nor loudest CQT | `leap_unheard_hold_probe.py` | Leaps 22 to 19; Bass 87 to 88; frames 94.05 to 94.01 | REJECTED |
| 20:36 | `G-miss.md` | Can G be written on beats 40 and 126? | Multif0 heard G where Basic Pitch did not | `g_miss_diag.py` | No legal G rewrite; F# with G is not a legal chord | NO RULE |
| 20:37 | `LEAP-21.md` | Which of the 21 leaps can join the next note? | Leap count was 21 | Diagnosis; freeze scored in `LEAP-join-next.md` | 21 leaps; join-next later scored 21 to 16 | lab only |
| 20:42 | `LEAP-join-next.md` | Can a one-slot leap destination join the next pitch? | `LEAP-21.md` froze that rewrite | `leap_join_next_probe.py` | Frames stayed 94.05; leaps 21 to 16; class stayed 117/148; listen 79.1% | KEPT |
| 20:43 | `CLASH-16.md` | Can an illegal half-beat be repaired and drop a leap? | 19 slots fail `is_chord` | Diagnosis | No one-part rewrite both legalizes and drops a leap; beat 60.5 two-part candidate not frozen | NO RULE |
| 20:44 | `CLASS-far.md` | Can a far class miss be rewritten and drop a leap? | 20 far misses on the 16-leap score | `class_far_diag.py` | 81 legal whole-note rewrites; none drops a real leap | NO RULE |
| 20:50 | `LEAP-16.md` | Can the leap source step toward the destination? | 16 leaps remained | `leap_source_dest_probe.py` | Frames stayed 94.05; leaps 16 to 15; Tenor beat 185 C#5 to E4 | KEPT |
| 20:57 | `CLASS-15.md` | Can a two-part class rewrite of a leaping downbeat pass? | Class was still 117/148 | `class15_*.py` | Leaps 15 to 12; class 117 to 120; frames 94.05 to 94.01 | REJECTED |
| 21:02 | `LEAP-15.md` | Can a helper part take the leap step? | 15 leaps remained | `leap_join_helper_probe.py` | Frames stayed 94.05; leaps 15 to 14; Bass 89.0 C#3 to B2 | KEPT |
| LOOP, in `LEAP-15.md` | Bass half-beat pyin leap hold | Can pyin hold a Bass leap? | 15-leap score still had Bass leaps | `leap15_pyin_hold_probe.py` | Leaps 15 to 14; frames 94.05 to 93.40 | REJECTED |
| 21:05 | `CLASS-14.md` | Does a Basic Pitch gate make the class-leap rewrite a match? | Ungated two-part rewrite dropped frames | `class14_bp_probe.py` | Numeric gates passed; leaps 14 to 12; class 117 to 119; downbeat heard a different class | NOT ADOPTED |
| 21:05 | `CLASS-downbeat.md` | Do whole-beat class misses already write the downbeat class? | Whole-beat median can disagree with the attack | Diagnosis | 31 whole-beat misses; 17 already write the downbeat class; 14 real downbeat misses | lab only |
| 21:08 | `CLASS-downbeat-repair.md` | Can a downbeat-class rewrite drop a leap? | 14 real downbeat misses | `class_downbeat_repair_probe.py` | Legal rewrites exist; none drops a real leap | NO RULE |
| 21:11 | `LEAP-14.md` | Can a previous-and-source rewrite drop a remaining leap? | 14 leaps on the join-helper score | `leap_prev_source_probe.py` | Report KEEP: leaps 14 to 13; Baritone 142.5; `v2.py` not edited; MP3 not reconverted | KEPT |
| 21:15 | `CLASS-downbeat-bp.md` | Can a downbeat-half rewrite put the attack class on the page? | Measures 23 and 26 missed the attack class | `class_downbeat_bp_probe.py` | Class 117 to 119; leaps stayed 14; listen 80.4%; m.23 and m.26 left the disagreement list | KEPT |
| 21:20 | `CLASS-offbeat-whole.md` | Can an offbeat rewrite fix whole-beat misses whose downbeat already writes the attack? | 29 whole-beat misses remained | `class_offbeat_whole_diag.py` | 29 misses; no keepable offbeat rewrite | NO RULE |
| 21:21 | `CLASS-remain-downbeat.md` | Is there a new rewrite for remaining real downbeat misses? | Class was 119/148 | `class_remain_downbeat_diag.py` | 12 real downbeat misses; beat 79 left to the unison-other candidate | NO RULE |
| 21:24 | `CLASS-unison-other.md` | Can the other doubled part take the missing downbeat class? | `give_missing_unison` tried Lead and never Baritone | `class_unison_other_probe.py` | Class 119 to 120; listen 81.1%; Baritone beat 79 C#4 to A3 | KEPT |
| 21:27 | `CLASS-mixed-downbeat.md` | Can a downbeat take its attack class when the whole-beat class differs? | `cover_downbeat_class` required the two classes to match | `class_mixed_downbeat_probe.py` | Beat 121 Tenor G#4 to F#4; class 120 to 119 | REJECTED |
| 21:29 | `CLASS-attack-mode.md` | Can Bass move onto the attack mode on beats 68, 154, and 178? | Those downbeats start near B2 | `class_attack_mode_probe.py` | Class stayed 120; Bass 87 to 84 | REJECTED |
| 21:38 | `BASS-downbeat-pyin.md` | Can downbeat Bass move onto the downbeat pyin pitch? | Downbeat Bass missed the attack pitch | `bass_downbeat_pyin_probe.py` | Bass 87 to 89; class 120 to 121; listen 81.8%; 1198 notes | KEPT |
| 21:42 | `LYRICS-small.md` | Is Whisper small a better lyric draft than base? | Base draft still has mishearings | `lyrics.py --model small` | Small 170 words vs base 218; repeats drop out | NOT ADOPTED |
| 21:43 | `CLASS-remain-818.md` | Is there a new rewrite on the 81.8% score? | Class was 121/148, Bass 89/148 | `class_remain_818_diag.py` | 10 real downbeat misses, including beat 39 | NO RULE |
| 21:45 | `LEAP-14-bass.md` | Can a heard-source leap rewrite drop leaps on the 81.8% score? | 14 leaps remained after `follow_downbeat_bass` | `leap14_bass_diag.py` | Report KEEP candidate: leaps 14 to 12; Bass 89; class 121; hymns not scored; engine not edited | NOT ADOPTED |
| 21:52 | `CLASS-bass-octave.md` | Can Bass take a strongly heard missing class octave? | Beat 39 heard D; Bass bin was weak | `bass_class_octave_probe.py` | Bass 89 to 90; class 121 to 122; beat 39 E2 to D2; header says engine not edited yet | KEPT |
| 22:01 | `LEAP-heard-source.md` | Does the heard-source leap rewrite still match on the 82.4% score? | Candidate was frozen on the 81.8% score | `leap_heard_source_verify.py` | Leaps would fall 14 to 12; Basic Pitch still prefers written A3 and G#3 | NOT ADOPTED |
| 22:03 | `CLASS-remain-824.md` | Is there a new rewrite on the 82.4% score? | Class 122/148, Bass 90/148 | `class_remain_824_diag.py` | 9 real downbeat misses; beat 39 cleared | NO RULE |
| 22:05 | `LEAP-14-match.md` | Can a remaining leap drop and still write the pitch Basic Pitch hears? | 14 leaps remained | `leap14_match_*.py`; later `leap14_match_verify.py` | 41 one-note rewrites drop leaps to 13; Bass 41.5 A2 to E3 leaves G3 unwritten | NO RULE |
| 22:09 | `BP-peak-cover.md` | Are Basic Pitch peaks covered, and can a missing peak be rewritten? | Pyin class-in-chord can pass while a peak stays unwritten | `bp_peak_cover_diag.py` | Floor 0.45: 323/392 half-beats fully covered; probe printed 65 survivors and CANDIDATE; audit found no keepable rewrite | NO RULE |
| 22:10 | `EVENING.md` | What is the followable evening record? | A later agent needed one resume file | Summary of kept and left-out work | Current score 122/148, Bass 90/148, leaps 14, listen 82.4%; peak cover 323/392 at floor 0.45 | lab only |

Row count: 100.

## 3. Decoder tail currently claimed

`EVENING.md` and a read-only check of `v2.py` `decode_voices` agree on this order:

1. `notes_to_grid`
2. `share_rhythm`
3. `hold_wide_baritone`
4. `give_missing_unison`
5. `follow_louder_bass`
6. `cover_tracked_class`
7. `reassign_explained_bass`
8. `hold_loud_leap`
9. `rewrite_leaping_class`
10. `join_leap_next`
11. `rewrite_leap_source`
12. `join_leap_helper`
13. `cover_downbeat_class`
14. `lift_other_unison`
15. `follow_downbeat_bass`
16. `follow_heard_bass_class`

`break_triples` runs earlier, inside `decode_slots`, before `notes_to_grid`. Heads 0–3 print as Tenor, Lead, Baritone, Bass. `EVENING.md` says a real leap is a consecutive same-part pitch change of 8 or more semitones, gap at most 4 half-beat slots.

## 4. Gates currently in force, and stale gate text

Currently in force, from `LOOP.md` 22:08 and `EVENING.md` 22:08:

- Held-out hymn frames stay at or above 94.05.
- Song clash stays at or below 4.5.
- Bass match stays at or above 90/148.
- Whole-beat class stays at or above 122/148.
- Real leaps fall, unless the rewrite puts the class heard at the attack onto the page.
- The rewritten half-beat must not still be preferred by Basic Pitch at the old pitch.
- `EVENING.md` also says a class-only gain that leaves real leaps unchanged is not adopted, except that attack-class exception.
- Do not rerun the model search. Do not train on Cantoria. One conversion uses 4 threads.

Stale gate text still present:

- `CLASS-gap.md` gates: frames stay at 93.7; leaps do not rise above 63; Bass does not fall below 85/148.
- `BASS-miss.md` gates: frames ≥ 93.0 and baseline 93.7; leaps fall below 63; Bass does not fall below 85/148.
- `NOTE-match.md` gates: frames ≥ 93.0.
- `CLASS-gap-half.md`, `BASS-miss-half.md`, `LEAD-rest.md`, `TWO-PART-class.md`, `CQT-loud-cover.md`: frames ≥ 94.03; class above 116/148; Bass ≥ 87/148; leaps not above 24.
- `LEAP-loud-hold.md`: frames ≥ 94.03; leaps below 24; Bass ≥ 87/148; class ≥ 116/148.
- `CLASS-32-repair.md`: frames ≥ 94.05; leaps below 22; Bass ≥ 87/148; class ≥ 116/148.
- `LEAP-join-next.md`: leaps below 21; class ≥ 117/148; Bass ≥ 87/148.
- `CLASS-far.md`, `LEAP-16.md`, `CLASS-15.md`, `LEAP-15.md`, `CLASS-14.md`, `CLASS-downbeat-repair.md`, `LEAP-14.md`: class ≥ 117/148; Bass ≥ 87/148; frames ≥ 94.05; leap floors 16, 15, or 14.
- `CLASS-downbeat-bp.md`: class ≥ 117/148; Bass ≥ 87/148; leaps not above 14.
- `CLASS-offbeat-whole.md` and `CLASS-remain-downbeat.md`: class ≥ 119/148; Bass ≥ 87/148.
- `CLASS-unison-other.md`, `CLASS-mixed-downbeat.md`, `CLASS-attack-mode.md`, `BASS-downbeat-pyin.md`: class ≥ 119 or 120; Bass ≥ 87/148.
- `CLASS-remain-818.md` and `LEAP-14-bass.md`: class ≥ 121/148; Bass ≥ 89/148.
- `CLASS-bass-octave.md` freeze: Bass ≥ 89/148; class ≥ 121/148.
- `HANDOFF.md` later section still records held-out frames stayed 93.0 for the older decoder.
- `EVENING.md` says `LOOP.md` still opens with frames at or above 93.0. The 22:08 `LOOP.md` gates section no longer says that.

## 5. Open problems that reports say remain

- The score does not match the recording. Class is 82.4%. `EVENING.md`, `HANDOFF.md`, `LOOP.md`.
- Nine real downbeat class misses remain: beats 7, 43, 68, 85, 93, 107, 150, 154, and 178. `CLASS-remain-824.md`, `HANDOFF.md`, `EVENING.md`.
- Beats 40 and 126 hear F# on the downbeat half, already written. The whole-beat median rounds to G. G against written F# and A is not a legal chord. `G-miss.md`, `HANDOFF.md`, `EVENING.md`.
- Beats 68, 154, and 178 start near A or B while the whole-beat median is G. The attack-mode rewrite was rejected because Bass match fell. `CLASS-attack-mode.md`, `EVENING.md`.
- Fourteen real leaps remain. No checked rewrite drops one and writes the pitch Basic Pitch hears. `LEAP-14-match.md`, `EVENING.md`.
- Half-beat Basic Pitch peaks of at least 0.45 are fully covered on 323/392 half-beats. The uncovered peaks sit mostly on beats the class check already calls a match. The printed rewrite survivors were audited and not adopted. `BP-peak-cover.md`, `EVENING.md`, `HANDOFF.md` Next.
- Bass beat 41.5 A2 to E3 would drop leaps 14 to 13 and keep the song gates, but Basic Pitch and CQT still hear G3. Writing G3 keeps leaps at 14. `LEAP-14-match.md`.
- The lyric text is a Whisper base draft, not the published lyric. `LYRICS-place.md`, `LYRICS-small.md`, `EVENING.md`.
- `EVENING.md` says Logan has not been asked to treat the current render as matching the song.
- The AppImage is the 2026-11-26 build. A rebuild is what puts the unfrozen reader into the app. `HANDOFF.md`, `EVENING.md`.
- Upstream rebase has not started. The tree is dirty. `HANDOFF.md`, `EVENING.md`, `UPSTREAM-studio.md`.
- `CLASH-16.md` left 19 illegal half-beats on the 16-leap score; that diagnosis was not remeasured on the current score.
- Hymn pyin caches store Hz in the `midi` field. Lab loaders must convert those caches before scoring hymn repairs. `CLASS-32-repair.md`, `HANDOFF.md`.

## 6. Contradictions

These are quoted conflicts. They are not resolved here.

1. Current class and note counts. `HANDOFF.md` status 22:10: "1199 notes" and "122/148 heard beats (82.4%)". Later `HANDOFF.md` status paragraphs: "only 77.0% of heard beats", "Clash is 4.0, the leap card is 5.2, real leaps are 63, and Bass match is 57.4%". `HANDOFF.md` "Where things stand" now says the later bullets describe the 18:32 score, and still records "77.0% of 148 heard beats" for that older run. Current listen file: "82.4% of 148 heard beats".

2. Lyrics placement. `HANDOFF.md` status: "Lyrics 218 of 218 words: 203 on Lead, 11 on Tenor, 4 on Baritone". Later `HANDOFF.md`: "203 of 218 words on 188 Lead notes" and "Fifteen chorus words stay unplaced where the Lead is silent." `LYRICS-place.md` survey body: 202 placed, 16 unplaced. `LYRICS-place.md` later note: 203 of 218 on 188 Lead notes, fifteen unplaced. `LOOP.md` 20:06: "218 of 218 words, 203 Lead, 11 Tenor, 4 Baritone."

3. Weak measures. `HANDOFF.md` status: "Weak measures are the class misses, led by measures 23 and 26." `CLASS-downbeat-bp.md`: "Measures 23 and 26 left the disagreement list." `passed-studio.listen.fixed.txt` and `EVENING.md`: weak measures m.11, m.43, m.37, m.27, m.17, m.2. `LISTEN-studio.md` header: "Measures 23 and 26 still miss the sung class completely."

4. Mixed-class and attack-mode timing. `HANDOFF.md` status places those rejects "After that score", meaning the 82.4% score, and quotes "class 120 to 119" and "Bass match 87 to 84". `CLASS-mixed-downbeat.md` and `CLASS-attack-mode.md` scored the 81.1% score after `lift_other_unison`: class 120/148, Bass 87/148. `LOOP.md` records those rejects before `follow_downbeat_bass` and `follow_heard_bass_class`.

5. Listen MP3 identity. `HANDOFF.md` status: "The listen MP3 is the same audio as `passed-v2d.mp3`." `HANDOFF.md` and `EVENING.md` also name `passed-studio.mp3` as the listen file. `passed-studio.mp3` mtime is 21:58 and matches `passed-octave.mp3`.

6. Page-card leaps and note counts. `HANDOFF.md` table: v2 notes 1205, leaps of a 6th+ 6.3%, outside the key 1.5%. `PAGE-studio.md`: 1205 notes, leaps 5.5%. `passed-octave.convert.log`: notes 1199, leaps of a 6th+ 1.2%, outside the key 1.3%, all parts 90.3%, together 89.7%. `HANDOFF.md` 18:32 card: 1209 notes, leaps 5.2%, together 89.7%.

7. `LEAP-14.md` versus later logs. `LEAP-14.md` verdict: "**KEEP.** ... real leaps fell 14 to 13" and "`v2.py` was not edited. The MP3 was not reconverted." `LOOP.md`: "Remaining 14 leaps on the join-helper score: NO RULE. No Basic Pitch-preserving rewrite drops a leap. Report: `LEAP-14.md`." `LEAP-14-match.md`: "The earlier `leap_prev_source_probe` rewrite of Baritone 142.5 was not adopted."

8. `LEAP-14-bass.md` versus later recheck. `LEAP-14-bass.md`: "**KEEP candidate.** ... drops song leaps 14 to 12". `LEAP-heard-source.md` and `LOOP.md`: NOT ADOPTED on the 82.4% score because Basic Pitch still prefers the written Baritone pitches.

9. `LEAP-loud-hold.md` versus `LOOP.md`. Report: "`v2.py` was not edited." `LOOP.md`: "Engine `hold_loud_leap` now runs after `reassign_explained_bass`. Reconverted `passed-leap`".

10. `BASS-miss.md` versus `LOOP.md`. Report: "**KEEP.** Do not put it in the engine in this pass". `LOOP.md`: "Bass explained-unison wide-leap reassignment: KEPT" and later reconverted.

11. `CLASS-bass-octave.md` header versus verdict. Header: "Engine not edited yet. MP3 not reconverted." Verdict: "**KEEP.** Engine `follow_heard_bass_class` now runs". `LOOP.md`: reconverted `passed-octave`, 1199 notes, promoted to `passed-studio`.

12. Listen lag and chroma. `LISTEN-studio.md` header: "lag -49, chroma 0.825" on the 19:40 score. `CHROMA-measure.md`: lag -49, chroma 0.825. `LEAP-15.md`: "Listen class stayed 79.1%, lag -50, chroma 0.824." Current `passed-studio.listen.fixed.txt`: "lag -50 frames, chroma 0.824".

13. `CLASS-32-repair.md` internal scores. First hymn score: frames 94.05 to 93.78. After the Hz-cache fix: frames stayed 94.05. The report's final verdict is KEEP.

14. `ADJUST-pipeline.md` versus later pipeline claims. Report: current score 1209 notes, class 77.0%; "Until those pass, this pipeline is not implemented." `HANDOFF.md`: "`shape-note` now runs `pipeline.py`" and "`test_adjust.py` passed on the 18:32 score." Current score is 1199 notes.

15. `LYRICS-engines.md` body versus its correction. Body: "the Whisper weights are not finished" and "No transcript." Correction 19:15: base blob 145217532 bytes, 218 words.

16. `EVENING.md` versus current `LOOP.md` gates. `EVENING.md`: "`LOOP.md` still opens with the older gates: frames at or above 93.0, and leaps must fall." `LOOP.md` 22:08 gates: "Held-out hymn frames stay at or above 94.05" and "The older floor of held-out frames 93.0 is no longer enough."

17. `HANDOFF.md` "Where things stand" now says "The table below is the older 18:32 card. Do not use it as the current score." The table still lists v2 notes 1205 and leaps 6.3%. The convert log for the current score lists 1199 notes and leaps 1.2%.

18. Disk free. `UPSTREAM-studio.md` and `LYRICS-engines.md`: 15G free. `EVENING.md` and `HANDOFF.md` Next: about 12G free at 22:05.

19. `G-miss.md` versus later class reports. `G-miss.md`: beats 40 and 126 "still miss sung class G". `CLASS-remain-818.md` and `CLASS-remain-824.md`: those beats hear whole-beat G while the downbeat half-beat class F# is already written.

20. `HANDOFF.md` status still says "Logan has not listened." `EVENING.md` says "Logan has not been asked to treat the current render as matching the song." Those two sentences are not the same claim.

21. Bass match definitions. `BASS-studio.md` Bass match 84/148 = 56.8% on the early studio score. `HANDOFF.md` 18:32: Bass match 57.4%. Current reports: Bass 90/148. Listen file also reports Bass closest 54.1% and Bass within 1.5 60.8%. These are different scores and, in the listen file, different Bass measures.

22. Lyric word count versus lyric tags. `HANDOFF.md` status and `LOOP.md`: "218 of 218 words". `EVENING.md` 22:10: "218/218 words on the promoted score. 203 `<lyric>` tags, because 13 notes carry two or more words." Counted on `passed-studio.lyrics.musicxml`: 203 `<lyric>` tags. `HANDOFF.md` later status still says "203 of 218 words on 188 Lead notes" and "Fifteen chorus words stay unplaced".

23. Status clocks. `HANDOFF.md` status 22:10 and `EVENING.md` status 22:10. `LOOP.md` status line still says "Status (2026-12-24, 22:08)" even though the file mtime is 22:10 and the last entry is the 22:10 peak-cover NO RULE.

24. Peak-cover CANDIDATE versus NO RULE. `BP-peak-cover.md`: the probe "printed 99 such moves and 65 that kept clash 4.5, Bass at least 90/148, class at least 122/148, and its leap test. Verdict printed: CANDIDATE." The same report then says "**NO RULE.**" `LOOP.md` and `EVENING.md` record NO RULE and not adopted.

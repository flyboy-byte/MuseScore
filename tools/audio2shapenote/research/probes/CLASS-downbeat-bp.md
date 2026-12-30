# Downbeat-half Basic Pitch class repair

Date: 2026-12-24. Frozen before scoring. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `join_leap_helper`, 1197 notes. Whole-beat class 117/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05.

`CLASS-downbeat-repair.md` found no rewrite of the 14 real downbeat misses that drops a real leap. That report stopped at NO RULE because a class-only gain that leaves leaps unchanged is not adopted. This freeze measures a different question: whether a downbeat-half rewrite, gated on the pitch heard at the attack, can put that class on the page without dropping held-out frames.

## What the downbeat half hears

Downbeat class is the rounded pyin median on `[beat_seconds[i], midpoint)`. Basic Pitch is the mean note activation on that same half. Song pyin is `passed-studio.pyin.npz`, already MIDI. Listen chroma lag is not applied.

On the 14 real downbeat misses, a legal one-part rewrite keeps or raises downbeat-half Basic Pitch on these candidates:

| Beat | Rewrite | Half BP | Same whole-beat class | In E major | Note |
|---:|---|---|---|---|---|
| 68 | Baritone C#4 to A3 | 0.120 to 0.128 | no, whole beat hears G | yes | weak |
| 68 | Bass F#2 to A2 | 0.279 to 0.345 | no | yes | Bass already matches whole-beat pyin within 1.5 |
| 85 | Baritone E3 to G#3 | 0.108 to 0.113 | yes | yes | both below 0.25 |
| 91 | Baritone A3 to F#3 | 0.312 to 0.378 | yes | yes | measure 23 |
| 104 | Tenor B4 to E4 | 0.437 to 0.441 | yes | yes | measure 26 |
| 125 | Bass E2 to D2 | 0.102 to 0.144 | yes | no | off-key, below 0.25 |
| 154 | Baritone C#4 to A3 | 0.119 to 0.128 | no, whole beat hears G | yes | weak |
| 154 | Bass F#2 to A2 | 0.252 to 0.356 | no | yes | Bass already matches whole-beat pyin within 1.5 |

Beat 91 Bass A2 to F#2 loses Basic Pitch, 0.420 to 0.101, and is not a candidate. Beat 104 Lead B3 to E4 loses Basic Pitch, 0.541 to 0.441.

Basic Pitch contour on the same downbeat halves does not recover a class the note head missed. Contour at or above 0.25 on 5 of 14, note head on 7 of 14. Contour is not used in the repair.

## Frozen repair

On a heard beat, take the downbeat half-beat pyin class. Fire only when all of these hold:

- that class is missing from the chord at slot `beat*2`
- the whole-beat pyin class is the same class
- the class is in the key
- one sounding part can move on that downbeat slot onto an in-range pitch of that class
- the move rewrites only the downbeat slot
- every changed slot keeps high-to-low SATB order and `v2.is_chord`
- the move creates no new real leap on that part
- downbeat-half Basic Pitch of the new pitch is at least the written pitch, and at least 0.25
- Bass is not moved when the written Bass pitch already matches the whole-beat pyin median within 1.5 semitones
- real leaps do not rise
- Bass match does not fall

Prefer the largest Basic Pitch gain, then the smallest semitone move, then the earlier part. Repeat while a fire remains.

This rule does not require real leaps to fall. It is scored against held-out frames, clash, Bass match, and whether the downbeat class enters the chord. A leap-only gate is not the listen check for measures 23 and 26.

Gates for keeping the measurement: held-out frames >= 94.05, song clash <= 4.5, Bass >= 87/148, whole-beat class >= 117/148, real leaps not above 14. Hymn decode is `rank3_cover_probe.decode_current`. Hymn pyin is `rank3_cover_probe.load_pyin`. Hymn Basic Pitch is `dev_leap_check.activations`. Song Basic Pitch is `v2-cache.npz`.

Probe: `class_downbeat_bp_probe.py`.

## Result

Scored after the freeze. Re-run matched.

```
HOLDOUT frames 94.05->94.05 part 90.31->90.31 clash 2.60->2.60 leaps 2.75->2.75 moved 0
SONG clash 4.5->4.5 leaps 14->14 Bass 87/148->87/148 class 117/148->119/148 down 118/140->120/140 notes 1197->1197 moved 2
  beat 91 Baritone A3->F#3 BP 0.312->0.378
  beat 104 Tenor B4->E4 BP 0.437->0.441
```

## Verdict

**KEPT.** Hymns did not move. The two fires are the measure 23 and measure 26 downbeats, where the page had missed the sung class completely. Real leaps stayed 14. The earlier leap-fall gate was not applied to this repair, because the listen check on those measures is the missing class, and the rewrite does not raise the leap count. Reconverted and promoted. Listen class 80.4%. Measures 23 and 26 left the disagreement list. The score still does not match the recording.

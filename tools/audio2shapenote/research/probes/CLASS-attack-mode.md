# Downbeat rewrite onto the attack mode

Date: 2026-12-24 21:32. Frozen before scoring. Scored REJECT. Engine not edited. MP3 not reconverted.

Score: `passed-studio.json` after `lift_other_unison`, 1197 notes. Class 120/148. Bass 87/148. Real leaps 14. Clash 4.5. Held-out frames baseline 94.05. Listen class 81.1%.

## Why the median missed these attacks

On beats 68, 154, and 178 the downbeat half starts near MIDI 47, class B, for 7 frames, then slides through A toward F#. The half-beat median is about 45.4, class A, and the whole-beat median is about 43.1, class G. The page writes Bass F#2 on the downbeat. Downbeat-half Basic Pitch of B2 is 0.358, 0.377, and 0.366, above the written F#2. Vocal CQT on those halves has B2 above F#2. A#2 is the loudest neighboring bin.

`CLASS-mixed-downbeat.md` already rejected writing beat 121's attack class, because that rewrite removed the whole-beat class G# from the downbeat chord and class fell 120 to 119.

## Frozen repair

On a downbeat half-beat with at least 4 voiced pyin frames:

- the mode class of the half equals the mode class of the first 4 voiced frames
- that mode class occurs on at least 4 frames
- the class is missing from the downbeat chord and is in the key
- one sounding part can move on that downbeat slot onto an in-range pitch of that class
- the move rewrites only the downbeat slot
- SATB order and `v2.is_chord` hold
- no new real leap
- downbeat-half Basic Pitch of the new pitch is at least the written pitch and at least 0.25
- if the whole-beat median class is already in the downbeat chord, the rewrite must leave that class in the chord
- Bass stays put when the written Bass already matches the downbeat-half median within 1.5 semitones
- real leaps do not rise

Prefer largest Basic Pitch gain, then smallest semitone move, then earlier part, then earlier beat. Repeat while a fire remains.

The Bass guard uses the downbeat-half median, because these attacks are the start of a slide and the whole-beat median is not the pitch at the attack. Whole-beat Bass match is still reported. Adoption still requires whole-beat Bass match not to fall.

Gates: held-out frames >= 94.05, clash <= 4.5, Bass >= 87/148, class >= 120/148, real leaps <= 14. Hymn decode is `rank3_cover_probe.decode_current`, which includes `lift_other_unison`. Hymn pyin is `rank3_cover_probe.load_pyin`.

Probe: `class_attack_mode_probe.py`.

## Score

Held-out frames stayed 94.05 and hymns did not move. Song clash stayed 4.5, leaps stayed 14, class stayed 120/148. The repair fired on three Bass downbeats: beat 68 F#2 to B2, beat 154 F#2 to B2, beat 178 F#2 to B2. Whole-beat Bass match fell 87/148 to 84/148.

**REJECT.** The Bass gate failed. Those three downbeats start near B2 and the written F#2 matches the whole-beat median only because that median sits near G. The attack rewrite is not adopted while Bass match is scored on the whole-beat median.

Log: `class-attack-mode.log`.

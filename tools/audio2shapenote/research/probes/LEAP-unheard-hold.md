# Unheard-destination leap hold

Date: 2026-12-24. Probe only. Engine not edited. Score is the leap-hold reconversion, real leaps 22.

Probe: `leap_unheard_hold_probe.py`

Hold a real leap when the destination class is neither the tracked sung class nor the loudest vocal CQT class. Order and chord must survive. The hold must not create a new real leap into the next same-part note. Bass is left alone when the destination already matches pyin within 1.5 semitones.

| | Before | After |
|---|---:|---:|
| Held-out frames | 94.05 | 94.01 |
| Held-out part F1 | 90.31 | 90.26 |
| Song class | 116/148 | 116/148 |
| Clash | 4.5 | 4.5 |
| Real leaps | 22 | 19 |
| Bass | 87/148 | 88/148 |
| Hymn notes held | | 1 |
| Song notes held | | 3 |

Song holds: Bass beat 42.5 A2 back from G3, Bass beat 89.0 E2 back from C#3, Bass beat 150.0 F#2 back from D3. The 150.0 hold moves Bass closer to the tracked pitch, so Bass match rises.

Hymn hold: Whiter Than Snow Bass beat 27.0 A3 back from C#3. That one note drops the hymn from frames 97.90 to 97.60, and held-out frames fall 94.05 to 94.01.

Re-run after hymn pyin caches were converted from Hz to MIDI: Whiter Than Snow still holds Bass beat 27.0 A3 back from C#3, and that beat's tracked class is A. Held-out frames still fall 94.05 to 94.01. Song numbers are unchanged.

**REJECT.** Song leaps fall and Bass match rises, but held-out frames fall below 94.05.

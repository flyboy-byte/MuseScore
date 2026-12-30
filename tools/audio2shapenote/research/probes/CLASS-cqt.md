# CLASS-cqt: class misses against vocal CQT

Date: 2026-12-24. Measurement only. Engine not edited. Score is the 19:40 reconversion.

Heard beat: median voiced pyin MIDI on the beat window. Class miss: that class is absent from the written chord at the beat start. Current cover: 116/148.

Vocal CQT is `vocals.cqt.npz`, bin 0 = MIDI 36. Class loudness is the loudest octave of that class in the beat window.

| | Count |
|---|---:|
| Class misses | 32 |
| A written class is at least 1.4 times louder than the sung class | 9 |
| Loudest CQT class is already written | 13 |
| Loudest CQT class equals the sung class | 6 |

The 6 beats where the loudest class is the sung class: 31, 44, 59, 130, 145, 169. Beats 59, 145, and 169 write F#4 C#4 A3 A2 while B is the loudest class.

Beat 91 hears F# and writes C# and A. A2 is about 22 times louder than F#2, and the loudest class is C#. That miss is a tracker reading, and moving Bass onto F#2 is not supported.

A cover that fires only on the 6 loudest-class misses is measured in `CQT-loud-cover.md`. It was not adopted.

# CHROMA-measure: Passed All Sorrow harmony vs listen chroma

Date: 2026-12-24. Probe only. Engine not edited. MP3 not reconverted. Model search not rerun.

Probe: `lab/out/audio-import-run/chroma_measure_probe.py`  
Score: `passed-studio.json` (reconverted 2026-12-24 19:40, E major, 78 BPM, 4/4, pickup 1, male quartet, 1197 notes)  
Listen report: `passed-studio.listen.fixed.txt`  
Audio: `vocals.wav` vs `passed-studio.mp3`, same as `listen.py --vocals`. Mix lag is a check only.

## Method

`listen.py` chroma uses `chroma_cqt` hop 512 at 22050 Hz. Alignment search is the same `align()` over lags −200..200. Recomputed lag is **−49 frames**, chroma **0.825**, matching the listen report. Mix vs score lag is −50, chroma 0.818. That lag lines score audio up with the recording lead-in (about 1.14 s). Vocal pitch is the median voiced pyin MIDI on recording `beat_seconds`, with no lag. The 17:07 pyin cache matches a fresh pyin of the 19:42 `vocals.wav`.

Listen measure chroma is the mean of **beat-start frames** on heard beats. That is how measure 19 reads **0.547**. This probe also averages chroma over each beat window `[beat_seconds[i], beat_seconds[i+1])` at the same lag. Window chroma is the harmony check. Beat-start chroma is the listen-report number.

A written chord is legal in E major when every pitch class is in `{E, F#, G#, A, B, C#, D#}` and the set is a triad, seventh, or one of the rare chord shapes already used by the engine. Sung class cover is the share of heard beats whose pyin class is in the written chord.

Current song: sung class in chord **116/148 = 78.4%**. Bass match 87/148, real leaps 24, clash 4.5 are the frozen song numbers; this probe did not rescore them.

## Measure table

Chroma is listen-style beat-start mean on heard beats (all beats if none are heard). Window is the beat-window mean at lag −49. Rec peaks are window-mean vocal chroma. Cover is sung class in the written chord.

| m | t | chroma | window | cover | written pcs | rec window peaks |
|---:|---:|---:|---:|---:|---|---|
| 0 | 1.29 | 0.804 | 0.976 | — | E G# B | E B G# D# |
| 1 | 2.06 | 0.794 | 0.965 | 100% | C# E F# G# A B | G# E B F# |
| 2 | 5.13 | 0.933 | 0.980 | 50% | C# E F# G# A B | E G# B F# |
| 3 | 8.21 | 0.837 | 0.952 | 100% | E F# G# A B | E G# B F# |
| 4 | 11.29 | 0.811 | 0.973 | 100% | D# E F# G# B | B F# D# E |
| 5 | 14.37 | 0.772 | 0.907 | 100% | C# E F# G# B | E G# F# B |
| 6 | 17.44 | 0.866 | 0.959 | 100% | C# E G# A B | E B A G# |
| 7 | 20.52 | 0.770 | 0.896 | 100% | E F# G# A B | E G# B F# |
| 8 | 23.60 | 0.797 | 0.928 | 67% | E G# B | E B G# F# |
| 9 | 26.67 | 0.879 | 0.906 | 75% | C# E F# G# A B | E B G# C# |
| 10 | 29.75 | 0.890 | 0.888 | 33% | C# E F# G# A B | E G# A F# |
| 11 | 32.83 | 0.767 | 0.858 | 33% | C# E F# G A | G C# G# E |
| 12 | 35.90 | 0.757 | 0.841 | 100% | E G# B | E B D# G# |
| 13 | 38.98 | 0.729 | 0.831 | 100% | C# D# E F# G# B | E F# G# D# |
| 14 | 42.06 | 0.727 | 0.937 | 75% | D# F# G# B | B F# D# A# |
| 15 | 45.13 | 0.848 | 0.875 | 75% | C# E F# G# A B | E B G# F# |
| 16 | 48.21 | 0.831 | 0.942 | 67% | D E F# G# A B | E G# F# A |
| 17 | 51.29 | 0.834 | 0.889 | 50% | C# E F# G# A | A E G B |
| 18 | 54.37 | 0.811 | 0.956 | 100% | E G# B | E B G# D# |
| 19 | 57.44 | 0.547 | 0.907 | 100% | C# E G# B | G# E B F# |
| 20 | 60.52 | 0.745 | 0.849 | 67% | C# D E G# A B | E C# A B |
| 21 | 63.60 | 0.870 | 0.927 | 100% | C# E G# B | E G# B D# |
| 22 | 66.67 | 0.772 | 0.912 | 75% | E G# B | E G# B D# |
| 23 | 69.75 | 0.750 | 0.954 | 0% | C# E F# G# A B | E A G# B |
| 24 | 72.83 | 0.837 | 0.958 | 67% | E G# B | E B G# F# |
| 25 | 75.90 | 0.840 | 0.904 | 100% | D# E F# A B | B F# E C# |
| 26 | 78.98 | 0.905 | 0.945 | 0% | E F# G# B | B E G# D# |
| 27 | 82.06 | 0.845 | 0.979 | 33% | C# E F# G# A B | G# B E A |
| 28 | 85.14 | 0.727 | 0.923 | 100% | E G# B | B E G# D# |
| 29 | 88.21 | 0.815 | 0.972 | 100% | C# E G# A B | B E G# F# |
| 30 | 91.29 | 0.834 | 0.865 | 75% | C# E G# B | E B G# F# |
| 31 | 94.37 | 0.846 | 0.907 | 100% | C# E G# B | E G# B F# |
| 32 | 97.44 | 0.829 | 0.900 | 33% | C# E F# A | A D G# G |
| 33 | 100.52 | 0.800 | 0.814 | 75% | C# E G# A B | E G B A |
| 34 | 103.60 | 0.744 | 0.873 | 100% | E G# B | E B D# G# |
| 35 | 106.67 | 0.617 | 0.935 | 100% | C# D# E F# B | F# B E C# |
| 36 | 109.75 | 0.800 | 0.873 | 100% | C# D# E F# G# B | B E F# D# |
| 37 | 112.83 | 0.847 | 0.901 | 33% | C# E F# G# A B | E G# B D# |
| 38 | 115.90 | 0.862 | 0.936 | 75% | C# D E F# G# A | A G# E D |
| 39 | 118.98 | 0.808 | 0.909 | 75% | C# E F# G# A B | B E G A |
| 40 | 122.06 | 0.646 | 0.935 | 100% | E G# B | E B G# D# |
| 41 | 125.14 | 0.871 | 0.898 | 100% | C# E G# B | E B G# F# |
| 42 | 128.21 | 0.877 | 0.883 | 75% | C# E G# B | E B G# F |
| 43 | 131.29 | 0.842 | 0.891 | 33% | C# E F# G# A B | E G# B F# |
| 44 | 134.37 | 0.766 | 0.900 | 75% | D E F# A | A E G# F# |
| 45 | 137.44 | 0.826 | 0.898 | 75% | C# E F# G# A B | E B G F# |
| 46 | 140.52 | 0.743 | 0.922 | 100% | E G# B | E B G# D# |
| 47 | 143.60 | 0.689 | 0.855 | 100% | C# D E G# B | E B G# A |
| 48 | 146.67 | 0.835 | 0.907 | 100% | C# E G# A B | E C# G# B |
| 49 | 149.75 | 0.890 | 0.907 | 100% | E G# B | E G# B D# |

Measures with listen chroma below 0.80: **1, 5, 7, 8, 11, 12, 13, 14, 19, 20, 22, 23, 28, 34, 35, 40, 44, 46, 47** (19 measures).

Of those, sung class cover is at least 50% on **17** measures: **1, 5, 7, 8, 12, 13, 14, 19, 20, 22, 28, 34, 35, 40, 44, 46, 47**. Measures 11 (cover 33%) and 23 (cover 0%) are low chroma and also class misses.

Every one of those 19 measures has window chroma **at least 0.831**. No measure in the song has window chroma below 0.80. The lowest window values among the 17 hidden measures are m.13 **0.831**, m.12 **0.841**, m.20 **0.849**, m.47 **0.855**.

## Measure 19

Listen report: sung_missing **0.0**, chroma **0.547**, heard `E E E`, written `B3,E4,G#3,G#4 | C#4,E3,G#4 | B3,E4,G#3`. This probe reproduces chroma **0.547** on heard beats 74–76.

| beat | t | heard pyin | chroma start | chroma window | written | legal in E | rec start peaks | rec window peaks |
|---:|---:|---|---:|---:|---|---|---|---|
| 73 | 57.44 | — | 0.565 | 0.871 | B3,E4,G#3 (E G# B) | yes | A# F G# C# | G# B E D# |
| 74 | 58.21 | E | 0.525 | 0.965 | B3,E4,G#3,G#4 (E G# B) | yes | F# A# A D | B E G# D# |
| 75 | 58.98 | E | 0.675 | 0.870 | C#4,E3,G#4 (C# E G#) | yes | G# E D# B | E G# D# B |
| 76 | 59.75 | E | 0.440 | 0.886 | B3,E4,G#3 (E G# B) | yes | F# C# A D | F# B A G# |

Window recording chroma for the measure peaks on **G# 0.135, E 0.129, B 0.126, F# 0.091**. The page writes **C# E G# B**. Score-render beat-start peaks are E B G# C#, the written classes. Mix beat-start chroma is 0.659, still low, so the dip is not a vocal-stem-only fluke. Window chroma is **0.907**.

Beat-start recording chroma is smeared. Beat 74 peaks F# A# A D; written G# is rank 9, share 0.059. Beat 76 peaks F# C# A D; written B is rank 12, share 0.039. Those same beats, averaged over the window, put B E G# on top (beat 74 shares B 0.170, E 0.164, G# 0.134) and keep window chroma 0.965 and 0.886.

A local lag sweep on measure 19 beat-start frames peaks at lag **−29**, chroma **0.759**, still below 0.80. Lag −49 stays the song-wide alignment. Shifting the lag does not turn 0.547 into a harmony match; averaging the beat does.

Beat 75 writes C# E G#, a legal vi chord. Window rec peaks E G# D# B; C# share is 0.083, rank 5. That class is weaker than the tonic triad, and window chroma is still 0.870. Beat 76 window rec has F# and A above E (E share 0.080, rank 6) while B and G# stay in the top four. Those are neighbour classes on a moving line, and the written E G# B remain present.

### Verdict

**Measure 19 is an alignment/render sampling artifact.** The 0.547 is listen.py’s beat-start chroma, not missing written harmony. Written classes E, G#, and B are the window recording peaks (G# 0.135, E 0.129, B 0.126). Window chroma at lag −49 is **0.907**. The written chords are legal in E major. The class metric is right that E is in the chord; the listen chroma number is the one that disagrees.

## Other measures with listen chroma below 0.80

Same beat table: heard pyin class, written chord, recording chroma top classes at the beat-start frame (the listen sample), and whether the written chord is legal in E major.

### Measure 1

Listen chroma **0.794**, window **0.965**, sung class cover **100%**. Written pcs C# E F# G# A B. Beat-start rec peaks F# G# B F. Window rec peaks G# E B F#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 1 | 2.06 | — | — | 0.801 | 0.943 | B3,E2,G#3 (E G# B) | yes | E C# C A |
| 2 | 2.83 | — | — | 0.714 | 0.893 | B3,E2,E4,G#3 (E G# B) | yes | F# G# F B |
| 3 | 3.60 | — | — | 0.893 | 0.955 | A3,C#4,E2 (C# E A) | yes | D# B G# C |
| 4 | 4.37 | E | yes | 0.794 | 0.965 | A3,E4,F#2,F#3 (E F# A) | yes | F# F G# B |

### Measure 5

Listen chroma **0.772**, window **0.907**, sung class cover **100%**. Written pcs C# E F# G# B. Beat-start rec peaks F# E F D#. Window rec peaks E G# F# B.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 17 | 14.37 | — | — | 0.777 | 0.916 | B3,E2,E3,G#3 (E G# B) | yes | E F# D A |
| 18 | 15.13 | E | yes | 0.651 | 0.883 | B3,E2,E4,G#3 (E G# B) | yes | D# F# F E |
| 19 | 15.90 | E | yes | 0.894 | 0.931 | E2,E4,G#3 (E G#) | yes | G# B G D# |
| 20 | 16.67 | — | — | 0.701 | 0.927 | C#4,F#2,F#3 (C# F#) | yes | F# F A E |

### Measure 7

Listen chroma **0.770**, window **0.896**, sung class cover **100%**. Written pcs E F# G# A B. Beat-start rec peaks F# G# A B. Window rec peaks E G# B F#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 25 | 20.52 | E | yes | 0.812 | 0.861 | B3,E2,G#3 (E G# B) | yes | G# F# D F |
| 26 | 21.29 | E | yes | 0.729 | 0.931 | B3,E2,E4,G#3 (E G# B) | yes | B F# A D |
| 27 | 22.06 | — | — | 0.905 | 0.966 | A3,B3,E2,F#3 (E F# A B) | no | G# D# B C |
| 28 | 22.83 | — | — | 0.708 | 0.946 | B2,B3,G#3 (G# B) | yes | C# A F# D |

### Measure 8

Listen chroma **0.797**, window **0.928**, sung class cover **67%**. Written pcs E G# B. Beat-start rec peaks E G# F# G. Window rec peaks E B G# F#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 29 | 23.60 | E | yes | 0.916 | 0.956 | B2,E3,G#3 (E G# B) | yes | C C# G G# |
| 30 | 24.37 | — | — | 0.902 | 0.954 | E2,E3,G#3 (E G#) | yes | E B G# F# |
| 31 | 25.14 | F# | no | 0.861 | 0.871 | E2,E3,G#3 (E G#) | yes | E F D# G# |
| 32 | 25.90 | B | yes | 0.614 | 0.957 | B2,G#2 (G# B) | yes | F# G G# C# |

### Measure 11

Listen chroma **0.767**, window **0.858**, sung class cover **33%**. Written pcs C# E F# G A. Beat-start rec peaks G G# C# D. Window rec peaks G C# G# E.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 41 | 32.83 | A | yes | 0.734 | 0.915 | A2,A3,F#4 (F# A) | yes | G# G A F# |
| 42 | 33.60 | — | — | 0.942 | 0.946 | C#4,E4,G3 (C# E G) | no | G C# D E |
| 43 | 34.37 | A | no | 0.678 | 0.865 | C#3,C#4,E4 (C# E) | yes | F# D C# D# |
| 44 | 35.13 | G# | no | 0.890 | 0.793 | A2,A3,E4 (E A) | yes | A B A# G |

### Measure 12

Listen chroma **0.757**, window **0.841**, sung class cover **100%**. Written pcs E G# B. Beat-start rec peaks E D# B G#. Window rec peaks E B D# G#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 45 | 35.90 | E | yes | 0.683 | 0.779 | B3,E2,E3,G#4 (E G# B) | yes | E F G# F# |
| 46 | 36.67 | E | yes | 0.839 | 0.835 | B3,E2,E3,G#4 (E G# B) | yes | E B G# D# |
| 47 | 37.44 | E | yes | 0.874 | 0.916 | B3,E2,E4,G#3 (E G# B) | yes | E G# B D# |
| 48 | 38.21 | E | yes | 0.631 | 0.833 | B3,E2,E3,E4 (E B) | yes | D D# C# E |

### Measure 13

Listen chroma **0.729**, window **0.831**, sung class cover **100%**. Written pcs C# D# E F# G# B. Beat-start rec peaks E F# A G#. Window rec peaks E F# G# D#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 49 | 38.98 | E | yes | 0.675 | 0.796 | B3,E2,E3,E4 (E B) | yes | E A D# D |
| 50 | 39.75 | E | yes | 0.782 | 0.866 | B3,E2,G#4 (E G# B) | yes | F# E B D |
| 51 | 40.52 | — | — | 0.706 | 0.872 | C#4,E2,F#3,F#4 (C# E F#) | yes | G# A# E A |
| 52 | 41.29 | — | — | 0.774 | 0.919 | B3,D#4,F#2,F#3 (D# F# B) | yes | E C# F# F |

### Measure 14

Listen chroma **0.727**, window **0.937**, sung class cover **75%**. Written pcs D# F# G# B. Beat-start rec peaks B F# E C#. Window rec peaks B F# D# A#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 53 | 42.06 | B | yes | 0.648 | 0.971 | B2,B3,D#4,F#3 (D# F# B) | yes | A A# D# C# |
| 54 | 42.83 | B | yes | 0.576 | 0.897 | B2,D#4,F#3,F#4 (D# F# B) | yes | B F# E C# |
| 55 | 43.60 | F | no | 0.900 | 0.932 | B2,B3,D#4,F#3 (D# F# B) | yes | B F# A# C# |
| 56 | 44.37 | B | yes | 0.784 | 0.947 | B3,F#3,G#2,G#3 (F# G# B) | yes | F E G# G |

### Measure 20

Listen chroma **0.745**, window **0.849**, sung class cover **67%**. Written pcs C# D E G# A B. Beat-start rec peaks E A B C#. Window rec peaks E C# A B.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 77 | 60.52 | E | yes | 0.801 | 0.876 | B3,E3,E4,G#3 (E G# B) | yes | G# E B A |
| 78 | 61.29 | E | yes | 0.736 | 0.826 | B3,D4,E2 (D E B) | no | D E B A |
| 79 | 62.06 | A | no | 0.697 | 0.844 | C#4,E2,E4 (C# E) | yes | E A C C# |
| 80 | 62.83 | — | — | 0.866 | 0.845 | A3,C#4,E2,E4 (C# E A) | yes | E C# A B |

### Measure 22

Listen chroma **0.772**, window **0.912**, sung class cover **75%**. Written pcs E G# B. Beat-start rec peaks E B G# F#. Window rec peaks E G# B D#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 85 | 66.67 | G# | no | 0.882 | 0.861 | E2,E3 (E) | yes | G# E B D# |
| 86 | 67.44 | E | yes | 0.821 | 0.963 | B2,E3,G#3 (E G# B) | yes | D# B D E |
| 87 | 68.21 | E | yes | 0.684 | 0.871 | B3,E2,G#3 (E G# B) | yes | F# G A D |
| 88 | 68.98 | E | yes | 0.700 | 0.955 | B3,E2,E4,G#3 (E G# B) | yes | A# B C# F# |

### Measure 23

Listen chroma **0.750**, window **0.954**, sung class cover **0%**. Written pcs C# E F# G# A B. Beat-start rec peaks B F# E C. Window rec peaks E A G# B.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 89 | 69.75 | — | — | 0.812 | 0.933 | A3,C#3,E4 (C# E A) | yes | D# G# F# E |
| 90 | 70.52 | — | — | 0.907 | 0.900 | A3,B3,C#3,F#3 (C# F# A B) | no | F# C# B A |
| 91 | 71.29 | F# | no | 0.750 | 0.954 | A2,A3,C#4 (C# A) | yes | B D A G |
| 92 | 72.06 | — | — | 0.880 | 0.935 | B3,E3,G#2,G#3 (E G# B) | yes | C E G# A |

### Measure 28

Listen chroma **0.727**, window **0.923**, sung class cover **100%**. Written pcs E G# B. Beat-start rec peaks F# E C# D. Window rec peaks B E G# D#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 109 | 85.14 | B | yes | 0.832 | 0.947 | B2,E3,G#3 (E G# B) | yes | E B A D# |
| 110 | 85.90 | E | yes | 0.843 | 0.967 | B3,E3,G#3 (E G# B) | yes | C# B F# D |
| 111 | 86.67 | E | yes | 0.593 | 0.864 | B3,E3,G#3 (E G# B) | yes | F# D C# E |
| 112 | 87.44 | E | yes | 0.642 | 0.915 | B3,E4,G#3 (E G# B) | yes | G# C F D# |

### Measure 34

Listen chroma **0.744**, window **0.873**, sung class cover **100%**. Written pcs E G# B. Beat-start rec peaks E D D# B. Window rec peaks E B D# G#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 133 | 103.60 | E | yes | 0.864 | 0.890 | B3,E2,E4,G#3 (E G# B) | yes | E G# B D# |
| 134 | 104.37 | E | yes | 0.593 | 0.824 | B3,E3,E4 (E B) | yes | D D# C# E |
| 135 | 105.14 | — | — | 0.668 | 0.802 | B3,E2,E3,E4 (E B) | yes | E A D D# |
| 136 | 105.90 | E | yes | 0.774 | 0.904 | B3,E2,E3,G#4 (E G# B) | yes | F# E D B |

### Measure 35

Listen chroma **0.617**, window **0.935**, sung class cover **100%**. Written pcs C# D# E F# B. Beat-start rec peaks E B A F#. Window rec peaks F# B E C#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 137 | 106.67 | — | — | 0.714 | 0.878 | C#4,E2,F#3,F#4 (C# E F#) | yes | G# A# E A |
| 138 | 107.44 | — | — | 0.825 | 0.913 | B3,D#4,F#2,F#3 (D# F# B) | yes | E C# F# F |
| 139 | 108.21 | B | yes | 0.668 | 0.969 | B2,B3,D#4,F#3 (D# F# B) | yes | A A# D# C# |
| 140 | 108.98 | F# | yes | 0.565 | 0.901 | B2,D#4,F#3,F#4 (D# F# B) | yes | B F# E C# |

### Measure 40

Listen chroma **0.646**, window **0.935**, sung class cover **100%**. Written pcs E G# B. Beat-start rec peaks A# B E D. Window rec peaks E B G# D#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 157 | 122.06 | E | yes | 0.818 | 0.909 | B3,E2,E4 (E B) | yes | E B G# G |
| 158 | 122.83 | E | yes | 0.529 | 0.923 | B3,E3,E4 (E B) | yes | D# D A# E |
| 159 | 123.60 | — | — | 0.566 | 0.847 | B3,E2,E4 (E B) | yes | A# F G# C# |
| 160 | 124.37 | E | yes | 0.591 | 0.972 | B3,E2,E4,G#4 (E G# B) | yes | F# A# A D |

### Measure 44

Listen chroma **0.766**, window **0.900**, sung class cover **75%**. Written pcs D E F# A. Beat-start rec peaks E C# G# A. Window rec peaks A E G# F#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 173 | 134.37 | D | yes | 0.698 | 0.965 | A3,D4,E2,F#4 (D E F# A) | no | E C# G# D# |
| 174 | 135.13 | G | no | 0.871 | 0.786 | A3,D4,F#2,F#4 (D F# A) | no | F# A D C# |
| 175 | 135.90 | A | yes | 0.556 | 0.924 | A2,A3,E4 (E A) | yes | G# G A A# |
| 176 | 136.67 | A | yes | 0.940 | 0.926 | A2,A3,E4 (E A) | yes | A C# E G# |

### Measure 46

Listen chroma **0.743**, window **0.922**, sung class cover **100%**. Written pcs E G# B. Beat-start rec peaks E A# D D#. Window rec peaks E B G# D#.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 181 | 140.52 | E | yes | 0.933 | 0.949 | B3,E2,E4 (E B) | yes | E B G G# |
| 182 | 141.29 | E | yes | 0.601 | 0.953 | E2,E3,E4 (E) | yes | D# D A# E |
| 183 | 142.06 | E | yes | 0.739 | 0.852 | B3,E2,E4,G#3 (E G# B) | yes | E A# F G# |
| 184 | 142.83 | E | yes | 0.700 | 0.936 | B3,E2,E4,G#4 (E G# B) | yes | F# E A# A |

### Measure 47

Listen chroma **0.689**, window **0.855**, sung class cover **100%**. Written pcs C# D E G# B. Beat-start rec peaks E B G# D. Window rec peaks E B G# A.

| beat | t | heard pyin | in chord | chroma | window | written | legal in E | rec start peaks |
|---:|---:|---|---|---:|---:|---|---|---|
| 185 | 143.60 | E | yes | 0.642 | 0.831 | C#4,C#5,E2 (C# E) | yes | E G# D# B |
| 186 | 144.37 | E | yes | 0.437 | 0.898 | B3,E4,G#3 (E G# B) | yes | F# C# A D |
| 187 | 145.13 | E | yes | 0.779 | 0.809 | B3,E3,E4,G#3 (E G# B) | yes | E G# B A |
| 188 | 145.90 | E | yes | 0.899 | 0.881 | B3,D4,E3 (D E B) | no | E D B F# |

## Hidden count

**17 measures** have listen chroma below 0.80 while sung class cover is at least 50%. The class metric does not flag them. On this score that count is mostly the beat-start chroma sample: all 17 recover to window chroma ≥ 0.831, and measure 19 recovers to 0.907. They are not 17 confirmed harmony misses.

## Repair

No repair. The low listen chroma is not a repeated written-class error. Measure 19 writes the E-major tonic (and one vi beat) while the recording window chroma peaks on G# E B. Other low-chroma measures show the same start-frame smear, with window chroma still above 0.83. A frozen rewrite of written classes is not justified, and none was scored.

Hymn decode was not run. No keep is claimed.

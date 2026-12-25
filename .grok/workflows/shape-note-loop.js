/**
 * ---
 * name: shape-note-loop
 * description: Run one measured improvement cycle on the audio-to-shape-note engine and report whether the change stays
 * when_to_use: When a recording converts to a score that does not yet match the song, and the next engine change must be measured before it is kept
 * phase: Measure -- Score the current engine on held-out hymns and the test recording
 * phase: Change -- Try one untried decoder change and score it again
 * phase: Decide -- Keep the change only when the written gates pass
 * ---
 */

export default async function shapeNoteLoop(args) {
  const song = typeof args?.song === "string" && args.song.length > 0
    ? args.song
    : "/home/logan/projects/musescore/Doyle Lawson & Quicksilver - Passed All Sorrow - (original Kbps).mp3";

  const measured = await host.agent(
    `Work in /home/logan/projects/musescore. Read AGENTS.md, tools/audio2shapenote/GAPS.md, and tools/audio2shapenote/AUDIT-PROCEDURE.md.
If HANDOFF.md and tools/audio2shapenote/lab/out/audio-import-run/LOOP.md exist, read those too.
Remeasure the current v2 score. Do not edit engine files. Do not rerun the model search. Use AUDIO2SHAPENOTE_THREADS=4.
Report held-out hymn frames, song real-leap count, clash, Bass match, whole-beat class, and listen class.
The test recording is ${song}.
If a number cannot be measured, say which one and why.`,
    { label: "Measure/current-score" },
  ).wait();

  const changed = await host.agent(
    `Work in /home/logan/projects/musescore. Read tools/audio2shapenote/GAPS.md and tools/audio2shapenote/AUDIT-PROCEDURE.md.
Pick one decoder change that is not listed as rejected. Do not rerun the model search, do not train, do not commit.
Implement it only as a probe under tools/audio2shapenote/lab/out/audio-import-run/. Do not edit tools/audio2shapenote/v2.py.
Score the probe on held-out hymns and on Passed All Sorrow.
Reject it unless held-out frames stay at or above 94.05, song clash stays at or below 4.5, Bass match stays at or above 90/148, whole-beat class stays at or above 122/148, and the rewritten half-beat is not still preferred by Basic Pitch at the old pitch.
Real leaps must fall unless the rewrite puts the class heard at the attack onto the page.
Append the result to LOOP.md as KEPT, REJECTED, or NO RULE with the numbers.
If a confirmed finding is a lasting gap, add it to tools/audio2shapenote/GAPS.md.
Current measurement:
${measured.status === "completed" ? measured.text : "measurement failed: " + (measured.text || measured.status)}`,
    { label: "Change/one-probe" },
  ).wait();

  const decided = await host.agent(
    `Read tools/audio2shapenote/GAPS.md and, if it exists, tools/audio2shapenote/lab/out/audio-import-run/LOOP.md.
Say whether the latest probe was kept or rejected, quote the gate numbers, and name the next untried change.
Do not edit files. If there is no new result, say the cycle produced no decision.`,
    { label: "Decide/gate", readonly: true },
  ).wait();

  const parts = [
    measured.status === "completed" ? measured.text : `Measure failed: ${measured.text || measured.status}`,
    changed.status === "completed" ? changed.text : `Change failed: ${changed.text || changed.status}`,
    decided.status === "completed" ? decided.text : `Decide failed: ${decided.text || decided.status}`,
  ];
  return parts.join("\n\n");
}

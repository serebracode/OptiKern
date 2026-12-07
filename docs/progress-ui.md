# Live calculation progress in Glyphs

The modeless window shows a 0–100% bar, the named phase, current pair/total pair count, glyph names, an activity spinner and a separate elapsed-time label. The spinner and elapsed timer continue during subprocess operations even when a numeric step has not finished. The percentage reports accounted work, not an estimated duration. It is not animated forward by a timer.

The floating panel initially shows settings and proof text in a compact window.
The calculation/report section opens only after Calculate. The spinner is both
stopped and hidden at rest; a completed report remains visible. Target/text
changes or cancellation return to the compact state. Strength updates reuse
the frozen proof inputs and raw optima, check newly scaled placements in the
worker, and update the same native test tab. No calculation checkpoints are saved.

Preparation has named phase counters: a font snapshot (unknown amount, shown as an ellipsis), glyph inventory, then reference/pair rasterization. The percentage resets when the named preparation phase changes. Numerical calculation shows overall pair progress, including progress within the active pair. Each pair budgets two classifications per registered position (geometry and final evaluation/pruning) plus two final-placement validation slots and one final report-processing slot; rejected/pruned positions count as resolved work. Error pairs also resolve their slots and remain explicit errors in the final report. The numerical calculation bar reaches 100% only after the final report is processed.

The Glyphs preparation code runs as a cooperative main-thread generator with a 12 ms pump budget. It yields every 256 raster samples and every 64 glyphs, and returns to AppKit before native snapshot/path calls. Source masters are copied before rasterization; a static instance is interpolated once and retained. User edits during preparation cannot mix geometry versions. All Glyphs/AppKit object access stays on the main thread. Native full-instance interpolation, font copying and outline resolution are individual Glyphs API calls that cannot be interrupted internally; the phase/activity indication is shown before them. Native behavior still requires local Glyphs validation.

The numerical subprocess emits throttled JSON-line events over stdout. A Python I/O reader thread drains the pipe into a one-event mailbox; it never touches Glyphs or Vanilla. AppKit polls the latest event every 100–150 ms and refreshes elapsed time even without a new event. This prevents a slow UI from blocking the worker or accumulating obsolete messages. Final results still use the existing result JSON. There are no progress files, saved calculation stages or resume snapshots.

Cancel, target switch, strength change, window close and refresh discard the active job identity, stop the spinner, close preparation and terminate any numerical worker. Every scheduled callback checks its job identity. Reentrant cancellation during a native API call is handled when the preparation generator returns, and cannot launch a stale worker. Relaunching replaces an older UI version so an already-open old window cannot hide the new progress controls.

Validation includes numerical parity with/without callbacks; monotonic candidate/pair completion (including failed pairs); throttling and bounded transport; a real worker subprocess emitting progress separately from results; preparation yielding against Glyphs stand-ins; frozen geometry; cancellation before a scheduled tick; stale callbacks and reentrant cancellation. All 46 frozen samples were rerun with progress auditing: 1,399 pair observations, 98,576 monotonic events, no changed selected shifts or boundary flags. See benchmarks/progress46-results.json. These tests do not substitute for visually checking the native progress widgets inside Glyphs.

Vanilla API reference: https://vanilla.robotools.dev/en/latest/objects/ProgressBar.html . Glyphs interpolation reference: https://docu.glyphsapp.com/#GSInstance.interpolatedFont .

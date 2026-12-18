---
description: "Implementation tasks for G-code Macro A simulator"
---

# Tasks: Mô phỏng G-code Macro A

**Input**: Design documents in `specs/001-gcode-macro-simulator/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Spec defines acceptance scenarios and a measurable performance benchmark, but does not request a unit-test suite. Tasks include the required benchmark and manual quickstart verification, not separate test-suite tasks.

**Organization**: Tasks are grouped by user story and ordered by dependencies.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the planned Python/Tk desktop project without adding runtime dependencies.

- [X] T001 Create the planned `src/gcode_macro_sim/` and `tests/` directories and `src/gcode_macro_sim/__init__.py` per `specs/001-gcode-macro-simulator/plan.md`.
- [X] T002 Add the `main.py` launcher and create the initial Tk application shell in `src/gcode_macro_sim/ui.py`, using the existing `.venv/Scripts/python.exe` and Tk 8.6 without third-party packages.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define the shared source, session, variable, geometry, and worker boundaries required by all stories.

- [X] T003 Implement the shared domain records for SourceFile, Program, Block, Word, Session, CallFrame, MotionSegment, PatternMetadata, and ErrorRecord in `src/gcode_macro_sim/models.py` using `specs/001-gcode-macro-simulator/data-model.md`.
- [X] T004 Implement NC file import, program header indexing, label indexing, raw word lexing, source line/column mapping, and duplicate diagnostics in `src/gcode_macro_sim/parser.py` according to `specs/001-gcode-macro-simulator/contracts/nc-format.md`.
- [X] T005 Implement the source-aware diagnostic types and rendering helpers for parse/runtime errors in `src/gcode_macro_sim/errors.py` so every failure retains program, file, line, and block context.
- [X] T006 Implement the single-owner simulation worker, command queue, immutable snapshot queue, pause/stop polling boundary, and request IDs in `src/gcode_macro_sim/worker.py` according to `specs/001-gcode-macro-simulator/contracts/simulation-ui.md`.

**Checkpoint**: The app imports NC into indexed, source-mapped programs and can deliver session snapshots without touching Tk widgets from the worker.

---

## Phase 3: User Story 1 - Chọn và chạy đúng chương trình (Priority: P1)

**Goal**: Select one program, execute its Macro A flow, support subprogram calls, and inspect progress with run controls.

**Independent Test**: Open `All program may mai FS- OA.NC`, select `:0010`, set `#32=10000`, and run from XYZ=0; verify the run ends at X=10 mm and does not fall through to `:0011`. Then run `:0004` with the source-notes Case D inputs and verify `M98P9001`/`M99` return to the caller.

### Implementation for User Story 1

- [X] T007 [P] [US1] Add multi-file open, selected-program list, original `:nnnn`/`Onnnn` labels, and duplicate-program display in `src/gcode_macro_sim/ui.py` using the indexed `ProgramSet` from `parser.py`.
- [X] T008 [P] [US1] Implement Macro A integer operands, indirect `#9j` references, H01–H05/H11–H13/H21–H28/H31–H34 operations, int32 range handling, and truncation rules in `src/gcode_macro_sim/numeric.py` according to `specs/001-gcode-macro-simulator/contracts/nc-format.md`.
- [X] T009 [US1] Implement H80–H86 branch comparisons, current-program N-label search order, and H99 alarms in `src/gcode_macro_sim/engine.py` according to B-62574EN/02 section 15.2.3 and `specs/001-gcode-macro-simulator/research.md`.
- [X] T010 [US1] Implement `M98P[repeat][program]`, zero/omitted repeat default of one, up to 999 repeats, four-level Macro A call stack, `M99` return, and `M99Pn` return-to-caller-label in `src/gcode_macro_sim/engine.py` according to B-62574EN/02 sections 12 and 15.2.4.
- [X] T011 [US1] Implement G65 macro arguments, G66/G67 modal calls, and the documented #8000/#8100 argument value/flag state in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/variables.py` using B-62574EN/02 section 15.1.
- [X] T012 [US1] Implement one-block stepping, run/pause/resume/stop, top-level M02/M30 termination, and source-position snapshots in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/worker.py`.
- [X] T013 [US1] Add common-variable setup and a minimal value display/set interaction for `#100–#149` and `#500–#531` in `src/gcode_macro_sim/variables.py` and `src/gcode_macro_sim/ui.py` so Story 1 scenarios can be configured.
- [X] T014 [US1] Connect file selection, run controls, common-variable entry, worker commands, and progress/error snapshots in `src/gcode_macro_sim/ui.py`.

**Checkpoint**: Program selection, Macro A calculation/branches, program calls, common-variable setup, and run controls work without toolpath rendering.

---

## Phase 4: User Story 2 - Watch, set và clear biến (Priority: P1)

**Goal**: Automatically show variables assigned by NC, changed by simulation, or set by the user; allow environment inputs and reset all simulated variable state.

**Independent Test**: Start with no manually added watch; set `#29=10000`, run `:0003`, and verify `#29` and changed system variable `#5043` appear automatically. Set `#1009=1` and verify `#1009` and changed packed variable `#1032` appear. Read an untouched variable and verify it stays absent. Use Clear and verify auto-discovered rows disappear while the file and program selection remain.

### Implementation for User Story 2

- [X] T015 [US2] Implement the explicit Macro A variable catalog, source-defined read/write permissions, tool offsets, modal/position/parts variables, `#2000=0`, and validated int32 range handling in `src/gcode_macro_sim/variables.py` from B-62574EN/02 section 15.2.2.
- [X] T016 [US2] Implement environment-owned inputs `#1000–#1015`, packed `#1032`, outputs `#1100–#1115`/`#1132`/`#1133`, and bidirectional packed/bit synchronization in `src/gcode_macro_sim/variables.py` without automatic PLC feedback.
- [X] T017 [US2] Implement Pattern Data Input selection `#5900` as environment value 0 or 1–10, UI-settable and NC-read-only, in `src/gcode_macro_sim/variables.py` from B-64304EN/02 chapter 18.
- [X] T018 [US2] Implement the optional manual add/remove watch list, current value, variable category, and NC/UI write source display in `src/gcode_macro_sim/ui.py` according to `specs/001-gcode-macro-simulator/contracts/simulation-ui.md`.
- [X] T019 [US2] Implement validated variable setting in paused/stopped states, including environment inputs and pending `#5061–#5063` skip coordinates, in `src/gcode_macro_sim/variables.py` and `src/gcode_macro_sim/ui.py`.
- [X] T020 [US2] Implement Clear all vars to reset common/offset/I/O/overrides, coordinates and modal baseline, derived position/packed variables, and PC while preserving accumulated path, imported files, selection, and existing manual watch list in `src/gcode_macro_sim/variables.py`, `src/gcode_macro_sim/engine.py`, and `src/gcode_macro_sim/ui.py`.

### Automatic Variable Watch update

- [X] T036 [US2] Add per-session `discovered_variables` and `variable_sources` state, plus optional `manual_watch`, to `src/gcode_macro_sim/models.py` and initialize/reset it through `src/gcode_macro_sim/variables.py` according to `specs/001-gcode-macro-simulator/data-model.md`.
- [X] T037 [US2] Record every successful direct NC/UI assignment even when the assigned value is unchanged, record derived/system variables only when committed values change (including packed/bit I/O synchronization), preserve the latest change source, and leave discovery unchanged on failed writes in `src/gcode_macro_sim/variables.py` and `src/gcode_macro_sim/engine.py`.
- [X] T038 [US2] Publish a sorted, deduplicated `observed_variables` snapshot from the union of discovered addresses and optional manual watches, resolving current value/category/write permission/latest source without scanning the entire variable catalog per block, in `src/gcode_macro_sim/worker.py` and `src/gcode_macro_sim/variables.py`.
- [X] T039 [US2] Update `src/gcode_macro_sim/ui.py` and `README.md` to render and explain auto-discovered variables without requiring WATCH +, retain optional manual-watch behavior if present, and clear only the auto-discovered rows on Clear while preserving file/program selection.
- [X] T040 [US2] Update `tests/benchmark.py` to benchmark 100 automatically discovered variables across 100,000 executed blocks/segments and report elapsed time and machine configuration according to SC-004 in `specs/001-gcode-macro-simulator/spec.md`.
- [X] T041 [US2] Run the no-manual-watch scenarios in `specs/001-gcode-macro-simulator/quickstart.md` for direct assignment, derived position, packed I/O, read-only access, failed writes, deduplication, and Clear; record observed results and remaining limits in `specs/001-gcode-macro-simulator/simulation-results.md`.

**Checkpoint**: Documented Macro A variables are watchable; NC/UI assignments and changed system values appear automatically without pre-adding watches; read-only access and failed writes do not create rows; Clear removes auto-discovered rows and restores baseline.

---

## Phase 5: User Story 3 - Xem quỹ đạo dao (Priority: P1)

**Goal**: Record and display the XYZ movements actually executed, including modal positioning and skip behavior.

**Independent Test**: From cleared metric baseline, run `:0003` with `#29=10000`, `:0010` with `#32=20000`, and `:0100`; compare endpoints and rapid/feed type against the quickstart values. Step through a G31 block both without a pending skip and with an on-segment pending skip.

### Implementation for User Story 3

- [X] T021 [US3] Implement metric IS-B integer-step coordinates, standard decimal-point conversion (`X1000` = 1 mm, `X1000.` = 1000 mm, `X#v` = v steps), and feed/angle numeric conversion in `src/gcode_macro_sim/numeric.py` using `specs/001-gcode-macro-simulator/research.md` R2.
- [X] T022 [US3] Implement G00/G01 modal movement, G90/G91 absolute/incremental XYZ, omitted-axis preservation, and source-bound MotionSegment creation in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/path.py`.
- [X] T023 [US3] Implement G31 one-shot movement, endpoint skip defaults, pending on-segment skip consumption, and read-only #5061–#5063 results in `src/gcode_macro_sim/engine.py`, `src/gcode_macro_sim/path.py`, and `src/gcode_macro_sim/variables.py`.
- [X] T024 [US3] Implement G04 P/X dwell-time accounting and parameterless G04 exact stop with no path segment in `src/gcode_macro_sim/engine.py` using B-62574EN/02 sections 5.5 and 8.3.
- [X] T025 [US3] Implement the three-view XY/XZ/YZ toolpath canvas with axes, units, auto-fit, rapid/feed/skip distinction, viewport redraw, and display decimation over the complete stored path in `src/gcode_macro_sim/ui.py` and `src/gcode_macro_sim/path.py`.
- [X] T026 [US3] Derive #5001–#5004, #5021–#5024, #5041–#5044, #5061–#5064, and #5080–#5083 from committed modal/position/path state in `src/gcode_macro_sim/variables.py`.

**Checkpoint**: Executed moves produce numerically exact path data and all three projections display the same endpoint and motion classes.

---

## Phase 6: User Story 4 - Dùng giao diện tối giản để chạy file mẫu (Priority: P2)

**Goal**: Make the requested three-region interface legible and run the root NC through documented metadata and pattern-selection paths.

**Independent Test**: At 1366×768/100%, open the unchanged root NC, inspect all 31 program entries, run quickstart Cases A–H with documented inputs, and record actual complete/partial/unsupported outcomes and path data.

### Implementation for User Story 4

- [X] T027 [US4] Implement H90–H93 Pattern Data Input metadata parsing/character-code decoding within O9500–O9510, including menu/pattern/title/variable labels, in `src/gcode_macro_sim/pattern.py` and connect decoded variable labels to `src/gcode_macro_sim/ui.py` without adding a separate pattern-entry screen.
- [X] T028 [US4] Complete root-file compatibility for the `&HE:%` preamble, `%` trailer, colon program headers, compact word sequences, G1/M2 aliases, and source-line preservation in `src/gcode_macro_sim/parser.py` and `src/gcode_macro_sim/engine.py`.
- [X] T029 [US4] Implement explicit auxiliary M08/M09/M10–M19 event recording with no invented machine motion or PLC feedback, and source-aware unsupported status for other unknown commands in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/ui.py`.
- [X] T030 [US4] Set the three-region 1366×768 layout and monospace pixel sizing to at least 20 px for NC/variable values and 18 px for labels/buttons in `src/gcode_macro_sim/ui.py`.
- [X] T031 [US4] Run all applicable root-file quickstart scenarios using the original `All program may mai FS- OA.NC` and record actual inputs, outputs, path endpoints, and stop reasons in `specs/001-gcode-macro-simulator/simulation-results.md`.

**Checkpoint**: The requested UI opens the complete root file and records real outcomes for supported program flows and explicit stop points.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Verify the explicit responsiveness/scale target and provide concise run instructions.

- [X] T032 Implement the 100-watch/100,000-block/100,000-segment benchmark with elapsed time and machine configuration output in `tests/benchmark.py` according to SC-004 in `specs/001-gcode-macro-simulator/spec.md`.
- [X] T033 Enforce the 1,000,000-block cap and ensure Pause/Stop remain responsive during large runs in `src/gcode_macro_sim/worker.py` and `src/gcode_macro_sim/engine.py`.
- [X] T034 Add concise desktop launch, file-open, baseline, and variable-set instructions in `README.md`, referencing `specs/001-gcode-macro-simulator/quickstart.md` for verification scenarios.
- [X] T035 Run the quickstart verification from `specs/001-gcode-macro-simulator/quickstart.md`, capture benchmark measurements, and update actual results/remaining limits in `specs/001-gcode-macro-simulator/simulation-results.md`.

### Accumulated toolpath update

- [X] T042 [US3] Preserve `Session.path` across program selection/restarts and Clear all vars; add a simulator operation that clears only the path in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/variables.py`.
- [X] T043 [US3] Add the `CLEAR_PATH` worker command and visible CLEAR CANVAS button, preserving simulation state and allowing subsequent blocks to append new path segments in `src/gcode_macro_sim/worker.py` and `src/gcode_macro_sim/ui.py`.
- [X] T044 [US3] Update toolpath persistence requirements, state transitions, UI contract, README, and quickstart for accumulated paths and the separate Clear Canvas action in `specs/001-gcode-macro-simulator/` and `README.md`.
- [X] T045 [US3] Verify accumulation across two selected programs, preservation across Clear all vars, and Clear Canvas state preservation plus future drawing; record results in `specs/001-gcode-macro-simulator/simulation-results.md`.
- [X] T046 [US3] Add ZERO XYZ operation through simulator, worker, and UI; reset simulated position and derived position variables without adding a path segment in `src/gcode_macro_sim/engine.py`, `src/gcode_macro_sim/worker.py`, and `src/gcode_macro_sim/ui.py`.
- [X] T047 [US3] Update the spec, plan, data model, UI contract, README, and quickstart for ZERO XYZ behavior in `specs/001-gcode-macro-simulator/` and `README.md`.
- [X] T048 [US3] Verify ZERO XYZ while retaining prior path, updated position variables, and subsequent motion from origin; record the result in `specs/001-gcode-macro-simulator/simulation-results.md`.
- [X] T049 [US3] Show current XYZ as an explicit mm readout and a distinct marker on all path projections; include current position in auto-fit and document the behavior in `src/gcode_macro_sim/ui.py`, `README.md`, and the feature quickstart.

---

## Phase 8: User Story 5 - Dao động X/Y/Z độc lập với NC (Priority: P1; implemented)

**Goal**: Ba checkbox X/Y/Z tạo dao động thật trong mô hình vị trí, có cữ và đảo chiều, chạy cả khi NC rỗi; kết hợp dao động với chuyển động NC thành path thực.

**Independent Test**: Không mở NC, bật X và kiểm tra pha tại 4/12/20 s; sau đó bật X từ pha 0 rồi chạy :0003 với #29=10000, xác nhận path thực từ (0,0,0) đến (15,0,10) mm sau 0,3 s thời gian ảo; cả ba checkbox tắt giữ kết quả cũ.

### Implementation for User Story 5

- [X] T050 [US5] Add three `OscillatorAxis` states with `enabled=false`, `offset_substeps=0`, `direction=+1`, `lower_stop_substeps=-20000000`, `upper_stop_substeps=+20000000`, `speed_substeps_per_us=5` (50 mm/s), plus `MachineClock.machine_time_us` and nominal/actual XYZ in `src/gcode_macro_sim/models.py`; preserve the signed 0.001 mm public coordinate unit.
- [X] T051 [US5] Implement pure triangle-wave phase advance, exact reflection times (including multi-stop jumps), independent X/Y/Z toggles, and half-away-from-zero conversion from 0.01-step substeps to integer steps in new `src/gcode_macro_sim/oscillation.py`.
- [X] T052 [US5] Extend `MotionSegment` provenance for NC/OSC/combined and optional NC source, preserve ordered vertices at every reflection, merge collinear same-source idle segments without mutating prior snapshots, and keep renderer decimation from dropping visible extrema in `src/gcode_macro_sim/models.py` and `src/gcode_macro_sim/path.py`.
- [X] T053 [US5] Integrate nominal G90/G91 destinations with oscillator offsets and virtual durations in `src/gcode_macro_sim/engine.py`: G01/G31 use positive F mm/min or fallback 2000 if absent/zero; G00 uses 6000 mm/min; reject negative F while enabled; G04 advances oscillator; interpolate nominal and split combined path at union of X/Y/Z reflection times.
- [X] T054 [US5] Update `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/variables.py` so #5001–#5003/#5021–#5023/#5041–#5043 and skip #5061–#5063 read actual XYZ, position changes caused only by oscillation get source `OSC`, and G31 accepts the first pending skip point reached on the ordered combined path.
- [X] T055 [US5] Create worker/machine state before first NC import, serialize `LOAD_PROGRAMS` and `SET_OSC_AXIS(X|Y|Z, bool)`, tick monotonic elapsed time even with no NC or after Pause/Stop/M00/end/error/limit, avoid double-counting real/virtual time, and publish axis/clock/actual snapshots at ≥10 Hz in `src/gcode_macro_sim/worker.py` and `src/gcode_macro_sim/ui.py`.
- [X] T056 [US5] Preserve checkbox/phase/path across file import/selection and Clear all vars; keep actual XYZ continuous on checkbox off by absorbing offset into nominal and preserve reversal direction on re-enable; make ZERO XYZ, Clear all vars, and Set #5041–#5043 adjust nominal so actual equals the requested value instantly without path jumps; Clear Canvas clears history only in `src/gcode_macro_sim/engine.py`, `src/gcode_macro_sim/variables.py`, and `src/gcode_macro_sim/worker.py`.
- [X] T057 [US5] Add exactly three X/Y/Z checkboxes and concise `±200 mm absolute · 50 mm/s` label inside the existing Tool Path pane, bind them to worker acknowledgements, align projection edges to absolute stops, render OSC/combined path with distinct styling, and keep TOOL XYZ/marker synchronized with actual position at 1366×768 in `src/gcode_macro_sim/ui.py`.
- [X] T058 [US5] Add deterministic elapsed-time tests for 4/12/20 s absolute-stop boundaries, steps crossing multiple stops, independent axis phase, on/off continuity, position-variable provenance, and no-NC oscillation in `tests/test_oscillation.py`; test with an injected clock rather than wall-clock sleeps.
- [X] T059 [US5] Add integrated tests for :0003 F2000 with X enabled/disabled, a reflection inside one G01 block, G31 first-hit skip on actual geometry, G04/dwell, and Pause/Stop/Clear/ZERO/Set/import behavior in `tests/test_oscillation.py` using the original root NC plus small fixtures.
- [X] T060 [US5] Extend `tests/benchmark.py` to compare 100.000-block baseline with all checkboxes off (≤10% regression) and measure three-axis idle updates/checkbox/Pause/Stop response (≥10 Hz, ≤100 ms), with machine configuration and segment counts recorded.

**Checkpoint**: Oscillation is visible before NC import, each axis bounces at its fixed absolute machine stops, NC path reflects combined motion, and all existing NC scenarios remain unchanged when checkboxes are off.

---

## Phase 9: Final verification for oscillation update

- [X] T061 Re-run baseline quickstart and the new oscillation cases in `specs/001-gcode-macro-simulator/quickstart.md` using the root NC and fixtures; record actual endpoints, bounce vertices, worker/UI responsiveness, benchmark values, and unresolved limitations in `specs/001-gcode-macro-simulator/simulation-results.md`.
- [X] T062 Document the implemented checkbox behavior, simulated cữ/tốc độ, actual XYZ, and launch/use instructions in `README.md`; remove the pending-design notice only after T050–T061 have passed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; creates the single-project structure and launcher.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on the parser, models, and worker foundation.
- **User Story 2 (Phase 4)**: The completed baseline depends on User Story 1's execution engine and common-variable setup. T036–T041 implement the updated automatic-discovery requirement over the existing engine/worker/UI.
- **User Story 3 (Phase 5)**: Depends on User Story 2's variable/environment store and User Story 1's engine.
- **User Story 4 (Phase 6)**: Depends on Stories 1–3 to run root-file flows and show real path/variable outcomes.
- **Polish (Phase 7)**: Depends on all four stories.
- **User Story 5 (Phase 8)**: Builds on the completed path/session/worker/UI from Stories 1–4; T050–T057 create the runtime, T058–T060 verify it. All Story 5 tasks have been implemented and verified.
- **Final verification (Phase 9)**: Depends on all Story 5 tasks; updates results and user instructions only after execution evidence exists.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational; provides the executable program/call loop and common variable setup.
- **User Story 2 (P1)**: Starts after User Story 1; extends its variable store with documented system variables, environment controls, watch, and Clear.
- **User Story 3 (P1)**: Starts after Stories 1 and 2; adds motion and path from the same executed block stream.
- **User Story 4 (P2)**: Starts after Stories 1–3; exercises the actual root NC, pattern metadata, and requested final UI size.
- **User Story 5 (P1)**: Extension of Story 3 and worker lifecycle; implementation can proceed after completed baseline T001–T049. T051/T052 rely on T050 data shape; T053/T054 rely on T051/T052; T055/T056 integrate engine/worker; T057 follows snapshot contract; T058–T061 verify the integrated behavior.

### Parallel Opportunities

- After T003–T006 complete, T007 (program-list UI) and T008 (numeric macro operations) can proceed in parallel because they edit separate files.
- Within the later phases, tasks are intentionally sequential where they touch the same engine, variable store, or Tk UI files; do not parallelize those tasks without isolating the file changes.
- T040 can proceed independently of T036–T039 because it changes `tests/benchmark.py`; T041 depends on T036–T039 and updates runtime evidence after the UI and snapshot behavior is complete.
- User story phases are sequential because each later story extends the previous engine/UI, as reflected by the feature’s independent test criteria.
- Story 5 has no safe parallel mutation of runtime files: phase/geometry, engine, worker, and UI share oscillator state. Once T050–T057 stabilize, T058 (deterministic tests) and T060 (benchmark) can run in parallel because they write separate files.

## Phase 10: Real-time feed playback

- [X] T063 Pace G00/G01/G31 playback in the UI worker from rapid rate or active modal F, interpolate nominal/actual XYZ and path in ≤10 ms slices, and keep headless engine runs instantaneous for benchmark/test use in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/worker.py`.
- [X] T064 Service Pause/Resume/Stop at motion-slice boundaries, keep oscillator ticking during pause, and publish intermediate coordinates/path at ≥20 Hz in `src/gcode_macro_sim/worker.py`.
- [X] T065 Add worker integration checks for visible intermediate positions, expected F2000/F4000 duration, and Pause/Resume during a long feed block in `tests/test_oscillation.py`.
- [X] T066 Update the speed contract, quickstart scenarios, README, and measured results to distinguish real-time UI playback from instantaneous engine benchmarks.

## Phase 11: Real-time G04 dwell

- [X] T067 Pace G04 P/X in UI playback for the requested dwell duration, retain the nominal tool position while advancing enabled oscillators/path in ≤10 ms slices, and keep headless execution immediate in `src/gcode_macro_sim/engine.py` and `src/gcode_macro_sim/worker.py`.
- [X] T068 Verify a G04 P200 UI run takes about 200 ms with oscillator movement and intermediate snapshots; preserve pause/stop handling inside dwell in `tests/test_oscillation.py`.
- [X] T069 Update spec, UI contract, data model, quickstart, research, and simulation results so G04 playback semantics are explicit.

## Implementation Strategy

### MVP First

The existing simulator (T001–T049) is the baseline. The new independently testable increment is Story 5 after T050–T057: checking X moves the tool without NC and the resulting motion composes with NC. T058–T062 establish correctness and performance before delivery.

### Incremental Delivery

1. Implement phase and path primitives T050–T052; verify multi-cữ reflection with a supplied elapsed time.
2. Integrate NC motion, G31 and position variables in T053–T054.
3. Make the worker run without an NC file, preserve oscillator state across commands, and add the three checkboxes in T055–T057.
4. Run deterministic tests and both performance modes in T058–T060.
5. Execute quickstart evidence and update README in T061–T062. The README now describes the implemented oscillator controls.

## Notes

- T001–T049 are completed baseline tasks. T050–T062 are completed and backed by code, tests, benchmark measurements, and recorded quickstart results.
- `[P]` marks only T007/T008, which touch separate files after shared foundations are complete.
- Story 5 adds deterministic tests T058–T059 because bounce timing, coordinate composition and G31 first-hit behavior are explicit acceptance criteria; existing baseline tasks did not require a separate unit-test suite.
- The original NC is input data; do not edit it while running the quickstart scenarios.


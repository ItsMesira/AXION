# PRAXIS Studio (terminal UI)

~~~bash
python -m praxis.cli tui
~~~

opens **PRAXIS Studio**: a full-screen terminal cockpit for training, using and
testing the engine. Built with Textual; no browser, server or extra process.

![TRAIN](figures/tui_train.png)

## Tabs

| tab | purpose |
|---|---|
| **TRAIN** | run the self-learning loop with live telemetry and control |
| **USE** | ask, solve real tasks, repair code, quick benchmark |
| **LIBRARY** | inspect the Python functions the system invented |
| **HELP** | keys and metric definitions |

### TRAIN

- **Configuration**: task families (multi-select), max composition depth,
  rounds, per-task search budget, state directory, resume and quick start.
- **Live telemetry**: round progress, practice solve rate over the last 20
  self-proposed tasks, held-out evaluation, library size, memory size, wall
  time, a practice-rate sparkline, a progress bar and a recent-round table.
- **Controls**: start training, pause/resume, stop, save, evaluate.
- Checkpoints are written automatically to the state directory every 48 rounds
  and on finish; resume restores library, memory, prior and traces.
- The sleep phase (abstraction mining + prior retraining) runs automatically
  every 6 rounds; watch the library card grow.

![USE](figures/tui_use.png)

### USE

- **ask** — English description (32 supported patterns) to examples to program
  to a real .py file to a pytest verdict. Example chips for one-click tests.
- **real** — the 19 curated real tasks from praxis/tasks_real.py.
- **repair** — point at a buggy file and its pytest file; PRAXIS localizes the
  failing function from failing asserts, synthesizes a replacement body,
  rewrites the file and reruns the suite.
- **bench** — quick synthesis benchmark over families/depths.

![LIBRARY](figures/tui_library.png)

### LIBRARY

Every abstraction learned this session (or loaded from a state directory) with
its type, use count and a one-line Python definition. It is the same vocabulary
the solver is using.

![HELP](figures/tui_help.png)

### HELP

Keys, metric definitions and a short architecture summary.

## Keys

| key | action |
|---|---|
| F1 | TRAIN |
| F2 | USE |
| F3 | LIBRARY |
| F4 | HELP |
| Ctrl+Q | quit |
| Tab / arrows | move between controls |

## Running

~~~bash
cd PRAXIS && . .venv/bin/activate
python -m praxis.cli tui
python -m praxis.cli tui --state runs/tui_state
~~~

A terminal of at least 120x40 works well; 160x48 is the size used for the
screenshots.

## Design notes

- The UI never blocks: training and solving run in worker threads and push
  updates back with call_from_thread.
- Each tab is a self-contained pane; shared state is the live PraxisLearner
  plus the state path on the app.
- Styling lives in praxis/tui/styles.tcss: dark palette, rounded panels, accent
  cards, syntax-highlighted code.
- Screenshots are generated headlessly in tests with App.run_test +
  save_screenshot (SVG), then converted to PNG.

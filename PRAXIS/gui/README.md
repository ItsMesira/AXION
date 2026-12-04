# PRAXIS Studio (desktop)

A native desktop cockpit for the engine: watch it practise, inspect what it
learned, and ask it for programs. Not a website — a Tk program built with
customtkinter and the warm-paper design language in the repo root `design.md`.

## Run

```bash
cd PRAXIS
. .venv/bin/activate
pip install -r requirements-gui.txt
python -m gui.main
```

Optional: `python -m gui.main train` opens a page directly;
`python -m gui.main chat --ask "sum of squares"` runs a demo question.

## What it does

- **Overview** — held-out mastery rail (baseline → latest), library and memory
  counts, the reference five-seed table, recent rounds.
- **Train** — start/stop self-practice (120/240/400 rounds). Live round counter,
  solve-rate sparkline, library/memory growth, log. State is saved to
  `runs/gui_state` and reloaded next launch.
- **Chat** — multi-turn, context-aware, and in natural prose: parse → typed
  task → synthesize → verify → execute on a sample → say what happened.
  Follow-ups ("now sum them", "sort them", "only the positives") compose a
  typed pipeline; answers state the result, the sample chain, the
  verification and one next step. "why" narrates the trace; "help", greetings
  and refusals are capability-shaped. Learned paraphrases resolve through
  `runs/language_memory.json` when present (falling back to the v1-capped
  memory) and the answer says so; the "New" button resets the conversation.
  Sessions are saved under `runs/chat/sessions/`.
- **Library** — every abstraction the engine invented, with type, body and uses.

Training runs in a background thread; the UI stays responsive. Chat is disabled
while training to avoid sharing the learner mid-round.

## Notes

- The engine is imported directly from `praxis/`; no server, no network.
- The app reads `runs/gui_state` or `runs/self_learn_state` if present, so it
  starts warm instead of empty.
- Design tokens live in `gui/theme.py`; custom drawing (rail, sparkline) in
  `gui/widgets.py`.

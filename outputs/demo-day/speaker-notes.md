# Air Controller — Demo Day speaker notes

**Deck:** `outputs/demo-day/Air-Controller-Demo-Day.pptx` (11 main slides + 3 appendix)
**Target:** 9:45 speaking time inside a 10-minute slot, leaving 15 seconds of buffer.
**Audience:** mixed technical and non-technical judges. Define terms on first use; do not read the slide.

## Run of show

| Time | Slide | Beat |
|---|---|---|
| 0:00–0:35 | 1 | Cover: the promise |
| 0:35–1:40 | 2 | Problem: the interruption, not the click |
| 1:40–2:35 | 3 | Design choice: gaze proposes, gesture commits |
| 2:35–3:25 | 4 | Product: one workbench, five testbeds |
| 3:25–5:25 | 5 | Demo: point, commit, act |
| 5:25–6:25 | 6 | Architecture: one stream, two models, one intent layer |
| 6:25–7:05 | 7 | Interaction engineering: stability by design |
| 7:05–8:05 | 8 | Evidence: what we can prove, and what we cannot |
| 8:05–9:05 | 9 | Delivery: from local demo to one URL |
| 9:05–9:35 | 10 | Team and process: four owners, one release |
| 9:35–9:45 | 11 | Close: the interface disappears |

**If you run long:** trim slide 4 to one sentence and slide 10 to one sentence. Never cut the demo or the evidence boundary.

---

## 0:00–0:35 — Slide 1: Cover

Good morning. I’m [name], and this is **Air Controller**. We turn a laptop camera into an input device: your eyes point, your hand commits. No headset, no wearable, no new hardware. Everything runs locally in the browser on the laptop you already have.

In the next ten minutes: the user problem, the design choice, a two-minute demo, the engineering, what we can actually prove, and how we packaged it. Then we’ll take questions.

> **Delivery:** pause after “eyes point, hand commits.” Let the title land. Do not explain the architecture yet.

## 0:35–1:40 — Slide 2: The user problem

The gap is not the click. The gap is the interruption.

Think about cooking with wet hands, repairing something under a desk, holding a child, or wearing gloves. The screen is right there, but your hands are not free. In a clinic or a lab, the screen has to stay clean, or several people use it in sequence. And for some users, fine pointing is the hard part: tremor, limited dexterity, or a trackpad that turns a small target into a chore.

These are three concrete moments where touching the screen is the wrong next step. We are not trying to replace the mouse for everyone. We are trying to remove one interruption for the moments where the hands are busy.

Our targets were fixed before implementation: gaze error under **70 pixels**, eye–hand hit rate at or above **80 percent**, and one complete action under **three seconds**. Today I’ll be explicit about which of those we have measured and which we have not.

> **Evidence note:** these are three scenario walkthroughs plus a competitor teardown. We have **not** completed a formal user study yet. Say that now; it buys credibility for the evidence slide.

## 1:40–2:35 — Slide 3: The design choice

Why two channels? Because neither channel is good enough alone.

Eye-only interfaces suffer from the **Midas touch** problem: every glance becomes a click. You cannot look at the screen without acting on it. Hand-only interfaces suffer from **gorilla arm**: holding your hand in mid-air is tiring, and mid-air pointing is imprecise.

So we split the channel. **Gaze handles the continuous part: where.** It moves the pointer. **Gesture handles the discrete part: what.** It commits an action. Gaze proposes; gesture commits. A pointer that never clicks by accident, and a command that is always intentional.

We use six static gestures: confirm, back, home, menu, and two scroll directions. One camera, one calibration, and two channels that refuse ambiguous input.

> **Delivery:** “Gaze proposes; gesture commits” is the thesis. Say it slowly. It is also the answer to most design questions.

## 2:35–3:25 — Slide 4: The product

Everything runs in one workbench with five testbeds. The point is not five demos; the point is five different ways to stress the same thesis.

**Test** measures gaze accuracy and the joint click. **Benchmark** compares engines on the same harness. **Heatmap** shows where attention actually lands. **Draw** tests continuous creative control. **Runner** tests real-time input under load.

They share one camera lifecycle, one calibration, and a module contract. The workbench is driven by `modules.json`; each module is isolated in an iframe; only one module can own the camera at a time. That is how we can add a testbed without rewriting the product.

One note on the screenshot: this is a camera-free capture, and the benchmark tiles are synthetic sample data. The harness is real; the tiles are not accuracy evidence.

## 3:25–5:25 — Slide 5: Demo

Now the demo. I’ll keep narration to four cues, and I’ll run the core loop live if the camera is available.

**One — calibrate.** Nine points, about one second each. If the head moves, the point pauses instead of restarting the whole calibration.

**Two — joint click.** Look at a target, hold, then close your fist to confirm. The gaze moves the pointer; the fist is the commit.

**Three — draw.** Gaze moves the pen; gesture changes tools. Watch the stroke follow the eye.

**Four — runner.** Continuous gaze steering plus gesture actions under a game timer. This is the same loop under load.

> **Live:** “I’m running it live. If the camera drops, I’ll switch to the recorded walkthrough and say so.”
>
> **Recorded:** “This is the recorded walkthrough; the stills are labeled camera-free.”
>
> **If it fails:** stop, name it, switch. “The camera dropped. This is the recorded fallback. The behavior you’re seeing is the same loop.” Do not debug on stage.

That is the core loop: **point, commit, act.** Two minutes.

## 5:25–6:25 — Slide 6: Architecture

Under the hood, one stream, two models, one intent layer.

**Sense:** a 1080p camera, one active stream, frames stay local. **Perceive:** MediaPipe Face Landmarker for gaze features, Gesture Recognizer for 21 hand landmarks. **Decide:** nine-point calibration, EMA smoothing plus magnetic snap, three stable frames before a gesture fires, and a 900-millisecond cooldown. **Act:** five workbench modules through the control backend and a Playwright bridge.

Two consequences. First, **privacy**: camera frames never leave the machine; there is no server GPU and no upload path in the latency-critical loop. Second, **cold start**: about **11.9 megabytes** of wasm plus model on first calibration, then cached by the browser.

No framework, no bundler, native ES modules. That keeps the demo inspectable and portable.

## 6:25–7:05 — Slide 7: Interaction engineering

Stability is engineered, not hoped for.

For gaze: EMA removes jitter, a **72-pixel** magnet pulls toward targets, and a **650-millisecond** dwell is the fallback when the hand is unavailable. For gesture: three stable frames to enter, a **900-millisecond** cooldown, and a freeze window while the hand is busy. For the camera: release, rebind, resume. If a module crashes or the track ends, we do not leak the stream and we do not freeze the preview.

We explicitly handle double-fire, hover drift, camera leak, and module crash. The invariant is one active camera stream and one calibrated pointer.

## 7:05–8:05 — Slide 8: Evidence

Here is the honest ladder.

**Proven:** 17 of 17 benchmark unit tests, 3 of 3 end-to-end runs on Chromium and Chrome, and 7 of 7 gesture harness checks. CI is green on main.

**Measured, narrow:** calibration error dropped from **50.4 percent to 5.2–6.7 percent** in six leave-one-out rounds on one user and one machine. At 1080p, gaze error is roughly **60 to 90 pixels**: center usable, corners worse. Draw passed **6 of 7** injected checks; the fast-stroke dropout is not stress-tested.

**Not yet:** a formal three-person user study, a dual-test pixel baseline, multi-user calibration, and sustained-use ergonomics. The benchmark tiles are synthetic sample data; they test the harness, not accuracy.

We will not turn a demo into a user study by narrating it. Next is three users by three scenarios with pre-registered metrics.

## 8:05–9:05 — Slide 9: Delivery

Delivery is part of the product. The artifact a judge can open is **alexiax.com/air-controller/** — no install, no login.

The release path is build, atomic symlink, serve through Caddy with zstd, health check, and one-command rollback. First calibration is **11.9 megabytes**, down from 20.2. The macOS arm64 installer is **68 megabytes**, with models local. First launch is about **130 seconds** while Chromium downloads once; after that it opens immediately. E2E covers fresh, warm, and cancel: **3 of 3**.

Known limits: macOS arm64 only, not notarized — right-click Open — Intel build pending, and no DMG download on the public page. We would rather ship a working URL with clear limits than hide them.

## 9:05–9:35 — Slide 10: Team and process

We worked as four owners, not four slide editors. **115 commits, four authors**: 47, 32, 23, and 13. I owned the gaze, control, workbench, and release spine. Evelyn owned docs, examples, and requirements. yuanheyiiii owned heatmap and navigation. Thriving-r owned Air Canvas.

The process evidence is public: requirements freeze, HANDOFF, CI logs, E2E, deployment and rollback docs, and red-line checklists for every module. AI was used for review, test scaffolding, documentation, and debugging. Every suggestion was checked against a test, a screenshot, or a commit. We did not use AI to invent benchmark data.

## 9:35–9:45 — Slide 11: Close

The interface disappears when the task doesn’t.

We chose gaze that proposes and gesture that commits; one workbench with five stress tests; browser-first, local inference. Next: three users by three scenarios, multi-user calibration, and an Intel build with notarization.

Thank you. I’ll take questions — including the uncomfortable ones.

> **Delivery:** stop talking. Leave the URL on screen. Let the first question come.

---

## Appendix handling

Slides A1–A3 are lookup tables, not part of the 9:45. Use them only when a judge asks for a specific number, path, or source. Say “I have that in the appendix” and jump; then return to the close.

## Claim discipline — say / don’t say

| Say | Don’t say |
|---|---|
| “5.2–6.7% leave-one-out calibration error, one user, one machine.” | “5% accuracy for users.” |
| “About 60–90 pixels at 1080p; center usable, corners worse.” | “Sub-70-pixel accuracy everywhere.” |
| “Joint hit rate is instrumented but not yet measured end-to-end.” | “80% hit rate in production.” |
| “The benchmark tiles are synthetic sample data.” | “Benchmark proves model accuracy.” |
| “Three scenario walkthroughs; formal user study pending.” | “Users validated it.” |
| “Draw passed 6 of 7 injected checks.” | “Drawing is fully validated.” |
| “Camera frames stay local; no upload path in the loop.” | “Certified private/secure.” |

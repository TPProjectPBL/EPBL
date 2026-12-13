# Air Controller — Q&A prep

**Use:** 5-minute Q&A. Lead with the short answer, then one number or path, then the boundary. Stop talking.
**Default sentence when unsure:** “I don’t have that measured; here is what we do have, and here is how we would test it.”

---

## 1. “Isn’t this just eye tracking plus gestures? What is new?”

**Short answer:** The product is the split, not either channel alone.

Gaze is continuous and noisy; gesture is discrete and deliberate. Eye-only systems click on everything you look at — the Midas touch problem. Hand-only systems tire your arm and point imprecisely. We use gaze for *where* and a static gesture for *what*: gaze proposes, gesture commits. The workbench then stress-tests that split across five different interaction patterns.

**Boundary:** This is an interaction-design thesis validated by a working system, not a new ML model.

## 2. “What is your accuracy? Is 5% good?”

**Short answer:** 5.2–6.7% is **leave-one-out calibration error**, not end-to-end hit rate, and it is one user on one machine.

The meaningful comparison is the same user’s baseline: 50.4% down to 5.2–6.7% over six rounds. At 1080p we see roughly 60–90 pixels of gaze error: center usable, corners worse. We have **not** measured the 80% eye–hand hit-rate target end-to-end yet. The dual-test UI is ready; the formal measurement is next.

**Don’t say:** “5% accuracy” or “works for users.” Say “calibration error, one participant.”

## 3. “What is the latency? You claim under three seconds.”

**Short answer:** The action path is instrumented, but we are not reporting an end-to-end latency number yet.

What we can defend: the loop is local, there is no network upload in the critical path, and we use three stable frames plus a 900 ms cooldown to prevent double-fire. The under-three-second target was fixed before implementation; it is a target, not a measured result. We will report it with the same pre-registered protocol as the hit rate.

**If pushed:** “I would rather show you the instrumented path than quote a stopwatch from a demo.”

## 4. “How do you avoid false clicks? What about the Midas touch problem?”

**Short answer:** Gaze never commits by itself.

A gesture must be stable for three frames; then there is a 900 ms cooldown and a hand-busy freeze window. A dwell fallback exists for users who cannot gesture, but it is opt-in. The pointer can hover; only a discrete gesture fires. We also handle double-fire, hover drift, camera leak, and module crash explicitly.

**Boundary:** We have not run a false-positive field study. The mechanism is tested; the population claim is not.

## 5. “Is the camera video uploaded? What about privacy?”

**Short answer:** No upload path exists in the latency-critical loop.

Inference runs locally in the browser via wasm. Frames stay on the machine; there is no server GPU and no upload endpoint in the loop. The installer ships models locally, so it works offline after setup. We do not claim “certified secure” or “anonymous”; we claim local processing by architecture.

## 6. “Does it work for people with tremor or limited dexterity? Are you making an accessibility claim?”

**Short answer:** Those users motivated the design, but we have not validated accessibility outcomes.

The design reduces fine pointing: gaze moves the target, and a coarse static gesture commits. The dwell fallback is there for users who cannot gesture reliably. But we have not run a study with tremor or limited-dexterity participants. We should not claim clinical or accessibility efficacy without that study.

**Next test:** three users by three scenarios, including at least one participant who is not on the team, with pre-registered metrics.

## 7. “Why a browser? Why not a native app? And why 68 MB?”

**Short answer:** Browser-first makes the artifact openable by a judge and portable across the five testbeds; native packaging is a delivery shell, not the core.

The site is a static build behind Caddy; no install or login for the URL. The 68 MB macOS arm64 installer exists for a non-technical user and ships models locally. First launch is about 130 seconds because Chromium downloads once; after that it opens immediately. Cold calibration is 11.9 MB of wasm plus model, down from 20.2.

**Boundary:** macOS arm64 only; not notarized yet — right-click Open; Intel pending.

## 8. “Does calibration drift? Glasses, lighting, different people?”

**Short answer:** Yes, drift is real; we pause rather than restart, and we have not solved multi-user calibration.

The nine-point calibration takes about one second per point. If the head moves, the point pauses instead of restarting the whole sequence. A five-point test checks the fit. We have six leave-one-out rounds on one user, not a multi-user or lighting study. Glasses and lighting are known risks; multi-user calibration is explicitly on the next-step list.

## 9. “Your benchmark numbers — are they real?”

**Short answer:** The harness is real; the tiles are synthetic sample data.

`benchmark/README.md` labels them `synthetic:true`, and the deck says so. They are there to test the comparison harness, not to claim model accuracy. The real evidence on that slide is 17/17 unit tests, 3/3 E2E, 7/7 gesture harness checks, and the calibration result. We deliberately did not dress synthetic tiles up as a study.

## 10. “What exactly did each person do? How much was AI?”

**Short answer:** Four owners, 115 commits: 47 / 32 / 23 / 13.

I owned gaze, control, workbench, and release; Evelyn owned docs, examples, and requirements; yuanheyiiii owned heatmap and navigation; Thriving-r owned Air Canvas. AI was used for review, test scaffolding, documentation, and debugging. Every suggestion was checked against a test, a screenshot, or a commit. We did not use AI to invent benchmark data.

**If asked “who wrote the deck?”:** “I own the narrative and the build; the team reviewed the content and the claims.”

## 11. “What fails in the demo? What is your fallback?”

**Short answer:** The camera is the single point of failure; the fallback is a recorded walkthrough, labeled as recorded.

One active camera stream; if the track ends or a module crashes, we release, rebind, and resume. If the camera drops on stage, I switch to the recorded walkthrough and say so. The stills are labeled `CAMERA-FREE / RUNNER LABELED AUTO-DEMO`; we do not pretend a simulated capture is live camera input.

## 12. “Why should this exist if webcams are not eye trackers?”

**Short answer:** It is a camera-first approximation, not a lab eye tracker.

A 1080p webcam gives us face landmarks and iris cues; that is enough for coarse pointing, not for precision gaze research. The product bet is that “good enough to remove one interruption” is useful in hands-busy and shared-surface moments. The 60–90 pixel result is consistent with that bet: center usable, corners worse, and we say so.

## 13. “Could this run on mobile? On Windows? On Intel Macs?”

**Short answer:** The browser path is portable in principle; the packaged installer is macOS arm64 today.

The web app runs on Chromium and Chrome; E2E covers those. The installer is macOS arm64, not notarized, with Intel pending. Mobile is not a current target because the camera lifecycle and the five-module workbench assume a laptop-class browser. We would rather ship one honest platform than claim three untested ones.

## 14. “What would you do with four more weeks?”

**Short answer:** Measure the claim, then reduce the biggest failure modes.

1. Run the three-user by three-scenario study with pre-registered metrics: gaze error, joint hit rate, time-to-action.
2. Measure end-to-end latency and false-positive rate, not just unit behavior.
3. Test glasses, lighting, and multi-user calibration.
4. Notarize and ship the Intel build.
5. Only then consider more gestures or modules.

**Close:** “The demo is the proof that the loop works. The study is the proof that it works for people. We know the difference.”

---

## Rapid-fire numbers

| Claim | Number | Boundary |
|---|---|---|
| Calibration error | 50.4% → 5.2–6.7% | 6 LOO rounds, 1 user, 1 machine |
| Gaze error at 1080p | ≈ 60–90 px | center usable; corners worse |
| Unit tests | 17/17 | benchmark |
| E2E | 3/3 | Chromium + Chrome |
| Gesture harness | 7/7 | static gesture classes |
| Draw checks | 6/7 | fast-stroke dropout untested |
| Cold calibration payload | 11.9 MB | down from 20.2 MB |
| Installer | 68 MB | macOS arm64, models local |
| First launch | ≈ 130 s | Chromium download once |
| Team | 115 commits / 4 authors | 47 / 32 / 23 / 13 |
| Public demo | alexiax.com/air-controller/ | no install, no login |

## Three sentences to avoid

- “It works for everyone.” → “It works for the tested loop; the population study is next.”
- “5% accuracy.” → “5.2–6.7% leave-one-out calibration error, one participant.”
- “The benchmark proves the model.” → “The benchmark tests the harness; the tiles are synthetic.”

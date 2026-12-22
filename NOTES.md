# Working notes (state of the build)

- Frozen before any hidden seed was run: skills/library.py, tuned.json, memory.json, tasks.py, agent.py prompts. If any of them changes, rerun the hidden evaluation from scratch into a new file.
- Dev finding: Opus 5.6 solved every multi-turn dev episode; only one-shot failed. Tiers 1-3 saturate, so tier 4 (deployment faults) was added before the hidden run. Haiku 5.5 separates the rungs.
- Two unfair one-shot failures were found on dev (sandbox refused cmath/getattr) and fixed: refused programs may be resubmitted because nothing ran.
- Tuning: scripted success on fresh tune-split seeds 77.5% -> 99.2% (120 rollouts each); the gain is mostly the `heavy` task.
- Runs: `runs/hidden_haiku.jsonl` (7 rungs x 16 tasks x 3 seeds x 3 reps), `runs/hidden_opus.jsonl` (one_shot, kernel, full; smaller). The runner resumes and never replaces finished episodes.
- Plan limit: Claude Pro, 5-hour window shared with other sessions, resets 01:20 EST on Dec 22. Infrastructure failures are not recorded as robot failures.
- Mac is shared with other training sessions: at most 4-5 workers.
- Learned skill: rua/learned.py (ACT, 50 real demos), harness variant full_policy. Tested 4/5 on demo placements.
- Render: blender/export.py then blender/studio.py (about 6 s a frame at 720p, 48 spp).
- Still to do: report.py (tables, CIs, figures), VLM second-opinion study, video, site/index.html, README, PROPOSAL.md. GitHub repo does not exist yet: do not push. Nothing public.
- Video: hero episode = runs/hero/full_knocked_tower_3_0.npz (Opus 5.6, dev seed 3, not staged). Beats by tick: knock 708, rollback 915, second knock 1065, topple 2016, rollback 2092, tower done ~3000. Shots in blender/shots.py, frames in renders/frames/<shot>/f_*.png via blender/render_all.sh (restartable). Composite with video/compose.py. All text on screen is quoted from the transcript in runs/hero.jsonl; captions must say SIMULATION and that checks and rollback use simulator state.
- Dec 21 21:20: rep 0 of the Haiku hidden run is complete (336 episodes). runs/night.sh resumes reps 1-2, then the Opus run, after the plan window resets at 01:20 EST. Until then use `python -m rua.report runs/hidden_haiku.jsonl --reps=1`. After it: rerun the report without the flag (add runs/hidden_opus.jsonl), then `python site/build.py`, update the README table, PROPOSAL.md and the page text, `python video/compose.py`, copy the video to site/media/demo.mp4.
- ACT on MPS bug (batched inference up to 29 deg off, found in another project): not affected, rua/learned.py uses the CPU with batch 1; guard and test added.
- Learned-skill comparison done (results/learned.json). VLM judge study done on clean stills (results/vlm.json).
- The GitHub repo uses SHA-256 objects, so the local history was converted to match. The SHA-1 original is in runs/git-sha1-backup (not in git); there the freeze commit 6c0001c is dac8d12.
- Dec 22: web/ builds the browser replay (blender/lite.py, web/build_data.py, then `npm run build` in web/). blender/farm.py renders 24 logged hidden-seed episodes at once (export: video/replay.py --seconds 0, blender/export_farm.py). runs/finish_video.sh renders it and recomposes the video.
- The first VLM judge study used the photo-backdrop camera, whose painted table edge is in the wrong place, so its numbers are not valid (runs/judge_photo_backdrop.jsonl). It is repeated on clean studio stills.

## State, Dec 22 02:35 (paused for the usage limit, which resets 06:20 EST)
Running without a model: farm render (runs/finish_video.sh, then it composes the video). runs/night.sh waits for the Haiku run, builds results + site data, recomposes the video, then after 06:24 fills Haiku gaps and starts the Opus run (144 episodes, one_shot/kernel/full) into runs/hidden_opus.jsonl.
Next steps:
1. Look at every shot of renders/demo.mp4 (cold open, ghost outlines, new s11 orbit, 24-arm shot, ladder), fix, copy to site/media/demo.mp4, refresh poster.jpg, send the user the video.
2. Page: replace the small clips section with the 24-arm shot as a looping video; remove site/media/full_*.mp4 and the CLIPS code. Check desktop and phone (serve with `python3 -m http.server 8765 --directory site`; the preview pane blocks side files on file://).
3. Final numbers (3 attempts, pass^3, then Opus) into README table, PROPOSAL.md, page text ("Skills did the heavy lifting" paragraph is hand-written: check it against results/RESULTS.md).
4. pytest, commit, push. Tell the user to check the RFE portal: the application is due Dec 22.

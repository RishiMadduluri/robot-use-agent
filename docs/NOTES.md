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

## State, Dec 22 07:00
Finished: Haiku (1,008 episodes) and Opus (144) evaluations, final report, page, README, PROPOSAL.md, third video cut (58 s). Nothing is running.
Perfect rows now use a Wilson interval over cells (rua/stats.py).
Open: the user checks the RFE portal (application due Dec 22; form, limits and closing time not seen by Claude) and decides whether anything becomes public.

- Dec 22, midday: Markdown files moved to docs/ (README.md stays at the root). site/index.html is now built: edit site/page.html, then run site/build.py. Reason: with side files, the videos and replay did not load when the page was opened alone or in the Claude preview pane.

- Dec 22, afternoon: the HTML project page (site/) and its browser replay (web/, blender/lite.py) were removed; the README now holds all videos and results. Last commit with them: afc0562. Files are in media/: demo.mp4 (6 MB), demo_hq.mp4 (19 MB, copy renders/demo.mp4 here after recomposing), farm.mp4. Rebuild the clips with `bash video/gifs.sh` and the chart with `python -m rua.figure`. Older notes above that mention site/ or web/ are out of date.

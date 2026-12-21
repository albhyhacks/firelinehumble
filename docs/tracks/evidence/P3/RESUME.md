# Checkpoint, 21 Dec 2026: P3 finished 20:45 IST. Result in ../../TRACKER.md. The notes below are for re-running.

Running offline as the user service `fireline-p3`: growth benchmark G, forecasting benchmark F (with year, region and 30 km
checks), latency, then the test suite. Nothing needs the network. **The sealed fires are not scored; do not run
`tools/holdout_score.py`.**

```sh
cd /home/visshal/humblehack/firelinehumble
systemctl --user status fireline-p3          # running?
tail -f docs/tracks/evidence/P3/run.log      # progress
# if it stopped (reboot, crash): start it again, finished steps are reused
systemd-run --user --unit=fireline-p3 --collect --working-directory="$PWD" \
  -p StandardOutput=append:"$PWD"/docs/tracks/evidence/P3/run.log -p StandardError=inherit sh docs/tracks/evidence/P3/run_p3.sh
# or simply:  sh docs/tracks/evidence/P3/run_p3.sh
```

Finished when `run.log` ends with `finished`. Outputs, all in this folder: `results_G.json`, `results_F.json` (verdict under
`go_checks`, chosen model under `adopted`), `latency.json`, `tests_idle.log`.

**Still to do by hand afterwards:** read the results against `../../PROTOCOL_P3.md`; update `../../ISSUES.md` (I01, I11 closed
by the compile-cache fix, I20) and `../../TRACKER.md`; commit this folder. Do not change the protocol after reading results.

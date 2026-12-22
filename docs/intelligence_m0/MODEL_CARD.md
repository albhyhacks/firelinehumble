# Fireline baseline model card

Version: Git `984b1a668ae866e97b096eb73347e65487e54aac`, with artifact hashes in `baseline_manifest.json`.

Purpose: offline research simulation of fire growth and crew strategies, plus ranking of likely satellite fire detections in the Nilgiris. Inputs include terrain, fuel assumptions, moisture, wind and an observed initial fire. The ignition models use weather, vegetation, roads and optionally fire history. Output risk shades are relative. The spread engine provides stochastic burn maps and the planner compares simulated actions.

Evaluation: the saved 2024–25 detection table and 48 Portuguese historical incident replays support the provisional metrics in `STATUS.md`. The six-crew comparison uses synthetic fires. No verified prospective forecast cutoff, local Nilgiris progression ground truth, organizer metric or operational validation is available. The Portuguese fire sample contains large incidents with uncertain suppression histories and broad-scale weather.

Known limitations: current spread strongly underpredicts observed additional burned area on the saved historical replay, calibration and local transfer are unverified, observed same-day weather may enter detection features, and original demo reproducibility and timing tests fail in this environment. Do not use these outputs for real crew dispatch or evacuation.

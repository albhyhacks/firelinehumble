# M0 measurement contract

## Existing tasks

| Task | Target, issue time and horizon | Geometry and missingness | Current metric |
|---|---|---|---|
| New-fire detection | First clustered VIIRS thermal detection on one January–May day. The code uses same-day weather summaries, so a valid prospective issue time is UNKNOWN. | Nilgiris 100 m cells, UTM zone 43N for preparation. Background cell-days are sampled and not verified negatives. | Average precision, ROC AUC, top 5% recall and weighted score calibration. Positive prevalence depends on sampling. |
| Portuguese spread replay | Additional burned cells after the mapped initial shape at minute zero, through each event's first follow-up outline at 60–705 minutes. Weather issue time and suppression history are UNKNOWN. | 64×64 at 100 m, one hectare per cell. Existing scorer excludes initial and nonburnable cells. Mapped mask outside/unknown semantics require audit. | Per-event AP, AUC, IoU at probability 0.5, median simulated/new observed area ratio. Mean across 48 incidents. Two hundred stochastic runs per incident are repeated predictions, not 9,600 independent observations. |
| Synthetic dispatch | Burned area after 12 hours, six crews beginning at minute 120. | 100 seeds, 35 fires ended before crews start, 65 paired comparisons. | Paired burned hectares, wins/losses/ties and fire-level bootstrap interval. |

The snapshot contract defines row zero north, east/north wind components in m/s, elevation and road distance in m, moisture and density fractions, ten-minute reporting and no-data rejection for input arrays. It has no georeferenced affine or absolute issue timestamp in the core `Snapshot`. The official organizer schema, spatial/temporal target, data rights and competition metric are UNKNOWN. Repository dataset registry says the core package is still pending. All above metrics are provisional project metrics. No competition performance claim is supported.

## Integrity findings

The historical scorer uses the event-specific `minute` from each `_mapped.npz` as the simulation duration, so the reported area ratio is not an obvious full-duration versus truncated-duration error. However, exact alignment of observed and predicted start boundaries, weather available at issue time, suppression, unknown cells and event footprint is unverified. The 48 events were already used as a final test in the original project and later inspected. Treat them as diagnosed development evidence for future work. A fresh final holdout is required for a qualified candidate.

The daily risk table includes same-day maximum wind and temperature and minimum humidity. Their availability before a forecast issue time is unverified. The Ooty screen uses a fixed March 2024 feature table and changes wind speed alone. These are unresolved prospective evaluation issues.

M1 must freeze split IDs and a cutoff-aware evaluator before any candidate fitting. No M1 split or threshold is declared qualified here.

The [public OOTY HACKS site](https://ootyhacks.hackhere.in/) was checked on 20 December 2026. It identifies The Fireline and broad topics but says the complete problem statement, datasets and evaluation brief are revealed at kickoff. The public page provides no scoring protocol. The on-site brief has not been supplied in this workspace.

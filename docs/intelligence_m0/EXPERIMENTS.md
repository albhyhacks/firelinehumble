# M0 experiment record

Hypothesis: the previous audit's saved baseline figures can be independently reproduced without modifying the model. `capture_baseline.py` loaded the two serialized estimators, recomputed 2024–25 scores and recorded their hashes. `summarize_saved.py` recomputed paired synthetic statistics and extracted per-incident historical figures from the saved reference. The earlier audit also reran all 48 × 200 historical simulations and obtained byte-identical reference output. That earlier audit log was temporary, so this sprint relies on the saved per-incident reference rather than claiming a newly repeated run.

Results: Ooty AP 0.0970134, AUC 0.8330063. General AP 0.0491558, AUC 0.7030554. Historical median simulated/observed area ratio 0.102. Synthetic mean improvement 3.615 ha over nearest dispatch. The demo fixture expects 43 ha while a replay in this environment previously produced 39 ha. A separate wind responsiveness test previously exceeded its three-second budget, with 3.04 and 3.45 second observations. Both failures remain unresolved. No candidate change was made.

Decision: retain the baseline, mark M0 BLOCKED on the missing official contract and observation matching, and stop before M1.

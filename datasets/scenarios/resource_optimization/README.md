# Resource optimization

Use [G01 paired intervention scenarios](intervention_scenarios.md) to quantify how allocation policy changes outcomes within the simulator. [F01 agent traces](../multi_agent_coordination/generated_agent_scenarios.md), [E01 vulnerability](../vulnerability_prediction/vulnerability_layer.md) and [A01 operational rules](../../common/organizer_datasets.md) provide outcomes, objectives and constraints.

| Proposed scenario family | Common inputs | Task-specific support |
| --- | --- | --- |
| Limited resources and depletion | A01 | G01 paired policies and F01 consumption traces |
| Multiple simultaneous fronts | A01, [A04 weather](../../common/era5.md) | G01, [C03](../fire_propagation/fireline_synthetic_dataset.md) |
| Restricted movement and cooldown | [A06 OSM](../../common/openstreetmap.md), [A02 DEM](../../common/copernicus_dem.md), A01 | F01 constraints and G01 trajectories |
| Changing weather and high-risk assets | A04, [A03 WorldCover](../../common/esa_worldcover.md), A06 | E01 risk, C03 fire state and G01 strategy performance |

Use the same initial fire, terrain, weather schedule, unit resources and exogenous random draws across each policy pair. Preserve action-dependent effects, lock policy settings before final evaluations and keep all policies for a scenario in one split. Compare rule-based dispatch with constrained or multiobjective planning. Log strategy choices, state, actions and resource consumption. Report paired total burned area, containment time with censoring, travel distance, use of resources, coordination and priority coverage. Include scenario-level uncertainty and failure cases. Acquire organizer rules and verify replay, then generate development pairs and reserve full unseen scenario families. Results depend on the simulator’s physical and operational realism.

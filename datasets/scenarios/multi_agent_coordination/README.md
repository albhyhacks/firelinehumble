# Multi-agent coordination

Use [F01 generated agent scenarios](generated_agent_scenarios.md) to assess simultaneous units sharing objectives, finite resources and constrained motion. [A01 organizer operations](../../common/organizer_datasets.md) determines capacities, movement rules and cooldowns. The logs are simulated operational traces.

| Proposed scenario family | Common inputs | Task-specific support |
| --- | --- | --- |
| Limited units and resource depletion | A01 | F01 resources and action logs, [G01](../resource_optimization/intervention_scenarios.md) paired evaluation |
| Multiple simultaneous fronts | A01, [A04 ERA5](../../common/era5.md) | F01 and [C03](../fire_propagation/fireline_synthetic_dataset.md) fire state |
| Restricted movement | [A06 OSM](../../common/openstreetmap.md), [A02 DEM](../../common/copernicus_dem.md), A01 | F01 paths and action masks |
| Cooldown constraints and changing environment | A01, A04 | F01 cooldown/action logs and C03 weather-driven fire state |

Prepare passable routes, movement durations, capacities and event time bookkeeping. Generate trajectories and observable fire/weather state for policies, with feasible actions and outcome logs. Start with rule-based dispatch and constrained assignment. Reinforcement learning is optional if justified by a defined state/action/reward design and sufficient varied scenarios. Validate by deterministic replay, test action feasibility and report response latency, coverage, conflict rate, resource use, path length and constraint compliance on whole held-out scenarios. Exclude future weather, true hidden fuel and simulator random state from policy observations. Acquire organizer operations before generating traces; provisional experiments stay labelled synthetic and inherit documented assumptions.

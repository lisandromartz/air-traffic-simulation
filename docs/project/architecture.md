# Architecture

The project follows a modular architecture that separates data processing, statistical analysis, simulation, experimentation and visualization.

```text
Historical data
      │
      ▼
Data preprocessing
      │
      ▼
Statistical analysis
      │
      ▼
Traffic-generation models
      │
      ▼
Discrete-event simulation
      │
      ├── Airports
      ├── Flights
      ├── Capacity resources
      ├── Operational delays
      └── Disruption events
      │
      ▼
Scenario experiments
      │
      ▼
Analysis and validation
```

## Main components

### Data

Responsible for loading, cleaning and transforming historical flight movement data.

### Analysis

Responsible for the statistical characterization of historical traffic and the construction of traffic-generation models.

### Simulation

Contains the discrete-event simulation implemented using SimPy.

It represents airports, flights, resources, delays, queues and disruptions.

The implemented modules live in `argentina_air_traffic.simulation`:

| Module | Responsibility | Uses SimPy |
|---|---|---|
| `inputs` | Loads and validates the traffic profiles and flight times into lookup structures indexed by weekday-hour cell. | No |
| `airport` | `Airport`: a network airport and its capacity, exposed to flights only through `use_runway`. | Yes |
| `flight` | `Flight` (definition and record of a flight), `OperationalTimes` and the `life_cycle` process. | Yes |
| `demand` | Clock-to-cell conversion, sampling functions and the `demand_generator` process. | Yes |

Dependencies go in one direction: `demand` uses `inputs`, `flight` and `airport`, and `flight` uses `airport`. The sampling functions and the loading of inputs do not depend on SimPy, so they can be tested without running a simulation. The modelling choices behind these components are described in [`methodology.md`](methodology.md#51-current-model-demand-flights-and-runway-capacity).

Scenario configuration, result recording and the runner that assembles a simulation are not implemented yet.

### Scenarios

Defines the configurations used to run the different experimental conditions.

### Visualization

Provides plots and other visualizations for historical data, simulation results and comparisons.

## Design principles

* Separate data processing from simulation logic.
* Keep simulation components independent from exploratory notebooks.
* Separate exploratory analysis from reusable code.
* Make simulation experiments reproducible through explicit configuration and random seeds.
* Prefer reusable Python modules over duplicated notebook code.
* Keep scenario definitions separate from the core simulation model.
# Project Overview

## 1. Project Description

Air Traffic Simulation is a data-driven discrete-event simulation project focused on the commercial air transport network in Argentina.

The project aims to develop a simulation model capable of reproducing relevant characteristics of domestic and international air traffic. Historical flight movement data is used to characterize traffic patterns, estimate model parameters and generate stochastic flight demand.

The simulation provides an experimental environment for studying airport operations, capacity constraints and traffic redistribution across a selected network of Argentine airports.

The main focus of the project is to evaluate the potential of La Plata Airport (LPG) to accommodate commercial air traffic normally handled by Aeroparque (AEP) and Ezeiza (EZE) under different capacity constraints.

The simulation provides an experimental framework for analyzing the feasibility and potential impact of redirecting eligible traffic from these airports to LPG.

## 2. Academic Context and Background

This project is developed in the context of the course *Sistemas de Tiempo Real* at the Universidad Nacional de La Plata (UNLP).

It builds upon previous academic work developed in 2023 and continued in 2024.

The historical evolution of the project, including the original Arena implementation and its subsequent extension, is documented in [`background.md`](background.md).

The current iteration revisits the previous simulation models and introduces a more systematic, data-driven methodology.

Its main contributions include:

- More detailed statistical characterization of historical flight movements.
- A revised methodology for probabilistic traffic generation.
- Explicit consideration of domestic and international traffic.
- A discrete-event simulation implemented in Python using SimPy.
- The incorporation of La Plata Airport into the simulated network.
- A renewed analysis of airport capacity and traffic redistribution scenarios.

The previous implementations provide historical and conceptual foundations, but their assumptions and implementation details must not be automatically considered valid for the current model.

## 3. Problem Statement

Commercial air transport depends on the operational capacity of airports and the coordination of aircraft movements across the airport network.

Capacity restrictions at major airports can limit their ability to accommodate normal traffic demand, creating the need to consider alternative arrangements for affected movements.

This project investigates the potential of La Plata Airport (LPG) to accommodate commercial air traffic that would normally operate through Aeroparque (AEP) and Ezeiza (EZE).

The main research interest is to evaluate how traffic redistribution from AEP and EZE to LPG affects the operational capacity of the three airports under different capacity conditions.

Discrete-event simulation provides an experimental framework for comparing scenarios with and without traffic redistribution, identifying the potential benefits and limitations of using La Plata Airport as an alternative.

The study focuses on the capacity of LPG to absorb redirected traffic while considering the operational constraints of the originating and alternative airports.

## 4. Objectives

### 4.1. General Objective

Develop a data-driven discrete-event simulation model to evaluate the potential of La Plata Airport to accommodate commercial air traffic redirected from Aeroparque and Ezeiza under different airport capacity conditions.

### 4.2. Specific Objectives

1. Characterize domestic and international air traffic using historical flight movement data.
2. Identify relevant temporal and spatial patterns in flight movements.
3. Develop probabilistic models to represent flight demand and traffic generation.
4. Establish representative models for flight times and relevant airport operational times.
5. Characterize and implement airport capacity constraints.
6. Develop a discrete-event simulation of the selected airport network.
7. Evaluate different capacity conditions at AEP, EZE and LPG.
8. Investigate traffic redistribution strategies from AEP and EZE to LPG.
9. Compare airport utilization and operational behavior across scenarios with and without traffic redistribution.
10. Verify the correctness of the simulation implementation.
11. Validate simulated behavior against historical observations.

## 5. Scope

### 5.1. System Under Study

The system consists of a selected network of Argentine airports connected through commercial air traffic routes.

The model considers aircraft movements between airports and the operational processes required to represent their movement through the network.

The selected airports, routes, analysis period and traffic inclusion criteria are defined in the corresponding domain and data documentation.

### 5.2. Traffic Types

The project considers both:

- Domestic traffic (cabotage).
- International traffic.

Regular and non-regular commercial movements are relevant to the traffic characterization process.

The treatment of non-regular movements in the probabilistic traffic model and their potential integration with regular traffic remain under investigation. Their inclusion and treatment must follow explicitly documented modeling criteria.

### 5.3. Operational Processes

The conceptual flight lifecycle consists of the following stages:

1. **Pre-departure:** operational time before the flight.
2. **Takeoff:** aircraft departure movement.
3. **Flight:** movement between origin and destination airports.
4. **Landing:** aircraft arrival movement.
5. **Post-arrival:** operational time following arrival.

The current modeling approach distinguishes between operational times and flight duration.

Takeoff and landing are represented as movements that hold airport capacity for a runway occupancy time. This is how airport capacity is currently represented. The occupancy time is not part of the flight duration: the time between takeoff and landing is the occupancy time plus the flight duration. The details are described in [`methodology.md`](methodology.md#51-current-model-demand-flights-and-runway-capacity).

The current approach to estimating flight duration is based on geodesic distance between airports and an assumed average cruising speed. This is a simplified approximation whose justification and limitations must be documented and evaluated.

Pre-departure and post-arrival operational times may be represented through stochastic distributions, given the limited availability of suitable historical information. Their specific distributions and parameters remain to be determined.

The level of detail of each process should be justified by data availability and the objectives of the model.

### 5.4. Airport Capacity

Airport capacity is a central aspect of the project.

The analysis focuses on:

- Aeroparque (AEP).
- Ezeiza (EZE).
- La Plata (LPG).

The model should represent the relevant capacity constraints of these airports and allow different operating conditions to be configured for experimental purposes.

The appropriate capacity definition, operational granularity and representation of arrivals and departures must be established through further investigation and documented modeling decisions.

### 5.5. Experimental Scenarios

The main experimental focus is the evaluation of La Plata Airport as an alternative for accommodating commercial air traffic normally handled by Aeroparque and Ezeiza.

The scenarios are expected to explore:

- Baseline operating conditions at AEP and EZE.
- Different capacity conditions at LPG.
- Reduced capacity at AEP and EZE.
- Operational disruptions affecting individual airports.
- Simultaneous restrictions affecting AEP and EZE.
- Traffic redistribution from AEP and EZE to LPG.
- Comparisons between scenarios with and without traffic redistribution.

The eligibility criteria for traffic redistribution, the specific routing strategies and the precise definition of each scenario must be established separately.

Expanding the study to investigate the broader effects of incorporating LPG as an additional node in the airport network is considered a potential future research direction and is outside the current scope.

### 5.6. Out of Scope

The project is not intended to reproduce a complete real-world Air Traffic Management (ATM) system.

In particular, the model does not aim to implement:

- Real-time air traffic control.
- Detailed aircraft flight dynamics or trajectory optimization.
- Aircraft performance and fuel consumption models.
- Detailed runway, taxiway and terminal layouts unless required by a specific modeling objective.
- Airline scheduling and fleet assignment optimization.

These boundaries may be revisited if a specific research objective justifies expanding the model.

## 6. Methodology

The project follows a data-driven modeling workflow:

1. **Data acquisition:** obtain historical flight movement data and relevant airport metadata.
2. **Data preprocessing:** clean, filter and transform raw datasets into consistent representations.
3. **Statistical characterization:** analyze traffic volumes, temporal patterns, routes and other relevant properties.
4. **Probabilistic modeling:** develop and evaluate stochastic models capable of reproducing observed traffic behavior.
5. **Operational time characterization:** establish representative models for flight duration and airport operational times.
6. **Discrete-event simulation:** implement the airport network, flight lifecycle and operational constraints.
7. **Scenario experimentation:** execute simulations under different airport capacity conditions and traffic redistribution strategies.
8. **Verification and validation:** verify implementation correctness and compare simulated behavior against historical observations.

Each stage should produce documented outputs that support subsequent stages.

Methodological assumptions, statistical decisions and model limitations must be explicitly documented.

## 7. Technology Stack

The project is primarily developed using Python.

Main technologies and tools include:

- Python 3.14
- SimPy — discrete-event simulation.
- Pandas — data manipulation and preprocessing.
- NumPy — numerical computation.
- SciPy — statistical analysis.
- Matplotlib — visualization.
- Jupyter — exploratory data analysis.
- Quarto — academic report development.
- pytest — automated testing.
- Ruff — linting and formatting.
- Pyright — static type checking.
- uv — dependency and environment management.

The technology stack may evolve as the project develops, provided that changes are justified and documented.

## 8. Expected Outcomes

The expected outcomes of the project include:

- A documented and reproducible data preprocessing workflow.
- A statistical characterization of the selected air traffic network.
- Probabilistic models for generating representative flight demand.
- Representative models for flight duration and airport operational times.
- A discrete-event simulation implemented in Python.
- A configurable representation of airport operational capacity.
- A collection of reproducible experimental scenarios.
- Quantitative comparisons between different airport capacity configurations.
- An assessment of LPG's potential to accommodate redirected traffic from AEP and EZE under different capacity conditions.
- Verification and validation results.
- An academic report documenting the methodology, implementation and findings.

## 9. Project Principles

The following principles guide the development of the project:

### Data-driven modeling

Model behavior and parameters should be grounded in historical observations whenever suitable data is available.

### Scientific rigor

Empirical observations, modeling assumptions, hypotheses and implementation decisions must be clearly distinguished.

### Reproducibility

Data processing, statistical analysis and simulation experiments should be reproducible through documented configurations, controlled random seeds and traceable inputs.

### Incremental development

The model should evolve through independently verifiable stages, avoiding unnecessary complexity before its underlying assumptions have been established.

### Traceability

Important methodological and architectural decisions must be documented, including their rationale, alternatives and consequences.

### Verification and validation

A functioning implementation is not necessarily a valid simulation model. Both software correctness and the representativeness of the modeled system must be evaluated.

## 10. Known Limitations and Open Questions

Several aspects of the model require further investigation or definitive decisions:

- Treatment of non-regular traffic in the probabilistic traffic model.
- Availability and reliability of airport capacity data.
- Appropriate representation of airport capacity and its operational constraints.
- Adequacy of the geodesic distance and average cruising speed approximation for estimating flight duration, and the value of the assumed cruise speed.
- Treatment of very short routes (AEP–FDO, AEP–EZE), possibly positioning flights, for which the approximation yields unrealistic flight times of 1–2 minutes.
- Representativeness of FDO (San Fernando), whose commercial traffic is almost entirely non-scheduled and carries very few passengers.
- Sensitivity of the network to the selection criterion: the cutoff at ten airports separates TUC and USH by less than 0.1 percentage points of the movements, and the ranking depends on the analysis period.
- Treatment of sporadic routes, some with only a few takeoffs over the analysis period, and whether a minimum frequency is required for a route to be simulated.
- Treatment of international traffic and its foreign counterparts in the simulation.
- Availability and representativeness of historical flight-time data.
- Estimation of pre-departure and post-arrival operational times.
- Appropriate stochastic distributions for operational times.
- Appropriate probabilistic distributions for traffic generation, including whether the empirical traffic profiles can be replaced by parametric distributions.
- Treatment of temporal dependence, seasonality and variability in traffic demand, including whether pooling the three IATA summer seasons is justified, and whether the shift of flights between adjacent hours and the persistence of schedules over weeks, found in the residual autocorrelation, need to be modeled.
- Timing of flights within the hour, currently sampled uniformly, and whether the observed distribution of minutes is needed.
- Effect of sampling routes and airports independently, which can group more movements at an airport in one hour than were ever observed.
- Interpretation of the waiting simulated in the baseline scenario, given that observed movement times, which already include real delays, are used as the times at which flights want to move.
- Criteria for determining which flights are eligible for redistribution to or from La Plata.
- Appropriate level of operational detail for the simulation.

These questions should be resolved through documented analysis rather than unsupported assumptions.

## 11. Documentation Map

Detailed project documentation is organized by subject:

| Directory | Responsibility |
|---|---|
| `docs/project/` | Project context, scope, planning and status |
| `docs/domain/` | Air traffic domain concepts and airport network |
| `docs/data/` | Data sources, datasets and preprocessing |
| `docs/modeling/` | Statistical and probabilistic models |
| `docs/simulation/` | Simulation architecture and behavior |
| `docs/validation/` | Verification and validation methodology |
| `docs/project/decisions/` | Architectural and methodological decisions |

The repository's `AGENTS.md` defines how AI coding agents should interact with the project and how they should navigate this documentation.

This document provides a high-level introduction. It is not intended to replace the detailed technical documentation or the academic report.
# Methodology

## 1. Overview

The project follows a data-driven discrete-event simulation methodology.

Historical flight movement data is processed and statistically analyzed to characterize commercial air traffic. The resulting traffic models are then used to generate stochastic demand in a simulation of the selected airport network.

The overall workflow is:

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
      ▼
Scenario experiments
      │
      ▼
Analysis and validation
```

## 2. Data preprocessing

Historical flight movement data is cleaned and transformed before being used for analysis.

The preprocessing stage includes:

* selecting the relevant flight classifications;
* selecting the airports included in the study;
* distinguishing domestic and international movements;
* distinguishing departures and arrivals;
* standardizing timestamps;
* selecting the analysis period; and
* aggregating movements into suitable temporal and spatial units.

The resulting datasets are used as the basis for both statistical analysis and model calibration.

The criteria currently applied are listed below, in the order they are applied. They are implemented in `argentina_air_traffic.data.preprocessing`, and their effect on the data is shown in `notebooks/data_exploration.ipynb`. Data sources and column translations are documented in [`data/README.md`](../../data/README.md).

1. **Commercial traffic.** Only the scheduled (*Regular*) and non-scheduled (*No Regular*) flight classes are kept. How non-scheduled traffic enters the traffic model is still an open question.
2. **Self-loops.** Movements whose airport and counterpart are the same are removed. Their purpose is unknown, and they do not represent movement between airports.
3. **Timestamps.** The source records UTC dates and times. They are parsed as UTC into a canonical `timestamp_utc`, from which `timestamp_local` (America/Argentina/Buenos_Aires, UTC−3) is derived for time-of-day and day-of-week analysis.
4. **Analysis period.** The IATA summer season of each year from 2023 to 2025, as the half-open UTC interval `[last Sunday of March 00:00, last Sunday of October 00:00)`. This restricts the analysis to a consistent schedule period.
5. **Airport network.** The selected airports are the ten with the most commercial movements **within the analysis period**: AEP, EZE, COR, MDZ, BRC, SLA, IGR, NQN, FDO and TUC (IATA codes; `argentina_air_traffic.config`). The period is applied before the selection so that the network represents the same data the model is calibrated with. Movements are kept when their airport belongs to the network and, for domestic movements, their counterpart does too. International movements are kept whatever their foreign counterpart.

   The choice of period affects the selection. Over the full 2023–2025 period, USH (Ushuaia) would be included instead of TUC (Tucumán). Its tourist peak falls in the southern summer, which is outside the IATA summer season. The two airports differ by less than 0.1 percentage points of the movements, so the cutoff at ten airports is a convention rather than a natural break in the data.

### 2.1. Routes

Routes are **directed** airport pairs: A → B and B → A are different routes. Observed routes are extracted from domestic takeoffs in the analysis period, where the airport is the origin and the counterpart the destination. Each route records its number of observed takeoffs. That count is not needed for distances, but it shows how frequent the route is: frequencies range from a single takeoff (IGR ↔ MDZ) to several thousand (AEP → COR).

La Plata (LPG) has no commercial traffic in the data. Since redistribution scenarios need routes between LPG and the rest of the network, both directions between LPG and every network airport are added as **non-observed** candidate routes.

### 2.2. Flight time approximation

This is a **working assumption**, not a validated model. Flight time is approximated as

$$
t_{\text{flight,min}} = \frac{60 \cdot d_{\text{geodesic,km}}}{v_{\text{cruise,km/h}}}
$$

where $d$ is the WGS-84 geodesic distance between the airports' reference points (`geopy`) and $v$ is a single assumed cruise speed for all routes (`config.ASSUMED_CRUISE_SPEED_KMH`). Distances are static route attributes, computed once and not recalculated during simulation runs.

Limitations:

* The geodesic distance is not the distance actually flown. It ignores airways, detours, departure and arrival procedures and operating conditions.
* A constant cruise speed ignores climb and descent. The approximation is weakest on short routes: AEP–FDO (about 20 km) and AEP–EZE (about 31 km) yield 1–2 minutes.
* The cruise speed is not estimated from data. A possible refinement is a representative speed per route, derived from the aircraft types operating it.

## 3. Traffic characterization

The observed traffic is analyzed to identify its main spatial and temporal characteristics.

The analysis considers variables such as:

* airport;
* origin and destination;
* movement type;
* day of week; and
* hour of day.

Particular attention is given to route-specific traffic profiles and their variation throughout the week.

Temporal dependence in the observed traffic may also be analyzed where relevant.

## 4. Probabilistic traffic model

The statistical analysis is used to construct stochastic models of flight demand.

The initial approach considers the number of flights associated with a given route, day of week and hour.

Depending on the characteristics of the observed data, different probability models may be evaluated to reproduce the frequency and temporal distribution of flight movements.

The selected models will be calibrated using historical observations and their assumptions will be documented explicitly.

### 4.1. Current approach: empirical traffic profiles

This is a **working approach** to feed the first version of the simulation, not a validated model. It is implemented in `argentina_air_traffic.traffic.profiles` and built in `notebooks/traffic_profiles.ipynb`.

Let $X(c, d, h)$ be the number of flights of a key $c$ in one hour $h$ of a weekday $d$, in local time. For every weekday-hour cell, the profile is the **empirical distribution** $P(X = k)$, estimated from a complete hourly grid of the analysis period that includes the hours without flights. The simulation samples the number of flights of each hour from the cell's distribution.

* **Domestic traffic:** one profile per directed route, built from takeoffs. Landings are not generated separately, since each flight lands at its destination after its flight time. Observed landings are kept for validation.
* **International traffic:** one profile per network airport and direction (takeoffs to and landings from abroad), aggregating all foreign counterparts, which are not simulated.
* Scheduled and non-scheduled flights are counted together.
* Flights are independent entities. Aircraft are not tracked across flights, since the data does not link takeoffs and landings of the same aircraft.

The full distribution is used instead of the expected count $E[X]$ or the occurrence probability $P(X \geq 1)$. The probability of occurrence cannot represent hours with several flights on the same route or at the same airport, which are common on busy routes.

Working assumptions and deferred analyses:

* **Pooled seasons.** The three IATA summer seasons are pooled, which gives 91 observations per cell. Domestic traffic in 2024 was about 13 % lower than in 2023 and 2025, so pooling mixes slightly different demand levels. Comparing the profiles across seasons is deferred.
* **Empirical vs. parametric distributions.** Comparing the empirical distributions against parametric ones (e.g. Poisson) is deferred. A preliminary check found that active cells are underdispersed (median variance-to-mean ratio of about 0.77), which is consistent with scheduled traffic and does not support a Poisson or negative binomial model without further analysis.
* **Temporal dependence.** Sampling each hour from its cell assumes that hourly counts are independent once their weekday-hour cell is known. The daily and weekly periodicity that dominates the autocorrelation of the raw hourly series is already captured by the profile, so the raw autocorrelation function (ACF) says little about this assumption, and comparing raw ACFs of simulated and observed series is not an informative validation, since the simulation reproduces that periodicity by construction. The assumption is checked instead with the **ACF of the residuals**, the observed counts minus the mean of their cell. The partial autocorrelation function (PACF), used to choose the order of autoregressive models, is not needed while no such model is considered.

  A preliminary, exploratory check on AEP → COR in the 2023 season (5,208 hours; 95 % band ±0.027) found two departures from independence:

  * a negative residual autocorrelation at lag 1 h (−0.13): flights shift between adjacent hours, so independent sampling would overstate variability over windows of two or three hours;
  * a positive residual autocorrelation at weekly lags that decays slowly (+0.31 at 1 week, +0.18 at 4 weeks): schedules persist for several weeks and then change, so a profile pooled over 91 weeks averages different schedules. This is related to the pooling of seasons.

  Whether these effects matter for the simulation results is an open question.

## 5. Discrete-event simulation

The simulation is implemented using SimPy.

The model represents the operational flow of flights through the selected airport network.

The main simulation components are:

* airports;
* flights;
* airport capacity resources;
* operational delays;
* queues;
* flight travel times; and
* disruption events.

Flight demand is generated according to the probabilistic traffic models obtained in the previous stages.

### 5.1. Current model: demand, flights and runway capacity

This is a **working approach** for the first version of the simulation, not a validated model. It is implemented in `argentina_air_traffic.simulation`; the module structure is described in [`architecture.md`](architecture.md#simulation).

**Clock.** Simulation time is measured in minutes, and $t = 0$ is a Monday at 00:00 local time, the reference of the profile cells. The week repeats, so every instant maps to a weekday-hour cell.

**Demand generation.** At the start of every hour, the number of flights of each profile key (§4.1) is sampled from the distribution of the current cell. Each flight then gets a scheduled instant within the hour, sampled **uniformly**. The profiles give the number of flights per hour but not their timing within the hour, so the uniform distribution is a working assumption. Observed schedules tend to cluster at certain minutes, so it may understate peaks over windows shorter than an hour. Keys and hours are sampled independently of each other.

**Scheduled instant.** The scheduled instant of a flight is its **first movement request** in the network: the takeoff request for domestic and outbound international flights, and the landing request for inbound international flights. Since the profiles count observed movements, the scheduled instants reproduce the observed movement times.

The observed times already include the delays of the real operation, but the simulation uses them as the times at which flights **want** to move, and adds its own waiting for capacity. This has two consequences for interpreting results:

* In a baseline scenario with realistic capacity, the simulated waiting should be small, since the observed traffic did operate. Large waiting there points to a capacity representation that is too restrictive, or to the independent sampling grouping more movements in an hour than were ever observed.
* In scenarios with reduced capacity, the additional waiting relative to the baseline is the effect under study.

**Flight life cycle.** Each flight is a SimPy process with the following stages, skipping the movements it does not make in the network:

1. Wait until the scheduled instant.
2. Takeoff: request and hold a runway at the origin.
3. Flight: the route's flight time (§2.2).
4. Landing: request and hold a runway at the destination.
5. Post-arrival: a fixed operational time.

Pre-departure operations happen before the scheduled instant and are **not simulated**, because they use no resource yet. Including them in the process would shift every takeoff by the pre-departure time relative to the profiles. Domestic landings are not sampled: they result from the takeoff, the flight time and the waiting at the destination. International flights have a single movement in the network, since their foreign end is not simulated. Flights are independent entities (§4.1).

**Runway capacity.** Each airport has a SimPy resource with one slot per runway. Every takeoff and landing holds a slot for a fixed **runway occupancy time** and waits in first-come, first-served order when all slots are busy. Takeoffs and landings share the runways. The instant of a movement is the instant its runway is granted. Hourly capacity is not declared: it emerges as runways × 60 / occupancy.

Limitations and pending choices:

* The number of runways and the occupancy time of each airport have not been determined.
* The occupancy time is constant and the same for takeoffs and landings, and runway configuration, separation rules and weather are not represented.
* Pre-departure and post-arrival times are constants, and their values have not been estimated.
* The flight time starts when the aircraft leaves the origin runway, so the time between takeoff and landing is the occupancy time plus the flight time.

## 6. Capacity and disruption scenarios

The simulation is used to evaluate different operating conditions.

A baseline scenario represents normal operation. Additional scenarios introduce capacity reductions or disruptions at selected airports.

Particular attention is given to Aeroparque (AEP) and Ezeiza (EZE), including scenarios in which affected traffic may be redirected to alternative airports.

La Plata Airport (LPG) is incorporated as a potential alternative in these scenarios.

## 7. Experimental analysis

Each scenario is executed using controlled simulation parameters and reproducible random seeds.

The experiments will evaluate relevant system-level indicators, including:

* flight throughput;
* airport utilization;
* redirected flights;
* cancelled flights, where applicable;
* queue lengths;
* waiting times; and
* distribution of traffic across airports.

Multiple replications may be used where necessary to account for stochastic variability.

## 8. Validation

The simulation results are compared with historical observations to evaluate whether the model reproduces relevant characteristics of the observed system.

Validation will consider both aggregate and temporal properties, including:

* total flight volume;
* traffic by airport;
* traffic by route;
* hourly traffic profiles;
* day-of-week patterns; and
* temporal dependence.

The specific validation metrics and acceptance criteria will be defined as the model develops.
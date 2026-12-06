# Choose flight time approximation

- Date: 2026-11-29
- Decision: Approximate flight times from geodesic distance and a single assumed cruise speed, as an initial approach

## Context

The simulation needs a flight time for each route. The movement dataset records takeoffs and landings separately and does not link them, so observed flight durations are not available.

## Decision

As an initial approach:

- Routes are **directed** pairs extracted from the historical movements: A → B and B → A are different routes, even though they share a distance. Candidate routes between La Plata (LPG) and the network are added as non-observed routes.
- The distance of each route is the WGS-84 **geodesic distance** between the airports' reference points, computed with `geopy.distance.geodesic`.
- Distances are **static** route attributes, computed once and not recalculated during simulation runs.
- Flight time is `t = 60 · d / v` minutes, with a **single global cruise speed** `v`.

The value of `v` is a **working assumption**, not part of this decision. The current value is `config.ASSUMED_CRUISE_SPEED_KMH`.

## Rationale

- It only needs airport coordinates, which are available for every network airport, including LPG.
- It is simple and transparent, which suits a first model whose other components are still being defined.
- Keeping distances static avoids repeated computation and keeps simulation runs deterministic with respect to route data.

## Alternatives considered

### Observed flight durations

Would be the most representative option, but the dataset does not link the takeoff and landing of a flight.

### Route-specific cruise speed

Estimate a representative speed per route from the aircraft types that operate it. Deferred as a possible refinement.

### Fixed time component

Add a fixed time per flight to account for climb, descent and procedures (`t = t₀ + 60 · d / v`). Not adopted yet. It is the natural candidate if short-route times prove unrealistic.

## Consequences

### Positive

- Every route, observed or candidate, has a flight time.
- The approximation can be replaced without changing the route data structure.

### Negative

- Geodesic distance underestimates the distance actually flown, which ignores airways, detours and procedures.
- Short routes get unrealistically short times: about 1.5 min for AEP–FDO and 2.3 min for AEP–EZE at 800 km/h.
- Results depend on an assumed speed that has not been estimated from data.

## Reassessment

Revisit this decision when operational times are modeled, or if validation shows that flight times materially affect the results.

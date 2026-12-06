# Choose data naming conventions

- Date: 2026-11-29
- Decision: Identify airports by IATA code and translate dataset columns and categorical values to English

## Context

The sources identify airports with different codes:

- The ANAC movement dataset uses local FAA codes for Argentine airports (AER, PTA) and ICAO codes for foreign ones.
- The geolocated airport list uses ICAO codes (SABE, SADL).
- The project documentation uses IATA codes (AEP, EZE, LPG).

The movement dataset also uses Spanish column names and categorical values (`Tipo de Movimiento`, `Despegue`), while the code and documentation are written in English.

## Decision

1. Airports are identified by **IATA code** throughout the code, derived datasets and simulation. FAA and ICAO codes remain attributes of the airport catalog. The FAA-to-IATA mapping comes from the *Lista de Aeropuertos* catalog.
2. Foreign counterparts of international movements keep the code given by the source (usually ICAO) until the treatment of international traffic is defined.
3. On loading, dataset columns are renamed to English `snake_case`, and categorical values are mapped to English through explicit dictionaries. An unmapped value raises an error.

The mappings are documented in [`data/README.md`](../../../data/README.md).

## Rationale

- IATA codes match the documentation and are the most recognizable codes, while the FAA codes of the dataset differ from them (AER/AEP, PTA/LPG).
- A single identifier avoids mixing code systems inside the model.
- Translating both columns and values keeps the code in one language. Explicit dictionaries keep the translation traceable to the source and detect new or changed values.

## Alternatives considered

### ICAO codes

Unique worldwide and used by the sources for foreign airports. Not selected because they are less readable (SABE, SADL) and differ from the documentation.

### FAA codes

Used by the movement dataset, so no mapping would be needed. Not selected because they differ from the documentation and are local to Argentina.

### Translate only column names

More literal with respect to the source, but it would leave Spanish values (`"Despegue"`) mixed into English code.

## Consequences

### Positive

- Consistent identifiers across documentation, code and results.
- Schema or value changes in new source releases fail loudly.

### Negative

- Every network airport must have an IATA code in the catalog; the loader rejects those without one.
- The translation dictionaries must be maintained if the source adds new categories.

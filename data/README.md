# Data

This directory contains the datasets and derived data used by the air traffic simulation project.

## Data sources

When a dataset is published both on the publisher's own portal and on [Datos Argentina](https://datos.gob.ar/) (the national catalog that aggregates government portals), the publisher's portal is the primary source and Datos Argentina is listed as a mirror.

None of the original files are included in this repository. Place them in `data/raw/` with the file names listed below.

### ANAC landings and takeoffs

- **Provider:** Administración Nacional de Aviación Civil (ANAC)
- **Maintainer:** Dirección Nacional de Desarrollo Tecnológico, Secretaría de Transporte
- **Dataset:** [Aterrizajes y despegues procesados por ANAC](https://datos.transporte.gob.ar/dataset/aterrizajes-y-despegues-procesados-por-la-administracion-nacional-de-aviacion-civil-anac)
- **Mirror:** [Datos Argentina](https://datos.gob.ar/dataset/aterrizajes-y-despegues-procesados-por-la-administracion-nacional-de-aviacion-civil-anac)
- **Access date:** 2026-09-17
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Files:**
  - `202312-informe-ministerio-actualizado-dic.csv`
  - `202412-informe-ministerio-actualizado-dic-final.csv`
  - `202512-informe-ministerio-actualizado-dic-final.csv`

One row per takeoff or landing. Only records from 2023 to 2025 are used. The files use `;` as separator and a decimal comma.

### Airport list (`aeropuertos_detalle.csv`)

- **Provider:** Ministerio de Transporte
- **Dataset:** [Lista de Aeropuertos](https://datos.transporte.gob.ar/dataset/lista-aeropuertos)
- **Mirror:** [Datos Argentina](https://datos.gob.ar/dataset/lista-aeropuertos)
- **Access date:** 2026-11-29
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Description:** Aerodromes, aerodromes of the national airport system (SNA) and heliports.

The project's source of airport codes (FAA, ICAO, IATA) and coordinates. Known quirk: the `latitud` and `longitud` columns are in decimal degrees but **swapped** (`latitud` holds longitudes). The loader corrects this, and the DMS column `coordenadas` is used to verify it.

### Geolocated airports (`aeropuertos.csv`)

- **Provider:** Subsecretaría de Turismo, Dirección de Mercados y Estadísticas, with data from ANAC's Sistema Integrado de Aviación Civil (SIAC)
- **Dataset:** [Conectividad Aérea](https://datos.gob.ar/dataset/conectividad-aerea), resource "Aeropuertos"
- **Access date:** 2026-11-29
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Description:** Geolocated list of the Argentine airports present in the aggregated *Conectividad Aérea* database.

Used only as an independent reference to validate catalog coordinates. It does not include La Plata (LPG).

## Data processing

Loading and preprocessing are implemented in `argentina_air_traffic.data`. The filtering criteria and their rationale are described in [`docs/project/methodology.md`](../docs/project/methodology.md#2-data-preprocessing).

### Translation

On loading, column names are translated to English `snake_case` and categorical values are mapped through explicit dictionaries (`argentina_air_traffic.data.loader`). An unmapped value raises an error, so changes in new source releases are detected.

| Source column | Project column | Value mapping |
|---|---|---|
| Fecha UTC, Hora UTC | `date_utc`, `time_utc` | Replaced by `timestamp_utc` and `timestamp_local` during preprocessing. |
| Clase de Vuelo (todos los vuelos) | `flight_class` | Regular → `scheduled`, No Regular → `non_scheduled`, Trabajo Aéreo → `aerial_work`, Vuelo Escuela → `flight_school`, Vuelo de Adiestramiento → `training`, Vuelo Oficial Nacional/Extranjero → `government_national`/`government_foreign`, Vuelo Privado con Matrícula Nacional/Extranjera → `private_national_registration`/`private_foreign_registration` |
| Clasificación Vuelo | `flight_scope` | Doméstico → `domestic`, Internacional → `international` |
| Tipo de Movimiento | `movement_type` | Despegue → `takeoff`, Aterrizaje → `landing` |
| Aeropuerto | `airport_faa` | — |
| Origen / Destino | `counterpart_code` | — |
| Aerolinea Nombre | `airline` | — |
| Aeronave | `aircraft` | — |
| Pasajeros | `passengers` | Integer |
| PAX | `pax` | Float (half values for domestic movements) |
| Calidad dato | `data_quality` | DEFINITIVO → `final` |

Airports are identified by IATA code inside the project. The FAA codes of the movement dataset are mapped to IATA through the airport list.

### Derived datasets

| File | Produced by | Content |
|---|---|---|
| `processed/routes.csv` | `notebooks/data_exploration.ipynb` | Directed routes of the network: observed routes and non-observed candidate routes to LPG, with takeoff counts, geodesic distance, approximate flight time and the cruise speed assumed. |
| `processed/domestic_flight_distribution.csv` | `notebooks/traffic_profiles.ipynb` | Empirical distribution of domestic takeoffs per hour, by directed route (`origin`, `destination`), `weekday` (0 = Monday) and local `hour`. Each row gives `probability` for a number of `flights`; each cell sums to one. |
| `processed/international_flight_distribution.csv` | `notebooks/traffic_profiles.ipynb` | Same structure, by network `airport` and `movement_type` (takeoffs to and landings from abroad). |

## Directory structure

```text
data/
├── raw/
│   └── Original datasets
│
├── processed/
│   └── Derived datasets used by analysis and simulation
│
└── README.md
```

## Reproducibility

Raw datasets are not stored in the repository when their size or distribution conditions make repository storage impractical. Users should obtain those datasets from their official sources and place the corresponding files in `data/raw/`.

Derived datasets are generated from the raw data through the project's data-processing workflow. The transformations applied to the original data should be documented.

Each dataset used by the project should document:

* data provider;
* dataset name;
* source;
* access date;
* applicable license; and
* relevant transformations.
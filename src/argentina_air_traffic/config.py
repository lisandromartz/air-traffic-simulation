"""Project-wide analysis configuration.

Values here are inputs to the data pipeline, not results. Each one is either an
established decision or an explicitly marked working assumption (see
``docs/project/decisions/`` and ``docs/project/methodology.md``).
"""

# Airports are identified by IATA code throughout the project.

# The ten airports with the most commercial movements within the analysis
# period (data_exploration notebook), in descending order.
NETWORK_AIRPORTS: tuple[str, ...] = (
    "AEP",
    "EZE",
    "COR",
    "MDZ",
    "BRC",
    "SLA",
    "IGR",
    "NQN",
    "FDO",
    "TUC",
)

# Alternative airport under study. It has no commercial history in the data, so
# its routes are added as non-observed candidates.
CANDIDATE_AIRPORT: str = "LPG"

# Years whose IATA summer season is analyzed.
ANALYSIS_YEARS: tuple[int, ...] = (2023, 2024, 2025)

# Time zone used to derive local timestamps from the UTC source data.
LOCAL_TIMEZONE: str = "America/Argentina/Buenos_Aires"

# WORKING ASSUMPTION: global average cruise speed used to approximate flight
# time from geodesic distance. Not estimated from data.
ASSUMED_CRUISE_SPEED_KMH: float = 800.0

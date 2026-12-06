"""Constants for the Orangetheory Fitness integration."""

from datetime import timedelta

DOMAIN = "orangetheory"

# OTF data only changes after a class, so there is no point in asking more often.
UPDATE_INTERVAL = timedelta(minutes=60)

# Bookings window fetched on every update.
LOOKBACK_DAYS = 31
LOOKAHEAD_DAYS = 30

# Folder (inside Home Assistant's .storage) where the library keeps its login tokens.
CACHE_SUBDIR = "orangetheory"

# Package path of the bundled copy of otf-api.
LIBRARY = "custom_components.orangetheory.otf_api"

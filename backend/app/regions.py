"""Shared groupings used by the audience picker, dashboard filters and CSV export."""

REGION_GROUPS = {
    "india-north": ("India: North", ["Delhi NCR", "Chandigarh", "Lucknow", "Jaipur"]),
    "india-south": ("India: South", ["Bengaluru", "Chennai", "Hyderabad", "Kochi"]),
    "india-west": ("India: West", ["Mumbai", "Pune", "Ahmedabad", "Bhopal"]),
    "india-east": ("India: East", ["Kolkata", "Guwahati", "Patna"]),
    "middle-east": ("Middle East", ["Dubai", "Riyadh"]),
    "europe": ("Europe", ["London", "Paris", "Berlin"]),
    "americas": ("Americas", ["New York", "Houston", "Toronto", "São Paulo", "Mexico City"]),
    "asia-pacific": ("Asia-Pacific", ["Tokyo", "Seoul", "Jakarta", "Sydney"]),
    "africa": ("Africa", ["Lagos", "Johannesburg"]),
}
REGION_OF_CITY = {city: gid for gid, (_, cities) in REGION_GROUPS.items() for city in cities}

# Fitzpatrick 1-6 grouped so every band has enough people to compare
TONE_BANDS = {
    "light": ("Light (I-II)", (1, 2)),
    "medium": ("Medium (III-IV)", (3, 4)),
    "deep": ("Deep (V-VI)", (5, 6)),
}
TONE_OF_FITZ = {f: tid for tid, (_, fs) in TONE_BANDS.items() for f in fs}

AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55+"]
SKIN_TYPES = ["oily", "combination", "normal", "dry", "sensitive"]

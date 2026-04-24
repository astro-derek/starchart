"""Common-name lookup for well-known deep-sky objects.

The keys match the catalog identifier as it appears in our `RenderObject.name`
field after the Messier-space fix in `render_catalog.py` (e.g. "M42", not "M 42").
NGC/IC keys use the form printed on the chart (e.g. "NGC7000").
"""

from __future__ import annotations

DSO_COMMON_NAMES: dict[str, str] = {
    # Messier highlights
    "M1": "Crab Nebula",
    "M8": "Lagoon Nebula",
    "M11": "Wild Duck Cluster",
    "M13": "Hercules Cluster",
    "M16": "Eagle Nebula",
    "M17": "Omega Nebula",
    "M20": "Trifid Nebula",
    "M27": "Dumbbell Nebula",
    "M31": "Andromeda Galaxy",
    "M33": "Triangulum Galaxy",
    "M42": "Orion Nebula",
    "M44": "Beehive",
    "M45": "Pleiades",
    "M51": "Whirlpool Galaxy",
    "M57": "Ring Nebula",
    "M64": "Black Eye Galaxy",
    "M65": "Leo Triplet",
    "M81": "Bode's Galaxy",
    "M82": "Cigar Galaxy",
    "M97": "Owl Nebula",
    "M101": "Pinwheel Galaxy",
    "M104": "Sombrero Galaxy",
    "M108": "Surfboard Galaxy",
    "M109": "Vacuum Cleaner",

    # Famous NGC objects
    "NGC224": "Andromeda Galaxy",
    "NGC598": "Triangulum Galaxy",
    "NGC650": "Little Dumbbell",
    "NGC869": "Double Cluster (h Persei)",
    "NGC884": "Double Cluster (chi Persei)",
    "NGC891": "Silver Sliver",
    "NGC1499": "California Nebula",
    "NGC1976": "Orion Nebula",
    "NGC2070": "Tarantula Nebula",
    "NGC2237": "Rosette Nebula",
    "NGC2244": "Rosette Cluster",
    "NGC2264": "Christmas Tree Cluster",
    "NGC2392": "Eskimo Nebula",
    "NGC2403": "Caldwell 7",
    "NGC2683": "UFO Galaxy",
    "NGC3242": "Ghost of Jupiter",
    "NGC3372": "Eta Carinae Nebula",
    "NGC3628": "Hamburger Galaxy",
    "NGC4565": "Needle Galaxy",
    "NGC4631": "Whale Galaxy",
    "NGC5128": "Centaurus A",
    "NGC5139": "Omega Centauri",
    "NGC5907": "Splinter Galaxy",
    "NGC6543": "Cat's Eye Nebula",
    "NGC6611": "Eagle Nebula",
    "NGC6720": "Ring Nebula",
    "NGC6822": "Barnard's Galaxy",
    "NGC6960": "Veil Nebula (West)",
    "NGC6992": "Veil Nebula (East)",
    "NGC7000": "North America Nebula",
    "NGC7009": "Saturn Nebula",
    "NGC7293": "Helix Nebula",
    "NGC7331": "Deer Lick",
    "NGC7635": "Bubble Nebula",
    "NGC7662": "Blue Snowball",
}


def lookup_common_name(catalog_name: str) -> str:
    """Return the common name for the given catalog id, or '' if unknown."""
    if not catalog_name:
        return ""
    return DSO_COMMON_NAMES.get(catalog_name.strip().replace(" ", ""), "")

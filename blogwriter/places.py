"""Where places are: longitude and latitude for the globe technique (video/src/viz/globe.jsx). A table of big cities and
the cloud regions people name in system-design lessons; a place the table does not know is left out of the picture
(never guessed)."""
from typing import List, Optional

# name -> (longitude, latitude)
PLACES = {
    "new york": (-74.0, 40.7), "san francisco": (-122.4, 37.8), "los angeles": (-118.2, 34.1), "chicago": (-87.6, 41.9),
    "seattle": (-122.3, 47.6), "dallas": (-96.8, 32.8), "miami": (-80.2, 25.8), "toronto": (-79.4, 43.7),
    "mexico city": (-99.1, 19.4), "sao paulo": (-46.6, -23.6), "buenos aires": (-58.4, -34.6), "bogota": (-74.1, 4.7),
    "london": (-0.1, 51.5), "paris": (2.35, 48.9), "berlin": (13.4, 52.5), "frankfurt": (8.7, 50.1), "dublin": (-6.3, 53.3),
    "madrid": (-3.7, 40.4), "rome": (12.5, 41.9), "amsterdam": (4.9, 52.4), "stockholm": (18.1, 59.3), "moscow": (37.6, 55.8),
    "istanbul": (29.0, 41.0), "cairo": (31.2, 30.0), "lagos": (3.4, 6.5), "nairobi": (36.8, -1.3), "johannesburg": (28.0, -26.2),
    "cape town": (18.4, -33.9), "dubai": (55.3, 25.3), "riyadh": (46.7, 24.7), "tel aviv": (34.8, 32.1), "tehran": (51.4, 35.7),
    "mumbai": (72.9, 19.1), "delhi": (77.2, 28.6), "bangalore": (77.6, 13.0), "bengaluru": (77.6, 13.0), "hyderabad": (78.5, 17.4),
    "chennai": (80.3, 13.1), "kolkata": (88.4, 22.6), "karachi": (67.0, 24.9), "dhaka": (90.4, 23.8), "singapore": (103.8, 1.35),
    "jakarta": (106.8, -6.2), "bangkok": (100.5, 13.8), "hong kong": (114.2, 22.3), "shanghai": (121.5, 31.2), "beijing": (116.4, 39.9),
    "seoul": (127.0, 37.6), "tokyo": (139.7, 35.7), "osaka": (135.5, 34.7), "manila": (121.0, 14.6), "sydney": (151.2, -33.9),
    "melbourne": (145.0, -37.8), "auckland": (174.8, -36.8), "perth": (115.9, -32.0),
    # cloud regions, by the names the lessons use
    "us-east": (-77.5, 39.0), "us east": (-77.5, 39.0), "virginia": (-77.5, 39.0), "us-west": (-121.9, 45.8), "us west": (-121.9, 45.8),
    "oregon": (-121.9, 45.8), "eu-west": (-6.3, 53.3), "eu west": (-6.3, 53.3), "ireland": (-6.3, 53.3), "eu-central": (8.7, 50.1),
    "ap-south": (72.9, 19.1), "ap south": (72.9, 19.1), "ap-southeast": (103.8, 1.35), "ap southeast": (103.8, 1.35),
    "ap-northeast": (139.7, 35.7), "ap northeast": (139.7, 35.7), "sa-east": (-46.6, -23.6),
    # places history lessons name: ancient cities, battlefields, old names of today's cities
    "athens": (23.73, 37.98), "sparta": (22.43, 37.07), "troy": (26.24, 39.96), "carthage": (10.32, 36.85),
    "alexandria": (29.92, 31.2), "babylon": (44.42, 32.54), "persepolis": (52.89, 29.93), "jerusalem": (35.21, 31.77),
    "constantinople": (28.98, 41.01), "byzantium": (28.98, 41.01), "thermopylae": (22.54, 38.8), "marathon": (23.97, 38.15),
    "actium": (20.73, 38.95), "gaugamela": (43.45, 36.57), "issus": (36.2, 36.8), "cannae": (16.13, 41.31),
    "zama": (9.45, 36.3), "alesia": (4.5, 47.54), "pompeii": (14.49, 40.75), "syracuse": (15.29, 37.08),
    "antioch": (36.16, 36.2), "ur": (46.1, 30.96), "giza": (31.13, 29.98), "thebes": (32.64, 25.7), "luxor": (32.64, 25.7),
    "mohenjo-daro": (68.14, 27.33), "mohenjo daro": (68.14, 27.33), "harappa": (72.86, 30.63), "karakorum": (102.83, 47.2),
    "hastings": (0.57, 50.86), "agincourt": (2.14, 50.46), "tours": (0.69, 47.39), "poitiers": (0.34, 46.58),
    "waterloo": (4.4, 50.68), "austerlitz": (16.76, 49.15), "trafalgar": (-6.03, 36.18), "borodino": (35.82, 55.52),
    "gettysburg": (-77.23, 39.83), "yorktown": (-76.51, 37.24), "stalingrad": (44.52, 48.71), "volgograd": (44.52, 48.71),
    "normandy": (-0.87, 49.37), "verdun": (5.39, 49.16), "somme": (2.7, 50.0), "gallipoli": (26.67, 40.41),
    "dunkirk": (2.38, 51.03), "pearl harbor": (-157.95, 21.36), "hiroshima": (132.46, 34.39), "nagasaki": (129.87, 32.75),
    "auschwitz": (19.2, 50.03), "dresden": (13.74, 51.05), "munich": (11.58, 48.14), "nuremberg": (11.08, 49.45),
    "vienna": (16.37, 48.21), "warsaw": (21.01, 52.23), "versailles": (2.12, 48.8), "st petersburg": (30.32, 59.93),
    "saint petersburg": (30.32, 59.93), "leningrad": (30.32, 59.93), "kyiv": (30.52, 50.45), "kiev": (30.52, 50.45),
    "brussels": (4.35, 50.85), "geneva": (6.14, 46.2), "milan": (9.19, 45.46), "naples": (14.27, 40.85),
    "venice": (12.32, 45.44), "florence": (11.26, 43.77), "genoa": (8.93, 44.41), "aachen": (6.08, 50.78),
    "lisbon": (-9.14, 38.72), "seville": (-5.98, 37.39), "granada": (-3.6, 37.18), "cordoba": (-4.78, 37.89),
    "toledo": (-4.02, 39.86), "edinburgh": (-3.19, 55.95), "york": (-1.08, 53.96), "canterbury": (1.08, 51.28),
    "plymouth": (-4.14, 50.37), "jamestown": (-76.78, 37.21), "boston": (-71.06, 42.36), "philadelphia": (-75.17, 39.95),
    "washington": (-77.04, 38.91), "tenochtitlan": (-99.13, 19.43), "cusco": (-71.97, -13.53), "cuzco": (-71.97, -13.53),
    "baghdad": (44.36, 33.31), "damascus": (36.29, 33.51), "mecca": (39.83, 21.42), "medina": (39.61, 24.47),
    "samarkand": (66.96, 39.65), "kabul": (69.17, 34.53), "lahore": (74.34, 31.55), "panipat": (76.97, 29.39),
    "plassey": (88.25, 23.8), "agra": (78.01, 27.18), "varanasi": (83.0, 25.32), "patna": (85.14, 25.59),
    "pataliputra": (85.14, 25.59), "ujjain": (75.78, 23.18), "hampi": (76.46, 15.34), "vijayanagara": (76.46, 15.34),
    "kalinga": (85.82, 20.3), "goa": (73.83, 15.49), "calcutta": (88.4, 22.6), "bombay": (72.9, 19.1), "madras": (80.3, 13.1),
    "xian": (108.94, 34.34), "xi'an": (108.94, 34.34), "chang'an": (108.94, 34.34), "nanjing": (118.8, 32.06),
    "vilnius": (25.28, 54.69), "smolensk": (32.05, 54.78),
    "calicut": (75.78, 11.25), "kozhikode": (75.78, 11.25), "cochin": (76.27, 9.93), "kochi": (76.27, 9.93),
    "malacca": (102.25, 2.19), "macau": (113.54, 22.19), "zanzibar": (39.19, -6.16), "mombasa": (39.67, -4.04),
    "timbuktu": (-3.0, 16.77), "hormuz": (56.27, 27.1), "aden": (45.03, 12.79), "muscat": (58.4, 23.6),
    "quebec": (-71.21, 46.81), "havana": (-82.37, 23.11), "santo domingo": (-69.93, 18.49), "lima": (-77.04, -12.05),
    "rio de janeiro": (-43.2, -22.9), "veracruz": (-96.13, 19.17), "new orleans": (-90.07, 29.95),
    "honolulu": (-157.86, 21.31), "cape horn": (-67.27, -55.98), "cape of good hope": (18.47, -34.36),
    "marseille": (5.37, 43.3), "elba": (10.25, 42.77), "saint helena": (-5.72, -15.95), "st helena": (-5.72, -15.95),
    "corsica": (9.0, 42.0), "sicily": (14.0, 37.6), "crete": (24.8, 35.2), "cyprus": (33.2, 35.0),
    "kyoto": (135.77, 35.01), "canton": (113.26, 23.13), "guangzhou": (113.26, 23.13), "peking": (116.4, 39.9),
}


def lookup(name: str) -> Optional[tuple]:
    """(longitude, latitude) of a place by name (case, accents and a trailing region word ignored), or None."""
    key = " ".join(str(name).lower().replace("ã", "a").replace("é", "e").replace("í", "i").split())
    key = key.replace(" region", "").replace(" data center", "").replace(" datacenter", "")
    return PLACES.get(key)


def resolve(names: List[str]) -> List[list]:
    """[[longitude, latitude, name], ...] for the places that are known, each once, in order."""
    out, seen = [], set()
    for n in names:
        at = lookup(n)
        if at and at not in seen:
            seen.add(at)
            out.append([at[0], at[1], str(n)])
    return out

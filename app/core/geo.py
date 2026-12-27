import math

def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lng2-lng1)/2)**2
    a = min(1.0, max(0.0, a))
    return 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def estimate_eta_seconds(distance_km: float, speed_kmh: float = 22, road_factor: float = 1.4) -> int:
    return max(0, int(distance_km * road_factor / max(speed_kmh, 1) * 3600))

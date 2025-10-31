# src/hospitals.py
"""Hospital proximity feature utilities.

Loads hospital dataset (CSV) lazily and performs nearest lookup using Haversine distance.
CSV expected columns (header, case-insensitive):
    name, type, ownership, address, phone, latitude, longitude
Extra columns are ignored.

Distance filter: only hospitals within settings.hospital_max_distance_km are returned.
"""
from __future__ import annotations

import csv
import math
import os
from functools import lru_cache
from typing import List, Dict, Any, Tuple

from .config import settings

REQUIRED_COLS = {"name", "latitude", "longitude"}

class HospitalRecord(dict):
    __slots__ = ()  # just to reduce per-instance __dict__ overhead

# --------------
# CSV Load Logic
# --------------

def _normalize_header(h: str) -> str:
    return h.strip().lower()

@lru_cache(maxsize=1)
def load_hospitals() -> List[HospitalRecord]:
    path = settings.hospitals_csv_path
    if not settings.enable_hospital_lookup:
        return []
    if not os.path.exists(path):
        return []
    rows: List[HospitalRecord] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = {_normalize_header(h): h for h in reader.fieldnames or []}
        missing = REQUIRED_COLS - set(headers.keys())
        if missing:
            # Required headers absent - return empty so feature gracefully does nothing
            return []
        for r in reader:
            try:
                lat = float(r.get(headers.get("latitude")) or r.get("latitude"))
                lon = float(r.get(headers.get("longitude")) or r.get("longitude"))
            except Exception:
                continue
            name = (r.get(headers.get("name")) or r.get("name") or "").strip()
            if not name:
                continue
            rec = HospitalRecord(
                name=name,
                type=(r.get("type") or r.get("Type") or r.get("hospital_type") or "").strip(),
                ownership=(r.get("ownership") or r.get("Ownership") or "").strip(),
                address=(r.get("address") or r.get("Address") or "").strip(),
                phone=(r.get("phone") or r.get("Phone") or r.get("contact") or "").strip(),
                latitude=lat,
                longitude=lon,
            )
            rows.append(rec)
    return rows

# --------------
# Distance helpers
# --------------

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dlat = p2 - p1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def nearest_hospitals(lat: float, lon: float, k: int | None = None, max_km: float | None = None) -> List[Dict[str, Any]]:
    if not settings.enable_hospital_lookup:
        return []
    k = k or settings.hospital_nearest_k
    max_km = max_km if max_km is not None else settings.hospital_max_distance_km
    data = load_hospitals()
    if not data:
        return []
    scored: List[Tuple[float, HospitalRecord]] = []
    for rec in data:
        try:
            d = haversine_km(lat, lon, rec["latitude"], rec["longitude"])
        except Exception:
            continue
        if d <= max_km:
            scored.append((d, rec))
    scored.sort(key=lambda x: x[0])
    out: List[Dict[str, Any]] = []
    for dist, rec in scored[:k]:
        r = dict(rec)
        r["distance_km"] = round(dist, 1)
        out.append(r)
    return out

# --------------
# Formatting helper
# --------------

def format_hospital_list(hospitals: List[Dict[str, Any]]) -> str:
    if not hospitals:
        return ""
    lines = ["Nearest government / public hospitals:"]
    for h in hospitals:
        name = h.get("name", "?")
        dist = h.get("distance_km", "?")
        phone = h.get("phone") or "—"
        addr = h.get("address") or ""
        lines.append(f"• {name} ({dist} km) | {phone}\n  {addr}".rstrip())
    return "\n".join(lines)

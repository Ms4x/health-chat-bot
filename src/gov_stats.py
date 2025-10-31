# src/gov_stats.py
"""State-level government hospital & bed counts integration.

This uses the data.gov.in API (aggregate dataset) if enabled & configured; otherwise
falls back to a local snapshot file if present.

The dataset columns (as per portal description) usually include:
  State/UT/Division,
  Number of Rural Hospitals (Govt.),
  Number of beds in Rural Hospitals (Govt.),
  Number of Urban Hospitals (Govt.),
  Number of beds in Urban Hospitals (Govt.)

We normalize these to keys:
  state, rural_hospitals, rural_beds, urban_hospitals, urban_beds, total_hospitals, total_beds

Environment variables (see config):
  ENABLE_GOV_STATS=true
  DATA_GOV_API_KEY=<api key>
  GOV_HOSPITALS_RESOURCE_ID=<uuid>
  GOV_CACHE_TTL_MIN=1440

API endpoint pattern:
  https://api.data.gov.in/resource/{resource_id}?api-key={key}&format=json&offset=0&limit=1000

Note: This dataset is static (as of 1 Jan 2013) so high-frequency refresh is unnecessary.
"""
from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests

from .config import settings

@dataclass
class StateHospitalStats:
    state: str
    rural_hospitals: int
    rural_beds: int
    urban_hospitals: int
    urban_beds: int
    # When a dataset only provides a total beds value (no rural/urban breakdown), we store it in total_beds_only
    total_beds_only: int = 0

    @property
    def total_hospitals(self) -> int:
        return self.rural_hospitals + self.urban_hospitals

    @property
    def total_beds(self) -> int:
        if self.total_beds_only:
            return self.total_beds_only
        return self.rural_beds + self.urban_beds

_cache: Dict[str, StateHospitalStats] = {}
_cache_ts: float | None = None

# Attempt to map fuzzy state names (basic lowercase containment)
_DEF_FUZZY = {
    # Andaman & Nicobar
    "andaman": "Andaman & Nicobar Islands",
    "nicobar": "Andaman & Nicobar Islands",

    # Andhra Pradesh
    "andhra": "Andhra Pradesh",
    "ap ": "Andhra Pradesh",

    # Arunachal Pradesh
    "arunachal": "Arunachal Pradesh",

    # Assam
    "assam": "Assam",

    # Bihar
    "bihar": "Bihar",

    # Chandigarh
    "chandigarh": "Chandigarh",

    # Chhattisgarh
    "chhattisgarh": "Chhattisgarh",
    "chattisgarh": "Chhattisgarh",

    # Dadra & Nagar Haveli and Daman & Diu
    "dadra": "Dadra & Nagar Haveli and Daman & Diu",
    "nagar haveli": "Dadra & Nagar Haveli and Daman & Diu",
    "daman": "Dadra & Nagar Haveli and Daman & Diu",
    "diu": "Dadra & Nagar Haveli and Daman & Diu",

    # Delhi (NCT)
    "nct delhi": "Delhi",
    "delhi": "Delhi",

    # Goa
    "goa": "Goa",

    # Gujarat
    "gujarat": "Gujarat",
    "gj ": "Gujarat",

    # Haryana
    "haryana": "Haryana",
    "hr ": "Haryana",

    # Himachal Pradesh
    "himachal": "Himachal Pradesh",
    "hp ": "Himachal Pradesh",

    # Jammu & Kashmir
    "j&k": "Jammu & Kashmir",
    "jammu": "Jammu & Kashmir",
    "kashmir": "Jammu & Kashmir",

    # Jharkhand
    "jharkhand": "Jharkhand",

    # Karnataka
    "karnataka": "Karnataka",
    "ka ": "Karnataka",

    # Kerala
    "kerala": "Kerala",
    "kl ": "Kerala",

    # Ladakh
    "ladakh": "Ladakh",

    # Lakshadweep
    "lakshadweep": "Lakshadweep",

    # Madhya Pradesh
    "madhya pradesh": "Madhya Pradesh",
    "mp ": "Madhya Pradesh",

    # Maharashtra
    "maharashtra": "Maharashtra",
    "mh ": "Maharashtra",
    "bombay": "Maharashtra",  # legacy city ref

    # Manipur
    "manipur": "Manipur",

    # Meghalaya
    "meghalaya": "Meghalaya",

    # Mizoram
    "mizoram": "Mizoram",

    # Nagaland
    "nagaland": "Nagaland",

    # Odisha
    "odisha": "Odisha",
    "orissa": "Odisha",

    # Puducherry
    "puducherry": "Puducherry",
    "pondicherry": "Puducherry",

    # Punjab
    "punjab": "Punjab",

    # Rajasthan
    "rajasthan": "Rajasthan",
    "raj ": "Rajasthan",

    # Sikkim
    "sikkim": "Sikkim",

    # Tamil Nadu
    "tamil": "Tamil Nadu",
    "tn ": "Tamil Nadu",
    "madras": "Tamil Nadu",  # legacy city ref

    # Telangana
    "telangana": "Telangana",
    "tg ": "Telangana",

    # Tripura
    "tripura": "Tripura",

    # Uttar Pradesh
    "uttar pradesh": "Uttar Pradesh",
    "up ": "Uttar Pradesh",

    # Uttarakhand
    "uttarakhand": "Uttarakhand",
    "uttaranchal": "Uttarakhand",

    # West Bengal
    "west bengal": "West Bengal",
    "bengal": "West Bengal",
    "wb ": "West Bengal",
    "calcutta": "West Bengal",  # legacy city ref
}

SNAPSHOT_PATH = os.path.join("data", "gov_hospital_stats_snapshot.csv")

API_TEMPLATE = "https://api.data.gov.in/resource/{rid}?api-key={key}&format=json&offset=0&limit=1000"


def _should_refresh() -> bool:
    if _cache_ts is None:
        return True
    ttl = settings.gov_cache_ttl_min * 60
    return (time.time() - _cache_ts) > ttl


def _try_api_fetch() -> List[StateHospitalStats]:
    if not settings.data_gov_api_key or settings.gov_hospitals_resource_id.startswith("REPLACE_"):
        return []
    url = API_TEMPLATE.format(rid=settings.gov_hospitals_resource_id, key=settings.data_gov_api_key)
    try:
        resp = requests.get(url, timeout=20)
        if resp.status_code != 200:
            return []
        data = resp.json()
        records = data.get("records", [])
    except Exception:
        return []
    out: List[StateHospitalStats] = []
    for r in records:
        state = (r.get("State/UT/Division") or r.get("State/UT") or r.get("State") or r.get("state") or "").strip()
        if not state:
            continue
        def _to_int(v):
            try:
                return int(str(v).replace(",", "").strip())
            except Exception:
                return 0
        # Detect whether rural/urban split exists
        rh_key = "Number of Rural Hospitals (Govt.)"
        rbed_key = "Number of beds in Rural Hospitals (Govt.)"
        uh_key = "Number of Urban Hospitals (Govt.)"
        ubed_key = "Number of beds in Urban Hospitals (Govt.)"
        has_split = any(k in r for k in (rh_key, rbed_key, uh_key, ubed_key))
        if has_split:
            rh = _to_int(r.get(rh_key))
            rbed = _to_int(r.get(rbed_key))
            uh = _to_int(r.get(uh_key))
            ubed = _to_int(r.get(ubed_key))
            out.append(StateHospitalStats(state=state, rural_hospitals=rh, rural_beds=rbed, urban_hospitals=uh, urban_beds=ubed))
        else:
            # Attempt to find a total beds column if no split
            total_candidates = [
                "Number of Beds in Government Hospitals",
                "Total Beds",
                "Total beds",
                "Beds",
            ]
            total_val = 0
            for c in total_candidates:
                if c in r:
                    total_val = _to_int(r.get(c))
                    if total_val:
                        break
            out.append(StateHospitalStats(state=state, rural_hospitals=0, rural_beds=0, urban_hospitals=0, urban_beds=0, total_beds_only=total_val))
    return out


def _try_snapshot() -> List[StateHospitalStats]:
    if not os.path.exists(SNAPSHOT_PATH):
        return []
    out: List[StateHospitalStats] = []
    with open(SNAPSHOT_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            state = (r.get("state") or r.get("State") or r.get("State/UT/Division") or "").strip()
            if not state:
                continue
            def _to_int(v):
                try:
                    return int(str(v).replace(",", "").strip())
                except Exception:
                    return 0
            # Detect total-only snapshot line
            rh = _to_int(r.get("rural_hospitals") or r.get("Number of Rural Hospitals (Govt.)"))
            rbed = _to_int(r.get("rural_beds") or r.get("Number of beds in Rural Hospitals (Govt.)"))
            uh = _to_int(r.get("urban_hospitals") or r.get("Number of Urban Hospitals (Govt.)"))
            ubed = _to_int(r.get("urban_beds") or r.get("Number of beds in Urban Hospitals (Govt.)"))
            total_only = 0
            if not (rh or rbed or uh or ubed):
                total_only = _to_int(r.get("total_beds") or r.get("Total Beds") or r.get("Beds"))
            out.append(StateHospitalStats(
                state=state,
                rural_hospitals=rh,
                rural_beds=rbed,
                urban_hospitals=uh,
                urban_beds=ubed,
                total_beds_only=total_only,
            ))
    return out


def _load_data(force: bool = False):
    global _cache, _cache_ts
    if not settings.enable_gov_stats:
        return
    if not force and _cache and not _should_refresh():
        return
    records = _try_api_fetch()
    if not records:
        records = _try_snapshot()
    _cache = {r.state.lower(): r for r in records}
    _cache_ts = time.time()


def list_states() -> List[str]:
    _load_data()
    return sorted({r.state for r in _cache.values()})


def find_state(query: str) -> Optional[StateHospitalStats]:
    if not query:
        return None
    _load_data()
    q = query.lower().strip()
    if q in _cache:
        return _cache[q]
    # fuzzy simple mapping
    for key, canonical in _DEF_FUZZY.items():
        if key in q:
            return _cache.get(canonical.lower())
    # contains
    for name, rec in _cache.items():
        if q in name:
            return rec
    return None


def format_stats(rec: StateHospitalStats) -> str:
    lines = [f"State: {rec.state}"]
    if rec.total_beds_only and not (rec.rural_hospitals or rec.urban_hospitals or rec.rural_beds or rec.urban_beds):
        lines.append(f"Total beds (Govt.): {rec.total_beds_only}")
    else:
        lines.append(f"Rural hospitals: {rec.rural_hospitals} (beds: {rec.rural_beds})")
        lines.append(f"Urban hospitals: {rec.urban_hospitals} (beds: {rec.urban_beds})")
        lines.append(f"Total hospitals: {rec.total_hospitals}; Total beds: {rec.total_beds}")
    return "\n".join(lines)


"""Populate invoice and order maps from saved coordinate links."""

import json
import re
from urllib.parse import parse_qs, unquote, urlparse

import frappe


COORDINATES = re.compile(r"(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)")


def _coordinates(url):
    if not url:
        return None
    parsed = urlparse(url.strip())
    query = parse_qs(parsed.query)
    candidates = [value for key in ("q", "query", "ll", "center") for value in query.get(key, [])]
    candidates.extend((unquote(parsed.path), unquote(parsed.fragment), unquote(url)))
    for candidate in candidates:
        match = COORDINATES.search(candidate)
        if not match:
            continue
        latitude, longitude = (float(value) for value in match.groups())
        if -90 <= latitude <= 90 and -180 <= longitude <= 180:
            return latitude, longitude
    return None


def _geojson(url):
    point = _coordinates(url)
    if not point:
        return None
    latitude, longitude = point
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {},
                    "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
                }
            ],
        },
        separators=(",", ":"),
    )


def sync_location(doc, method=None):
    location = _geojson(doc.get("custom_location_url"))
    if location and doc.get("custom_location_map") != location:
        doc.custom_location_map = location


def backfill():
    updated = {}
    for doctype in ("Sales Order", "Sales Invoice"):
        count = 0
        for row in frappe.get_all(
            doctype,
            filters={"custom_location_url": ["is", "set"]},
            fields=["name", "custom_location_url", "custom_location_map"],
            limit_page_length=0,
        ):
            location = _geojson(row.custom_location_url)
            if location and not row.custom_location_map:
                frappe.db.set_value(doctype, row.name, "custom_location_map", location, update_modified=False)
                count += 1
        updated[doctype] = count
    return updated

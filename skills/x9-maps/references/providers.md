# Optional basemaps, tile math, and routing providers

## Web Mercator tile coordinates (for Esri `tilemap` probes)

Esri tile and `tilemap` URLs use `{z}/{y}/{x}` (row `y` before column `x`):

```python
n = 1 << z
x = int((lon + 180.0) / 360.0 * n)
y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
```

Query `<service>/MapServer/tilemap/{z}/{y}/{x}/1/1?f=json` only for unique `(y, x)` tiles in the primary focus area from the highest usable zoom (up to `19`) downward. A `422` or `"data":[0]` means that level is uncovered; a network/timeout error means coverage is unknown (cap unverified zoom and disclose it rather than assuming no coverage).

## Switchable basemaps

Add optional switchable basemaps in `L.control.layers` when useful:

- **Esri Street:** `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}` (`maxNativeZoom` up to `19`, probed for the focus area like World Topo; attribution: `Tiles &copy; Esri &mdash; ` plus live `copyrightText` from `<service>/MapServer?f=json`).
- **Esri Dark:** layer group combining `https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}` and `.../Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}` (`maxNativeZoom: 16` on both; Esri `copyrightText` attribution). Place the `Reference` layer in a custom pane (`const p = map.createPane('labels'); p.style.zIndex = 450; p.style.pointerEvents = 'none'`, then pass `pane: 'labels'`) so labels render above zones/routes and below markers.
- **OSM France:** `https://a.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png` (`maxNativeZoom: 20`; attribution: `&copy; OpenStreetMap France | &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors`).

Set a shared `maxZoom` (`19` by default, or `20` when OSM France zoom `20` is needed) on every tile layer so Leaflet upscales beyond each layer's `maxNativeZoom` instead of hiding layers or showing placeholders.

## Street-following routing (OSRM)

When a route map needs street-following geometry for public points, optionally query OSRM:

- **Driving:** public demo (`https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson`) — `driving` only (serves car profile regardless of URL path).
- **Walking or cycling:** FOSSGIS (`https://routing.openstreetmap.de/routed-{foot|bike}/route/v1/{foot|bike}/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson`), with a custom `User-Agent` and `<= 1 req/s`.
- Take displayed distance and duration strictly from `routes[0].distance` and `routes[0].duration` of the matching profile rather than estimating.
- Pass `attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'` (for FOSSGIS, you may also link to `https://www.openstreetmap.org/fixthemap` per operator guidance) to the `L.geoJSON` route layer.
- Fall back to verified-anchor polylines marked approximate if routing is unavailable or lacks coverage.

## Nominatim and routing terms

- **Public Nominatim** ([usage policy](https://operations.osmfoundation.org/policies/nominatim/)): one-off small lookups only (single-threaded, `<= 1 req/s`, custom `User-Agent`, cache results locally, no bulk search service, no private/confidential addresses without consent, credit OpenStreetMap contributors for points and boundaries). When recommending Nominatim to a user, mention these public-service limits.
- **Public FOSSGIS routing** ([operator notice](https://routing.openstreetmap.de/about.html)): `<= 1 req/s`, custom `User-Agent`, no bulk load, OSM attribution; route requests are logged by the operator, so do not send private coordinates without consent.

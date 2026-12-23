# Optional basemaps and routing providers

## Switchable basemaps

Add optional switchable basemaps in `L.control.layers` when useful:

- **Esri Street:** `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}` (`maxNativeZoom` up to `19`, checked for the mapped area as for the default basemap; attribution: `Tiles &copy; Esri &mdash; ` plus the live service's `copyrightText` from `<service>/MapServer?f=json`).
- **Esri Dark:** layer group combining `https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}` and `.../Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}` (`maxNativeZoom: 16` on both; Esri `copyrightText` attribution). Place the `Reference` layer in a custom pane (`const p = map.createPane('labels'); p.style.zIndex = 450; p.style.pointerEvents = 'none'`, then pass `pane: 'labels'`) so labels render above zones and routes and below markers.
- **OSM France:** `https://a.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png` (`maxNativeZoom: 20`; attribution: `&copy; OpenStreetMap France | &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors`).

Set `maxNativeZoom` on Esri World Topo and Street to the deepest level covered for the mapped area (at most `19`), and on the other layers to the provider ceiling above (`16` for Esri Dark Gray Canvas, `20` for OSM France), and set a shared `maxZoom` (`19` by default, or `20` when OSM France zoom `20` is needed) on every tile layer so Leaflet upscales tiles instead of hiding layers or requesting empty or placeholder tiles on deep zoom.

## Street-following routing (OSRM)

When a route map needs street-following geometry, optionally query OSRM:

- **Driving:** use the public demo (`https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson`) only for `driving` (it serves the car profile regardless of URL path).
- **Walking or cycling:** use FOSSGIS (`https://routing.openstreetmap.de/routed-{foot|bike}/route/v1/{foot|bike}/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson`).
- Take displayed distance and duration strictly from `routes[0].distance` and `routes[0].duration` of the matching profile rather than estimating.
- Pass `attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'` to the `L.geoJSON` route layer.
- Fall back to geocoded anchor polylines marked approximate if routing is unavailable or lacks coverage.

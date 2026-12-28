---
name: x9-maps
description: Create or refine interactive geographic maps of neighborhoods, routes, travel bases, zones, or POIs as a single HTML file — «нарисуй карту районов», «сделай карту маршрута», "interactive map". Not for diagrams (x9-diagrams), data charts, floor plans, or raster illustrations.
compatibility: Network access to Leaflet CDN and map tile servers is required to render basemaps (and to Nominatim/routing servers when geocoding or routing public points). Visual inspection uses an inline HTML preview tool when available or a browser engine.
---

# Interactive maps

Build interactive geographic maps as single-file `.html` deliverables on `Leaflet 1.9.4` (no build step; Leaflet and map tiles load over the network), grounded in verified coordinates and visually checked before delivery.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

When `html_preview` and `html_render` are available, read [references/t3-code.md](references/t3-code.md) before writing the HTML.

## Engine and basemaps

- Use `Leaflet 1.9.4` CSS and JS from `unpkg.com` (`https://unpkg.com/leaflet@1.9.4/dist/leaflet.css` with `integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="` and `.../leaflet.js` with `integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="`, both with `crossorigin=""`), with `zoomSnap: 0.5`, `fadeAnimation: false` (avoids half-faded edge strips on headless screenshots), and `map.attributionControl.setPrefix(false)` (keeps provider credit without Leaflet's prefix flag).
- Default basemap: **Esri `World_Topo_Map`** (`https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}`). For switchable basemaps (Esri Street, Esri Dark, OSM France), tile math, or street-following routing, read [references/providers.md](references/providers.md).
- Set `maxZoom: 19` on the default tile layer (Leaflet defaults to `18` and hides tiles past `maxZoom`) and set `maxNativeZoom` to the deepest level Esri covers for the primary focus area so Leaflet upscales real tiles rather than showing gray `Map data not yet available` placeholders (returned with HTTP `200`). Probe `<service>/MapServer/tilemap/{z}/{y}/{x}/1/1?f=json` from the highest usable zoom (at most `19`) down across the focus area's center and focus bounds — excluding distant overview-only outliers so they do not degrade city-center zoom — using the first level where responses return `"data":[1]`. Do not treat a network error as proof of missing coverage; if coverage cannot be checked, cap unverified zoom conservatively (e.g., `maxNativeZoom: 17`) and disclose the limit.
- Give every layer its own `attribution`: for Esri, `Tiles &copy; Esri &mdash; ` plus live `copyrightText` from `<service>/MapServer?f=json`; for Nominatim points/boundaries or OSRM/FOSSGIS routes, include `&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors`.
- Never use `tile.openstreetmap.org` (`Access blocked` without `Referer` in embedded viewers) or keyless `basemaps.cartocdn.com` (`API KEY REQUIRED` watermarks).

## Verified coordinates and geometry

- **Start from verified supplied data:** use coordinates or GeoJSON already supplied or verified in an existing map first. When refining an existing map, keep unchanged points, basemaps, `maxNativeZoom`, and attribution without re-probing them unless geometry or basemap coverage changes.
- **Privacy boundary:** send only permitted public places to public geocoders or routing servers. Never send private or confidential personal addresses to Nominatim or public OSRM/FOSSGIS servers without explicit user consent; keep private points local from user-supplied coordinates (or leave them unresolved and note the limitation, including that network basemap tiles still reveal the viewed area).
- **Geocoding missing public points:** query `https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=1` sequentially with a custom `User-Agent`, `>= 1s` between requests, single-threaded with local caching for repeated lookups, and target city/country in `q` (or `countrycodes=`). Never invent coordinates: verify `display_name` falls inside the target area; on miss, retry with simpler local phrasing, and if still unresolved or unreachable, name the point plainly instead of guessing. Follow the [Nominatim usage terms](references/providers.md#nominatim-and-routing-terms).
- Take named district boundaries from Nominatim (`polygon_geojson=1`, simplified with `polygon_threshold`) and pass GeoJSON directly to `L.geoJSON(...)` (auto-converts GeoJSON `[lng, lat]`); hand-built `L.polygon`, `L.polyline`, `L.circle`, and `L.marker` take `[lat, lng]`. Compute any stated distances or cardinal directions geodesically (`map.distance(a, b)` or `L.latLng(a).distanceTo(b)`), never from memory or planar degree math.
- Draw custom zones and approximate route polylines only through verified anchor points and label them approximate. For street-following routes, read [references/providers.md#street-following-routing-osrm](references/providers.md#street-following-routing-osrm) (public `router.project-osrm.org` serves `driving` only; walking/cycling need FOSSGIS; take distance/duration strictly from the routing response).
- Shape polygons to real land boundaries; split zones crossing rivers or major highways into multi-polygons (`L.polygon([[ring1], [ring2]])`). Draw walking radii as dashed `L.circle` labelled as straight-line radii (e.g. `800 m radius`, not walking minutes), and style exclusion zones with distinct dashed red.

## Layout and interaction

- Give `#map` `width: 100%` and a responsive viewport height for standalone browser viewing (for example `height: clamp(420px, 68vh, 720px)`); in T3 Code inline previews, follow [references/t3-code.md](references/t3-code.md).
- For small point sets (up to ~25–30 visible labels), center variable-width badges with `L.divIcon({ className: '', iconSize: [0, 0], iconAnchor: [0, 0] })`, CSS `transform: translate(-50%, -50%)`, and `white-space: nowrap`. For dense POI sets (dozens to hundreds), use `L.circleMarker` on a single shared `L.canvas({ tolerance: 6 })` renderer (never per marker; drive highlights via Leaflet events and `setStyle` because Canvas ignores CSS `:hover`) with hover tooltips or click cards instead of permanent badges. Set `pointer-events: none` on non-interactive label overlays.
- Add vector layers in stacking order — outer polygons, nested polygons, routes, points — with `interactive: false` on decorative overlays (radius circles, route casings) so they never intercept clicks. Keep zone fills translucent (`fillOpacity` ~`0.2–0.3`) with clear strokes, and distinguish route start/end markers from stops.
- Build popup and detail-card text with `textContent` or escaped strings — never raw HTML interpolation of place names or geocoder output.
- Pair color with dash patterns, icons, or short labels (no red-green-only contrasts), give map badges an opaque pill or contrasting halo, add a compact legend when multiple styles appear, and include `L.control.scale({ imperial: false })` (or local units) when distances matter.
- On maps with interactive camera moves (zone focus, close/wide toggle, clickable cards), include a `Reset view` / `Show all` control (`fitBounds` with padding, guarded by `bounds.isValid()`). When using animated camera moves (`flyTo`), respect `prefers-reduced-motion: reduce` and bind popup opens to `map.once('moveend', ...)` (or open immediately if already centered) so popups do not clip mid-flight. Call `L.DomEvent.disableClickPropagation(container)` (and `disableScrollPropagation` if scrollable) on custom `L.Control`s.
- When the map has selectable zones, place clickable zone chips and a detail card below `#map`, synced both ways with polygon clicks and camera focus; include destination-only external map links (OSM or Google Maps) on travel/POI cards when useful for navigation. When combining tight local zones with distant context (airports, suburbs), add a close/wide view toggle and hide distant labels in close view so badges never clip at the frame edge or behind zoom controls.

## Visual check and delivery

- Write the `.html` file to the task's scratch directory or user-requested path.
- Inspect a rendered screenshot (via `html_preview` when available, or a browser engine serving over `http://localhost` if `file:` is rejected): verify loaded basemap tiles (no blank canvas, watermarks, or blocked tiles), non-overlapping pins, unclipped labels, uncovered attribution, clean control layout without horizontal overflow, and accurate polygon/route alignment with rivers, roads, and landmarks. Check console errors via the preview tool or browser console output when available (do not claim console errors were checked if the renderer only returns an image), and exercise nontrivial interactive controls when needed.
- Fix defects and re-check the affected check. Stop retrying if a repeat pass makes no progress or tiles/CDN stay unreachable: deliver the `.html` file as `DEGRADED`, naming the residual defect, unverified check, or failing host. If no visual renderer can run, deliver as `DEGRADED` (unverified visually) with the `.html` path.

## Done

- Every plotted point and boundary comes from verified supplied data or geocoding, or is explicitly marked approximate or unresolved (with no private addresses leaked to public services).
- The rendered screenshot passes visual inspection (plus console/interaction checks where available), or the delivery is labelled `DEGRADED` with the specific unverified check, residual defect, or failing host named.
- The map is delivered via `html_render` (when available) with a clickable link to the saved `.html` file.

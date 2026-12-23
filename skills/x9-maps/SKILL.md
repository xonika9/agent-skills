---
name: x9-maps
description: Create or refine interactive geographic maps of neighborhoods, routes, travel bases, search zones, or points of interest as self-contained HTML files — «нарисуй карту районов», «сделай интерактивную карту маршрута», «покажи зоны на карте», "draw an interactive map of these areas". Do not use for flowcharts, architecture or system diagrams (x9-diagrams), data charts, floor plans, or raster illustrations.
compatibility: Network access to Nominatim and tile servers is required to geocode points and render basemaps. Visual inspection uses an inline HTML preview tool when available or a browser engine.
---

# Interactive maps

Build interactive geographic maps as single self-contained `.html` files on `Leaflet 1.9.4`, grounded in geocoded coordinates and visually checked before delivery.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

When `html_preview` and `html_render` are available, read [references/t3-code.md](references/t3-code.md) before writing the HTML.

## Engine and basemaps

- Use `Leaflet 1.9.4` CSS and JS from `unpkg.com` (`https://unpkg.com/leaflet@1.9.4/dist/leaflet.css` with `integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="` and `.../leaflet.js` with `integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="`, both with `crossorigin=""`), with `zoomSnap: 0.5` and `fadeAnimation: false` (so newly loaded tiles render at full opacity on headless preview screenshots without half-faded edge strips). Leaflet renders tiles as ordinary DOM `<img>` elements without WebGL, so headless preview tools wait for basemap tiles to load before capturing screenshots.
- Call `map.attributionControl.setPrefix(false)` immediately after creating the map so the attribution control omits Leaflet's default prefix flag while keeping provider credit.
- Set **Esri `World_Topo_Map`** as the default basemap:
  `https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}`.
- For a basemap switcher (Esri Street, Esri Dark, OSM France), read [references/providers.md#switchable-basemaps](references/providers.md#switchable-basemaps); each switchable layer needs its own `maxNativeZoom`, `maxZoom`, and attribution.
- Set `maxZoom: 19` on the default tile layer (Leaflet defaults it to `18`, and zooming past a layer's `maxZoom` hides its tiles) and set `maxNativeZoom` to the deepest level Esri covers for the mapped area, so Leaflet upscales real tiles beyond it. Coverage varies by place, and an uncovered tile returns HTTP `200` with a gray `Map data not yet available` image. From `z=19` down, query `<service>/MapServer/tilemap/{z}/{y}/{x}/1/1?f=json` for the tiles at the area's center and outermost plotted points, and use the first level where every response has `"data":[1]`.
- Give every layer its own `attribution`: for Esri layers, use `Tiles &copy; Esri &mdash; ` plus the live service's `copyrightText` from `<service>/MapServer?f=json`. When rendering Nominatim boundaries or OSRM routes, also pass `attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'` to that `L.geoJSON` layer.
- Do not use `tile.openstreetmap.org` (returns `Access blocked` in embedded viewers without a `Referer`) or keyless `basemaps.cartocdn.com` (returns `API KEY REQUIRED` watermark tiles).

## Verified coordinates and geometry

- Geocode key stations, streets, and landmarks before writing geometry: query `https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=1` with a custom `User-Agent` header, include the target city and country in every `q` (or pass `countrycodes=`), and wait `>= 1s` between requests.
- Never invent coordinates. Reject any `(0, 0)` coordinate and treat any result whose `display_name` falls outside the target city or area as no match. When a query returns no match, retry with a simpler local phrasing (for example, omit words like `Underground`); if Nominatim still fails or is unreachable, name the unresolved point plainly instead of guessing.
- Take named district boundaries from Nominatim (`polygon_geojson=1`, simplified with `polygon_threshold`) and pass the GeoJSON directly to `L.geoJSON(...)` (which converts GeoJSON `[lng, lat]` automatically); hand-built `L.polygon`, `L.polyline`, `L.circle`, and `L.marker` take `[lat, lng]`. Derive any cardinal directions or distances written in cards from geocoded coordinates rather than memory, computing straight-line distances geodesically (`map.distance(a, b)` or `L.latLng(a).distanceTo(b)`), never with planar degree math.
- Draw custom zones and route polylines (`L.polyline`) only through geocoded anchor points and mark them approximate in their label or card. For street-following routes, read [references/providers.md#street-following-routing-osrm](references/providers.md#street-following-routing-osrm) before calling OSRM; the public demo `router.project-osrm.org` serves only `driving` regardless of the URL profile, and displayed distance and duration come only from the routing response.
- Shape polygons (`L.polygon`) to real land boundaries; split zones that cross rivers or major highways into multi-polygons (`L.polygon([[ring1], [ring2]])`) so residential zones do not cover water, expressways, or excluded areas.
- Use dashed circles (`L.circle` with `dashArray`) when a walking radius around a station or hub is part of the decision, label them as straight-line radii (for example, `800 m radius`) rather than walking minutes, and use distinct dashed red styling for exclusion zones.

## Layout and interaction

- Give `#map` a fixed pixel height of `420–430px` and `width: 100%`.
- Use `L.divIcon({ className: '', iconSize: [0, 0], iconAnchor: [0, 0] })` with CSS `transform: translate(-50%, -50%)` and `white-space: nowrap` for key landmarks and small point sets (up to ~25–30 visible labels), so badges of any width center accurately on their coordinate. For dense POI sets (dozens to hundreds of points), use `L.circleMarker` with a single shared `L.canvas({ tolerance: 6 })` renderer (passed once as the map's `renderer` or reused across markers — never instantiated per marker — so small points are tappable; Canvas ignores `className` and CSS `:hover`, so drive highlights via Leaflet events and `setStyle`) and hover tooltips or click detail cards instead of permanent DOM badges; set `pointer-events: none` on non-interactive label overlays so underlying polygons stay clickable.
- Add overlays in order — outer polygons, nested polygons, routes, then points — because vector layers stack in insertion order. Set `interactive: false` on decorative vectors (walking-radius circles, route casings) so they do not intercept clicks meant for zones or POIs. Keep zone fills translucent (`fillOpacity` around `0.2–0.3`) with a clear stroke, and style route start and end markers distinctly from intermediate stops.
- Build popup and detail-card text with DOM nodes (`textContent`) or escaped strings rather than raw HTML interpolation from place names or geocoder output.
- Do not rely on color alone to distinguish categories (pair hues with dash patterns, icons, or short labels, and avoid red-green-only contrasts). Give map badges an opaque pill or contrasting halo so they remain readable over both light and dark basemaps. Add a compact legend whenever multiple zone or route styles appear, and include `L.control.scale({ imperial: false })` (or matching local units) when walking radii or distances matter.
- Include a `Reset view` / `Show all` control (`fitBounds` with padding, guarded by `bounds.isValid()`), respect `prefers-reduced-motion: reduce` (`animate: !reduce`), and when `flyTo` opens a popup, bind it to `map.once('moveend', ...)` (or open immediately if already centered) so the popup does not clip mid-flight. On any custom `L.Control`, call `L.DomEvent.disableClickPropagation(container)` (plus `L.DomEvent.disableScrollPropagation(container)` if it can scroll) so control clicks and wheel scrolling do not propagate to the map.
- When the map has selectable zones, place clickable zone chips (`<button type="button">`, with `aria-label` on icon-only controls) and a detail card below `#map`. Synchronize clicks both ways: clicking a polygon highlights it, marks the chip with `aria-current="true"`, calls `scrollIntoView({ block: 'nearest' })`, and updates the card; clicking a chip highlights the polygon, updates the card, and moves the camera (`fitBounds` or `flyTo`). For travel or POI cards, include a destination-only external map link (for example `https://www.openstreetmap.org/?mlat=<lat>&mlon=<lng>#map=17/<lat>/<lng>` or `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`).
- When a map combines tight local zones with distant context (airports, suburbs, outlying hubs), add a view toggle (for example, close view vs wide overview) and hide distant pin labels in close view so out-of-frame badges never clip against the map edge or behind the zoom controls.

## Visual check and delivery

- Write the self-contained `.html` file to the task's scratch directory or the path the user requested.
- Inspect a rendered screenshot of the `.html` file before delivery: verify zero console errors, loaded basemap tiles (no blank canvas, watermarks, or blocked tiles), non-overlapping pins, no labels clipped by frame edges or zoom controls, visible uncovered attribution, interactive controls without horizontal overflow, and accurate polygon or route placement relative to rivers, roads, and landmarks.
- Fix any visual defects and re-check. If basemap tiles or the Leaflet CDN remain unreachable on a repeat check, stop retrying and deliver the file as `DEGRADED`, naming the failing host.
- When `html_preview` / `html_render` are unavailable, verify the rendered page in a browser engine (serving over `http://localhost` if the browser controller rejects `file:` URLs) by inspecting a screenshot; if no visual check can run, deliver as `DEGRADED` (unverified visually) and return the `.html` path.

## Done

- Every plotted point and boundary is geocoded, or explicitly marked approximate or unresolved.
- The rendered screenshot passes inspection with loaded basemap tiles, zero console errors, clean pin separation, and accurate geometry — or the delivery is labelled `DEGRADED` with the unverified part or failing host named.
- The map is delivered inline via `html_render` (when available) with a clickable link to the saved `.html` file.

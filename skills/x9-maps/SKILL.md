---
name: x9-maps
description: Create or refine interactive geographic maps of neighborhoods, routes, travel bases, search zones, or points of interest as self-contained HTML files — «нарисуй карту районов», «сделай интерактивную карту маршрута», «покажи зоны на карте», "draw an interactive map of these areas". Do not use for flowcharts, architecture or system diagrams (x9-diagrams), data charts, floor plans, or raster illustrations.
compatibility: Network access to Nominatim and tile servers is required to geocode points and render basemaps. Visual inspection uses an inline HTML preview tool when available or a browser engine.
---

# Interactive maps

Build interactive geographic maps as single self-contained `.html` files on `Leaflet 1.9.4`, grounded in geocoded coordinates and visually checked before delivery.

The [machine-readable onboarding contract](references/onboarding.json) lists external prerequisites.

## Engine and basemaps

- Use `Leaflet 1.9.4` CSS and JS from `unpkg.com` (`https://unpkg.com/leaflet@1.9.4/dist/leaflet.css` and `.../leaflet.js`) with `zoomSnap: 0.5` and `fadeAnimation: false` (so newly loaded tiles render at full opacity on headless preview screenshots without half-faded edge strips). Leaflet renders tiles as ordinary DOM `<img>` elements without WebGL, so headless preview tools wait for basemap tiles to load before capturing screenshots.
- Call `map.attributionControl.setPrefix(false)` immediately after creating the map so the attribution control omits Leaflet's default prefix flag while keeping provider credit.
- Set **Esri `World_Topo_Map`** as the default basemap:
  `https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}`.
- Add optional switchable basemaps in `L.control.layers` when useful:
  - **Esri Street:** `https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}`
  - **Esri Dark:** layer group combining `https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}` and `.../Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}`
  - **OSM France:** `https://a.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png`
- Give every layer its own `attribution`: for each Esri layer, use `Tiles &copy; Esri &mdash; ` plus the live service's `copyrightText` from `<service>/MapServer?f=json`; for OSM France, use `&copy; OpenStreetMap France | &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors`.
- Do not use `tile.openstreetmap.org` (returns `Access blocked` in embedded viewers without a `Referer`) or keyless `basemaps.cartocdn.com` (returns `API KEY REQUIRED` watermark tiles).

## Verified coordinates and geometry

- Geocode key stations, streets, and landmarks before writing geometry: query `https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=1` with a custom `User-Agent` header, include the target city and country in every `q` (or pass `countrycodes=`), and wait `>= 1s` between requests.
- Never invent coordinates. Treat any result whose `display_name` falls outside the target city or area as no match. When a query returns no match, retry with a simpler local phrasing (for example, omit words like `Underground`); if Nominatim still fails or is unreachable, name the unresolved point plainly instead of guessing.
- Take named district boundaries from Nominatim (`polygon_geojson=1`, simplified with `polygon_threshold`). Draw custom zones and route polylines (`L.polyline`) only through geocoded anchor points and mark them approximate in their label or card.
- Shape polygons (`L.polygon`) to real land boundaries; split zones that cross rivers or major highways into multi-polygons (`L.polygon([[ring1], [ring2]])`) so residential zones do not cover water, expressways, or excluded areas.
- Use dashed circles (`L.circle` with `dashArray`) when a walking radius around a station or hub is part of the decision, and distinct dashed red styling for exclusion zones.

## Layout and interaction

- Give `#map` a fixed pixel height of `420–430px` and `width: 100%`.
- Render label pins with `L.divIcon({ className: '', iconSize: [0, 0], iconAnchor: [0, 0] })` and CSS `transform: translate(-50%, -50%)` with `white-space: nowrap`, so badges of any width center accurately on their coordinate.
- When the map has selectable zones, place clickable zone chips and a detail card below `#map`. Synchronize clicks both ways: clicking a polygon highlights it and updates the card; clicking a chip highlights the polygon, updates the card, and moves the camera (`fitBounds` or `flyTo`).
- When a map combines tight local zones with distant context (airports, suburbs, outlying hubs), add a view toggle (for example, close view vs wide overview) and hide distant pin labels in close view so out-of-frame badges never clip against the map edge or behind the zoom controls.

## Visual check and delivery

- Write the self-contained `.html` file to the task's scratch directory or the path the user requested.
- Inspect a rendered screenshot of the `.html` file before delivery: verify zero console errors, loaded basemap tiles (no blank canvas, watermarks, or blocked tiles), non-overlapping pins, no labels clipped by frame edges or zoom controls, and accurate polygon or route placement relative to rivers, roads, and landmarks.
- Fix any visual defects and re-check. If basemap tiles or the Leaflet CDN remain unreachable on a repeat check, stop retrying and deliver the file as `DEGRADED`, naming the failing host.
- **When running in T3 Code with `html_preview` / `html_render`:**
  - Leave `html`, `body`, and the outer wrapper with no background color, outer card, border, or side padding, and avoid `vh` units or `height: 100%` on `html` or `body`.
  - Style toolbars, chips, and cards with host theme CSS variables (`--foreground`, `--muted-foreground`, `--card`, `--card-foreground`, `--secondary`, `--border`, `--primary`, `--primary-foreground`, `--radius`, `--font-sans`) paired with readable fallbacks.
  - Run `html_preview`, inspect the captured PNG directly, then call `html_render` with the exact `contentHeight` from the passing preview and include a clickable link to the `.html` file in the reply.
- **Outside T3 Code (no `html_preview` / `html_render`):** verify the rendered page in a browser engine (serving over `http://localhost` if the browser controller rejects `file:` URLs) by inspecting a screenshot; if no visual check can run, deliver as `DEGRADED` (unverified visually) and return the `.html` path.

## Done

- Every plotted point and boundary is geocoded, or explicitly marked approximate or unresolved.
- The rendered screenshot passes inspection with loaded basemap tiles, zero console errors, clean pin separation, and accurate geometry — or the delivery is labelled `DEGRADED` with the unverified part or failing host named.
- The map is delivered inline via `html_render` (when available) with a clickable link to the saved `.html` file.

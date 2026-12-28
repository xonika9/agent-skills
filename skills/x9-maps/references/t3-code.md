# T3 Code inline preview adapter

Apply these rules when `html_preview` and `html_render` are available in the active toolset:

- Give `#map` a fixed pixel height of `420–430px` and `width: 100%`. Leave `html`, `body`, and the outer wrapper with no background color, outer card, border, or side padding, and avoid `vh` units or `height: 100%` on `html` or `body`.
- Create the map with `scrollWheelZoom: false`, enable wheel zoom on `#map` click or focus, and disable it on `#map` `mouseleave` (or `blur`), keeping the `+/−` controls.
- Style toolbars, chips, and cards with host theme CSS variables (`--foreground`, `--muted-foreground`, `--card`, `--card-foreground`, `--secondary`, `--border`, `--primary`, `--primary-foreground`, `--radius`, `--font-sans`) paired with readable fallbacks.
- Run `html_preview`, inspect the captured PNG and console output directly, then call `html_render` with the exact `contentHeight` from the passing preview and include a clickable link to the `.html` file in the reply.

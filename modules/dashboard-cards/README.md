# Dashboard cards

Small front-end modules for Home Assistant dashboards. Copy them to `/config/www/` and add each as a dashboard
resource of type *JavaScript module* (Settings → Dashboards → ⋮ → Resources), e.g. `/local/ingress-frame-card.js`.
None needs a restart; reload the page (Ctrl+F5) after adding them.

## `ingress-frame-card.js`: a hass_ingress panel inside a dashboard

[hass_ingress](https://github.com/lovelylain/hass_ingress) proxies a web app through Home Assistant's own login, but
the stock iframe card can't show it: inside the frame it lands on a nested Home Assistant page that can't sign in
(always in the Android/iOS apps). This card asks Home Assistant for the ingress session over its WebSocket and frames
the panel directly, so the app shows inside the dashboard with no extra tab and no second login.

```yaml
type: custom:ingress-frame-card
panel: my_terminal        # the hass_ingress panel slug
grid_options: { columns: full, rows: 15 }
```

Optional settings:

| Option | What it does |
|---|---|
| `url` | Frame a plain page instead of an ingress `panel` (no session needed), e.g. `https://example.com/`. |
| `height` | CSS height set inline on the card, e.g. `calc(100dvh - var(--header-height, 56px) - 24px)` for one screen. No card-mod needed; `dvh` falls back to `vh` on browsers without it. Use with `grid_options: { rows: auto }`. |
| `gap` | Pixels: left/right/bottom margin, and the card grows to end that far above the window's bottom (`rows: auto`). |
| `css` | CSS added to every page the frame loads (same origin only, e.g. a darker background). |

The panel can be hidden from the sidebar (`show_in_sidebar: false`) and admin-only (`require_admin: true`). Keep in
mind that whoever can sign in to Home Assistant then reaches the app; turn on multi-factor authentication for sensitive
ones (a terminal, for example).

## `input-text-hints.js`: your own hint in empty text fields

Shows your text instead of "(empty value)" in an empty `input_text` row:

```yaml
type: entities
entities:
  - entity: input_text.mail_to
    placeholder: Write the recipient
```

## `app-usage-card.js`: a per-app CPU / RAM table you can sort

One row per container (or any app): name, state, CPU % and memory, taken from your sensors (e.g. Portainer or Glances).
Click a column title to sort by it; click again to reverse. CPU and RAM sort largest first; each browser remembers the
last order of each table.

```yaml
type: custom:app-usage-card
sort: m                   # m = RAM (default), c = CPU, n = name, s = state
rows:
  - { n: Jellyfin, s: sensor.jellyfin_state, c: sensor.jellyfin_cpu_usage, m: sensor.jellyfin_memory_usage }
  - { n: qBittorrent, s: sensor.qbittorrent_state, c: sensor.qbittorrent_cpu_usage, m: sensor.qbittorrent_memory_usage }
```

`s` shows 🟢 when its state is `running`, otherwise ⚪ and the state; `m` is read as MB.

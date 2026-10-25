# Phosphor icons

Thin line-style icons for Home Assistant: the **Light** weight of [Phosphor](https://phosphoricons.com) (MIT licence,
about 1,500 icons: lights, plugs, thermometers, cameras, TV, apps...) as the `phl:` icon set, next to HA's own `mdi:`.

```bash
HA_CONFIG=/DATA/AppData/homeassistant ./setup.sh
```

Then add `/local/phosphor-light-icons.js` as a dashboard resource of type *JavaScript module* (Settings → Dashboards →
⋮ → Resources) and reload the page (Ctrl+F5). No restart, no integration.

```yaml
icon: phl:lightbulb      # any name from phosphoricons.com, without the "-light" suffix
```

The icon picker lists them too (type `phl:`). Icons take the theme's colours: pair them with the **Line teal** theme
(`modules/homeassistant/config/themes/line_teal.yaml`): teal icons, orange when something is on.

Remove: delete the resource, `www/phosphor-light-icons.js` and `www/phosphor-light/`.

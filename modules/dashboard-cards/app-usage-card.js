// app-usage-card: the «Uso por app» table of the Red server pages, sortable by clicking a column title.
// Config: rows: [{n: name, s: state sensor, c: CPU % sensor, m: memory MB sensor}], sort: "m" (default), "c", "n" or "s".
// Clicking the sorted column again reverses it; the choice is kept per card in this browser.
const COLS = [["n", "App", "left"], ["s", "Estado", "left"], ["c", "CPU", "right"], ["m", "RAM", "right"]];

class AppUsageCard extends HTMLElement {
  setConfig(config) {
    if (!Array.isArray(config.rows)) throw new Error("app-usage-card: rows is required");
    this._config = config;
    this._key = "app-usage-sort:" + config.rows.map((r) => r.s).join(",").slice(0, 200);
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(this._key)); } catch (e) { /* private window: default order */ }
    this._sort = saved || { by: config.sort || "m", desc: true };
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).innerHTML = `<style>
        ha-card { padding: 8px 12px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { white-space: nowrap; padding: 4px 3px; font-size: 13px; }
        th { cursor: pointer; user-select: none; font-weight: 600; border-bottom: 1px solid var(--divider-color); }
        th:hover { color: var(--primary-color); }
        td { border-bottom: 1px solid var(--divider-color); }
        tr:last-child td { border-bottom: none; }
        .left { text-align: left; } .right { text-align: right; }
        .arrow { color: var(--primary-color); font-size: 11px; }
      </style><ha-card><table><thead><tr></tr></thead><tbody></tbody></table></ha-card>`;
      this.shadowRoot.querySelector("thead tr").addEventListener("click", (ev) => {
        const th = ev.target.closest("th");
        if (!th) return;
        const by = th.dataset.col;
        this._sort = { by, desc: this._sort.by === by ? !this._sort.desc : by === "c" || by === "m" };
        try { localStorage.setItem(this._key, JSON.stringify(this._sort)); } catch (e) { /* not kept: fine */ }
        this._render(true);
      });
    }
    this._render(true);
  }

  set hass(hass) {
    this._hass = hass;
    this._render(false);
  }

  _render(force) {
    if (!this._hass || !this._config || !this.shadowRoot) return;
    const num = (id) => parseFloat(this._hass.states[id]?.state) || 0;
    const rows = this._config.rows.map((r) => ({ n: r.n, s: this._hass.states[r.s]?.state ?? "unknown", c: num(r.c), m: num(r.m) }));
    const { by, desc } = this._sort;
    rows.sort((a, b) => {
      const x = a[by], y = b[by];
      const d = typeof x === "number" ? x - y : String(x).localeCompare(String(y), "es");
      return desc ? -d : d;
    });
    const body = rows.map((r) => `<tr><td class="left">${esc(r.n)}</td>`
      + `<td class="left">${r.s === "running" ? "🟢" : "⚪ " + esc(r.s)}</td>`
      + `<td class="right">${r.c.toFixed(1)} %</td><td class="right">${r.m.toFixed(0)} MB</td></tr>`).join("");
    const head = COLS.map(([k, label, al]) => `<th class="${al}" data-col="${k}">${label}`
      + (k === by ? ` <span class="arrow">${desc ? "▼" : "▲"}</span>` : "") + "</th>").join("");
    if (!force && body === this._body && head === this._head) return;  // states that don't show here: no redraw
    this._body = body; this._head = head;
    this.shadowRoot.querySelector("thead tr").innerHTML = head;
    this.shadowRoot.querySelector("tbody").innerHTML = body;
  }

  getCardSize() { return 1 + Math.ceil((this._config?.rows.length || 0) / 2); }
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

customElements.define("app-usage-card", AppUsageCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "app-usage-card", name: "Uso por app", description: "Sortable CPU / RAM per app" });

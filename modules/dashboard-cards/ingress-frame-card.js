// custom:ingress-frame-card — shows a hass_ingress panel inside a dashboard (e.g. a terminal or any web app proxied by hass_ingress).
// The stock iframe card can't: hass_ingress needs its session cookie (asked for here over HA's own websocket,
// so HA's sign-in is the only sign-in) plus the panel's token in the URL.
// Optional «gap» (px): left/right/bottom margin, and the card grows to end that far above the window's bottom
// (use with grid_options rows: auto).
// Optional «css»: CSS added to every page the frame loads (same origin only, e.g. a darker background).
// Optional «height»: CSS height set inline on the card (no card-mod needed; card-mod sometimes never styles it).
// Optional «url»: a plain page instead of an ingress «panel» (no session needed).
let session = "", timer;
const css = (h) => h && (CSS.supports("height", "1dvh") ? h : h.replaceAll("dvh", "vh"));  // old WebKit (Safari < 15.4) lacks dvh
async function newSession(hass) {
  session = (await hass.callWS({ type: "ha-ingress/session" })).session;
  document.cookie = `ha_ingress_session=${session};path=/api/ingress/;SameSite=Strict${location.protocol === "https:" ? ";Secure" : ""}`;
}
class IngressFrameCard extends HTMLElement {
  setConfig(c) {
    if (!c.panel && !c.url) throw new Error("ingress-frame-card: «panel» or «url» is required");
    this._c = c;
  }
  set hass(hass) {
    this._hass = hass;
    this._fit();  // state changes can show/hide cards above this one
    if (this._c.url) { if (!this.shadowRoot) this._render(this._c.url); return; }
    const token = hass.panels?.[this._c.panel]?.config?.token?.value;
    if (!token || this._token === token) return;
    if (this._token) return;  // keep the open terminal; a new token only matters on the next load
    this._token = token;
    this._open(hass, token);
  }
  connectedCallback() {
    this._onResize ??= () => this._fit();
    window.addEventListener("resize", this._onResize);
    this._ro ??= new ResizeObserver(this._onResize);  // the app's web view grows after start-up without a resize event
    this._ro.observe(document.documentElement);
    this._fit();
  }
  disconnectedCallback() {
    window.removeEventListener("resize", this._onResize);
    this._ro?.disconnect();
  }
  _fit() {
    const gap = this._c?.gap, card = this.shadowRoot?.querySelector("ha-card");
    if (card && this._c?.height) card.style.height = css(this._c.height);
    if (gap == null || !card) return;
    // twice: the layout settles a frame after visibility changes
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const top = this.getBoundingClientRect().top + window.scrollY;
      card.style.margin = `0 ${gap}px`;
      // the browser's own visible height (dvh), not window.innerHeight: Android's web view reports that one wrong
      card.style.height = `max(200px, calc(100dvh - ${Math.round(top + gap)}px))`;
    }));
  }
  async _open(hass, token) {
    await newSession(hass);
    timer ??= setInterval(async () => {  // keep the session alive while HA is open
      try { await this._hass.callWS({ type: "ha-ingress/validate_session", session }); } catch { await newSession(this._hass); }
    }, 60000);
    this._render(`/api/ingress/${token}/`);
  }
  _render(src) {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<ha-card style="height:${css(this._c.height) || "100%"};overflow:hidden">
      <iframe src="${src}" style="border:0;width:100%;height:100%;display:block"
              allow="clipboard-read; clipboard-write"></iframe></ha-card>`;
    if (this._c.css) this.shadowRoot.querySelector("iframe").addEventListener("load", (e) => {
      try {  // ingress pages are same-origin; anything else throws and is left as it is
        const d = e.target.contentDocument, st = d.createElement("style");
        st.textContent = this._c.css;
        d.head.appendChild(st);
      } catch {}
    });
    for (const ms of [0, 500, 1500, 4000]) setTimeout(() => this._fit(), ms);  // the dashboard keeps laying out
  }
  getCardSize() { return 12; }
  getGridOptions() { return { columns: "full", rows: 15 }; }
}
customElements.define("ingress-frame-card", IngressFrameCard);

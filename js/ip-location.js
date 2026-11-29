// ip-location.js — locatie + IP van de bezoeker in de LOC-balk onder de nav
//
// - Bron: /api/loc op deze site zelf (netlify/edge-functions/loc.js). Het IP
//   gaat dus niet naar een externe dienst; Netlify (de host) ziet het al bij
//   elk verzoek. Geen toestemmingsvenster van de browser.
// - Het IP wordt alleen aan de bezoeker zelf getoond. Het resultaat blijft enkel
//   in sessionStorage van de bezoeker (verdwijnt bij sluiten van de tab),
//   zodat niet elke pagina opnieuw een lookup doet.
// - Bij een fout of timeout: stille fallback (tekst uit data-fallback, IP verborgen).

(() => {
  const locEl  = document.getElementById('location');
  const ipEl   = document.getElementById('visitor-ip');
  const ipWrap = ipEl ? ipEl.closest('.nav-ip') : null;
  if (!locEl) return;

  const CACHE_KEY = 'visitorGeo.v3';   // versie verhogen = oude cache negeren (v3: eigen /api/loc)
  const TIMEOUT_MS = 4000;

  // Eigen endpoint (absoluut pad: werkt ook op de 404-pagina op elke diepte).
  // Ontbrekende getallen worden undefined (Number(null) zou 0 geven = 0°N 0°E).
  const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : undefined);
  const providers = [
    {
      url: '/api/loc',
      map: d => (d && typeof d === 'object')
        ? { ip: d.ip, city: d.city, region: d.region, cc: d.cc, lat: num(d.lat), lon: num(d.lon) }
        : null,
    },
  ];

  // Alleen tekens die in een IPv4/IPv6-adres voorkomen
  const isIp = v => typeof v === 'string' && v.length <= 45 && /^[0-9a-fA-F:.]+$/.test(v);

  function formatCoords(lat, lon) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return '';
    const ns = lat >= 0 ? 'N' : 'S';
    const ew = lon >= 0 ? 'E' : 'W';
    return `${Math.abs(lat).toFixed(4)}° ${ns}, ${Math.abs(lon).toFixed(4)}° ${ew}`;
  }

  // Landcode → landnaam in de taal van de pagina (nl: "België", en: "Belgium").
  // Geen geldige code, geen Intl.DisplayNames of een fout → de code zelf.
  function countryName(cc) {
    if (!/^[A-Za-z]{2}$/.test(cc)) return cc;
    try {
      const lang = document.documentElement.lang || 'nl';
      const name = new Intl.DisplayNames([lang], { type: 'region' }).of(cc.toUpperCase());
      return typeof name === 'string' && name ? name : cc;
    } catch (e) {
      return cc;
    }
  }

  function render(geo) {
    const coords = formatCoords(Number(geo.lat), Number(geo.lon));
    // Plaats: stad → anders regio (+ landcode) → anders de volledige landnaam
    // (Netlify geeft bij mobiel IPv6 vaak alleen het land).
    const clean = v => (typeof v === 'string' ? v.trim().slice(0, 40).toUpperCase() : '');
    const area = clean(geo.city) || clean(geo.region);
    const cc = typeof geo.cc === 'string' ? geo.cc.trim() : '';
    const place = area
      ? [area, clean(cc)].filter(Boolean).join(', ')
      : clean(countryName(cc));
    if (!coords && !place) return false;

    // Coördinaten in een eigen <span class="loc-coords">: op een smal scherm
    // verbergt css/layout.css die, zodat de LOC-balk op één regel blijft.
    // Alleen als er ook een plaats is; anders blijven de coördinaten gewoon staan.
    // Tekst altijd via textContent/createTextNode: nooit HTML uit de API.
    if (coords && place) {
      const coordsEl = document.createElement('span');
      coordsEl.className = 'loc-coords';
      coordsEl.textContent = `${coords} — `;
      locEl.replaceChildren(coordsEl, document.createTextNode(place));
    } else {
      locEl.textContent = coords || place;
    }

    // Coördinaten delen met andere scripts op de pagina (wereldbol op de home)
    const lat = Number(geo.lat), lon = Number(geo.lon);
    if (Number.isFinite(lat) && Number.isFinite(lon)) {
      document.documentElement.dataset.geoLat = lat;
      document.documentElement.dataset.geoLon = lon;
      document.dispatchEvent(new CustomEvent('visitor-geo', { detail: { lat, lon } }));
    }
    if (ipEl && ipWrap && isIp(geo.ip)) {
      const groups = geo.ip.split(':');
      if (groups.length > 4) {
        // IPv6: volledig adres + korte vorm (eerste 4 groepen + "…").
        // css/layout.css toont op een smal scherm (≤900px) alleen de korte vorm,
        // zodat de plaats ernaast zichtbaar blijft. IPv4 wordt nooit ingekort.
        const full = document.createElement('span');
        full.className = 'ip-full';
        full.textContent = geo.ip;
        const short = document.createElement('span');
        short.className = 'ip-short';
        short.textContent = `${groups.slice(0, 4).join(':')}…`;
        ipEl.replaceChildren(full, short);
        ipEl.title = geo.ip;               // volledig adres bij aanwijzen/lang tikken
      } else {
        ipEl.textContent = geo.ip;
      }
      ipWrap.hidden = false;
    }
    return true;
  }

  function renderFallback() {
    locEl.textContent = locEl.dataset.fallback || '—';
    if (ipWrap) ipWrap.hidden = true;
  }

  async function lookup(provider) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
    try {
      const res = await fetch(provider.url, {
        signal: ctrl.signal,
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        cache: 'no-store',
      });
      if (!res.ok) return null;
      return provider.map(await res.json());
    } catch {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function init() {
    // 1) Eerder resultaat uit deze sessie
    try {
      const cached = JSON.parse(sessionStorage.getItem(CACHE_KEY));
      if (cached && render(cached)) return;
    } catch { /* sessionStorage niet beschikbaar of ongeldig → gewoon ophalen */ }

    // 2) Diensten één voor één proberen
    for (const provider of providers) {
      const geo = await lookup(provider);
      if (geo && render(geo)) {
        try { sessionStorage.setItem(CACHE_KEY, JSON.stringify(geo)); } catch { /* negeren */ }
        return;
      }
    }

    // 3) Niets gelukt → stil terugvallen
    renderFallback();
  }

  init();
})();

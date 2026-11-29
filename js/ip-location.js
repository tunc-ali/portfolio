// ip-location.js — locatie + IP van de bezoeker in de LOC-balk onder de nav
//
// - Op basis van het IP-adres: geen toestemmingsvenster van de browser.
// - Het IP wordt alleen aan de bezoeker zelf getoond; er wordt niets
//   naar een eigen server gestuurd of gelogd. Het resultaat blijft enkel
//   in sessionStorage van de bezoeker (verdwijnt bij sluiten van de tab),
//   zodat niet elke pagina opnieuw een lookup doet.
// - Bij een fout: stille fallback (tekst uit data-fallback, IP verborgen).

(() => {
  const locEl  = document.getElementById('location');
  const ipEl   = document.getElementById('visitor-ip');
  const ipWrap = ipEl ? ipEl.closest('.nav-ip') : null;
  if (!locEl) return;

  const CACHE_KEY = 'visitorGeo.v2';   // versie verhogen = oude cache negeren
  const TIMEOUT_MS = 4000;

  // Publieke lookup-diensten (HTTPS + CORS, geen API-key). Tweede = reserve.
  // ipapi.co staat eerst: die geeft de stad (gemeente) terug. ipwho.is zet in
  // "city" soms een wijknaam (bv. "Historisch Centrum"), dus enkel als reserve.
  const providers = [
    {
      url: 'https://ipapi.co/json/',
      map: d => d.error ? null
        : { ip: d.ip, city: d.city, region: d.region, cc: d.country_code, lat: d.latitude, lon: d.longitude },
    },
    {
      url: 'https://ipwho.is/?fields=ip,success,city,region,country_code,latitude,longitude',
      map: d => d.success === false ? null
        : { ip: d.ip, city: d.city, region: d.region, cc: d.country_code, lat: d.latitude, lon: d.longitude },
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

  function render(geo) {
    const coords = formatCoords(Number(geo.lat), Number(geo.lon));
    // Plaats: stad → anders regio → anders alleen het land
    const clean = v => (typeof v === 'string' ? v.trim().slice(0, 40).toUpperCase() : '');
    const place = [clean(geo.city) || clean(geo.region), clean(geo.cc)]
      .filter(Boolean)
      .join(', ');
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

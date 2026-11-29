// netlify/edge-functions/loc.js — eigen (first-party) locatie voor de LOC-balk
//
// GET /api/loc → { ip, city, region, cc, lat, lon } van de bezoeker zelf.
// Wordt gebruikt door js/ip-location.js (en via het event 'visitor-geo' door de wereldbol).
//
// - Bron: alleen context.ip en context.geo van Netlify. Request-headers zoals
//   X-Forwarded-For worden NIET gelezen: die kan een bezoeker zelf invullen.
// - Alleen GET. Elke andere methode (ook HEAD) → 405 met "Allow: GET".
// - Niet cachen (elke bezoeker krijgt zijn eigen gegevens), geen CORS-header
//   (alleen de eigen site gebruikt dit), niets loggen (geen console.*).
// - De headers staan hier in de code: Netlify past [[headers]] uit netlify.toml
//   niet toe op antwoorden van edge functions.
// - Gewoon JavaScript zonder imports (Deno-runtime van Netlify).

const HEADERS = {
  'Content-Type': 'application/json; charset=utf-8',
  'Cache-Control': 'no-store, private',
  'X-Content-Type-Options': 'nosniff',
};

// Tekst: niet-lege string, ingekort; anders null
const text = (v) => (typeof v === 'string' && v.trim() ? v.trim().slice(0, 100) : null);
// Getal: alleen een eindig getal; anders null
const number = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

export default (request, context) => {
  if (request.method !== 'GET') {
    return new Response(null, {
      status: 405,
      headers: { ...HEADERS, Allow: 'GET' },
    });
  }

  const geo = (context && context.geo) || {};
  const body = {
    ip: text(context && context.ip),
    city: text(geo.city),
    region: text(geo.subdivision && geo.subdivision.name),
    cc: text(geo.country && geo.country.code),
    lat: number(geo.latitude),
    lon: number(geo.longitude),
  };

  return new Response(JSON.stringify(body), { status: 200, headers: HEADERS });
};

export const config = { path: '/api/loc' };

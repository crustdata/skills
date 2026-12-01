// suggest.mjs: company autocomplete for your backend. Node 18+, no dependencies.
// Typed text in, up to 5 companies out: { name, domain, logo, headcount }. Holds your Crustdata API key, so it
// runs on the server; the React component in CompanyAutocomplete.tsx calls it through your own route.
//
//   // Express:  app.get('/api/companies', async (req, res) => res.json(await suggest(req.query.q)));
//   // Next.js:  export async function GET(req) { return Response.json(await suggest(new URL(req.url).searchParams.get('q'))); }
//
// Cost: the name typeahead is free; logo and domain cost 0.03 per suggestion (0.15 for 5). Results are cached by
// the lowercase query, so a repeated query is free. Any error or timeout returns what it has (possibly []).

const API = 'https://api.crustdata.com';
const cache = new Map();

async function post(path, body, signal) {
  const res = await fetch(API + path, {
    method: 'POST',
    headers: { Authorization: `Bearer ${process.env.CRUSTDATA_API_KEY}`, 'x-api-version': '2025-11-01', 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok) throw new Error(`crustdata ${res.status}`); // 401/402/403/429
  return res.json();
}

export async function suggest(text, { limit = 5, timeoutMs = 2000 } = {}) {
  const q = String(text || '').trim();
  if (q.length < 2) return [];
  const key = q.toLowerCase();
  if (cache.has(key)) return cache.get(key);
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    // 1. Free: company names that match what was typed, best first
    const { suggestions = [] } = await post('/company/search/autocomplete', { field: 'basic_info.name', query: q, limit: limit + 3 }, ctrl.signal);
    const names = [...new Set(suggestions.map(s => s.value))].slice(0, limit);
    // 2. 0.03 each: the biggest company with that exact name, for its logo and domain
    const rows = await Promise.all(names.map(name =>
      post('/company/search', {
        filters: { field: 'basic_info.name', type: '=', value: name },
        sorts: [{ field: 'headcount.total', order: 'desc' }],
        limit: 1,
        fields: ['basic_info.name', 'basic_info.primary_domain', 'basic_info.logo_permalink', 'headcount.total'],
      }, ctrl.signal).then(r => r.companies?.[0]).catch(() => null)));
    const seen = new Set();
    const out = rows
      .filter(c => c?.basic_info?.primary_domain && c.basic_info.logo_permalink) // no website or logo: leave it out
      .filter(c => !seen.has(c.basic_info.primary_domain) && seen.add(c.basic_info.primary_domain))
      .map(c => ({ name: c.basic_info.name, domain: c.basic_info.primary_domain, logo: c.basic_info.logo_permalink, headcount: c.headcount?.total ?? null }));
    cache.set(key, out);
    return out;
  } catch {
    return []; // the input keeps working as a plain text field
  } finally {
    clearTimeout(timer);
  }
}

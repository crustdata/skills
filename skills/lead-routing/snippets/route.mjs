// route.mjs: give a signup email a segment and an owner from company size. Node 18+, no dependencies.
// Run it on your backend (it holds your Crustdata API key). Rules live in routing-rules.json next to it.
//
//   import { route } from './route.mjs';
//   await route(user.email);   // { segment: 'Enterprise', owner: 'Enterprise AE 1', company: '...', headcount: 2400 }
//
// Cost: one company lookup per new domain, 0.03 credits per row returned (up to 3). Cache by domain: the next signup
// from the same company is free. Any error or timeout routes by the `unknown` rule, so no lead is ever dropped.
import { readFileSync } from 'node:fs';

const RULES = JSON.parse(readFileSync(new URL('./routing-rules.json', import.meta.url)));
const FREE_MAIL = /^(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|msn|icloud|me|mac|aol|proton|protonmail|pm|gmx|yandex|mail|zoho|hey|fastmail|qq|163)\./i;
const cache = new Map(); // domain -> company or null
const turns = {}; // round-robin position per segment

async function company(domain, timeoutMs) {
  if (cache.has(domain)) return cache.get(domain);
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  let found = null;
  try {
    const res = await fetch('https://api.crustdata.com/company/search', {
      method: 'POST',
      headers: { Authorization: `Bearer ${process.env.CRUSTDATA_API_KEY}`, 'x-api-version': '2025-11-01', 'Content-Type': 'application/json' },
      body: JSON.stringify({
        filters: { field: 'basic_info.primary_domain', type: '=', value: domain },
        sorts: [{ field: 'headcount.total', order: 'desc' }],
        limit: 3,
        fields: ['basic_info.name', 'basic_info.primary_domain', 'headcount.total'],
      }),
      signal: ctrl.signal,
    });
    if (!res.ok) return null; // 401/402/403/429: route by the `unknown` rule, do not cache
    const { companies = [] } = await res.json();
    // On a shared host (notion.so) keep only a company whose name matches the domain.
    const stem = domain.split('.')[0], key = c => String(c.basic_info?.name || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const c = companies.find(x => key(x).length >= 3 && (key(x).startsWith(stem) || stem.startsWith(key(x)))) || (companies.length === 1 ? companies[0] : null);
    found = c ? { company: c.basic_info.name, headcount: c.headcount?.total ?? null } : null;
    cache.set(domain, found);
  } catch {
    return null; // timeout or network: route by the `unknown` rule
  } finally {
    clearTimeout(timer);
  }
  return found;
}

export async function route(email, { timeoutMs = 1500 } = {}) {
  const domain = String(email).toLowerCase().trim().split('@')[1] || '';
  const byName = name => RULES.segments.find(s => s.name === name) || RULES.segments.at(-1);
  let segment, c = null;
  if (!domain || FREE_MAIL.test(domain)) segment = byName(RULES.personal);
  else {
    c = await company(domain, timeoutMs);
    segment = c?.headcount == null ? byName(RULES.unknown) : RULES.segments.find(s => c.headcount >= (s.minHeadcount || 0)) || RULES.segments.at(-1);
  }
  const owners = segment.owners || [];
  const i = (turns[segment.name] = ((turns[segment.name] ?? -1) + 1) % Math.max(owners.length, 1));
  return { segment: segment.name, owner: owners[i] ?? null, company: c?.company ?? null, headcount: c?.headcount ?? null };
}

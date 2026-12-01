// autofill.mjs: pre-fill a signup form from the email. Node 18+ (built-in fetch), no dependencies.
// Run it on your backend: it holds your Crustdata API key, so never ship it to the browser.
//
//   import { autofill } from './autofill.mjs';
//   const fields = await autofill(req.body.email);   // e.g. 'alex.rivera@yourcompany.com'
//   // { firstName, lastName, jobTitle, company, companyDomain, companySize, industry, country }
//   // Each one is a string, or null when it could not be filled.
//
// Cost: 0.03 credits for the company + 0.03 per person row returned (1 row for first.last@, up to 5 for first@).
// Any error, timeout or empty result returns nulls for those fields, so the form simply stays empty there.

const API = 'https://api.crustdata.com';
const FREE_MAIL = /^(gmail|googlemail|yahoo|ymail|hotmail|outlook|live|msn|icloud|me|mac|aol|proton|protonmail|pm|gmx|yandex|mail|zoho|hey|fastmail|qq|163)\./i;
// Role mailboxes (jobs@, info@ ...) belong to no one person: keep the company fields, skip the person search.
const ROLE_MAIL = /^(jobs|hello|info|sales|support|team|contact|careers|hr|admin|billing|noreply|no-reply|no_reply)$/;
const SENIORITY = { 'CXO': 6, 'Owner / Partner': 5, 'Vice President': 4, 'Director': 3, 'Manager': 2, 'Entry Level Manager': 2, 'Senior': 1 };

async function post(path, body, timeoutMs) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(API + path, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${process.env.CRUSTDATA_API_KEY}`,
        'x-api-version': '2025-11-01',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });
    if (!res.ok) return null; // 401 bad key, 402 out of credits, 403 not on plan, 429 rate limit: fall back
    return await res.json();
  } catch {
    return null; // timeout or network error: fall back
  } finally {
    clearTimeout(timer);
  }
}

export async function autofill(email, { timeoutMs = 1500 } = {}) {
  const out = { firstName: null, lastName: null, jobTitle: null, company: null, companyDomain: null, companySize: null, industry: null, country: null };
  const [local = '', domain = ''] = String(email).toLowerCase().trim().split('@');
  if (!domain || FREE_MAIL.test(domain)) return out; // personal email: nothing to look up

  // 1. The company that owns the email's domain (0.03 credits)
  const c = await post('/company/search', {
    filters: { field: 'basic_info.primary_domain', type: '=', value: domain },
    sorts: [{ field: 'headcount.total', order: 'desc' }],
    limit: 1,
    fields: ['basic_info.crustdata_company_id', 'basic_info.name', 'basic_info.primary_domain', 'basic_info.employee_count_range',
      'taxonomy.professional_network_industry', 'locations.country'],
  }, timeoutMs);
  const co = c?.companies?.[0];
  const key = s => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const stem = domain.split('.')[0], nm = key(co?.basic_info?.name);
  // A shared host (notion.so, github.io) lists many tiny workspaces: keep a match only if it is the only company
  // on that domain or its name matches the domain.
  if (!co || !(c.total_count === 1 || (nm.length >= 3 && (nm.startsWith(stem) || stem.startsWith(nm))))) return out;
  const companyId = co.crustdata_company_id ?? co.basic_info?.crustdata_company_id;
  Object.assign(out, {
    company: co.basic_info?.name ?? null,
    companyDomain: co.basic_info?.primary_domain ?? domain,
    companySize: co.basic_info?.employee_count_range ?? null,
    industry: co.taxonomy?.professional_network_industry ?? null,
    country: co.locations?.country ?? null,
  });

  // 2. The person: the name in the email, currently at that company, verified profile (0.03 per row)
  if (ROLE_MAIL.test(local.replace(/\+.*$/, ''))) return out; // jobs@, info@ ... keep the company fields only
  const names = local.replace(/\+.*$/, '').split(/[._-]+/).filter(t => /^[a-z]{2,}$/.test(t)).slice(0, 2);
  if (!names.length) return out; // no name in the address: keep the company fields only
  const p = await post('/person/search', {
    filters: {
      op: 'and',
      conditions: [
        { field: 'experience.employment_details.current.company_id', type: '=', value: companyId },
        ...names.map(n => ({ field: 'basic_profile.name', type: '(.)', value: n })),
        { field: 'professional_network.connections', type: '=>', value: 100 },
      ],
    },
    fields: ['basic_profile.name', 'experience.employment_details.current'],
    limit: names.length === 2 ? 1 : 5,
  }, timeoutMs);
  const roleAt = x => (x.experience?.employment_details?.current || []).find(e => Number(e.crustdata_company_id) === Number(companyId));
  const people = (p?.profiles || [])
    .filter(x => roleAt(x) && !/\b(intern|student|campus|advisor)\b/i.test(roleAt(x).title || ''))
    .filter(x => names.length === 2 || String(x.basic_profile?.name || '').toLowerCase().split(/\s+/)[0] === names[0])
    .sort((a, b) => (SENIORITY[roleAt(b).seniority_level] || 0) - (SENIORITY[roleAt(a).seniority_level] || 0));
  const person = people[0];
  if (person) {
    const [first, ...rest] = String(person.basic_profile.name).trim().split(/\s+/);
    Object.assign(out, { firstName: first, lastName: rest.join(' ') || null, jobTitle: roleAt(person).title || null });
  }
  return out;
}

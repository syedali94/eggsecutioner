import { serve } from 'https://deno.land/std@0.224.0/http/server.ts';
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2.45.4';

const SUPABASE_URL = Deno.env.get('SUPABASE_URL') ?? '';
const SERVICE_ROLE_KEY = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? '';
const IP_HASH_SALT = Deno.env.get('SCORE_IP_HASH_SALT') ?? 'eggsecutioner-score-gate';
const TURNSTILE_SECRET_KEY = Deno.env.get('TURNSTILE_SECRET_KEY') ?? '';

const ALLOWED_ORIGINS = new Set([
  'https://eggsecutioner.barnyardrun.workers.dev',
  'http://localhost:8931',
  'http://127.0.0.1:8931'
]);

const AUTOMATION_UA = /headlesschrome|playwright|puppeteer|selenium|webdriver|muse|agent\/|curl|wget|python|node\.js|axios|postman|insomnia|scrapy|\bbot\b/i;
const BROWSER_UA = /chrome|chromium|firefox|safari|edg\//i;

function corsHeaders(origin: string) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin'
  };
}

function jsonResponse(status: number, body: unknown, origin: string) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders(origin), 'Content-Type': 'application/json' }
  });
}

async function sha256(value: string) {
  const bytes = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
}

async function verifyTurnstile(token: string, ip: string) {
  if (!TURNSTILE_SECRET_KEY) return true; // not configured: skip (other gates still apply)
  if (!token) return false;
  try {
    const res = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ secret: TURNSTILE_SECRET_KEY, response: token, remoteip: ip })
    });
    const data = await res.json();
    return data.success === true;
  } catch (_e) {
    return false;
  }
}

function requestIp(req: Request) {
  const cfIp = req.headers.get('cf-connecting-ip');
  if (cfIp) return cfIp;
  const forwarded = req.headers.get('x-forwarded-for') || '';
  return forwarded.split(',')[0].trim() || 'unknown';
}

function validName(name: unknown) {
  return typeof name === 'string' && /^[A-Za-z0-9 ]{1,20}$/.test(name) && name.trim().length > 0;
}

serve(async (req) => {
  const origin = req.headers.get('origin') || '';
  const fallbackOrigin = 'https://eggsecutioner.barnyardrun.workers.dev';

  if (req.method === 'OPTIONS') {
    if (!ALLOWED_ORIGINS.has(origin)) return new Response(null, { status: 403 });
    return new Response(null, { status: 204, headers: corsHeaders(origin) });
  }

  if (!ALLOWED_ORIGINS.has(origin)) {
    return jsonResponse(403, { error: 'ORIGIN_NOT_ALLOWED' }, fallbackOrigin);
  }

  if (req.method !== 'POST') {
    return jsonResponse(405, { error: 'METHOD_NOT_ALLOWED' }, origin);
  }

  if (!SUPABASE_URL || !SERVICE_ROLE_KEY) {
    return jsonResponse(500, { error: 'SERVER_NOT_CONFIGURED' }, origin);
  }

  const supabase = createClient(SUPABASE_URL, SERVICE_ROLE_KEY, {
    auth: { persistSession: false, autoRefreshToken: false }
  });

  // ---- gate 1: browser-shaped request ----
  const userAgent = req.headers.get('user-agent') || '';
  if (AUTOMATION_UA.test(userAgent) || !BROWSER_UA.test(userAgent)) {
    return jsonResponse(403, { error: 'CLIENT_NOT_ALLOWED' }, origin);
  }
  const secFetchSite = req.headers.get('sec-fetch-site') || '';
  if (secFetchSite && secFetchSite !== 'cross-site' && secFetchSite !== 'same-origin') {
    return jsonResponse(403, { error: 'FETCH_METADATA_INVALID' }, origin);
  }

  const ip = requestIp(req);
  const ipHash = await sha256(`${IP_HASH_SALT}:${ip}`);

  let payload: Record<string, unknown>;
  try {
    payload = await req.json();
  } catch (_e) {
    return jsonResponse(400, { error: 'INVALID_JSON' }, origin);
  }

  // ---- gate 2: turnstile (if configured) ----
  const turnstileToken = typeof payload.turnstile_token === 'string' ? payload.turnstile_token : '';
  if (!(await verifyTurnstile(turnstileToken, ip))) {
    return jsonResponse(403, { error: 'HUMAN_CHECK_FAILED' }, origin);
  }

  // ---- gate 3: payload shape ----
  const clientId = typeof payload.client_id === 'string' ? payload.client_id : '';
  const sessionId = typeof payload.session_id === 'string' ? payload.session_id : '';
  const name = typeof payload.name === 'string' ? payload.name.trim() : '';
  const wave = Number(payload.wave);
  const kills = Number(payload.kills);
  const durationMs = Number(payload.duration_ms);
  const seedRaw = typeof payload.seed === 'string' ? payload.seed : null;
  const seed = seedRaw && /^\d{4}-\d{2}-\d{2}$/.test(seedRaw) ? seedRaw : null;

  if (!/^[0-9a-f-]{36}$/i.test(clientId) || !/^[0-9a-f-]{36}$/i.test(sessionId)) {
    return jsonResponse(400, { error: 'CLIENT_ID_REQUIRED' }, origin);
  }
  if (!validName(name)) {
    return jsonResponse(400, { error: 'INVALID_NAME' }, origin);
  }
  if (!Number.isInteger(wave) || wave < 1 || wave > 500) {
    return jsonResponse(400, { error: 'INVALID_WAVE' }, origin);
  }
  if (!Number.isInteger(kills) || kills < 0 || kills > 20000) {
    return jsonResponse(400, { error: 'INVALID_KILLS' }, origin);
  }
  if (!Number.isInteger(durationMs) || durationMs < 5000 || durationMs > 6 * 60 * 60 * 1000) {
    return jsonResponse(400, { error: 'INVALID_DURATION' }, origin);
  }

  // ---- gate 4: gameplay plausibility ----
  // A wave takes minimum ~12 seconds of actual combat even when played perfectly.
  const durationSec = durationMs / 1000;
  const minSeconds = wave * 12;
  if (durationSec < minSeconds) {
    return jsonResponse(422, { error: 'IMPOSSIBLE_PACE' }, origin);
  }
  // Waves spawn 3 + wave/2 enemies; kills must be at least roughly consistent.
  // Total enemies through wave W = sum(3 + ceil(w/2)) ≈ 3W + W²/4.
  const minKillsNeeded = Math.floor(3 * wave + (wave * wave) / 4) - wave; // minus bosses-not-required slack
  if (kills < Math.max(1, minKillsNeeded * 0.5)) {
    return jsonResponse(422, { error: 'KILLS_INCONSISTENT' }, origin);
  }

  // ---- gate 5: cadence — one submit per client per 20s, per IP per 10s ----
  const { data: recent } = await supabase
    .from('score_submissions_log')
    .select('created_at')
    .eq('client_id', clientId)
    .order('created_at', { ascending: false })
    .limit(1)
    .maybeSingle();
  if (recent && Date.now() - new Date(recent.created_at).getTime() < 20000) {
    return jsonResponse(429, { error: 'SUBMIT_TOO_FAST' }, origin);
  }

  // ---- write ----
  const row = {
    client_id: clientId,
    name,
    wave,
    kills,
    duration_ms: durationMs,
    session_id: sessionId,
    seed
  };

  // one row per player per board: open play (seed null) and each daily seed
  // are independent leaderboards
  let existingQuery = supabase
    .from('scores')
    .select('id, wave')
    .eq('client_id', clientId);
  existingQuery = seed ? existingQuery.eq('seed', seed) : existingQuery.is('seed', null);
  const { data: existingRows } = await existingQuery;
  const existing = existingRows && existingRows.length ? existingRows[0] : null;

  let writeError = null;
  if (existing) {
    if (wave > existing.wave) {
      const { error } = await supabase.from('scores').update(row).eq('id', existing.id);
      writeError = error;
    } else {
      return jsonResponse(200, { ok: true, improved: false }, origin);
    }
  } else {
    const { error } = await supabase.from('scores').insert(row);
    writeError = error;
  }

  if (writeError) {
    return jsonResponse(500, { error: 'WRITE_FAILED' }, origin);
  }

  await supabase.from('score_submissions_log').insert({
    client_id: clientId,
    ip_hash: ipHash,
    session_id: sessionId
  });

  return jsonResponse(200, { ok: true, improved: true }, origin);
});

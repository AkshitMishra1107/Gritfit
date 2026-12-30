// No content, credential, audio, token or IP logging. No third-party runtime dependencies.
export const LIMITS = Object.freeze({
  global: { requests: 60, inputChars: 100000, outputTokens: 8000, speechChars: 20000, sttSeconds: 600 },
  device: { requests: 10, inputChars: 20000, outputTokens: 2000, speechChars: 4000, sttSeconds: 120 },
  request: { inputChars: 14000, outputTokens: 384, speechChars: 1800, sttSeconds: 25 },
  enrollment: { perIpPerDay: 2, globalPerDay: 10, retainedDevices: 256, tokenLifetimeSeconds: 604800 },
  dispatch: { minimumIntervalMs: 1100, maximumPending: 4, timeoutMs: 35000 },
});
const HOST = 'https://api.vachana.ai';
const CHAT = '/v1/chat/completions', TTS = '/api/v1/tts/inference', STT = '/stt/v3';
const ROUTES = new Set([CHAT, TTS, STT]);
const TOKEN_HEADER = 'X-Gritfit-Device-Token';
const INTERNAL_IP_HEADER = 'X-Gritfit-Internal-IP-Hash';
const encoder = new TextEncoder();
const emptyUsage = () => ({ requests: 0, inputChars: 0, outputTokens: 0, speechChars: 0, sttSeconds: 0 });
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
class Refusal extends Error {
  constructor(status, code) { super(code); this.status = status; this.code = code; }
}
function insist(condition, code = 'invalid_request', status = 400) {
  if (!condition) throw new Refusal(status, code);
}
function json(value, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
function keys(value, allowed) {
  insist(object(value) && Object.keys(value).every(key => allowed.includes(key)));
}
function noMobileKey(request) {
  insist(!['X-API-Key-ID', 'X-API-Key', 'Authorization'].some(name => request.headers.has(name)), 'mobile_provider_key_forbidden');
}
export async function sha256(value) {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', encoder.encode(value))), b => b.toString(16).padStart(2, '0')).join('');
}
export async function hashEnrollmentIp(ip, secret, day) {
  insist(typeof ip === 'string' && ip.length > 0 && ip.length <= 100 && typeof secret === 'string' && secret.length >= 32,
    'enrollment_unavailable', 503);
  const key = await crypto.subtle.importKey('raw', encoder.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return Array.from(new Uint8Array(await crypto.subtle.sign('HMAC', key, encoder.encode(`${day}|${ip}`))), b => b.toString(16).padStart(2, '0')).join('');
}
function randomToken() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes)).replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
}
export async function readBounded(stream, maximum, declaredLength = null, timeoutMs = 10000) {
  if (declaredLength !== null) insist(/^\d+$/.test(declaredLength) && Number(declaredLength) <= maximum, 'body_too_large', 413);
  if (!stream) return new Uint8Array();
  const reader = stream.getReader();
  const chunks = []; let length = 0;
  let timer;
  const deadline = new Promise((_, reject) => { timer = setTimeout(() => {
    reject(new Refusal(408, 'body_timeout'));
    void reader.cancel().catch(() => {});
  }, timeoutMs); });
  try {
    for (;;) {
      const { done, value } = await Promise.race([reader.read(), deadline]);
      if (done) break;
      length += value.byteLength;
      insist(length <= maximum, 'body_too_large', 413);
      chunks.push(value);
    }
    const result = new Uint8Array(length); let offset = 0;
    for (const chunk of chunks) { result.set(chunk, offset); offset += chunk.byteLength; }
    return result;
  } catch (error) {
    void reader.cancel().catch(() => {});
    throw error;
  } finally { clearTimeout(timer); reader.releaseLock(); }
}
async function requestJson(request, maximum) {
  insist(request.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() === 'application/json');
  const bytes = await readBounded(request.body, maximum, request.headers.get('Content-Length'));
  try {
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
  } catch {
    throw new Refusal(400, 'invalid_request');
  } finally {
    bytes.fill(0);
  }
}
function chat(value) {
  keys(value, ['model', 'messages', 'temperature', 'max_tokens', 'reasoning_effort', 'stream', 'response_format']);
  insist(value.model === 'evon-v3.5' && Array.isArray(value.messages) && value.messages.length >= 1 && value.messages.length <= 10);
  for (const message of value.messages) {
    keys(message, ['role', 'content']);
    insist(['system', 'user', 'assistant'].includes(message.role) && typeof message.content === 'string' && message.content.length > 0);
  }
  const inputChars = JSON.stringify(value.messages).length;
  const outputTokens = value.max_tokens ?? 384;
  insist(inputChars <= 14000 && Number.isInteger(outputTokens) && outputTokens >= 1 && outputTokens <= 384);
  insist(value.stream === undefined || value.stream === false);
  insist(value.reasoning_effort === undefined || value.reasoning_effort === 'none');
  insist(value.temperature === undefined || (typeof value.temperature === 'number' && value.temperature >= 0 && value.temperature <= 1));
  if (value.response_format !== undefined) { keys(value.response_format, ['type']); insist(value.response_format.type === 'json_object'); }
  return { bytes: encoder.encode(JSON.stringify({ model: 'evon-v3.5', messages: value.messages, temperature: value.temperature ?? 0.5,
    max_tokens: outputTokens, reasoning_effort: 'none', stream: false, response_format: { type: 'json_object' } })),
  type: 'application/json', cost: { inputChars, outputTokens }, maximum: 65536 };
}
function tts(value) {
  keys(value, ['model', 'voice', 'language', 'text', 'audio_config']);
  insist(value.model === 'timbre-v2.5' && ['Shlok', 'Poorvi', 'Trupti', 'Pranav'].includes(value.voice) && value.language === 'en-IN');
  insist(typeof value.text === 'string' && value.text.trim().length > 0 && value.text.length <= 1800);
  if (value.audio_config !== undefined) {
    keys(value.audio_config, ['sample_rate', 'container']);
    insist(value.audio_config.sample_rate === 24000 && value.audio_config.container === 'wav');
  }
  return { bytes: encoder.encode(JSON.stringify({ model: 'timbre-v2.5', voice: value.voice, language: 'en-IN', text: value.text,
    audio_config: { sample_rate: 24000, container: 'wav' } })), type: 'application/json', cost: { speechChars: value.text.length }, maximum: 8000000 };
}
export function inspectWav(bytes, { sampleRate, mono = true, maximumSeconds = 25, minimumBytes = 3200 } = {}) {
  insist(bytes.length >= 44 && bytes.length <= 8000000, 'invalid_wav');
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const tag = at => String.fromCharCode(...bytes.subarray(at, at + 4));
  insist(tag(0) === 'RIFF' && tag(8) === 'WAVE' && view.getUint32(4, true) === bytes.length - 8, 'invalid_wav');
  let offset = 12, format = null, data = null;
  while (offset < bytes.length) {
    insist(offset + 8 <= bytes.length, 'invalid_wav');
    const name = tag(offset), length = view.getUint32(offset + 4, true), start = offset + 8;
    insist(length <= bytes.length - start, 'invalid_wav');
    if (name === 'fmt ') {
      insist(format === null && length >= 16, 'invalid_wav');
      format = { encoding: view.getUint16(start, true), channels: view.getUint16(start + 2, true),
        rate: view.getUint32(start + 4, true), byteRate: view.getUint32(start + 8, true),
        alignment: view.getUint16(start + 12, true), bits: view.getUint16(start + 14, true) };
    }
    if (name === 'data') { insist(data === null, 'invalid_wav'); data = bytes.subarray(start, start + length); }
    offset = start + length + (length & 1);
  }
  insist(offset === bytes.length && format && data, 'invalid_wav');
  insist(format.encoding === 1 && format.bits === 16 && format.rate === sampleRate &&
    (mono ? format.channels === 1 : [1, 2].includes(format.channels)) &&
    format.alignment === format.channels * 2 && format.byteRate === format.rate * format.alignment, 'invalid_wav');
  insist(data.length >= minimumBytes && data.length % format.alignment === 0 && data.length <= format.byteRate * maximumSeconds, 'invalid_wav');
  return { data, seconds: Math.ceil(data.length / format.byteRate), rate: format.rate, channels: format.channels };
}
export function pcmWav(data, rate = 16000, channels = 1) {
  const bytes = new Uint8Array(44 + data.length), view = new DataView(bytes.buffer);
  const tag = (at, text) => bytes.set(encoder.encode(text), at);
  tag(0, 'RIFF'); view.setUint32(4, 36 + data.length, true); tag(8, 'WAVE'); tag(12, 'fmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, channels, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * channels * 2, true);
  view.setUint16(32, channels * 2, true); view.setUint16(34, 16, true); tag(36, 'data');
  view.setUint32(40, data.length, true); bytes.set(data, 44); return bytes;
}
async function stt(request) {
  const type = request.headers.get('Content-Type') ?? '';
  insist(/^multipart\/form-data;\s*boundary=(?:"[A-Za-z0-9_-]{1,100}"|[A-Za-z0-9_-]{1,100})$/i.test(type));
  const raw = await readBounded(request.body, 810000, request.headers.get('Content-Length'));
  let wav, multipart;
  try {
    let form;
    try {
      form = await new Response(raw, { headers: { 'Content-Type': type } }).formData();
    } catch {
      throw new Refusal(400, 'invalid_request');
    }
    insist([...form.keys()].length === 3 && [...form.keys()].every(key => ['model', 'language_code', 'audio_file'].includes(key)));
    insist(form.get('model') === 'prisma-v3.0' && form.get('language_code') === 'en-IN');
    const file = form.get('audio_file');
    insist(file && typeof file !== 'string' && file.type === 'audio/wav' && file.size <= 800044, 'invalid_wav');
    wav = new Uint8Array(await file.arrayBuffer());
    const parsed = inspectWav(wav, { sampleRate: 16000 });
    const boundary = `gritfit-${randomToken()}`;
    const prefix = encoder.encode(`--${boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nprisma-v3.0\r\n--${boundary}\r\nContent-Disposition: form-data; name="language_code"\r\n\r\nen-IN\r\n--${boundary}\r\nContent-Disposition: form-data; name="audio_file"; filename="question.wav"\r\nContent-Type: audio/wav\r\n\r\n`);
    const canonical = pcmWav(parsed.data), suffix = encoder.encode(`\r\n--${boundary}--\r\n`);
    multipart = new Uint8Array(prefix.length + canonical.length + suffix.length);
    multipart.set(prefix); multipart.set(canonical, prefix.length); multipart.set(suffix, prefix.length + canonical.length);
    canonical.fill(0);
    return { bytes: multipart, type: `multipart/form-data; boundary=${boundary}`, cost: { sttSeconds: parsed.seconds }, maximum: 32768 };
  } finally { raw.fill(0); wav?.fill(0); }
}

export class ProxyService {
  constructor({ env, storage, fetchImpl = fetch, now = () => Date.now(), tokenGenerator = randomToken,
    sleepImpl = ms => new Promise(resolve => setTimeout(resolve, ms)), timeoutMs = LIMITS.dispatch.timeoutMs }) {
    // Workers requires the global receiver for native fetch; Node does not enforce it.
    this.env = env; this.storage = storage; this.fetchImpl = fetchImpl.bind(globalThis); this.now = now;
    this.tokenGenerator = tokenGenerator; this.timeoutMs = timeoutMs; this.sleepImpl = sleepImpl;
    const key = env.GNANI_API_KEY;
    this.ready = typeof key === 'string' && key.length >= 8 && key.length <= 2000 && !/[\x00-\x1f\x7f-\x9f]/.test(key) &&
      typeof env.INSTALL_IP_HASH_SECRET === 'string' && env.INSTALL_IP_HASH_SECRET.length >= 32 && env.FREE_ALLOCATION_CONFIRMED === 'true';
    this.fingerprint = sha256(JSON.stringify([key ?? '', env.INSTALL_IP_HASH_SECRET ?? '', env.FREE_ALLOCATION_CONFIRMED ?? '', env.CONFIG_REVISION ?? '']));
  }
  async mutate(operation) {
    const fingerprint = await this.fingerprint;
    return this.storage.transaction(async transaction => {
      const saved = await transaction.get('budget');
      // A queued/retried transaction must use its current execution day, not its caller's day.
      const now = this.now(), day = dayOf(now);
      const state = saved ?? { day, usage: emptyUsage(), enrollments: 0, ipEnrollments: {}, devices: {}, blocked: '' };
      state.pending ??= {}; state.nextDispatchAt ??= 0; state.lastDispatchAt ??= 0;
      if (state.fingerprint !== fingerprint) { state.fingerprint = fingerprint; state.blocked = ''; }
      if (day > state.day) { state.day = day; state.usage = emptyUsage(); state.enrollments = 0; state.ipEnrollments = {}; }
      for (const [hash, device] of Object.entries(state.devices)) {
        if (device.expiresAt <= now) delete state.devices[hash];
        else if (state.day > device.day) { device.day = state.day; device.usage = emptyUsage(); }
      }
      for (const [id, expiresAt] of Object.entries(state.pending)) if (expiresAt <= now) delete state.pending[id];
      const result = await operation(state, now);
      await transaction.put('budget', state);
      return result;
    });
  }
  available(state) { insist(this.ready, 'not_configured', 503); insist(!state.blocked, 'provider_blocked', 503); }
  async handle(request, { enrollmentIpHash = '' } = {}) {
    try {
      const url = new URL(request.url), path = url.pathname;
      insist(!url.search && (path === '/health' || path === '/install' || ROUTES.has(path)), 'not_found', 404);
      noMobileKey(request);
      if (path === '/health') {
        insist(request.method === 'GET', 'method_not_allowed', 405);
        return json(await this.mutate(state => ({ configured: Boolean(this.ready && !state.blocked), blocked: state.blocked || (this.ready ? '' : 'not_configured'), limits: LIMITS })));
      }
      insist(request.method === 'POST', 'method_not_allowed', 405);
      if (path === '/install') {
        insist(/^[a-f0-9]{64}$/.test(enrollmentIpHash), 'enrollment_unavailable', 503);
        const body = await readBounded(request.body, 1024, request.headers.get('Content-Length'));
        try { insist(body.length === 0 || new TextDecoder().decode(body).trim() === '{}'); } finally { body.fill(0); }
        const token = this.tokenGenerator();
        insist(/^[A-Za-z0-9_-]{43}$/.test(token), 'enrollment_unavailable', 503);
        const hash = await sha256(token);
        const expiresAt = await this.mutate((state, now) => {
          this.available(state);
          insist(state.enrollments < LIMITS.enrollment.globalPerDay &&
            (state.ipEnrollments[enrollmentIpHash] ?? 0) < LIMITS.enrollment.perIpPerDay &&
            Object.keys(state.devices).length < LIMITS.enrollment.retainedDevices && !state.devices[hash], 'enrollment_limit', 429);
          state.enrollments++;
          state.ipEnrollments[enrollmentIpHash] = (state.ipEnrollments[enrollmentIpHash] ?? 0) + 1;
          const expiresAt = now + LIMITS.enrollment.tokenLifetimeSeconds * 1000;
          state.devices[hash] = { day: state.day, usage: emptyUsage(), expiresAt };
          return expiresAt;
        });
        return json({ device_token: token, expires_at: new Date(expiresAt).toISOString() }, 201);
      }
      const token = request.headers.get(TOKEN_HEADER) ?? '';
      insist(/^[A-Za-z0-9_-]{43}$/.test(token), 'unauthorized', 401);
      const hash = await sha256(token);
      await this.mutate(state => { this.available(state); insist(state.devices[hash], 'unauthorized', 401); });
      const prepared = path === STT ? await stt(request) : path === CHAT ? chat(await requestJson(request, 100000)) : tts(await requestJson(request, 12000));
      const pendingId = randomToken();
      try {
        const reservation = await this.mutate((state, now) => {
          this.available(state);
          const device = state.devices[hash]; insist(device, 'unauthorized', 401);
          insist(Object.keys(state.pending).length < LIMITS.dispatch.maximumPending, 'proxy_busy', 429);
          const cost = { ...emptyUsage(), ...prepared.cost, requests: 1 };
          for (const name of Object.keys(cost)) {
            insist(state.usage[name] + cost[name] <= LIMITS.global[name] && device.usage[name] + cost[name] <= LIMITS.device[name], 'daily_limit', 429);
          }
          for (const name of Object.keys(cost)) { state.usage[name] += cost[name]; device.usage[name] += cost[name]; }
          const dispatchAt = Math.max(now, state.nextDispatchAt);
          state.nextDispatchAt = dispatchAt + LIMITS.dispatch.minimumIntervalMs;
          state.pending[pendingId] = dispatchAt + this.timeoutMs + 5000;
          return { dispatchAt, day: state.day };
        });
        await this.sleepImpl(Math.max(0, reservation.dispatchAt - this.now()));
        // Re-check the actual dispatch time as well as the reserved slot: delayed timers must
        // not wake together and burst. A newly observed upstream block also stops queued calls.
        for (;;) {
          const wait = await this.mutate((state, now) => {
            this.available(state);
            // Keep the original reservation consumed, but never forward it after daily counters
            // roll over. A later explicit client request must reserve the new day's allowance.
            insist(state.day === reservation.day, 'daily_limit', 429);
            insist(state.pending[pendingId], 'proxy_busy', 429);
            const wait = Math.max(0, state.lastDispatchAt + LIMITS.dispatch.minimumIntervalMs - now);
            if (wait === 0) state.lastDispatchAt = now;
            return wait;
          });
          if (wait === 0) break;
          await this.sleepImpl(wait);
        }
        insist(dayOf(this.now()) === reservation.day, 'daily_limit', 429);
        return await this.forward(path, prepared);
      } finally {
        prepared.bytes.fill(0);
        await this.mutate(state => { delete state.pending[pendingId]; });
      }
    } catch (error) {
      return json({ error: error instanceof Refusal ? error.code : 'request_failed' }, error instanceof Refusal ? error.status : 502);
    }
  }
  async forward(path, prepared) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    let bytes;
    try {
      const response = await this.fetchImpl(HOST + path, { method: 'POST', redirect: 'manual', signal: controller.signal,
        headers: { 'X-API-Key-ID': this.env.GNANI_API_KEY, 'Content-Type': prepared.type, Accept: path === TTS ? 'audio/wav' : 'application/json' }, body: prepared.bytes });
      if (![200, 201].includes(response.status)) {
        if ([401, 402, 403, 429].includes(response.status)) await this.mutate(state => {
          state.blocked = [401, 403].includes(response.status) ? 'authentication' : response.status === 402 ? 'payment_or_credits' : 'quota';
        });
        await response.body?.cancel();
        throw new Refusal(502, 'upstream_refused');
      }
      bytes = await readBounded(response.body, prepared.maximum, response.headers.get('Content-Length'), this.timeoutMs);
      if (path === TTS) {
        inspectWav(bytes, { sampleRate: 24000, mono: false, maximumSeconds: 120, minimumBytes: 2 });
        // Response owns its copy; transient received bytes are wiped in finally.
        return new Response(bytes.slice(), { headers: { 'Content-Type': 'audio/wav', 'Cache-Control': 'no-store' } });
      }
      const redact = value => value.replaceAll(this.env.GNANI_API_KEY, '[redacted]').replaceAll(this.env.INSTALL_IP_HASH_SECRET, '[redacted]');
      const body = JSON.parse(redact(new TextDecoder('utf-8', { fatal: true }).decode(bytes)));
      if (path === CHAT) {
        const content = body?.choices?.[0]?.message?.content;
        insist(typeof content === 'string' && content.length <= 10000, 'invalid_upstream_reply', 502);
        const answer = JSON.parse(content);
        insist(object(answer) && typeof answer.reply === 'string' && answer.reply.trim().length > 0 && answer.reply.length <= 1800, 'invalid_upstream_reply', 502);
        return json({ choices: [{ message: { role: 'assistant', content: JSON.stringify({ reply: answer.reply, proposal: answer.proposal ?? null }) } }] });
      }
      insist(body?.success !== false && typeof body?.transcript === 'string', 'invalid_upstream_reply', 502);
      return json({ success: true, transcript: body.transcript.trim().slice(0, 1000) });
    } catch (error) {
      if (error instanceof Refusal && ![400, 408, 413].includes(error.status)) throw error;
      throw new Refusal(502, controller.signal.aborted || (error instanceof Refusal && error.code === 'body_timeout') ? 'upstream_timeout' : 'upstream_failed');
    } finally { clearTimeout(timer); bytes?.fill(0); }
  }
}

// The Durable Object has no public hostname or admin route. All installs and provider calls
// for this credential slot use the same object, including after owner key rotation.
export class CoachBudget {
  constructor(ctx, env) { this.service = new ProxyService({ env, storage: ctx.storage }); }
  fetch(request) { return this.service.handle(request, { enrollmentIpHash: request.headers.get(INTERNAL_IP_HEADER) ?? '' }); }
}

export default {
  async fetch(request, env) {
    try {
      noMobileKey(request);
      const url = new URL(request.url);
      insist(!url.search && (url.pathname === '/health' || url.pathname === '/install' || ROUTES.has(url.pathname)), 'not_found', 404);
      const headers = new Headers();
      for (const name of ['Content-Type', 'Content-Length', TOKEN_HEADER]) if (request.headers.has(name)) headers.set(name, request.headers.get(name));
      if (url.pathname === '/install' && request.method === 'POST') headers.set(INTERNAL_IP_HEADER,
        await hashEnrollmentIp(request.headers.get('CF-Connecting-IP'), env.INSTALL_IP_HASH_SECRET, dayOf(Date.now())));
      const forwarded = new Request(request.url, { method: request.method, headers, body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body, duplex: 'half' });
      return await env.COACH_BUDGET.get(env.COACH_BUDGET.idFromName('gnani-primary')).fetch(forwarded);
    } catch (error) { return json({ error: error instanceof Refusal ? error.code : 'service_unavailable' }, error instanceof Refusal ? error.status : 503); }
  },
};

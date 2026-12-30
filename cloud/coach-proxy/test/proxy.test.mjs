import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { ProxyService, LIMITS, hashEnrollmentIp, sha256, pcmWav, readBounded } from '../index.mjs';

// Transactional, rollback-capable in-memory double for DurableObjectStorage.
class MemoryStorage {
  values = new Map(); tail = Promise.resolve();
  async transaction(callback) {
    const before = this.tail; let release;
    this.tail = new Promise(resolve => { release = resolve; });
    await before;
    const pending = structuredClone(this.values);
    try {
      const result = await callback({ get: async key => structuredClone(pending.get(key)), put: async (key, value) => pending.set(key, structuredClone(value)) });
      this.values = pending;
      return result;
    } finally { release(); }
  }
  snapshot() { return structuredClone(this.values.get('budget')); }
}
const envFixture = overrides => ({ GNANI_API_KEY: 'mock-upstream-credential', INSTALL_IP_HASH_SECRET: 'mock-ip-hash-secret-with-at-least-32-characters',
  FREE_ALLOCATION_CONFIRMED: 'true', CONFIG_REVISION: '1', ...overrides });
const goodChat = () => new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ reply: 'Take a gentle rest.', proposal: null }), reasoning: 'never return this field' } }],
  private_provider_field: 'never return this field' }), { headers: { 'Content-Type': 'application/json' } });
const chatBody = overrides => ({ model: 'evon-v3.5', messages: [{ role: 'user', content: 'Synthetic recovery advice, please.' }], max_tokens: 1, ...overrides });
function harness(overrides = {}) {
  const storage = overrides.storage ?? new MemoryStorage(), env = overrides.env ?? envFixture(), clock = { ms: Date.parse('2026-12-02T12:00:00Z') };
  const calls = [];
  const fetchImpl = overrides.fetchImpl ?? (async (url, options) => {
    calls.push({ url, options: { ...options, body: options.body.slice() } });
    return goodChat();
  });
  const service = new ProxyService({ env, storage, fetchImpl, now: () => clock.ms,
    sleepImpl: async ms => { clock.ms += ms; }, ...overrides });
  return { service, storage, env, clock, calls };
}
const request = (path, token, body = chatBody()) => new Request(`https://proxy.example${path}`, {
  method: 'POST', headers: { 'Content-Type': 'application/json', ...(token ? { 'X-Gritfit-Device-Token': token } : {}) }, body: JSON.stringify(body),
});

test('default fetch keeps the Worker global receiver instead of becoming a service method', async () => {
  const originalFetch = globalThis.fetch;
  let calls = 0;
  // Node fetch tolerates an arbitrary receiver; Workers fetch explicitly does not.
  // Emulate that host requirement without a socket, credential or provider request.
  globalThis.fetch = function guardedWorkerFetch(url, options) {
    assert.equal(this, globalThis, 'Workers native fetch must retain its global receiver');
    assert.equal(url, 'https://api.vachana.ai/v1/chat/completions');
    assert.equal(options.method, 'POST');
    calls++;
    return Promise.resolve(goodChat());
  };
  try {
    const service = new ProxyService({
      env: envFixture(), storage: new MemoryStorage(),
      now: () => Date.parse('2026-12-02T12:00:00Z'), sleepImpl: async () => {},
      // Deliberately omit fetchImpl to test the production default.
    });
    const installed = await install({ service });
    assert.equal(installed.response.status, 201);
    const response = await service.handle(request('/v1/chat/completions', installed.device_token));
    assert.equal(response.status, 200);
    assert.equal(calls, 1);
    assert.equal(JSON.parse((await response.json()).choices[0].message.content).reply, 'Take a gentle rest.');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
async function install(h, ip = 'a'.repeat(64)) {
  const response = await h.service.handle(new Request('https://proxy.example/install', { method: 'POST' }), { enrollmentIpHash: ip });
  const body = await response.json(); return { response, ...body };
}

test('default configuration fails closed and public health contains only public state and limits', async () => {
  for (const env of [{}, envFixture({ FREE_ALLOCATION_CONFIRMED: 'false' }), envFixture({ INSTALL_IP_HASH_SECRET: '' }), envFixture({ GNANI_API_KEY: '' })]) {
    const h = harness({ env });
    const health = await (await h.service.handle(new Request('https://proxy.example/health'))).json();
    assert.deepEqual(Object.keys(health).sort(), ['blocked', 'configured', 'limits']);
    assert.equal(health.configured, false);
    assert.equal((await install(h)).response.status, 503);
    assert.equal(h.calls.length, 0);
  }
});

test('install issues 256-bit opaque token, persists hashes only, and strictly caps an IP', async () => {
  const h = harness(), first = await install(h), second = await install(h), third = await install(h);
  assert.equal(first.response.status, 201); assert.equal(second.response.status, 201); assert.equal(third.response.status, 429);
  assert.equal(Buffer.from(first.device_token, 'base64url').byteLength, 32);
  assert.notEqual(first.device_token, second.device_token);
  const state = h.storage.snapshot();
  assert.ok(state.devices[await sha256(first.device_token)]);
  assert.equal(JSON.stringify(state).includes(first.device_token), false);
  assert.equal(JSON.stringify(state).includes(h.env.GNANI_API_KEY), false);
  assert.equal(h.calls.length, 0);
});

test('concurrent anonymous enrollment obeys strict global and per-IP limits', async () => {
  const h = harness();
  const sameIp = await Promise.all(Array.from({ length: 20 }, () => install(h)));
  assert.equal(sameIp.filter(result => result.response.status === 201).length, 2);
  const variedIp = await Promise.all(Array.from({ length: 30 }, (_, index) => install(h, (index + 1).toString(16).padStart(64, '0'))));
  assert.equal(variedIp.filter(result => result.response.status === 201).length, 8);
  assert.equal(h.storage.snapshot().enrollments, 10);
  assert.equal(Object.keys(h.storage.snapshot().devices).length, 10);
});

test('daily IP hash is keyed, changes with date, and Worker removes raw and caller-supplied internal IP headers', async () => {
  const secret = envFixture().INSTALL_IP_HASH_SECRET, rawIp = '192.0.2.47';
  assert.notEqual(await hashEnrollmentIp(rawIp, secret, '2026-12-02'), await hashEnrollmentIp(rawIp, secret, '2026-12-03'));
  assert.notEqual(await hashEnrollmentIp(rawIp, secret, '2026-12-02'), await sha256(rawIp));
  let forwarded;
  const response = await worker.fetch(new Request('https://proxy.example/install', { method: 'POST', headers: {
    'CF-Connecting-IP': rawIp, 'X-Gritfit-Internal-IP-Hash': 'attacker-value', 'Unrelated-Header': 'drop-me',
  } }), { ...envFixture(), COACH_BUDGET: { idFromName: name => { assert.equal(name, 'gnani-primary'); return name; },
    get: () => ({ fetch: async req => { forwarded = req; return new Response('{}'); } }) } });
  assert.equal(response.status, 200);
  assert.equal(forwarded.headers.has('CF-Connecting-IP'), false);
  assert.equal(forwarded.headers.has('Unrelated-Header'), false);
  assert.match(forwarded.headers.get('X-Gritfit-Internal-IP-Hash'), /^[a-f0-9]{64}$/);
  assert.equal(JSON.stringify([...forwarded.headers]).includes(rawIp), false);
});

test('missing trusted IP and invalid methods/routes fail without forwarding', async () => {
  const h = harness();
  assert.equal((await h.service.handle(new Request('https://proxy.example/install', { method: 'POST' }))).status, 503);
  assert.equal((await h.service.handle(new Request('https://proxy.example/admin'))).status, 404);
  assert.equal((await h.service.handle(new Request('https://proxy.example/stt/v3?url=https://evil.example'))).status, 404);
  assert.equal((await h.service.handle(new Request('https://proxy.example/v1/chat/completions'))).status, 405);
  assert.equal((await worker.fetch(new Request('https://proxy.example/install', { method: 'POST' }), envFixture())).status, 503);
  assert.equal(h.calls.length, 0);
});

test('unknown, expired and malformed tokens cannot forward; expired records are pruned', async () => {
  const h = harness(), installed = await install(h);
  for (const token of ['', 'short', 'b'.repeat(43)]) assert.equal((await h.service.handle(request('/v1/chat/completions', token))).status, 401);
  h.clock.ms += LIMITS.enrollment.tokenLifetimeSeconds * 1000;
  assert.equal((await h.service.handle(request('/v1/chat/completions', installed.device_token))).status, 401);
  await h.service.handle(new Request('https://proxy.example/health'));
  assert.equal(Object.keys(h.storage.snapshot().devices).length, 0);
  assert.equal(h.calls.length, 0);
});

test('native chat contract is forwarded only to fixed origin with server key and safe fields', async () => {
  const h = harness(), { device_token } = await install(h);
  const response = await h.service.handle(request('/v1/chat/completions', device_token));
  assert.equal(response.status, 200); assert.equal(h.calls.length, 1);
  const call = h.calls[0], upstream = JSON.parse(new TextDecoder().decode(call.options.body));
  assert.equal(call.url, 'https://api.vachana.ai/v1/chat/completions');
  assert.equal(call.options.headers['X-API-Key-ID'], h.env.GNANI_API_KEY);
  assert.equal(JSON.stringify(call.options.headers).includes(device_token), false);
  assert.equal(call.options.redirect, 'manual'); assert.equal(upstream.stream, false); assert.equal(upstream.reasoning_effort, 'none');
  const result = await response.text();
  assert.equal(result.includes('reasoning'), false); assert.equal(result.includes('private_provider_field'), false);
  assert.equal(h.storage.snapshot().usage.requests, 1);
  assert.equal(JSON.stringify(h.storage.snapshot()).includes('Synthetic recovery'), false);
});

test('mobile provider keys, unknown cost fields and cost expansion are refused before reservations', async () => {
  const h = harness(), { device_token } = await install(h);
  for (const field of ['tools', 'tool_choice', 'web_search', 'extra_body', 'n']) {
    assert.equal((await h.service.handle(request('/v1/chat/completions', device_token, chatBody({ [field]: true })))).status, 400);
  }
  for (const body of [chatBody({ stream: true }), chatBody({ reasoning_effort: 'high' }), chatBody({ max_tokens: 385 }),
    chatBody({ model: 'different-model' }), chatBody({ messages: [{ role: 'user', content: 'a'.repeat(14001) }] }),
    chatBody({ messages: [{ role: 'user', content: 'hello', tool_calls: [] }] })]) {
    assert.equal((await h.service.handle(request('/v1/chat/completions', device_token, body))).status, 400);
  }
  for (const name of ['X-API-Key-ID', 'X-API-Key', 'Authorization']) {
    const req = request('/v1/chat/completions', device_token); req.headers.set(name, 'mobile-value');
    assert.equal((await h.service.handle(req)).status, 400);
  }
  assert.equal(h.storage.snapshot().usage.requests, 0); assert.equal(h.calls.length, 0);
});

test('declared and streamed oversized bodies fail closed before upstream calls', async () => {
  const h = harness(), { device_token } = await install(h);
  const req = request('/v1/chat/completions', device_token); req.headers.set('Content-Length', '100001');
  assert.equal((await h.service.handle(req)).status, 413);
  const stream = new ReadableStream({ start(controller) { controller.enqueue(new Uint8Array(100001)); controller.close(); } });
  const chunked = new Request('https://proxy.example/v1/chat/completions', { method: 'POST', duplex: 'half',
    headers: { 'Content-Type': 'application/json', 'X-Gritfit-Device-Token': device_token }, body: stream });
  assert.equal((await h.service.handle(chunked)).status, 413);
  assert.equal(h.calls.length, 0); assert.equal(h.storage.snapshot().usage.requests, 0);
});

test('racing requests across service instances reserve globally before provider fetch and never exceed 60', async () => {
  const h = harness(), tokens = [];
  for (let i = 0; i < 10; i++) tokens.push((await install(h, i.toString(16).padStart(64, '0'))).device_token);
  const second = new ProxyService({ env: h.env, storage: h.storage, now: () => h.clock.ms,
    sleepImpl: async ms => { h.clock.ms += ms; },
    fetchImpl: async (url, options) => { h.calls.push({ url }); assert.ok(h.storage.snapshot().usage.requests <= 60); return goodChat(); } });
  const results = [];
  for (let start = 0; start < 100; start += 4) results.push(...await Promise.all(Array.from({ length: 4 }, (_, offset) => {
    const index = start + offset;
    return (index % 2 ? h.service : second).handle(request('/v1/chat/completions', tokens[index % 10]));
  })));
  assert.equal(results.filter(response => response.status === 200).length, 60);
  assert.equal(results.filter(response => response.status === 429).length, 40);
  assert.equal(h.calls.length, 60); assert.equal(h.storage.snapshot().usage.requests, 60);
  assert.ok(Object.values(h.storage.snapshot().devices).every(device => device.usage.requests <= 10));
});

test('default output token budget stops at 20 requests and rollover preserves hard caps', async () => {
  const h = harness(), tokens = [];
  for (let i = 0; i < 5; i++) tokens.push((await install(h, i.toString(16).padStart(64, '0'))).device_token);
  const results = [];
  for (let start = 0; start < 25; start += 4) results.push(...await Promise.all(Array.from({ length: Math.min(4, 25 - start) }, (_, offset) =>
    h.service.handle(request('/v1/chat/completions', tokens[(start + offset) % 5], chatBody({ max_tokens: 384 }))))));
  assert.equal(results.filter(response => response.status === 200).length, 20);
  assert.equal(h.storage.snapshot().usage.outputTokens, 7680);
  h.clock.ms += 86400000;
  assert.equal((await h.service.handle(request('/v1/chat/completions', tokens[0]))).status, 200);
  assert.equal(h.storage.snapshot().usage.requests, 1);
  h.clock.ms -= 86400000; // Clock rollback must not grant another daily allowance.
  assert.equal((await h.service.handle(request('/v1/chat/completions', tokens[0]))).status, 200);
  assert.equal(h.storage.snapshot().usage.requests, 2);
});

test('all four supported TTS voices use bounded 24 kHz PCM WAV and reserve text', async () => {
  const wav = pcmWav(new Uint8Array(4800), 24000), calls = [];
  const h = harness({ fetchImpl: async (url, options) => { calls.push({ url, body: JSON.parse(new TextDecoder().decode(options.body)) }); return new Response(wav); } });
  const tokens = [(await install(h)).device_token, (await install(h)).device_token];
  for (const [index, voice] of ['Shlok', 'Poorvi', 'Trupti', 'Pranav'].entries()) {
    const response = await h.service.handle(request('/api/v1/tts/inference', tokens[index % 2], { model: 'timbre-v2.5', voice, language: 'en-IN', text: 'Synthetic speech.' }));
    assert.equal(response.status, 200); assert.equal((await response.arrayBuffer()).byteLength, wav.length);
  }
  assert.equal(calls.length, 4); assert.ok(calls.every(call => call.url === 'https://api.vachana.ai/api/v1/tts/inference' && call.body.audio_config.sample_rate === 24000));
  assert.equal(h.storage.snapshot().usage.speechChars, 4 * 'Synthetic speech.'.length);
  for (const body of [{ voice: 'arbitrary' }, { text: 'a'.repeat(1801) }, { language: 'different' }, { audio_config: { sample_rate: 48000, container: 'wav' } }]) {
    assert.equal((await h.service.handle(request('/api/v1/tts/inference', tokens[0], { model: 'timbre-v2.5', voice: 'Shlok', language: 'en-IN', text: 'Hi', ...body }))).status, 400);
  }
  assert.equal(calls.length, 4);
});

function sttRequest(token, wav, extra = false) {
  const form = new FormData(); form.set('model', 'prisma-v3.0'); form.set('language_code', 'en-IN');
  form.set('audio_file', new Blob([wav], { type: 'audio/wav' }), 'synthetic.wav');
  if (extra) form.set('unknown', 'drop');
  return new Request('https://proxy.example/stt/v3', { method: 'POST', headers: { 'X-Gritfit-Device-Token': token }, body: form });
}
test('STT validates actual WAV framing, format and duration then relays only canonical audio', async () => {
  let outgoing;
  const h = harness({ fetchImpl: async (url, options) => {
    outgoing = await new Response(options.body, { headers: { 'Content-Type': options.headers['Content-Type'] } }).formData();
    assert.equal(url, 'https://api.vachana.ai/stt/v3');
    return new Response(JSON.stringify({ success: true, transcript: 'Synthetic recovery question.', ignored: 'hidden' }));
  } });
  const { device_token } = await install(h), wav = pcmWav(new Uint8Array(32000 * 8));
  const response = await h.service.handle(sttRequest(device_token, wav));
  assert.equal(response.status, 200); assert.deepEqual(await response.json(), { success: true, transcript: 'Synthetic recovery question.' });
  assert.equal(outgoing.get('audio_file').size, wav.length); assert.equal(h.storage.snapshot().usage.sttSeconds, 8);
  for (const invalid of [pcmWav(new Uint8Array(32000 * 26)), pcmWav(new Uint8Array(32000), 24000),
    pcmWav(new Uint8Array(32000), 16000, 2), new Uint8Array(45), wav.subarray(0, wav.length - 1)]) {
    assert.ok([400, 413].includes((await h.service.handle(sttRequest(device_token, invalid))).status));
  }
  assert.equal((await h.service.handle(sttRequest(device_token, wav, true))).status, 400);
  assert.equal(h.storage.snapshot().usage.requests, 1);
});

for (const status of [401, 402, 403, 429]) test(`provider ${status} globally blocks forwarding and preserves reservation without exposing error body`, async () => {
  let count = 0;
  const env = envFixture(), storage = new MemoryStorage();
  const h = harness({ env, storage, fetchImpl: async () => { count++; return new Response(`provider secret ${env.GNANI_API_KEY}`, { status }); } });
  const { device_token } = await install(h);
  const first = await h.service.handle(request('/v1/chat/completions', device_token));
  assert.equal(first.status, 502); assert.equal((await first.text()).includes(env.GNANI_API_KEY), false);
  assert.equal((await h.service.handle(request('/v1/chat/completions', device_token))).status, 503);
  assert.equal((await install(h)).response.status, 503); assert.equal(count, 1);
  assert.equal(storage.snapshot().usage.requests, 1);
  const health = await (await h.service.handle(new Request('https://proxy.example/health'))).json();
  assert.equal(health.configured, false); assert.ok(health.blocked);
  const changed = new ProxyService({ env: envFixture({ CONFIG_REVISION: 'owner-reconnected' }), storage, now: () => h.clock.ms,
    sleepImpl: async ms => { h.clock.ms += ms; }, fetchImpl: async () => goodChat() });
  assert.equal((await changed.handle(request('/v1/chat/completions', device_token))).status, 200);
  assert.equal(storage.snapshot().usage.requests, 2);
});

test('timeouts, redirects, transport failures and oversized upstream replies never retry or leak secrets', async () => {
  for (const behavior of ['timeout', 'redirect', 'throw', 'oversize', 'invalid_audio']) {
    let count = 0;
    const env = envFixture(), h = harness({ env, timeoutMs: 5, fetchImpl: async (_url, options) => {
      count++;
      if (behavior === 'timeout') return new Promise((_, reject) => options.signal.addEventListener('abort', () => reject(new Error(env.GNANI_API_KEY)), { once: true }));
      if (behavior === 'redirect') return new Response(env.GNANI_API_KEY, { status: 302, headers: { Location: 'https://evil.example/' } });
      if (behavior === 'throw') throw new Error(env.GNANI_API_KEY);
      if (behavior === 'oversize') return new Response('a'.repeat(65537));
      return new Response('invalid audio');
    } });
    const { device_token } = await install(h);
    const req = behavior === 'invalid_audio' ? request('/api/v1/tts/inference', device_token, { model: 'timbre-v2.5', voice: 'Shlok', language: 'en-IN', text: 'Synthetic.' }) : request('/v1/chat/completions', device_token);
    const response = await h.service.handle(req);
    assert.equal(response.status, 502); assert.equal((await response.text()).includes(env.GNANI_API_KEY), false);
    assert.equal(count, 1); assert.equal(h.storage.snapshot().usage.requests, 1);
  }
});

test('success JSON never returns upstream reasoning, account details or server secrets', async () => {
  const env = envFixture(), h = harness({ env, fetchImpl: async () => new Response(JSON.stringify({
    choices: [{ message: { content: JSON.stringify({ reply: `Never expose ${env.GNANI_API_KEY}`, proposal: null }), reasoning_content: env.INSTALL_IP_HASH_SECRET } }],
    balance: 1234, api_key: env.GNANI_API_KEY,
  })) });
  const { device_token } = await install(h), response = await h.service.handle(request('/v1/chat/completions', device_token));
  const body = await response.text();
  assert.equal(response.status, 200); assert.equal(body.includes(env.GNANI_API_KEY), false);
  assert.equal(body.includes(env.INSTALL_IP_HASH_SECRET), false); assert.equal(body.includes('balance'), false);
});

test('dispatch is durably spaced by 1.1 seconds and pending work is bounded before reservation', async () => {
  const starts = [], releases = [];
  const h = harness({ fetchImpl: async () => {
    starts.push(h.clock.ms);
    await new Promise(resolve => releases.push(resolve));
    return goodChat();
  } });
  const { device_token } = await install(h);
  const pending = Array.from({ length: 12 }, () => h.service.handle(request('/v1/chat/completions', device_token)));
  for (let attempt = 0; attempt < 100 && releases.length < 4; attempt++) await new Promise(resolve => setImmediate(resolve));
  assert.equal(releases.length, 4);
  assert.equal(Object.keys(h.storage.snapshot().pending).length, 4);
  assert.equal(h.storage.snapshot().usage.requests, 4);
  for (let index = 1; index < starts.length; index++) assert.ok(starts[index] - starts[index - 1] >= 1100);
  releases.forEach(resolve => resolve());
  const results = await Promise.all(pending);
  assert.equal(results.filter(response => response.status === 200).length, 4);
  assert.equal(results.filter(response => response.status === 429).length, 8);
  assert.equal(Object.keys(h.storage.snapshot().pending).length, 0);
});

test('a newly observed upstream block stops already reserved queued work without refund', async () => {
  let releaseSleep, sleeping = false, calls = 0;
  const h = harness({ sleepImpl: async ms => {
    if (ms > 0) { sleeping = true; await new Promise(resolve => { releaseSleep = resolve; }); h.clock.ms += ms; }
  }, fetchImpl: async () => { calls++; return new Response('private provider error', { status: 429 }); } });
  const { device_token } = await install(h);
  // Seed one spacing interval so both calls reserve before a provider result arrives.
  await h.service.mutate(state => { state.nextDispatchAt = h.clock.ms + 1100; });
  const queued = h.service.handle(request('/v1/chat/completions', device_token));
  for (let attempt = 0; attempt < 100 && !sleeping; attempt++) await new Promise(resolve => setImmediate(resolve));
  await h.service.mutate(state => { state.blocked = 'quota'; });
  releaseSleep();
  assert.equal((await queued).status, 503);
  assert.equal(calls, 0); assert.equal(h.storage.snapshot().usage.requests, 1);
  assert.equal(Object.keys(h.storage.snapshot().pending).length, 0);
});

test('global input, TTS character and STT second budgets independently stop forwarding', async () => {
  for (const kind of ['inputChars', 'speechChars', 'sttSeconds']) {
    let count = 0;
    const h = harness({ fetchImpl: async () => {
      count++;
      return kind === 'speechChars' ? new Response(pcmWav(new Uint8Array(4800), 24000)) :
        kind === 'sttSeconds' ? new Response(JSON.stringify({ success: true, transcript: 'Synthetic.' })) : goodChat();
    } });
    const tokens = [];
    for (let index = 0; index < 10; index++) tokens.push((await install(h, index.toString(16).padStart(64, '0'))).device_token);
    const successLimit = kind === 'inputChars' ? 7 : kind === 'speechChars' ? 11 : 24;
    for (let index = 0; index <= successLimit; index++) {
      const token = tokens[index % 10];
      const req = kind === 'inputChars' ? request('/v1/chat/completions', token, chatBody({ messages: [{ role: 'user', content: 'a'.repeat(13900) }] })) :
        kind === 'speechChars' ? request('/api/v1/tts/inference', token, { model: 'timbre-v2.5', voice: 'Shlok', language: 'en-IN', text: 'a'.repeat(1800) }) :
        sttRequest(token, pcmWav(new Uint8Array(32000 * 25)));
      assert.equal((await h.service.handle(req)).status, index < successLimit ? 200 : 429);
    }
    assert.equal(count, successLimit);
    assert.ok(h.storage.snapshot().usage[kind] <= LIMITS.global[kind]);
  }
});

test('stalled body reads time out and storage failures cannot forward a provider call', async () => {
  let cancelled = false;
  await assert.rejects(readBounded(new ReadableStream({ cancel() { cancelled = true; } }), 20, null, 5),
    error => error.status === 408 && error.code === 'body_timeout');
  assert.equal(cancelled, true);
  let calls = 0;
  const service = new ProxyService({ env: envFixture(), storage: { transaction: async () => { throw new Error('storage unavailable'); } },
    fetchImpl: async () => { calls++; return goodChat(); } });
  assert.equal((await service.handle(request('/v1/chat/completions', 'a'.repeat(43)))).status, 502);
  assert.equal(calls, 0);
});

test('queued work crossing UTC midnight cannot forward against a reset daily allowance', async () => {
  const h = harness(), { device_token } = await install(h);
  h.clock.ms = Date.parse('2026-12-02T23:59:59.500Z');
  await h.service.mutate(state => { state.nextDispatchAt = h.clock.ms + 1100; });
  const response = await h.service.handle(request('/v1/chat/completions', device_token));
  assert.equal(response.status, 429);
  assert.deepEqual(await response.json(), { error: 'daily_limit' });
  assert.equal(h.calls.length, 0);
  assert.equal(Object.keys(h.storage.snapshot().pending).length, 0);
  // The client may explicitly submit a new request in the new UTC day. No upstream retry.
  assert.equal((await h.service.handle(request('/v1/chat/completions', device_token))).status, 200);
  assert.equal(h.calls.length, 1);
  assert.equal(h.storage.snapshot().usage.requests, 1);
});

test('malformed JSON, UTF-8 and multipart inputs are client errors without provider reservation', async () => {
  const h = harness(), { device_token } = await install(h);
  const inputs = [
    new Request('https://proxy.example/v1/chat/completions', { method: 'POST', headers: {
      'Content-Type': 'application/json', 'X-Gritfit-Device-Token': device_token }, body: '{"model":' }),
    new Request('https://proxy.example/v1/chat/completions', { method: 'POST', headers: {
      'Content-Type': 'application/json', 'X-Gritfit-Device-Token': device_token }, body: new Uint8Array([255]) }),
    new Request('https://proxy.example/stt/v3', { method: 'POST', headers: {
      'Content-Type': 'multipart/form-data; boundary=synthetic', 'X-Gritfit-Device-Token': device_token }, body: '--synthetic' }),
  ];
  for (const input of inputs) {
    const response = await h.service.handle(input);
    assert.equal(response.status, 400);
    assert.deepEqual(await response.json(), { error: 'invalid_request' });
  }
  assert.equal(h.calls.length, 0);
  assert.equal(h.storage.snapshot().usage.requests, 0);
});

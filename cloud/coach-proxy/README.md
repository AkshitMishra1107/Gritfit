# Gritfit managed coach proxy

This directory contains a dependency-free ESM Cloudflare Worker and a SQLite-backed Durable Object. The owner's instance is deployed at `https://gritfit-coach-proxy.akshitmishra117.workers.dev`. Private dashboard setup is complete: both encrypted secrets are installed and the free allocation was reviewed before activation. Its health endpoint reports `configured:true` and no block. A bounded Android 9 managed test passed real contextual chat, native speech playback and synthetic speech transcription. The Node test suite uses mocked upstream responses. See `docs/planning/iteration-014-managed-release.md` for the distinct test, package and remaining handset-acceptance receipts; health alone is not provider verification.

The Gnani credential belongs in the Worker's encrypted secret binding `GNANI_API_KEY`. It never belongs in the APK, JavaScript bundle, client configuration, token response, command argument, repository, or a credential-transfer file. `FREE_ALLOCATION_CONFIRMED` defaults to `false`; missing secrets or unconfirmed allocation stop all enrollment and forwarding.

## Native client contract

The APK embeds only the public HTTPS proxy origin. It must retain explicit cloud context/audio privacy consent before enrollment or requests. A fresh install must not silently upload plan context or microphone audio. The local engine remains the only authority for plan changes and confirmation.

| Request | Result |
| --- | --- |
| `GET /health` | `200` JSON with exactly `configured`, `blocked`, `limits` |
| `POST /install` with no body or `{}` | `201` JSON `{ "device_token": "<43-character base64url opaque token>", "expires_at": "<ISO UTC timestamp>" }` |
| `POST /v1/chat/completions` | Native-compatible chat JSON |
| `POST /api/v1/tts/inference` | PCM16 WAV, 24 kHz, mono or stereo |
| `POST /stt/v3` | JSON `{ "success": true, "transcript": "..." }` |

All provider requests require `X-Gritfit-Device-Token`. Keep this token in native encrypted settings; it is a bearer credential. It is 256 random bits, expires after seven days, and is stored server-side only as a SHA-256 hash. The server stores expiry and anonymous usage metadata with that hash. An expired token receives `401`; a client may request a replacement through `/install`, subject to the same strict enrollment limits. Do not loop or automatically retry enrollment on refusal.

The proxy rejects mobile `X-API-Key-ID`, `X-API-Key`, and `Authorization` headers. It never uses a mobile provider key. There is no HTTP administrative endpoint, generic relay, account endpoint, SMS endpoint, payment endpoint, or plan action endpoint.

Chat accepts only `model`, `messages`, `temperature`, `max_tokens`, `reasoning_effort`, `stream`, `response_format`. Use `evon-v3.5`, at most ten plain role/content messages, at most 14,000 serialized message characters, at most 384 output tokens, `reasoning_effort: "none"`, `stream: false`, and `response_format: { "type": "json_object" }`. Temperature is 0–1. Unknown fields, tools, search and cost-expanding options are refused. The successful response contains only `choices[0].message.role` and `content`; `content` is a JSON string containing `reply` and `proposal`. Provider reasoning and other provider fields are discarded. The native engine must still validate proposals and require confirmation.

TTS accepts only `model: "timbre-v2.5"`, `voice` (`Shlok`, `Poorvi`, `Trupti`, `Pranav`), `language: "en-IN"`, `text` (1–1,800 characters), and optional `audio_config: { "sample_rate": 24000, "container": "wav" }`. The proxy sets that audio configuration even if omitted. Native clients should normalize spoken numbers before submitting so their local reservation matches the actual submitted length. Successful WAV responses are validated as PCM16, 24 kHz and at most 120 seconds.

STT accepts multipart fields exactly `model: "prisma-v3.0"`, `language_code: "en-IN"`, and `audio_file` (`audio/wav`). It parses actual RIFF/WAVE chunks and verifies PCM16, mono, 16 kHz, at least 0.1 seconds and at most 25 seconds. It forwards a rebuilt canonical WAV, excluding extra chunks and the client's filename. Incoming multipart is bounded to 810,000 bytes; WAV is bounded to 800,044 bytes. Transcript output is capped at 1,000 characters.

Errors are always JSON `{ "error": "<fixed enum>" }`, without upstream bodies or exception text:

| Status | Typical error | Client behavior |
| --- | --- | --- |
| `400` | `invalid_request`, `invalid_wav`, `mobile_provider_key_forbidden` | Fix request; do not retry automatically |
| `401` | `unauthorized` | Forget expired/unknown device token; optional single new enrollment |
| `404` / `405` | `not_found`, `method_not_allowed` | Fix endpoint/method |
| `408` | `body_timeout` | Incoming upload exceeded ten seconds; no provider request made |
| `413` | `body_too_large` | Reduce input; no provider request made |
| `429` | `enrollment_limit`, `daily_limit`, `proxy_busy` | Local limit; offer offline fallback, no automatic retry |
| `502` | `upstream_refused`, `upstream_failed`, `upstream_timeout`, `invalid_upstream_reply`, `request_failed` | Failure may have consumed provider credits; no automatic retry |
| `503` | `not_configured`, `provider_blocked`, `enrollment_unavailable`, `service_unavailable` | Offer offline fallback; owner or service action required |

`/health.blocked` is `""`, `"not_configured"`, `"authentication"`, `"payment_or_credits"`, or `"quota"`. `configured` is false while blocked. Health exposes limits, not usage counters, a provider balance, key presence, IP hashes, or device tokens.

## Strict allowance and pacing

Every installation and provider request for the single credential slot routes through the **same** Durable Object named `gnani-primary`. Durable Object storage transactions atomically reserve usage before any provider call. Do not change that name or use different objects by phone, location, deployment, or key version: that would divide the authoritative global allowance. Owner key/configuration changes clear a provider block but preserve reservations and the object identity.

| UTC daily budget | Across the entire service | Per device token |
| --- | ---: | ---: |
| Provider requests | 60 | 10 |
| Chat input characters | 100,000 | 20,000 |
| Reserved output tokens | 8,000 | 2,000 |
| TTS characters | 20,000 | 4,000 |
| STT seconds, rounded up | 600 | 120 |

The output-token budget permits only twenty full 384-token replies globally per day, even though the request cap is sixty. A complete spoken turn uses three provider requests. Failed, timed-out, cancelled and queued-but-blocked reservations are retained conservatively. UTC midnight resets daily allowances; a backward server clock does not reset them.

A request still queued when UTC midnight passes receives `429 daily_limit` without being forwarded or retried. Its original reservation remains consumed in the previous day. An explicit later client request must reserve the new day's allowance; a delayed call cannot slip through after counters reset. Transaction time is sampled inside the storage transaction, including after it has waited for prior work.

Dispatch slots are allocated with reservations in the same transaction. At most four requests may be waiting or in flight. Dispatch starts are re-checked against durable state for at least 1.1 seconds between starts, including if timers wake late together. Excess work receives `429 proxy_busy` before reservation. Queued work stops when a provider block is observed. Already dispatched requests cannot be undone. Pending records expire after their reserved slot plus the 35-second upstream deadline and five-second cleanup margin, bounding crash remnants. Incoming body reads have a ten-second deadline; the upstream call and response have a 35-second deadline. No redirect or automatic upstream retry is allowed. Responses are bounded to 65,536 bytes for chat, 32,768 for STT, and 8,000,000 for TTS, and are validated before returning.

An upstream `401`, `402`, `403` or `429` records a durable global block. The owner must inspect the Gnani account, confirm free credits/billing settings, and explicitly change `CONFIG_REVISION` or rotate configuration/key to unblock it. A new UTC day alone does not unblock it. There is no public unblock API. If the owner changes the upstream credential, its existing local reservations remain.

## Anonymous enrollment and denial-of-service limits

Enrollment is strictly limited to **two tokens per network IP per UTC day**, **ten tokens globally per UTC day**, and **256 retained tokens**. Expired records are pruned on the next storage transaction. The Worker derives a daily keyed HMAC from Cloudflare's trusted `CF-Connecting-IP` using the separate server secret `INSTALL_IP_HASH_SECRET`. The raw IP and any caller-supplied internal IP hash are stripped before reaching the Durable Object. Only the keyed daily hash and enrollment count persist. No token, API key, IP, body, conversation, transcript, audio, filename or provider error body is logged or stored by this application. Provider content is processed transiently in bounded memory. Cloudflare and Gnani still process network traffic and their own account policies/logging need owner review; this code does not control platform telemetry.

This is not verified human identity, device attestation, or strong abuse prevention. NAT can make unrelated people share the same two-enrollment allowance. Reinstallation and different networks can create new identities. An attacker can exhaust the ten daily enrollments or the global provider allowance and deny legitimate users service. Token theft permits use until expiry within that token's caps. Global budgets limit provider exposure even when device identities are replaced; they do not guarantee availability or prove the provider's remaining free balance. A paid plan, billing upgrade, card, top-up, or alternate paid provider must never be enabled as an automatic fallback.

## Owner setup and future redeployments

1. Sign into/create the owner's Cloudflare account and keep **Workers Free** selected. Cloudflare advertises Workers access without a credit card. Use a free `workers.dev` hostname; no purchased domain is needed. Do not add paid storage, a paid Worker plan, billing, or automatic upgrades.
2. Review and deploy this directory's Worker and SQLite Durable Object migration in that account. The bindings and migration are in `wrangler.jsonc`. The generated Worker URL must be stable and publicly reachable over HTTPS before compiling it into the native managed-coach build.
3. In the Worker dashboard, open **Settings → Variables and Secrets → Add → Secret**. Enter the owner's Gnani key directly as `GNANI_API_KEY`. Enter a separate cryptographically random secret of at least 32 characters as `INSTALL_IP_HASH_SECRET`, directly into the second Secret field. Never transfer either through a file, APK, chat, command argument, or source edit.
4. Check the actual Gnani account's free allocation, expiry, available credits, billing disabled and automatic top-up disabled. Only then set the plain Worker variable `FREE_ALLOCATION_CONFIRMED` to the exact string `true`. This local declaration does not establish an authoritative provider balance. Free Gnani credits are finite and may expire.
5. Keep the strict caps; configure native cloud context/STT privacy consent and encrypted device-token storage. Do not enroll or upload content before consent. Verify `/health`, anonymous enrollment, concurrency caps and all three provider calls in a bounded owner-authorized live check before describing this deployment as working.
6. A later code deployment may reapply the committed `FREE_ALLOCATION_CONFIRMED: "false"`; deliberately reconfirm the account before re-enabling. If a provider block needs clearing, change `CONFIG_REVISION` explicitly only after that review. Deleting/migrating the budget object to clear counters is not a reconnect procedure.

Cloudflare free-tier limits can stop the service independently of these application caps. Do not upgrade to recover automatically. The default configuration is intentionally unusable until the owner completes setup; this directory has no hosting login or credential.

Current official references: [Workers no-card access](https://www.cloudflare.com/products/workers/), [Workers free limits](https://developers.cloudflare.com/workers/platform/limits/), [SQLite Durable Objects free limits](https://developers.cloudflare.com/durable-objects/platform/pricing/), [strict global limits through Durable Objects](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/), [dashboard secret entry](https://developers.cloudflare.com/workers/configuration/secrets/). Cloudflare's ordinary rate limiter is approximate and location-local, so it is not used as the authoritative financial budget.

## Local verification

Node 22 or later is sufficient; no dependencies, account login, deployment or provider key are required:

```powershell
Set-Location cloud/coach-proxy
node --test
```

`ProxyService` accepts injected `storage`, `fetchImpl`, `now`, `sleepImpl`, `tokenGenerator`, and `timeoutMs`. The storage adapter must implement real rollback-capable `transaction(callback)` with transactional `get` and `put`; production uses DurableObjectStorage. A test fetch adapter must honor the supplied AbortSignal, like platform `fetch`. The tests cover races, global/per-device caps, enrollment, token hashing/expiry, schema bounds, WAV validation, secret redaction, provider blocking, timeouts and redirects. A passing Node suite is not a Cloudflare deployment verification or a real provider integration result.

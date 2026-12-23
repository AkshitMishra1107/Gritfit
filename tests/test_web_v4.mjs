import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync } from "node:fs";
const source = readFileSync(
  new URL("../web/app-v4.js", import.meta.url),
  "utf8",
);
async function boot(verdict = "context_match") {
  const events = {},
    calls = [],
    storage = new Map(),
    elements = {
      app: { innerHTML: "" },
      toast: { textContent: "", className: "" },
      main: { animate() {} },
    },
    root = { dataset: {}, classList: { add() {} } };
  const now = new Date(),
    state = {
      name: "Test",
      preferences: {
        coach_character: "bumi",
        appearance: "system",
        voice_gender: "female",
        voice_style: "warm",
      },
      commitment: {
        id: "c",
        schema_version: 4,
        status: "active",
        goal: "Move daily",
        reason: "More energy for everyday life.",
        activity: "custom",
        photo_context: "home",
        days: [0, 2, 4],
        time: "17:00",
        end_time: "18:00",
        timezone: "UTC",
        allowed_misses: 1,
        pledge: { enabled: false },
      },
      windows: [
        {
          id: "w",
          state: "open",
          opens_at: now.toISOString(),
          closes_at: new Date(+now + 3600000).toISOString(),
        },
      ],
      messages: [],
      coach: { available: false },
    };
  const envelope = () => ({
    state,
    user: { id: "u" },
    on_device: true,
    now: now.toISOString(),
  });
  const context = {
    console,
    Date,
    Intl,
    Map,
    JSON,
    Promise,
    String,
    Number,
    Array,
    Object,
    Error,
    FormData: global.FormData,
    URL,
    setTimeout: () => 1,
    clearTimeout() {},
    confirm: () => true,
    matchMedia: () => ({ matches: false }),
    location: { hash: "#today" },
    localStorage: {
      getItem: (k) => storage.get(k) || null,
      setItem: (k, v) => storage.set(k, v),
      removeItem: (k) => storage.delete(k),
    },
    sessionStorage: {
      getItem: (k) => storage.get(k) || null,
      setItem: (k, v) => storage.set(k, v),
    },
  };
  context.document = {
    documentElement: root,
    hidden: false,
    getElementById: (id) => elements[id] || null,
    querySelectorAll: (selector) => {
      calls.push(["selector", selector]);
      return [];
    },
    addEventListener: (type, fn) => (events[type] = fn),
  };
  context.window = {
    addEventListener: (type, fn) => (events[type] = fn),
    scrollTo() {},
    GritfitNative: {
      request: async (action, args = {}) => {
        calls.push([action, args]);
        if (action === "api") {
          if (args.path === "/state") return { status: 200, body: envelope() };
          if (args.path === "/session/start")
            return { status: 200, body: { ok: true } };
          return { status: 200, body: envelope() };
        }
        if (action === "camera_assess") {
          if (verdict === "context_match")
            state.windows[0].state = "in_progress";
          return { status: verdict };
        }
        return {};
      },
    },
  };
  await vm.runInNewContext(source, context);
  const click = async (dataset) =>
    events.click({
      target: {
        closest: () => ({
          dataset,
          isConnected: false,
          disabled: false,
          closest: () => null,
        }),
      },
    });
  return { context, elements, events, calls, state, click, storage };
}
test("on-device UI loads original mascots and next-session actions without a timer", async () => {
  const b = await boot();
  assert.match(b.elements.app.innerHTML, /data-character="bumi"/);
  assert.match(b.elements.app.innerHTML, /Start &amp; capture|Start & capture/);
  assert.doesNotMatch(b.elements.app.innerHTML, /timer-value|countdown/);
  assert.ok(b.calls.some(([a, x]) => a === "api" && x.path === "/state"));
});
test("camera check-in uses the selected custom activity context and never supplies native evidence", async () => {
  const b = await boot();
  await b.click({ action: "capture", window: "w", phase: "start" });
  assert.ok(
    b.calls.some(
      ([a, x]) =>
        a === "camera_assess" && x.activity === "home" && x.phase === "start",
    ),
  );
  assert.equal(b.state.windows[0].state, "in_progress");
  assert.ok(
    !b.calls.some(([a, x]) => a === "api" && x.path.startsWith("/device/")),
  );
});
test("uncertain image cannot complete a session", async () => {
  const b = await boot("uncertain");
  await b.click({ action: "capture", window: "w", phase: "start" });
  assert.equal(b.state.windows[0].state, "open");
  assert.match(b.elements.toast.textContent, /could not be assessed/);
  assert.ok(
    !b.calls.some(([a, x]) => a === "api" && x.path === "/session/complete"),
  );
});
test("changing appearance is immediate and changing a character preserves form drafts", async () => {
  const b = await boot();
  await b.events.change({ target: { id: "gf-theme", value: "dark" } });
  assert.equal(b.context.document.documentElement.dataset.gfTheme, "dark");
  const markup = b.elements.app.innerHTML;
  await b.click({ action: "character", name: "nori" });
  assert.equal(b.elements.app.innerHTML, markup);
  assert.ok(
    b.calls.some(([a, s]) => a === "selector" && s === ".gf-mascot:not(.mini)"),
  );
});
test("voice capture requests a recognizer only on explicit tap", async () => {
  const b = await boot();
  assert.ok(!b.calls.some(([a]) => a === "speech_start"));
  await b.click({ action: "talk" });
  assert.ok(b.calls.some(([a]) => a === "speech_start"));
  assert.equal(b.storage.get("gf-speech-consent"), "yes");
});

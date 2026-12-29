(async () => {
  const app = document.getElementById("app"),
    E = (x) =>
      String(x ?? "").replace(
        /[&<>"']/g,
        (c) =>
          ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;",
          })[c],
      );
  let data,
    route = routeName(location.hash.slice(1)),
    day = new Date(),
    busy = false,
    listening = false,
    speaking = false,
    transcript = "",
    prefsDraft = {
      coach_character: "bumi",
      voice_gender: "female",
      voice_style: "warm",
    },
    stats = {};
  const S = () => data?.state || {},
    C = () => S().commitment,
    P = () => ({ ...prefsDraft, ...S().preferences });
  const N = (action, v = {}) => window.GritfitNative.request(action, v);
  async function api(path, body, method = body === undefined ? "GET" : "POST") {
    const r = await N("api", {
      path,
      method,
      ...(body === undefined ? {} : { body }),
    });
    if (!Number.isInteger(r.status) || r.status >= 400)
      throw Error(r.body?.detail || "This action could not be completed.");
    return r.body;
  }
  const accept = (r) => {
    if (r?.state) data = r;
  };
  async function refresh() {
    accept(await api("/state"));
    theme();
  }
  async function change(p, b) {
    accept(await api(p, b));
    await refresh();
  }
  const zone = () =>
      C()?.timezone ||
      Intl.DateTimeFormat().resolvedOptions().timeZone ||
      "UTC",
    D = (v, o = {}) =>
      new Intl.DateTimeFormat("en-GB", { timeZone: zone(), ...o }).format(
        new Date(v),
      ),
    key = (v) => D(v, { year: "numeric", month: "2-digit", day: "2-digit" }),
    time = (v) => D(v, { hour: "2-digit", minute: "2-digit" }),
    date = (v) => D(v, { day: "numeric", month: "short" }),
    W = () => S().windows || [];
  const chosen = () =>
    W().find((w) => w.id === sessionStorage.getItem("gf-session")) ||
    W().find((w) => key(w.opens_at) === key(day)) ||
    W().find((w) =>
      ["in_progress", "open", "awaiting_response"].includes(w.state),
    ) ||
    W().find((w) => w.state === "scheduled");
  const B = (t, a, x = "", secondary = false) =>
      `<button type="button" class="gf-button ${secondary ? "secondary" : ""}" data-action="${a}" ${x}>${t}</button>`,
    L = (t, p) => `<a class="gf-text-link" href="#${p}">${t}</a>`,
    H = (s, t, p = "") =>
      `<div class="gf-heading"><small>${s}</small><h1>${t}</h1>${p ? `<p>${p}</p>` : ""}</div>`,
    R = (rows) =>
      rows
        .map(
          ([a, b]) =>
            `<div class="gf-row"><span>${a}</span><strong>${E(b)}</strong></div>`,
        )
        .join("");
  function mascot(mode = "idle") {
    const n = ["bumi", "pip", "nori"].includes(P().coach_character)
      ? P().coach_character
      : "bumi";
    return `<div class="gf-mascot ${mode}" data-character="${n}" role="img" aria-label="${n} ${mode}"></div>`;
  }
  function theme() {
    document.documentElement.classList.add("gritfit-v4");
    const t = localStorage.getItem("gf-theme") || P().appearance || "system";
    if (theme.last !== t) {
      theme.last = t;
      N("appearance", { mode: t }).catch(() => {});
    }
    document.documentElement.dataset.gfTheme =
      t === "system"
        ? matchMedia("(prefers-color-scheme:dark)").matches
          ? "dark"
          : "light"
        : t;
    document.documentElement.dataset.gfMotion = P().reduced_motion
      ? "off"
      : "on";
  }
  function toast(t, error = false) {
    const el = document.getElementById("toast");
    el.textContent = t;
    el.className = error ? "show error" : "show";
    setTimeout(() => (el.className = ""), 6000);
  }
  function go(p) {
    if (route === p) render();
    else {
      route = p;
      location.hash = p;
    }
  }
  function characters() {
    return `<div class="gf-characters">${["bumi", "pip", "nori"].map((n) => `<button type="button" data-action="character" data-name="${n}" class="${P().coach_character === n ? "selected" : ""}"><span class="gf-mascot mini" data-character="${n}"></span><b>${n[0].toUpperCase() + n.slice(1)}</b></button>`).join("")}</div>`;
  }
  function voiceFields() {
    return `<div class="gf-form-pair"><label>Voice preference<select name="voice_gender"><option value="female" ${P().voice_gender === "female" ? "selected" : ""}>Female</option><option value="male" ${P().voice_gender === "male" ? "selected" : ""}>Male</option></select></label><label>Delivery<select name="voice_style"><option value="warm" ${P().voice_style === "warm" ? "selected" : ""}>Warm & softer</option><option value="energetic" ${P().voice_style === "energetic" ? "selected" : ""}>Energetic & friendly</option></select></label></div><p class="gf-help">English. Voice selection depends on installed offline voices. Android cannot guarantee a gender for every voice.</p>`;
  }
  function navIcon(id) {
    const paths = {
      today: '<path d="M3 11 12 3l9 8v10h-6v-7H9v7H3Z"/>',
      plan: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18M7 14h2m6 0h2m-10 4h2"/>',
      progress: '<path d="M4 21V12m8 9V4m8 17V8"/>',
      you: '<circle cx="12" cy="8" r="4"/><path d="M4 22c0-9 16-9 16 0"/>',
    };
    return (
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      paths[id] +
      "</svg>"
    );
  }
  function weekStats() {
    const ordinal = (value) => {
      const p = new Intl.DateTimeFormat("en-GB", {
        timeZone: zone(),
        year: "numeric",
        month: "numeric",
        day: "numeric",
      }).formatToParts(new Date(value));
      const get = (t) => Number(p.find((x) => x.type === t).value);
      return Date.UTC(get("year"), get("month") - 1, get("day"));
    };
    const n = ordinal(new Date()),
      weekday = new Date(n).getUTCDay(),
      start = n - ((weekday + 6) % 7) * 86400000;
    const rows = W().filter((w) => {
      if (w.commitment_id && w.commitment_id !== C()?.id) return false;
      const d = ordinal(w.opens_at);
      return (
        d >= start &&
        d < start + 7 * 86400000 &&
        !["rest", "cancelled"].includes(w.state)
      );
    });
    return {
      completed: rows.filter((w) => w.state === "completed").length,
      planned: rows.length,
    };
  }
  function strip() {
    return `<div class="gf-calendar-head"><span>${D(day, { month: "long", year: "numeric" })}</span><label>Calendar<input type="date" id="gf-date"></label></div><div class="gf-date-strip">${[
      -2, -1, 0, 1, 2,
    ]
      .map((n) => {
        const d = new Date(day);
        d.setDate(d.getDate() + n);
        return `<button class="day-${Math.abs(n)} ${n === 0 ? "selected" : ""}" data-action="date" data-offset="${n}"><span>${D(d, { weekday: "short" })}</span><b>${D(d, { day: "numeric" })}</b><i></i></button>`;
      })
      .join("")}</div>`;
  }
  function evidenceNotice(w) {
    if (!w?.evidence_issue) return "";
    if (new Date(w.evidence_review_until) < new Date()) return '<section class="gf-card"><h2>Unverified check-in</h2><p>The retry window has closed. This session carries no automatic pledge penalty.</p></section>';
    const phase =
      w.evidence?.start?.status === "context_match" ? "end" : "start";
    return `<section class="gf-card gf-evidence-warning"><h2>Your check-in is still unverified.</h2><p>The image assessment was uncertain. Please retry in clearer light or take protected rest if you need it. The related friend alert stays paused for review.</p>${B("Retry " + phase + " photo", "capture", `data-window="${E(w.id)}" data-phase="${phase}"`)}${L("Talk through the next step", "coach")}</section>`;
  }
  function today() {
    if (!C())
      return (
        H("Your first commitment", "Make room for<br>yourself.") +
        mascot("greet") +
        B("Set my commitment", "navigate", 'data-to="new"')
      );
    const c = C(),
      w = W().find((w) => (!w.commitment_id || w.commitment_id === c.id) && key(w.opens_at) === key(day)),
      p = c.pledge || {};
    let content;
    if (c.status !== "active")
      content =
        H("Your plan", `Your commitment is ${E(c.status)}.`) +
        B("Review my plan", "navigate", 'data-to="plan"');
    else if (w?.state === "rest")
      content =
        H("Protected rest", "Take the rest<br>you need.") +
        mascot("rest") +
        `<section class="gf-card rest"><p>No stake alert or catch-up penalty for protected sessions.</p>${L("Review rest", "rest")}</section>`;
    else if (!w)
      content =
        H("Your day", "Space to recharge.") +
        `<section class="gf-card"><p>No session planned for this date.</p>${(()=>{const next=W().find(x=>["scheduled","open"].includes(x.state)&&new Date(x.opens_at)>new Date());return next?`<h2>Next: ${E(date(next.opens_at))}, ${E(time(next.opens_at))}</h2>`:""})()}${L("My weekly plan", "plan")}</section>`;
    else if (w.state === "completed")
      content =
        H("Session recorded", "You showed up.") +
        mascot("celebrate") +
        `<section class="gf-card"><p>Activity-context check-in recorded. Photos are not kept in history.</p>${L("See my progress", "progress")}</section>`;
    else if (w.evidence_issue) content = "";
    else if (w.state === "scheduled")
      content = `<div class="gf-hero"><span class="gf-pill">Up next</span><div class="gf-time">${time(w.opens_at)}</div><h1>${E(c.goal)}</h1><p>${E(c.activity)} · ${time(w.opens_at)}–${time(w.closes_at)}</p></div><section class="gf-card"><p>Photo check-in opens at ${time(w.opens_at)}.</p>${B("Change this session","navigate",`data-to="missed" data-window="${E(w.id)}"`,true)}</section>`;
    else if (w.state === "missed" || w.state === "allowed_skip")
      content = H("Session history", w.state === "allowed_skip" ? "Skip recorded." : "Missed session.", "Let’s find a time that works for the next one.") + B("Talk to my coach","navigate",'data-to="coach"');
    else if (w.state === "awaiting_response" && w.evidence?.start?.status === "context_match" && new Date(w.evidence_review_until || w.response_deadline) > new Date())
      content = H("Session in progress", "Ready to finish?") + B("Capture end photo","capture",`data-window="${E(w.id)}" data-phase="end"`) + B("My plans changed","navigate",`data-to="missed" data-window="${E(w.id)}"`,true);
    else if (w.state === "awaiting_response")
      content =
        H("A private check-in", "How did your<br>session go?") +
        B(
          "Tell me what happened",
          "navigate",
          `data-to="missed" data-window="${E(w.id)}"`,
        );
    else
      content = `<div class="gf-hero"><span class="gf-pill">${w.state === "in_progress" ? "Your session" : "Your next commitment"}</span><div class="gf-time">${w.state === "in_progress" ? "You’re in." : time(w.opens_at)}</div><h1>${E(c.goal)}</h1><p>${E(c.activity)} · ${time(w.opens_at)}–${time(w.closes_at)}</p></div><section class="gf-card">${B(w.state === "in_progress" ? "Finish & capture end photo" : "Start & capture photo", "capture", `data-window="${E(w.id)}" data-phase="${w.state === "in_progress" ? "end" : "start"}"`)}${B("My plans changed", "navigate", `data-to="missed" data-window="${E(w.id)}"`, true)}</section>`;
    return (
      strip() +
      evidenceNotice(w?.evidence_issue?w:W().find(x=>x.evidence_issue && new Date(x.evidence_review_until)>new Date() && x.commitment_id===c.id)) +
      content +
      `<div class="gf-pair"><section class="gf-card"><small>Weekly consistency</small><strong>${weekStats().completed} / ${weekStats().planned}</strong><small>this week’s sessions</small></section><section class="gf-card"><small>My pledge</small><strong>${p.enabled ? "₹" + E(p.amount_rupees) : "Off"}</strong><small>${p.enabled ? E(p.period) + " agreement" : "Optional accountability"}</small></section></div><section class="gf-card gf-coach-card">${mascot()}<div><h2>${S().coach?.available ? "Let’s make the next one easier." : "Your coach, at your pace."}</h2><p>${S().coach?.available ? "Talk through what got in the way." : "Here when you need a little perspective."}</p>${L("Talk to my coach", "coach")}</div></section><section class="gf-reason"><small>Your own reason</small><blockquote>“${E(c.reason)}”</blockquote></section>`
    );
  }
  function signup() {
    return `<div class="gf-onboarding">${`<div class="gf-brand">gritfit<span>.</span></div>` + H("Meet Bumi", "Let’s make time<br>to move.", "Your plan stays on this phone. No signup needed.")}${mascot("greet")}<form id="gf-profile"><label>Your name<input name="name" required maxlength="80" autocomplete="given-name" placeholder="What should we call you?"></label><p class="gf-error" role="alert"></p><button class="gf-button" type="submit">Get started</button></form></div>`;
  }
  function setup() {
    return (
      H(
        "My commitment",
        "Make it yours.",
        "Choose a coach to be in your corner.",
      ) +
      `<form id="gf-commitment"><div id="gf-steps" aria-live="polite"></div><section class="gf-card"><h2>Your coach</h2>${characters()}${voiceFields()}${B("Preview voice","preview-voice","",true)}</section><section class="gf-card"><h2>What will you make time for?</h2><label>Activity<select name="activity"><option value="gym">Gym / strength</option><option value="home">Home workout</option><option value="walk">Walking</option><option value="run">Running</option><option value="custom">My own activity</option></select></label><label id="gf-photo-context" hidden>Photo context for my activity<select name="photo_context"><option value="gym">Gym / strength equipment</option><option value="home">Home exercise</option><option value="walk">Outdoor walking</option><option value="run">Outdoor running</option></select></label><label>My goal<input name="goal" required minlength="3" maxlength="120" placeholder="Show up three times a week"></label><label>Why it matters<textarea name="reason" required minlength="8" maxlength="1000" placeholder="In your own words"></textarea></label></section><section class="gf-card"><h2>A time that fits</h2><div class="gf-week-choices">${["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d, i) => `<label><input name="days" type="checkbox" value="${i}" ${[0, 2, 4].includes(i) ? "checked" : ""}><span>${d}</span></label>`).join("")}</div><div class="gf-form-pair"><label>From<input name="time" type="time" value="17:00" required></label><label>Until<input name="end_time" type="time" value="18:00" required></label></div><label>Time zone<input name="timezone" value="${E(zone())}" required></label><p class="gf-help">Use a fresh camera photo at the start and end. Both are checked on this phone and discarded.</p></section><section class="gf-card"><h2>Room to be human</h2><label>Actual misses allowed per period<select name="allowed_misses"><option value="0">None</option><option value="1" selected>1</option><option value="2">2</option><option value="3">3</option></select></label><label>Response time after a window<select name="response_minutes"><option value="60">1 hour</option><option value="120" selected>2 hours</option><option value="240">4 hours</option></select></label><label>Moves per session<select name="max_reschedules"><option value="1">1</option><option value="2">2</option></select></label><p class="gf-help">Illness or feeling low can activate protected rest without a stake penalty.</p></section><section class="gf-card"><h2>My accountability pledge</h2><label class="gf-check"><input name="pledge_enabled" type="checkbox"><span>Make an agreement with a friend</span></label><fieldset id="gf-pledge-fields" hidden disabled><div class="gf-form-pair"><label>Amount · ₹<input name="amount_rupees" type="number" min="1" max="100000" value="500"></label><label>Period<select name="period"><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select></label></div><label>Friend’s name<input name="recipient_name" maxlength="80"></label><label>Friend’s number<input name="recipient_phone" type="tel" maxlength="30" placeholder="+91…"></label></fieldset><p class="gf-help">No money transfer. SMS uses your SIM and may use its allowance. Friend acceptance and explicit SMS setup are required before an alert can activate.</p></section><p class="gf-error" role="alert"></p><button class="gf-button" type="submit">Save my commitment</button>${B("Continue","setup-next")}${B("Back","setup-prev","",true)}</form>`
    );
  }
  function setupStep(index) {
    const form = document.getElementById("gf-commitment");
    if (!form) return;
    const steps = Array.from(form.querySelectorAll("section"));
    const current = Number(form.dataset.step || 0);
    if (index > current) {
      for (const field of steps[current].querySelectorAll("input,select,textarea")) {
        if (!field.reportValidity()) return;
      }
      if (current === 2 && (!form.querySelector("[name=days]:checked") || form.elements.time.value >= form.elements.end_time.value)) {
        toast("Select a day and an end time later than your start.", true);
        return;
      }
    }
    form.dataset.step = String(index);
    steps.forEach((section, i) => section.hidden = i !== index);
    const headings = ["Make it yours.", "Choose your goal.", "Find your rhythm.", "Leave some room.", "Add a pledge?"];
    const hints = ["Choose your coach and try their voice.", "Your coach can remind you why you started.", "Pick the days and times you can usually keep.", "Choose what happens when plans change.", "You can also train without a money pledge."];
    const head = document.querySelector(".gf-heading");
    head.querySelector("h1").textContent = headings[index];
    head.querySelector("p").textContent = hints[index];
    document.getElementById("gf-steps").innerHTML = '<small>Step ' + (index+1) + ' of ' + steps.length + '</small><div>' + steps.map((_,i)=>'<i class="'+(i<=index?'filled':'')+'"></i>').join("") + '</div>';
    form.querySelector('[type=submit]').hidden = index !== steps.length - 1;
    form.querySelector('[data-action=setup-next]').hidden = index === steps.length - 1;
    form.querySelector('[data-action=setup-prev]').hidden = index === 0;
    form.querySelector('.gf-error').textContent = "";
    window.scrollTo(0,0);
  }
  function plan() {
    const c = C();
    if (!c) return today();
    const p = c.pledge || {};
    return (
      H("My plan", "A promise<br>worth keeping.") +
      `<section class="gf-card"><h2>${E(c.goal)}</h2>${R([
        ["Activity", c.activity],
        [
          "Schedule",
          (c.days || [])
            .map((i) => ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i])
            .join(" · "),
        ],
        ["Window", c.time + "–" + c.end_time],
        ["Allowed actual misses", c.allowed_misses],
        ["Moves per session", c.max_reschedules],
      ])}</section><section class="gf-card"><h2>My reason</h2><blockquote>“${E(c.reason)}”</blockquote>${B("Hear my reminder", "speak-reason", "", true)}</section><section class="gf-card"><h2>${p.enabled ? "₹" + E(p.amount_rupees) + " pledge" : "Optional pledge"}</h2>${R(
        [
          ["Period", p.period || "Not set"],
          ["Recipient", p.recipient_name || "Not set"],
          ["Consent", p.recipient_status || "Not confirmed"],
          ["Messaging", p.channel_status || "Needs setup"],
        ],
      )}${L("Review alert status", "pledge")}</section>${B("Take protected rest", "navigate", 'data-to="rest"', true)}${c.status === "closed" || c.status === "cancelled" ? B("Start a new commitment", "navigate", 'data-to="new"', true) : B(c.status === "paused" ? "Resume my plan" : "Pause my plan", c.status === "paused" ? "resume" : "pause", "", true)}${L("Finish this commitment together", "closure")}`
    );
  }
  function session() {
    const w = chosen();
    if (!w) return today();
    return (
      H("Session in progress", "Your time.<br>Your movement.") +
      mascot() +
      `<section class="gf-card"><h2>${E(C()?.goal)}</h2><p>No countdown. Capture an end photo when you are finished.</p>${R(
        [
          ["Start check-in", "Recorded"],
          ["Next step", "End capture"],
        ],
      )}</section>${B("Finish & capture end photo", "capture", `data-window="${E(w.id)}" data-phase="end"`)}${B("Something changed", "navigate", 'data-to="missed"', true)}`
    );
  }
  function missed() {
    const w = chosen();
    return (
      H(
        w ? date(w.opens_at) + " · " + time(w.opens_at) : "Your session",
        "How did your<br>session go?",
        "Your explanation stays private.",
      ) +
      evidenceNotice(w) +
      `<form id="gf-outcome"><section class="gf-card"><label>What got in the way?<select name="reason"><option>Work or study</option><option>Travel</option><option>The time didn’t fit</option><option>Forgot</option><option>Other / prefer not to say</option></select></label><label>My next step<select name="outcome" id="gf-outcome-select"><option value="later_today">I’ll train later today</option><option value="reschedule">Move to another day</option><option value="skip">Skip this session</option></select></label><div id="gf-move"><label>New date<input name="date" type="date" value="${new Date().toISOString().slice(0, 10)}"></label><label>New time<input name="time" type="time" value="19:00" required></label><p class="gf-help">Times are in ${E(zone())}.</p></div></section><p class="gf-error" role="alert"></p><button class="gf-button" type="submit">Confirm my next step</button></form>${B("I’m unwell or feeling low", "navigate", 'data-to="rest"', true)}${B("Talk it through", "navigate", 'data-to="coach"', true)}`
    );
  }
  function rest() {
    return (
      H("Protected rest", "Take the rest<br>you need.") +
      mascot("rest") +
      `<section class="gf-card rest"><h2>Your commitment can wait.</h2><p>No related stake alert, screen-time challenge or catch-up penalty for protected sessions.</p></section>${[1, 2, 3].map((n) => B("Protect my next " + n + " session" + (n > 1 ? "s" : ""), "rest", `data-count="${n}"`, true)).join("")}${B("Resume when I’m ready", "rest-resume", "", true)}`
    );
  }
  function coach() {
    const p = S().coach?.proposal;
    return (
      H("Your recovery coach", "I’m here.<br>What happened?") +
      mascot(listening ? "listening" : speaking ? "talking" : "idle") +
      `<section class="gf-card"><div class="gf-coach-log" role="log">${
        (S().messages || [])
          .slice(-8)
          .map(
            (m) =>
              `<div class="gf-message ${m.direction === "inbound" ? "mine" : ""}"><small>${m.direction === "inbound" ? "You" : E(P().coach_character)}</small><p>${E(m.body || m.text)}</p></div>`,
          )
          .join("") || "<p>We’ll find a next step together.</p>"
      }</div>${transcript ? `<p class="gf-transcript">${E(transcript)}</p>` : ""}<button class="gf-microphone ${listening ? "listening" : ""}" data-action="talk" aria-label="${listening ? "Stop talking" : "Start talking"}">${listening ? "■" : "●"}</button><p class="gf-center">${listening ? "Listening · tap again to stop" : "Tap to talk"}</p><form id="gf-message"><label class="sr-only" for="gf-text">Message</label><div class="gf-compose"><input id="gf-text" name="text" required maxlength="1000" placeholder="Or type your message…"><button type="submit">Send</button></div></form></section>${p ? `<section class="gf-card"><h2>Check what I heard</h2><p>${E(p.description || p.action)}</p>${B("Confirm this change", "coach-confirm", `data-id="${E(p.id)}"`)}</section>` : ""}<p class="gf-help">English · ${E(P().voice_style)} delivery. Speech recognition may use your phone’s network service. No conversation is sent to your friend.</p>`
    );
  }
  function progress() {
    const ws = W().filter(w=>new Date(w.opens_at).getTime()<=Date.now()),
      done = ws.filter((w) => w.state === "completed").length;
    return (
      H("Progress", "Every return<br>counts.") +
      `<div class="gf-hero"><div class="gf-time">${done}</div><p>sessions completed</p></div><section class="gf-card"><h2>Your session calendar</h2><div class="gf-heatmap">${
        ws
          .slice(-42)
          .map(
            (w) =>
              `<button class="${E(w.state)}" data-action="history" data-window="${E(w.id)}" aria-label="${E(date(w.opens_at) + " " + w.state)}">${w.state === "completed" ? "✓" : w.state === "rest" ? "R" : D(w.opens_at, { day: "numeric" })}</button>`,
          )
          .join("") || "<p>Your sessions will appear here.</p>"
      }</div><p class="gf-help">✓ Completed · R Protected rest · numbers Other sessions</p></section><div class="gf-pair"><section class="gf-card"><strong>${ws.filter((w) => w.state === "rest").length}</strong><small>Protected rest sessions</small></section><section class="gf-card"><strong>${ws.filter(w=>w.recovered).length}</strong><small>Times you returned</small></section></div><section class="gf-card"><h2>Recent sessions</h2>${ws
        .slice()
        .reverse()
        .slice(0, 12)
        .map(
          (w) =>
            `<button class="gf-history-row" data-action="history" data-window="${E(w.id)}"><span>${date(w.opens_at)}</span><strong>${E(w.state.replace(/_/g, " "))}</strong></button>`,
        )
        .join("")}</section>`
    );
  }
  function you() {
    return (
      H("You", "Your pace.<br>Your boundaries.") +
      `<form id="gf-settings"><section class="gf-card"><label>Your name<input name="name" value="${E(S().name)}" required maxlength="80"></label><h2>Your coach</h2>${characters()}${voiceFields()}${B("Preview my voice", "preview-voice", "", true)}</section><section class="gf-card"><h2>Appearance & motion</h2><label>Theme<select name="appearance" id="gf-theme">${["system", "light", "dark"].map((t) => `<option value="${t}" ${(localStorage.getItem("gf-theme") || P().appearance) === t ? "selected" : ""}>${t === "system" ? "Follow phone" : t}</option>`).join("")}</select></label><label class="gf-check"><input name="reduced_motion" type="checkbox" ${P().reduced_motion ? "checked" : ""}><span>Reduce animation</span></label><label class="gf-check"><input name="mute_coach" type="checkbox" ${P().mute_coach ? "checked" : ""}><span>Mute spoken replies</span></label><label class="gf-check"><input name="usage_consent" type="checkbox" ${C()?.usage_consent ? "checked" : ""}><span>Allow session app-usage totals</span></label></section><p class="gf-error" role="alert"></p><button class="gf-button" type="submit">Save my preferences</button></form><section class="gf-card"><h2>Your phone, your choices</h2>${B("Permissions & reminders", "permissions", "", true)}${B("Sync phone activity", "sync", "", true)}${L("Protected rest", "rest")}${L("Backup & privacy", "backup")}${L("Finish my commitment", "closure")}</section>`
    );
  }
  function backup() {
    return (
      H("Private data", "Keep what<br>matters to you.") +
      `<section class="gf-card"><h2>Photos are temporary.</h2><p>Only assessment results belong in history and backups. No photo thumbnails or friend sharing.</p>${B("Export my records", "export")}<label class="gf-file">Restore a backup<input id="gf-restore" type="file" accept="application/json"></label></section><section class="gf-card"><a href="/assets/privacy.html">Privacy notice</a><p>Reset removes records from this phone. It does not confirm closure with a friend.</p>${B("Reset local profile", "reset", "", true)}</section>`
    );
  }
  function pledge() {
    const p = C()?.pledge || {};
    if (!p.enabled) return H("My pledge", "No pledge set.", "This plan is private. You can add an agreement when you set up your next goal.") + L("Review my plan", "plan");
    return (
      H("My pledge", "Accountability,<br>as agreed.") +
      `<section class="gf-card"><h2>${p.enabled ? "₹" + E(p.amount_rupees) : "No pledge enabled"}</h2>${R(
        [
          ["Period", p.period || "Not set"],
          ["Allowed misses", C()?.allowed_misses ?? "Not set"],
          ["Recipient", p.recipient_name || "Not set"],
          ["Recipient consent", p.recipient_status || "Not confirmed"],
          ["Channel", p.channel_status || "Needs setup"],
          ["Invitation", S().message_status?.invite || "Not sent"],
          ["Closure request", S().message_status?.closure || "Not sent"],
        ],
      )}<p>Gritfit does not transfer money or verify a bank payment.</p></section><section class="gf-card"><h2>Alert history</h2><div id="gf-alerts"><p>Loading recorded alert status…</p></div></section>${B("Set up SIM message permissions", "sms-setup", "", true)}${B("Send friend invitation", "friend-invite", "", true)}${B("Retry prepared messages", "sms-process", "", true)}<p class="gf-help">Uses your phone’s SIM and included SMS allowance. Your friend must reply to the invitation before pledge alerts are enabled.</p>`
    );
  }
  function closure() {
    const c = S().closure || {};
    if (!C()) return today();
    if (C().status === "closed") return H("Commitment complete", "Goal closed.", c.status === "confirmed_closed" ? "Your friend confirmed the closure." : "You closed this goal.") + mascot("celebrate") + B("Set another goal","navigate",'data-to="new"');
    if (!C().pledge?.enabled) return H("Finish my plan", "Close this goal?", "Your history stays on your phone. This plan has no friend pledge.") + B("Close my goal","closure") + L("Keep my plan","plan");
    return (
      H("Close this goal", "Finish it<br>together.") +
      mascot() +
      `<section class="gf-card"><h2>${c.status === "confirmed_closed" ? "Friend confirmation received" : c.status === "awaiting_friend" ? "Awaiting your friend" : "Request friend confirmation"}</h2><p>Your friend receives the agreement summary, never photos or private reasons.</p>${R(
        [
          ["Status", c.status || "Not requested"],
          ["Recipient", C()?.pledge?.recipient_name || "Not set"],
        ],
      )}${B("Request closure acknowledgement", "closure")}${c.status === "awaiting_friend" ? B("Withdraw closure request", "closure-cancel", "", true) : ""}</section><p class="gf-help">A supported verified channel is required. Android uninstall cannot be blocked or reliably trigger a message after removal.</p>${L("Private data controls", "backup")}`
    );
  }
  const views = {
    today,
    plan,
    new: setup,
    session,
    missed,
    rest,
    coach,
    progress,
    you,
    backup,
    pledge,
    closure,
  };
  function routeName(value){return ({home:'today',schedule:'plan',activity:'progress',settings:'you',integrations:'you'}[value] || value || 'today');}
  function setSpeaking(value){
    speaking=value;
    document.querySelectorAll('.gf-mascot:not(.mini),.gf-characters button.selected .mini').forEach(el=>el.classList.toggle('talking',value));
  }
  window.addEventListener('gritfit:voice',event=>{setSpeaking(event.detail?.status==='speaking');});
  function zonedTime(dateText,timeText){
    const [y,m,d]=dateText.split('-').map(Number),[hh,mm]=timeText.split(':').map(Number);let guess=Date.UTC(y,m-1,d,hh,mm);
    const parts=value=>{const p=new Intl.DateTimeFormat('en-GB',{timeZone:zone(),year:'numeric',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date(value));const get=k=>Number(p.find(a=>a.type===k).value);return [get('year'),get('month'),get('day'),get('hour'),get('minute')];};
    const desired=Date.UTC(y,m-1,d,hh,mm);for(let i=0;i<4;i++){const [a,b,c,h,n]=parts(guess);guess+=desired-Date.UTC(a,b-1,c,h,n);}
    const got=parts(guess);if(got.join(',')!==[y,m,d,hh,mm].join(','))throw Error('That time does not exist in your chosen time zone. Choose another time.');return new Date(guess);
  }
  function render() {
    document.documentElement.dataset.page = data ? route : "welcome";
    document.title = ({today:'Today',plan:'My plan',progress:'Progress',you:'You',coach:'Your coach',new:'Your commitment'}[route] || 'Your workspace') + ' · Gritfit';
    theme();
    if (!data) {
      app.innerHTML = signup();
      return;
    }
    const tab = ["plan", "new", "pledge"].includes(route)
      ? "plan"
      : route === "progress"
        ? "progress"
        : ["you", "backup", "closure"].includes(route)
          ? "you"
          : "today";
    app.innerHTML = `<div class="gf-app"><header class="gf-header"><a class="gf-brand" href="#today">gritfit<span>.</span></a><button class="gf-profile" data-action="navigate" data-to="you" aria-label="Your settings">${E((S().name || "You")[0])}</button></header><main id="main" class="gf-main">${(views[route] || today)()}</main><nav class="gf-nav" aria-label="Main navigation">${[
      ["today", "Today", "⌂"],
      ["plan", "My plan", "▦"],
      ["progress", "Progress", "▥"],
      ["you", "You", "○"],
    ]
      .map(
        ([id, label, icon]) =>
          `<a href="#${id}" class="${tab === id ? "selected" : ""}" ${tab === id ? 'aria-current="page"' : ""}><span aria-hidden="true">${navIcon(id)}</span>${label}</a>`,
      )
      .join("")}</nav></div>`;
    const main = document.getElementById("main");
    if (route === "new") setupStep(0);
    if (route === "coach") {
      const log = document.getElementById("gf-message")?.parentElement.querySelector(".gf-coach-log");
      if (log) log.scrollTop = log.scrollHeight;
    }
    if (
      !P().reduced_motion &&
      !matchMedia("(prefers-reduced-motion:reduce)").matches &&
      main.animate
    )
      main.animate(
        [
          { opacity: 0.3, transform: "translateY(7px)" },
          { opacity: 1, transform: "translateY(0)" },
        ],
        { duration: 180, easing: "ease-out" },
      );
    if (route === "progress")
      api("/insights")
        .then((r) => (stats = r))
        .catch(() => {});
    if (route === "pledge")
      api("/pledge/alerts")
        .then((r) => {
          const e = document.getElementById("gf-alerts");
          if (e)
            e.innerHTML =
              (r.alerts || [])
                .map(
                  (a) =>
                    `<p>${E(a.status)} · ${E(a.message || a.period || "Agreed event")}</p>`,
                )
                .join("") || "<p>No friend alert has been sent.</p>";
        })
        .catch((e) => {
          const el = document.getElementById("gf-alerts");
          if (el) el.textContent = e.message;
        });
  }
  async function speak(text) {
    if (P().mute_coach) return;
    try {
      setSpeaking(true);
      const r = await N("speak", {
        text,
        voice_gender: P().voice_gender,
        voice_style: S().rest?.active || S().coach?.proposal?.action === 'rest' ? "warm" : P().voice_style,
      });
      if (r.gender_guaranteed === false)
        toast(
          "Using an available offline voice; gender preference may not be supported.",
        );
    } catch (e) {
      setSpeaking(false);
      toast(e.message, true);
    }
  }
  async function message(text) {
    await change("/messages", { text });
    render();
    const reply =
      S().coach?.reply ||
      (S().messages || []).filter((m) => m.direction !== "inbound").slice(-1)[0]
        ?.body;
    if (reply) await speak(reply);
  }
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-action]");
    if (!b || busy) return;
    const a = b.dataset.action;
    if (a === "navigate") {
      if (b.dataset.window)
        sessionStorage.setItem("gf-session", b.dataset.window);
      go(b.dataset.to);
      return;
    }
    if (a === "setup-next" || a === "setup-prev") {
      setupStep(Number(b.form.dataset.step) + (a === "setup-next" ? 1 : -1));
      return;
    }
    if (a === "date") {
      day.setDate(day.getDate() + Number(b.dataset.offset));
      render();
      return;
    }
    if (a === "character") {
      prefsDraft.coach_character = b.dataset.name;
      if (data?.state?.preferences)
        data.state.preferences.coach_character = b.dataset.name;
      document
        .querySelectorAll(".gf-characters button")
        .forEach((el) =>
          el.classList.toggle("selected", el.dataset.name === b.dataset.name),
        );
      document
        .querySelectorAll(".gf-mascot:not(.mini)")
        .forEach((el) => (el.dataset.character = b.dataset.name));
      return;
    }
    busy = true;
    b.disabled = true;
    try {
      if (a === "capture") {
        const id = b.dataset.window || chosen()?.id,
          phase = b.dataset.phase;
        sessionStorage.setItem("gf-session", id);
        if (phase === "start") await api("/session/start", { window_id: id });
        const r = await N("camera_assess", {
          window_id: id,
          activity: C()?.photo_context || C()?.activity || "gym",
          phase,
        });
        await refresh();
        if (r.status === "context_match") {
          go(phase === "end" ? "today" : "session");
          render();
          toast(
            phase === "end"
              ? "Session recorded. Temporary captures cleared."
              : "Start check-in recorded.",
          );
        } else {
          render();
          if (W().some((w) => w.id === id && w.evidence_issue)) {
            window.scrollTo(0,0);
            return;
          }
          toast(
            r.status === "cancelled"
              ? "Capture cancelled. No completion recorded."
              : r.message ||
                  "The capture could not be assessed. Try a clearer activity view; no completion was recorded.",
            r.status !== "cancelled",
          );
        }
      } else if (a === "rest") {
        if (
          !confirm(
            "Protect the next " +
              b.dataset.count +
              " session(s)? These won’t count against your pledge.",
          )
        )
          return;
        await change("/rest", { sessions: Number(b.dataset.count) });
        go("today");
        render();
      } else if (a === "rest-resume") {
        await change("/rest/resume", {});
        go("today");
        render();
      } else if (a === "pause" || a === "resume") {
        if (
          a === "pause" &&
          !confirm("Pause the commitment until you choose to resume?")
        )
          return;
        await change("/actions", { action: a });
        render();
      } else if (a === "talk") {
        if (listening) {
          await N("speech_stop");
          listening = false;
        } else {
          if (!localStorage.getItem("gf-speech-consent")) {
            if (
              !confirm(
                "Your phone’s speech recognizer may use a network service to transcribe what you say. Continue? You can always type instead.",
              )
            )
              return;
            localStorage.setItem("gf-speech-consent", "yes");
          }
          await N("stop_speaking");
          speaking = false;
          await N("speech_start");
          listening = true;
        }
        render();
      } else if (a === "coach-confirm") {
        await change("/coach/confirm", { proposal_id: b.dataset.id });
        render();
        toast("Your confirmed change was saved.");
      } else if (a === "preview-voice") {
        const f = b.closest("form");
        const voiceGender =
            f?.querySelector("[name=voice_gender]")?.value || P().voice_gender,
          voiceStyle =
            f?.querySelector("[name=voice_style]")?.value || P().voice_style;
        const r = await N("speak", {
          text: "Hello. I’m here to help you keep a commitment that fits your life.",
          voice_gender: voiceGender,
          voice_style: voiceStyle,
        });
        if (r.gender_guaranteed === false)
          toast(
            "Using an available offline voice; the selected gender may not be supported.",
          );
      } else if (a === "speak-reason")
        await speak(C()?.reason || "Your next small step matters.");
      else if (a === "sms-setup") {
        await N("sms_setup");
        await refresh();
        render();
        toast(
          "Review SIM permissions and your SMS allowance before enabling messages.",
        );
      } else if (a === "friend-invite") {
        if (
          !confirm(
            "Prepare an invitation to the friend in your pledge? SMS is sent only when the SIM channel is enabled. They must accept by replying.",
          )
        )
          return;
        await change("/pledge/invite", {});
        const r = await N("sms_process");
        await refresh();
        render();
        toast(
          r.attempted
            ? "Invitation handed to the SMS channel. Delivery is recorded separately."
            : "Invitation prepared. Complete SIM setup before it can send.",
        );
      } else if (a === "sms-process") {
        const r = await N("sms_process");
        await refresh();
        render();
        toast(
          r.attempted
            ? "Prepared message attempted. Check delivery status."
            : "No eligible message was sent. Check channel setup and recipient acceptance.",
        );
      } else if (a === "permissions") await N("permissions");
      else if (a === "sync") {
        const r = await N("sync");
        await refresh();
        render();
        toast(r.summary || "Phone activity sync finished.");
      } else if (a === "export") {
        const r = await api("/export");
        await N("save_file", {
          filename: "gritfit-backup.json",
          mime: "application/json",
          text: JSON.stringify(r, null, 2),
        });
        toast("Backup save finished.");
      } else if (a === "reset") {
        if (
          !confirm(
            "Reset this phone’s records? Save a backup first. This does not confirm closure with your friend.",
          )
        )
          return;
        await api("/account", undefined, "DELETE");
        localStorage.removeItem("gf-speech-consent");
        sessionStorage.removeItem("gf-session");
        transcript = "";
        prefsDraft = {coach_character:"bumi", voice_gender:"female", voice_style:"warm"};
        data = undefined;
        render();
      } else if (a === "closure") {
        if (
          !confirm(
            C()?.pledge?.enabled ? "Send a closure request to your friend? They must reply to confirm." : "Finish this plan and stop future sessions?",
          )
        )
          return;
        await change("/closure/request", {});
        if (C()?.pledge?.enabled) await N("sms_process");
        render();
      } else if (a === "closure-cancel") {
        await change("/closure/cancel", {});
        render();
        toast(
          "Closure request withdrawn. The commitment is not mutually closed.",
        );
      } else if (a === "history") {
        const w = W().find((w) => w.id === b.dataset.window);
        if (w)
          toast(
            `${date(w.opens_at)}: ${w.state.replace(/_/g, " ")}. ${w.verification || w.evidence_status || "No accepted photo assessment recorded."}`,
          );
      }
    } catch (err) {
      toast(err.message, true);
    } finally {
      busy = false;
      if (b.isConnected) b.disabled = false;
    }
  });
  document.addEventListener("submit", async (e) => {
    const form = e.target;
    if (!form.id?.startsWith("gf-")) return;
    e.preventDefault();
    if (busy) return;
    if (form.id === "gf-commitment" && Number(form.dataset.step)<4) {
      setupStep(Number(form.dataset.step)+1);
      return;
    }
    busy = true;
    const fd = new FormData(form),
      v = Array.from(fd).reduce((fields, [k, value]) => { fields[k] = value; return fields; }, {}),
      error = form.querySelector(".gf-error"),
      submit = form.querySelector("[type=submit]");
    if (submit) submit.disabled = true;
    if (error) error.textContent = "";
    try {
      if (form.id === "gf-profile") {
        accept(await api("/auth/local", { name: v.name }));
        await change("/settings", prefsDraft);
        go("new");
        render();
      } else if (form.id === "gf-commitment") {
        const days = fd.getAll("days").map(Number);
        if (!days.length) throw Error("Choose at least one planned day.");
        const pledge = {
          enabled: fd.has("pledge_enabled"),
          amount_rupees: Number(v.amount_rupees || 500),
          period: v.period,
          recipient_name: v.recipient_name,
          recipient_phone: v.recipient_phone,
        };
        if (
          pledge.enabled &&
          (!v.recipient_name?.trim() || !v.recipient_phone?.trim())
        )
          throw Error("Enter your friend’s name and number for a pledge.");
        if (
          pledge.enabled &&
          !confirm(
            `Review: ₹${pledge.amount_rupees}, ${pledge.period}, ${v.allowed_misses} actual miss(es) allowed; the next crosses the threshold. Alerts require consent and a supported channel.`,
          )
        )
          return;
        await change("/settings", {
          coach_character: P().coach_character,
          voice_gender: v.voice_gender,
          voice_style: v.voice_style,
        });
        await change("/commitment", {
          activity: v.activity,
          photo_context: v.photo_context,
          goal: v.goal,
          reason: v.reason,
          days,
          time: v.time,
          end_time: v.end_time,
          timezone: v.timezone,
          allowed_misses: Number(v.allowed_misses),
          response_minutes: Number(v.response_minutes),
          max_reschedules: Number(v.max_reschedules),
          pledge,
        });
        go(pledge.enabled ? "pledge" : "today");
        render();
        if (pledge.enabled)
          toast(
            "Your pledge is saved. Set up SIM SMS and invite your friend before alerts can activate.",
          );
      } else if (form.id === "gf-settings") {
        localStorage.setItem("gf-theme", v.appearance);
        await change("/settings", {
          name: v.name,
          appearance: v.appearance,
          coach_character: P().coach_character,
          voice_gender: v.voice_gender,
          voice_style: v.voice_style,
          reduced_motion: fd.has("reduced_motion"),
          mute_coach: fd.has("mute_coach"),
          usage_consent: fd.has("usage_consent"),
        });
        render();
        toast("Your preferences are saved.");
      } else if (form.id === "gf-outcome") {
        const w = chosen();
        if (!w) throw Error("Choose a session first.");
        const body = { window_id: w.id, outcome: v.outcome, reason: v.reason };
        if (v.outcome !== "skip") {
          const d = zonedTime(v.date, v.time);
          if (!Number.isFinite(d.getTime()))
            throw Error("Choose a valid new time.");
          body.opens_at = d.toISOString();
        }
        if (
          !confirm(
            "Confirm this next step? Your agreed move and allowance rules apply.",
          )
        )
          return;
        await change("/session/outcome", body);
        go("today");
        render();
      } else if (form.id === "gf-message") await message(v.text);
    } catch (err) {
      if (error) error.textContent = err.message;
      else toast(err.message, true);
    } finally {
      busy = false;
      if (submit?.isConnected) submit.disabled = false;
    }
  });
  document.addEventListener("change", async (e) => {
    if (e.target.name === "pledge_enabled") {
      const fields = document.getElementById("gf-pledge-fields");
      fields.hidden = fields.disabled = !e.target.checked;
    }
    if (e.target.name === "activity") {
      const el = document.getElementById("gf-photo-context");
      if (el) el.hidden = e.target.value !== "custom";
    }
    if (e.target.id === "gf-theme") {
      localStorage.setItem("gf-theme", e.target.value);
      theme();
    }
    if (e.target.id === "gf-date") {
      const d = new Date(e.target.value + "T12:00:00");
      if (Number.isFinite(d.getTime())) {
        day = d;
        render();
      }
    }
    if (e.target.id === "gf-outcome-select") {
      const el = document.getElementById("gf-move");
      if (el) {
        el.hidden = e.target.value === "skip";
        el.querySelector("input[name=time]").required =
          e.target.value !== "skip";
      }
    }
    if (e.target.id === "gf-restore" && e.target.files?.length) {
      try {
        const f = e.target.files[0];
        if (f.size > 8000000) throw Error("Choose a backup under 8 MB.");
        const backup = JSON.parse(await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = () => reject(Error("Could not read the backup file."));
          reader.readAsText(f);
        }));
        if (
          !confirm(
            "Restore this backup and replace the current workspace? Save your current records first.",
          )
        )
          return;
        accept(await api("/import", { backup }));
        transcript = "";
        sessionStorage.removeItem("gf-session");
        localStorage.removeItem("gf-theme");
        localStorage.removeItem("gf-speech-consent");
        await refresh();
        go("today");
        render();
        toast("Backup restored.");
      } catch (err) {
        toast(err.message, true);
      }
    }
  });
  window.addEventListener("gritfit:speech", async (e) => {
    const r = e.detail || {};
    if (r.source === "tts" || route !== "coach" || document.hidden) return;
    if (r.status === "result" && r.text) {
      listening = false;
      transcript = r.text;
      render();
      try {
        await message(r.text);
      } catch (err) {
        toast(err.message, true);
      }
    } else if (r.status === "error") {
      listening = false;
      render();
      toast(r.error || "Speech is unavailable. You can type instead.", true);
    } else if (r.status === "stopped") {
      listening = false;
      if (route === "coach") render();
    }
  });
  window.addEventListener("hashchange", () => {
    route = routeName(location.hash.slice(1));
    N("speech_stop").catch(() => {});
    N("stop_speaking").catch(() => {});
    listening = false;
    speaking = false;
    render();
    window.scrollTo(0, 0);
  });
  let pointerX;
  document.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".gf-date-strip")) pointerX = e.clientX;
  });
  document.addEventListener("pointerup", (e) => {
    if (pointerX !== undefined) {
      if (Math.abs(e.clientX - pointerX) > 45) {
        day.setDate(day.getDate() + (e.clientX < pointerX ? 1 : -1));
        render();
      }
      pointerX = undefined;
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      N("speech_stop").catch(() => {});
      N("stop_speaking").catch(() => {});
      listening = false;
      speaking = false;
    } else if (data && !busy && !["new","you","missed"].includes(route))
      refresh()
        .then(render)
        .catch(() => {});
  });
  if (typeof setInterval === "function") setInterval(async () => {
    if (!data || busy || document.hidden || !["today","pledge","closure","plan"].includes(route)) return;
    const snapshot = () => JSON.stringify([W(), C()?.status, C()?.pledge, S().message_status, S().pledge_alerts]);
    const before = snapshot(), page = route;
    try { await refresh(); if (page === route && before !== snapshot()) render(); } catch (err) { toast(err.message,true); }
  }, 30000);
  theme();
  try {
    await refresh();
  } catch (error) {
    if (!/profile|sign|account/i.test(error.message))
      toast(error.message, true);
  }
  render();
})();

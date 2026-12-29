/* Native messages are restricted by Android to the configured origin/main frame. */
(() => {
  const pending = new Map(); let sequence = 0;
  const available = () => typeof window.GritfitAndroid?.postMessage === 'function';
  const local = location.origin === "https://appassets.androidplatform.net" &&
    location.pathname === "/assets/index.html" && window === window.top;
  const ready = new Promise(resolve => {
    if (available() || !local) return resolve();
    window.addEventListener("message", function attach(event) {
      if (event.data !== "gritfit:local" || event.source || event.ports.length !== 1) return;
      window.removeEventListener("message", attach);
      window.GritfitAndroid = event.ports[0];
      resolve();
    });
    setTimeout(resolve, 12000);
  });
  function request(action, values = {}) {
    if (!available() && local) return ready.then(() => {
      if (!available()) throw Error("Reopen Gritfit or update Android System WebView to access your saved plan.");
      return request(action, values);
    });
    if (!available()) return Promise.reject(new Error('Open this page in the Gritfit Android app.'));
    if (!window.GritfitAndroid.onmessage) window.GritfitAndroid.onmessage = event => {
      let reply; try { reply = JSON.parse(event.data); } catch { return; }
      const task = pending.get(reply.id); if (!task) return;
      pending.delete(reply.id); clearTimeout(task.timeout);
      if (reply.ok) task.resolve(reply.result || {});
      else task.reject(new Error(reply.error || 'The Android action could not be completed.'));
    };
    const id = 'gritfit-' + (++sequence);
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => { pending.delete(id); reject(new Error('The phone did not respond. Try again in the Android app.')); }, 120000);
      pending.set(id, {resolve, reject, timeout});
      try { window.GritfitAndroid.postMessage(JSON.stringify({...values, id, action})); }
      catch (error) { clearTimeout(timeout); pending.delete(id); reject(error); }
    });
  }
  window.GritfitNative = Object.freeze({available, request});
})();

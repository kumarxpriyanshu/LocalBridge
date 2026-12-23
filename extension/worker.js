// A native port keeps the MV3 worker alive while the popup is closed.
let port, tabId, url, problem = '';
const state = () => ({running: Boolean(url), pending: Boolean(port && !url), problem});

function stop() {
  const old = port;
  port = tabId = url = undefined;
  chrome.action.setBadgeText({text:''});
  if (old) {
    try { old.postMessage({command:'stop'}); } catch {}
  }
}

async function openSession() {
  const current = port;
  if (tabId !== undefined) {
    try {
      const tab = await chrome.tabs.update(tabId, {active:true});
      await chrome.windows.update(tab.windowId, {focused:true});
      return;
    } catch { /* tab closed */ }
  }
  if (current && current === port && url) {
    const tab = await chrome.tabs.create({url});
    if (current === port) tabId = tab.id;
  }
}

function start() {
  if (url) return openSession();
  if (port) return;
  problem = '';
  const current = chrome.runtime.connectNative('org.localbridge.host');
  port = current;
  const timer = setTimeout(() => {
    if (port === current && !url) {
      problem = 'Startup timed out. Check the helper installation.';
      stop();
    }
  }, 20000);
  current.onDisconnect.addListener(() => {
    clearTimeout(timer);
    const error = chrome.runtime.lastError;
    if (port !== current) return;
    problem = error?.message || 'Helper exited. Check the project folder and Python setup.';
    stop();
  });
  current.onMessage.addListener(async msg => {
    if (port !== current || url) return;
    clearTimeout(timer);
    if (!Number.isInteger(msg.port) || msg.port < 1024 || msg.port > 65535) {
      problem = 'Unexpected response from helper.';
      stop();
      return;
    }
    url = (msg.tls === true ? 'https' : 'http') + '://127.0.0.1:' + msg.port + '/';
    chrome.action.setBadgeText({text:'ON'});
    try { await openSession(); }
    catch { problem = 'Unable to open the sharing tab.'; stop(); }
  });
  current.postMessage({command:'start'});
}

chrome.tabs.onRemoved.addListener(id => { if (id === tabId) stop(); });
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (sender.url !== chrome.runtime.getURL('popup.html')) return;
  if (msg === 'start') start();
  if (msg === 'stop') stop();
  reply(state());
});

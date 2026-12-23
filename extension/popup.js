const $ = id => document.getElementById(id);
async function show(action) {
  const {running, pending, problem} = await chrome.runtime.sendMessage(action);
  $('title').textContent = problem ? 'Check your helper' : running ? 'Sharing is on' :
    pending ? 'Starting…' : 'Share over Wi-Fi';
  $('note').textContent = problem ? problem + ' Run the helper registration step in the setup guide.' :
    running ? 'Approve your guest in the sharing tab. Closing that tab stops the server.' :
    'Connect both devices to your hotspot or Wi-Fi. Scan the QR code in the tab that opens.';
  $('start').textContent = running ? 'Open sharing tab' : 'Start sharing';
  $('start').disabled = pending;
  $('stop').hidden = !(running || pending);
}
$('start').onclick = () => show('start');
$('stop').onclick = () => show('stop');
show('status');
setInterval(() => show('status'), 500);

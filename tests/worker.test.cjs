// Simulate Chrome events and check the service worker lifecycle.
const assert = require('node:assert/strict');
const event = () => ({addListener(fn) {this.emit=fn;}});
const popup='chrome-extension://ejhegmngckhbaccbgndangdmdmlldhcm/popup.html';
let native, message, opened, badge;
global.chrome={
  runtime:{
    onMessage:event(), getURL:()=>popup,
    connectNative(name){
      assert.equal(name,'org.localbridge.host');
      native={onDisconnect:event(),onMessage:event(),postMessage(m){message=m;}};
      return native;
    }
  },
  tabs:{onRemoved:event(),async create({url}){opened=url;return {id:42};}},
  action:{setBadgeText({text}){badge=text;}}
};
require('../extension/worker.js');
function click(action) {
  let result;
  chrome.runtime.onMessage.emit(action,{url:popup},m=>result=m);
  return result;
}
(async()=>{
  assert.equal(click('start').pending,true);
  assert.equal(message.command,'start');
  await native.onMessage.emit({port:49001});
  assert.equal(opened,'http://127.0.0.1:49001/');
  assert.equal(badge,'ON');
  chrome.tabs.onRemoved.emit(42);
  assert.equal(message.command,'stop');
  assert.equal(click('status').running,false);
  click('start');
  await native.onMessage.emit({port:49002});
  assert.equal(click('stop').running,false);
  assert.equal(message.command,'stop');
  click('start');
  native.onDisconnect.emit();
  assert.ok(click('status').problem);
  console.log('Worker event tests passed');
})();

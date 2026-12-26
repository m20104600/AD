import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const source = readFileSync(new URL('../scripts/qqmusic.shadowrocket.js', import.meta.url), 'utf8');

function runScript(globals) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('script did not call $done')), 15000);
    const context = vm.createContext({
      console,
      setTimeout,
      clearTimeout,
      ...globals,
      $done: (patch) => {
        clearTimeout(timer);
        resolve(patch);
      }
    });
    vm.runInContext(source, context);
  });
}

function makeStore() {
  const store = new Map();
  return {
    store,
    $persistentStore: {
      read: (key) => (store.has(key) ? store.get(key) : null),
      write: (value, key) => {
        store.set(key, String(value));
        return true;
      }
    }
  };
}

const signInBody = JSON.stringify({
  comm: {},
  req_0: {
    module: 'music.actCenter.ActCenterSignNewSvr',
    method: 'GetSignInSummary',
    param: { ActID: 'Ztest' }
  }
});

test('capture saves ck from the sign-in request and passes it through', async () => {
  const { store, $persistentStore } = makeStore();
  const patch = await runScript({
    $persistentStore,
    $request: {
      url: 'https://u6.y.qq.com/cgi-bin/musics.fcg?_webcgikey=GetSignInSummary&_=1',
      method: 'POST',
      headers: { Cookie: 'uin=o12345; qm_keyst=key-abc; refresh_key=refresh-xyz; tmeLoginType=1' },
      body: signInBody
    },
    $httpClient: { post: () => { throw new Error('must not fetch'); } },
    $notification: { post: () => { throw new Error('must not notify'); } }
  });
  assert.equal(Object.keys(patch).length, 0);
  const saved = JSON.parse(store.get('qqmusic_qx_data'));
  assert.equal(saved.uin, '12345');
  assert.equal(saved.authst, 'key-abc');
  assert.equal(saved.refresh_key, 'refresh-xyz');
  assert.equal(saved.act_id, 'Ztest');
});

test('cron without ck notifies once, then dedupes identical notices', async () => {
  const { $persistentStore } = makeStore();
  const notices = [];
  const globals = {
    $persistentStore,
    $httpClient: { post: () => { throw new Error('must not fetch'); } },
    $notification: { post: (title, subtitle, body) => notices.push({ title, subtitle, body }) }
  };
  await runScript(globals);
  await runScript(globals);
  assert.equal(notices.length, 1);
  assert.match(notices[0].title, /^QQ音乐 · \d+\.\d+\.\d+$/);
  assert.equal(notices[0].subtitle, '没有本机登录状态');
});

test('cron with ck runs tasks through $httpClient and clears the lock', async () => {
  const { store, $persistentStore } = makeStore();
  const today = new Date(Date.now() + 28800000).toISOString().slice(0, 10);
  store.set('qqmusic_qx_data', JSON.stringify({
    uin: '12345',
    authst: 'key-abc',
    refresh_key: 'refresh-xyz',
    login_type: '1',
    act_id: 'Ztest',
    scene_id: '2',
    last_daily: today,
    last_refresh_day: today,
    lottery_daily: today,
    lottery_sign: today
  }));
  const calls = [];
  await runScript({
    $persistentStore,
    $httpClient: {
      post: (options, callback) => {
        calls.push(options);
        assert.equal(options['auto-cookie'], false);
        callback(null, { status: 200, headers: {} }, JSON.stringify({
          code: 0,
          req_0: {
            code: 0,
            data: { retCode: 0, pointBalance: 123, TaskList: [{ ID: 't1', Type: 1, State: 3, PrizeList: [] }] }
          }
        }));
      }
    },
    $notification: { post: () => {} }
  });
  assert.ok(calls.length >= 10, 'expected task source queries, got ' + calls.length);
  assert.equal(store.get('qqmusic_qx_lock'), '');
});

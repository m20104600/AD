import test from 'node:test';
import assert from 'node:assert/strict';
import adapter from '../scripts/qqmusic.egern.js';

function makeCtx(overrides = {}) {
  const store = new Map(Object.entries(overrides.store || {}));
  const notices = [];
  const calls = [];
  const ctx = {
    storage: {
      get: (key) => (store.has(key) ? store.get(key) : null),
      set: (key, value) => store.set(key, String(value)),
      delete: (key) => store.delete(key)
    },
    http: {
      post: async (url, options) => {
        calls.push({ url, options });
        if (overrides.httpPost) return overrides.httpPost(url, options);
        return {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
          text: async () => JSON.stringify({ code: 0, req_0: { code: 0, data: { retCode: 0, pointBalance: 123, TaskList: [{ ID: 't1', Type: 1, State: 3, PrizeList: [] }] } } })
        };
      }
    },
    notify: (notice) => notices.push(notice)
  };
  if (overrides.cron) ctx.cron = overrides.cron;
  if (overrides.request) ctx.request = overrides.request;
  return { ctx, store, notices, calls };
}

test('capture saves ck from the sign-in request and passes it through', async () => {
  const body = JSON.stringify({
    req_0: { module: 'music.actCenter.ActCenterSignNewSvr', method: 'GetSignInSummary', param: { ActID: 'Ztest' } }
  });
  const { ctx, store, calls } = makeCtx({
    request: {
      url: 'https://u6.y.qq.com/cgi-bin/musics.fcg?_webcgikey=GetSignInSummary&_=1',
      method: 'POST',
      headers: { Cookie: 'uin=o12345; qm_keyst=key-abc; refresh_key=refresh-xyz; tmeLoginType=1' },
      text: async () => body
    }
  });
  const result = await adapter(ctx);
  assert.equal(result, undefined);
  assert.equal(calls.length, 0);
  const saved = JSON.parse(store.get('qqmusic_qx_data'));
  assert.equal(saved.uin, '12345');
  assert.equal(saved.authst, 'key-abc');
  assert.equal(saved.refresh_key, 'refresh-xyz');
  assert.equal(saved.act_id, 'Ztest');
  assert.equal(saved.cookie, undefined);
});

test('tmead request is no longer captured in v2 and passes through', async () => {
  const { ctx, store } = makeCtx({
    request: {
      url: 'https://tmead.y.qq.com/maproxy/getInfo',
      method: 'POST',
      headers: { Cookie: 'uin=o12345; qm_keyst=key-abc' },
      text() { throw new Error('must not read'); }
    }
  });
  assert.equal(await adapter(ctx), undefined);
  assert.equal(store.size, 0);
});

test('non-matching request passes through without consuming the body', async () => {
  const { ctx, store } = makeCtx({
    request: {
      url: 'https://example.com/',
      method: 'POST',
      headers: {},
      text() { throw new Error('must not read'); }
    }
  });
  assert.equal(await adapter(ctx), undefined);
  assert.equal(store.size, 0);
});

test('schedule without ck notifies once, then dedupes identical notices', async () => {
  const { ctx, notices } = makeCtx({ cron: '*/5 * * * *' });
  await adapter(ctx);
  await adapter(ctx);
  assert.equal(notices.length, 1);
  assert.match(notices[0].title, /^QQ音乐 · \d+\.\d+\.\d+$/);
  assert.equal(notices[0].subtitle, '没有本机登录状态');
});

test('schedule with ck runs tasks through ctx.http and clears the lock', async () => {
  const today = new Date(Date.now() + 28800000).toISOString().slice(0, 10);
  const { ctx, store, calls } = makeCtx({
    cron: '*/5 * * * *',
    store: {
      qqmusic_qx_data: JSON.stringify({
        uin: '12345',
        authst: 'key-abc',
        refresh_key: 'refresh-xyz',
        last_daily: today,
        last_refresh_day: today,
        lottery_daily: today,
        lottery_sign: today
      })
    }
  });
  await adapter(ctx);
  assert.ok(calls.length >= 10, 'expected task queries, got ' + calls.length);
  for (const call of calls) {
    assert.equal(call.options.credentials, 'omit');
    assert.match(call.options.headers.Cookie, /qm_keyst=key-abc/);
  }
  assert.equal(store.has('qqmusic_qx_lock'), false);
  const saved = JSON.parse(store.get('qqmusic_qx_data'));
  assert.equal(saved.uin, '12345');
});

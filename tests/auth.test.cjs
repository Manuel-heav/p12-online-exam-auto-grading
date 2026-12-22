const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

function loadApp(status, body) {
  const elements = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, {classList: {add() {}, remove() {}}});
    return elements.get(id);
  };
  const storage = new Map([['p12_token', 'saved-token'], ['p12_user', '{"name":"Test Student","role":"student"}']]);
  const context = vm.createContext({
    document: {getElementById: element, querySelectorAll: () => []},
    localStorage: {getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value),
      removeItem: key => storage.delete(key)},
    fetch: async () => ({ok: false, status, json: async () => body}),
    setTimeout() {}, clearInterval() {}
  });
  vm.runInContext(fs.readFileSync('web/app.js', 'utf8'), context);
  return {context, storage};
}

test('validation errors are shown as readable text', async () => {
  const {context} = loadApp(422, {detail: [
    {loc: ['body', 'password'], msg: 'String should have at least 8 characters'},
    {loc: ['body', 'name'], msg: 'Field required'}
  ]});
  await assert.rejects(context.api('auth', '/register'),
    {message: 'Password should have at least 8 characters. Name: Field required', status: 422});
});

test('an authentication outage keeps the session', async () => {
  const {context, storage} = loadApp(503, {detail: 'Authentication service unavailable'});
  await assert.rejects(context.api('exam', '/exams'), {message: 'Authentication service unavailable', status: 503});
  assert.equal(storage.get('p12_token'), 'saved-token');
});

test('a rejected token ends the session', async () => {
  const {context, storage} = loadApp(401, {detail: 'Invalid or expired token'});
  await assert.rejects(context.api('exam', '/exams'), {status: 401});
  assert.equal(storage.has('p12_token'), false);
});

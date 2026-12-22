const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

test('out-of-order responses cannot replace the current exam, UTC date or PDF', async () => {
  const fields = new Map();
  const document = {
    getElementById(id) { return fields.get(id); },
    createElement() { return {click() {}}; }
  };
  const app = {
    set innerHTML(value) {
      this.html = value;
      for (const id of ['report-exam', 'report-from', 'report-to', 'report-reset', 'export']) fields.set(id, {});
    }
  };
  const window = {};
  vm.runInNewContext(fs.readFileSync('web/reports.js', 'utf8'),
    {window, document, URLSearchParams, URL, Date, setTimeout: fn => fn()});
  const pending = new Map();
  const downloads = [];
  const options = {
    app, state: {view:'reports', user:{role:'student'}}, heading: () => '', esc: String,
    toast: assert.fail,
    api(service, path) {
      if (service === 'exam') return [{id:1, title:'First'}, {id:2, title:'Second'}];
      if (path.startsWith('/export.pdf')) { downloads.push(path); return new Blob(); }
      if (path === '/results') return [];
      return new Promise(resolve => pending.set(path, resolve));
    }
  };
  await window.renderReportsPage(options);
  const change = id => fields.get('report-exam').onchange({target:{value:String(id)}});
  change(1);
  change(2);
  assert.equal(fields.get('export').disabled, true);
  for (const id of [2, 1]) {
    pending.get('/results?exam_id=' + id)([{exam_title:'Exam ' + id, submitted_at:'2026-12-16T01:30:00+03:00', percent:100}]);
    await new Promise(setImmediate);
  }
  assert.match(app.html, /value="2" selected/);
  assert.match(app.html, /<td>Exam 2<\/td>/);
  assert.doesNotMatch(app.html, /<td>Exam 1<\/td>/);
  assert.match(app.html, /2026-12-15 22:30/);
  await fields.get('export').onclick();
  assert.deepEqual(downloads, ['/export.pdf?exam_id=2']);
});

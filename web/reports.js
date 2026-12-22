/* Report management UI: filters, score distribution, difficulty and PDF export. */
let reportRequest = 0;
window.renderReportsPage = async function ({api, state, app, heading, esc, date, toast}) {
  const request = ++reportRequest;
  const user = state.user;
  const current = () => request === reportRequest && state.view === 'reports' && state.user === user;
  const instructor = state.user.role === 'instructor';
  const selected = state.reportFilters || (state.reportFilters = {exam_id:'', from_date:'', to_date:''});
  const filters = {...selected};
  if (filters.from_date && filters.to_date && filters.from_date > filters.to_date) {
    filters.to_date = filters.from_date;
    toast('End date adjusted to match the start date.');
  }
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value) params.set(key, value);
  const suffix = params.size ? '?' + params.toString() : '';
  const oldExport = document.getElementById('export');
  if (oldExport) oldExport.disabled = true;
  let data, exams;
  try {
    [data, exams] = await Promise.all([
      api('reports', instructor ? '/summary' + suffix : '/results' + suffix),
      api('exam', '/exams')
    ]);
  } catch (error) {
    if (!current()) return;
    throw error;
  }
  if (!current()) return;
  Object.assign(selected, filters);
  const rows = instructor ? data.results : data;
  const mean = rows.length ? (rows.reduce((sum, row) => sum + row.percent, 0) / rows.length).toFixed(1) : '0.0';
  const filtersHtml = `<div class="card report-filters">
    <div class="report-filter"><label for="report-exam">Exam</label><select id="report-exam"><option value="">All exams</option>${exams.map(exam => `<option value="${exam.id}" ${String(exam.id) === filters.exam_id ? 'selected' : ''}>${esc(exam.title)}</option>`).join('')}</select></div>
    <div class="report-filter"><label for="report-from">From (UTC)</label><input id="report-from" type="date" value="${esc(filters.from_date)}"></div>
    <div class="report-filter"><label for="report-to">Through (UTC)</label><input id="report-to" type="date" value="${esc(filters.to_date)}"></div>
    <button class="secondary report-reset" id="report-reset">Clear filters</button>
  </div>`;
  const metrics = `<div class="grid report-metrics">
    <div class="card metric"><div class="metric-icon">▥</div><div class="value">${rows.length}</div><div class="label">${instructor ? 'Submitted attempts' : 'Completed exams'}</div></div>
    <div class="card metric"><div class="metric-icon">◉</div><div class="value">${instructor ? data.average_percent : mean}%</div><div class="label">Average score</div></div>
    <div class="card metric"><div class="metric-icon">✓</div><div class="value">${instructor ? data.pass_rate : rows.length ? Math.round(100 * rows.filter(row => row.passed).length / rows.length) : 0}%</div><div class="label">Pass rate</div></div>
  </div>`;
  const distribution = instructor ? `<div class="card viz-card"><div class="viz-heading"><div><div class="eyebrow">SCORE SPREAD</div><h2>Score distribution</h2></div><span class="muted">${data.attempts} attempts</span></div>
    ${data.score_bands.map(band => `<div class="distribution-row"><span>${esc(band.label)}</span><div class="viz-bar"><span style="width:${band.share}%"></span></div><strong>${band.count}</strong></div>`).join('')}
    <p class="report-stat-note">Each bar shows the share of submitted attempts in that score range.</p></div>` : '';
  const topics = instructor ? `<div class="card viz-card"><div class="viz-heading"><div><div class="eyebrow">TOPIC ANALYSIS</div><h2>Correct by topic</h2></div><span class="muted">${data.topics.length} topics</span></div>
    ${data.topics.length ? data.topics.map(topic => `<div class="topic-row"><div class="topic-label"><strong>${esc(topic.topic)}</strong><small>${topic.responses} responses</small></div><div class="viz-bar"><span class="${topic.success_rate < 50 ? 'low' : ''}" style="width:${topic.success_rate}%"></span></div><strong>${topic.success_rate}%</strong></div>`).join('') : '<div class="empty">Topic analysis appears after a submission.</div>'}</div>` : '';
  const questions = instructor ? `<div class="section-title"><h2>Question difficulty</h2><span class="muted" style="font-size:12px">Lower success rate may signal a harder question</span></div><div class="card">${data.questions.length ? data.questions.map(q => `<div class="question-analysis-row"><div><strong>Question #${q.question_id}</strong><small>${esc(q.topic)} · ${q.attempts} responses</small></div><div class="viz-bar"><span class="${q.success_rate < 50 ? 'low' : ''}" style="width:${q.success_rate}%"></span></div><strong>${q.success_rate}%</strong></div>`).join('') : '<div class="empty">No question outcomes match these filters.</div>'}</div>` : '';
  const history = `<div class="section-title"><h2>Result history</h2><span class="muted" style="font-size:12px">${rows.length} ${rows.length === 1 ? 'result' : 'results'}</span></div><div class="card table-wrap"><table class="data-table"><thead><tr><th>Exam</th>${instructor ? '<th>Student</th>' : ''}<th>Score</th><th>Percent</th><th>Outcome</th><th>Submitted (UTC)</th></tr></thead><tbody>${rows.map(row => `<tr><td>${esc(row.exam_title)}</td>${instructor ? `<td>Student #${row.student_id}</td>` : ''}<td>${row.score}/${row.total}</td><td>${row.percent}%</td><td><span class="pill ${row.passed ? 'open' : 'closed'}">${row.passed ? 'PASS' : 'FAIL'}</span></td><td>${new Date(row.submitted_at).toISOString().slice(0, 16).replace('T', ' ')}</td></tr>`).join('') || `<tr><td colspan="${instructor ? 6 : 5}" class="empty">No results match these filters.</td></tr>`}</tbody></table></div>`;
  app.innerHTML = heading('PERFORMANCE', instructor ? 'Results & analysis' : 'My results',
    instructor ? 'Review scores and question quality across your exams.' : 'Review your completed exams and download your record.',
    '<button class="secondary" id="export">↓ Export PDF</button>') + filtersHtml + metrics +
    (instructor ? `<div class="report-visual-grid">${distribution}${topics}</div>` : '') + questions + history;

  const reload = () => window.renderReportsPage({api, state, app, heading, esc, date, toast}).catch(error => toast(error.message));
  document.getElementById('report-exam').onchange = event => {selected.exam_id = event.target.value; reload();};
  document.getElementById('report-from').onchange = event => {selected.from_date = event.target.value; reload();};
  document.getElementById('report-to').onchange = event => {selected.to_date = event.target.value; reload();};
  document.getElementById('report-reset').onclick = () => {selected.exam_id = ''; selected.from_date = ''; selected.to_date = ''; reload();};
  document.getElementById('export').onclick = async () => {
    if (!current()) return;
    try {
      const blob = await api('reports', '/export.pdf' + suffix);
      if (!current()) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'examflow-results.pdf';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) { toast(error.message); }
  };
};

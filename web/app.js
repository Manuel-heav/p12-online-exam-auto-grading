const state = {token:localStorage.getItem('p12_token'),user:JSON.parse(localStorage.getItem('p12_user')||'null'),view:'dashboard',attempt:null,saveTimer:null,clock:null};
let questionTopicFilter = '';
const app=document.getElementById('app');
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const date=value=>new Date(value).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'});
const relativeStatus=exam=>{let now=Date.now();return now<Date.parse(exam.starts_at)?'upcoming':now>=Date.parse(exam.ends_at)?'closed':'open'};
function toast(message){let el=document.getElementById('toast');el.textContent=message;el.classList.add('show');setTimeout(()=>el.classList.remove('show'),3500)}
function errorMessage(detail) {
  if (typeof detail === 'string') return detail;
  if (!Array.isArray(detail) || !detail.length) return 'Request failed';
  return detail.map(({loc = [], msg = 'is invalid'}) => {
    const field = loc.filter(part => typeof part === 'string' && part !== 'body').pop();
    if (!field) return msg;
    const label = field[0].toUpperCase() + field.slice(1).replaceAll('_', ' ');
    return msg.startsWith('String ') ? `${label} ${msg.slice(7)}` : `${label}: ${msg}`;
  }).join('. ');
}
async function api(service,path,options={}){let headers={'Content-Type':'application/json',...(state.token?{Authorization:`Bearer ${state.token}`}:{})};let response=await fetch(`/api/${service}${path}`,{...options,headers:{...headers,...options.headers}});if(!response.ok){let detail='Request failed';try{detail=(await response.json()).detail||detail}catch{}if(response.status===401&&state.user){clearSession();renderAuth('login');toast('Session expired. Please sign in.')}let error=Error(errorMessage(detail));error.status=response.status;throw error}return response.headers.get('content-type')?.includes('json')?response.json():response.blob()}
function clearSession(){state.reportFilters=null;state.token=null;state.user=null;state.attempt=null;localStorage.removeItem('p12_token');localStorage.removeItem('p12_user')}
function nav(){let items=state.user?(state.user.role==='instructor'?[['dashboard','⌂','Overview'],['questions','▤','Question bank'],['exams','▣','Exams'],['reports','▥','Reports'],['notifications','♧','Notifications']]:[['dashboard','⌂','Overview'],['exams','▣','Available exams'],['reports','▥','My results'],['notifications','♧','Notifications']]):[['login','⌂','Sign in']];if(state.user)items.push(['logout','↪','Sign out']);document.getElementById('nav').innerHTML=items.map(([id,icon,label])=>`<button class="nav-link ${state.view===id?'active':''}" data-view="${id}"><span class="nav-icon">${icon}</span><span>${label}</span></button>`).join('');document.getElementById('user-name').textContent=state.user?.name||'Guest';document.getElementById('user-role').textContent=state.user?.role||'Sign in to continue';document.getElementById('avatar').textContent=(state.user?.name||'?')[0].toUpperCase();document.getElementById('logout').hidden=!state.user;document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>b.dataset.view==='logout'?(clearSession(),show('login')):show(b.dataset.view))}
function heading(kicker,title,sub,action=''){return `<div class="heading-row"><div><div class="eyebrow">${kicker}</div><h1>${title}</h1><p class="subtitle">${sub}</p></div>${action}</div>`}
function examItem(e,button=true,attempt=null){let status=relativeStatus(e);return `<div class="exam-item"><div class="exam-symbol">▣</div><div class="exam-main"><strong>${esc(e.title)}</strong><small>${date(e.starts_at)} · ${e.question_count} questions · ${e.duration_minutes} min</small></div><span class="pill ${status}">${status.toUpperCase()}</span>${attempt?`<button class="secondary" data-resume="${attempt.id}">${attempt.submitted_at?'Review':'Resume'} →</button>`:button&&state.user.role==='student'?`<button class="secondary" data-start="${e.id}" ${status!=='open'?'disabled':''}>Start →</button>`:''}</div>`}
function bindStarts(){document.querySelectorAll('[data-start]').forEach(b=>b.onclick=()=>startExam(+b.dataset.start))}
async function show(view){clearInterval(state.clock);state.view=view;nav();try{if(!state.user){renderAuth(view==='register'?'register':'login');return}if(view==='dashboard')await dashboard();else if(view==='questions')await questions();else if(view==='exams')await exams();else if(view==='create-exam')await createExamForm();else if(view==='attempt')await attemptPage();else if(view==='reports')await reports();else if(view==='notifications')await notifications();else await dashboard()}catch(e){if(!state.user)return;app.innerHTML=`<div class="card">${esc(e.message)}</div>`;toast(e.message)}}
function renderAuth(mode){state.view=mode;nav();app.innerHTML=`<div class="auth-layout"><div class="eyebrow">WELCOME TO EXAMFLOW</div><h1>${mode==='register'?'Create your account':'Sign in to continue'}</h1><p class="subtitle" style="margin-bottom:25px">A focused place to create, take, and grade exams.</p><div class="card"><div class="auth-tabs"><button class="${mode==='login'?'active':''}" id="login-tab">Sign in</button><button class="${mode==='register'?'active':''}" id="register-tab">Student registration</button></div><form id="auth-form">${mode==='register'?'<div class="field"><label>Full name</label><input name="name" required minlength="2" placeholder="Your name"></div>':''}<div class="field"><label>Email address</label><input name="email" type="email" required placeholder="you@example.com"></div><div class="field"><label>Password</label><input name="password" type="password" required minlength="8" placeholder="At least 8 characters"></div><button class="primary" style="width:100%;justify-content:center">${mode==='register'?'Create account':'Sign in'} →</button></form></div></div>`;document.getElementById('login-tab').onclick=()=>renderAuth('login');document.getElementById('register-tab').onclick=()=>renderAuth('register');document.getElementById('auth-form').onsubmit=async e=>{e.preventDefault();const submitButton = e.target.querySelector('button[type="submit"], button.primary'); submitButton.disabled = true;let data=Object.fromEntries(new FormData(e.target));try{if(mode==='register'){await api('auth','/register',{method:'POST',body:JSON.stringify(data)});toast('Account created. Sign in.');renderAuth('login')}else{let result=await api('auth','/login',{method:'POST',body:JSON.stringify(data)});state.token=result.access_token;state.user=result.user;localStorage.setItem('p12_token',state.token);localStorage.setItem('p12_user',JSON.stringify(state.user));show('dashboard')}}catch(error) { toast(error.message); } finally { submitButton.disabled = false; }}}
async function dashboard(){let [exams,results,notices]=await Promise.all([api('exam','/exams'),api('reports','/results'),api('notifications','/notifications')]);let instructor=state.user.role==='instructor';app.innerHTML=`${heading('OVERVIEW',`Good to see you, ${esc(state.user.name.split(' ')[0])}.`,instructor?'Manage your assessments and monitor performance.':'Your exams and results in one place.')}${instructor?'<div class="hero"><div><div class="eyebrow" style="color:#aab9ff">INSTRUCTOR WORKSPACE</div><h2>Build a better assessment</h2><p>Create questions, schedule a timed exam, and let automatic grading handle the results.</p></div><button class="primary" id="hero-create">Create an exam →</button></div>':''}<div class="grid"><div class="card metric"><div class="metric-icon">▣</div><div class="value">${exams.length}</div><div class="label">${instructor?'Exams created':'Available exams'}</div></div><div class="card metric"><div class="metric-icon">▥</div><div class="value">${results.length}</div><div class="label">${instructor?'Submitted attempts':'Completed exams'}</div></div><div class="card metric"><div class="metric-icon">♧</div><div class="value">${notices.filter(n=>!n.read).length}</div><div class="label">Unread notifications</div></div></div><div class="section-title"><h2>${instructor?'Recent exams':'Available exams'}</h2><button class="text-link" id="all-exams">View all →</button></div><div class="card"><div class="exam-list">${exams.length?exams.slice(0,5).map(e=>examItem(e)).join(''):'<div class="empty">No exams yet. Instructors can create questions and publish an exam.</div>'}</div></div>`;document.getElementById('all-exams').onclick=()=>show('exams');if(instructor)document.getElementById('hero-create').onclick=()=>show('create-exam');bindStarts()}
async function questions() {
  if (state.user?.role !== 'instructor') return show('dashboard');
  const token = state.token;
  const selectedTopic = questionTopicFilter;
  const allRows = await api('bank', '/questions');
  const topics = [...new Set(allRows.map(question => question.topic))].sort();
  const activeTopic = topics.includes(selectedTopic) ? selectedTopic : '';
  const rows = activeTopic
    ? await api('bank', `/questions?topic=${encodeURIComponent(activeTopic)}`)
    : allRows;
  if (state.view !== 'questions' || token !== state.token || selectedTopic !== questionTopicFilter) return;
  questionTopicFilter = activeTopic;

  const topicFilter = `<div class="field" style="margin:0"><label for="topic-filter">Topic</label>
    <select id="topic-filter">
      <option value="">All topics</option>
      ${topics.map(topic => `<option value="${esc(topic)}" ${topic === activeTopic ? 'selected' : ''}>${esc(topic)}</option>`).join('')}
    </select>
  </div>`;
  const items = rows.map(question => `
    <div class="exam-item">
      <div class="exam-main">
        <strong>${esc(question.prompt)}</strong>
        <small>${esc(question.topic)} · ${question.options.length} choices · Answer: ${esc(question.options[question.correct_index])}</small>
      </div>
      <button class="secondary" data-edit="${question.id}">Edit</button>
      <button class="secondary" data-archive="${question.id}">Archive</button>
    </div>`).join('');
  app.innerHTML = `
    ${heading('QUESTION BANK', 'Manage questions', 'Build reusable objective questions for your exams.', topicFilter)}
    <div class="two-col" style="align-items:start">
      <div class="card">
        <h2>Question library <span class="muted" style="font:12px DM Sans">(${rows.length})</span></h2>
        ${items || '<div class="empty">No questions yet. Add your first one.</div>'}
      </div>
      <div class="card">
        <h2 id="question-form-title">Add a question</h2>
        <form id="question-form">
          <div class="field"><label for="question-topic">Topic</label><input id="question-topic" name="topic" required minlength="2" maxlength="80" placeholder="e.g. Components"></div>
          <div class="field"><label for="question-prompt">Question prompt</label><textarea id="question-prompt" name="prompt" rows="3" required minlength="5" maxlength="1000" placeholder="What is a provided interface?"></textarea></div>
          <div class="field">
            <label>Answer options · select the correct one</label>
            <div id="question-options"></div>
          </div>
          <p id="question-edit-note" class="muted" hidden>Published questions are locked. Create a new question to change the prompt, options or answer key.</p>
          <button class="primary">Save question →</button>
          <button type="button" class="secondary" id="cancel-question-edit" style="display:none">Cancel edit</button>
        </form>
      </div>
    </div>`;

  const form = document.getElementById('question-form');
  const formTitle = document.getElementById('question-form-title');
  const options = document.getElementById('question-options');
  const editNote = document.getElementById('question-edit-note');
  const cancelEdit = document.getElementById('cancel-question-edit');
  const saveButton = form.querySelector('button.primary');

  function fillForm(question) {
    const choices = question?.options ?? ['', '', '', ''];
    const answer = question?.correct_index ?? 0;
    form.elements.topic.value = question?.topic ?? '';
    form.elements.prompt.value = question?.prompt ?? '';
    options.innerHTML = choices.map((option, index) => `
      <div class="option-row">
        <input type="radio" name="correct" value="${index}" aria-label="Mark option ${index + 1} correct" ${index === answer ? 'checked' : ''}>
        <input name="option" type="text" required aria-label="Option ${index + 1}" placeholder="Option ${index + 1}" value="${esc(option)}">
      </div>`).join('');
    if (question) form.dataset.editId = question.id;
    else delete form.dataset.editId;
    formTitle.textContent = question ? 'Edit question' : 'Add a question';
    saveButton.textContent = question ? 'Update question →' : 'Save question →';
    editNote.hidden = !question;
    cancelEdit.style.display = question ? '' : 'none';
  }

  fillForm();
  cancelEdit.onclick = () => { if (!saveButton.disabled) fillForm(); };
  document.getElementById('topic-filter').onchange = async event => {
    questionTopicFilter = event.target.value;
    try { await questions(); } catch (error) { toast(error.message); }
  };

  form.onsubmit = async event => {
    event.preventDefault();
    if (saveButton.disabled) return;
    const fields = new FormData(form);
    const payload = {
      topic: fields.get('topic'),
      prompt: fields.get('prompt'),
      options: fields.getAll('option'),
      correct_index: Number(fields.get('correct'))
    };
    const id = form.dataset.editId;
    saveButton.disabled = true;
    try {
      await api('bank', id ? `/questions/${id}` : '/questions', {
        method: id ? 'PUT' : 'POST',
        body: JSON.stringify(payload)
      });
      toast(id ? 'Question updated' : 'Question saved');
      if (form.isConnected) await questions();
    } catch (error) {
      toast(error.message);
    } finally {
      saveButton.disabled = false;
    }
  };

  app.querySelectorAll('[data-edit]').forEach(button => button.onclick = () => {
    if (saveButton.disabled) return;
    fillForm(rows.find(question => question.id === Number(button.dataset.edit)));
    form.elements.topic.focus();
  });
  app.querySelectorAll('[data-archive]').forEach(button => button.onclick = async () => {
    if (!confirm('Archive this question? Existing exam history will remain available.')) return;
    button.disabled = true;
    try {
      await api('bank', `/questions/${button.dataset.archive}/archive`, {method: 'POST'});
      toast('Question archived');
      if (button.isConnected) await questions();
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false;
    }
  });
}
async function exams(){let rows=await api('exam','/exams');let instructor=state.user.role==='instructor';let attempts=instructor?[]:await api('exam','/my-attempts');let map=Object.fromEntries(attempts.map(a=>[a.exam_id,a]));app.innerHTML=`${heading('ASSESSMENTS',instructor?'Your exams':'Available exams',instructor?'Schedule and track your assessments.':'Start an open exam when you are ready.',instructor?'<button class="primary" id="new-exam">+ Create exam</button>':'')}<div class="card"><div class="exam-list">${rows.length?rows.map(e=>examItem(e,true,map[e.id])).join(''):'<div class="empty">No exams have been scheduled.</div>'}</div></div>`;if(instructor)document.getElementById('new-exam').onclick=()=>show('create-exam');bindStarts();document.querySelectorAll('[data-resume]').forEach(b=>b.onclick=async()=>{try{state.attempt=await api('exam',`/attempts/${b.dataset.resume}`);show('attempt')}catch(e){toast(e.message)}})}
async function createExamForm(){if(state.user.role!=='instructor')return show('dashboard');let questions=await api('bank','/questions');let now=new Date(),later=new Date(now.getTime()+3600000);let local=d=>new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);app.innerHTML=`${heading('ASSESSMENTS','Create an exam','Choose questions and set the time window.')}<div class="card form-card"><form id="exam-form"><div class="field"><label>Exam title</label><input name="title" required minlength="3" placeholder="Software Component Design Quiz"></div><div class="form-row"><div class="field"><label>Opens at</label><input type="datetime-local" name="starts_at" required value="${local(now)}"></div><div class="field"><label>Closes at</label><input type="datetime-local" name="ends_at" required value="${local(later)}"></div></div><div class="form-row"><div class="field"><label>Time limit (minutes)</label><input type="number" name="duration_minutes" min="1" max="180" value="30" required></div><div class="field"><label>Pass mark (%)</label><input type="number" name="pass_percent" min="0" max="100" value="50" required></div></div><div class="field"><label>Select questions</label><div class="question-pick">${questions.length?questions.map(q=>`<label><input type="checkbox" name="question" value="${q.id}"><span>${esc(q.prompt)}</span></label>`).join(''):'<p class="muted">Create questions in the Question bank first.</p>'}</div></div><button class="primary" ${questions.length?'':'disabled'}>Publish exam →</button></form></div>`;document.getElementById('exam-form').onsubmit=async e=>{e.preventDefault();let f=new FormData(e.target);let ids=f.getAll('question').map(Number);if(!ids.length)return toast('Select at least one question');try{await api('exam','/exams',{method:'POST',body:JSON.stringify({title:f.get('title'),starts_at:new Date(f.get('starts_at')).toISOString(),ends_at:new Date(f.get('ends_at')).toISOString(),duration_minutes:+f.get('duration_minutes'),pass_percent:+f.get('pass_percent'),question_ids:ids})});toast('Exam published');show('exams')}catch(err){toast(err.message)}}}
async function startExam(id){try{state.attempt=await api('exam',`/exams/${id}/start`,{method:'POST'});show('attempt')}catch(e){toast(e.message)}}
async function saveAttempt(silent=false) {
  const attempt = state.attempt;
  if (!attempt || attempt.submitted) return false;
  const answers = {};
  document.querySelectorAll('input[name^="q-"]:checked').forEach(input => {
    answers[input.name.slice(2)] = Number(input.value);
  });
  const status = document.getElementById('save-state');
  try {
    const result = await api('exam', `/attempts/${attempt.attempt_id}/answers`,
      {method:'PUT', body:JSON.stringify({answers})});
    attempt.answers = answers;
    if (status) status.textContent = `Saved at ${new Date(result.saved_at).toLocaleTimeString()}`;
    if (!silent) toast('Answers saved');
    return true;
  } catch (error) {
    if (status) status.textContent = `Save failed. ${error.message}`;
    if (!silent) toast(error.message);
    return false;
  }
}
async function attemptPage() {
  const a = state.attempt;
  if (!a) return show('exams');
  app.innerHTML = `${heading('EXAM IN PROGRESS', esc(a.exam.title),
    `${a.questions.length} questions · ${a.exam.duration_minutes} minute limit`)}
    <div class="exam-toolbar">
      <span class="save-state" id="save-state" role="status">${a.expired
        ? 'Time is up. Submit your saved answers.'
        : 'Answers save automatically when you select an option.'}</span>
      <div class="timer-box" id="timer">--:--</div>
    </div>
    ${a.submitted ? `<div class="card">
      <h2>Exam complete</h2>
      <p>Score: ${a.result.score}/${a.result.total} (${a.result.percent}%)</p>
      <button class="primary" id="results-link">View results</button>
    </div>` : a.questions.map((q, i) => `<div class="card question-card">
      <div class="question-number">QUESTION ${i+1} OF ${a.questions.length} · ${esc(q.topic)}</div>
      <h3>${esc(q.prompt)}</h3>
      ${q.options.map((option, j) => `<label class="answer">
        <input type="radio" name="q-${q.id}" value="${j}" ${a.answers[String(q.id)] === j ? 'checked' : ''}>
        <span>${esc(option)}</span>
      </label>`).join('')}
    </div>`).join('') + `<div class="exam-toolbar">
      <span class="save-state">Deadline ${date(a.deadline_at)}</span>
      <button class="primary" id="submit-exam">Submit exam →</button>
    </div>`}`;
  if (a.submitted) {
    document.getElementById('results-link').onclick = () => show('reports');
    return;
  }

  const inputs = document.querySelectorAll('.answer input');
  const submit = document.getElementById('submit-exam');
  const isCurrentAttempt = () => state.attempt === a && state.view === 'attempt';
  let pendingSave = Promise.resolve();
  const queueSave = () => {
    pendingSave = pendingSave.then(() => isCurrentAttempt() && saveAttempt(true));
    return pendingSave;
  };
  inputs.forEach(input => input.onchange = () => {
    clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(queueSave, 350);
  });
  submit.onclick = async () => {
    clearTimeout(state.saveTimer);
    submit.disabled = true;
    inputs.forEach(input => input.disabled = true);
    try {
      const saved = await queueSave();
      if (!isCurrentAttempt()) return;
      if (!saved && !a.expired) {
        // The server may already have recorded a grade even if delivery failed.
        const latest = await api('exam', `/attempts/${a.attempt_id}`).catch(() => null);
        if (!isCurrentAttempt()) return;
        if (!latest?.expired && !latest?.submitted) {
          toast('Save failed. Retry before submitting.');
          return;
        }
      }
      const result = await api('exam', `/attempts/${a.attempt_id}/submit`, {method:'POST'});
      a.submitted = true;
      a.result = result;
      if (isCurrentAttempt()) {
        toast(`Graded: ${result.percent}%`);
        show('reports');
      }
    } catch (error) {
      if (isCurrentAttempt()) toast(error.message);
    } finally {
      submit.disabled = false;
      inputs.forEach(input => input.disabled = false);
    }
  };

  const tick = () => {
    const seconds = a.expired ? 0 : Math.max(0, Math.ceil((Date.parse(a.deadline_at) - Date.now()) / 1000));
    const timer = document.getElementById('timer');
    if (!timer) return;
    timer.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
    timer.classList.toggle('urgent', seconds < 120);
    if (seconds === 0) {
      clearInterval(state.clock);
      toast('Time is up. Submit to see your grade.');
    }
  };
  state.clock = setInterval(tick, 1000);
  tick();
}
async function reports(){return window.renderReportsPage({api,state,app,heading,esc,date,toast})}
async function notifications() {
  const token = state.token;
  const isCurrentView = () => state.view === 'notifications' && state.token === token;
  let rows;
  try {
    rows = await api('notifications', '/notifications');
  } catch (error) {
    if (isCurrentView()) throw error;
    return;
  }
  if (!isCurrentView()) return;

  let unread = rows.filter(notice => !notice.read).length;
  const unreadLabel = () => `${unread} unread in this list`;
  app.innerHTML = `${heading('UPDATES', 'Notifications',
    '<span data-unread-count role="status"></span>')}
    <div class="card">${rows.map(notice => `
      <div class="notice">
        <strong>${esc(notice.title)}</strong>
        <small>${esc(notice.message)} · ${date(notice.created_at)}</small>
        <div style="margin-top:8px">${notice.read
          ? '<span class="pill">Read</span>'
          : `<button type="button" class="secondary" style="min-height:44px" data-read="${notice.id}">Mark read</button>`}
        </div>
      </div>`).join('') || '<div class="empty">No notifications yet.</div>'}</div>`;

  const count = app.querySelector('[data-unread-count]');
  count.textContent = unreadLabel();
  app.querySelectorAll('[data-read]').forEach(button => {
    button.onclick = async () => {
      if (button.getAttribute('aria-disabled') === 'true') return;
      button.setAttribute('aria-disabled', 'true');
      button.textContent = 'Marking…';
      const isVisible = () => isCurrentView() && app.contains(button);
      try {
        const {updated} = await api('notifications', `/notifications/${button.dataset.read}/read`, {method:'POST'});
        if (!isVisible()) return;
        if (!updated) throw Error('This notification is no longer available.');

        unread -= 1;
        count.textContent = unreadLabel();
        const read = document.createElement('span');
        read.className = 'pill';
        read.textContent = 'Read';
        read.tabIndex = -1;
        const restoreFocus = document.activeElement === button;
        button.replaceWith(read);
        if (restoreFocus) read.focus();
      } catch (error) {
        if (!isVisible()) return;
        button.removeAttribute('aria-disabled');
        button.textContent = 'Mark read';
        toast(error.message);
      }
    };
  });
}
document.getElementById('logout').onclick=()=>{clearSession();show('login')};
show(state.user?'dashboard':'login');

function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  window.scrollTo(0, 0);
}

function show(id) { document.getElementById(id).classList.remove('hidden'); }
function hide(id) { document.getElementById(id).classList.add('hidden'); }

async function analyze() {
  const resume = document.getElementById('resume').value.trim();
  const jd = document.getElementById('jd').value.trim();
  if (!resume) return alert('Please paste your resume.');
  if (!jd) return alert('Please paste the job description.');

  hide('empty'); hide('result'); show('loading');
  document.getElementById('btnText').textContent = 'Analyzing…';

  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resume_text: resume, job_description: jd })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed');
    renderResult(data);
  } catch (e) {
    alert(e.message);
    hide('loading'); show('empty');
  } finally {
    document.getElementById('btnText').textContent = 'Analyze Resume';
  }
}

function renderResult(r) {
  hide('loading'); show('result');

  // animate ring
  const circumference = 2 * Math.PI * 78;
  const offset = circumference - (r.score / 100) * circumference;
  const ring = document.getElementById('ringFg');
  ring.setAttribute('stroke-dasharray', circumference);
  ring.setAttribute('stroke-dashoffset', circumference);
  requestAnimationFrame(() => ring.setAttribute('stroke-dashoffset', offset));

  // color
  const color = r.score >= 75 ? '#16a34a' : r.score >= 50 ? '#f59e0b' : '#ef4444';
  ring.setAttribute('stroke', color);

  // animated number
  let n = 0;
  const target = r.score;
  const step = Math.max(1, Math.round(target / 40));
  const t = setInterval(() => {
    n = Math.min(target, n + step);
    document.getElementById('scoreNum').textContent = n;
    if (n >= target) clearInterval(t);
  }, 25);

  const label = r.score >= 75 ? 'Excellent fit' : r.score >= 50 ? 'Decent fit' : 'Needs work';
  const lbl = document.getElementById('scoreLabel');
  lbl.textContent = label;
  lbl.style.background = color + '1a';
  lbl.style.color = color;

  fillList('strengths', r.strengths);
  fillList('missing', r.missing_skills);
  fillList('suggestions', r.suggestions);
}

function fillList(id, items) {
  const ul = document.getElementById(id);
  ul.innerHTML = '';
  (items || []).forEach(x => {
    const li = document.createElement('li');
    li.textContent = x;
    ul.appendChild(li);
  });
}

async function loadHistory() {
  const wrap = document.getElementById('history');
  wrap.classList.toggle('hidden');
  if (wrap.classList.contains('hidden')) return;
  const res = await fetch('/api/history');
  const data = await res.json();
  const ul = document.getElementById('historyList');
  ul.innerHTML = '';
  if (!data.length) { ul.innerHTML = '<li class="muted">No analyses yet.</li>'; return; }
  data.forEach(row => {
    const li = document.createElement('li');
    const d = new Date(row.created_at + 'Z').toLocaleString();
    li.innerHTML = `<span>#${row.id} — ${d}</span><strong>${row.score}/100</strong>`;
    ul.appendChild(li);
  });
}

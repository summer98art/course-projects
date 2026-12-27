// 图书馆智能助手 —— 前端交互逻辑（原生 JS，无框架依赖）

const API = {
  async health() { return (await fetch('/api/health')).json(); },
  async capabilities() { return (await fetch('/api/capabilities')).json(); },
  async ask(question) {
    const resp = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    return resp.json();
  }
};

const messagesEl = document.getElementById('messages');
const inputEl = document.getElementById('questionInput');
const sendBtn = document.getElementById('sendBtn');
const statusText = document.getElementById('statusText');
const capList = document.getElementById('capList');
const quickRow = document.getElementById('quickRow');

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function scrollBottom() { messagesEl.scrollTop = messagesEl.scrollHeight; }

function addMessage(role, html) {
  const div = document.createElement('div');
  div.className = 'msg ' + role;
  const avatar = role === 'user' ? '👤' : '🤖';
  div.innerHTML = `<div class="avatar">${avatar}</div><div class="msg-body">${html}</div>`;
  messagesEl.appendChild(div);
  scrollBottom();
  return div;
}

function renderResult(r) {
  if (!r.ok) {
    addMessage('bot', `<div class="bubble">${escapeHtml(r.answer || r.error || '抱歉，未能完成查询。')}</div>`);
    return;
  }
  let html = `<div class="bubble">`;
  html += `<span class="intent-badge">识别意图：${escapeHtml(r.intent_name)}</span>\n`;
  html += escapeHtml(r.answer);

  // 元信息 chips
  html += `\n<div class="meta-row">`;
  html += `<span class="meta-chip">📊 返回 ${r.row_count} 行</span>`;
  html += `<span class="meta-chip">🗂 涉及表：${r.tables.map(escapeHtml).join(', ')}</span>`;
  html += `</div>`;

  // SQL 折叠
  html += `<div class="sql-box"><div class="sql-toggle" onclick="this.nextElementSibling.classList.toggle('show')">▸ 查看执行的 SQL</div>`;
  html += `<div class="sql-code">${escapeHtml(r.sql)}</div></div>`;

  // 数据表格
  if (r.rows && r.rows.length) {
    const keys = Object.keys(r.rows[0]);
    html += `<div class="data-wrap"><table class="data-table"><thead><tr>`;
    html += keys.map(k => `<th>${escapeHtml(k)}</th>`).join('');
    html += `</tr></thead><tbody>`;
    html += r.rows.map(row => `<tr>${keys.map(k => `<td>${escapeHtml(row[k])}</td>`).join('')}</tr>`).join('');
    html += `</tbody></table></div>`;
  }
  html += `</div>`;
  addMessage('bot', html);
}

async function send(question) {
  question = (question || inputEl.value).trim();
  if (!question) return;
  inputEl.value = '';
  addMessage('user', `<div class="bubble">${escapeHtml(question)}</div>`);
  const thinking = addMessage('bot', `<div class="bubble thinking">正在查询数据库</div>`);
  sendBtn.disabled = true;
  try {
    const r = await API.ask(question);
    thinking.remove();
    renderResult(r);
  } catch (e) {
    thinking.remove();
    addMessage('bot', `<div class="bubble">请求失败：${escapeHtml(e.message)}</div>`);
  } finally {
    sendBtn.disabled = false;
    inputEl.focus();
  }
}

async function init() {
  // 截图模式：禁用淡入动画，保证 headless 截图内容完全显现
  if (new URLSearchParams(location.search).get('static') === '1') {
    document.body.classList.add('no-anim');
  }
  try {
    const h = await API.health();
    statusText.textContent = `服务正常 · ${h.service} v${h.version}`;
  } catch (e) {
    statusText.textContent = '服务连接失败';
  }
  const caps = await API.capabilities();
  caps.capabilities.forEach(c => {
    const d = document.createElement('div');
    d.className = 'cap-item';
    d.textContent = c.name;
    d.title = c.example;
    d.onclick = () => send(c.example);
    capList.appendChild(d);
  });
  caps.capabilities.slice(0, 4).forEach(c => {
    const b = document.createElement('div');
    b.className = 'quick-chip';
    b.textContent = c.example;
    b.onclick = () => send(c.example);
    quickRow.appendChild(b);
  });

  // 支持 URL 参数自动提问，便于生成演示截图：?q=问题&sql=1
  const params = new URLSearchParams(location.search);
  const q = params.get('q');
  if (q) {
    setTimeout(async () => {
      await send(decodeURIComponent(q));
      if (params.get('sql') === '1') {
        const code = document.querySelector('.sql-code');
        if (code) code.classList.add('show');
        scrollBottom();
      }
    }, 400);
  }
}

sendBtn.onclick = () => send();
inputEl.onkeydown = e => { if (e.key === 'Enter') send(); };
document.getElementById('clearBtn').onclick = () => {
  messagesEl.innerHTML = `<div class="welcome"><div class="welcome-icon">🤖</div>
    <div class="welcome-title">你好，我是图书馆智能助手</div>
    <div class="welcome-desc">用自然语言提问，我会自动查询数据库并给出答案。<br>试试点击左侧的问题，或在下方输入你的问题。</div></div>`;
};

init();

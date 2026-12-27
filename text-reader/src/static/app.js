/* ================= 阅笺 · 文本阅读器前端 ================= */
const $ = (id) => document.getElementById(id);

const state = {
  books: [],
  currentBook: null,
  doc: null,
  theme: 'light',
  fontSize: 17,
  lineHeight: 1.9,
  fontFamily: 'sans',
  pdfPage: 1,
  searchQuery: '',
  searchMatches: [],
  matchIndex: -1,
  lastBookKey: '',
};

const THEMES = ['light', 'sepia', 'dark'];
const THEME_LABEL = { light: '浅色', sepia: '护眼', dark: '夜间' };
const LINE_HEIGHTS = [1.7, 1.9, 2.2];
const FONT_FAMILIES = {
  sans: '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif',
  serif: '"SimSun", "Songti SC", "Noto Serif CJK SC", Georgia, serif',
};

/* ---------------- 通用工具 ---------------- */
async function api(url, opts = {}) {
  const resp = await fetch(url, opts);
  let data = {};
  try { data = await resp.json(); } catch (e) { data = {}; }
  if (!resp.ok) throw new Error(data.error || ('请求失败 HTTP ' + resp.status));
  return data;
}

function postJSON(url, body) {
  return api(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  });
}

let toastTimer = null;
function toast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add('hidden'), 2400);
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

function formatSize(n) {
  if (n < 1024) return n + ' B';
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
  return (n / 1024 / 1024).toFixed(1) + ' MB';
}

function fmtName(fmt) {
  return { txt: 'TXT', md: 'MD', pdf: 'PDF' }[fmt] || fmt.toUpperCase();
}

function loadPrefs() {
  try {
    const p = JSON.parse(localStorage.getItem('text_reader_prefs') || '{}');
    if (THEMES.includes(p.theme)) state.theme = p.theme;
    if (p.fontSize >= 13 && p.fontSize <= 28) state.fontSize = p.fontSize;
    if (LINE_HEIGHTS.includes(p.lineHeight)) state.lineHeight = p.lineHeight;
    if (FONT_FAMILIES[p.fontFamily]) state.fontFamily = p.fontFamily;
    state.lastBookKey = p.lastBookKey || '';
  } catch (e) { /* ignore */ }
}

function savePrefs() {
  localStorage.setItem('text_reader_prefs', JSON.stringify({
    theme: state.theme,
    fontSize: state.fontSize,
    lineHeight: state.lineHeight,
    fontFamily: state.fontFamily,
    lastBookKey: state.lastBookKey,
  }));
}

function applyPrefs() {
  document.body.dataset.theme = state.theme;
  const root = document.documentElement.style;
  root.setProperty('--font-size', state.fontSize + 'px');
  root.setProperty('--line-height', String(state.lineHeight));
  root.setProperty('--reader-font', FONT_FAMILIES[state.fontFamily]);
  $('btn-theme').textContent = '主题:' + THEME_LABEL[state.theme];
  $('btn-line-height').textContent = '行距 ' + state.lineHeight;
  $('btn-font-family').textContent = state.fontFamily === 'sans' ? '无衬线' : '衬线';
}

async function persistReadingSettings() {
  if (!state.currentBook) return;
  const settings = {
    theme: state.theme,
    fontSize: state.fontSize,
    lineHeight: state.lineHeight,
    fontFamily: state.fontFamily,
  };
  try { await postJSON('/api/books/' + state.currentBook.id + '/settings', settings); } catch (e) {}
}

function applyBookSettings(settings) {
  if (!settings || !Object.keys(settings).length) return;
  if (THEMES.includes(settings.theme)) state.theme = settings.theme;
  if (settings.fontSize >= 13 && settings.fontSize <= 28) state.fontSize = settings.fontSize;
  if (LINE_HEIGHTS.includes(settings.lineHeight)) state.lineHeight = settings.lineHeight;
  if (FONT_FAMILIES[settings.fontFamily]) state.fontFamily = settings.fontFamily;
  applyPrefs();
}

/* ---------------- 书架 ---------------- */
async function loadBooks() {
  const data = await api('/api/books');
  state.books = data.books || [];
  renderBooks();
  return state.books;
}

function renderBooks() {
  const box = $('book-list');
  if (!state.books.length) {
    box.innerHTML = '<div class="empty-mini">书架还是空的，点击上方导入或载入示例</div>';
    return;
  }
  box.innerHTML = state.books.map((b) => {
    const active = state.currentBook && state.currentBook.id === b.id;
    return `<div class="book-card ${active ? 'active' : ''}" data-id="${b.id}">
      <div class="book-card-head">
        <span class="fmt-badge ${b.format}">${fmtName(b.format)}</span>
        <span class="book-card-title" title="${escapeHtml(b.filename)}">${escapeHtml(b.title)}</span>
        <button class="book-del" data-del="${b.id}" title="删除">×</button>
      </div>
      <div class="book-card-meta">
        <span>${b.word_count} 字</span>
        ${b.format === 'pdf' ? `<span>${b.page_count} 页</span>` : ''}
        <span>进度 ${Math.round(b.progress || 0)}%</span>
      </div>
      <div class="mini-progress"><span style="width:${Math.round(b.progress || 0)}%"></span></div>
    </div>`;
  }).join('');
}

/* ---------------- 打开与渲染文档 ---------------- */
async function openBook(id) {
  clearSearch();
  const data = await api('/api/books/' + id);
  state.currentBook = data.book;
  state.doc = data;
  state.pdfPage = Math.min(Math.max(1, data.book.last_page || 1), data.page_count || 1);
  state.lastBookKey = data.book.filename;
  savePrefs();
  applyBookSettings(data.book.reading_settings);

  $('current-title').textContent = data.book.title;
  $('reader-meta').textContent =
    `${data.book.filename}  ·  ${fmtName(data.format)}  ·  ${data.word_count} 字` +
    (data.format === 'pdf' ? `  ·  ${data.page_count} 页` : '');
  $('pdf-nav').classList.toggle('hidden', data.format !== 'pdf');

  if (data.format === 'pdf') {
    renderPdfPage(state.pdfPage);
  } else {
    $('reader-content').innerHTML = data.content_html || '<p>（文档内容为空）</p>';
    $('reader-scroll').scrollTop = 0;
  }

  renderOutline();
  renderBookmarks();
  renderNotes();
  renderBooks();
  switchTab('outline');
  requestAnimationFrame(() => restorePosition(data.book));
}

function renderPdfPage(page) {
  const data = state.doc;
  if (!data || data.format !== 'pdf') return;
  state.pdfPage = Math.min(Math.max(1, page), data.page_count);
  const text = data.pages[state.pdfPage - 1] || '（本页无文本，可能为扫描版图片）';
  $('reader-content').innerHTML =
    `<div class="pdf-page-wrap"><div class="pdf-page-label">第 ${state.pdfPage} 页 / 共 ${data.page_count} 页</div>` +
    `<div class="pdf-page-text" data-page="${state.pdfPage}">${escapeHtml(text)}</div></div>`;
  $('pdf-page-info').textContent = state.pdfPage + ' / ' + data.page_count;
  $('reader-scroll').scrollTop = 0;
  if (state.searchQuery) highlightInDom(state.searchQuery);
  updateProgress();
}

function restorePosition(book) {
  if (!book) return;
  if (state.doc.format === 'pdf') {
    if (book.last_page > 1) renderPdfPage(book.last_page);
    return;
  }
  if (book.last_position > 0) {
    const paras = $('reader-content').querySelectorAll('[data-offset]');
    for (const p of paras) {
      if (Number(p.dataset.offset) >= book.last_position) {
        p.scrollIntoView({ behavior: 'auto', block: 'start' });
        break;
      }
    }
  }
  updateProgress();
}

/* ---------------- 目录 / 书签 / 笔记 ---------------- */
function renderOutline() {
  const box = $('outline-list');
  const outline = state.doc ? state.doc.outline : [];
  if (!outline.length) {
    box.innerHTML = '<div class="empty-mini">未检测到章节标题</div>';
    return;
  }
  box.innerHTML = outline.map((o, i) => {
    const lv = Math.min(3, o.level || 1);
    return `<div class="outline-item lv${lv}" data-outline="${i}">${escapeHtml(o.title)}</div>`;
  }).join('');
}

function renderBookmarks() {
  const list = state.doc ? state.doc.bookmarks || [] : [];
  const box = $('bookmark-list');
  if (!list.length) {
    box.innerHTML = '<div class="empty-mini">暂无书签</div>';
    return;
  }
  box.innerHTML = list.map((m) =>
    `<div class="list-item" data-bookmark="${m.id}" data-position="${m.position}" data-page="${m.page}">
      <div class="list-item-head">
        <span class="list-item-title">☆ ${escapeHtml(m.label)}</span>
        <button class="del-x" data-del-bm="${m.id}" title="删除">×</button>
      </div>
      <div class="list-item-meta">${state.doc.format === 'pdf' ? '第 ' + m.page + ' 页' : '位置 ' + m.position} · ${m.created_at}</div>
    </div>`).join('');
}

function renderNotes() {
  const list = state.doc ? state.doc.notes || [] : [];
  const box = $('note-list');
  if (!list.length) {
    box.innerHTML = '<div class="empty-mini">暂无笔记</div>';
    return;
  }
  box.innerHTML = list.map((n) =>
    `<div class="list-item" data-note="${n.id}" data-position="${n.position}" data-page="${n.page}">
      <div class="list-item-head">
        <span class="list-item-title">${state.doc.format === 'pdf' ? 'P' + n.page : '位置 ' + n.position}</span>
        <button class="del-x" data-del-note="${n.id}" title="删除">×</button>
      </div>
      <div class="list-item-body">${escapeHtml(n.content)}</div>
      <div class="list-item-meta">${n.updated_at}</div>
    </div>`).join('');
}

function jumpToPosition(position, page) {
  if (!state.doc) return;
  if (state.doc.format === 'pdf') {
    renderPdfPage(page || 1);
    return;
  }
  const paras = $('reader-content').querySelectorAll('[data-offset]');
  let target = null;
  for (const p of paras) {
    if (Number(p.dataset.offset) >= position) { target = p; break; }
  }
  if (!target && paras.length) target = paras[paras.length - 1];
  if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function currentPosition() {
  const scroll = $('reader-scroll');
  if (!state.doc) return { position: 0, progress: 0, snippet: '' };
  if (state.doc.format === 'pdf') {
    const progress = state.pdfPage / state.doc.page_count * 100;
    const text = state.doc.pages[state.pdfPage - 1] || '';
    return { position: (state.pdfPage - 1) * 3000, progress, snippet: text.slice(0, 20).replace(/\s+/g, ' ') };
  }
  const paras = $('reader-content').querySelectorAll('[data-offset]');
  let pos = 0, snippet = '';
  for (const p of paras) {
    if (p.getBoundingClientRect().top >= scroll.getBoundingClientRect().top - 10) {
      pos = Number(p.dataset.offset);
      snippet = p.textContent.trim().slice(0, 24);
      break;
    }
  }
  const denom = Math.max(1, scroll.scrollHeight - scroll.clientHeight);
  return { position: pos, progress: scroll.scrollTop / denom * 100, snippet };
}

let progressTimer = null;
function updateProgress() {
  const { position, progress } = currentPosition();
  const pct = Math.max(0, Math.min(100, Math.round(progress)));
  $('status-progress').textContent = '进度 ' + pct + '%';
  $('progress-fill').style.width = pct + '%';
  $('status-pos').textContent = state.doc ? (state.doc.word_count + ' 字') : '0 字';
  if (!state.currentBook) return;
  clearTimeout(progressTimer);
  progressTimer = setTimeout(() => {
    postJSON('/api/books/' + state.currentBook.id + '/progress', {
      progress: pct, last_position: position, last_page: state.pdfPage,
    }).then(() => {
      const b = state.books.find((x) => x.id === state.currentBook.id);
      if (b) { b.progress = pct; renderBooks(); }
    }).catch(() => {});
  }, 600);
}

/* ---------------- 全文搜索与高亮 ---------------- */
function clearSearch() {
  state.searchQuery = '';
  state.searchMatches = [];
  state.matchIndex = -1;
  $('search-input').value = '';
  $('search-count').textContent = '';
  $('search-results').innerHTML = '';
  $('search-drawer').classList.add('hidden');
  $('reader-content').querySelectorAll('mark.hl').forEach((m) => {
    m.replaceWith(document.createTextNode(m.textContent));
  });
  $('reader-content').normalize();
}

function highlightInDom(q) {
  const root = $('reader-content');
  root.querySelectorAll('mark.hl').forEach((m) => {
    m.replaceWith(document.createTextNode(m.textContent));
  });
  root.normalize();
  if (!q) return 0;
  const lower = q.toLowerCase();
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => {
      if (!n.nodeValue || !n.nodeValue.toLowerCase().includes(lower)) return NodeFilter.FILTER_REJECT;
      if (n.parentElement && n.parentElement.closest('mark, script, style')) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    },
  });
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  nodes.forEach((node) => {
    const text = node.nodeValue;
    const frag = document.createDocumentFragment();
    let pos = 0, from = text.toLowerCase().indexOf(lower);
    while (from >= 0) {
      frag.appendChild(document.createTextNode(text.slice(pos, from)));
      const mark = document.createElement('mark');
      mark.className = 'hl';
      mark.textContent = text.slice(from, from + q.length);
      frag.appendChild(mark);
      pos = from + q.length;
      from = text.toLowerCase().indexOf(lower, pos);
    }
    frag.appendChild(document.createTextNode(text.slice(pos)));
    node.replaceWith(frag);
  });
  return root.querySelectorAll('mark.hl').length;
}

function focusMatch(idx) {
  const marks = $('reader-content').querySelectorAll('mark.hl');
  if (!marks.length) return;
  state.matchIndex = (idx + marks.length) % marks.length;
  marks.forEach((m, i) => m.classList.toggle('hl-active', i === state.matchIndex));
  marks[state.matchIndex].scrollIntoView({ behavior: 'smooth', block: 'center' });
  $('search-count').textContent = (state.matchIndex + 1) + '/' + marks.length;
}

let searchTimer = null;
async function doSearch() {
  const q = $('search-input').value.trim();
  state.searchQuery = q;
  if (!state.currentBook || !q) { clearSearch(); return; }
  try {
    const data = await api('/api/search?book_id=' + state.currentBook.id + '&q=' + encodeURIComponent(q));
    state.searchMatches = data.matches || [];
    $('drawer-title').textContent = `搜索「${q}」· ${state.searchMatches.length} 处`;
    $('search-results').innerHTML = state.searchMatches.map((m, i) => {
      const snip = escapeHtml(m.snippet).replace(
        new RegExp(escapeHtml(q).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'),
        (s) => '<em>' + s + '</em>'
      );
      return `<div class="search-result" data-match="${i}">
        ${state.doc.format === 'pdf' ? '<span class="sr-page">第 ' + m.page + ' 页</span>' : ''}${snip}
      </div>`;
    }).join('') || '<div class="empty-mini">没有找到匹配内容</div>';
    $('search-drawer').classList.remove('hidden');
    const n = highlightInDom(q);
    $('search-count').textContent = n ? '1/' + n : '0';
    if (n) focusMatch(0);
  } catch (e) { toast(e.message); }
}

/* ---------------- 标签页 ---------------- */
function switchTab(name) {
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.dataset.tab === name));
  document.querySelectorAll('.tab-panel').forEach((p) => p.classList.toggle('active', p.id === 'panel-' + name));
}

/* ---------------- 事件绑定 ---------------- */
function bindEvents() {
  // 侧栏折叠
  $('btn-toggle-side').addEventListener('click', () => document.body.classList.toggle('side-collapsed'));
  document.querySelectorAll('.tab').forEach((t) => {
    t.addEventListener('click', () => switchTab(t.dataset.tab));
  });

  // 导入文档
  ['btn-upload-top', 'btn-upload-side', 'btn-upload-empty'].forEach((id) => {
    $(id).addEventListener('click', () => $('file-input').click());
  });
  $('file-input').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    try {
      toast('正在解析「' + file.name + '」…');
      const res = await api('/api/upload', { method: 'POST', body: fd });
      await loadBooks();
      await openBook(res.book.id);
      toast('导入成功：' + res.book.title);
    } catch (err) { toast('导入失败：' + err.message); }
    e.target.value = '';
  });

  // 示例文档
  ['btn-load-samples', 'btn-samples-empty'].forEach((id) => {
    $(id).addEventListener('click', async () => {
      try {
        const res = await postJSON('/api/samples');
        await loadBooks();
        if (res.books && res.books.length) await openBook(res.books[0].id);
        toast('已载入 ' + res.imported + ' 份示例文档');
      } catch (err) { toast(err.message); }
    });
  });

  // 书架点击 / 删除
  $('book-list').addEventListener('click', async (e) => {
    const del = e.target.closest('[data-del]');
    if (del) {
      e.stopPropagation();
      const id = Number(del.dataset.del);
      if (!confirm('确定从书架移除这本文档吗？')) return;
      try {
        await api('/api/books/' + id, { method: 'DELETE' });
        if (state.currentBook && state.currentBook.id === id) {
          state.currentBook = null; state.doc = null;
          $('current-title').textContent = '未打开文档';
          $('reader-meta').textContent = '从左侧书架选择一本文档开始阅读';
          $('reader-content').innerHTML = '<div class="empty-state"><div class="empty-logo">阅</div><h1>欢迎使用「阅笺」</h1><p>从左侧书架选择一本文档，或导入新的 TXT / Markdown / PDF。</p></div>';
          $('pdf-nav').classList.add('hidden');
          renderOutline(); renderBookmarks(); renderNotes();
        }
        await loadBooks();
        toast('已移除');
      } catch (err) { toast(err.message); }
      return;
    }
    const card = e.target.closest('[data-id]');
    if (card) await openBook(Number(card.dataset.id));
  });

  // 目录跳转
  $('outline-list').addEventListener('click', (e) => {
    const item = e.target.closest('[data-outline]');
    if (!item || !state.doc) return;
    const o = state.doc.outline[Number(item.dataset.outline)];
    if (!o) return;
    if (state.doc.format === 'pdf') { renderPdfPage(o.page || 1); return; }
    if (o.anchor) {
      const el = document.getElementById(o.anchor);
      if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    }
    if (o.offset !== undefined) jumpToPosition(o.offset, 1);
  });

  // 书签跳转与删除
  $('bookmark-list').addEventListener('click', async (e) => {
    const del = e.target.closest('[data-del-bm]');
    if (del && state.currentBook) {
      e.stopPropagation();
      const res = await api(`/api/books/${state.currentBook.id}/bookmarks/${del.dataset.delBm}`, { method: 'DELETE' });
      state.doc.bookmarks = res.bookmarks;
      renderBookmarks();
      return;
    }
    const item = e.target.closest('[data-bookmark]');
    if (item) jumpToPosition(Number(item.dataset.position), Number(item.dataset.page));
  });

  // 笔记新增 / 删除 / 跳转
  $('btn-add-note').addEventListener('click', async () => {
    if (!state.currentBook) { toast('请先打开一本文档'); return; }
    const content = $('note-input').value.trim();
    if (!content) { toast('请先输入笔记内容'); return; }
    const { position } = currentPosition();
    try {
      const res = await postJSON('/api/books/' + state.currentBook.id + '/notes', {
        content, position, page: state.pdfPage,
      });
      state.doc.notes = res.notes;
      $('note-input').value = '';
      renderNotes();
      toast('笔记已保存');
    } catch (err) { toast(err.message); }
  });
  $('note-list').addEventListener('click', async (e) => {
    const del = e.target.closest('[data-del-note]');
    if (del && state.currentBook) {
      e.stopPropagation();
      const res = await api(`/api/books/${state.currentBook.id}/notes/${del.dataset.delNote}`, { method: 'DELETE' });
      state.doc.notes = res.notes;
      renderNotes();
      return;
    }
    const item = e.target.closest('[data-note]');
    if (item) jumpToPosition(Number(item.dataset.position), Number(item.dataset.page));
  });

  // 加书签
  $('btn-add-bookmark').addEventListener('click', async () => {
    if (!state.currentBook) { toast('请先打开一本文档'); return; }
    const { position, snippet } = currentPosition();
    const label = snippet || ('位置 ' + position);
    try {
      const res = await postJSON('/api/books/' + state.currentBook.id + '/bookmarks', {
        label, position, page: state.pdfPage,
      });
      state.doc.bookmarks = res.bookmarks;
      renderBookmarks();
      toast('已添加书签：' + label);
    } catch (err) { toast(err.message); }
  });

  // PDF 翻页
  $('btn-prev-page').addEventListener('click', () => renderPdfPage(state.pdfPage - 1));
  $('btn-next-page').addEventListener('click', () => renderPdfPage(state.pdfPage + 1));

  // 阅读排版设置
  $('btn-font-dec').addEventListener('click', () => {
    state.fontSize = Math.max(13, state.fontSize - 1);
    applyPrefs(); savePrefs(); persistReadingSettings();
  });
  $('btn-font-inc').addEventListener('click', () => {
    state.fontSize = Math.min(28, state.fontSize + 1);
    applyPrefs(); savePrefs(); persistReadingSettings();
  });
  $('btn-line-height').addEventListener('click', () => {
    const i = LINE_HEIGHTS.indexOf(state.lineHeight);
    state.lineHeight = LINE_HEIGHTS[(i + 1) % LINE_HEIGHTS.length];
    applyPrefs(); savePrefs(); persistReadingSettings();
  });
  $('btn-font-family').addEventListener('click', () => {
    state.fontFamily = state.fontFamily === 'sans' ? 'serif' : 'sans';
    applyPrefs(); savePrefs(); persistReadingSettings();
  });
  $('btn-theme').addEventListener('click', () => {
    state.theme = THEMES[(THEMES.indexOf(state.theme) + 1) % THEMES.length];
    applyPrefs(); savePrefs(); persistReadingSettings();
  });

  // 搜索
  $('search-input').addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(doSearch, 320);
  });
  $('search-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); focusMatch(state.matchIndex + 1); }
  });
  $('btn-prev-match').addEventListener('click', () => focusMatch(state.matchIndex - 1));
  $('btn-next-match').addEventListener('click', () => focusMatch(state.matchIndex + 1));
  $('btn-close-search').addEventListener('click', clearSearch);
  $('btn-close-drawer').addEventListener('click', clearSearch);
  $('search-results').addEventListener('click', (e) => {
    const r = e.target.closest('[data-match]');
    if (!r) return;
    const m = state.searchMatches[Number(r.dataset.match)];
    if (!m) return;
    if (state.doc.format === 'pdf') renderPdfPage(m.page);
    else jumpToPosition(m.position, 1);
    setTimeout(() => focusMatch(Number(r.dataset.match) % Math.max(1, $('reader-content').querySelectorAll('mark.hl').length)), 250);
  });

  // 滚动保存进度
  $('reader-scroll').addEventListener('scroll', updateProgress, { passive: true });

  // 快捷键
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      $('search-input').focus();
      return;
    }
    if (e.key === 'Escape') { clearSearch(); return; }
    const tag = document.activeElement && document.activeElement.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA') return;
    if (state.doc && state.doc.format === 'pdf') {
      if (e.key === 'ArrowLeft') renderPdfPage(state.pdfPage - 1);
      if (e.key === 'ArrowRight') renderPdfPage(state.pdfPage + 1);
    }
  });
}

/* ---------------- 启动 ---------------- */
async function init() {
  loadPrefs();
  applyPrefs();
  bindEvents();
  try {
    const books = await loadBooks();
    const params = new URLSearchParams(location.search);
    const themeParam = params.get('theme');
    if (THEMES.includes(themeParam)) {
      state.theme = themeParam;
      applyPrefs();
    }
    if (books.length) {
      const byId = books.find((b) => b.id === Number(params.get('book')));
      const target = byId || books.find((b) => b.filename === state.lastBookKey) || books[0];
      await openBook(target.id);
    }
  } catch (e) { toast('连接后端失败：' + e.message); }
}

init();

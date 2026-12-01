const $ = (selector) => document.querySelector(selector);
const welcome = $('#welcome'), chat = $('#chat'), messages = $('#messages'), composer = $('#composer');
const fileInput = $('#fileInput'), documentList = $('#documentList'), toast = $('#toast');
let busy = false, toastTimer;

function notify(message, isError = false) {
  toast.textContent = message;
  toast.className = `toast show${isError ? ' error' : ''}`;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.className = 'toast', 3600);
}
async function api(path, options = {}) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok && response.status !== 207) throw new Error(data.error?.message || 'Request failed. Please try again.');
  return data;
}
function showChat() { welcome.hidden = true; chat.hidden = false; composer.hidden = false; $('#clearChat').hidden = false; }
function newConversation() { messages.replaceChildren(); chat.hidden = true; composer.hidden = false; welcome.hidden = false; $('#clearChat').hidden = true; $('#question').value = ''; }
function addMessage(role, text, sources = []) {
  showChat();
  const item = document.createElement('article'); item.className = `message ${role}`;
  const avatar = document.createElement('div'); avatar.className = 'avatar'; avatar.textContent = role === 'assistant' ? 'F' : 'Y';
  const body = document.createElement('div'); body.className = 'message-body';
  const copy = document.createElement('div'); copy.className = role === 'assistant' ? 'answer-text' : ''; copy.textContent = text; body.append(copy);
  if (sources.length) {
    const list = document.createElement('div'); list.className = 'sources';
    const title = document.createElement('div'); title.className = 'sources-title'; title.textContent = 'Sources'; list.append(title);
    sources.forEach((source, i) => {
      const card = document.createElement('div'); card.className = 'source-card'; card.tabIndex = 0;
      const head = document.createElement('div'); head.className = 'source-head';
      const name = document.createElement('span'); name.textContent = `${source.source_id || `Source ${i + 1}`} · ${source.filename || 'Document'}`; head.append(name);
      if (source.page) { const page = document.createElement('span'); page.className = 'source-page'; page.textContent = `· page ${source.page}`; head.append(page); }
      const excerpt = document.createElement('div'); excerpt.className = 'source-excerpt'; excerpt.textContent = source.excerpt || '';
      card.append(head, excerpt); list.append(card);
    }); body.append(list);
  }
  item.append(avatar, body); messages.append(item); chat.scrollTop = chat.scrollHeight;
  return item;
}
async function loadDocuments() {
  try {
    const data = await api('/api/documents'); documentList.replaceChildren();
    if (!data.documents.length) { const empty = document.createElement('div'); empty.className = 'empty-library'; empty.textContent = 'Your documents will appear here after upload.'; documentList.append(empty); return; }
    data.documents.forEach(doc => {
      const row = document.createElement('div'); row.className = 'doc-row';
      const icon = document.createElement('div'); icon.className = 'file-icon'; icon.textContent = doc.file_type.toUpperCase();
      const info = document.createElement('div'); info.className = 'doc-info';
      const name = document.createElement('strong'); name.textContent = doc.filename;
      const detail = document.createElement('small'); detail.textContent = `${doc.chunks} indexed chunks`;
      info.append(name, detail);
      const del = document.createElement('button'); del.className = 'delete-doc'; del.textContent = '×'; del.title = 'Delete document'; del.setAttribute('aria-label', `Delete ${doc.filename}`);
      del.addEventListener('click', async () => {
        if (!confirm(`Delete “${doc.filename}” and its indexed content?`)) return;
        try { await api(`/api/documents/${encodeURIComponent(doc.document_id)}`, {method:'DELETE'}); notify('Document deleted.'); loadDocuments(); }
        catch (e) { notify(e.message, true); }
      }); row.append(icon, info, del); documentList.append(row);
    });
  } catch (e) { documentList.textContent = 'Could not load your library.'; }
}
async function loadStatus() {
  const dot = $('#statusDot');
  try {
    const data = await api('/api/models');
    const ready = data.reachable && data.available_models.chat && data.available_models.embedding;
    dot.className = `status-dot ${ready ? 'online' : data.reachable ? '' : 'offline'}`;
    $('#statusTitle').textContent = ready ? 'Local models ready' : data.reachable ? 'Models need setup' : 'Ollama unavailable';
    $('#statusDetail').textContent = data.reachable ? `${data.chat_model} · ${data.embedding_model}` : 'Start Ollama to continue';
    const details = $('#modelDetails'); details.replaceChildren();
    [['Chat model', data.chat_model, data.available_models.chat], ['Embedding model', data.embedding_model, data.available_models.embedding]].forEach(([label, model, ok]) => {
      const row = document.createElement('div'); row.className = `model-line${ok ? '' : ' missing'}`;
      const strong = document.createElement('strong'); strong.textContent = `${label} · ${ok ? 'ready' : 'not installed'}`;
      const text = document.createElement('span'); text.textContent = model; row.append(strong, text); details.append(row);
    });
    (data.instructions || []).forEach(instruction => { const row = document.createElement('div'); row.className = 'model-line missing'; row.textContent = instruction; details.append(row); });
  } catch (_) { dot.className = 'status-dot offline'; $('#statusTitle').textContent = 'Ollama unavailable'; $('#statusDetail').textContent = 'Start Ollama to continue'; }
}
async function upload(files) {
  if (!files.length) return;
  const form = new FormData(); [...files].forEach(file => form.append('files', file));
  notify(`Indexing ${files.length} file${files.length === 1 ? '' : 's'}…`);
  try {
    const data = await api('/api/documents/upload', {method:'POST', body:form});
    const successes = data.documents.filter(d => ['indexed','duplicate'].includes(d.status)).length;
    const errors = data.documents.filter(d => d.status === 'error');
    if (errors.length) notify(`${successes} indexed; ${errors[0].filename}: ${errors[0].error}`, true);
    else notify(`${successes} document${successes === 1 ? '' : 's'} ready to search.`);
    await loadDocuments(); await loadStatus();
  } catch (e) { notify(e.message, true); }
  fileInput.value = '';
}
$('#browseFiles').addEventListener('click', () => fileInput.click());
$('#addFiles').addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => upload(fileInput.files));
const dropZone = $('#dropZone');
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragging'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragging'));
dropZone.addEventListener('drop', e => { e.preventDefault(); dropZone.classList.remove('dragging'); upload(e.dataTransfer.files); });
$('#newChat').addEventListener('click', newConversation); $('#clearChat').addEventListener('click', newConversation);
$('#settingsButton').addEventListener('click', () => $('#settingsDialog').showModal());
$('#refreshModels').addEventListener('click', loadStatus);
document.querySelectorAll('.suggestion').forEach(button => button.addEventListener('click', () => { $('#question').value = button.textContent; $('#chatForm').requestSubmit(); }));
$('#question').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#chatForm').requestSubmit(); } });
$('#question').addEventListener('input', e => { e.target.style.height='auto'; e.target.style.height=`${Math.min(e.target.scrollHeight,130)}px`; });
$('#chatForm').addEventListener('submit', async e => {
  e.preventDefault(); if (busy) return;
  const question = $('#question').value.trim(); if (!question) return;
  $('#question').value = ''; $('#question').style.height='auto';
  addMessage('user', question); const pending = addMessage('assistant', 'Searching your documents…');
  busy = true; $('#sendButton').disabled = true;
  try {
    const data = await api('/api/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({question})});
    pending.remove(); addMessage('assistant', data.answer, data.sources || []);
  } catch (error) { pending.remove(); addMessage('assistant', error.message); }
  finally { busy = false; $('#sendButton').disabled = false; $('#question').focus(); }
});
loadDocuments(); loadStatus();

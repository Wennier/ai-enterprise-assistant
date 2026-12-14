const messagesEl = document.getElementById('messages');
const inputEl = document.getElementById('input');
const sendBtn = document.getElementById('send');
const sessionId = crypto.randomUUID ? crypto.randomUUID() : `session-${Date.now()}`;
const history = [];
let loading = false;

function addMessage(role, content = '') {
  const el = document.createElement('div');
  el.className = `msg ${role}`;
  el.textContent = content;
  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

function addError(message) {
  const el = document.createElement('div');
  el.className = 'error';
  el.textContent = message;
  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function addUsage(anchorEl, usage) {
  const el = document.createElement('div');
  el.className = 'usage';
  el.textContent = `输入 ${usage.prompt_tokens ?? '-'} · 输出 ${usage.completion_tokens ?? '-'} · 合计 ${usage.total_tokens ?? '-'} tokens`;
  anchorEl.insertAdjacentElement('afterend', el);
}

function setLoading(value) {
  loading = value;
  sendBtn.disabled = value;
  inputEl.disabled = value;
  sendBtn.textContent = value ? '生成中...' : '发送';
}

async function sendMessage() {
  const content = inputEl.value.trim();
  if (!content || loading) return;

  inputEl.value = '';
  addMessage('user', content);
  history.push({ role: 'user', content });

  const assistantEl = addMessage('assistant', '');
  setLoading(true);

  try {
    const response = await fetch('/api/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: history, stream: true, session_id: sessionId })
    });

    if (!response.ok || !response.body) {
      throw new Error(`请求失败：HTTP ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let answer = '';
    let usage = null;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop() || '';

      for (const part of parts) {
        const lines = part.split('\n');
        const dataLine = lines.find(line => line.startsWith('data: '));
        const eventLine = lines.find(line => line.startsWith('event: '));
        if (!dataLine) continue;
        const dataText = dataLine.slice(6);
        if (dataText === '[DONE]') continue;
        const payload = JSON.parse(dataText);
        if (eventLine && eventLine.includes('error')) {
          throw new Error(payload.error || '模型调用失败');
        }
        if (eventLine && eventLine.includes('usage')) {
          usage = payload.usage;
          continue;
        }
        if (payload.delta) {
          answer += payload.delta;
          assistantEl.textContent = answer;
          messagesEl.scrollTop = messagesEl.scrollHeight;
        }
      }
    }

    if (!answer) throw new Error('未收到模型返回内容');
    history.push({ role: 'assistant', content: answer });
    if (usage) addUsage(assistantEl, usage);
  } catch (error) {
    assistantEl.remove();
    addError(error.message || '请求失败，请稍后重试');
  } finally {
    setLoading(false);
    inputEl.focus();
  }
}

sendBtn.addEventListener('click', sendMessage);
inputEl.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});

addMessage('assistant', '你好，我是 AI 企业知识助手 Demo。可以先输入一个问题体验流式回答。');
inputEl.focus();

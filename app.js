const csrf = document.querySelector('meta[name="csrf-token"]')?.content;
document.querySelectorAll('[data-prompt]').forEach(btn => btn.addEventListener('click', () => {
  const field = document.getElementById('ai-prompt');
  if (field) { field.value = btn.dataset.prompt; field.focus(); }
}));
document.getElementById('ask-ai')?.addEventListener('click', async () => {
  const button = document.getElementById('ask-ai');
  const output = document.getElementById('ai-answer');
  button.disabled = true; button.textContent = 'Working...'; output.textContent = 'Preparing response...';
  try {
    const response = await fetch('/api/ai/copilot', {
      method: 'POST',
      headers: {'Content-Type':'application/json', 'X-CSRFToken':csrf},
      body: JSON.stringify({module:document.getElementById('ai-module').value, prompt:document.getElementById('ai-prompt').value})
    });
    const data = await response.json();
    output.textContent = response.ok ? `${data.answer}\n\nProvider: ${data.provider}\n${data.clinical_authorization}` : (data.error || 'Request failed.');
  } catch (e) { output.textContent = 'Unable to reach the AI service.'; }
  finally { button.disabled = false; button.textContent = 'Ask copilot'; }
});

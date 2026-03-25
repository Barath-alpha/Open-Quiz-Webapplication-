/**
 * quiz-create.js
 * Dynamic question builder for the Create/Edit Quiz pages.
 */

document.addEventListener('DOMContentLoaded', () => {

  const questionsContainer = document.getElementById('questions-container');
  const addBtn             = document.getElementById('add-question-btn');
  const questionCount      = document.getElementById('question-count');
  let   qIndex             = 0;   // tracks next question number

  // --- Add initial blank question on page load (create mode) ---
  if (questionsContainer && questionsContainer.dataset.initial === 'true') {
    addQuestion();
  }

  // --- Add Question Button ---
  if (addBtn) {
    addBtn.addEventListener('click', () => {
      addQuestion();
      showToast(`Question ${qIndex} added! ✏️`, 'success');
    });
  }

  // --- Remove Question (delegated) ---
  if (questionsContainer) {
    questionsContainer.addEventListener('click', (e) => {
      const btn = e.target.closest('.remove-question-btn');
      if (!btn) return;
      const block = btn.closest('.question-block');
      if (questionsContainer.querySelectorAll('.question-block').length === 1) {
        showToast('A quiz must have at least one question.', 'warning');
        return;
      }
      block.style.opacity   = '0';
      block.style.transform = 'scale(.95)';
      block.style.transition = 'all .25s ease';
      setTimeout(() => { block.remove(); renumberQuestions(); }, 260);
    });
  }

  // --- Form submit validation ---
  const quizForm = document.getElementById('quiz-form');
  if (quizForm) {
    quizForm.addEventListener('submit', (e) => {
      const blocks = questionsContainer?.querySelectorAll('.question-block') || [];
      let valid = true;
      blocks.forEach(block => {
        const text = block.querySelector('[name="q_text[]"]')?.value.trim();
        const a    = block.querySelector('[name="q_a[]"]')?.value.trim();
        const b    = block.querySelector('[name="q_b[]"]')?.value.trim();
        const c    = block.querySelector('[name="q_c[]"]')?.value.trim();
        const d    = block.querySelector('[name="q_d[]"]')?.value.trim();
        if (!text || !a || !b || !c || !d) { valid = false; }
      });
      if (!valid) {
        e.preventDefault();
        showToast('Please fill in all question fields and options.', 'error');
      }
    });
  }

  // =============================================
  // Build a question block HTML
  // =============================================
  function addQuestion(data = {}) {
    qIndex++;
    const block = document.createElement('div');
    block.className = 'question-block';
    block.innerHTML = `
      <div class="question-num">Q${qIndex}</div>
      <button type="button" class="remove-question-btn" title="Remove question">✕</button>

      <div class="form-group mb-2">
        <label class="form-label">Question Text *</label>
        <textarea name="q_text[]" class="form-control" rows="2"
                  placeholder="Enter your question here..." required>${escHtml(data.text || '')}</textarea>
      </div>

      <div class="options-grid">
        ${['A','B','C','D'].map((letter, i) => {
          const key  = `opt_${letter.toLowerCase()}`;
          const name = `q_${letter.toLowerCase()}[]`;
          return `
          <div class="form-group mb-1">
            <label class="form-label option-label">
              <span style="background:var(--primary);color:#fff;width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:.75rem;font-weight:700;">${letter}</span>
              Option ${letter} *
            </label>
            <input type="text" name="${name}" class="form-control"
                   placeholder="Option ${letter}..." required value="${escHtml(data[key] || '')}">
          </div>`;
        }).join('')}
      </div>

      <div class="correct-select mt-2" style="display:flex;align-items:center;gap:.75rem;flex-wrap:wrap;">
        <label class="form-label mb-0">✅ Correct Answer:</label>
        <select name="q_correct[]" class="form-control" style="width:auto;min-width:120px;" required>
          ${['a','b','c','d'].map(l =>
            `<option value="${l}" ${data.correct === l ? 'selected' : ''}>Option ${l.toUpperCase()}</option>`
          ).join('')}
        </select>
      </div>
    `;
    questionsContainer.appendChild(block);
    updateCount();
    // Scroll to new block
    block.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function renumberQuestions() {
    questionsContainer.querySelectorAll('.question-block').forEach((block, i) => {
      block.querySelector('.question-num').textContent = `Q${i + 1}`;
    });
    qIndex = questionsContainer.querySelectorAll('.question-block').length;
    updateCount();
  }

  function updateCount() {
    const count = questionsContainer?.querySelectorAll('.question-block').length || 0;
    if (questionCount) questionCount.textContent = count;
  }

  function escHtml(str) {
    const d = document.createElement('div');
    d.appendChild(document.createTextNode(String(str)));
    return d.innerHTML;
  }

  // =============================================
  // Edit mode: populate existing questions
  // =============================================
  const existingData = window.EXISTING_QUESTIONS;
  if (existingData && Array.isArray(existingData) && existingData.length > 0) {
    existingData.forEach(q => addQuestion(q));
  }

}); // end DOMContentLoaded

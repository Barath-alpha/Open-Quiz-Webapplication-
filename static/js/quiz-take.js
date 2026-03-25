/**
 * quiz-take.js
 * Handles: one-at-a-time questions, animated progress, countdown timer, form submit.
 */

document.addEventListener('DOMContentLoaded', () => {

  const form        = document.getElementById('quiz-form');
  const questionSlides = document.querySelectorAll('.q-slide');
  const progressFill   = document.getElementById('progress-fill');
  const progressText   = document.getElementById('progress-text');
  const nextBtn        = document.getElementById('next-btn');
  const prevBtn        = document.getElementById('prev-btn');
  const submitBtn      = document.getElementById('submit-btn');
  const timerEl        = document.getElementById('quiz-timer');
  const timerSecs      = parseInt(document.getElementById('timer-seconds')?.value || '0', 10);

  let current = 0;
  const total  = questionSlides.length;

  // =============================================
  // Show slide by index
  // =============================================
  function showSlide(idx) {
    questionSlides.forEach((s, i) => {
      s.style.display    = i === idx ? 'block' : 'none';
      s.style.animation  = i === idx ? 'fadeInUp .35s ease both' : '';
    });
    updateProgress();
    updateNavButtons();
  }

  function updateProgress() {
    const pct = ((current + 1) / total) * 100;
    if (progressFill) progressFill.style.width = pct + '%';
    if (progressText) progressText.textContent = `Question ${current + 1} of ${total}`;
  }

  function updateNavButtons() {
    if (prevBtn)   prevBtn.disabled  = current === 0;
    if (nextBtn)   nextBtn.style.display   = current < total - 1 ? 'inline-flex' : 'none';
    if (submitBtn) submitBtn.style.display = current === total - 1 ? 'inline-flex' : 'none';
  }

  // =============================================
  // Navigation
  // =============================================
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      if (current < total - 1) { current++; showSlide(current); }
    });
  }
  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (current > 0) { current--; showSlide(current); }
    });
  }

  // =============================================
  // Option selection (highlight selected)
  // =============================================
  document.querySelectorAll('.option-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const group = btn.closest('.options-list');
      const qName = btn.dataset.name;
      const val   = btn.dataset.value;

      // Deselect all in group
      group.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');

      // Set hidden input
      let hidden = form.querySelector(`input[name="${qName}"][type="hidden"]`);
      if (!hidden) {
        hidden = document.createElement('input');
        hidden.type = 'hidden';
        hidden.name = qName;
        form.appendChild(hidden);
      }
      hidden.value = val;

      // Auto-advance after small delay
      if (current < total - 1) {
        setTimeout(() => { current++; showSlide(current); }, 520);
      }
    });
  });

  // =============================================
  // Countdown Timer
  // =============================================
  if (timerEl && timerSecs > 0) {
    let remaining = timerSecs;

    const timerInterval = setInterval(() => {
      remaining--;
      const mins  = Math.floor(remaining / 60);
      const secs  = remaining % 60;
      timerEl.textContent = `${String(mins).padStart(2,'0')}:${String(secs).padStart(2,'0')}`;

      // Change color as time dwindles
      timerEl.classList.toggle('warning', remaining <= timerSecs * 0.25 && remaining > timerSecs * 0.1);
      timerEl.classList.toggle('danger',  remaining <= timerSecs * 0.1);

      if (remaining <= 0) {
        clearInterval(timerInterval);
        showToast('⏰ Time is up! Submitting your quiz...', 'warning');
        setTimeout(() => form.submit(), 1200);
      }
    }, 1000);
  } else if (timerEl) {
    timerEl.closest('.quiz-timer')?.remove();
  }

  // =============================================
  // Submit confirmation
  // =============================================
  if (submitBtn) {
    submitBtn.addEventListener('click', (e) => {
      // Count unanswered questions
      const unanswered = document.querySelectorAll('.q-slide').length -
                         form.querySelectorAll('input[type="hidden"][name^="q_"]').length;
      if (unanswered > 0) {
        if (!confirm(`You have ${unanswered} unanswered question(s). Submit anyway?`)) {
          e.preventDefault();
          return;
        }
      }
      submitBtn.disabled   = true;
      submitBtn.textContent = '⏳ Submitting...';
      form.submit();
    });
  }

  // =============================================
  // Init
  // =============================================
  if (total > 0) showSlide(0);

}); // end DOMContentLoaded

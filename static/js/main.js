/**
 * main.js — Global JS: dark mode, toast, flash auto-dismiss, mobile nav
 */

// =============================================
// Dark Mode
// =============================================
(function () {
  const stored = localStorage.getItem('theme');
  if (stored === 'dark' || (!stored && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.setAttribute('data-theme', 'dark');
  }
})();

document.addEventListener('DOMContentLoaded', () => {

  // Toggle button
  const toggleBtn = document.getElementById('dark-toggle');
  if (toggleBtn) {
    updateDarkIcon();
    toggleBtn.addEventListener('click', () => {
      const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      const next   = isDark ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      updateDarkIcon();
      showToast(next === 'dark' ? '🌙 Dark mode on' : '☀️ Light mode on', 'info');
    });
  }

  function updateDarkIcon() {
    if (!toggleBtn) return;
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    toggleBtn.textContent = isDark ? '☀️' : '🌙';
    toggleBtn.title       = isDark ? 'Switch to light mode' : 'Switch to dark mode';
  }

  // =============================================
  // Mobile Navigation
  // =============================================
  const hamburger = document.getElementById('nav-hamburger');
  const mobileNav = document.getElementById('nav-mobile');
  if (hamburger && mobileNav) {
    hamburger.addEventListener('click', () => {
      mobileNav.classList.toggle('open');
      hamburger.setAttribute('aria-expanded', mobileNav.classList.contains('open'));
    });
    // Close on outside click
    document.addEventListener('click', (e) => {
      if (!hamburger.contains(e.target) && !mobileNav.contains(e.target)) {
        mobileNav.classList.remove('open');
      }
    });
  }

  // =============================================
  // Auto-dismiss Flash Messages
  // =============================================
  document.querySelectorAll('.flash-msg').forEach(el => {
    setTimeout(() => dismissFlash(el), 5000);
    const closeBtn = el.querySelector('.flash-close');
    if (closeBtn) closeBtn.addEventListener('click', () => dismissFlash(el));
  });

  function dismissFlash(el) {
    el.style.opacity = '0';
    el.style.transform = 'translateX(30px)';
    el.style.transition = 'all 0.3s ease';
    setTimeout(() => el.remove(), 320);
  }

  // =============================================
  // AJAX Quiz Search (quiz_list page)
  // =============================================
  const searchInput = document.getElementById('quiz-search-input');
  if (searchInput) {
    let debounceTimer;
    searchInput.addEventListener('input', () => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => ajaxSearch(), 350);
    });
    document.getElementById('category-filter')?.addEventListener('change', ajaxSearch);
    document.getElementById('sort-filter')?.addEventListener('change', () => {
      document.getElementById('quiz-filter-form')?.submit();
    });
  }

  async function ajaxSearch() {
    const q        = document.getElementById('quiz-search-input')?.value || '';
    const category = document.getElementById('category-filter')?.value   || '';
    const grid     = document.getElementById('quiz-grid');
    if (!grid) return;

    grid.style.opacity = '0.5';
    try {
      const res  = await fetch(`/api/quizzes?q=${encodeURIComponent(q)}&category=${encodeURIComponent(category)}`);
      const data = await res.json();
      grid.innerHTML = '';
      if (data.length === 0) {
        grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1">
          <div class="empty-icon">🔍</div>
          <h3>No quizzes found</h3>
          <p>Try a different search term or category.</p>
        </div>`;
      } else {
        data.forEach(q => {
          grid.innerHTML += buildQuizCard(q);
        });
      }
    } catch (err) {
      showToast('Search failed. Please try again.', 'error');
    }
    grid.style.opacity = '1';
  }

  function buildQuizCard(q) {
    return `
      <div class="quiz-card fade-in-up">
        <div class="quiz-card-header">
          <div class="quiz-card-title">${escHtml(q.title)}</div>
          <span class="badge badge-primary">${escHtml(q.category)}</span>
        </div>
        <div class="quiz-card-meta">
          <span>📝 ${q.questions} questions</span>
          <span>👤 ${escHtml(q.creator)}</span>
          <span>🎯 ${q.attempts} attempts</span>
        </div>
        <div style="margin-top:auto;display:flex;gap:.5rem;flex-wrap:wrap;">
          <a href="/quiz/${q.id}/take"        class="btn btn-primary btn-sm">▶ Start Quiz</a>
          <a href="/quiz/${q.id}/leaderboard" class="btn btn-outline btn-sm">🏆 Leaderboard</a>
        </div>
      </div>`;
  }

  function escHtml(str) {
    const d = document.createElement('div');
    d.appendChild(document.createTextNode(str));
    return d.innerHTML;
  }

  // =============================================
  // Confirm Delete
  // =============================================
  document.querySelectorAll('.confirm-delete').forEach(form => {
    form.addEventListener('submit', (e) => {
      if (!confirm('Are you sure you want to delete this quiz? This cannot be undone.')) {
        e.preventDefault();
      }
    });
  });

  // =============================================
  // Animate stat counters on home page
  // =============================================
  function animateCount(el, target, duration = 1800) {
    const start = performance.now();
    const from  = 0;
    const step  = (now) => {
      const t   = Math.min((now - start) / duration, 1);
      const val = Math.round(from + (target - from) * easeOut(t));
      el.textContent = val.toLocaleString();
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }

  document.querySelectorAll('[data-count]').forEach(el => {
    const target = parseInt(el.dataset.count, 10);
    const obs = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { animateCount(el, target); obs.disconnect(); }
    }, { threshold: .4 });
    obs.observe(el);
  });

}); // end DOMContentLoaded

// =============================================
// Toast — globally accessible
// =============================================
function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
  toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity    = '0';
    toast.style.transform  = 'translateX(40px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 320);
  }, duration);
}

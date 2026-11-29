'use strict';
(() => {
  const week = document.querySelector('[data-week]');
  if (!week) return;

  const days = Array.from(week.querySelectorAll('[data-day]'));
  const heading = week.querySelector('[data-week-heading]');
  const range = week.querySelector('[data-week-range]');
  const empty = week.querySelector('[data-week-empty]');
  const moscow = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Moscow', year: 'numeric', month: '2-digit', day: '2-digit',
  });
  const dates = new Intl.DateTimeFormat('ru-RU', {
    timeZone: 'UTC', day: 'numeric', month: 'long', year: 'numeric',
  });
  const dayMs = 24 * 60 * 60 * 1000;
  let timer;

  function update() {
    const now = new Date();
    const today = moscow.format(now);
    const end = new Date(today + 'T00:00:00Z');
    const start = new Date(end.getTime() - 6 * dayMs);
    const first = start.toISOString().slice(0, 10);
    let visible = false;
    for (const group of days) {
      group.hidden = group.dataset.day < first || group.dataset.day > today;
      if (!group.hidden) visible = true;
    }
    heading.textContent = 'За последние 7 дней';
    range.textContent = dates.formatRange(start, end) + ' · МСК';
    empty.hidden = visible;
    clearTimeout(timer);
    const tomorrow = Date.parse(today + 'T00:00:00+03:00') + dayMs;
    timer = setTimeout(update, tomorrow - now.getTime());
  }
  update();
  document.addEventListener('visibilitychange', () => { if (!document.hidden) update(); });
})();

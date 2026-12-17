(() => {
  const page = document.querySelector('.comparison');
  const controls = page.querySelector('.controls');
  const buttons = [...controls.querySelectorAll('button')];
  const picker = controls.querySelector('select');
  const stories = [...page.querySelectorAll('article')];
  const versions = page.querySelectorAll('[data-version]');

  function display(mode) {
    for (const button of buttons) button.setAttribute('aria-pressed', button.value === mode);
    for (const item of versions) item.hidden = mode !== 'all' && item.dataset.version !== mode;
    page.classList.toggle('single', mode !== 'all');
  }

  function restore() {
    const mode = new URL(location.href).searchParams.get('v');
    display(buttons.some(button => button.value === mode) ? mode : 'all');
  }
  restore();
  window.addEventListener('popstate', restore);
  // On reload the browser may restore a pixel offset from the unfiltered page.
  window.addEventListener('pageshow', () => {
    const target = stories.find(story => '#' + story.id === location.hash);
    if (target) requestAnimationFrame(() => target.scrollIntoView());
  });
  controls.hidden = false;
  picker.onchange = () => {
    if (picker.value) location.hash = picker.value;
    picker.value = '';
  };

  for (const button of buttons) {
    button.onclick = () => {
      // Identify the story under the sticky controls before changing the layout.
      const line = controls.getBoundingClientRect().bottom + Math.min(innerHeight / 5, 135);
      // A short final story cannot scroll all the way up to the controls.
      const atEnd = scrollY + innerHeight >= document.documentElement.scrollHeight - 1;
      const target = page.querySelector('article:target');
      const current = atEnd
        ? (target && target.getBoundingClientRect().bottom > line ? target : stories.at(-1))
        : stories.find(story => story.getBoundingClientRect().bottom > line) || stories.at(-1);
      const reading = controls.getBoundingClientRect().top <= 1;
      display(button.value);
      const url = new URL(location.href);
      if (button.value === 'all') url.searchParams.delete('v');
      else url.searchParams.set('v', button.value);
      url.hash = reading ? current.id : '';
      history.replaceState(null, '', url);
      if (reading) current.scrollIntoView();
    };
  }
})();

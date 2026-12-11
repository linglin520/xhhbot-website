const theme = document.querySelector('#theme');
theme.value = document.documentElement.dataset.theme || 'auto';
theme.addEventListener('change', () => {
  if (theme.value === 'auto') delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = theme.value;
  try { localStorage.setItem('xhhbot-theme', theme.value); } catch {}
});

const search = document.querySelector('#search');
if (search) {
  const links = [...document.querySelectorAll('[data-category]')];
  const groups = [...document.querySelectorAll('.command-group')];
  const empty = document.querySelector('#empty');
  const count = document.querySelector('#result-count');
  const categories = document.querySelector('#categories');
  const narrow = matchMedia('(max-width: 720px)');
  const chooseLayout = () => { categories.open = !narrow.matches; };
  chooseLayout();
  narrow.addEventListener('change', chooseLayout);

  function render() {
    const requested = new URL(location.href).searchParams.get('category');
    const selected = groups.some(group => group.id === requested) ? requested : 'all';
    const query = search.value.normalize('NFKC').trim().toLocaleLowerCase().split(/\s+/u);
    let visible = 0;
    for (const group of groups) {
      let matches = 0;
      for (const row of group.querySelectorAll('.command')) {
        const text = row.querySelector('.command-content').textContent.normalize('NFKC').toLocaleLowerCase();
        row.hidden = !query.every(word => text.includes(word));
        if (!row.hidden) matches++;
      }
      group.hidden = matches === 0 || (selected !== 'all' && selected !== group.id);
      if (!group.hidden) visible += matches;
    }
    for (const link of links) {
      if (link.dataset.category === selected) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
    count.textContent = visible + ' 条指令';
    empty.hidden = visible !== 0;
  }

  for (const link of links) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      const url = new URL(location.href);
      if (link.dataset.category === 'all') url.searchParams.delete('category');
      else url.searchParams.set('category', link.dataset.category);
      url.hash = '';
      history.pushState(null, '', url);
      render();
      if (narrow.matches) categories.open = false;
      search.focus({preventScroll: true});
    });
  }
  search.addEventListener('input', render);
  addEventListener('popstate', render);
  render();
}

for (const button of document.querySelectorAll('[data-copy]')) {
  button.addEventListener('click', async () => {
    const label = document.querySelector('#clipboard-status');
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      button.textContent = '已复制';
      label.textContent = '指令已复制';
    } catch {
      button.textContent = '请手动复制';
      label.textContent = '复制失败，请选中指令文本手动复制';
    }
    clearTimeout(button.copyTimer);
    button.copyTimer = setTimeout(() => { button.textContent = '复制'; }, 1800);
  });
}
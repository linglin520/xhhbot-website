(() => {
  try {
    const value = localStorage.getItem('xhhbot-theme');
    if (value === 'dark' || value === 'light') document.documentElement.dataset.theme = value;
  } catch {}
})();
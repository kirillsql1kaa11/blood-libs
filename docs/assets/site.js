document.documentElement.classList.add('js');
const english = document.documentElement.lang === 'en';
const langLink = document.querySelector('.locale');
function preserveSection() {
  const url = new URL(langLink.href);
  url.hash = location.hash;
  langLink.href = url.href;
}
preserveSection();
window.addEventListener('hashchange', preserveSection);
document.querySelectorAll('button.copy').forEach(button => {
  const label = button.textContent;
  let timer;
  button.addEventListener('click', async () => {
    const code = button.closest('.code').querySelector('pre code');
    clearTimeout(timer);
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = english ? 'Copied' : 'Готово';
    } catch {
      const selection = window.getSelection();
      if (selection) {
        const range = document.createRange();
        range.selectNodeContents(code);
        selection.removeAllRanges();
        selection.addRange(range);
      }
      button.textContent = english ? 'Select & copy' : 'Скопируйте текст';
    }
    timer = setTimeout(() => { button.textContent = label; }, 2000);
  });
});
if ('IntersectionObserver' in window) {
  const sections = [...document.querySelectorAll('.content section[id]')];
  const links = [...document.querySelectorAll('.index a')];
  const active = new Set();
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => active[entry.isIntersecting ? 'add' : 'delete'](entry.target));
    const first = sections.find(section => active.has(section));
    if (!first) return;
    links.forEach(link => {
      const current = link.hash === '#' + first.id;
      link.classList.toggle('active', current);
      if (current) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    });
  }, { rootMargin: '0px 0px -35% 0px' });
  sections.forEach(section => observer.observe(section));
}

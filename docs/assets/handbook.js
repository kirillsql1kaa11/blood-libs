// The catalog remains fifteen plain links when JavaScript is unavailable.
(() => {
  if (!document.body.hasAttribute('data-catalog')) return;
  const cards = [...document.querySelectorAll('.bookgrid .pkg')];
  const known = new Set(cards.map(el => el.dataset.name));
  const legacy = () => {
    const old = location.hash.slice(1);
    const slug = old === 'bui' ? 'ui' : old;
    const dest = known.has(slug) ? 'packages/' + slug + '/'
      : ['start','demo','build'].includes(old) ? 'guide/' + old + '/' : null;
    if (dest) location.replace(new URL(dest, document.baseURI));
  };
  legacy();
  addEventListener('hashchange',legacy);
  const input = document.getElementById('search'), group = document.getElementById('group');
  function filter() {
    const q = input.value.toLocaleLowerCase().trim();
    let matches = 0;
    for (const card of cards) {
      card.hidden = (group.value !== '' && card.dataset.group !== group.value)
        || !card.textContent.toLocaleLowerCase().includes(q);
      if (!card.hidden) matches++;
    }
    document.getElementById('matches').value = matches+' / '+cards.length;
    document.getElementById('nomatch').hidden = matches !== 0;
  }
  input.addEventListener('input',filter);
  group.addEventListener('change',filter);
  document.querySelector('.bookfilters').hidden = false;
  filter();
})();

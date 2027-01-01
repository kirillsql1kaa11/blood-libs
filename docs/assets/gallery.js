(() => {
  const ru = document.documentElement.lang === 'ru';
  const t = (r, e) => ru ? r : e;
  const text = {
    card: [t('Карточка', 'Card'), t('Заголовок и описание на одной поверхности. Выберите пример, чтобы заменить содержимое.', 'A title and description on one surface. Choose a preset to change its contents.')],
    toggle: [t('Переключатель', 'Toggle'), t('Нажмите переключатель. Приложение получает сообщение и само меняет состояние.', 'Flip the switch. The application receives a message and owns the checked state.')],
    primary: [t('Кнопка', 'Primary button'), t('Основное действие во всю ширину. Отключённая кнопка не отправляет сообщение.', 'A full-width primary action. A disabled button sends no message.')],
    progress: [t('Индикатор', 'Progress bar'), t('Полоса высотой 8 пунктов. Регулируйте долю выполнения и ширину полосы.', 'An 8-point track. Adjust its completion fraction and layout width.')]
  };
  const presets = [
    [t('Отчёт', 'Report'), t('Готов к экспорту', 'Ready to export')],
    [t('Черновик', 'Draft'), t('Последние правки ещё не сохранены', 'Recent changes have not been saved')],
    [t('Архив', 'Archive'), t('Экспорт завершён', 'Export complete')]
  ];
  const $ = id => document.getElementById(id);
  const el = (tag, cls, value) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (value !== undefined) n.textContent = value;
    return n;
  };
  const model = { key: 'card', dark: true, preset: 0, checked: false, enabled: true, value: 75, width: 280, count: 0 };
  const extra = window.BloodGallery;
  const advanced = window.BloodGalleryAdvanced;
  const workspace = window.BloodGalleryWorkspace;
  const visual = window.BloodVisual05;
  const atelier = window.BloodAtelier;
  function providerFor(k) { return atelier.has(k) ? atelier : visual.has(k) ? visual : workspace.has(k) ? workspace : advanced.has(k) ? advanced : extra; }
  let lifecycle = new AbortController();
  const links = [...document.querySelectorAll("[data-select]")];
  const keys = links.map(a => a.dataset.select);
  let refreshExtra = null;
  const preview = $('preview');
  const controls = $('settings');
  const toggleLabel = t('Уведомления', 'Notifications');
  const exportLabel = t('Экспорт', 'Export');
  const bool = n => n ? 'true' : 'false';
  const quote = JSON.stringify;
  function showCode() {
    if (refreshExtra) { refreshExtra(); return; }
    const dark = bool(model.dark), [title, body] = presets[model.preset];
    const args = {
      card: ['"file"', quote(title), quote(body), dark],
      toggle: ['"alerts"', quote(toggleLabel), bool(model.checked), dark, '.Toggle'],
      primary: ['"export"', quote(exportLabel), dark, bool(model.enabled), '.Export'],
      progress: ['"progress"', (model.value / 100).toFixed(2), model.width.toFixed(1), dark]
    }[model.key];
    const code = $('snippet');
    const parts = [];
    function token(cls, value) { parts.push(el('span', cls, value)); }
    if (model.key === 'toggle' || model.key === 'primary') {
      token('kw','@derive'); token('', '(Copy, Eq) '); token('kw', 'enum'); token('', ' Msg { ' + (model.key === 'primary' ? 'Export' : 'Toggle') + ' }\n\n');
    }
    token('sym','bui'); token('', '.' + model.key + '(\n    '); token('kw','mut'); token('', ' v, ');
    args.forEach((value,i) => {
      token(value.startsWith('"') ? 'str' : (/^(true|false)$/.test(value) ? 'kw' : /\d/.test(value) ? 'num' : ''), value);
      if (i !== args.length-1) token('', ', ');
      if (i===1 && model.key !== 'progress') token('', '\n    ');
    });
    token('', '\n)');
    code.replaceChildren(...parts);
  }
  function field(key, label, element) {
    element.id = key;
    const wrap = el('div', 'g-field');
    const cap = el('label', '', label);
    cap.htmlFor = key;
    wrap.append(cap, element);
    controls.append(wrap);
    return wrap;
  }
  function renderChecked() {
    const sw = $('toggle-demo');
    sw.setAttribute('aria-checked', String(model.checked));
    const status = $('g-state');
    status.textContent = model.checked ? t('Включено','On') : t('Выключено','Off');
    showCode();
  }
  function renderCount() {
    $('primary-demo').disabled = !model.enabled;
    $('g-state').textContent = t('Сообщений .Export: ', '.Export messages: ') + model.count;
    showCode();
  }
  function renderProgress() {
    $('track').style.width = model.width + 'px';
    $('track').setAttribute('aria-valuenow', model.value);
    $('fill').style.width = model.value + '%';
    $('g-state').textContent = model.value + '%';
    $('g-value-out').textContent = model.value+'%';
    $('g-width-out').textContent = String(model.width);
    showCode();
  }
  function range(key,label,outId,min,max,step,mKey) {
    const input=el('input'); input.type='range'; input.min=min; input.max=max; input.step=step; input.value=model[mKey];
    const wrap = field(key,label,input);
    const out=el('output'); out.id=outId; out.setAttribute('for',key);
    wrap.querySelector('label').append(out);
    input.addEventListener('input', () => { model[mKey]=Number(input.value); renderProgress(); });
  }
  function createPreview(key) {
    lifecycle.abort(); lifecycle = new AbortController();
    controls.replaceChildren(); preview.replaceChildren(); refreshExtra = null;
    const note = $('g-extra-note'); note.hidden = true; note.textContent = '';
    const provider = providerFor(key);
    if (provider.has(key)) {
      refreshExtra = provider.render(key,{ preview, controls, field, el, note, code:$('snippet'), theme:()=>model.dark, signal:lifecycle.signal });
      refreshExtra(); return;
    }
    if (key === 'card') {
      const card = el('div','g-ui-card');
      const heading = el('strong'), body = el('span');
      card.append(heading,body); preview.append(card);
      const select = el('select');
      presets.forEach(([title],i) => {const option = el('option','',title); option.value=i; select.append(option);});
      select.value = model.preset;
      field('g-preset', t('Содержимое', 'Content preset'), select);
      const render = () => { [heading.textContent, body.textContent] = presets[model.preset]; showCode(); };
      select.addEventListener('change',()=> {model.preset=Number(select.value); render();}); render();
    } else if (key === 'toggle') {
      const sw=el('button','g-switch'); sw.type='button'; sw.id='toggle-demo'; sw.setAttribute('role','switch');
      const rail=el('span','g-rail'); rail.setAttribute('aria-hidden','true'); rail.append(el('i'));
      sw.append(rail, el('span','',toggleLabel));
      const status = el('span','g-state'); status.id='g-state'; status.setAttribute('aria-hidden','true');
      preview.append(sw,status);
      sw.addEventListener('click',() => {model.checked=!model.checked; renderChecked();});
      renderChecked();
    } else if (key === 'primary') {
      const button=el('button','g-primary',exportLabel); button.type='button'; button.id='primary-demo';
      const status=el('span','g-state'); status.id='g-state'; status.setAttribute('role','status');
      preview.append(button,status);
      const enabled=el('input'); enabled.type='checkbox'; enabled.checked=model.enabled;
      field('g-enabled',t('Кнопка активна','Button enabled'),enabled);
      enabled.addEventListener('change',() => {model.enabled=enabled.checked; renderCount();});
      button.addEventListener('click',() => {if(model.enabled) {model.count++; renderCount();}});
      renderCount();
    } else {
      const track=el('div','g-track'); track.id='track'; track.setAttribute('role','progressbar'); track.setAttribute('aria-valuemin','0'); track.setAttribute('aria-valuemax','100'); track.setAttribute('aria-label', text.progress[0]);
      const fill=el('div'); fill.id='fill'; track.append(fill); preview.append(track);
      const status=el('span','g-state'); status.id='g-state'; status.setAttribute('aria-hidden','true'); preview.append(status);
      range('g-value', t('Выполнено','Completion'), 'g-value-out',0,100,1,'value');
      range('g-width', t('Ширина (пт)','Width (pt)'), 'g-width-out',80,360,1,'width');
      renderProgress();
    }
  }
  function renderRoute() {
    const key = location.hash.slice(1);
    model.key = keys.includes(key) ? key : 'atelier';
    document.querySelectorAll('[data-select]').forEach(a => {
      if(a.dataset.select === model.key) a.setAttribute('aria-current','true'); else a.removeAttribute('aria-current');
    });
    $('g-index').textContent = String(keys.indexOf(model.key)+1).padStart(2,'0')+' / '+keys.length;
    [$('g-title').textContent,$('g-desc').textContent] = text[model.key] || [$(model.key).querySelector('strong').textContent,providerFor(model.key).details(model.key)];
    const keyPart = model.key;
    const guide = atelier.has(keyPart) ? atelier.guide(keyPart) : visual.has(keyPart) ? visual.guide(keyPart) : workspace.has(keyPart) ? workspace.guide(keyPart) : ['input','select','checkbox','radio','slider'].includes(keyPart) ? 'forms'
      : ['modal','tabs','sidebar','drag','page'].includes(keyPart) ? 'navigation'
      : ['loader','surface','appearance'].includes(keyPart) ? 'effects' : advanced.has(keyPart) ? 'advanced' : 'README';
    $('g-reference').href = 'https://github.com/kirillsql1kaa11/blood-libs/blob/main/blood-ui/'+guide+'.md';
    createPreview(model.key);
  }
  links.forEach(a => a.addEventListener('click', e => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button !== 0) return;
    e.preventDefault();
    if (location.hash !== a.hash) {
      history.pushState(null, '', a.hash);
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    }
    $('g-title').focus({preventScroll:true});
  }));
  function filterCatalog() {
    const query = $('g-search').value.trim().toLocaleLowerCase();
    let count = 0;
    document.querySelectorAll('.g-group').forEach(group => {
      let visible = 0;
      group.querySelectorAll('[data-select]').forEach(a => {
        a.hidden = ![a.textContent,a.dataset.select,group.querySelector('h3').textContent].join(' ').toLocaleLowerCase().includes(query);
        if (!a.hidden) visible++;
      });
      group.hidden = visible===0; count += visible;
    });
    $('g-total').textContent = '/ ' + count;
    const result = $('g-results');
    result.hidden = !query;
    result.textContent = count ? t('Найдено: ','Matches: ') + count : t('Совпадений нет. Попробуйте имя API.', 'No matches. Try an API name.');
  }
  $('g-search').addEventListener('input',filterCatalog);
  $('g-search').addEventListener('keydown',e => {
    if (e.key === 'Escape') { e.currentTarget.value=''; filterCatalog(); }
    else if (e.key==='Enter') { const first=links.find(a=>!a.hidden); if(first) first.click(); }
  });
  $('theme').value='dark';
  const systemColor = matchMedia('(prefers-color-scheme: dark)');
  function theme() {model.dark = $('theme').value === 'system' ? systemColor.matches : $('theme').value === 'dark'; $('stage').dataset.theme = model.dark ? 'dark' : 'light'; showCode();}
  const systemMotion = matchMedia('(prefers-reduced-motion: reduce)');
  function syncMotion() {
    $('stage').dataset.reduce = String(advanced.reduce());
    if (advanced.reduce()) $('preview').getAnimations({subtree:true}).forEach(animation => animation.cancel());
    if (refreshExtra) refreshExtra();
  }
  systemMotion.addEventListener('change', syncMotion);
  syncMotion();
  $('theme').addEventListener('change',theme);
  systemColor.addEventListener('change',() => { if ($('theme').value === 'system') theme(); });
  window.addEventListener('hashchange',renderRoute);
  renderRoute(); theme();
})();

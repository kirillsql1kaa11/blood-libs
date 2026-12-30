(() => {
  const ru = document.documentElement.lang === 'ru';
  const t = (r, e) => ru ? r : e;
  const descriptions = {
    context: t('Откройте меню правой кнопкой, обычным нажатием или Shift+F10. Выберите действие стрелками.', 'Open the menu with a right-click, a click or Shift+F10. Move through its actions with the arrow keys.'),
    tooltip: t('Наведите курсор или сфокусируйте кнопку, чтобы прочитать подсказку. Нажмите, чтобы закрепить её.', 'Hover or focus the button for a hint. Activate it to pin the hint in place.'),
    calendar: t('Выберите день. Перелистывание сохраняет число, пока оно есть в выбранном месяце.', 'Pick a day. Changing month keeps the day number, clamped to the length of the new month.'),
    color: t('Соберите оттенок тремя каналами RGB. Образец и код меняются вместе.', 'Mix a color from three RGB channels. The swatch and the code update together.'),
    table: t('Нажмите заголовок, чтобы отсортировать строки по этому столбцу. Повторное нажатие меняет порядок.', 'Select a column heading to sort the rows. Select it again to reverse the order.'),
    searchbar: t('Найдите пакет по фрагменту названия. Поле передаёт запрос приложению, а приложение фильтрует данные.', 'Find a package by part of its name. The field emits a query; the application filters the data.'),
    identity: t('Сравните форму аватара с инициалами и смысловые цвета бейджа без загрузки изображений.', 'Pair an initials avatar with a semantic status badge. No image upload is needed.'),
    accordion: t('Откройте раздел, чтобы прочитать подробности, и снова сверните его тем же заголовком.', 'Open a section to read its details. Activate the same heading again to collapse it.'),
    skeleton: t('Пока нет данных, место занимает скелетон. Смените раскладку или покажите результат.', 'Reserve the content’s space while it loads. Switch layout, then reveal the finished content.'),
    palette: t('Нажмите Ctrl+K (⌘K на Mac), введите часть названия и выполните команду. Esc закрывает палитру.', 'Press Ctrl+K (⌘K on Mac), type part of a name, and run a command. Escape closes the palette.'),
    toolbar: t('Переключите инструмент. Выбранная кнопка передаётся приложению как индекс.', 'Switch the active tool. The selected button is reported to the app as an index.'),
    appearance: t('Соберите тему: системный режим, свой акцент, радиус и движение. Проверьте реакцию кнопки.', 'Compose a theme: system mode, custom accent, corner radius and motion. Try the button to see it respond.')
  };
  const state = Object.create(null);
  const preference = { accent:'#e14265', radius:10, reduce:false };
  const systemMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const systemDark = matchMedia('(prefers-color-scheme: dark)');
  const reduce = () => preference.reduce || systemMotion.matches;
  const q = s => JSON.stringify(String(s).replaceAll('$', () => '$$'));
  const arr = xs => '[' + xs.map(q).join(', ') + ']';
  const num = n => Number(n).toFixed(1);
  const rgbText = rgb => '#' + rgb.map(c => c.toString(16).padStart(2,'0')).join('').toUpperCase();
  const packages = ['blood-clipboard','blood-docx','blood-gamepad','blood-notify','blood-tray','blood-ui','blood-updater','blood-xlsx'];
  const date = (year, month, day) => {
    const d = new Date(0);
    d.setUTCHours(12,0,0,0); d.setUTCFullYear(year, month - 1, day);
    return d;
  };
  function render(key, { preview, field, el, note, code, theme, signal }) {
    const s = state[key] ??= {};
    const stage = el('div','gx ga');
    preview.append(stage);
    const bind = (node,event,handler) => node.addEventListener(event,handler,{signal});
    const add = (tag,cls,label) => el(tag,cls,label);
    const button = (label,fn,cls='gx-btn') => {
      const n = add('button',cls,label); n.type='button';
      if (fn) bind(n,'click',fn);
      return n;
    };
    const status = () => { const n=add('span','gx-status'); n.setAttribute('role','status'); return n; };
    const select = (id,label,options,initial,change) => {
      const n=add('select'); options.forEach(([v,txt])=>{const o=add('option','',txt);o.value=v;n.append(o);});
      n.value=initial; field('ga-'+id,label,n);bind(n,'change',()=>{change(n.value);refresh();});return n;
    };
    const checkbox = (id,label,initial,change) => {
      const n=add('input');n.type='checkbox';n.checked=initial;field('ga-'+id,label,n);bind(n,'change',()=>{change(n.checked);refresh();});return n;
    };
    const inlineNote = msg => {note.hidden=false;note.textContent=msg;};
    const eyebrow = msg => stage.append(add('span','gx-eyebrow',msg));
    const keyIndex = (key,i,len) => ({ArrowDown:(i+1)%len,ArrowUp:(i+len-1)%len,ArrowRight:(i+1)%len,ArrowLeft:(i+len-1)%len,Home:0,End:len-1})[key];
    const dark = () => String(theme());
    let source = () => '', updateTheme = () => {};
    function refresh() {updateTheme();window.BloodGallery.paintCode(code,source());}
    if (key === 'context') {
      const label=t('Действия с файлом','File actions'), actions=[t('Открыть','Open'),t('Дублировать','Duplicate'),t('В архив','Archive')];
      const out=status(), box=add('div','ga-menu-box'), menu=add('div','ga-menu'); s.open=false;
      const trigger=button(label+'  ⋯',()=>toggle(!s.open),'ga-file');
      trigger.setAttribute('aria-haspopup','menu');trigger.setAttribute('aria-controls','ga-menu');
      menu.setAttribute('role','menu');menu.setAttribute('aria-label',label);menu.id='ga-menu';
      const entries=actions.map((x,i)=>{const b=button(x,()=>{s.last=i;toggle(false,true);out.textContent=t('Выбрано: ','Selected: ')+x;},'gx-menu-item');b.setAttribute('role','menuitem');b.tabIndex=-1;menu.append(b);return b;});
      function toggle(open,focus=false) {s.open=open;menu.hidden=!open;trigger.setAttribute('aria-expanded',String(open));if(open)entries[0].focus();else if(focus)trigger.focus();refresh();}
      bind(trigger,'contextmenu',e=>{e.preventDefault();toggle(true);});
      bind(trigger,'keydown',e=>{if((e.shiftKey&&e.key==='F10')||e.key==='ContextMenu'||e.key==='ArrowDown'){e.preventDefault();toggle(true);}});
      bind(menu,'keydown',e=>{const i=keyIndex(e.key,entries.indexOf(document.activeElement),entries.length);if(i!==undefined){e.preventDefault();entries[i].focus();}else if(e.key==='Escape'){e.preventDefault();toggle(false,true);}});
      bind(box,'focusout',e=>{if(s.open&&!box.contains(e.relatedTarget))toggle(false);});
      bind(document,'pointerdown',e=>{if(s.open&&!box.contains(e.target))toggle(false);});
      eyebrow('FIELD-NOTES.DOCX');box.append(trigger,menu);stage.append(box,out);toggle(false);
      if (s.last!==undefined) out.textContent=t('Выбрано: ','Selected: ')+actions[s.last];
      source=()=> 'bui.context_menu(mut v, "file", '+q(label)+',\n    '+arr(actions)+', '+s.open+', '+dark()+',\n    .Open, .Close, |i| Msg.Pick(i))';
    }
    if (key === 'tooltip') {
      const label=t('История файла','File history'),hint=t('Показывает сохранённые версии документа.','Shows the saved versions of this document.');
      s.pinned??=false;let hovering=false,focused=false,dismissed=false;
      const wrap=add('div','ga-tip-box'),tip=add('span','ga-tip',hint);tip.id='ga-tip';tip.setAttribute('role','tooltip');
      const open=button(label+'  ?',()=>{s.pinned=!s.pinned;dismissed=!s.pinned;draw();});
      open.setAttribute('aria-describedby',tip.id);
      function draw(){tip.hidden=!(s.pinned||(!dismissed&&(hovering||focused)));open.setAttribute('aria-pressed',String(s.pinned));refresh();}
      bind(open,'pointerenter',()=>{hovering=true;dismissed=false;draw();});bind(open,'pointerleave',()=>{hovering=false;draw();});
      bind(open,'focus',()=>{focused=true;dismissed=false;draw();});bind(open,'blur',()=>{focused=false;draw();});
      bind(open,'keydown',e=>{if(e.key==='Escape'){s.pinned=false;dismissed=true;draw();}});
      wrap.append(open,tip);stage.append(wrap);draw();
      source=()=> 'bui.tooltip(mut v, "history", '+q(label)+',\n    '+q(hint)+', '+s.pinned+', '+dark()+', .Toggle)';
    }
    if (key === 'calendar') {
      s.year??=2026;s.month??=12;s.day??=30;
      const format=(d,opts)=>new Intl.DateTimeFormat(ru?'ru-RU':'en-GB',{...opts,timeZone:'UTC'}).format(d);
      const shell=add('div','ga-calendar'), head=add('div','ga-calendar-head'),month=add('strong'), grid=add('div','ga-days'),label=status();
      month.setAttribute('aria-live','polite');grid.setAttribute('role','group');grid.setAttribute('aria-label',t('Дни месяца','Days of month'));
      const prev=button('‹',()=>shift(-1)), next=button('›',()=>shift(1));
      prev.setAttribute('aria-label',t('Предыдущий месяц','Previous month'));next.setAttribute('aria-label',t('Следующий месяц','Next month'));
      head.append(prev,month,next);const weekdays=add('div','ga-week');weekdays.setAttribute('aria-hidden','true');
      for(let i=0;i<7;i++)weekdays.append(add('span','',format(date(2024,1,1+i),{weekday:'short'})));
      shell.append(head,weekdays,grid);stage.append(shell,label);
      function set(d,focus) {if(d.getUTCFullYear()<1||d.getUTCFullYear()>9999)return;s.year=d.getUTCFullYear();s.month=d.getUTCMonth()+1;s.day=d.getUTCDate();draw(focus);}
      function shift(n,focus=false){const d=date(s.year,s.month+n,1);set(date(d.getUTCFullYear(),d.getUTCMonth()+1,Math.min(s.day,date(s.year,s.month+n+1,0).getUTCDate())),focus);}
      function draw(focus=false){
        const d=date(s.year,s.month,s.day);month.textContent=format(d,{month:'long',year:'numeric'});label.textContent=format(d,{dateStyle:'long'});
        prev.disabled=s.year===1&&s.month===1;next.disabled=s.year===9999&&s.month===12;
        grid.replaceChildren();
        const offset=(date(s.year,s.month,1).getUTCDay()+6)%7,days=date(s.year,s.month+1,0).getUTCDate();
        for(let i=1;i<=days;i++){const b=add('button','ga-day',String(i));b.type='button';b.dataset.day=i;b.setAttribute('aria-pressed',String(i===s.day));b.tabIndex=i===s.day?0:-1;
          b.setAttribute('aria-label',format(date(s.year,s.month,i),{dateStyle:'long'}));if(i===1)b.style.gridColumnStart=String(offset+1);grid.append(b);}
        if(focus)grid.querySelector('[aria-pressed=true]').focus();refresh();
      }
      bind(grid,'click',e=>{const b=e.target.closest('button[data-day]');if(b)set(date(s.year,s.month,Number(b.dataset.day)),true);});
      bind(grid,'keydown',e=>{
        if(e.key==='PageUp'||e.key==='PageDown'){e.preventDefault();shift(e.key==='PageUp'?-1:1,true);return;}
        const weekday=(date(s.year,s.month,s.day).getUTCDay()+6)%7;
        const delta={ArrowLeft:-1,ArrowRight:1,ArrowDown:7,ArrowUp:-7,Home:-weekday,End:6-weekday}[e.key];
        if(delta!==undefined){e.preventDefault();set(date(s.year,s.month,s.day+delta),true);}
      });
      source=()=> 'bui.calendar(mut v, "release", bui.CalendarDate {\n    year: '+s.year+', month: '+s.month+', day: '+s.day+'\n}, '+dark()+', |d| Msg.Date(d))';
      draw();
    }
    if (key === 'color') {
      s.channels??=[185,30,65];const panel=add('div','ga-mixer'),swatch=add('div','ga-swatch'),hex=add('output','ga-hex');swatch.setAttribute('aria-hidden','true');
      const top=add('div','ga-color-head');top.append(swatch,hex);panel.append(top);
      ['R','G','B'].forEach((ch,i)=>{const row=add('label','ga-channel'),n=add('input'),out=add('output');n.type='range';n.min=0;n.max=255;n.step=1;n.value=s.channels[i];n.id='ga-color-'+ch;
        const title=add('span','',ch);n.setAttribute('aria-label',[t('Красный','Red'),t('Зелёный','Green'),t('Синий','Blue')][i]);out.htmlFor=n.id;row.append(title,n,out);panel.append(row);
        const draw=()=>{s.channels[i]=Number(n.value);out.textContent=n.value;hex.textContent=rgbText(s.channels);swatch.style.backgroundColor=hex.textContent;refresh();};bind(n,'input',draw);draw();
      });stage.append(panel);
      source=()=> 'bui.color_picker(mut v, "accent", bui.RgbValue {\n    r: '+s.channels[0]+', g: '+s.channels[1]+', b: '+s.channels[2]+'\n}, '+dark()+', |edit| Msg.Color(edit))';
      inlineNote(t('Сообщение содержит изменение одного канала. В обработчике примените его к текущему цвету: bui.apply_rgb(rgb, edit).', 'Each message changes one channel. In your update handler, apply it to the current color with bui.apply_rgb(rgb, edit).'));
    }
    if (key === 'table') {
      const heads=[t('Пакет','Package'),t('Группа','Group')],rows=[['blood-ui','UI'],['blood-gamepad','OS'],['blood-xlsx','Office'],['blood-docx','Office']];
      s.column??=0;s.descending??=false;
      const tbl=add('table','ga-table'),cap=add('caption','',t('Каталог библиотек','Library catalog')),thead=add('thead'),tr=add('tr'),body=add('tbody'),ths=[];
      heads.forEach((v,i)=>{const th=add('th');th.scope='col';const b=button(v,()=>{s.descending=i===s.column?!s.descending:false;s.column=i;draw();},'ga-sort');
        th.append(b);ths.push(th);tr.append(th);});thead.append(tr);tbl.append(cap,thead,body);stage.append(tbl);
      function draw(){ths.forEach((th,i)=>{if(i===s.column)th.setAttribute('aria-sort',s.descending?'descending':'ascending');else th.removeAttribute('aria-sort');});
        const list=rows.slice().sort((a,b)=>(a[s.column]<b[s.column]?-1:a[s.column]>b[s.column]?1:0)*(s.descending?-1:1));
        body.replaceChildren(...list.map(row=>{const tr=add('tr');row.forEach(x=>tr.append(add('td','',x)));return tr;}));refresh();}
      source=()=> 'bui.sort_table(mut v, "packages", '+arr(heads)+',\n    '+arr(rows.flat())+',\n    bui.TableSort { column: '+s.column+', descending: '+s.descending+' },\n    '+dark()+', |sort| Msg.Sort(sort))';draw();
    }
    if (key === 'searchbar') {
      s.query??='';const label=t('Поиск пакетов','Search packages'),wrap=add('div','ga-searchline'),box=add('input','gx-input');box.type='search';box.maxLength=80;box.autocomplete='off';box.value=s.query;box.id='ga-query';
      const lbl=add('label','gx-caption',label);lbl.htmlFor=box.id;const out=status(),results=add('ul','ga-results');
      const clear=button(t('Сбросить','Clear'),()=>{box.value='';box.focus();draw();});
      wrap.append(box,clear);stage.append(lbl,wrap,out,results);
      function draw(){s.query=box.value;const matches=packages.filter(p=>p.includes(s.query.trim().toLowerCase()));
        results.replaceChildren(...matches.map(p=>add('li','',p)));out.textContent=t('Найдено: ','Matches: ')+matches.length;clear.disabled=!s.query;refresh();}
      bind(box,'input',draw);
      source=()=> 'bui.search_bar(mut v, "find", '+q(label)+', '+q(s.query)+',\n    '+dark()+', |move s| Msg.Query(move s), .Clear)'; draw();
    }
    if (key === 'identity') {
      s.shape??='Circle';s.tone??='Ok';
      const tones=[['Neutral',t('Черновик','Draft')],['Accent',t('Новое','New')],['Ok',t('Готово','Ready')],['Warn',t('Проверка','Review')],['Danger',t('Ошибка','Error')],['Link',t('Ссылка','Link')]];
      const card=add('div','ga-identity-card'),face=add('span','ga-avatar','BL'),info=add('div'),name=add('strong','','Blood Labs'),badge=add('span','ga-badge');
      face.setAttribute('aria-hidden','true');info.append(add('span','gx-eyebrow',t('РАБОЧАЯ ГРУППА','WORKGROUP')),name,badge);card.append(face,info);stage.append(card);
      function draw(){face.dataset.shape=s.shape;badge.dataset.tone=s.tone;badge.textContent=tones.find(([v])=>v===s.tone)[1];}
      select('shape',t('Аватар','Avatar'),[['Circle',t('Круг','Circle')],['Rounded',t('Скруглённый','Rounded')]],s.shape,v=>{s.shape=v;draw();});
      select('tone',t('Статус','Status'),tones,s.tone,v=>{s.tone=v;draw();});
      source=()=> 'bui.avatar(mut v, "author", "BL", .None, 42.0, .'+s.shape+', '+dark()+')\nbui.badge(mut v, "status", '+q(badge.textContent)+', .'+s.tone+', '+dark()+')';draw();
    }
    if (key === 'accordion') {
      s.open??=false;const title=t('Что входит в сборку?','What’s in the build?'),copy=t('Библиотека, исходники примера и нативные тесты.','The library, example source and native tests.');
      const card=add('div','ga-acc'),body=add('div','ga-acc-body',copy),h=add('h3'),trigger=button(title,()=>{s.open=!s.open;draw();},'ga-acc-toggle');
      body.id='ga-accordion-body';trigger.setAttribute('aria-controls',body.id);h.append(trigger);card.append(h,body);stage.append(card);
      function draw(){body.hidden=!s.open;trigger.setAttribute('aria-expanded',String(s.open));refresh();}
      source=()=> 'bui.accordion(mut v, "details", '+q(title)+', '+s.open+', '+dark()+', .Toggle, |mut v| {\n    v.text("body", '+q(copy)+', v.style(ui.Style {}))\n})';draw();
    }
    if (key === 'skeleton') {
      s.kind??='Article';s.loading??=true;const panel=add('div','ga-sk'),placeholder=add('div','ga-sk-placeholder'),result=add('div','ga-sk-result'),out=status();
      placeholder.setAttribute('aria-hidden','true');['head','line','line','line'].forEach(c=>placeholder.append(add('i',c)));
      panel.append(placeholder,result);stage.append(panel,out);
      function draw(){panel.dataset.layout=s.kind;panel.setAttribute('aria-busy',String(s.loading));placeholder.hidden=!s.loading;result.hidden=s.loading;
        const title=s.kind==='Article'?t('Заметки к релизу','Release notes'):'Blood Labs';
        result.replaceChildren(add('strong','',title),add('span','',s.kind==='Article'?t('Сборка готова к проверке.','The build is ready for review.'):t('Команда проекта','Project team')));
        out.textContent=s.loading?t('Загрузка…','Loading…'):t('Загружено','Loaded');}
      select('layout',t('Раскладка','Layout'),[['Article',t('Статья','Article')],['Profile',t('Профиль','Profile')]],s.kind,v=>{s.kind=v;draw();});
      checkbox('loading',t('Идёт загрузка','Loading'),s.loading,v=>{s.loading=v;draw();});
      source=()=> 'if '+s.loading+' {\n    bui.skeleton(mut v, "loading", .'+s.kind+', '+dark()+')\n} else {\n    bui.card(mut v, "content", '+q(result.firstChild.textContent)+', '+q(result.lastChild.textContent)+', '+dark()+')\n}';draw();
    }
    if (key === 'palette') {
      const commands=[t('Открыть документацию','Open documentation'),t('Скопировать путь','Copy path'),t('Сменить тему','Switch theme'),t('Сбросить макет','Reset layout')];
      const out=status(), dialog=add('dialog','gx-dialog ga-command'), header=add('div','gx-dialog-head'), title=add('strong','',t('Палитра команд','Command palette')), input=add('input','gx-input'), list=add('div','ga-command-list'), empty=add('div','gx-status'),help=add('div','gx-status',t('↑ ↓ выбор · Enter выполнить · Esc закрыть','↑ ↓ select · Enter run · Esc close'));
      s.open=false;s.query??='';s.active=0;let visible=[];
      title.id='ga-command-title';dialog.setAttribute('aria-labelledby',title.id);
      const opener=button(t('Открыть палитру','Open palette')+'  ⌘ / Ctrl+K',()=>open(),'gx-btn gx-prominent');opener.setAttribute('aria-haspopup','dialog');
      const closer=button(t('Закрыть','Close'),()=>close(),'gx-link');header.append(title,closer);input.type='text';input.autocomplete='off';input.maxLength=80;input.placeholder=t('Найти команду…','Find a command…');
      input.setAttribute('role','combobox');input.setAttribute('aria-label',input.placeholder);input.setAttribute('aria-controls','ga-command-options');input.setAttribute('aria-expanded','true');input.setAttribute('aria-autocomplete','list');list.setAttribute('role','listbox');list.id='ga-command-options';
      dialog.append(header,input,list,empty,help);stage.append(opener,out,dialog);
      const fold = x => x.replace(/[A-Z]/g,c=>c.toLowerCase());
      function paint(){s.query=input.value;
        visible=commands.map((name,i)=>({name,i})).filter(c=>fold(c.name).includes(fold(s.query)));
        s.active=Math.max(0,Math.min(s.active,visible.length-1));list.replaceChildren(...visible.map(({name,i},pos)=>{
          const b=add('button','gx-menu-item',name);b.type='button';b.setAttribute('role','option');b.tabIndex=-1;b.id='ga-cmd-'+i;b.dataset.index=i;b.setAttribute('aria-selected',String(pos===s.active));return b;}));
        if(visible.length)input.setAttribute('aria-activedescendant','ga-cmd-'+visible[s.active].i);else input.removeAttribute('aria-activedescendant');
        empty.textContent=visible.length?'':t('Нет совпадений','No matching commands');refresh();}
      function open(){if(dialog.open)return;s.open=true;s.query='';s.active=0;input.value='';dialog.showModal();input.focus();paint();}
      function close(){if(dialog.open)dialog.close();}
      function run(i){s.last=i;out.textContent=t('Команда: ','Command: ')+commands[i];close();}
      bind(dialog,'close',()=>{s.open=false;opener.focus({preventScroll:true});refresh();});
      bind(input,'input',()=>{s.active=0;paint();});
      bind(input,'keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(visible.length){s.active=(s.active+(e.key==='ArrowDown'?1:-1)+visible.length)%visible.length;paint();}}
        else if(e.key==='Enter'){e.preventDefault();if(visible[s.active]) run(visible[s.active].i);}});
      bind(list,'click',e=>{const b=e.target.closest('button[data-index]');if(b)run(Number(b.dataset.index));});
      bind(document,'keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.altKey&&e.key.toLowerCase()==='k'){e.preventDefault();if(!dialog.open)open();else input.focus();}});
      if(s.last!==undefined)out.textContent=t('Команда: ','Command: ')+commands[s.last];
      source=()=> 'bui.command_palette(mut v, "commands", '+s.open+', '+q(s.query)+',\n    '+arr(commands)+', '+dark()+', .Open, .Close,\n    |move s| Msg.Query(move s), |i| Msg.Pick(i))';
      inlineNote(t('Предпросмотр показывает выбранную команду и не меняет файлы или настройки устройства.', 'The preview reports the selected command. It does not change files or device settings.'));
    }
    if (key === 'toolbar') {
      s.i??=0;const items=[t('Правка','Edit'),t('Просмотр','Preview'),t('Сравнить','Compare')],bar=add('div','ga-tools'),out=status(),glyphs=['✎','◉','⇆'];
      bar.setAttribute('role','toolbar');bar.setAttribute('aria-label',t('Инструменты документа','Document tools'));
      const nodes=items.map((txt,i)=>{const b=button(txt,()=>pick(i),'ga-tool');b.prepend(add('span','',glyphs[i]));b.firstChild.setAttribute('aria-hidden','true');bar.append(b);
        bind(b,'keydown',e=>{const n=keyIndex(e.key,i,items.length);if(n!==undefined){e.preventDefault();pick(n);nodes[n].focus();}});return b;});
      function pick(i){s.i=i;nodes.forEach((b,j)=>{b.setAttribute('aria-pressed',String(i===j));b.tabIndex=i===j?0:-1;});out.textContent=t('Инструмент: ','Tool: ')+items[i];refresh();}
      eyebrow(t('ДОКУМЕНТ / ИНСТРУМЕНТЫ','DOCUMENT / TOOLS'));stage.append(bar,out);
      source=()=> 'bui.toolbar(mut v, "tools", '+arr(items)+',\n    .Some('+s.i+'), '+dark()+', |i| Msg.Pick(i))';pick(s.i);
    }
    if (key === 'appearance') {
      const card=add('div','ga-motion'),ey=add('span','gx-eyebrow',t('ТЕСТ ОФОРМЛЕНИЯ','THEME SAMPLE')), label=t('Предпросмотр','Preview'), hit=button(label,()=>{
        s.hits=(s.hits||0)+1;out.textContent=t('Нажатий: ','Activations: ')+s.hits;
        if(!reduce()&&hit.animate){hit.getAnimations().forEach(x=>x.cancel());hit.animate([{transform:'scale(.94)'},{transform:'scale(1.035)',offset:.6},{transform:'scale(1)'}],{duration:270,easing:'ease-out'});}
      },'ga-motion-hit'),out=status(),sample=add('strong','',t('Живой образец','Live sample'));card.append(ey,sample,hit,out);stage.append(card);
      out.textContent=t('Нажатий: ','Activations: ')+(s.hits||0);
      select('accent',t('Акцент','Accent'),[['#e14265',t('Кармин','Carmine')],['#4397c9',t('Лазурь','Azure')],['#8fae58',t('Олива','Olive')]],preference.accent,v=>{preference.accent=v;});
      const radius=add('input');radius.type='range';radius.min=0;radius.max=24;radius.step=1;radius.value=preference.radius;
      const f=field('ga-radius',t('Радиус, пт','Radius, pt'),radius),radout=add('output','',String(preference.radius));radout.htmlFor=radius.id;f.querySelector('label').append(radout);
      bind(radius,'input',()=>{preference.radius=Number(radius.value);radout.textContent=radius.value;refresh();});
      const reduced=checkbox('reduced',t('Отключить анимацию','Disable animation'),preference.reduce,v=>{preference.reduce=v;});
      function appearance(){const mode=document.getElementById('theme').value;const cn=mode==='system'?'.System':mode==='dark'?'.Dark':'.Light';
        return 'let prefs = bui.Appearance {\n    mode: '+cn+', accent: .Some(ui.Color.from_rgb(0x'+preference.accent.slice(1)+'u32, 1.0)),\n    radius: '+num(preference.radius)+', reduce_motion: '+preference.reduce+'\n}\nlet skin = bui.resolve_appearance(prefs, bui.SystemAppearance {\n    dark: .Some('+systemDark.matches+'), reduce_motion: .Some('+systemMotion.matches+')\n})\nbui.motion_button(mut v, "sample", '+q(label)+', skin, .Preview)';}
      source=appearance;
      updateTheme=()=>{card.style.setProperty('--ga-accent',preference.accent);card.style.setProperty('--ga-radius',preference.radius+'px');card.dataset.reduced=String(reduce());reduced.checked=reduce();reduced.disabled=systemMotion.matches;document.getElementById('stage').dataset.reduce=String(reduce());
        if(reduce())hit.getAnimations?.().forEach(x=>x.cancel());};
      bind(systemMotion,'change',refresh);bind(systemDark,'change',refresh);
      inlineNote(t('Для HTML-образца цвет системы и запрет движения сообщает браузер. В нативном приложении системную тему запрашивает хост; показанное значение — снимок, а не обращение к ОС.', 'The browser supplies system color and reduced motion in this HTML model. A native app asks its host for the system theme; the code here uses a snapshot, not an OS query.'));
    }
    return refresh;
  }
  window.BloodGalleryAdvanced=Object.freeze({has:key=>Object.hasOwn(descriptions,key),details:key=>descriptions[key],render,reduce});
})();

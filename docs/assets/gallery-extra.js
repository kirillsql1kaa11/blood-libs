(() => {
  const t = (ru, en) => document.documentElement.lang === 'ru' ? ru : en;
  const descriptions = {
    input:t('Введите имя проекта. Значение передаётся в модель приложения при каждом изменении.', 'Name the project. Each edit passes the new value to the application.'),
    select:t('Откройте список и выберите формат экспорта. Клавиши ↑ и ↓ перемещают фокус, Esc закрывает список.', 'Open the list and choose an export format. Move with ↑ or ↓ and dismiss with Esc.'),
    checkbox:t('Отметьте элемент. Для группы с частичным выбором попробуйте промежуточное состояние.', 'Check the item, or try the mixed state used for a partially selected group.'),
    radio:t('Выберите один режим. Между вариантами можно перемещаться стрелками.', 'Select exactly one layout. Arrow keys move between choices.'),
    slider:t('Установите масштаб перетаскиванием или стрелками. Значение и шаг видны в коде.', 'Set the zoom with a drag or the arrow keys. The call shows the value and step.'),
    modal:t('Откройте диалог по центру или в виде нижнего листа. Esc возвращает фокус к кнопке.', 'Try a centered dialog or a bottom sheet. Escape returns focus to the trigger.'),
    tabs:t('Переключайте разделы кнопкой мыши или стрелками. Активная вкладка принадлежит модели приложения.', 'Switch sections by clicking or with arrow keys. The application owns the selected tab.'),
    sidebar:t('Откройте панель слева или справа, затем выберите раздел проекта.', 'Open the drawer from either side, then pick a workspace section.'),
    drag:t('Перетащите файл в пустой слот. Можно также нажать на пустой слот или активировать слот клавишей Enter.', 'Drag the file into the empty slot. You can also click the empty slot or activate a focused slot with Enter.'),
    page:t('Перейдите на другую страницу. Разные ключи страниц запускают переход, который можно отключить.', 'Navigate between pages. Distinct page keys trigger a transition, unless reduced motion is enabled.'),
    loader:t('Сравните шесть индикаторов неопределённой длительности. Для известного процента используйте bui.progress.', 'Compare six indeterminate loaders. For a known completion fraction, use bui.progress.'),
    surface:t('Выберите материал. Независимо настройте радиус углов и силу тени.', 'Choose a material and tune its corner radius and shadow independently.')
  };
  const presets = {
    forms:[['Plain',t('Простой','Plain')],['Outlined',t('Контур','Outlined')],['Filled',t('Заливка','Filled')]],
    files:['DOCX','PDF','TXT'],
    layouts:[t('Список','List'),t('Сетка','Grid'),t('Плитки','Tiles')],
    pages:[t('Обзор','Overview'),t('Файлы','Files'),t('История','History')],
    info:[t('Проект готов к работе.','Your workspace is ready.'),t('В проекте три документа.','Your workspace has three documents.'),t('Последняя сборка сохранена.','The last build was saved.')]
  };
  const memory = new Map();
  const q = s => JSON.stringify(String(s).replaceAll('$', () => '$$'));
  const arr = values => '['+values.map(q).join(', ')+']';
  const f = n => Number(n).toFixed(1);
  function paintCode(node, source) {
    const frag=document.createDocumentFragment();
    for(const part of source.split(/("(?:[^"\\]|\\.)*"|\b(?:mut|move|let|false|true|enum|str|f32|u64|bui|ui)\b|\b\d+(?:\.\d+)?\b)/g)) {
      if(!part) continue;
      const n=document.createElement('span');
      n.className=part[0]==='"'?'str':/^\d/.test(part)?'num':/^(bui|ui)$/.test(part)?'sym':/^(mut|move|let|false|true|enum|str|f32|u64)$/.test(part)?'kw':'';
      n.textContent=part;frag.append(n);
    }
    node.replaceChildren(frag);
  }
  function render(key,{preview,field,el,note,code,theme}) {
    const m=memory.get(key)||{};
    memory.set(key,m);
    const defaults = { variant:'Plain', value:'Blood Studio', format:-1, check:'Unchecked', radio:0, zoom:50, step:5, open:false, tab:0, second:false, reducing:matchMedia('(prefers-reduced-motion: reduce)').matches,
      material:'Gradient',radius:16,shadow:25,loader:'Spinner',size:32,animate:!matchMedia('(prefers-reduced-motion: reduce)').matches };
    for (const [k,v] of Object.entries(defaults)) if(m[k]===undefined) m[k]=v;
    m.open=false;
    const dark=()=>String(theme());
    const stage = el('div','gx'); preview.append(stage);
    let snip=()=>'', sync=()=>paintCode(code,snip());
    const style=()=> 'bui.FormStyle { variant: .'+m.variant+', dark: '+dark()+' }';
    const val=(tag,cls,txt)=>el(tag,cls,txt);
    const button=(txt,fn,cls='gx-btn')=>{const x=val('button',cls,txt);x.type='button'; if(fn)x.addEventListener('click',fn);return x;};
    const option = (parent,value,title) => {const o=val('option','',title);o.value=value;parent.append(o);};
    const choose=(k,title,items,prop,onChange)=>{
      const s=el('select');items.forEach(([v,l])=>option(s,v,l));s.value=m[prop];field('gx-'+k,title,s);
      s.addEventListener('change',()=>{m[prop]=s.value;onChange();sync();});return s;
    };
    const sliderOpt=(k,title,min,max,step,prop,onChange)=>{
      const n=el('input');n.type='range';n.min=min;n.max=max;n.step=step;n.value=m[prop];
      const box=field('gx-'+k,title,n),out=el('output');box.firstChild.append(out);out.htmlFor=n.id;
      const update=()=>{m[prop]=Number(n.value);out.textContent=n.value;onChange();sync();};
      out.textContent=n.value;n.addEventListener('input',update);return n;
    };
    const checkOpt=(k,title,prop,onChange)=>{
      const n=el('input');n.type='checkbox';n.checked=m[prop];field('gx-'+k,title,n);n.addEventListener('change',()=>{m[prop]=n.checked;onChange();sync();});
    };
    const noteText=(a,b)=>{note.hidden=false;note.textContent=t(a,b);};
    const formKeys=['input','select','checkbox','radio','slider'];
    if(formKeys.includes(key)) {
      stage.classList.add('gx-form');stage.dataset.variant=m.variant;
      choose('variant',t('Оформление','Appearance'),presets.forms,'variant',()=>stage.dataset.variant=m.variant);
    }
    function heading(label,id) {
      const l=val(id?'label':'div','gx-caption',label);if(id)l.htmlFor=id;stage.append(l);return l;
    }
    function markBadge(){
      const n=val('div','gx-eyebrow',t('РАБОЧАЯ ОБЛАСТЬ','WORKSPACE'));stage.append(n);
    }
    function tabKeys(e, buttons, index, select) {
      const codes={ArrowRight:(index+1)%buttons.length,ArrowLeft:(index-1+buttons.length)%buttons.length,Home:0,End:buttons.length-1};
      if(Object.hasOwn(codes,e.key)){e.preventDefault();select(codes[e.key]);buttons[codes[e.key]].focus();}
    }
    if(key==='input'){
      const label=t('Имя проекта','Project name');
      heading(label,'gx-demo-input');
      const n=el('input','gx-input');n.id='gx-demo-input';n.type='text';n.value=m.value;n.maxLength=120;n.autocomplete='off';
      stage.append(n);n.addEventListener('input',()=>{m.value=n.value;sync();});
      snip=()=> 'bui.text_input(mut v, "name", '+q(label)+', '+q(m.value)+',\n    '+style()+',\n    |move value| .Edit { value: move value })';
    }
    if(key==='select'){
      const label=t('Формат экспорта','Export format'), hint=t('Выберите формат','Choose a format');
      heading(label,'gx-dropdown');
      const trigger=button('',null,'gx-trigger');trigger.id='gx-dropdown';trigger.setAttribute('aria-haspopup','listbox');trigger.setAttribute('aria-controls','gx-options');
      const list=el('div','gx-options');list.id='gx-options';list.setAttribute('role','listbox');list.setAttribute('aria-label',label);
      const opts=[];
      function update(focus=false){
        trigger.textContent=(presets.files[m.format]||hint)+'  ▾';trigger.setAttribute('aria-expanded',m.open);
        list.hidden=!m.open;opts.forEach((b,i)=>b.setAttribute('aria-selected',i===m.format));
        if(focus && m.open) opts[Math.max(m.format,0)].focus();
        sync();
      }
      trigger.addEventListener('click',()=>{m.open=!m.open;update(true);});
      trigger.addEventListener('keydown',e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();m.open=true;update(true);}});
      presets.files.forEach((v,i)=>{
        const b=button(v,()=>{m.format=i;m.open=false;update();trigger.focus();},'gx-option');b.setAttribute('role','option');opts.push(b);list.append(b);
        b.addEventListener('keydown',e=>{
          if(e.key==='Escape'){e.preventDefault();m.open=false;update();trigger.focus();return;}
          if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)){e.preventDefault();opts[({ArrowDown:(i+1)%3,ArrowUp:(i+2)%3,Home:0,End:2})[e.key]].focus();}
        });
      });
      stage.addEventListener('focusout',e=>{if(m.open && !stage.contains(e.relatedTarget)){m.open=false;update();}});
      stage.append(trigger,list);
      snip=()=> 'bui.dropdown(mut v, "format", '+q(label)+', '+q(hint)+',\n    '+arr(presets.files)+', '+(m.format<0?'.None':'.Some('+m.format+')')+', '+m.open+',\n    '+style()+',\n    .ToggleMenu, |i| .Pick(i))';
      update();
    }
    if(key==='checkbox'){
      const label=t('Включать черновики','Include drafts');
      const row=el('label','gx-choice'),box=el('input');box.type='checkbox';box.id='gx-check';row.append(box,el('span','',label));stage.append(row);
      const states=[['Unchecked',t('Нет','Off')],['Checked',t('Да','On')],['Indeterminate',t('Частично','Mixed')]];
      const change=()=>{box.checked=m.check==='Checked';box.indeterminate=m.check==='Indeterminate';};
      const mode=choose('check-state',t('Состояние','State'),states,'check',change);
      box.addEventListener('change',()=>{m.check=box.checked?'Checked':'Unchecked';mode.value=m.check;change();sync();});
      snip=()=> 'bui.checkbox(mut v, "drafts", '+q(label)+', .'+m.check+',\n    '+style()+', .ToggleDrafts)';
      change();
    }
    if(key==='radio'){
      const label=t('Вид списка','List layout');const g=el('fieldset','gx-radio'),title=val('legend','gx-caption',label);g.append(title);
      presets.layouts.forEach((v,i)=>{const l=el('label','gx-choice'),b=el('input');b.type='radio';b.name='gx-layout';b.checked=m.radio===i;b.addEventListener('change',()=>{if(b.checked){m.radio=i;sync();}});l.append(b,el('span','',v));g.append(l);});stage.append(g);
      snip=()=> 'bui.radio_group(mut v, "layout", '+q(label)+',\n    '+arr(presets.layouts)+', .Some('+m.radio+'),\n    '+style()+', |i| .Pick(i))';
    }
    if(key==='slider'){
      const label=t('Масштаб','Zoom');const h=heading(label,'gx-zoom'),out=el('output');out.htmlFor='gx-zoom';h.append(out);
      const b=el('input','gx-zoom');b.id='gx-zoom';b.type='range';b.min=0;b.max=100;b.step=m.step;b.value=m.zoom;stage.append(b);
      const update=()=>{m.zoom=Number(b.value);out.textContent=m.zoom+'%';sync();};
      choose('step',t('Шаг','Step'),[[1,'1%'],[5,'5%'],[10,'10%']],'step',()=>{b.step=m.step;b.value=Math.round(Number(b.value)/Number(b.step))*Number(b.step);update();});
      b.addEventListener('input',update);snip=()=> 'bui.slider(mut v, "zoom", '+q(label)+', '+f(m.zoom)+',\n    ui.kit.SliderSpec { min: 0.0, max: 100.0, step: '+f(m.step)+' },\n    '+style()+', |x| .Slide(x))';update();
    }
    if(key==='modal'||key==='sidebar'){
      const modal=key==='modal', prop=modal?'modalMode':'side';
      m[prop] ||= modal?'Center':'Left';
      const title=modal?t('Сохранить версию?','Save this version?'):t('Разделы проекта','Workspace sections');
      markBadge();const output=el('span','gx-status');
      const closed=()=>{m.open=false;sync();};
      const dlg=el('dialog','gx-dialog');dlg.setAttribute('aria-labelledby','gx-dialog-name');
      const opener=button(modal?t('Открыть диалог','Open dialog'):t('Открыть навигацию','Open navigation'),()=>{m.open=true;dlg.showModal();sync();},'gx-btn gx-prominent');
      opener.id='gx-open';opener.setAttribute('aria-haspopup','dialog');
      const body=el('div','gx-dialog-body'),top=el('div','gx-dialog-head'),name=val('strong','',title);name.id='gx-dialog-name';
      const close=button(t('Закрыть','Close'),()=>dlg.close(),'gx-link');close.id='gx-close';top.append(name,close);body.append(top);
      if(modal){
        body.append(el('p','',t('Снимок останется в истории проекта.','A snapshot will remain in the project history.')));
        body.append(button(t('Сохранить','Save'),()=>{output.textContent=t('Версия сохранена','Version saved');dlg.close();},'gx-btn gx-prominent'));
      }else {
        presets.pages.forEach((v,i)=>{
          const b=button(v,()=>{m.tab=i;output.textContent=v;dlg.close();},'gx-menu-item');b.dataset.pos=i;body.append(b);
        });
        output.textContent=presets.pages[m.tab];
      }
      dlg.append(body);dlg.dataset.mode=m[prop];dlg.addEventListener('close',()=>{closed(); opener.focus({preventScroll:true});});
      dlg.addEventListener('click',e=>{if(e.target===dlg){const r=dlg.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dlg.close();}});
      output.setAttribute('role','status');stage.append(opener,output,dlg);
      choose('position',t('Положение','Placement'),modal?[['Center',t('По центру','Center')],['Sheet',t('Нижний лист','Bottom sheet')]]:[['Left',t('Слева','Left')],['Right',t('Справа','Right')]],prop,()=>dlg.dataset.mode=m[prop]);
      snip=()=>{if(!modal)body.querySelectorAll('[data-pos]').forEach(x=>x.setAttribute('aria-current',Number(x.dataset.pos)===m.tab?'page':'false'));return modal
        ?'bui.modal(mut v, "save", '+m.open+', '+q(title)+',\n    .'+m[prop]+', '+dark()+', .Close) { mut v =>\n    bui.primary(mut v, "ok", '+q(t('Сохранить','Save'))+', '+dark()+', true, .Save)\n}'
        :'bui.side_nav(mut v, "workspace", '+m.open+', '+q(title)+',\n    '+arr(presets.pages)+', '+m.tab+',\n    .'+m[prop]+', '+dark()+', .Close, |i| .Pick(i))';};
    }
    if(key==='tabs'){
      m.tabMode ||= 'Underline';const list=el('div','gx-tabs'),panel=el('div','gx-tabbody');panel.id='gx-tabpanel';panel.setAttribute('role','tabpanel');panel.tabIndex=0;
      list.setAttribute('role','tablist');list.setAttribute('aria-label',t('Рабочая область','Workspace'));
      const tabs=presets.pages.map((v,i)=>{const b=button(v,()=>select(i),'gx-tab');b.setAttribute('role','tab');b.id='gx-tab-'+i;b.setAttribute('aria-controls',panel.id);b.addEventListener('keydown',e=>tabKeys(e,tabs,i,select));list.append(b);return b;});
      function select(i){m.tab=i;tabs.forEach((b,j)=>{b.setAttribute('aria-selected',j===i);b.tabIndex=j===i?0:-1;});panel.setAttribute('aria-labelledby',tabs[i].id);panel.textContent=presets.info[i];sync();}
      choose('tab-style',t('Оформление','Appearance'),[['Underline',t('Линия','Underline')],['Pill',t('Капсула','Pill')]],'tabMode',()=>list.dataset.kind=m.tabMode);
      list.dataset.kind=m.tabMode;stage.append(list,panel);snip=()=> 'bui.tabs(mut v, "workspace", '+arr(presets.pages)+',\n    '+m.tab+', .'+m.tabMode+', '+dark()+', |i| .Pick(i))';select(m.tab);
    }
    if(key==='drag'){
      const file='report.docx',target=t('Пустой слот','Empty slot');m.axis ||= 'Across';const slots=el('div','gx-slots');
      const announce=el('div','gx-status');announce.setAttribute('role','status');
      const nodes=[el('div','gx-slot'),el('div','gx-slot')],chip=button(file,e=>{if(e.detail===0)transfer(true);},'gx-chip');
      const empty=button(target,()=>transfer(true),'gx-empty');
      const token='application/x-blood-gallery-slot';chip.draggable=true;chip.setAttribute('aria-label',t('Перенести report.docx','Move report.docx'));chip.title=t('Перенести в другой слот','Move to other slot');
      chip.addEventListener('dragstart',e=>{e.dataTransfer.effectAllowed='move';e.dataTransfer.setData(token,'report');});
      function transfer(focus){m.second=!m.second;repaint();if(focus)chip.focus();sync();}
      function repaint(){nodes.forEach((slot,i)=>{slot.replaceChildren(Number(m.second)===i?chip:empty);slot.dataset.active=Number(m.second)===i;});slots.dataset.axis=m.axis;announce.textContent=t('Файл в слоте ','File in slot ')+(m.second?'B':'A');}
      nodes.forEach((slot,i)=>{const eligible=e=>Number(m.second)!==i&&Array.from(e.dataTransfer.types).includes(token);
        slot.addEventListener('dragover',e=>{if(eligible(e)){e.preventDefault();e.dataTransfer.dropEffect='move';slot.classList.add('over');}});
        slot.addEventListener('dragleave',()=>slot.classList.remove('over'));
        slot.addEventListener('drop',e=>{slot.classList.remove('over');if(eligible(e)&&e.dataTransfer.getData(token)==='report'){e.preventDefault();transfer(false);}});
        slots.append(slot);
      });
      choose('axis',t('Направление','Direction'),[['Across',t('По горизонтали','Across')],['Down',t('По вертикали','Down')]],'axis',repaint);
      stage.append(slots,announce);snip=()=> 'bui.drag_pair(mut v, "transfer", '+q(file)+', '+q(target)+',\n    '+m.second+', .'+m.axis+', '+dark()+', .Transfer)';repaint();
    }
    if(key==='page'){
      markBadge();const card=el('div','gx-page'),title=el('strong'),desc=el('p'),row=el('div','gx-page-nav');card.append(title,desc);
      const keys=['overview','files','history'];
      function show(i,animate=true){m.tab=i;title.textContent=presets.pages[i];desc.textContent=presets.info[i];card.dataset.page=keys[i];
        if(animate&&!m.reducing&&!window.BloodGalleryAdvanced.reduce()&&card.animate){card.getAnimations().forEach(x=>x.cancel());card.animate([{opacity:.15},{opacity:1}],{duration:240,easing:'ease-out'});}
        sync();}
      const prev=button(t('Назад','Previous'),()=>show((m.tab+2)%3)),next=button(t('Далее','Next'),()=>show((m.tab+1)%3));row.append(prev,next);stage.append(card,row);
      checkOpt('reduce',t('Без анимации','Reduced motion'),'reducing',()=>{if(m.reducing && card.getAnimations)card.getAnimations().forEach(x=>x.cancel());});
      snip=()=> 'bui.page(mut v, '+q(keys[m.tab])+', '+(m.reducing||window.BloodGalleryAdvanced.reduce())+') { mut v =>\n    bui.card(mut v, "summary", '+q(presets.pages[m.tab])+',\n        '+q(presets.info[m.tab])+', '+dark()+')\n}';show(m.tab,false);
    }
    if(key==='loader'){
      const box=el('div','gx-load-zone'),loader=el('div','gx-loader'),label=el('span','gx-status',t('Загрузка…','Loading…'));
      ['a','b','c'].forEach(()=>loader.append(el('i')));loader.setAttribute('aria-hidden','true');box.append(loader);stage.append(box,label);
      const modes=[['Spinner',t('Спиннер','Spinner')],['Dots',t('Точки','Dots')],['Bars',t('Столбики','Bars')],['PulseRing',t('Пульс','Pulse ring')],['Skeleton',t('Скелетон','Skeleton')],['Sweep',t('Полоса','Sweep')]];
      function paint(){loader.dataset.kind=m.loader;loader.dataset.play=m.animate;loader.style.setProperty('--s',m.size+'px');}
      choose('loader',t('Вид загрузки','Loader type'),modes,'loader',paint);
      sliderOpt('size',t('Размер, пт','Size, pt'),16,64,1,'size',paint);checkOpt('animate',t('Анимация','Animate'),'animate',paint);
      snip=()=> 'bui.loader(mut v, "status", bui.LoaderSpec {\n    kind: .'+m.loader+', size: '+f(m.size)+', animate: '+(m.animate&&!window.BloodGalleryAdvanced.reduce())+'\n}, '+dark()+')';paint();
    }
    if(key==='surface'){
      const wrap=el('div','gx-material-scene'),face=el('div','gx-material'),eyebrow=el('span','gx-eyebrow',t('РАБОЧАЯ ОБЛАСТЬ','WORKSPACE'));
      const title=t('Черновик','Draft'),subtitle=t('Изменения сохранены','Changes saved');
      face.append(eyebrow,el('strong','',title),el('span','',subtitle));wrap.append(face);stage.append(wrap);
      function paint(){face.dataset.material=m.material;face.style.borderRadius=m.radius+'px';face.style.setProperty('--shadow',(m.shadow/100).toFixed(2));}
      const kinds=[['Solid',t('Сплошной','Solid')],['Gradient',t('Градиент','Gradient')],['Glass',t('Стекло','Glass')]];
      choose('material',t('Материал','Material'),kinds,'material',paint);sliderOpt('radius',t('Радиус, пт','Radius, pt'),0,32,1,'radius',paint);sliderOpt('shadow',t('Тень, %','Shadow, %'),0,100,1,'shadow',paint);
      snip=()=> 'bui.surface(mut v, "surface", bui.SurfaceSpec {\n    kind: .'+m.material+', radius: '+f(m.radius)+', shadow: '+(m.shadow/100).toFixed(2)+'\n}, '+dark()+') { mut v =>\n    v.text("title", '+q(title)+', v.style(ui.Style {}))\n}';
      noteText('«Стекло» здесь показывает полупрозрачную тонировку, без размытия фона. Нативный frost зависит от платформы.', 'Glass here uses a translucent tint, not background blur. Native frost support depends on the platform.');
      paint();
    }
    return sync;
  }
  window.BloodGallery=Object.freeze({has:key=>Object.hasOwn(descriptions,key),details:key=>descriptions[key],render,paintCode});
})();

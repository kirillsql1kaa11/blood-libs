/* Each tile is a live HTML model of the matching native look, not Blood running in a browser. */
(() => {
  const ru=document.documentElement.lang==='ru', t=(r,e)=>ru?r:e;
  const desc={
    visualbutton:t('Сравните плоскую кнопку, объёмную кнопку с прожатием, полупрозрачную и мягкую капсулу.','Compare a flat action, a sprung depth key, a translucent button and a soft capsule.'),
    visualinput:t('Варианты реального поля: нижняя линия, утопленная рамка, полупрозрачное стекло и капсула.','Four actual field treatments: underline, inset frame, translucent glass and a capsule.'),
    visualcard:t('Карточки отличаются формой, рамкой, тенью и материалом поверхности.','Cards differ in shape, border, shadow and surface material.'),
    visualtoggle:t('Щёлкните переключатель: по форме это тумблер, клавиша, рокер или чип.','Flip a switch: thumb toggle, mechanical key, rocker or state chip.'),
    visualcheck:t('Три состояния: пусто, выбрано и частичный выбор.','Cycle through unchecked, checked and mixed states.'),
    visualradio:t('Классические радио, кнопки-плитки и компактная сегментированная группа.','Classic radios, selectable keys and a compact segmented group.'),
    visualdropdown:t('Откройте список и выберите значение. Работают мышь, клавиши и Escape.','Open the list and choose a value. Mouse, keys and Escape work.'),
    visualslider:t('Передвигайте ползунки с разными толщинами дорожки и формой ручки.','Scrub the range using distinctly shaped thumbs and track heights.'),
    visualloader:t('Четыре нативные геометрии: дуга, кольцо, полосы и скелетон.','Four native geometries: arc, orbit, bars and skeleton.'),
    richtext:t('Форматирование выделения, а не всего редактора.','Apply formatting to a selection, not the entire editor.'),
    charts:t('Выберите точку данных, смените тип графика и измените значение.','Select a point, switch chart type and edit its value.'),
    multiwindow:t('Модель владения независимыми окнами. В браузере не запускаются нативные окна.','A model of independent window ownership. The browser does not open native desktop windows.'),
    updater:t('Состояния приложения, управляемые сообщениями. Браузер ничего не скачивает и не устанавливает.','Application-owned states driven by messages. This browser example downloads and installs nothing.')
  };
  const lookup={
    visualbutton:'visual_press_button',visualinput:'visual_input',visualcard:'visual_card',visualtoggle:'visual_toggle',
    visualcheck:'visual_check',visualradio:'visual_radio',visualdropdown:'visual_select',visualslider:'visual_slider',visualloader:'visual_loader'
  };
  const looks=['Flat','Depth','Glass','Soft'], faces=['Minimal','Orbit','Blocks','Panel'];
  const quote=s=>JSON.stringify(String(s).replaceAll('$',()=> '$$')), literal=n=>Number(n).toFixed(1), bool=x=>String(Boolean(x));
  const styleLabel=(x)=>({Flat:t('Плоский','Flat'),Depth:t('Объёмный','Depth'),Glass:t('Стекло','Glass'),Soft:t('Мягкий','Soft')})[x];
  function render(key,{preview,controls,field,el,note,code,theme,signal}){
    const n=(tag,text,cls)=>el(tag,cls||'',text), main=n('div',undefined,'gv-main');preview.append(main);
    const button=(label,action)=>{const a=n('button',label,'gv-interact');a.type='button';a.onclick=action;return a;};
    const select=(id,label,pairs,cb)=>{
      const s=n('select');pairs.forEach(x=>{const [val,title]=Array.isArray(x)?x:[x,x];const o=n('option',title);o.value=val;s.append(o);});
      field('gv-'+id,label,s);s.onchange=()=>{cb(s.value);refresh()};return s;
    };
    const fieldInput=(id,label,type='text')=>{const e=n('input');e.type=type;e.id='gv-'+id;e.setAttribute('aria-label',label);return e;};
    const dark=()=>bool(theme()), reduced=matchMedia('(prefers-reduced-motion: reduce)');
    let which='Depth', density='Regular', animation=!reduced.matches, snippet=()=>'', update=()=>{};
    function refresh(){update();code.textContent=snippet()}
    const state=looks.map(()=>({checked:false,check:0,selected:0,open:false,input:'Blood',value:55,count:0,held:false}));
    const target=()=>state[looks.indexOf(which)];
    const spec=()=>`bui.VisualSpec{look:.${which},dark:${dark()},density:.${density},animate:${bool(animation)}}`;
    const actionSelect=(look)=>{which=look;pick.value=look};
    let pick;
    if(lookup[key]){
      pick=select('look',t('Вариант кода','Code treatment'),looks.map(x=>[x,styleLabel(x)]),x=>which=x);pick.value=which;
      select('density',t('Плотность','Density'),['Regular','Compact','Roomy'],x=>density=x);
      const animate=fieldInput('motion',t('Анимация','Animation'),'checkbox');animate.checked=animation;
      field('gv-motion',t('Анимация','Animation'),animate);animate.onchange=()=>{animation=animate.checked;refresh()};
      reduced.addEventListener('change',()=>{if(reduced.matches){animation=false;animate.checked=false;refresh()}},{signal});
      const grid=n('div',undefined,'gv-grid');main.append(grid);
      const widgets=[];
      looks.forEach((look,i)=>{
        const st=state[i], tile=n('div',undefined,'gv-tile');tile.dataset.look=look;tile.dataset.code='false';grid.append(tile);
        const title=n('div',styleLabel(look),'gv-caption');tile.append(title);
        const wrap=n('div',undefined,'gv-sample');tile.append(wrap);
        function changed(){actionSelect(look);refresh()}
        let draw=()=>{};
        if(key==='visualbutton'){
          const push=button(t('Нажми','Press'),()=>{st.count++;changed()});push.classList.add('gv-push');wrap.append(push);
          push.onpointerdown=e=>{if(e.button===0){st.held=true;push.setPointerCapture(e.pointerId);changed()}};
          push.onpointerup=e=>{st.held=false;changed()};push.onpointercancel=()=>{st.held=false;changed()};
          push.onkeydown=e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat){st.held=true;changed()}};
          push.onkeyup=e=>{if(e.key===' '||e.key==='Enter'){st.held=false;changed()}};
          push.onblur=()=>{st.held=false;changed()};
          const count=n('small');wrap.append(count);draw=()=>{push.dataset.held=String(st.held);count.textContent=t('Нажатий: ','Presses: ')+st.count};
        }else if(key==='visualinput'){
          const f=fieldInput('field-'+look,styleLabel(look));f.className='gv-input';f.value=st.input;f.oninput=()=>{st.input=f.value;changed()};wrap.append(f);
        }else if(key==='visualcard'){
          const card=n('div',undefined,'gv-card');const cap=n('strong',t('Рабочий стол','Workspace'));
          card.append(cap,n('small',t('3 файла · локально','3 files · local')));wrap.append(card);
        }else if(key==='visualtoggle'||key==='visualcheck'){
          const label=key==='visualtoggle'?t('Синхронизация','Sync'):t('Выбрать','Select');
          const ctrl=button(label,()=>{if(key==='visualtoggle')st.checked=!st.checked;else st.check=(st.check+1)%3;changed()});
          ctrl.classList.add(key==='visualtoggle'?'gv-switch':'gv-check');ctrl.setAttribute('role',key==='visualtoggle'?'switch':'checkbox');wrap.append(ctrl);
          draw=()=>{const value=key==='visualtoggle'?st.checked:st.check===2?'mixed':st.check===1;
            ctrl.setAttribute('aria-checked',String(value));ctrl.dataset.checked=String(value);
            ctrl.textContent=(look==='Flat'&&key==='visualtoggle'?'':value==='mixed'?'− ':value?'✓ ':look==='Soft'?'+ ':'○ ')+label};
        }else if(key==='visualradio'){
          const row=n('div',undefined,'gv-radio');row.setAttribute('role','radiogroup');wrap.append(row);
          const parts=['A','B','C'].map((l,j)=>{const b=button(l,()=>{st.selected=j;changed()});b.setAttribute('role','radio');row.append(b);
            b.onkeydown=e=>{if(!['ArrowLeft','ArrowUp','ArrowRight','ArrowDown'].includes(e.key))return;e.preventDefault();st.selected=(st.selected+(['ArrowLeft','ArrowUp'].includes(e.key)?2:1))%3;changed();parts[st.selected].focus()};return b});
          draw=()=>parts.forEach((b,j)=>{b.setAttribute('aria-checked',String(st.selected===j));b.tabIndex=st.selected===j?0:-1;b.textContent=(st.selected===j?'● ':'○ ')+['A','B','C'][j]});
        }else if(key==='visualdropdown'){
          const labels=[t('Север','North'),t('Юг','South'),t('Запад','West')];
          const trigger=button('',()=>{st.open=!st.open;changed()});trigger.classList.add('gv-trigger');trigger.setAttribute('aria-haspopup','listbox');wrap.append(trigger);
          const menu=n('div',undefined,'gv-menu');menu.setAttribute('role','listbox');wrap.append(menu);
          function choose(j){st.selected=j;st.open=false;changed();trigger.focus()}
          const choices=labels.map((l,j)=>{const b=button(l,()=>choose(j));b.setAttribute('role','option');menu.append(b);return b});
          wrap.onkeydown=e=>{if(e.key==='Escape'){st.open=false;changed();trigger.focus()}else if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();choose(Math.max(0,Math.min(2,st.selected+(e.key==='ArrowDown'?1:-1))))}};
          draw=()=>{trigger.textContent=labels[st.selected]+(st.open?'   ▴':'   ▾');trigger.setAttribute('aria-expanded',String(st.open));menu.hidden=!st.open;choices.forEach((b,j)=>b.setAttribute('aria-selected',String(st.selected===j)))};
        }else if(key==='visualslider'){
          const range=fieldInput('range-'+look,styleLabel(look),'range');range.min='0';range.max='100';range.value=st.value;range.className='gv-range';
          range.oninput=()=>{st.value=+range.value;changed()};const out=n('output');wrap.append(range,out);draw=()=>{range.style.setProperty('--value',st.value+'%');out.textContent=st.value+'%'};
        }else if(key==='visualloader'){
          const spinner=n('div',undefined,'gv-spinner');spinner.dataset.face=faces[i];spinner.setAttribute('aria-hidden','true');
          for(let j=0;j<3;j++)spinner.append(n('i'));wrap.append(spinner);
        }
        widgets.push({tile,draw});
      });
      update=()=>{grid.dataset.density=density;grid.dataset.motion=String(animation&&!reduced.matches);widgets.forEach(({tile,draw},i)=>{tile.dataset.code=String(looks[i]===which);draw()})};
      snippet=()=>{
        const s=target(), head=`let style = ${spec()}\n`, common='"v"';
        if(key==='visualbutton')return head+`bui.visual_press_button(mut v,"action","Press",.Solid,style,${bool(s.held)},|g| Msg.Gesture(g))`;
        if(key==='visualinput')return head+`bui.visual_input(mut v,"field","Name",${quote(s.input)},style,|move x| Msg.Query(move x))`;
        if(key==='visualcard')return head+`bui.visual_card(mut v,"card","Workspace","3 local files",style,|mut v| { v.label("Report") })`;
        if(key==='visualtoggle')return head+`bui.visual_toggle(mut v,"switch","Sync",${bool(s.checked)},style,.Toggle)`;
        if(key==='visualcheck')return head+`bui.visual_check(mut v,"check","Select",.${['Unchecked','Checked','Indeterminate'][s.check]},style,.Toggle)`;
        if(key==='visualradio')return head+`bui.visual_radio(mut v,"radio",["A","B","C"],.Some(${s.selected}),style,|i| Msg.Pick(i))`;
        if(key==='visualdropdown')return head+`bui.visual_select(mut v,"select","Choose",["North","South","West"],.Some(${s.selected}),${bool(s.open)},style,.ToggleMenu,|i| Msg.Pick(i))`;
        if(key==='visualslider')return head+`bui.visual_slider(mut v,"slider","Gain",${literal(s.value)},ui.kit.SliderSpec{min:0.0,max:100.0,step:1.0},style,|x| Msg.Slide(x))`;
        return head+`bui.visual_loader(mut v,"loading",.${faces[looks.indexOf(which)]},32.0,style)`;
      };
    }else if(key==='richtext'){
      const toolbar=n('div',undefined,'gv-toolbar'), editor=n('div',undefined,'gv-rich'), info=n('output',undefined,'gv-info');
      editor.contentEditable='true';editor.setAttribute('role','textbox');editor.setAttribute('aria-multiline','true');editor.setAttribute('aria-label',t('Редактор форматирования','Rich text editor'));editor.textContent=t('Выделите часть этого текста.','Select part of this text.');
      main.append(toolbar,editor,info);
      const formats=[['B','bold',t('Жирный','Bold')],['I','italic',t('Курсив','Italic')],['U','underline',t('Подчёркнутый','Underline')]];
      formats.forEach(([label,cmd,title])=>{const b=button(label,()=>{editor.focus();document.execCommand(cmd,false,null);refresh()});b.setAttribute('aria-label',title);b.dataset.command=cmd;b.onmousedown=e=>e.preventDefault();toolbar.append(b)});
      const undo=button(t('Отмена','Undo'),()=>{editor.focus();document.execCommand('undo');refresh()}), redo=button(t('Повтор','Redo'),()=>{editor.focus();document.execCommand('redo');refresh()});[undo,redo].forEach(b=>b.onmousedown=e=>e.preventDefault());toolbar.append(undo,redo);
      editor.onpaste=e=>{e.preventDefault();document.execCommand('insertText',false,e.clipboardData.getData('text/plain'));refresh()};
      editor.oninput=refresh;editor.onkeyup=refresh;editor.onpointerup=refresh;
      update=()=>{toolbar.querySelectorAll('[data-command]').forEach(b=>b.setAttribute('aria-pressed',String(document.queryCommandState(b.dataset.command))));info.textContent=t('Состояние форматирования принадлежит редактору.','Formatting state is owned by the editor.')};
      snippet=()=>`let rich = bui.RichText.new(${quote(editor.innerText)})\n// ${t('В update: rich.apply(move action)','In update: rich.apply(move action)')}\nbui.rich_text_editor(mut v,"rich",rich,${dark()},|move a| Msg.Rich(move a))`;
    }else if(key==='charts'){
      let kind='Bar',selected=1,vals=[22,12,30],labels=['Jan','Feb','Mar'];
      select('chart-kind',t('Тип','Chart type'),['Bar','Line','Pie'],v=>kind=v);
      const chart=n('div',undefined,'gv-chart'), legend=n('div',undefined,'gv-toolbar'), edit=fieldInput('chart-value',t('Значение выбранной точки','Selected point value'),'number');
      edit.min='0';edit.max='100';edit.step='1';edit.value=vals[selected];main.append(chart,legend,edit);
      const colors=['#e83a5c','#d5a26a','#78a9cc'];
      const points=labels.map((l,i)=>{const a=button(l,()=>{selected=i;edit.value=vals[i];refresh()});legend.append(a);return a});
      edit.onchange=()=>{const v=Number(edit.value);if(Number.isFinite(v))vals[selected]=Math.min(100,Math.max(0,v));edit.value=vals[selected];refresh()};
      function svg(tag,attrs){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));return e}
      update=()=>{
        chart.replaceChildren();chart.dataset.kind=kind;points.forEach((b,i)=>{b.setAttribute('aria-pressed',String(selected===i));b.textContent=labels[i]+' '+vals[i]});
        if(kind==='Pie'){
          let total=vals.reduce((a,b)=>a+b,0),x=0;const segments=vals.map((v,i)=>{const a=x;x+=total?v/total*100:0;return colors[i]+' '+a+'% '+x+'%'});
          const pie=n('div',undefined,'gv-pie');pie.style.background=total?'conic-gradient('+segments.join(',')+')':'var(--edge)';chart.append(pie);
        }else{
          const view=svg('svg',{viewBox:'0 0 300 145',role:'img','aria-label':kind+' chart'});chart.append(view);const max=Math.max(1,...vals), coords=vals.map((v,i)=>[55+95*i,120-(v/max)*95]);
          [25,75,120].forEach(y=>view.append(svg('line',{x1:10,x2:290,y1:y,y2:y,stroke:'currentColor',opacity:.14})));
          if(kind==='Line')view.append(svg('polyline',{points:coords.map(x=>x.join(',')).join(' '),fill:'none',stroke:'#e83a5c','stroke-width':3}));
          coords.forEach(([x,y],i)=>{const a=kind==='Bar'?svg('rect',{x:x-22,y,width:44,height:Math.max(0,120-y),rx:3,fill:colors[i]}):svg('circle',{cx:x,cy:y,r:selected===i?7:4,fill:colors[i]});
            a.setAttribute('stroke',selected===i?'currentColor':'none');a.setAttribute('stroke-width',2);a.style.cursor='pointer';a.onclick=()=>{selected=i;edit.value=vals[i];refresh()};view.append(a);});
        }
      };
      snippet=()=>`let chart = bui.ChartState.new(.${kind},["Jan","Feb","Mar"],[${vals.map((v,i)=>literal(v)+(i===0?'f32':'')).join(', ')}])\nchart.apply(.Select(${selected}))\nbui.editable_chart(mut v,"sales",chart,${dark()},|move a| Msg.ChartEdit(move a))`;
    }else if(key==='multiwindow'){
      let open=false,countA=0,countB=0;
      const model=n('div',undefined,'gv-windows'), a=n('div',undefined,'gv-window'), b=n('div',undefined,'gv-window'), l=n('output'), r=n('output');
      const toggle=button(t('Открыть второе окно','Open second window'),()=>{open=true;refresh()});
      a.append(n('strong',t('Главное окно','Main window')),l,button('+1',()=>{countA++;refresh()}),toggle);
      b.append(n('strong',t('Инспектор','Inspector')),r,button('+1',()=>{countB++;refresh()}),button(t('Закрыть','Close'),()=>{open=false;refresh()}));
      model.append(a,b);main.append(model);
      update=()=>{b.hidden=!open;toggle.disabled=open;l.textContent=String(countA);r.textContent=String(countB)};
      snippet=()=>`// ${t('В цикле приложения с needs {ui.WindowHost}, не в функции draw.','In the application loop with needs {ui.WindowHost}, not inside draw.')}\nlet main = bui.WindowDeck.open<u64,Msg>(1,440.0,320.0,"Main",${countA}u64,${dark()})\nlet inspector = bui.WindowDeck.open<u64,Msg>(2,320.0,240.0,"Inspector",${countB}u64,${dark()})\nloop {\n  if !main.poll(16, |s,mut v| { v.button("inc","Count: $s",.Pick(0)) },\n    |mut s,move _m,move cmds| { s+=1; move cmds }) { break }\n  if inspector.is_open() {\n    let _=inspector.poll(0, |s,mut v| { v.button("inc","Count: $s",.Pick(0)) },\n      |mut s,move _m,move cmds| { s+=1; move cmds })\n  }\n}\nmain.close()\ninspector.close()`;
    }else if(key==='updater'){
      let status='Idle',channel='Stable',received=0,total=1024,verified=false,confirmed=false;
      const shell=n('div',undefined,'gv-update'), headline=n('strong'), detail=n('p'), track=n('progress'), progress=n('output'), actions=n('div',undefined,'gv-toolbar');
      track.max=total;const advance=button(t('Передать следующие байты (демо)','Report next bytes (demo)'),()=>{received=Math.min(total,received+256);if(received===total){status='Ready';verified=true;confirmed=false}refresh()});
      const ch=select('up-channel',t('Канал','Channel'),['Stable','Beta','Nightly'],v=>{channel=v;status='Idle';received=0;verified=false;confirmed=false});
      shell.append(headline,detail,track,progress,actions);main.append(shell);
      const available=button(t('Смоделировать найденную версию','Model available version'),()=>{status='Available';refresh()});
      const submit=button('',()=>{switch(status){case 'Idle':case 'Current':case 'Failed':status='Checking';received=0;verified=false;confirmed=false;break;case 'Available':status='Downloading';break;case 'Downloading':status='Paused';break;case 'Paused':status='Downloading';break;case 'Ready':if(verified){if(!confirmed)confirmed=true;else status='Applying'}break;}refresh()});
      const cancel=button(t('Отмена','Cancel'),()=>{status='Idle';received=0;confirmed=verified=false;refresh()});
      const complete=button(t('Модель: применено','Model: applied'),()=>{status='Current';refresh()});
      actions.append(submit,cancel,available,advance,complete);
      update=()=>{headline.textContent=channel+' / '+status;detail.textContent=t('Локальная модель состояний — без загрузки.','Local state model — no download.');track.value=received;progress.textContent=received+' / '+total;
        track.hidden=!['Downloading','Paused','Ready','Applying'].includes(status);progress.hidden=track.hidden;
        ch.disabled=['Checking','Downloading','Paused','Ready','Applying'].includes(status);
        available.hidden=status!=='Checking';advance.hidden=status!=='Downloading';complete.hidden=status!=='Applying';cancel.hidden=['Idle','Current','Applying'].includes(status);
        submit.hidden=['Checking','Applying'].includes(status);submit.textContent=({Idle:'Check',Current:'Check',Failed:'Retry',Available:'Download',Downloading:'Pause',Paused:'Resume',Ready:confirmed?'Confirm apply':'Review & apply'})[status]||''};
      snippet=()=>`let update = bui.UpdaterPanelState{title:"Application updates",current:"1.2.0",available:"1.3.0",\n  channel:.${channel},status:.${status},received:${received},total:${total},verified:${bool(verified)},confirm_apply:${bool(confirmed)}}\nbui.updater_panel(mut v,"updater",update,${dark()},|action| Msg.Updater(action))`;
    }
    note.hidden=false;note.textContent=key==='multiwindow'?t('Демонстрация состояний двух окон. Нативный код ниже вызывается из цикла приложения, а не функции представления.','Two-window state model. The native code below belongs in the application event loop, not in a view function.'):t('Живая HTML-модель, не нативный рантайм. Код ниже соответствует Blood UI; стекло — полупрозрачный материал, а не обещание размытия в Windows.','Live HTML model, not the native runtime. The code targets Blood UI; glass is translucent material, not a claim of Windows backdrop blur.');
    return refresh;
  }
  window.BloodVisual05={has:k=>Object.hasOwn(desc,k),details:k=>desc[k],guide:k=>lookup[k]?'visual_variants':k==='updater'?'updater_panel':'next-components',render};
})();

/* Browser models of the native Blood 0.4 controls. Never evaluate editor or form input. */
(() => {
  const ru=document.documentElement.lang==='ru', t=(r,e)=>ru?r:e;
  const desc={
    grid:t('Отфильтруйте тысячу строк. Выберите строку, исправьте значение или перелистните страницу. В DOM только видимые строки.','Filter a thousand rows. Select or edit a row, or change pages. Only the visible rows enter the DOM.'),
    tree:t('Раскройте папку, выберите файл и снова сверните ветвь.','Expand a folder, select a file and collapse the branch again.'),
    daterange:t('Два связанных календаря: начало не может идти после конца.','Two linked dates: the start never falls after the end.'),
    timepick:t('Изменяйте часы и минуты. После полуночи счёт начинается с нуля.','Step the hours and minutes; the clock wraps at midnight.'),
    validation:t('Проверка обязательного непустого адреса. Ошибка остаётся возле поля.','Required email validation; an error stays next to its field.'),
    mask:t('Введите цифры или вставьте текст: маска отбросит лишнее и расставит разделители.','Type digits or paste text; the mask removes other characters and inserts separators.'),
    toasts:t('Добавьте локальное уведомление и закройте его до истечения таймера. Это не системное уведомление.','Queue and dismiss a local notification before its timer expires. This does not display an operating-system notification.'),
    cards:t('Переключите оформление карточки или очистите её, чтобы попробовать пустое состояние и восстановление.','Switch the card treatment or empty it to try its recovery action.'),
    split:t('Перетащите разделитель или используйте стрелки на клавиатуре.','Drag the divider or focus it and use the arrow keys.'),
    docking:t('Разместите инспектор справа, снизу или поверх рабочей области. Это панели одного окна.','Dock the inspector at a side, below, or as an overlay. It stays in the same window.'),
    editor:t('Выделите фрагмент, введите или вставьте текст, отмените и повторите изменение. Цветная строка показывает токены.','Select, type or paste text; then undo and redo the edit. The color preview shows syntax tokens.'),
    variants:t('Один набор параметров меняет плотность нескольких компонентов сразу. Выберите настроение кнопки и оформление переключателя.','A shared control set changes several controls at once. Choose a button emphasis and a switch treatment.'),
    hidpi:t('Сравните привязку линии к сетке физических пикселей при разном масштабе окна и дисплея.','Compare physical-pixel snapping at different display and window scales.')
  };
  const group=k=>['grid','tree','daterange','timepick','validation','mask'].includes(k)?'data_forms':
    ['variants','hidpi'].includes(k)?'variants':'layout_editor';
  const quote=s=>JSON.stringify(String(s).replaceAll('$',()=> '$$'));
  const num=n=>Number(n).toFixed(1), pad=n=>String(n).padStart(2,'0');
  function render(key,{preview,field,el,code,theme,signal,note}) {
    const n=(tag,text,cls)=>el(tag,cls||'',text), main=n('div',undefined,'gw-demo');preview.append(main);
    const status=n('output',undefined,'gw-status');status.setAttribute('aria-live','polite');main.append(status);
    const box=n('div',undefined,'gw-content');main.prepend(box);
    const btn=(label,fn)=>{const a=n('button',label,'gw-button');a.type='button';a.onclick=fn;return a;};
    const select=(id,label,pairs,cb)=>{
      const s=n('select');pairs.forEach(x=>{const [val,title]=Array.isArray(x)?x:[x,x];const o=n('option',title);o.value=val;s.append(o);});
      field('gw-'+id,label,s);s.onchange=()=>{cb(s.value);refresh()};return s;
    };
    const input=(id,label,type='text')=>{const i=n('input');i.type=type;i.id='gw-'+id;i.setAttribute('aria-label',label);return i;};
    const D=()=>String(theme()), st=()=>`bui.FormStyle{dark:${D()}}`;
    const body=txt=>`|mut v| { v.text("label",${quote(txt)},ui.StyleId.none()) }`;
    let snippet=()=>'', update=()=>{};
    function refresh(){update();code.textContent=snippet();}
    if(key==='grid'){
      const rows=Array.from({length:1000},(_,i)=>[`UI-${String(i+1).padStart(4,'0')}`,i%3?'Ready':'Draft']);
      let page=0,offset=0,picked=null,matched=rows.map((_,i)=>i);
      const query=input('filter',t('Фильтр строк','Filter rows'),'search');query.placeholder=query.ariaLabel;
      const tb=n('tbody'), table=n('table');const tr=n('tr');['',t('Имя','Name'),t('Состояние','State')].forEach(s=>tr.append(n('th',s)));const thead=n('thead');thead.append(tr);table.append(thead,tb);
      const scroll=input('viewport',t('Первая видимая строка','First visible row'),'range');scroll.min='0';
      const prev=btn('‹',()=>{page--;offset=0;refresh()}),next=btn('›',()=>{page++;offset=0;refresh()});prev.ariaLabel=t('Назад','Previous page');next.ariaLabel=t('Вперёд','Next page');
      box.append(query,table,scroll,prev,next);
      function reindex(){const search=query.value.toLowerCase();matched=rows.flatMap((r,i)=>r.some(c=>c.toLowerCase().includes(search))?[i]:[]);}
      query.oninput=()=>{page=0;offset=0;reindex();refresh()};scroll.oninput=()=>{offset=+scroll.value;refresh()};
      update=()=>{const pages=Math.ceil(matched.length/50);page=Math.max(0,Math.min(page,pages-1));const current=matched.slice(page*50,(page+1)*50);offset=Math.min(offset,Math.max(0,current.length-5));scroll.max=Math.max(0,current.length-5);scroll.value=offset;
        prev.disabled=!page;next.disabled=page+1>=pages;tb.replaceChildren();
        current.slice(offset,offset+5).forEach(id=>{const row=n('tr'),cell=n('td');const choose=btn(picked===id?'●':'○',()=>{picked=id;refresh()});choose.ariaLabel=t('Выбрать ','Select ')+rows[id][0];choose.setAttribute('aria-pressed',String(picked===id));cell.append(choose);row.append(cell);
          rows[id].forEach((value,j)=>{const td=n('td'),i=input('cell-'+id+'-'+j,rows[id][0]+' '+(j?'value':'name'));i.value=value;i.onchange=()=>{rows[id][j]=i.value;reindex();refresh()};td.append(i);row.append(td);});tb.append(row);});
        status.textContent=`${matched.length} / 1000 · ${pages?page+1:0} / ${pages}`;
      };
      snippet=()=>`// ${t('Упрощённый набор данных для примера','Small example dataset')}\nlet cells = [${rows[0].concat(rows[1]).map(quote).join(', ')}]\nlet state = bui.GridState{query:${quote(query.value)},page_size:50,visible:5}\nlet order = bui.grid_index(2,cells,state.query)\nbui.editable_table(mut v,"grid",["Name","State"],cells,order,state,${D()},|move e| Msg.Grid(move e))`;
    }else if(key==='tree'){
      let open=true,picked=null;const labels=['Sources','main.blood','theme.blood','README.md'];
      update=()=>{box.replaceChildren();labels.forEach((v,i)=>{if((i===1||i===2)&&!open)return;
        const row=n('div',undefined,'gw-tree');if(i===0){const toggle=btn(open?'▾':'▸',()=>{open=!open;refresh()});toggle.setAttribute('aria-expanded',String(open));toggle.ariaLabel=t('Раскрыть или свернуть','Expand or collapse');row.append(toggle);}
        if(i===1||i===2)row.classList.add('gw-child');const b=btn(v,()=>{picked=i;refresh()});b.setAttribute('aria-pressed',String(i===picked));row.append(b);box.append(row);});status.textContent=picked===null?'':labels[picked];};
      snippet=()=>`let nodes = [\n  ${labels.map((v,i)=>`bui.TreeNode{label:${quote(v)},depth:${i===1||i===2?1:0},expanded:${!i&&open}}`).join(',\n  ')}\n]\nbui.tree_view(mut v,"tree",nodes,${picked===null?'.None':'.Some('+picked+')'},${D()},|e| Msg.Tree(e))`;
    }else if(key==='daterange'){
      const a=input('start',t('Начало','From'),'date'),b=input('end',t('Конец','To'),'date');a.value='2026-03-04';b.value='2026-03-12';
      [a,b].forEach(i=>{i.min='0001-01-01';i.max='9999-12-31';const l=n('label',i.ariaLabel);l.append(i);box.append(l);i.onchange=()=>{if(!i.value||!i.validity.valid)return;if(a.value>b.value)(i===a?b:a).value=i.value;refresh()};});
      const date=s=>{const [y,m,d]=(s||'2026-03-04').split('-').map(Number);return `bui.CalendarDate{year:${y},month:${m},day:${d}}`};
      update=()=>{status.textContent=a.value+' → '+b.value;};snippet=()=>`let range = bui.DateRange{start:${date(a.value)},\n  end:${date(b.value)}}\nbui.date_range_picker(mut v,"range",range,${D()},|e| Msg.Range(e))`;
    }else if(key==='timepick'){
      let mins=23*60+55;const clock=n('strong',undefined,'gw-clock');box.append(clock);
      [-60,-5,5,60].forEach(delta=>box.append(btn((delta>0?'+':'')+delta+' min',()=>{mins=(mins+delta+1440)%1440;refresh()})));
      update=()=>clock.textContent=pad(Math.floor(mins/60))+':'+pad(mins%60);
      snippet=()=>`bui.time_picker(mut v,"time",bui.ClockTime{hour:${Math.floor(mins/60)},minute:${mins%60}},5,${D()},|x| Msg.Time(x))`;
    }else if(key==='mask'||key==='validation'){
      const inp=input('value',key==='mask'?t('Значение','Masked value'):'Email');inp.placeholder=key==='mask'?'1234':'name@example.org';box.append(inp);let mask='Pin4';
      function masked(){let d=inp.value.replace(/\D/g,'');if(mask==='Pin4')return d.slice(0,4);let sizes=mask==='Phone10'?[3,3,4]:[4,2,2];return sizes.map(k=>{const part=d.slice(0,k);d=d.slice(k);return part}).filter(Boolean).join('-');}
      if(key==='mask')select('mask',t('Формат','Format'),['Pin4','IsoDate','Phone10'],v=>{mask=v;inp.value=masked()});
      inp.oninput=()=>{if(key==='mask')inp.value=masked();refresh()};
      update=()=>{if(key==='mask'){status.textContent=mask;return}const v=inp.value.trim(),at=v.indexOf('@'),dot=v.lastIndexOf('.');const valid=at>0&&at===v.lastIndexOf('@')&&dot>at+1&&dot<v.length-1&&!/[\x00-\x20\x7f]/.test(v);inp.setAttribute('aria-invalid',String(!valid));status.textContent=valid?t('Адрес принят','Valid address'):inp.value?t('Проверьте адрес','Check the address'):t('Обязательное поле','Required');};
      snippet=()=>key==='mask'?`bui.masked_input(mut v,"entry","Value",${quote(inp.value)},.${mask},${st()},|move s| Msg.Query(move s))`:`bui.validated_input(mut v,"mail","Email",${quote(inp.value)},\n  bui.FieldRules{required:true,kind:.Email},true,${st()},|move s| Msg.Query(move s))`;
    }else if(key==='toasts'){
      let id=0;const items=[],timers=new Set();signal.addEventListener('abort',()=>timers.forEach(clearTimeout),{once:true});
      const region=n('div',undefined,'gw-notices');region.setAttribute('aria-live','polite');box.append(btn(t('Показать уведомление','Show toast'),()=>{const item={id:++id};if(items.length===5)items.shift();items.push(item);const timer=setTimeout(()=>{timers.delete(timer);dismiss(item)},4000);timers.add(timer);refresh()}),region);
      function dismiss(item){const i=items.indexOf(item);if(i!==-1)items.splice(i,1);refresh();}
      update=()=>{region.replaceChildren();items.forEach(item=>{const row=n('div',undefined,'gw-card');row.append(n('strong',t('Сохранено','Saved')+' · '+item.id),btn('×',()=>dismiss(item)));region.append(row)});status.textContent=t('В очереди: ','In queue: ')+items.length;};
      snippet=()=>`let queue = ui.kit.ToastQueue.new()\nlet _ = queue.push(.Success,"Saved","",4000,true)\nbui.toast_region(mut v,"notices",queue,${D()},|id| Msg.Dismiss(id))`;
    }else if(key==='cards'){
      let tone='Elevated',empty=false;select('tone',t('Поверхность','Surface'),['Elevated','Outlined','Subtle','Default'],v=>{tone=v});
      update=()=>{box.replaceChildren();const card=n('div',undefined,'gw-card');card.dataset.tone=tone;card.append(n('strong',empty?t('Нет файлов','No files'):t('Рабочая папка','Workspace')),n('p',empty?t('Добавьте первый файл.','Add the first file.'):t('Файлов: 1','One local file.')),btn(empty?t('Создать файл','Create file'):t('Очистить','Clear'),()=>{empty=!empty;refresh()}));box.append(card)};
      snippet=()=>empty?`bui.empty_state(mut v,"empty","No files","Add your first file","Create",${D()},.Save)`:`bui.content_card(mut v,"card","Workspace","Local files",.${tone},${D()},\n  ${body('main.blood')})`;
    }else if(key==='split'||key==='docking'){
      let place=key==='split'?'Across':'Start',fraction=.37;const frame=n('div',undefined,'gw-panes'),panel=n('div',t('Инспектор','Inspector'),'gw-pane'),content=n('div',t('Документ','Document'),'gw-work'),handle=n('button','⋮','gw-divider');handle.type='button';handle.ariaLabel=t('Изменить размеры','Resize panes');frame.append(panel,handle,content);box.append(frame);
      const dock=key==='docking';select('place',dock?t('Расположение','Placement'):t('Ось','Axis'),dock?['Start','End','Bottom','Floating']:['Across','Down'],v=>{place=v});
      const clamp=x=>Math.min(.78,Math.max(.22,x));const vertical=()=>['Down','Bottom'].includes(place);const reverse=()=>['End','Bottom'].includes(place);
      handle.onpointerdown=e=>{handle.setPointerCapture(e.pointerId)};handle.onpointermove=e=>{if(!handle.hasPointerCapture(e.pointerId))return;const r=frame.getBoundingClientRect();const ratio=vertical()?(e.clientY-r.top)/r.height:(e.clientX-r.left)/r.width;fraction=clamp(reverse()?1-ratio:ratio);refresh()};
      handle.onkeydown=e=>{if(!['ArrowLeft','ArrowUp','ArrowDown','ArrowRight'].includes(e.key))return;e.preventDefault();fraction=clamp(fraction+(['ArrowLeft','ArrowUp'].includes(e.key)?-1:1)*(reverse()?-1:1)*.04);refresh()};
      update=()=>{frame.dataset.place=place;frame.style.setProperty('--extent',Math.round(fraction*100)+'%');handle.hidden=place==='Floating';status.textContent=place+' · '+Math.round(fraction*100)+'%';};
      snippet=()=>dock?`bui.dock_workspace(mut v,"work",bui.DockState{place:.${place},extent:${num(fraction*(place==='Bottom'?200:420))}},420.0,200.0,${D()},\n  |a| Msg.Dock(a),${body('Inspector')},${body('Document')})`:`bui.split_view(mut v,"panes",.${place},420.0,170.0,${num(fraction*420)},${D()},\n  |x| Msg.Slide(x),${body('Inspector')},${body('Document')})`;
    }else if(key==='editor'){
      const area=n('textarea');area.id='gw-editor';area.ariaLabel=t('Редактор кода','Code editor');area.spellcheck=false;area.value='fn sum() {\n    return 42\n}';const view=n('pre',undefined,'gw-syntax');view.ariaLabel=t('Подсветка','Highlighted source');let last=area.value,undo=[],redo=[];
      const history=(src,dst)=>{if(src.length){dst.push(area.value);area.value=src.pop();last=area.value;refresh();area.focus()}};
      const ub=btn(t('Отменить','Undo'),()=>history(undo,redo)),rb=btn(t('Повторить','Redo'),()=>history(redo,undo));box.append(area,ub,rb,view);
      area.onkeydown=e=>{const m=e.metaKey||e.ctrlKey;if(m&&['z','y'].includes(e.key.toLowerCase())){e.preventDefault();if(e.shiftKey||e.key.toLowerCase()==='y')history(redo,undo);else history(undo,redo)}};
      area.oninput=()=>{undo.push(last);if(undo.length>128)undo.shift();redo=[];last=area.value;refresh()};
      update=()=>{view.replaceChildren();for(const token of area.value.split(/(\/\/[^\n]*|"[^"\n]*"|\b(?:fn|let|pub|return|if|else|true|false)\b|\b\d+\b)/g)){const span=n('span',token);if(/^(?:fn|let|pub|return|if|else|true|false)$/.test(token))span.className='kw';else if(/^\d/.test(token))span.className='num';else if(token.startsWith('"'))span.className='str';else if(token.startsWith('//'))span.className='gw-comment';view.append(span)}ub.disabled=!undo.length;rb.disabled=!redo.length;};
      snippet=()=>`let editor = bui.EditorState.new(${quote(area.value)})\nbui.code_editor(mut v,"editor",editor,"blood",${D()},|move e| Msg.Editor(move e))`;
    }else if(key==='variants'){
      let tone='Solid',density='Regular',face='Tile',progress='Capsule',checked=false,count=0;
      select('button',t('Кнопка','Button'),['Solid','Outline','Quiet','Destructive'],v=>{tone=v});
      const ds=select('density',t('Плотность','Density'),['Compact','Regular','Roomy'],v=>{density=v});ds.value=density;
      select('toggle',t('Переключатель','Switch'),['Tile','Bare','Outline'],v=>{face=v});select('progress',t('Индикатор','Indicator'),['Capsule','Track','Meter'],v=>{progress=v});
      const push=btn(t('Сохранить','Save'),()=>{count++;refresh()}),flip=btn(t('Сетка','Grid'),()=>{checked=!checked;refresh()}),meter=n('div',undefined,'gw-meter');meter.setAttribute('role','progressbar');meter.ariaLabel=t('Загрузка','Progress');meter.setAttribute('aria-valuenow','75');meter.append(n('i'));flip.setAttribute('role','switch');box.append(push,flip,meter);
      update=()=>{push.dataset.tone=tone;flip.dataset.tone=face;flip.setAttribute('aria-checked',String(checked));box.dataset.density=density;meter.dataset.face=progress;status.textContent='.Save × '+count;};
      snippet=()=>`let set = bui.ControlSet{density:.${density},dark:${D()}}\nbui.button_variant(mut v,"save","Save",.${tone},set,true,.Save)\nbui.toggle_variant(mut v,"grid","Grid",${checked},.${face},set,.Toggle)\nbui.progress_variant(mut v,"progress",0.75,240.0,.${progress},set)`;
    }else if(key==='hidpi'){
      let backing=1,zoom=1;select('display',t('Масштаб дисплея','Display scale'),['1','1.25','1.5','2','3'],v=>{backing=+v});select('zoom',t('Масштаб окна','Window zoom'),['1','1.25','1.5'],v=>{zoom=+v});
      const canvas=n('canvas');canvas.width=360;canvas.height=96;canvas.ariaLabel=t('Увеличенная пиксельная сетка','Magnified pixel grid');box.append(canvas);
      update=()=>{const d=backing*zoom,c=canvas.getContext('2d');c.clearRect(0,0,360,96);c.fillStyle='#484a54';for(let i=0;i<36;i++)c.fillRect(i*10,0,1,96);c.fillStyle='#e93657';for(let i=1;i<=5;i++)c.fillRect(Math.round(i*1.3*d)*10,20,10,55);status.textContent=t('Линия в 1 px: ','1 px hairline: ')+(1/d).toFixed(3)+' pt';};
      snippet=()=>`let d = bui.display_scale(${String(backing).includes('.')?backing:num(backing)},${String(zoom).includes('.')?zoom:num(zoom)})\nlet x = bui.snap_point(1.3,d)\nv.rect("hairline",ui.Box{w:.Fixed(bui.hairline(d)),h:.Fixed(24.0),\n  style:v.style(ui.Style{bg:.Some(ui.Theme.dark().accent)})})\n// ${t('В настоящем окне используйте bui.sync_density при смене дисплея или масштаба.','In a window, call bui.sync_density when the display or zoom changes.')}`;
    }
    note.hidden=false;note.textContent=t('Предпросмотр работает в браузере. Ниже вызов нативного API; состояние и обработка сообщений принадлежат приложению.','This is a browser preview. The snippet calls the native API; the application owns state and handles messages.');
    return refresh;
  }
  window.BloodGalleryWorkspace={has:k=>Object.hasOwn(desc,k),details:k=>desc[k],guide:group,render};
})();

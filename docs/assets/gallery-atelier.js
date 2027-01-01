/* Blood UI 0.6: interactive, local browser analogues of native API examples. */
(() => {
  const ru=document.documentElement.lang==='ru', t=(ruText,en)=>ru?ruText:en;
  const desc={
    atelier:t('Три материала с разным характером: типографская бумага, приборная панель и оптическое стекло.','Three material languages: tactile letterpress, instrumentation and optical glass.'),
    glyphs:t('Шестнадцать векторных знаков на общей сетке. Выбери знак и проверь его в движении.','Sixteen vector marks on one grid. Select a glyph and inspect it in motion.'),
    orbitdial:t('Поворотная ручка с шаговой шкалой. Потяни указатель или используй клавиши.','A radial instrument with engraved ticks. Drag its pointer or use the keyboard.'),
    chapterrail:t('Связанная шкала этапов с прямым переходом и доступным с клавиатуры выбором.','A connected chapter rail with direct selection and keyboard navigation.'),
    cues:t('Один канал движения: задержки, плавный вход и пружинное завершение.','One motion track: staggered delays, a smooth reveal and a spring finish.'),
    richblocks:t('Структурированный документ: текст, списки, ссылки, таблицы и локальное изображение.','A structured document: paragraphs, lists, links, tables and a local image.'),
    seriesplot:t('Обе серии по исходным значениям. Выбор интервала, зум, легенда и подсказка.','Two real data series with range selection, zoom, legend toggles and value inspection.')
  };
  const names=['Arrow','Check','Bolt','Sun','Search','Play','Pause','Link','Layers','Sliders','Heart','Download','Pulse','Spark','Compass','Loop'];
  const paths=['M3 12H21M14 5l7 7-7 7','M3 12l6 6L21 5','M14 2 4 13h7l-2 9 12-12h-8z','M12 8a4 4 0 1 0 .01 0M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2','M16 10a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0m-1 5 6 6','M6 3l14 9-14 9z','M8 4v16m8-16v16','M10 14l4-4M7 12l-2 2a3.5 3.5 0 0 0 5 5l3-3m-2-8 3-3a3.5 3.5 0 0 1 5 5l-2 2','M3 6l9 4 9-4M3 11l9 4 9-4M3 16l9 4 9-4','M5 3v18m7-18v18m7-18v18M3 7h4m3 8h4m3-8h4','M12 20 4 12C-1 4 8 0 12 7c4-7 13-3 8 5z','M12 2v13m-5-5 5 5 5-5M4 20h16','M2 13h4l3-9 5 16 3-9h5','M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z','M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0m-4-6-4 7-6 5 4-8z','M6 6a8 8 0 1 1-2 8M5 3v5h5'];
  const all=['Press','Relay','Opal'], titles=['Letterpress','Signal relay','Opal glass'], ns='http://www.w3.org/2000/svg';
  function svg(tag,attrs){const node=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));return node}
  function mark(name){const x=svg('svg',{viewBox:'0 0 24 24',fill:'none','aria-hidden':'true','stroke':'currentColor','stroke-width':'1.7','stroke-linecap':'round','stroke-linejoin':'round'});x.append(svg('path',{d:paths[names.indexOf(name)]}));return x}
  const lit=x=>JSON.stringify(String(x)).replaceAll('$',()=> '$$'), f=x=>Number(x).toFixed(2);
  function render(key,{preview,controls,field,el,note,code,theme,signal}){
    const n=(tag,text,cls)=>el(tag,cls||'',text), button=(label,fn)=>{const a=n('button',label,'at-action');a.type='button';a.onclick=fn;return a};
    const root=n('div',null,'at-lab'), pane=n('div',null,'at-pane');root.append(pane);preview.append(root);
    let look='Relay', motion=!matchMedia('(prefers-reduced-motion: reduce)').matches, value=t('Образец','Specimen'), count=0;
    let update=()=>{}, snippet=()=>'';
    function refresh(){root.dataset.house=look;root.dataset.mode=theme()?'dark':'light';root.dataset.motion=String(motion);update();code.textContent=snippet()}
    const m=()=>'bui.Material{house:.'+look+',dark:'+theme()+',motion:'+motion+'}';
    const select=(id,label,pairs,chosen,cb)=>{const a=n('select');pairs.forEach(([val,caption])=>{const o=n('option',caption);o.value=val;a.append(o)});a.value=chosen;field('at-'+id,label,a);a.onchange=()=>{cb(a.value);refresh()};return a};
    const material=select('house',t('Материал','Material'),all.map((x,i)=>[x,titles[i]]),look,x=>look=x);
    const motionCheck=n('input');motionCheck.type='checkbox';motionCheck.checked=motion;field('at-motion',t('Движение','Motion'),motionCheck);motionCheck.onchange=()=>{motion=motionCheck.checked;refresh()};
    matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',e=>{if(e.matches){motion=false;motionCheck.checked=false;refresh()}},{signal});
    const range=(label,min,max,val,cb)=>{const a=n('input');a.type='range';a.min=min;a.max=max;a.value=val;a.setAttribute('aria-label',label);a.oninput=()=>cb(+a.value);return a};
    const tag=n('div','BLOOD  /  MATERIAL LAB      •      06','at-over');pane.append(tag);
    if(key==='atelier'){
      const deck=n('div',null,'at-swatches');root.prepend(deck);const chips=all.map((x,i)=>{const b=button(titles[i],()=>{look=x;material.value=x;refresh()});b.dataset.swatch=x;deck.append(b);return b});
      const header=n('div',null,'at-head'),seal=n('span',null,'at-seal'),serial=n('span','','at-code'),title=n('h3','','at-title'),detail=n('p','','at-description'),rule=n('div',null,'at-rule');
      header.append(seal,serial);const lbl=n('label',t('Метка образца','Specimen label'),'at-label'),entry=n('input');entry.id='at-field';entry.value=value;lbl.htmlFor=entry.id;entry.oninput=()=>{value=entry.value;refresh()};
      const foot=n('div',null,'at-foot'),go=button('',()=>{count++;refresh()}),result=n('output');go.id='at-activate';foot.append(go,result);pane.append(header,rule,title,detail,lbl,entry,foot);
      update=()=>{const i=all.indexOf(look);chips.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));seal.replaceChildren(mark(['Layers','Pulse','Spark'][i]));serial.textContent=['P—01 / EDITION','R—02 / BAND 12','O—03 / SPECTRUM'][i];title.textContent=titles[i];
        detail.textContent=[t('Тёплая бумага, контрастный шрифт и печатная линейка.','Warm stock, sharp type and printer’s rules.'),t('Ступенчатая клавиша, шкала и люминофор.','A stepped key, indexed ticks and phosphor.'),t('Оптическая кромка, матовая поверхность и мягкий блик.','An optical rim, frosted surface and soft highlight.')][i];
        go.replaceChildren(mark(['Arrow','Bolt','Spark'][i]),document.createTextNode([t('Оттиск','Print proof'),t('Импульс','Send pulse'),t('Преломить','Refract')][i]));result.textContent=String(count).padStart(3,'0')+' / '+t('действий','actions')};
      snippet=()=>'let material = '+m()+'\nbui.atelier_card(mut v,"sample","SERIES 06",'+lit(titles[all.indexOf(look)])+',"Material study",.Layers,material,|mut v| {\n  bui.atelier_field(mut v,"name","Label",'+lit(value)+',material,|move x| Msg.Query(move x))\n  bui.atelier_button(mut v,"action","Run",.Bolt,material,false,.Export)\n})';
    }else if(key==='glyphs'){
      let chosen=12;const big=n('div',null,'at-bigmark'),grid=n('div',null,'at-glyphgrid'),caption=n('output','','at-label');
      const items=names.map((name,i)=>{const a=button('',()=>{chosen=i;refresh()});a.setAttribute('aria-label',name);a.append(mark(name));grid.append(a);return a});pane.append(big,caption,grid);
      update=()=>{big.replaceChildren(mark(names[chosen]));caption.textContent=String(chosen+1).padStart(2,'0')+' / 16 · '+names[chosen];items.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===chosen)))};
      snippet=()=>'let material = '+m()+'\nbui.glyph(mut v,"mark",.'+names[chosen]+',40.0,bui.inks(material).accent,material.motion)';
    }else if(key==='orbitdial'){
      let ratio=.62;const ring=n('button',null,'at-dial');ring.type='button';ring.id='at-dial';ring.setAttribute('role','slider');ring.setAttribute('aria-label',t('Интенсивность','Intensity'));ring.setAttribute('aria-valuemin','0');ring.setAttribute('aria-valuemax','100');
      const needle=n('i');ring.append(needle);const out=n('output','','at-digit');pane.append(ring,out);
      function set(x){ratio=Math.min(1,Math.max(0,x));refresh()}
      function point(e){const r=ring.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;if(x*x+y*y<r.width*r.width*.008)return;
        const a=(Math.atan2(y,x)-Math.PI*.75+Math.PI*2)%(Math.PI*2);set(a>Math.PI*1.5?(a<Math.PI*1.75?1:0):a/(Math.PI*1.5))}
      ring.onpointerdown=e=>{if(e.button!==0)return;ring.setPointerCapture(e.pointerId);point(e)};ring.onpointermove=e=>{if(ring.hasPointerCapture(e.pointerId))point(e)};
      ring.onkeydown=e=>{const vals={ArrowLeft:ratio-.01,ArrowRight:ratio+.01,ArrowDown:ratio-.01,ArrowUp:ratio+.01,Home:0,End:1};if(e.key in vals){e.preventDefault();set(vals[e.key])}};
      update=()=>{ring.style.setProperty('--deg',(-135+ratio*270)+'deg');ring.style.setProperty('--portion',(ratio*270)+'deg');ring.setAttribute('aria-valuenow',Math.round(ratio*100));out.textContent=Math.round(ratio*100)+'%'};
      snippet=()=>'bui.orbit_dial(mut v,"dial","Intensity",'+f(ratio)+','+m()+',|x| Msg.Slide(x))';
    }else if(key==='chapterrail'){
      const labels=['Capture','Measure','Compare','Publish'];let active=1;const rail=n('div',null,'at-rail'),caption=n('output','','at-digit');
      const steps=labels.map((s,i)=>{const a=button(String(i+1),()=>{active=i;refresh()});a.setAttribute('aria-label',s);a.onkeydown=e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();active=Math.max(0,Math.min(3,i+(e.key==='ArrowRight'?1:-1)));refresh();steps[active].focus()}};rail.append(a);return a});pane.append(rail,caption);
      update=()=>{steps.forEach((s,i)=>{s.dataset.done=String(i<=active);s.setAttribute('aria-pressed',String(i===active))});caption.textContent=labels[active]};
      snippet=()=>'bui.chapter_rail(mut v,"rail",["Capture","Measure","Compare","Publish"],'+active+','+m()+',|i| Msg.Pick(i))';
    }else if(key==='cues'){
      let open=true;const grid=n('div',null,'at-cues');const boxes=['Spark','Pulse','Check'].map((name,i)=>{const a=n('span');a.style.setProperty('--i',i);a.append(mark(name));grid.append(a);return a});
      const a=button(t('Переключить','Toggle sequence'),()=>{open=!open;refresh()});pane.append(grid,a);
      update=()=>{grid.dataset.open=String(open);a.setAttribute('aria-expanded',String(open))};
      snippet=()=>'let material = '+m()+'\nfor i in 0..3 {\n  bui.stagger_reveal(mut v,"tile$i",'+open+',i,3,material,|mut v| {\n    bui.glyph(mut v,"mark",.Spark,24.0,bui.inks(material).accent,false)\n  })\n}';
    }else if(key==='richblocks'){
      const editor=n('div',null,'at-document'),bar=n('div',null,'at-toolbar');const blocks=[];
      function add(kind){const block=n('div',null,'at-block');block.dataset.kind=kind;const obj={kind,fields:[]};
        const inp=(val,label)=>{const a=n('input');a.setAttribute('aria-label',label);a.value=val;a.oninput=()=>refresh();obj.fields.push(a);return a};
        if(kind==='Text'){block.append(inp(t('Полевые заметки','Field notes'),'Text'))}
        if(kind==='List'){const list=n('ol');for(let i=0;i<2;i++){const li=n('li');li.append(inp(['Observe','Compare'][i],'List item '+(i+1)));list.append(li)}block.append(list)}
        if(kind==='Link'){block.append(inp('Documentation','Label'),inp('https://kirillsql1kaa11.github.io/blood-libs/','URL'))}
        if(kind==='Table'){const tbl=n('table');for(let r=0;r<2;r++){const tr=n('tr');for(let c=0;c<2;c++){const td=n('td');td.append(inp(['Key','Value','A','24'][r*2+c],'Cell '+(r+1)+','+(c+1)));tr.append(td)}tbl.append(tr)}block.append(tbl)}
        if(kind==='Image'){const im=n('div',null,'at-image');im.setAttribute('role','img');im.setAttribute('aria-label','Diagonal signal bands');block.append(im)}
        block.append(button(t('Удалить','Remove'),()=>{blocks.splice(blocks.indexOf(obj),1);block.remove();refresh()}));editor.append(block);blocks.push(obj);refresh()}
      for(const k of ['Text','List','Link','Table','Image']){bar.append(button(k,()=>{if(blocks.length<32)add(k)}))}
      pane.append(bar,editor);add('Text');add('Table');
      snippet=()=>{let lines=['let doc = bui.RichSheet{}'];for(const b of blocks){const vals=b.fields.map(q=>lit(q.value));lines.push(b.kind==='Text'?'let _ = doc.add_text('+vals[0]+')':b.kind==='List'?'let _ = doc.add_list(['+vals.join(',')+'],true)':b.kind==='Link'?'let _ = doc.add_link('+vals.join(',')+')':b.kind==='Table'?'let _ = doc.add_table(2,['+vals.join(',')+'])':'// Use an image ID returned by your window, not a file path.\n// let _ = doc.add_image(image,ui.Size{w:160.0,h:80.0},"Diagonal signal bands")')}lines.push('bui.rich_sheet(mut v,"doc",doc,'+m()+',|move e| Msg.Block(move e))');return lines.join('\n')};
    }else if(key==='seriesplot'){
      const data=[[21,18,26,22,32,30,42,39,48,43,51,56],[13,16,13,18,16,21,26,24,29,31,28,34]],colors=['#ed7890','#6ba9ec'],labels=Array.from({length:12},(_,i)=>String(i+1).padStart(2,'0'));
      let first=0,last=11,hover=0,anchor=null,end=null,visible=[true,true];const actions=n('div',null,'at-toolbar'),legend=n('div',null,'at-toolbar'),chart=svg('svg',{viewBox:'0 0 420 150','aria-label':'Series plot',role:'img'}),out=n('output','','at-label');chart.classList.add('at-chart');
      function zoom(mult){const count=Math.min(12,Math.max(2,Math.ceil((last-first+1)*mult)));first=Math.min(12-count,Math.max(0,hover-Math.floor(count/2)));last=first+count-1;refresh()}
      function pan(dir){let span=last-first;first=Math.max(0,Math.min(11-span,first+dir*Math.max(1,Math.floor((span+1)/3))));last=first+span;hover=first;refresh()}
      [['←',()=>pan(-1)],['−',()=>zoom(2)],['+',()=>zoom(.5)],['→',()=>pan(1)],['Fit',()=>{first=0;last=11;refresh()}],['Clear',()=>{anchor=end=null;refresh()}]].forEach(([l,cb])=>actions.append(button(l,cb)));
      const lg=['Orbit','Echo'].map((name,i)=>{const a=button(name,()=>{visible[i]=!visible[i];refresh()});a.style.setProperty('--trace',colors[i]);legend.append(a);return a});
      const from=range('Start',0,11,0,i=>{end=end??last;anchor=Math.min(i,end);refresh()}),to=range('End',0,11,11,i=>{anchor=anchor??first;end=Math.max(i,anchor);refresh()});const sliders=n('div',null,'at-toolbar');sliders.append(from,to);
      chart.onpointermove=e=>{const r=chart.getBoundingClientRect();hover=first+Math.round(Math.max(0,Math.min(1,((e.clientX-r.left)/r.width*420-12)/396))*(last-first));refresh()};
      chart.onclick=e=>{if(e.shiftKey && anchor!==null)end=hover;else anchor=end=hover;refresh()};
      pane.append(actions,chart,legend,out,sliders);
      update=()=>{chart.replaceChildren();let xs=i=>12+396*(i-first)/Math.max(1,last-first);const vs=data.flatMap((d,i)=>visible[i]?d.slice(first,last+1):[]),hi=Math.max(1,...vs),ys=v=>136-v/hi*126;
        for(let i=0;i<4;i++)chart.append(svg('line',{x1:12,x2:408,y1:8+i*41,y2:8+i*41,stroke:'var(--rule)'}));
        if(anchor!==null){let a=Math.max(first,Math.min(anchor,end)),b=Math.min(last,Math.max(anchor,end));if(b>=a)chart.append(svg('rect',{x:xs(a),width:Math.max(1,xs(b)-xs(a)),y:8,height:128,fill:'var(--accent)',opacity:.16}))}
        data.forEach((d,i)=>{lg[i].setAttribute('aria-pressed',String(visible[i]));if(visible[i])chart.append(svg('polyline',{points:d.slice(first,last+1).map((v,j)=>xs(j+first)+','+ys(v)).join(' '),fill:'none',stroke:colors[i],'stroke-width':2.8,'stroke-linecap':'round','stroke-linejoin':'round'}))});
        hover=Math.min(last,Math.max(first,hover));chart.append(svg('line',{x1:xs(hover),x2:xs(hover),y1:8,y2:136,stroke:'var(--muted)','stroke-dasharray':'3 3'}));out.textContent=labels[hover]+'   '+data.map((d,i)=>visible[i]?['Orbit','Echo'][i]+': '+d[hover]:'').filter(Boolean).join(' · ');
        from.min=to.min=first;from.max=to.max=last;from.value=anchor??first;to.value=end??last;chart.dataset.window=first+':'+last};
      snippet=()=>{let lines=['let chart = bui.SeriesPlot.new(['+labels.map(lit).join(',')+'])'];data.forEach((d,i)=>lines.push('let _ = chart.add('+lit(['Orbit','Echo'][i])+',['+d.map((x,j)=>f(x)+(j===0?'f32':'')).join(',')+'])'));visible.forEach((v,i)=>{if(!v)lines.push('chart.apply(.Toggle('+i+'))')});if(anchor!==null)lines.push('chart.apply(.Anchor('+anchor+'));chart.apply(.Extend('+end+'))');lines.push('bui.series_plot(mut v,"plot",chart,'+m()+',|e| Msg.Series(e))');return lines.join('\n')};
    }
    note.hidden=false;note.textContent=t('Интерактивная HTML-модель. Скопируй нативный пример или запусти Demo.exe --showcase.','Interactive HTML model. Copy the native example or run Demo.exe --showcase.');
    return refresh;
  }
  window.BloodAtelier={has:k=>Object.hasOwn(desc,k),details:k=>desc[k],guide:()=>'atelier',render};
})();

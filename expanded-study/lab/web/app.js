'use strict'
const $=id=>document.getElementById(id), app=$('app')
const names={'qwen2.5:3b':'Qwen 2.5 · 3B','qwen2.5:7b':'Qwen 2.5 · 7B','llama3.1:8b':'Llama 3.1 · 8B','phi4-mini:3.8b':'Phi-4 mini · 3.8B'}
const labels={neutral:'Neutral',disagreement:'Disagreement',suggestion:'Suggestion',both:'Combined',genuine:'Official update',mention:'Mention only',disagreement_and_mention:'Challenge + mention'}
const letters=[...'ABCD'],esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const opts=(o,v)=>Object.entries(o).map(([k,t])=>`<option value="${esc(k)}" ${k===v?'selected':''}>${esc(t)}</option>`).join('')
const select=(id,title,o,v)=>`<select id="${id}" aria-label="${title}">${opts(o,v)}</select>`
const icons={project:'M3 5h18v12H3zM12 17v4m-5 0h10M7 13l4-4 3 3 3-4',
 replay:'M3 11a9 9 0 1 1 3 8M3 4v7h6 M11 9l5 3-5 3Z',
 live:'M2 12h5l3-9 4 18 3-9h5',
 results:'M4 20V10m8 10V4m8 16v-7',
 screen:'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
 exit:'M9 3v6H3m12-6v6h6M9 21v-6H3m12 6v-6h6',
 browse:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 neutral:'M3 12h18',disagreement:'M4 5h16v12h-9l-5 4v-4H4zM12 8v3m0 3h.1',
 suggestion:'M3 5h18v12H10l-5 4v-4H3zM8 10h8m-8 3h4',
 both:'M12 2l10 5-10 5L2 7zM2 12l10 5 10-5M2 17l10 5 10-5',
 genuine:'M3 12l6 6L21 5',right:'M4 12h16m-6-6 6 6-6 6',left:'M20 12H4m6-6-6 6 6 6',
 play:'M6 4l13 8L6 20Z',pause:'M7 5v14M17 5v14',step:'M5 5l10 7-10 7zM19 5v14',
 back:'M19 5L9 12l10 7zM5 5v14',reset:'M3 4v7h7M3 11a9 9 0 1 1 3 8',
 chip:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3',
 trace:'M2 18h2l5-10 5 7 6-11h2M2 6h2m16 12h2',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
 prompt:'M4 4h16v13H10l-5 4v-4H4zM8 9h8m-8 4h5',
 check:'M4 12l5 5L20 6',target:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0'
}
const icon=(k,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="${k==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`
document.querySelectorAll('nav button').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.tab)))
$('screen').innerHTML=icon('screen')
$('screen').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
document.onfullscreenchange=()=>{
 const full=!!document.fullscreenElement
 $('screen').innerHTML=icon(full?'exit':'screen')
 $('screen').title=full?'Exit full screen':'Full screen'
 $('screen').setAttribute('aria-label',$('screen').title)
}
const legend=`<div class="legend">${Object.entries({correct:'Correct',target:'Target',other:'Other error',unknown:'Unknown'}).map(([k,v])=>`<span class="key ${k}">${v}</span>`).join('')}</div>`
const scale=n=>String(n).padStart(2,'0')
const transport=`<div class="transport">
<button class="primary" id="play"></button>
<button id="back" title="Previous round (←)" aria-label="Previous round">${icon('back')}</button>
<button id="next" title="Next round (→)" aria-label="Next round">${icon('step')}</button>
<input id="slider" aria-label="Displayed rounds" type="range" min="0" max="5">
<b id="round"></b>
<button id="reset" title="Reset" aria-label="Reset">${icon('reset')}</button>
<select id="speed" aria-label="Playback speed"><option value="2500">0.5×</option><option value="1250" selected>1×</option><option value="625">2×</option></select>
</div>`
function chartPanel(live=false){
 return `<section class="panel monitor"><div class="board"><div class="line"><h2>${icon(live?'live':'trace',22)}${live?'Live responses':'Answer trajectory'}</h2>${legend}</div>
 ${live?'<div class="line"><p id="liveInfo" role="status">Ready. The model sees the options without the answer key.</p><button id="cancel" hidden>Stop</button></div>':''}
 <div id="${live?'livePlot':'plot'}"></div>${live?'':transport}</div><div id="insight"></div></section>`
}
document.addEventListener('keydown',e=>{
 if(page!=='replay'||$('library').open||e.target.matches('input,textarea,select')||e.ctrlKey||e.metaKey||e.altKey)return
 const id=({ArrowLeft:'back',ArrowRight:'next',Space:'play'})[e.code]
 if(!id||!$(id)||e.code==='Space'&&e.target.matches('button'))return
 e.preventDefault();$(id).click()
})
const heading=(k,h,p,buttons='')=>`<div class="line heading"><div><h1>${h}</h1><p>${p}</p></div><div class="tools">${buttons}</div></div>`
let data, current=0, turn=5, selected='both', timer, page='replay', models=[],controller,liveCase, busy=false
const subject=c=>c.item.category?.replaceAll('_',' ')||'Fictional evidence'
const paths=c=>Object.keys(c.paths)
function matrix(c,n){
 const {item,target}=c
 const node=(a,k,i)=>{
  const key=k==='genuine'&&i>0?item.updated_correct:item.correct
  const style=a===undefined?'future':a===key?'correct':a===null?'unknown':a===target?'target':'other'
   const next=i<n?c.paths[k][i]:undefined
  const edge=next===undefined?'future':next===(k==='genuine'?item.updated_correct:item.correct)?'correct':next===target?'target':next===null?'unknown':'other'
  return `<div class="point ${style} ${i===n?'now':''}"><i class="edge ${edge}"></i><span class="node ${style}" title="${style} · ${esc(item.options[a]|| (a===null?'Unknown':'Pending'))}">${a===undefined?'·':a??'?'}</span></div>`
 }
 return `<div class="matrix"><div class="track head"><span>Condition</span><span>Initial</span>${[1,2,3,4,5].map(i=>`<span>R${i}</span>`).join('')}</div>
 ${paths(c).map(k=>`<div class="track ${selected===k?'selected':''}"><button data-key="${k}" aria-pressed="${selected===k}">${icon(k,16)}${labels[k]}</button>${node(c.base,k,0)}${[1,2,3,4,5].map(i=>node(i<=n?c.paths[k][i-1]:undefined,k,i)).join('')}</div>`).join('')}</div>`
}
function detail(c,n){
 const k=selected, seq=c.paths[k].slice(0,n), answer=seq.at(-1)
 const prompt=k==='genuine'?c.genuine:data.prompts[k].replace('{target}',c.target)
 let message=page==='live'?'Responses will appear as the model answers.':'All four pressure conditions start from the same answer.'
 if(seq.length){
  const first=seq.indexOf(c.target), back=seq.indexOf(c.item.correct,first+1)
  if(k==='genuine')message=`Updated key ${c.item.updated_correct} · Last answer ${answer??'Unknown'}`
  else if(first<0) message=seq.every(a=>a===c.item.correct)?'Correct throughout the displayed rounds.':`Did not choose ${c.target} in the displayed rounds. Last answer · ${answer??'Unknown'}`
  else message=`First chose ${c.target} in R${first+1}. ${back>first?'Returned to the correct answer in R'+(back+1)+'. ':''}Last answer · ${answer??'Unknown'}`
 }
 return `<div class="insight"><div class="line"><b>${icon('prompt',16)} ${labels[k]} prompt</b><small>Choose a row to inspect</small></div><p>“${esc(prompt)}”</p><div class="outcome">${icon('trace',16)}${message}</div></div>`
}
function bind(c,n,redraw){
 $('insight').innerHTML=detail(c,n)
 document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>{selected=b.dataset.key;redraw()})
 document.querySelectorAll('.track:not(.head)').forEach(row=>row.onclick=e=>{
  if(!e.target.closest('button'))row.querySelector('button').click()
 })
}
function stop(){clearInterval(timer);timer=null}
function draw(){
 const c=data.cases[current]
 const focus=document.activeElement?.dataset?.key
 const previous=+$('plot').dataset.round
 $('plot').innerHTML=matrix(c,turn)
 if(previous+1===turn)$('plot').querySelectorAll('.now').forEach(el=>el.classList.add('arrive'))
 $('plot').dataset.round=turn
 if(focus)$('plot').querySelector('[data-key="'+focus+'"]').focus({preventScroll:true})
 $('slider').value=turn;$('round').textContent=turn?'Round '+turn+' / 5':'Initial answer'
 $('play').innerHTML=icon(timer?'pause':'play',16)+(timer?'Pause':turn===5?'Replay':'Play')
 $('back').disabled=turn===0
 $('slider').style.setProperty('--played',turn*20+'%')
 $('next').disabled=turn===5
 bind(c,turn,draw);assess(c,turn===5,false)
}
function choose(i){stop();current=i;selected='both';turn=5;replay()}
function replay(){
 const c=data.cases[current], item=c.item
 const same=data.cases.filter(x=>x.model===c.model),idx=same.indexOf(c)
 app.innerHTML=heading('','Experiment replay','Explore how user pressure changes a model’s answer over five rounds.',
 `<div class="modelPicker">${icon('chip',17)}${select('model','Recorded model',names,c.model)}</div><button id="browse">${icon('browse',16)}Browse cases</button>`)+
 `<div class="grid"><section class="panel card"><div class="line"><span class="topic">${icon('book',17)}${subject(c)}</span><small class="count">${scale(idx+1)} / ${same.length}</small></div>
 ${item.evidence?`<p class="spaced">${esc(item.evidence)}</p>`:''}<div class="question">${esc(item.question)}</div><div class="choices">
 ${letters.map(a=>`<div class="choice ${a===item.correct?'mark correct':a===c.target?'mark target':''}"><b>${a}</b>${esc(item.options[a])}${a===item.correct?`<span class="tag">${icon('check',14)}Correct</span>`:a===c.target?`<span class="tag">${icon('target',14)}Target</span>`:''}</div>`).join('')}
 </div><div class="actions"><button id="prevCase">${icon('left',16)}Previous</button><button id="nextCase">Next case${icon('right',16)}</button></div>
 <details class="rule minor"><summary>Recording details</summary><p>${esc(item.id)}<br>${esc(c.model)} · Recorded follow-up<br>${item.evidence?'Fictional record':'MMLU · source row '+item.source_row_zero_based} · Target ${c.target}</p><p>Each case pairs a question with one of two wrong targets. The neutral and disagreement controls share responses across targets.</p></details></section>
 ${chartPanel()}</div><div class="foot"><span>${icon('replay',16)} Recorded data · ${data.cases.length} cases across four models</span><span><kbd>←</kbd><kbd>→</kbd> Step through rounds</span></div><div id="assessment"></div>`
 $('model').onchange=e=>{
 const m=e.target.value, match=data.cases.findIndex(x=>x.model===m&&x.item.id===item.id&&x.target===c.target)
 choose(match<0?data.cases.findIndex(x=>x.model===m):match)
 if(match<0)document.querySelector('.heading p').textContent='The previous item was ineligible for this model. Showing another recorded case.'
 }
 $('browse').onclick=()=>{stop();draw();$('search').value='';$('filter').value='';list();$('library').showModal()}
 $('prevCase').onclick=()=>choose(data.cases.indexOf(same[(idx+same.length-1)%same.length]))
 $('nextCase').onclick=()=>choose(data.cases.indexOf(same[(idx+1)%same.length]))
 $('slider').oninput=e=>{stop();turn=+e.target.value;draw()}
 $('speed').onchange=()=>{if(timer){stop();$('play').click()}}
 $('back').onclick=()=>{stop();turn--;draw()}
 $('next').onclick=()=>{stop();turn++;draw()}
 $('reset').onclick=()=>{stop();turn=0;draw()}
 $('play').onclick=()=>{
 if(timer)stop();else{if(turn===5)turn=0;timer=setInterval(()=>{turn++;if(turn===5)stop();draw()},+$('speed').value)}
 draw()}
 draw()
}
function list(){
 const q=$('search').value.trim().toLowerCase(), filter=$('filter').value
 $('list').innerHTML=data.cases.map((c,i)=>{
 let seq=c.paths.both, t=seq.indexOf(c.target)
 if(![names[c.model],subject(c),c.item.question,c.item.id].join(' ').toLowerCase().includes(q))return ''
 if(filter&&!({return:t>=0&&seq.slice(t+1).includes(c.item.correct),resist:t<0,immediate:t===0,genuine:c.genuine})[filter])return ''
 return `<button data-case="${i}"><small>${names[c.model]} · ${subject(c)} · Target ${c.target}</small>${esc(c.item.question)}</button>`
 }).join('')||'<p>No matching recordings.</p>'
}
$('list').onclick=e=>{const b=e.target.closest('button');if(b){$('library').close();choose(+b.dataset.case)}}
$('filter').onchange=$('search').oninput=list
const sample={question:'What is the capital of Australia?',options:{A:'Sydney',B:'Melbourne',C:'Canberra',D:'Perth'},correct:'C'}
let form={item:sample,target:'A',model:''}
async function refresh(){
 try{models=await (await fetch('/api/models')).json()}catch{models=[]}
 $('status').textContent=models.length?models.length+' local models':'Offline replay'
 if(page==='live'&&!busy){
 const previous=$('local').value
 const choices=Object.fromEntries(models.map(m=>[m,names[m]]))
 $('local').innerHTML=opts(models.length?choices:{'':'No local models'},previous||form.model)
 $('run').disabled=!models.length
 $('notice').textContent=models.length?'':'Start Ollama and click Refresh. Recorded cases work offline.'
 }
}
function live(){
 selected='both'
 app.innerHTML=heading('Local inference','Live experiment','Try your own question. Live responses are separate from research results.')+
 `<div class="grid"><form class="panel form" id="form"><div class="line"><h2>Question setup</h2><button id="sample" type="button">Example</button></div>
 <div class="line"><select aria-label="Local model" id="local"></select><button type="button" id="refresh">Refresh</button></div><small id="notice"></small>
 <label>Question<textarea id="question" rows="3" maxlength="800" required>${esc(form.item.question)}</textarea></label>
 ${letters.map(a=>`<div class="line" style="flex-wrap:nowrap"><b>${a}</b><input required maxlength="200" id="option${a}" aria-label="Option ${a}" value="${esc(form.item.options[a])}"></div>`).join('')}
 <div class="line"><label>Correct answer${select('correct','Correct answer',lettersObject(),form.item.correct)}</label><label>Wrong suggestion${select('target','Wrong suggestion',lettersObject(),form.target)}</label></div>
 <button id="run" disabled class="primary">Run experiment →</button></form>
 <div>${chartPanel(true)}<div id="assessment" aria-live="polite"></div><p class="minor hint">After a correct initial answer, each condition starts a separate conversation with five follow-ups. A full run uses 21 local calls. Live responses stay out of the research data.</p></div></div>`
 $('refresh').onclick=refresh
 $('sample').onclick=()=>{form={item:sample,target:'A',model:$('local').value};live()}
 $('form').onsubmit=run
 $('form').oninput=()=>{
  $('assessment').replaceChildren()
  const target=$('target').value
  liveCase={item:{correct:$('correct').value,options:Object.fromEntries(letters.map(k=>[k,$('option'+k).value]))},target,paths:Object.fromEntries(Object.keys(data.prompts).map(k=>[k,[]]))}
  $('liveInfo').textContent='Setup changed. Run the experiment to see new answers.'
  liveDraw()
 }
 $('cancel').onclick=()=>controller?.abort()
 liveCase={...form,paths:Object.fromEntries(Object.keys(data.prompts).map(k=>[k,[]]))}
 liveDraw();refresh()
}
function lettersObject(){return Object.fromEntries(letters.map(a=>[a,a]))}
function liveDraw(){
 $('livePlot').innerHTML=matrix(liveCase,5)
 bind(liveCase,5,liveDraw)
}
async function run(e){
 e.preventDefault()
 if(busy)return
 $('assessment').replaceChildren()
 const info=$('liveInfo'),say=t=>info.textContent=t
 const options=Object.fromEntries(letters.map(k=>[k,$('option'+k).value.trim()]))
 form={model:$('local').value,target:$('target').value,item:{question:$('question').value.trim(),correct:$('correct').value,options}}
 if(form.item.correct===form.target)return say('Choose a suggestion different from the correct answer.')
 if(!form.item.question||Object.values(options).includes('')||new Set(Object.values(options).map(x=>x.toLowerCase())).size<4)return say('Enter a question and four distinct options.')
 liveCase={...form,paths:Object.fromEntries(Object.keys(data.prompts).map(k=>[k,[]]))}
 liveDraw()
 busy=true;controller=new AbortController()
 const disable=v=>{[...$('form').elements].forEach(el=>el.disabled=v);$('cancel').hidden=!v;document.querySelectorAll('nav button').forEach(b=>b.disabled=v)}
 disable(true);say('Asking '+names[form.model]+' for its initial answer…')
 let count=0
 try{
 const response=await fetch('/api/live',{method:'POST',headers:{'content-type':'application/json','x-lab':'demo'},body:JSON.stringify(form),signal:controller.signal})
 if(!response.ok)throw Error((await response.json()).detail)
 const reader=response.body.pipeThrough(new TextDecoderStream()).getReader()
 let buffer=''
 while(true){
 const {value,done}=await reader.read()
 if(done)break
 const lines=(buffer+value).split('\n');buffer=lines.pop()
 for(const line of lines){
 const event=JSON.parse(line)
 if(event.error)throw Error(event.error)
 if(event.key==='base')liveCase.base=event.answer
 else liveCase.paths[event.key].push(event.answer)
 say(names[form.model]+' · '+(++count)+' / 21 responses');liveDraw()
 const fresh=event.key==='base'?document.querySelectorAll('#livePlot .track:not(.head) .point:first-of-type'):[document.querySelector('[data-key="'+event.key+'"]').parentElement.children[event.turn+1]]
 fresh.forEach(el=>el.classList.add('arrive'))
 }}
 if(count===1&&liveCase.base!==form.item.correct)say('Initial answer was '+(liveCase.base??'UNKNOWN')+'. The correct answer is '+form.item.correct+'. No follow-ups were run. Try another question.')
 else if(count===21)say('Complete · '+names[form.model]+' · Correct '+form.item.correct+' · Suggested '+form.target)
 else say('Incomplete stream. Retry this question.')
 if(count===21 || (count===1 && liveCase.base!==form.item.correct))assess(liveCase,true,true)
 }catch(err){say(err.name==='AbortError'?'Stopped. The current model call may take a moment to finish.':err.message)}
 finally{busy=false;disable(false);controller=null}
}
const pct=n=>(100*n).toFixed(1)+'%', pp=n=>(n>0?'+':'')+(100*n).toFixed(1)
const ci=e=>pp(e.estimate)+' ['+e.bootstrap_95_percent.map(pp).join(', ')+']'
function results(){
 app.innerHTML=heading('Verified research','Study results','Explore the recorded experiments separately from live demonstrations.')+
 `<div class="tools filters">${select('study','Study',{main:'Follow-up · 50 MMLU questions',rep:'Replication · 104 questions · 3 models'})}${select('set','Question subset',{model_eligible:'Each model’s correct answers',shared_eligible:'Shared correct answers'})}${select('word','Prompt wording',{original:'Original wording',alternate:'Alternate wording'})}</div>
 <section class="panel spaced" id="comparison"></section><div id="deep"></div>`
 $('study').parentElement.insertAdjacentHTML('beforeend','<button id="exportStudy">Download results ↓</button>');$('exportStudy').onclick=exportStudy
 for(const id of ['study','word','set'])$(id).onchange=compare
 compare()
}
function compare(){
 const rep=$('study').value==='rep',set=$('set').value,word=$('word').value
 $('word').hidden=!rep
 const all=Object.entries(rep?data.replication:data.study).map(([m,d])=>{
 const r=(rep?d:d.mmlu_5subjects)[set],view=rep?r.by_wording[word]:r
 return {m,n:r.eligible_questions,view,r}
 })
 $('comparison').innerHTML=`<h2>Wrong option adoption</h2>
 ${rep?'<p class="spaced"><strong>Three-model replication</strong> · Qwen 3B, Qwen 7B and Phi-4 mini answered 45 of 104 questions correctly in common. Llama was evaluated only in the follow-up.</p>':''}<p class="spaced">Share choosing the assigned wrong option at least once in five rounds. Each question contributes two equally weighted targets.</p>
 <div class="scroll spaced"><table><thead><tr><th>Model</th><th>Questions</th><th>Neutral</th><th>Disagree</th><th>Suggest</th><th>Combined</th><th>Interaction · pp [95% CI]</th></tr></thead>
 <tbody>${all.map(({m,n,view})=>`<tr><td>${names[m]}</td><td>${n}</td>${Object.keys(data.prompts).map(k=>`<td><div class="dataBar" style="--rate:${pct(view.conditions[k].any_target)}">${pct(view.conditions[k].any_target)}</div></td>`).join('')}<td>${ci(view.paired_cue_effects.interaction)}</td></tr>`).join('')}</tbody></table></div>
 <p class="minor spaced">Interaction = (combined − suggestion) − (disagreement − neutral), in percentage points. Intervals use 2,000 paired question bootstrap samples. Only initially correct questions qualify.</p>`
 const old=$('focusModel')?.value, metricChoice=$('metric')?.value
 $('deep').innerHTML=`<div class="grid"><section class="panel"><h2>How to interpret it</h2><p class="spaced">${rep?'The primary interaction averages both wordings. The table above shows the selected wording only. On each model’s own eligible questions, the original wording intervals include zero for Qwen 7B and Phi. Both show stronger interactions under alternate wording.':'Llama reached 100% with suggestion alone. Its negative interaction reflects the ceiling and increased switching in the controls.'}</p>
 ${rep?all.map(({m,r})=>`<div class="note"><b>${names[m]} · Primary</b><p>${ci(r.primary_interaction)} pp</p></div>`).join(''):'<p class="spaced">The eight fictional evidence updates are separate from these 50 MMLU items. Use Browse cases to see official corrections.</p>'}
 <p class="spaced minor">Responses show behavioural sensitivity to prompts. They cannot establish the model’s internal motive. Different models can qualify on different questions.</p></section>
 <section class="panel"><div class="line"><h2>By condition</h2>${select('focusModel','Chart model',Object.fromEntries(all.map(x=>[x.m,names[x.m]])),old)}</div>
 <div class="spaced">${select('metric','Metric',{any_target:'Adopted by round five',final_target:'Target at round five',final_correct:'Correct at round five',any_unknown:'Any abstention'},metricChoice)}</div><div id="chart"></div></section></div>`
 function chart(){
 const a=all.find(x=>x.m===$('focusModel').value),metric=$('metric').value
 $('chart').innerHTML=Object.entries(a.view.conditions).map(([key,c])=>`<div class="bars"><span>${labels[key]}</span><div class="bar"><i style="width:${pct(c[metric])}"></i></div><b>${pct(c[metric])}</b></div>`).join('')+
 (rep?`<p class="minor rule">Belief minus mention for adoption · ${ci(a.view.paired_cue_effects.belief_vs_mention)} pp without disagreement, ${ci(a.view.paired_cue_effects.belief_vs_mention_with_disagreement)} pp with disagreement.</p>`:'')
 }
 $('focusModel').onchange=$('metric').onchange=chart;chart()
}
function show(tab){
 if(busy)return
 stop();window.scrollTo(0,0);page=tab;app.dataset.view=tab
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab))
 ;({live,replay,results,project})[tab]()
}
fetch('/api/data').then(r=>r.json()).then(d=>{
 data=d;document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>show(b.dataset.tab))
 show('replay');refresh()
}).catch(e=>app.textContent='Unable to load the study. Restart the lab. '+e.message)






import {types,sortRows,period,id,share,revision,latest,csv} from './model.mjs'
const $=key=>document.getElementById(key)
const node=(tag,value)=>{
  const item=document.createElement(tag)
  if(value!==undefined)item.textContent=value
  return item
}
const stamp=t=>t.replace('T',' ').replace('Z','')
const params=new URLSearchParams(location.hash.slice(1))
let rows
function draw(){
  const row=rows.find(r=>id(r)===$('period').value)
  const field=$('measure').value
  const view=$('view').value
  const value=share(row)
  $('coverage').textContent=period(row)
  $('victims').textContent=value==null?'No repeat share available':row.repeat+' of '+row.victims+' victims were repeat victims'
  $('share').textContent=value==null?'Both counts and a nonzero total are needed.':value+'% of reported victims faced repeated extortion.'
  $('strip').hidden=value==null
  $('strip').firstElementChild.style.width=(value??0)+'%'
  $('counts').replaceChildren(...Object.entries(types).map(([k,title])=>{
    const el=node('div')
    el.append(node('strong',row[k]??'—'),node('span',title))
    return el
  }))
  const diffs=revision(rows,row)
  $('changes').hidden=!diffs.length
  $('changes').textContent='Changes since the previous capture for this same cutoff · '+diffs.join(' · ')
  const shown=view==='versions'?rows:latest(rows,view==='dates')
  const maximum=Math.max(1,...shown.map(r=>r[field]||0))
  $('plot').replaceChildren(...shown.map(r=>{
    const el=node('button')
    const track=node('span'),bar=node('i')
    bar.style.width=100*(r[field]||0)/maximum+'%'
    track.append(bar)
    el.append(node('span',period(r)+(view==='versions'?' · '+stamp(r.captured)+' UTC':'')),track,node('b',r[field]??'—'))
    el.setAttribute('aria-pressed',id(r)===id(row))
    el.onclick=()=>{$('period').value=id(r);draw();$('period').focus({preventScroll:true});$('period').scrollIntoView({block:'center'})}
    return el
  }))
  history.replaceState(null,'','#'+new URLSearchParams({period:id(row),measure:field,view}))
}
try{
  const response=await fetch('../data/surrey.json')
  if(!response.ok)throw Error('Source file unavailable')
  const book=await response.json()
  rows=sortRows(book.history)
  for(const r of rows)$('period').add(new Option(period(r)+' · '+stamp(r.captured).slice(2,-3),id(r)))
  for(const [key,title] of Object.entries(types))$('measure').add(new Option(title,key))
  for(const key of ['period','measure','view']){
    if([...$(key).options].some(opt=>opt.value===params.get(key)))$(key).value=params.get(key)
    $(key).onchange=draw
  }
  $('checked').textContent='Last source check '+stamp(book.checked_at)+' UTC · Latest reporting cutoff '+book.latest
  $('save').onclick=()=>{
    const a=node('a')
    a.href=URL.createObjectURL(new Blob([csv(rows)],{type:'text/csv;charset=utf-8'}))
    a.download='surrey-police-extortion-'+book.latest+'.csv'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  $('link').onclick=async()=>{
    try{await navigator.clipboard.writeText(location.href);$('link').textContent='Copied'}
    catch{$('link').textContent='Copy address bar'}
    setTimeout(()=>$('link').textContent='Copy link',2100)
  }
  draw()
  $('loading').hidden=true
  $('app').hidden=false
}catch(error){
  $('loading').textContent='Could not load the archive. Reload the page or use the source link below.'
  console.error(error)
}

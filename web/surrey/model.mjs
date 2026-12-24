export const types={reports:'Reported extortions',victims:'Victims',repeat:'Repeat victims',shots:'Shots fired',arsons:'Arsons'}
export const period=r=>r.coverage==='annual'?r.year+' · full year':r.year+' · through '+new Date(r.end+'T12:00Z').toLocaleDateString('en-CA',{month:'short',day:'numeric',timeZone:'UTC'})
export const id=r=>r.end+'~'+r.captured
export const sortRows=rows=>rows.slice().sort((a,b)=>b.end.localeCompare(a.end)||b.captured.localeCompare(a.captured))
export const share=r=>r.victims && r.repeat!=null?Math.round(1000*r.repeat/r.victims)/10:null
export function latest(rows,all=false){
  const chosen=new Map()
  for(const row of sortRows(rows)){
    const key=all?row.end:row.year
    if(!chosen.has(key))chosen.set(key,row)
  }
  return [...chosen.values()]
}
export function revision(rows,record){
  const previous=sortRows(rows).find(r=>r.end===record.end&&r.captured<record.captured)
  if(!previous)return []
  return Object.keys(types).filter(k=>previous[k]!==record[k]).map(k=>types[k]+' from '+(previous[k]??'unreported')+' to '+(record[k]??'unreported'))
}
export function csv(rows){
  const keys=['end','coverage','year',...Object.keys(types),'captured','sha256']
  return [keys.join(','),...sortRows(rows).map(r=>keys.map(k=>r[k]??'').join(','))].join('\r\n')
}

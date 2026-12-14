import { el, fmt, put, start, table } from './ui.mjs';
import { difference, periods, comparisonCSV, days, movements, districtRows, overlappingReports, reportPage, editionChanges } from './model.mjs?v=5';

const agencies = {Combined:'Both agencies',HRP:'Halifax Regional Police',RCMP:'RCMP Halifax Regional Detachment'};
function label(name) {
  return ({'MVA fatalities':'Deaths in collisions','MVA injuries':'Injuries in collisions',
    'Motor vehicle accidents':'Motor vehicle collisions','Tickets issued':'Traffic tickets'})[name] || name;
}
const signed = n => n > 0 ? '+' + fmt(n) : fmt(n);
function change(pair) {
  const {number,percent} = difference(pair);
  return signed(number) + (percent === null ? ' (no baseline rate)' : ' (' + signed(Number(percent.toFixed(1))) + '%)');
}
function node(tag, text) {
  const item = document.createElement(tag);
  item.textContent = text;
  return item;
}

start(({reports,groups}) => {
  const query = new URLSearchParams(location.search);
  const reportSelect = el('period'), agencySelect = el('first'), measureSelect = el('second');
  for (const r of reports) reportSelect.add(new Option(periods(r.id)[1],r.id));
  for (const [key,label] of Object.entries(agencies)) agencySelect.add(new Option(label,key));
  for (const [group,names] of Object.entries(groups)) {
    const list = document.createElement('optgroup');
    list.label = group;
    list.append(...names.map(name => new Option(label(name),name)));
    measureSelect.append(list);
  }
  const category = el('group'), unit = el('unit'), basis = el('basis');
  for (const group of Object.keys(groups)) category.add(new Option(group,group));
  const overlaps = overlappingReports(reports);
  const repeat = el('repeat'), repeatAgency = el('repeatAgency'), repeatGroup = el('repeatGroup');
  for (const item of overlaps) repeat.add(new Option(item.period,item.original.id));
  for (const [key,name] of Object.entries(agencies)) repeatAgency.add(new Option(name,key));
  for (const group of Object.keys(groups)) repeatGroup.add(new Option(group,group));
  el('revisionPeriodLabel').hidden = overlaps.length < 2;
  el('revisionFilters').hidden = !overlaps.length;
  const fields = {repeat,repeatAgency,repeatGroup,report:reportSelect,agency:agencySelect,measure:measureSelect,group:category,unit,basis};
  let expanded = query.get('rows') === 'all';
  el('expand').onclick = () => {
    expanded = !expanded;
    render(true);
    if (!expanded) el('changes').scrollIntoView();
  };
  for (const [key,input] of Object.entries(fields)) {
    if ([...input.options].some(o => o.value === query.get(key))) input.value = query.get(key);
  }
  if (!query.has('repeatAgency')) repeatAgency.value = agencySelect.value;
  if (!query.has('repeat')) {
    const matched = overlaps.find(o => o.later.id === reportSelect.value || o.original.id === reportSelect.value);
    if (matched) repeat.value = matched.original.id;
  }
  el('csv').href = URL.createObjectURL(new Blob([comparisonCSV(reports)],{type:'text/csv;charset=utf-8'}));

  // Keep the buttons in place when changing reports so keyboard focus stays on the chosen pair.
  const buttons = reports.map(r => {
    const button = node('button','');
    button.type = 'button';
    button.addEventListener('click',() => { reportSelect.value = r.id; render(true); });
    el('chart').append(button);
    return button;
  });

  function drawRank(report,agency,dates,measure) {
    const rows = movements(report,agency,groups,category.value,unit.value);
    const scale = Math.max(1,...rows.map(r=>Math.abs(r.value)));
    put('rankContext',agencies[agency] + ' · ' + dates[0] + ' → ' + dates[1] +
      ' · ' + (unit.value === 'percent' ? 'Largest percentage moves first' : 'Largest changes in count first'));
    const rank = el('rank');
    rank.replaceChildren();
    for (const row of expanded ? rows : rows.slice(0,7)) {
      const button = node('button',''), line = node('span',''), bar = node('i','');
      button.type = 'button';
      button.setAttribute('aria-pressed',String(row.name===measure));
      line.className = 'balance';
      bar.className = row.value<0 ? 'down' : 'up';
      bar.style.width = (50*Math.abs(row.value)/scale)+'%';
      line.append(bar);
      const amount = row.value===null ? 'No base' : unit.value==='percent' ?
        signed(Number(row.value.toFixed(1)))+'%' : signed(row.value);
      const title = node('span',label(row.name));
      title.append(node('small',row.pair.map(fmt).join(' → ')));
      button.append(title,line,node('b',amount));
      button.title = row.pair.map(fmt).join(' → ') + ' · ' + change(row.pair);
      button.onclick = () => {
        measureSelect.value = row.name;
        render(true,'detail');
        el('detailTitle').focus({preventScroll:true});
        el('detail').scrollIntoView();
      };
      rank.append(button);
    }
    el('expand').hidden = rows.length<=7;
    el('expand').setAttribute('aria-expanded',String(expanded));
    put('expand',expanded ? 'Show the first seven' : 'Show all '+rows.length+' measures');
  }

  function drawDistricts(report,agency,dates) {
    const rates = report.rates;
    const per = basis.value==='rate';
    const rows = districtRows(report,agency,basis.value);
    const max = Math.max(1,...rows.map(r=>r.value));
    put('population',dates[1]+' · '+agencies[agency]+'. '+(!rates ?
      'This edition has no population table. Choose a later report above for rates.' : per ?
      'The board divides selected offences by its '+rates.reference+' population estimate and multiplies by 1,000. These six-month rates include offences involving visitors and repeat incidents. They cannot give an individual’s chance of being a victim.' :
      'These totals come from the detailed breakdown below. Switch to rates to account for differences in population.'));
    const bars = el('placeBars');
    bars.replaceChildren();
    for (const row of rows) {
      const line = node('div',''), label = node('span',row.name), track = node('span',''), bar = node('i','');
      label.append(node('small',per ? fmt(row.rates.count)+' offences / '+fmt(row.rates.population)+' residents' : row.agency));
      track.className='track';
      bar.style.width=100*row.value/max+'%';
      track.append(bar);
      line.append(label,track,node('b',per ? row.rates.rate : fmt(row.value)));
      bars.append(line);
    }
    const discrepancies = rows.filter(r=>r.rates && r.rates.count!==r.values[3]);
    el('conflict').hidden=!discrepancies.length;
    put('conflict','The board’s two tables disagree. Rate table versus detailed total — ' +
      discrepancies.map(r=>r.name+' ('+fmt(r.rates.count)+' vs '+fmt(r.values[3])+')').join(', ')+'. Each view keeps its own published figures.');
    el('rateSource').hidden=!rates;
    if (rates) el('rateSource').href=report.source+'#page='+report.pages.rates;
    put('districtPeriod',dates[1] + ' · ' + agencies[agency] + ' · Highest totals first');
    table('districts',['Division','Person','Property','Other Criminal Code','Total'],
      districtRows(report,agency,'count').map(r=>[r.name+' · '+r.agency,...r.values.map(fmt)]));
  }

  function drawRevisions() {
    const item = overlaps.find(o => o.original.id === repeat.value);
    const agency = repeatAgency.value;
    const {compared, rows} = item ? editionChanges(item, agency, groups, repeatGroup.value) : {compared:0, rows:[]};
    el('differences').hidden = el('revisionHelp').hidden = !rows.length;
    put('revisionCount', !item ? 'No period appears in two reports yet.' :
      item.period + ' · ' + agencies[agency] + ' · ' + (compared ?
        rows.length + ' of ' + compared + ' counts differ' : 'No matching counts available'));
    if (!rows.length) return;
    // Keep the measure selected above in view when arriving from its detail panel.
    const selected = rows.findIndex(row => row.name === measureSelect.value);
    if (selected > 0) rows.unshift(...rows.splice(selected,1));
    const editions = [item.original, item.later];
    const titles = editions.map(r => r.id.slice(0,4) + ' report');
    table('differences',['Measure',...titles,'Difference'],
      rows.map(r => [label(r.name),fmt(r.before),fmt(r.after),signed(r.delta)]));
    const body = el('differences').tBodies[0];
    rows.forEach((row,i) => editions.forEach((edition,j) => {
      const page = reportPage(edition,agency,row.group);
      const link = node('a',fmt(j ? row.after : row.before));
      link.append(node('small',' · p. '+page));
      link.href = edition.source + '#page=' + page;
      body.rows[i].cells[j+1].replaceChildren(link);
    }));
  }

  function render(updateURL,anchor) {
    const report = reports.find(r => r.id === reportSelect.value);
    const agency = agencySelect.value, measure = measureSelect.value;
    const group = Object.keys(groups).find(g => groups[g].includes(measure));
    const pair = report.values[agency][measure], dates = periods(report.id);
    const section = ({Service:'service',Traffic:'traffic'})[group] || 'crime';
    basis.options[1].disabled = !report.rates;
    if (!report.rates) basis.value='count';
    const url = new URL(location.href);
    for (const [key,input] of Object.entries(fields)) url.searchParams.set(key,input.value);
    if (expanded) url.searchParams.set('rows','all');
    else url.searchParams.delete('rows');
    if (anchor) url.hash=anchor;
    if (updateURL) history.replaceState(null,'',url);
    for (const [id,hash] of [['shareRank','changes'],['shareMeasure','detail'],['shareDistrict','places'],['shareRevisions','revisions']]) {
      url.hash=hash; el(id).href=url.href;
    }
    drawRevisions();
    drawRank(report,agency,dates,measure);
    el('source').href = report.source + '#page=' + reportPage(report,agency,group);
    el('districtSource').href = report.source + '#page=' + report.pages.districts;
    dates.forEach((date,i) => { put('label'+(i+1),date); put('value'+(i+1),fmt(pair[i])); });
    put('detailTitle',label(measure)+' · '+dates[1]);
    put('finding',label(measure) + ' · ' + agencies[agency] + ' · ' + change(pair));
    const lengths = days(report.id);
    const daily = n => n.toLocaleString('en-CA',{maximumFractionDigits:2});
    put('dailyNote','Daily average · '+daily(pair[0]/lengths[0])+' → '+daily(pair[1]/lengths[1])+
      '. Each total is spread over '+(lengths[0]===lengths[1] ? lengths[0]+' days' : lengths.join(' and ')+' days respectively')+
      '. The reports do not show the busiest day or hour.');
    const totals = report.values.Combined[measure], hrp = report.values.HRP[measure], rcmp = report.values.RCMP[measure];
    table('agencies',['Agency',...dates,'Change'],['HRP','RCMP','Combined'].map(key=>{
      const values=report.values[key][measure];
      return [key==='Combined'?'Both agencies':key,...values.map(fmt),change(values)];
    }));
    const net = difference(totals).number, local = difference(hrp).number, detachment = difference(rcmp).number;
    let split = '';
    if (totals.some((n,i)=>n!==hrp[i]+rcmp[i])) split='The agency rows do not add to the published combined count. The table preserves all three rows.';
    else if (local*detachment<0) split='The agencies moved in opposite directions. The combined change of '+signed(net)+' hides part of that difference.';
    else if (net) {
      const larger = Math.abs(local)>=Math.abs(detachment);
      split=(larger?'HRP':'The RCMP')+' accounted for '+(100*(larger?local:detachment)/net).toFixed(1)+'% of the combined '+(net>0?'increase':'decrease')+'.';
    }
    put('split',split);
    const original = reports.find(r => periods(r.id)[1] === dates[0]);
    const old = original?.values[agency][measure][1];
    const revised = original && old !== pair[0];
    el('revision').hidden = !revised;
    put('revision', revised ? 'Halifax originally reported ' + fmt(old) + ' for ' + dates[0] +
      '. This comparison uses ' + fmt(pair[0]) + ', the figure in the later report.' : '');
    if (revised) {
      const link = node('a','Compare both reports');
      const target = new URL(el('shareRevisions').href);
      target.searchParams.set('repeat',original.id);
      target.searchParams.set('repeatAgency',agency);
      target.searchParams.set('repeatGroup',group);
      link.href = target.href;
      link.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        repeat.value = original.id;
        repeatAgency.value = agency;
        repeatGroup.value = group;
        render(true,'revisions');
        el('revisionTitle').focus({preventScroll:true});
        el('revisions').scrollIntoView();
      };
      el('revision').append(' ',link);
    }
    put('chartTitle',label(measure) + ' by report');
    const max = Math.max(1,...reports.flatMap(r => r.values[agency][measure]));
    reports.forEach((r,index) => {
      const values = r.values[agency][measure], button = buttons[index];
      button.setAttribute('aria-pressed',String(r === report));
      button.replaceChildren(node('strong',periods(r.id)[1] + ' report · ' + change(values)));
      periods(r.id).forEach((date,i) => {
        const row = node('span',''), track = node('span',''), bar = node('i','');
        row.className = 'bar-row';
        track.className = 'track';
        bar.style.width = 100 * values[i] / max + '%';
        track.append(bar);
        row.append(node('span',date),track,node('b',fmt(values[i])));
        button.append(row);
      });
    });
    put('groupTitle',group + ' · ' + dates[1] + ' · ' + agencies[agency]);
    put('context',section === 'crime' ? 'These selected categories can overlap. Avoid adding them together.' :
      section === 'traffic' ? 'The board reports collisions, injuries, fatalities, tickets and impaired driving separately.' :
      'Choose a different measure above to compare recorded crime or traffic.');
    table('history',['Measure',...dates,'Change'],groups[group].map(name => {
      const values = report.values[agency][name];
      return [label(name),...values.map(fmt),change(values)];
    }));
    const mismatches = groups[group].filter(name => dates.some((_,i) =>
      report.values.Combined[name][i] !== report.values.HRP[name][i] + report.values.RCMP[name][i]));
    put('mismatch',mismatches.length ? 'The printed combined count differs from the agency sum in at least one column for ' + mismatches.join(', ') + '.' : '');
    drawDistricts(report,agency,dates);
  }
  el('explore').addEventListener('change', event => {
    if (event.target===agencySelect) repeatAgency.value = agencySelect.value;
    if (event.target===measureSelect && category.value!=='all' && !groups[category.value].includes(measureSelect.value)) category.value='all';
    if (event.target===category) {
      expanded=false;
      if (groups[category.value] && !groups[category.value].includes(measureSelect.value))
        measureSelect.value=groups[category.value][0];
    }
    render(true);
  });
  render(false);
  // The controls start hidden until the local JSON arrives. Honour shared anchors then.
  if (location.hash) requestAnimationFrame(()=>document.getElementById(location.hash.slice(1))?.scrollIntoView());
});

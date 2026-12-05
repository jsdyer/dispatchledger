import { el, fmt, put, start, table } from './ui.mjs';
import { difference, periods, comparisonCSV } from './model.mjs';

const agencies = {Combined:'Both agencies',HRP:'Halifax Regional Police',RCMP:'RCMP Halifax Regional Detachment'};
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
    list.append(...names.map(name => new Option(name,name)));
    measureSelect.append(list);
  }
  const fields = {report:reportSelect,agency:agencySelect,measure:measureSelect};
  for (const [key,input] of Object.entries(fields)) {
    if ([...input.options].some(o => o.value === query.get(key))) input.value = query.get(key);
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

  function render(updateURL) {
    if (updateURL) {
      const url = new URL(location.href);
      for (const [key,input] of Object.entries(fields)) url.searchParams.set(key,input.value);
      history.replaceState(null,'',url);
    }
    const report = reports.find(r => r.id === reportSelect.value);
    const agency = agencySelect.value, measure = measureSelect.value;
    const group = Object.keys(groups).find(g => groups[g].includes(measure));
    const pair = report.values[agency][measure], dates = periods(report.id);
    const section = ({Service:'service',Traffic:'traffic'})[group] || 'crime';
    el('source').href = report.source + '#page=' + report.pages[section];
    el('districtSource').href = report.source + '#page=' + report.pages.districts;
    dates.forEach((date,i) => { put('label'+(i+1),date); put('value'+(i+1),fmt(pair[i])); });
    put('finding',measure + ' · ' + agencies[agency] + ' · ' + change(pair));
    const original = reports.find(r => periods(r.id)[1] === dates[0]);
    const old = original?.values[agency][measure][1];
    const revised = original && old !== pair[0];
    el('revision').hidden = !revised;
    put('revision', revised ? 'Halifax originally reported ' + fmt(old) + ' for ' + dates[0] +
      '. This comparison uses ' + fmt(pair[0]) + ', the figure in the later report.' : '');
    put('chartTitle',measure + ' by report');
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
    put('groupTitle',group + ' · ' + dates[1]);
    put('context',section === 'crime' ? 'These selected categories can overlap. Avoid adding them together.' :
      section === 'traffic' ? 'The board reports collisions, injuries, fatalities, tickets and impaired driving separately.' :
      'Choose a different measure above to compare recorded crime or traffic.');
    table('history',['Measure',...dates,'Change'],groups[group].map(name => {
      const values = report.values[agency][name];
      return [name,...values.map(fmt),change(values)];
    }));
    const mismatches = groups[group].filter(name => dates.some((_,i) =>
      report.values.Combined[name][i] !== report.values.HRP[name][i] + report.values.RCMP[name][i]));
    put('mismatch',mismatches.length ? 'The printed combined count differs from the agency sum in at least one column for ' + mismatches.join(', ') + '.' : '');
    put('districtPeriod',dates[1] + ' · ' + agencies[agency] + ' · Highest totals first');
    const rows = Object.entries(report.districts).filter(([a]) => agency === 'Combined' || a === agency)
      .flatMap(([a,places]) => Object.entries(places).map(([name,n]) => [name + ' · ' + a,...n]))
      .sort((a,b) => b[4]-a[4]).map(([name,...n]) => [name,...n.map(fmt)]);
    table('districts',['Division','Person','Property','Other Criminal Code','Total'],rows);
  }
  el('explore').addEventListener('change',() => render(true));
  render(false);
});

export function difference([earlier, later]) {
  return {number: later - earlier, percent: earlier === 0 ? null : (later - earlier) / earlier * 100};
}

export function periods(id) {
  const year = Number(id.slice(0,4));
  const months = id.endsWith('1') ? 'Jan–Jun' : 'Jul–Dec';
  return [year-1, year].map(y => months + ' ' + y);
}

export function comparisonCSV(reports) {
  const rows = [['Report','Agency','Measure','Earlier period','Earlier count','Later period','Later count','Source']];
  for (const report of reports) {
    const [before, after] = periods(report.id);
    for (const [agency, values] of Object.entries(report.values)) {
      for (const [name,[a,b]] of Object.entries(values)) {
        rows.push([report.id,agency,name,before,a,after,b,report.source]);
      }
    }
  }
  return rows.map(row => row.map(v => '"' + String(v).replaceAll('"','""') + '"').join(',')).join('\r\n') + '\r\n';
}

export function days(id) {
  const year = Number(id.slice(0,4));
  return [year-1,year].map(y => id.endsWith('2') ? 184 :
    (Date.UTC(y,6,1)-Date.UTC(y,0,1))/86400000);
}

export function movements(report, agency, groups, category, unit) {
  const names = groups[category] || Object.values(groups).flat();
  const field = unit === 'percent' ? 'percent' : 'number';
  return names.map(name => {
    const pair = report.values[agency][name];
    const changes = difference(pair);
    return {name,pair,...changes,value:changes[field]};
  }).sort((a,b) => (b.value === null ? -1 : Math.abs(b.value)) -
                    (a.value === null ? -1 : Math.abs(a.value)) || a.name.localeCompare(b.name));
}

export function districtRows(report, agency, unit) {
  const rows = [];
  for (const [a,places] of Object.entries(report.districts)) {
    if (agency !== 'Combined' && agency !== a) continue;
    for (const [name,values] of Object.entries(places)) {
      const rates = report.rates?.rows[a][name];
      const value = unit === 'rate' && rates ? Number(rates.rate) : values[3];
      rows.push({name,agency:a,values,rates,value});
    }
  }
  return rows.sort((a,b)=>b.value-a.value);
}

// The earlier column of a later report reprints the matching half a year apart.
export function overlappingReports(reports) {
  const originals = new Map(reports.map(r => [periods(r.id)[1], r]));
  return reports.flatMap(later => {
    const [period] = periods(later.id);
    const original = originals.get(period);
    return original ? [{period, original, later}] : [];
  });
}

export function reportPage(report, agency, group) {
  const section = ({Service:'service', Traffic:'traffic'})[group] || 'crime';
  return report.detail_pages?.[agency]?.[group] || report.pages[section];
}

export function editionChanges({original, later}, agency, groups, category) {
  const rows = [];
  let compared = 0;
  for (const [group, names] of Object.entries(groups)) {
    if (category !== 'all' && category !== group) continue;
    for (const name of names) {
      const before = original.values[agency]?.[name]?.[1];
      const after = later.values[agency]?.[name]?.[0];
      if (!Number.isInteger(before) || !Number.isInteger(after)) continue;
      compared++;
      if (before !== after) rows.push({name, group, before, after, delta: after - before});
    }
  }
  rows.sort((a,b) => Math.abs(b.delta) - Math.abs(a.delta) || a.name.localeCompare(b.name));
  return {compared, rows};
}

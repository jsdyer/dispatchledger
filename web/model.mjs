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

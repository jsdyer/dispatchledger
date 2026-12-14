import test from 'node:test';
import assert from 'node:assert/strict';
import { difference } from '../web/model.mjs';
test('published differences preserve negative signs and undefined percentage rates',()=>{
  assert.deepEqual(difference([0,2]),{number:2,percent:null});
  assert.equal(difference([3936,3664]).number,-272);
});
import { periods, comparisonCSV } from '../web/model.mjs';
test('second half compares like months and CSV preserves commas in labels',()=>{
  assert.deepEqual(periods('2025-H2'),['Jul–Dec 2024','Jul–Dec 2025']);
  const csv = comparisonCSV([{id:'2025-H2',source:'https://www.halifax.ca/',values:{HRP:{'Theft > $5,000':[2,4]}}}]);
  assert.ok(csv.includes('"Theft > $5,000","Jul–Dec 2024","2","Jul–Dec 2025","4"'));
});
import {days, movements, districtRows} from '../web/model.mjs';
test('daily averages count leap days in each half independently',()=>{
 assert.deepEqual(days('2025-H1'),[182,181]);
 assert.deepEqual(days('2024-H1'),[181,182]);
 assert.deepEqual(days('2026-H2'),[184,184]);
});
test('rank changes by magnitude and keep undefined percentages last',()=>{
 const r={values:{Combined:{A:[100,80],B:[1,2],C:[0,8]}}}, g={x:['A','B'],y:['C']};
 assert.deepEqual(movements(r,'Combined',g,'all','percent').map(x=>x.name),['B','A','C']);
 assert.deepEqual(movements(r,'Combined',g,'x','number').map(x=>x.value),[-20,1]);
 assert.equal(movements(r,'Combined',g,'all','percent')[2].value,null);
});
test('district ranking keeps the printed rate independent of detailed counts',()=>{
 const r={districts:{HRP:{A:[1,2,3,6],B:[2,3,4,9]}},rates:{rows:{HRP:{A:{rate:'22.0'},B:{rate:'3.5'}}}}};
 assert.equal(districtRows(r,'Combined','count')[0].name,'B');
 assert.equal(districtRows(r,'HRP','rate')[0].name,'A');
});

import {overlappingReports, editionChanges, reportPage} from '../web/model.mjs';
test('same-period differences skip missing or unchanged counts and keep zero',()=>{
  const first = {id:'2025-H1',values:{HRP:{A:[50,8], B:[0,0], C:[3,2], D:[9,null]}}};
  const second = {id:'2026-H1',values:{HRP:{A:[3,200], B:[1,40], C:[2,4], D:[0,2]}}};
  const items = overlappingReports([second, {id:'2025-H2'}, first]);
  assert.equal(items.length,1);
  assert.equal(items[0].period,'Jan–Jun 2025');
  const groups = {Service:['A','B','C','D','E']};
  const {rows, compared} = editionChanges(items[0], 'HRP', groups, 'all');
  assert.equal(compared,3);
  assert.deepEqual(rows.map(r => r.delta),[-5,1]);
  assert.equal(editionChanges(items[0], 'RCMP', groups, 'all').compared,0);
  assert.equal(editionChanges(items[0], 'HRP', groups, 'Traffic').compared,0);
  assert.equal(reportPage({detail_pages:{HRP:{Traffic:19}},pages:{traffic:18}},'HRP','Traffic'),19);
});

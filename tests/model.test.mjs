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

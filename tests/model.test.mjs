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

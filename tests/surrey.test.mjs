import test from 'node:test'
import assert from 'node:assert/strict'
import {latest,share,revision,csv} from '../web/surrey/model.mjs'
const first={year:2026,end:'2026-12-13',coverage:'ytd',captured:'1',victims:88,repeat:43,reports:163}
const changed={...first,captured:'2',reports:160}
const annual={...first,end:'2026-12-31',coverage:'annual',captured:'3'}
const rows=[first,changed,annual]
test('latest year, every date and same-date corrections',()=>{
  assert.deepEqual(latest(rows),[annual])
  assert.deepEqual(latest(rows,true),[annual,changed])
  assert.deepEqual(revision(rows,changed),['Reported extortions from 163 to 160'])
  assert.equal(csv(rows).split('\n').length,4)
})
test('repeat victims are a subset of victims',()=>{
  assert.equal(share(first),48.9)
  assert.equal(share({...first,victims:0}),null)
  assert.equal(share({...first,repeat:null}),null)
  assert.equal(share({...first,repeat:0}),0)
})

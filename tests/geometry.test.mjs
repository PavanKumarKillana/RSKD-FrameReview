import test from 'node:test';
import assert from 'node:assert/strict';
import {rectFromPoints, moveRect, resizeRect} from '../frontend/geometry.js';
test('drawing works in either direction',()=>{
  assert.deepEqual(rectFromPoints({x:.8,y:.9},{x:.2,y:.3}),{x:.2,y:.3,w:.6000000000000001,h:.6000000000000001});
});
test('movement stays inside the image',()=>{
  assert.deepEqual(moveRect({x:.2,y:.3,w:.25,h:.5},2,-2),{x:.75,y:0,w:.25,h:.5});
});
test('resize respects frame boundaries and minimum size',()=>{
  const r=resizeRect({x:.25,y:.25,w:.3,h:.3},5,-5);
  assert.equal(r.w,.75); assert.equal(r.h,.005);
});
test('normalized geometry is independent of viewport size',()=>{
  const a=rectFromPoints({x:100/500,y:50/250},{x:300/500,y:150/250});
  const b=rectFromPoints({x:200/1000,y:100/500},{x:600/1000,y:300/500});
  assert.deepEqual(a,b);
});


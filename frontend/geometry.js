export const clamp = (n, lo=0, hi=1) => Math.max(lo, Math.min(hi, n));
export function rectFromPoints(a,b) {
  return {x:Math.min(a.x,b.x), y:Math.min(a.y,b.y), w:Math.abs(a.x-b.x), h:Math.abs(a.y-b.y)};
}
export function moveRect(b, dx, dy) {
  return {...b, x:clamp(b.x+dx,0,1-b.w), y:clamp(b.y+dy,0,1-b.h)};
}
export function resizeRect(b, dx, dy) {
  return {...b, w:clamp(b.w+dx,Math.min(.005,1-b.x),1-b.x), h:clamp(b.h+dy,Math.min(.005,1-b.y),1-b.y)};
}


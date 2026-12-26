import {test, expect} from '@playwright/test';

async function frameReady(page, n) {
  await expect(page.locator('.picture img')).toHaveAttribute('src', new RegExp('/frames/'+n+'$'));
  await expect.poll(()=>page.locator('.picture img').evaluate(img=>img.complete && img.naturalWidth>0)).toBe(true);
  await expect(page.locator('.overlay')).toHaveAttribute('data-ready','true');
  await expect(page.locator('.online')).toContainText('All changes saved');
}

test('step, jump, annotate, resize, reload and delete on VFR', async ({page})=>{
  await page.goto('/');
  if(process.env.CAPTURE_SCREENSHOT) {
    await frameReady(page,0);
    await page.screenshot({path:process.env.CAPTURE_SCREENSHOT,fullPage:true});
  }
  await page.getByRole('button',{name:/Motion study · Variable fps/}).click();
  await frameReady(page,0);
  await page.getByTitle('Next frame (Right)').click();
  await frameReady(page,1);
  await page.getByLabel('Frame number').fill('37');
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await frameReady(page,37);
  await page.getByLabel('Object label').fill('Regression vehicle');
  const stage=await page.locator('.overlay').boundingBox();
  const save=page.waitForResponse(r=>r.request().method()==='POST' && r.url().includes('/boxes'));
  await page.mouse.move(stage.x+stage.width*.2,stage.y+stage.height*.3);
  await page.mouse.down();
  await page.mouse.move(stage.x+stage.width*.45,stage.y+stage.height*.55,{steps:8});
  await page.mouse.up();
  expect((await save).status()).toBe(201);
  await expect(page.locator('.boxtag', {hasText: 'Regression vehicle'})).toBeVisible();
  await page.getByRole('button',{name:/Regression vehicle/}).click();
  const handle=await page.locator('[data-handle="resize"]').boundingBox();
  const update=page.waitForResponse(r=>r.request().method()==='PATCH');
  await page.mouse.move(handle.x+handle.width/2,handle.y+handle.height/2);
  await page.mouse.down();
  await page.mouse.move(handle.x+handle.width/2+20,handle.y+handle.height/2+15,{steps:5});
  await page.mouse.up();
  expect((await update).status()).toBe(200);
  await expect(page.locator('.boxtag', {hasText: 'Regression vehicle'})).toBeVisible();
  await expect(page.locator('.overlay')).toHaveAttribute('data-ready','true');
  const box=await page.locator('.selectedbox rect').first().boundingBox();
  const moved=page.waitForResponse(r=>r.request().method()==='PATCH');
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
  await page.mouse.down();
  await page.mouse.move(box.x+box.width/2+12,box.y+box.height/2+8,{steps:5});
  await page.mouse.up();
  expect((await moved).status()).toBe(200);
  await expect(page.locator('.boxtag', {hasText: 'Regression vehicle'})).toBeVisible();
  await expect(page.locator('.online')).toContainText('All changes saved');
  const undone=page.waitForResponse(r=>r.request().method()==='PATCH');
  await page.getByRole('button',{name:'Undo',exact:true}).click();
  expect((await undone).status()).toBe(200);
  await expect(page.locator('.boxtag', {hasText: 'Regression vehicle'})).toBeVisible();
  await page.reload();
  await page.getByRole('button',{name:/Motion study · Variable fps/}).click();
  await page.getByLabel('Frame number').fill('37');
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await frameReady(page,37);
  await expect(page.locator('.boxtag', {hasText: 'Regression vehicle'})).toBeVisible();
  await page.getByRole('button',{name:/Regression vehicle/}).click();
  await page.getByLabel('Object label').fill('Updated vehicle');
  const relabel=page.waitForResponse(r=>r.request().method()==='PATCH');
  await page.getByRole('button',{name:'Apply label to selected box'}).click();
  expect((await relabel).status()).toBe(200);
  await page.reload();
  await page.getByRole('button',{name:/Motion study · Variable fps/}).click();
  await page.getByLabel('Frame number').fill('37');
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await frameReady(page,37);
  await expect(page.locator('.boxtag', {hasText: 'Updated vehicle'})).toBeVisible();
  const coco=await page.request.get('/api/videos/00000000-0000-0000-0000-000000000002/export');
  expect(coco.status()).toBe(200);
  const cocoJson=await coco.json();
  expect(cocoJson.categories.some(c=>c.name==='Updated vehicle')).toBe(true);
  await page.getByRole('button',{name:/Updated vehicle/}).click();
  const deleted=page.waitForResponse(r=>r.request().method()==='DELETE');
  await page.getByRole('button',{name:'Delete',exact:true}).click();
  expect((await deleted).status()).toBe(200);
  await expect(page.getByRole('button',{name:/Updated vehicle/})).toHaveCount(0);
  const undoDelete=page.waitForResponse(r=>r.request().method()==='POST');
  await page.getByRole('button',{name:'Undo',exact:true}).click();
  expect((await undoDelete).status()).toBe(201);
  await expect(page.locator('.boxtag', {hasText: 'Updated vehicle'})).toBeVisible();
  await page.getByRole('button',{name:/Updated vehicle/}).click();
  const finalDelete=page.waitForResponse(r=>r.request().method()==='DELETE');
  await page.getByRole('button',{name:'Delete',exact:true}).click();
  expect((await finalDelete).status()).toBe(200);
  await expect(page.getByRole('button',{name:/Updated vehicle/})).toHaveCount(0);
});

test('top-edge box label stays visible inside frame after reload', async ({page})=>{
  await page.goto('/');
  await page.getByRole('button',{name:/Traffic demo/}).click();
  await page.getByLabel('Frame number').fill('12');
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await frameReady(page,12);
  await page.getByLabel('Object label').fill('TopEdge');
  const stage=await page.locator('.overlay').boundingBox();
  const save=page.waitForResponse(r=>r.request().method()==='POST' && r.url().includes('/boxes'));
  await page.mouse.move(stage.x+stage.width*.2,stage.y+2);
  await page.mouse.down();
  await page.mouse.move(stage.x+stage.width*.4,stage.y+stage.height*.2,{steps:5});
  await page.mouse.up();
  expect((await save).status()).toBe(201);
  await page.reload();
  await page.getByRole('button',{name:/Traffic demo/}).click();
  await page.getByLabel('Frame number').fill('12');
  await page.getByRole('button',{name:'Go',exact:true}).click();
  await frameReady(page,12);
  const tag=page.locator('.boxtag',{hasText:'TopEdge'});
  await expect(tag).toBeVisible();
  const picBox=await page.locator('.picture').boundingBox();
  const tagBox=await tag.boundingBox();
  expect(tagBox.y).toBeGreaterThanOrEqual(picBox.y);
  await page.getByRole('button',{name:/TopEdge/}).click();
  const del=page.waitForResponse(r=>r.request().method()==='DELETE');
  await page.getByRole('button',{name:'Delete',exact:true}).click();
  expect((await del).status()).toBe(200);
});

test('invalid upload reports an error',async ({page})=>{
  await page.goto('/');
  await page.locator('input[type=file]').setInputFiles({name:'bad.mp4',mimeType:'video/mp4',buffer:Buffer.from('invalid')});
  await expect(page.getByRole('status').filter({hasText:'Could not decode video'})).toBeVisible();
});


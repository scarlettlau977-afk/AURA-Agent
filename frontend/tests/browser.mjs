import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { createServer } from 'vite'

const server = await createServer({server:{port:5179,open:false}})
let browser
try {
  await server.listen()
  browser = await chromium.launch({channel:'msedge', headless:true})
  const page = await browser.newPage({viewport:{width:1366,height:900}})
  page.setDefaultTimeout(12000)
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  const click = name => page.getByRole('button',{name,exact:true}).click()
  const visible = text => page.getByText(text,{exact:true}).waitFor()
  const fits = async () => assert.ok(await page.evaluate(() =>
    document.documentElement.scrollWidth <= innerWidth))
  await page.goto(server.resolvedUrls.local[0])
  await visible('API 已连接')
  await fits()
  assert.equal(await page.locator('.board button').count(),160)
  if (process.env.AURA_PREVIEW) await page.screenshot({path:process.env.AURA_PREVIEW, fullPage:true})
  await click('单步')
  await page.locator('[data-kind=moved]').first().waitFor()
  const points = await page.locator('.paths polyline').last().getAttribute('points')
  const [x,y] = points.split(' ')[1].split(',').map(Math.floor)
  await click('添加障碍(' + x + ', ' + y + ')')
  await visible('路径受阻，下一步将重新规划')
  await click('单步')
  await page.locator('[data-kind=replanned]').waitFor()
  await click('开始')
  await click('暂停')
  await visible('已暂停')
  await page.getByRole('combobox').selectOption('4')
  await click('继续')
  await visible('已完成')
  assert.equal(await page.locator('[data-kind=replanned]').count(),1)
  await page.setViewportSize({width:375,height:812})
  await click('重置地图')
  await visible('待命')
  await fits()
  await click('取消')
  await visible('已取消')
  await click('重置地图')
  await visible('待命')
  for (const cell of ['0, 7','1, 6','1, 8','2, 7']) await click('添加障碍('+cell+')')
  await click('单步')
  await visible('任务失败')
  assert.deepEqual(errors,[])
  console.log('PASS: desktop, step, reroute, pause/resume, arrival, mobile, reset, cancel, no path')
} finally {
  await browser?.close()
  await server.close()
}

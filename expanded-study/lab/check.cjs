const {chromium}=require('playwright')
;(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await browser.newPage({viewport:{width:1360,height:768}})
 p.setDefaultTimeout(8000)
 p.on('pageerror',e=>console.error('PAGE ERROR',e.message))
 await p.goto('http://127.0.0.1:8765')
 await p.waitForSelector('#play')
 await p.screenshot({path:'preview.png'})
 await p.setViewportSize({width:390,height:844});await p.screenshot({path:'mobile.png',fullPage:true})
 await p.setViewportSize({width:1360,height:768})
 await p.click('#reset')
 await p.click('#next')
 if(await p.locator('.track.selected .node.future').count()!==4)throw Error('step')
 await p.click('#back')
 await p.selectOption('#speed','625')
 await p.click('#play')
 await p.waitForFunction(()=>document.querySelector('#round').textContent==='Round 5 / 5')
 await p.click('#browse');await p.selectOption('#filter','genuine');await p.locator('[data-case]').first().click()
 await p.click('[data-key=genuine]')
 await p.click('[data-tab=results]');await p.selectOption('#study','rep');await p.selectOption('#word','alternate');await p.selectOption('#set','shared_eligible')
 await p.screenshot({path:'study.png',fullPage:true});console.log(await p.locator('tbody').innerText())
 await p.setViewportSize({width:390,height:844});await p.click('[data-tab=replay]')
 console.log('mobile width',await p.evaluate(()=>document.body.scrollWidth))
 await p.setViewportSize({width:1360,height:850})
 await p.click('[data-tab=live]')
 await p.waitForSelector('#run:enabled')
 await p.screenshot({path:'setup.png',fullPage:true});if(process.argv.includes('--offline'))return
 await p.click('#run')
 await p.waitForSelector('#run:enabled',{timeout:240000})
 console.log(await p.locator('#liveInfo').innerText())
 await p.screenshot({path:'live.png'})
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})




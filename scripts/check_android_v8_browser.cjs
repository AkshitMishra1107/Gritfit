/* Exercises the real local rules through the Android message bridge in a test browser. */
const { mkdir, writeFile } = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.GRITFIT_PLAYWRIGHT || 'playwright');

(async () => {
  const output = path.resolve('.tools/v8-ui');
  await mkdir(output, {recursive:true});
  const browser = await chromium.launch({executablePath:process.env.GRITFIT_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking']});
  const context = await browser.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,userAgent:'Mozilla/5.0 GritfitLocal BrowserQA'});
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror',error=>errors.push(error.message));
  await page.addInitScript(() => {
    window.GritfitAndroid = {
      postMessage(value) {
        fetch('/bridge',{method:'POST',headers:{'Content-Type':'application/json'},body:value})
          .then(response=>response.json()).then(reply=> {
            if (window.GritfitAndroid.onmessage) window.GritfitAndroid.onmessage({data:JSON.stringify(reply)});
          });
      }
    };
  });
  await page.goto(process.env.GRITFIT_PREVIEW_URL || 'http://127.0.0.1:18766/',{waitUntil:'networkidle'});
  await page.waitForSelector('#g8-profile, #g8-main');
  await page.screenshot({path:path.join(output,'first.png'),fullPage:true});
  await writeFile(path.join(output,'first.html'),await page.content());
  console.log(JSON.stringify({title:await page.title(),errors,body:(await page.locator('body').innerText()).slice(0,2200)}));
  await browser.close();
  if(errors.length) process.exitCode=1;
})().catch(error=>{console.error(error);process.exitCode=1});

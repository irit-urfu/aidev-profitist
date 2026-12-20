import lighthouse from 'lighthouse';
import {launch} from 'chrome-launcher';
import {spawn} from 'node:child_process';
import {writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const server=spawn(process.env.PYTHON||'.venv/bin/python',['-m','kuda_poehat.web','--port','0'],{env:{...process.env,PYTHONPATH:'src'}});
const base=await new Promise((resolve,reject)=>{server.stdout.on('data',data=>{const match=String(data).match(/http:\/\/127\.0\.0\.1:\d+/);if(match)resolve(match[0]);});server.on('exit',code=>reject(new Error(`server exited ${code}`)));});
let chrome;
try{
 chrome=await launch({chromePath:process.env.CHROME_PATH,chromeFlags:['--headless','--no-sandbox','--disable-dev-shm-usage']});
 const scores=[];
 for(let i=1;i<=3;i++){
  const result=await lighthouse(base,{port:chrome.port,onlyCategories:['performance'],logLevel:'error'});
  assert(result && !result.lhr.runtimeError,JSON.stringify(result?.lhr.runtimeError));
  const score=result.lhr.categories.performance.score*100;scores.push(score);
  await writeFile(`lab/lab10/lighthouse-${i}.json`,JSON.stringify(result.lhr,null,2));
  console.log(`run ${i}: mobile performance ${score}`);
 }
 const median=[...scores].sort((a,b)=>a-b)[1];
 await writeFile('lab/lab10/lighthouse-summary.json',JSON.stringify({scores,median,required:80},null,2));
 assert(median>=80,`median ${median} < 80`);console.log('PASS NFR-6, median',median);
}finally{await chrome?.kill();server.kill();}

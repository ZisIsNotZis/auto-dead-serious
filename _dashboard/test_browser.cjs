// Isolated Chromium acceptance for VIBE Studio. It serves synthetic data on a
// random loopback port and keeps all feedback and review writes outside VIBE.
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const crypto=require('node:crypto');
const {once}=require('node:events');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');

delete process.env.DISPLAY;
delete process.env.WAYLAND_DISPLAY;
assert.equal(path.basename(fs.realpathSync(process.env.CHROMIUM_PATH)), 'chrome-headless-shell');
const dir=__dirname, root=path.resolve(dir,'..');
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'vibe-studio-browser-'));
const fixture=path.join(temp,'fixture');
const screenshotDir=path.join(temp,'screenshots');
fs.mkdirSync(path.join(fixture,'_dashboard'),{recursive:true});
fs.mkdirSync(path.join(fixture,'_local'),{recursive:true});
fs.mkdirSync(screenshotDir,{recursive:true});
for(const f of ['index.html','studio.css','home.css','detail.css','research.css','feedback.css','studio.js','home.js','detail.js','research.js','feedback.js','review.js','matrix.js']) fs.copyFileSync(path.join(dir,f),path.join(fixture,'_dashboard',f));
const zip=Buffer.from('VIBE Studio synthetic acceptance attachment\n');
fs.writeFileSync(path.join(fixture,'synthetic.zip'),zip);
const digest=crypto.createHash('sha256').update(zip).digest('hex');
const projects=[];
for(let i=0;i<320;i++){
  const name=i===0?'synthetic-target':`synthetic-${String(i).padStart(3,'0')}`;
  const agents=Array.from({length:7},(_,n)=>({owner:`/root/fixture-${i}-${n}`,status:n===0?'running':'waiting',task:`synthetic agent ${n+1} for ${name}`,updated:'2026-12-30T03:00:00Z',canSend:i===0&&n===0}));
  projects.push({name,url:'',section:i%2?'交付中':'研究中',category:i%3?'research':'software',phase:i?'running':'done',lifecycle:i?'running':'done',stageLabel:i?'执行中':'已完成',goal:`Synthetic goal ${i}: make project outcomes clear.`,state:`Synthetic state ${i}`,result:`Synthetic result ${i}`,gap:`Synthetic gap ${i}`,links:[],aliases:[],lastActivity:`2026-12-${String(1+i%28).padStart(2,'0')}T01:00:00Z`,artifact:{title:`Synthetic result ${i}`,type:'demo',url:i===0?'/downloads/synthetic.zip':'',preview:'',caption:'Synthetic preview'},quality:{},attention:null,activity:{status:i===0?'running':'waiting',tree:agents,rounds:i===0?[{owner:'/root/fixture-0-0',status:'running',started:'2026-12-30T03:00:00Z'}]:[]},research:{nodes:[{id:'goal',type:'goal',title:'合成目标',detail:`Synthetic goal ${i}`},{id:'finding',type:'finding',title:'合成发现',detail:`Synthetic evidence ${i}`}],edges:[{from:'goal',to:'finding'}]},comments:[]});
}
Object.assign(projects[1],{stageLabel:'待执行',lifecycle:'queued',phase:'queued',participation:'是否使用合成验证？请选择范围。',activity:{status:'stopped',tree:[],rounds:[]}});
// The fixture reaches 320 projects and 2,240 project-scoped agent records.
fs.writeFileSync(path.join(fixture,'projects.json'),JSON.stringify(projects));
const map={};
for(const p of projects) map[p.name]={goal:p.goal,result:p.result,gap:p.gap};
fs.writeFileSync(path.join(fixture,'_local','map.json'),JSON.stringify(map));
fs.writeFileSync(path.join(fixture,'_local','reviews.json'),JSON.stringify({'synthetic-target':{version:'fixture-1',scope:'仅临时合成夹具',steps:['打开合成成果','检查项目详情','提交合成意见'],question:'这项合成成果是否清楚？',url:'/downloads/synthetic.zip',label:'合成附件'}}));

async function main(){
  const py=`import sys,json\nfrom pathlib import Path\nsys.path.insert(0,${JSON.stringify(path.join(root,'_dashboard'))})\nimport server,reviews,comments,delivery\ndelivery.send=lambda *a,**kw: "rejected"\ndelivery.wake=lambda *a,**kw: {"status":"rejected","reason":"fixture only"}\nroot=Path(${JSON.stringify(fixture)})\nrows=json.loads((root/'projects.json').read_text())\nserver.TRIAL_FILES['/downloads/synthetic.zip']=(Path('synthetic.zip'),${JSON.stringify(digest)})\ndef synthetic_payload(_root,**kwargs):\n comments.enrich(root,rows)\n reviews.enrich(root,rows)\n return {'projects':rows,'wave':{'projects':{}},'updated':'2026-12-30T03:00:00Z'}\nserver.build_payload=synthetic_payload\ns=server.DashboardHTTPServer(('127.0.0.1',0),root,home=root)\nprint(s.server_port,flush=True)\ns.serve_forever()`;
  const child=spawn('python3',['-B','-c',py],{stdio:['ignore','pipe','inherit'],env:{...process.env,CODEX_THREAD_ID:'',HOME:fixture}});
  let browser;
  try{
    const [data]=await Promise.race([once(child.stdout,'data'),once(child,'exit').then(()=>{throw Error('isolated fixture server exited')})]);
    const port=Number(String(data).trim());assert.ok(port>0&&port!==18765);
    const origin=`http://127.0.0.1:${port}`;
    browser=await chromium.launch({headless:true,env:{...process.env,TMPDIR:temp},executablePath:process.env.CHROMIUM_PATH});
    const errors=[];
    console.log('Headless',browser.version(),temp);
    if(process.env.STUDIO_READ_ONLY==='1'){
      const live='http://127.0.0.1:18765';
      const real=await browser.newPage({viewport:{width:390,height:844},serviceWorkers:'block'});
      real.on('pageerror',e=>errors.push(String(e)));
      const writes=[];
      await real.route('**/*',route=>{
        const request=route.request();
        if(request.method()!=='GET')writes.push(request.method());
        return request.method()==='GET'&&new URL(request.url()).origin===live?route.continue():route.abort();
      });
      await real.goto(live,{waitUntil:'domcontentloaded'});
      await real.locator('#sync-state').filter({hasText:'已同步'}).waitFor({state:'attached'});
      console.log('read-only',await real.locator('#project-count').textContent());
      assert.ok(await real.locator('body').evaluate(e=>e.scrollWidth<=innerWidth),'live overflow');
      const choice=real.locator('.studio-focus-card.decision button').first();
      if(await choice.count()){
        await choice.click();
        await real.locator('.studio-decision-box').waitFor();
        await real.reload({waitUntil:'domcontentloaded'});
        await real.locator('.studio-decision-box').waitFor();
        const overflow=await real.evaluate(()=>Array.from(document.querySelectorAll('#studio-content *')).filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>e.className));
        assert.ok(await real.locator('body').evaluate(e=>e.scrollWidth<=innerWidth),'live detail overflow '+JSON.stringify(overflow));
      }
      await real.close();
      assert.deepEqual(writes,[]);
    }
    async function page(options){const p=await browser.newPage({...options,serviceWorkers:'block'});p.setDefaultTimeout(9000);p.on('pageerror',e=>errors.push(String(e)));await p.context().route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());return p;}
    const desktop=await page({viewport:{width:1440,height:960},acceptDownloads:true});
    await desktop.goto(origin,{waitUntil:'domcontentloaded'});
    await desktop.locator('#sync-state').filter({hasText:'已同步'}).waitFor();
    await desktop.screenshot({path:path.join(screenshotDir,'desktop-home.png'),fullPage:true});
    assert.equal(await desktop.locator('#project-count').textContent(),'320/320');
    assert.equal(await desktop.locator('.project-row').count()<=45,true,'project collection should virtualize hundreds of rows');
    assert.equal(await desktop.locator('body').evaluate(e=>e.scrollWidth<=innerWidth),true,'desktop page overflow');
    await desktop.locator('#project-list').evaluate(e=>{e.scrollTop=24000;e.dispatchEvent(new Event('scroll'));});
    await desktop.waitForTimeout(120);
    assert.equal(await desktop.locator('.project-row').count()<=40,true,'scroll window should remain bounded');
    assert.equal(await desktop.locator('#project-count').textContent(),'320/320');

    // Search, filters, favorite, selection and the exact /project wrapper shape.
    await desktop.locator('#project-search').fill('synthetic-target');
    await desktop.getByRole('button',{name:'收藏 synthetic-target'}).click();
    assert.equal(await desktop.locator('.project-row').count(),1);
    await desktop.locator('#project-search').fill('');
    await desktop.locator('#fav-only').click();
    assert.match(await desktop.locator('#project-count').textContent(),/^1\/320$/);
    await desktop.locator('#fav-only').click();
    await desktop.locator('#project-search').fill('synthetic-target');
    await desktop.locator('.project-row').click();
    await desktop.locator('.studio-detail-hero').waitFor();
    assert.match(await desktop.locator('#studio-content').innerText(),/Synthetic goal 0/);
    assert.match(await desktop.locator('#studio-content').innerText(),/fixture-1/);
    await desktop.screenshot({path:path.join(screenshotDir,'desktop-detail.png'),fullPage:true});

    const downloaded=desktop.waitForEvent('download');
    await desktop.locator('.vibe-review-entry[href="/downloads/synthetic.zip"]').click();
    assert.deepEqual(fs.readFileSync(await (await downloaded).path()),zip);
    // Old review entry opens in the new shell and writes only to fixture files.
    desktop.once('dialog',d=>d.accept());
    const reviewResponse=desktop.waitForResponse(r=>r.url()===origin+'/review'&&r.request().method()==='POST');
    await desktop.getByRole('button',{name:'通过本次验收'}).click();
    assert.equal((await reviewResponse).status(),200);
    await desktop.reload({waitUntil:'domcontentloaded'});
    await desktop.locator('.vibe-review-recorded').waitFor();
    assert.match(fs.readFileSync(path.join(fixture,'_local','inbox.jsonl'),'utf8'),/review-decision/);
    const detailPayload=await (await desktop.request.get(origin+'/project?name=synthetic-target')).json();
    assert.equal(detailPayload.project.review.decision,'accept','review should persist through the project wrapper');
    await desktop.reload({waitUntil:'domcontentloaded'});
    await desktop.locator('.vibe-review-recorded').waitFor();

    // Artifact feedback opens with the selected project without a delivery target.
    await desktop.getByRole('button',{name:'反馈这项成果'}).click();
    const overlay=desktop.locator('.sf-overlay');await overlay.waitFor();
    assert.equal(await overlay.locator('.sf-project').inputValue(),'synthetic-target');
    const target=overlay.locator('.sf-target');
    await overlay.locator('.sf-history .sf-item').first().waitFor();
    assert.equal(await target.count(),0);
    const feedbackBox=overlay.locator('textarea').first();
    await feedbackBox.fill('合成浏览器反馈：详情与成果清楚。');
    const feedbackResponse=desktop.waitForResponse(r=>r.url()===origin+'/feedback'&&r.request().method()==='POST');
    await overlay.getByRole('button',{name:/保存到本机/}).click();
    assert.equal((await feedbackResponse).status(),201);
    const inbox=fs.readFileSync(path.join(fixture,'_local','inbox.jsonl'),'utf8');
    assert.match(inbox,/合成浏览器反馈：详情与成果清楚/);
    assert.match(inbox,/synthetic-target/);
    assert.doesNotMatch(inbox,/deliver":true/);
    await desktop.screenshot({path:path.join(screenshotDir,'desktop-feedback.png'),fullPage:true});
    await overlay.getByRole('button',{name:'关闭反馈'}).click();
    await overlay.waitFor({state:'detached'});

    // Map route and search recovery after navigation.
    await desktop.locator('[data-route="map"]').click();
    await desktop.locator('.sm-node-title').first().waitFor();
    assert.match(await desktop.locator('#studio-content').innerText(),/synthetic-target/);
    await desktop.screenshot({path:path.join(screenshotDir,'desktop-map.png'),fullPage:true});
    await desktop.goto(origin+'/#project=synthetic-target&tab=map',{waitUntil:'domcontentloaded'});
    await desktop.locator('.sm-node-title').first().waitFor();
    assert.match(await desktop.locator('#studio-content').innerText(),/合成目标|synthetic-target/);
    await desktop.goto(origin+'/#project=synthetic-target&tab=review',{waitUntil:'domcontentloaded'});
    await desktop.locator('.vibe-review-recorded').waitFor();
    assert.match(await desktop.locator('.vibe-review-recorded').innerText(),/通过本次验收/);
    await desktop.locator('#project-search').fill('not-a-project');
    assert.match(await desktop.locator('#project-list').innerText(),/没有符合条件/);
    await desktop.locator('#clear-filter').click();

    // 390px touch layout, sidebar toggle, detail, feedback and reopen state.
    const mobile=await page({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true});
    await mobile.goto(origin,{waitUntil:'domcontentloaded'});
    const decision=mobile.locator('.studio-focus-card.decision');
    await decision.getByText('回复决定',{exact:false}).click();
    const drawer=mobile.locator('.sf-overlay');
    await drawer.locator('.sf-history .sf-empty').filter({hasText:'暂无评论'}).waitFor();
    await drawer.locator('.sf-message').fill('仅合成数据');
    await drawer.locator('.sf-close').click();
    await decision.getByText('回复决定',{exact:false}).click();
    await drawer.locator('.sf-history .sf-empty').filter({hasText:'暂无评论'}).waitFor();
    assert.equal(await drawer.locator('.sf-message').inputValue(),'仅合成数据');
    assert.ok(await drawer.locator('.sf-drawer').evaluate(e=>e.scrollWidth<=e.clientWidth),'decision drawer overflow');
    await mobile.screenshot({path:path.join(screenshotDir,'mobile-decision.png')});
    await drawer.getByText('保存答复到本机',{exact:true}).click();
    await drawer.locator('.sf-status').filter({hasText:'尚未投递'}).waitFor();
    await mobile.reload({waitUntil:'domcontentloaded'});
    await decision.getByText(/已答/).waitFor();
    const saved=JSON.parse(fs.readFileSync(path.join(fixture,'_local','inbox.jsonl'),'utf8').trim().split('\n').at(-1));
    assert.equal(saved.status,'local');assert.equal(saved.context,'[Studio 决定] '+projects[1].participation);
    await mobile.goto(origin+'/#project=synthetic-target',{waitUntil:'domcontentloaded'});
    await mobile.locator('.studio-detail-hero').waitFor();
    assert.equal(await mobile.locator('body').evaluate(e=>e.scrollWidth<=innerWidth),true,'mobile detail page overflow');
    await mobile.screenshot({path:path.join(screenshotDir,'mobile-detail.png'),fullPage:true});
    await mobile.getByRole('button',{name:'打开项目列表'}).click();
    assert.equal(await mobile.locator('#project-sidebar').evaluate(e=>e.classList.contains('open')),true);
    await mobile.locator('#project-search').fill('synthetic-319');
    assert.equal(await mobile.locator('.project-row').count(),1);
    await mobile.locator('.project-row').click();
    assert.equal(await mobile.locator('#project-sidebar').evaluate(e=>e.classList.contains('open')),false);
    await mobile.locator('[data-route="map"]').click();
    await mobile.locator('#studio-content .sm-node-title').first().waitFor();
    const mobileSidebar=await mobile.locator('#project-sidebar').evaluate(e=>({className:e.className,transform:getComputedStyle(e).transform,width:getComputedStyle(e).width,left:getComputedStyle(e).left,rect:e.getBoundingClientRect().toJSON(),viewport:innerWidth}));
    console.log('mobileSidebar',JSON.stringify(mobileSidebar));
    assert.equal(await mobile.locator('body').evaluate(e=>e.scrollWidth<=innerWidth),true,'mobile map page overflow');
    await mobile.screenshot({path:path.join(screenshotDir,'mobile-map.png'),fullPage:true});
    await mobile.close();await desktop.close();
    assert.deepEqual(errors,[],'uncaught browser errors');
    console.log(JSON.stringify({ok:true,projects:projects.length,agents:projects.length*7,origin,screenshotDir,isolatedFixture:fixture,review:'accepted in synthetic fixture',feedback:'local only',browserErrors:errors},null,2));
  }finally{
    if(browser)await browser.close();
    if(child.exitCode===null&&child.signalCode===null){const done=once(child,'exit');child.kill('SIGTERM');await done;}
  }
}
main().catch(e=>{console.error(e.stack||e);process.exitCode=1;});

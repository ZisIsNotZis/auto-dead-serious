(() => {
  'use strict';
  window.Views ||= {};

  // Fixed names retained from the previous index download map. The server still
  // validates every route against its own download allowlist.
  const downloads = {
    praxis2: [['praxis2-v5.zip','Praxis 2 · 本机工作台候选包 v5','完整解压后先读 praxis2-native-workbench/CANDIDATE-PACKAGE.md。'],['praxis2-continuity.zip','Praxis 2 · 接续工具独立附包','完整解压后先读 README.md，保留 v5 主包。']],
    vibeos: [['vibeos-tea-desktop.zip','Tea Timer 离线复验包','解压后先读 README.zh-CN.md。仅 Tea Timer 候选通过，计时时长可在重开后恢复。通用应用生成器仍待验证。']],
    monopoly12: [['monopoly12.html','块地主 · 统一经营局 bad98a0b','下载到本机后打开文件，玩到结算。第一次遇到岔路时，两条路线的取舍清楚吗？结算后愿意换条路再玩吗？']],
    backseat: [['backseat-r10-light.zip','Windows 预览版 · R10','未签名，仅供本机示例体验。']],
    cross: [['cross-atlas-symmetry.zip','Cross 离线图谱 · 对称性修复版','解压后打开 index.html。'],['cross-atlas-0cd7db2.zip','Cross 离线图谱 · 0cd7db2','解压打开 index.html，选「先看一个路口」，勾选「只看不对称」并切换到第二轮。'],['cross-atlas.zip','旧版 · 46de8e2 · 已退回','解压后打开 atlas.html，比较不同路口方案的行驶与等待时间。']],
    monoploy11: [['monoploy11.zip','街角生意 · 16 天试玩','完整解压，按《开局.txt》启动本机服务，打开指定试玩链接。哪一手最值得改？愿意再来一局吗？']],
    flashdb: [['flashdb-0.1.0-x86_64-unknown-linux-gnu-87f250cfc2a4.zip','Linux x86-64 研究原型（3.4 MB）','基于 72c5059。用 unzip 解压，按 README.txt 在新目录试下单和取消，重开核对库存 A=10、B=20。未验证 Windows。SHA-256 87f250cfc2a4f396d7380c25f4d2214b7d7d62621aa635e27b220dd2d9802c94']],
    shadiaogame: [['play-d114-d112.zip','两款离线游戏 · D114 与 D112','完整解压后在本机打开 kite.html 或 postman.html。'],['play-d88-d94.zip','两款离线游戏 · D88 与 D94','完整解压后在本机打开 octopus.html 或 cloud.html。'],['arcade.zip','12 款离线游戏 · 历史包','解压后打开 pup.html（弹桥旺旺）。保留作旧版集合对照。'],['d71-library.zip','《图书馆》· D71','纯附件下载。解压到本地后打开其中的 HTML 文件试玩，不会在看板同源页面执行。'],['d71-abyss.zip','《海底餐厅》· D71','纯附件下载。解压到本地后打开其中的 HTML 文件试玩，不会在看板同源页面执行。']],
    pelicanLab: [['pelicanLab-second.zip','PelicanLab · 一句话能让这幅画更好吗？','完整解压后打开 second.html，选择「独立验证」对照作品。'],['pelicanLab.zip','PelicanLab · 冻结复现实验包','纯附件下载。下载后在隔离目录查看，不会在看板同源页面执行。']],
    ergon: [['delay-review-kit.zip','到料延期核对演示包','按 README.md 在隔离的 Ergon 环境导入工作区，用随包 CSV 预览 WO-22 缺口从 1 件变为 4 件。仅用合成数据。'],['delay-review-correction.zip','最新延期人工纠正演示','仅用于最新一笔延期的人工纠正演示。含离线导入包、合成 CSV 与说明；不接入生产流程。']],
    autofe: [['autofe-trial.zip','AutoFE · 离线对照包','完整解压后打开 index.html，对照四个版本。'],['exhibits-exact.zip','展品借阅 · 编号精确查询','解压打开 v2/page.html。在“全部借阅”选择展品编号，或进入按编号查借阅。输入 IT-10 应为零笔，IT-101 应为三笔。查名称片段请选展品名称。'],['exhibits.zip','历史对照 · 模型版与手写版','解压打开 index.html。旧模型版需用专用编号任务精确查询，普通引用仍会按片段匹配。'],['starter-candidate.zip','本机试用候选包','解压后打开 autofe-start/index.html，按指引试办一篇虚构稿件。需 Node.js 24，非正式版。']],
    hypermaker: [['hypermaker-four-takes.zip','四个构图候选 · 离线审阅包','纯附件下载，解压后按包内说明查看四个候选。'],['hypermaker-warnings.zip','离线恢复 · 图片告警候选','解压后用 Node.js 24 运行 node restore.mjs "Received project"，在新目录打开 2/approved.mp4。图片缺失或校验异常会提示。仅恢复原剪，不能重新渲染。'],['hypermaker-handoff.zip','重建交接包（演示）','按 README.md 对照两版样片和工作区。无原始 WAV，未验证新剪导出。']],
    'iba.py': [['iba_py-0.2.0.dev0-py3-none-any.whl','Python 安装包 · 本机候选','在隔离环境运行 python -m pip install ./iba_py-0.2.0.dev0-py3-none-any.whl。原生文件和 ibaAnalyzer 兼容性待验。'],['iba-check.zip','合成样本与验收工具','解压阅读 START.md。仅在允许打开第三方文件的 ibaAnalyzer 环境试用。合成自检通过，真实软件双向验收待做。'],['iba-stream-guard.patch','候选补丁 · iba.py 完整版','适用基线 9397e380a65d748c186a164cafa380ec40711a11 · 未合并 · SHA-256 65fa9a810a2aa7abb6adbaea64d8b686556b3cf56ba7fc5ff75f25422620741f。未测真实 ibaAnalyzer 和原生导出。']],
    lmchk: [['lmchk.zip','下载 lmchk 完整包 · Linux / WSL','按冻结版本和项目说明试用。'],['delivery.patch','lmchk v3 · 历史补丁','基线 561e957 · 未合并，勿叠加旧补丁。--allow-no-findings 允许无发现。留出仅覆盖保序去重和补零两类问题，仍需人工核实。SHA-256 087ef02ba5bbc2b67480b8808084ae2b64db820acc6e696bcb130fee919c9958。'],['review-complete.patch','lmchk 旧版 · 仅供对照','完整基线 561e95707b8369e1b38af324ac0f6de2b9d6eda8 · 未合并 · SHA-256 d5b7ea06c3a9545b34ae7cd7711c2fa44d8a1971ddc6b48eda5bed4aa50b9893。含交付版审查与位置修复，独立完整候选，不可叠加其他 lmchk 补丁。仅有合成验证。'],['main.patch','候选补丁 · lmchk 对照版','适用基线 67f7c95 · 未合并 · SHA-256 ddad6133b9d1ce18411c5f1459725692ec7510ca4f747143483f7ed710e0f7e1。仅修复普通响应中 error 被忽略的问题。仅测合成响应。']],
    semanticZoom: [['fix.patch','候选补丁 · semanticZoom-position','适用基线 d2f0a63 · 未合并 · SHA-256 c105d9f308c1ef5fe93360511f5dddd5e60ee9089b60d696d8dd3df9a79e438d。修复缩放定位与缓存回退问题。仅测模拟布局，真实滚轮和长文版式未验。']],
    usvg: [['usvg-repair.patch','隔离候选补丁 · usvg','未合并 · 固定路径 _local/usvg-check/repair.patch · SHA-256 f9c42af0b670e496dba2cfe39225c613562693e1869ccf4f6c0be1aa2cd50705。仅供核对候选内容与适用边界。']],
    'llm-capability-atlas': [['atlas.html','模型能力图谱 · 适配手机','下载后在浏览器中打开，离线浏览；外部依据链接需联网。'],['atlas-candidate.patch','隔离候选补丁 · llm-capability-atlas','未合并 · 固定路径 _local/atlas-proof/candidate/CANDIDATE.patch · SHA-256 a3c35fa5b5bb7801c69b273f1fb09bb810db9e275e249dd077d1dfcd67ac5762。仅供核对候选内容与适用边界。']],
    sys_gal: [['crossing-offline.zip','《渡船不载客》完整离线阅读包','解压打开 index.html，先读两岸修订版，再切换原稿对照。附早期八周原稿，仅供本机阅读，请勿外发。'],['crossing.html','《渡船不载客》离线阅读','下载后打开 crossing.html，按天切换原稿与修订，对照阅读。']],
    dimentionalTypography: [['fusion.html','轮廓融合 · 离线对照','下载后打开 fusion.html，切换 AB、AC 与圆形组合，观察两个轮廓如何共同生成新几何。'],['typography-preview.html','离线预览 · typography','单文件附件下载 · SHA-256 12f1cbab64a2abcc1cf022c7e8c7a28c43ef91416892df8983bd0619475e1790。文件不会在 Dashboard 同源内联运行。']]
  };
  const el = (tag, cls, value) => { const n = document.createElement(tag); if (cls) n.className = cls; if (value != null) n.textContent = String(value); return n; };
  const txt = value => typeof value === 'string' ? value.trim() : '';
  const safe = value => {
    if (typeof value !== 'string' || !value.trim()) return '';
    try { const u = new URL(value, location.href); if (u.username || u.password || !['http:','https:'].includes(u.protocol)) return ''; if (u.origin !== location.origin && u.protocol !== 'https:') return ''; if (u.origin === location.origin && (u.pathname.startsWith('/_local/') || u.pathname.split('/').includes('..'))) return ''; return u.href; } catch { return ''; }
  };
  const anchor = (label, href, cls = '') => { const a = el('a', cls, label); a.href = href; if (new URL(href, location.href).origin !== location.origin) { a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; };
  const section = (kicker, title, cls = '') => { const s = el('section', `studio-detail-section ${cls}`); s.append(el('p','studio-detail-kicker',kicker),el('h2','',title)); return s; };
  const comparisonBody = value => {
    const body = el('div','studio-detail-comparison-copy');
    const source = txt(value);
    if (!source) return body;
    const inline = (parent, line) => {
      const token = /\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(\*\*|__)(.*?)\3|(\*|_)(.*?)\5/g;
      let offset = 0, match;
      while ((match = token.exec(line))) {
        parent.append(document.createTextNode(line.slice(offset, match.index)));
        if (match[1] != null) {
          const href = safe(match[2]);
          if (href) parent.append(anchor(match[1], href));
          else parent.append(document.createTextNode(match[1]));
        } else {
          const strong = match[3] != null;
          const node = el(strong ? 'strong' : 'em','',strong ? match[4] : match[6]);
          parent.append(node);
        }
        offset = token.lastIndex;
      }
      parent.append(document.createTextNode(line.slice(offset)));
    };
    source.split(/\n/).forEach((line, index) => {
      if (index) body.append(document.createElement('br'));
      inline(body, line);
    });
    return body;
  };

  window.Views.detail = function(host, p, tab = 'overview') {
    if (!host || !p) return;
    host.replaceChildren(); host.classList.add('studio-detail');
    const deciding=!!p.participation;
    if(deciding){
      const box=el('section','studio-decision-box');
      const reason=txt(p.participation);
      const [question,...more]=reason.split(/(?<=？)|\n/).map(x=>x.trim()).filter(Boolean);
      const copy=el('div','');
      copy.append(el('strong','','可选问题 · '+p.name),el('h2','',question||'负责人还没有提供具体问题'));
      for(const line of more)copy.append(el('p','',line));
      const reply=el('button','studio-button primary','回复决定');
      reply.type='button';reply.onclick=()=>window.Studio.feedback(p.name,{context:reason});
      box.append(copy,reply);host.append(box);
    }
    const artifact = p.artifact && typeof p.artifact === 'object' ? p.artifact : null;
    const artifactUrl = artifact && safe(artifact.url);
    const previewPath = artifact ? txt(artifact.preview) : '';
    const previewUrl = /^\/(?:studio-)?art\/[a-z0-9_./-]+\.(?:png|jpe?g|webp|gif|avif)$/i.test(previewPath) && !previewPath.split('/').includes('..') ? safe(previewPath) : '';
    const gallery = artifact && Array.isArray(artifact.gallery) ? artifact.gallery.filter(item => item && typeof item === 'object').map(item => {
      const path = txt(item.preview);
      const url = /^\/(?:studio-)?art\/[a-z0-9_./-]+\.(?:png|jpe?g|webp|gif|avif)$/i.test(path) && !path.split('/').includes('..') ? safe(path) : '';
      return {url, caption:txt(item.caption)};
    }).filter(item => item.url).slice(0, 8) : [];
    const hero = el('section', `studio-detail-hero${previewUrl && !gallery.length ? ' has-preview' : ' no-preview'}`);
    if (gallery.length) {
      const gallerySection = el('section','studio-detail-gallery');
      gallerySection.append(el('p','studio-detail-kicker',p.name),el('h2','',txt(p.assessment?.verdict)||txt(artifact.title)||'代表作品原图'));
      if(txt(p.goal))gallerySection.append(el('p','studio-detail-mission',p.goal));
      const galleryGrid = el('div','studio-detail-gallery-grid');
      gallery.forEach((item,index) => {
        const card = el('article','studio-detail-gallery-card');
        const original = anchor('',item.url,'studio-detail-gallery-image');
        original.setAttribute('aria-label',`打开原图：${item.caption || `作品 ${index+1}`}`);
        const img = document.createElement('img'); img.src = item.url; img.alt = item.caption || `${p.name} 代表作品 ${index+1}`; img.loading='lazy'; original.append(img);
        card.append(original);
        if(item.caption) card.append(el('p','studio-detail-gallery-caption',item.caption));
        const feedbackOne = el('button','studio-detail-inline-action','反馈这幅作品'); feedbackOne.type='button';
        feedbackOne.addEventListener('click',()=>window.Studio?.feedback?.(p.name,{artifact,context:`${txt(artifact.title)||p.name} · ${item.caption || `作品 ${index+1}`}`}));
        card.append(feedbackOne); galleryGrid.append(card);
      });
      gallerySection.append(galleryGrid);
      if(txt(artifact.caption)) gallerySection.append(el('p','studio-detail-caption',artifact.caption));
      host.append(gallerySection);
    }
    let cover = null;
    if (previewUrl && !gallery.length) {
      cover = el('div','studio-detail-cover');
      const original = anchor('',previewUrl,'studio-detail-original'); original.target='_blank'; original.rel='noopener noreferrer'; original.setAttribute('aria-label',`查看${txt(artifact.title)||p.name}原图`);
      const img = document.createElement('img'); img.src = previewUrl; img.alt = txt(artifact.caption) || txt(artifact.title) || `${p.name} 成果预览`; img.loading = 'lazy'; original.append(img); cover.append(original);
    }
    const intro = el('div','studio-detail-intro');
    if(!gallery.length)intro.append(el('p','studio-detail-kicker',`${txt(p.category || p.section)||'个人项目'} / PROJECT FILE`),el('h1','',txt(p.name)||'未命名项目'));
    const missionText = txt(p.goal) || '项目目标待核实，尚无足够材料说明希望给人什么成果或体验。';
    if(!gallery.length)intro.append(el('p','studio-detail-mission',missionText));
    const ownerHint = {
      '已归档':'历史或已被替代的资产，保留备查，不代表达标。','上游参考':'仅作参考，无待办。','空仓':'尚无可接手的实现。',
      '已封存':'本轮研究结束，保留结论和未证实的部分。有新证据再评估。',
      '已完成':'阶段登记为已完成，成果和结案依据见下方记录。','未完成':'在独立会话中接手。','已替代':'已由后继项目承接，保留本项目记录。','已退役':'已停止维护，保留已有材料。','历史资料':'仅作历史参考。','已证不可行':'现有证据支持此方向不可行，保留依据供查证。'
    }[p.stageLabel];
    if(ownerHint && !deciding && ['已替代','已退役','历史资料'].includes(p.stageLabel)) intro.append(el('p','studio-detail-muted',ownerHint));
    const completed=p.stageLabel==='已完成';
    let records;
    const closure=completed&&p.closure&&typeof p.closure==='object'?p.closure:null;
    const lifecycle = el('section','studio-detail-lifecycle');
    lifecycle.append(el('div','studio-detail-lifecycle-item',`阶段 · ${txt(p.stageLabel)||'待调查'}`));
    lifecycle.append(el('div','studio-detail-lifecycle-item',`进展 · ${txt(closure?.outcome)||txt(p.progress)||txt(p.result)||txt(p.state)||'待核实'}`));
    lifecycle.append(el('div','studio-detail-lifecycle-item',`来源 · ${txt(p.originLabel)||'独立项目'}`));
    if(p.handoff){
      const info=p.handoff;
      const title=info.repo?'同级仓库 · '+info.repo:p.name==='Dashboard'?'Studio · _dashboard':'项目 · '+p.name;
      const box=el('div','studio-detail-lifecycle-item');
      box.append(el('strong','',title));
      const doc=info.document;
      const location=info.repo?'../'+info.repo+'/':'_dashboard/';
      const hint=doc?'在独立 Pi 或 Codex 会话中打开 '+location+doc:
        info.available?'已找到项目目录，未找到交接文档。':info.repo?'未找到本机工作区。可先查看留存成果。':'暂无独立目录交接记录，保留本机资料。';
      box.append(el('p','studio-detail-muted',hint));
      if(info.commit)box.append(el('p','studio-detail-muted','交接版本 · '+info.commit.slice(0,12)));
      if(safe(info.url))box.append(anchor('查看交接仓库',info.url));
      intro.append(box);
    }
    const rounds=p.activity?.rounds||[];
    if(rounds.length){
      const timeline=el('details','studio-rounds');
      timeline.append(el('summary','','近期活动 · '+rounds.length+' 轮（最多 20 轮）'));
      for(const r of rounds){
        const start=Date.parse(r.started),end=r.ended?Date.parse(r.ended):r.status==='running'?Date.now():NaN;
        const elapsed=Number.isFinite(end-start)&&end>=start?' · '+Math.round((end-start)/1000)+' 秒':'';
        timeline.append(el('p','',[r.owner,r.started,({running:'执行中',stopped:'已停止',aborted:'已中止'})[r.status]||'状态待核实',r.summary].filter(Boolean).join(' · ')+elapsed));
      }
      lifecycle.append(timeline);
    }
    if (txt(p.untested)) lifecycle.append(el('div','studio-detail-lifecycle-item','未测 · '+txt(p.untested)));
    if (txt(p.phaseReason)) lifecycle.append(el('div','studio-detail-lifecycle-item', '阶段依据 · '+txt(p.phaseReason)));
    if (p.stageLabel==='等待 GPU' && p.gpuWait) {
      for (const [key,label] of [['gpuHolder','本机 GPU 占用者'],['resumeTrigger','恢复条件'],['resumeMechanism','自动续跑安排']])
        lifecycle.append(el('div','studio-detail-lifecycle-item',label+' · '+txt(p.gpuWait[key])));
    }

    if (p.lastAttempt) {
      for (const [key,label] of [['outcome','上次验收结果'],['evidence','证据'],['limits','限制及改变条件']])
        if(txt(p.lastAttempt[key])) lifecycle.append(el('div','studio-detail-lifecycle-item',label+' · '+txt(p.lastAttempt[key])));
    }
    if (txt(p.upstream)) lifecycle.append(el('div','studio-detail-lifecycle-item',`上游 · ${txt(p.upstream)}`));
    if (txt(p.successor)) lifecycle.append(el('div','studio-detail-lifecycle-item',`后继项目 · ${txt(p.successor)}`));
    if (txt(p.dispositionReason)) lifecycle.append(el('div','studio-detail-disposition',`停止/处置理由 · ${txt(p.dispositionReason)}${txt(p.dispositionSource)?`（依据 · ${txt(p.dispositionSource)}）`:''}`));
    if (lifecycle.childElementCount) {
      const more = el('details','studio-detail-records');
      more.append(el('summary','','项目记录与运行信息'),lifecycle);
      records=more;
    }
    if (artifact) { intro.append(el('p','studio-detail-artifact-title',txt(artifact.title)||'当前成果')); if (!gallery.length && txt(artifact.caption)) intro.append(el('p','studio-detail-caption',artifact.caption)); }
    else if (txt(p.result)) intro.append(el('p','studio-detail-artifact-title',p.result));
    const finding=txt(p.progress)||txt(closure?.outcome)||txt(p.assessment?.verdict)||txt(p.phaseReason)||txt(p.result);
    if(!gallery.length && artifact && finding && finding!==txt(artifact?.caption) && finding!==missionText) intro.append(el('p','studio-detail-result',finding));
    const ask=txt(p.attention?.ask);
    if(ask && !deciding && !p.leisure) {
      const prompt=el('button','studio-detail-inline-action',ask+' →');
      prompt.onclick=()=>window.Studio?.feedback?.(p.name,{context:ask});
      intro.append(prompt);
    }
    const actions = el('div','studio-detail-actions');
    if (artifactUrl) actions.append(anchor(artifactUrl==='/downloads/monopoly12.html'?'下载统一经营局':'打开成果 ↗',artifactUrl,'studio-button primary'));
    else if (safe(p.entryUrl)) actions.append(anchor(txt(p.entryLabel)||'打开项目入口 ↗',safe(p.entryUrl),'studio-button primary'));
    if (p.review && p.review.key) { const reviewButton=el('button','studio-button',p.review.ready&&!['accept','revise'].includes(p.review.decision)?'查看本人决定':'查看已记录决定'); reviewButton.type='button'; reviewButton.addEventListener('click',()=>window.Studio?.go?.(p.name,'review')); actions.append(reviewButton); }
    const feedback = el('button','studio-button quiet','反馈这项成果'); feedback.type='button'; feedback.addEventListener('click',()=>window.Studio?.feedback?.(p.name,{artifact,context:artifact?`${txt(artifact.title)||'当前成果'}${txt(artifact.caption)?` · ${txt(artifact.caption)}`:''}`:'针对当前成果的反馈'})); actions.append(feedback);
    const mapHero=el('button','studio-detail-inline-action hero-map','研究地图 →');mapHero.type='button';mapHero.addEventListener('click',()=>window.Studio?.go?.(p.name,'map'));actions.append(mapHero);
    intro.append(actions); if (cover) hero.append(cover); hero.append(intro); host.append(hero);

    const grid = el('div','studio-detail-grid');
    const mission = section('MISSION','通过条件','mission');
    const criteria = Array.isArray(p.criteria) ? p.criteria.map(txt).filter(Boolean) : [];
    if (criteria.length) { const ul=el('ul','studio-detail-criteria'); criteria.forEach(item=>ul.append(el('li','',item))); mission.append(ul); } else mission.append(el('p','studio-detail-muted','通过条件尚未登记。'));
    const gap = section(completed?'CONCLUSION':'REALITY GAP',completed?'结论':'现状与差距','gap');
    const assessment = p.assessment && typeof p.assessment==='object' ? p.assessment : {};
    if(closure){
      gap.append(el('p','studio-detail-verdict',txt(closure.outcome)||txt(p.progress)||'未登记结论。'));
      if(txt(assessment.evidence)&&assessment.evidence!==closure.evidence)gap.append(el('p','studio-detail-copy',assessment.evidence));
      const evidence=el('details','studio-detail-closure');
      evidence.append(el('summary','','查看结案证据与适用边界'));
      evidence.append(el('p','studio-detail-copy','结案证据 · '+(txt(closure.evidence)||'未登记')));
      if(txt(closure.limits)) evidence.append(el('p','studio-detail-copy','适用边界 · '+txt(closure.limits)));
      gap.append(evidence);
    }else if(completed){
      gap.append(el('p','studio-detail-muted',txt(p.progress)||txt(p.result)||'阶段记录为已完成，结案依据尚未登记。'));
    }else{
    gap.append(el('p','studio-detail-verdict',txt(p.progress)||txt(assessment.verdict)|| (txt(p.gap)?'仍有明确差距':'尚无独立结论')));
    gap.append(el('p','studio-detail-copy',txt(assessment.evidence)||txt(p.result)||'当前没有登记足以支持结论的证据。'));
    if(txt(p.gap) && !['历史资料','已退役','已替代'].includes(p.stageLabel))gap.append(el('p','studio-detail-gap-line',txt(p.gap)));
    }
    if (txt(p.comparison)) {
      const details = el('details','studio-detail-comparison');
      details.append(el('summary','','外部对照'), comparisonBody(p.comparison));
      gap.append(details);
    }
    if(criteria.length) grid.append(mission);
    else grid.style.gridTemplateColumns='1fr';
    grid.append(gap); host.append(grid);
    if(records)host.append(records);

    const sourceList=el('div','studio-detail-source-list');
    const research = p.research && typeof p.research==='object' ? p.research : {};
    (Array.isArray(research.nodes)?research.nodes:[]).forEach(node=>{ if(!node||typeof node!=='object')return; const item=el('article','studio-detail-source'); item.append(el('span','studio-detail-source-type',txt(node.type)||'资料'),el('h3','',txt(node.title)||'未命名材料')); if(txt(node.detail))item.append(el('p','',node.detail)); if(txt(node.owner)||txt(node.at))item.append(el('small','',[txt(node.owner),txt(node.at)].filter(Boolean).join(' · '))); const href=safe(node.url); if(href)item.append(anchor('查看来源 ↗',href)); sourceList.append(item); });
    (Array.isArray(p.links)?p.links:[]).forEach(item=>{const href=safe(item&&item.url);if(href)sourceList.append(anchor(txt(item.title)||'项目材料 ↗',href,'studio-detail-source-link'));});
    const quality = p.quality && typeof p.quality === 'object' ? p.quality : {};
    const qualitySources = p.qualitySources && typeof p.qualitySources === 'object' ? p.qualitySources : {};
    Object.entries(quality).forEach(([dimension, value]) => {
      if (!txt(value)||(completed&&dimension==='gap')) return;
      const source = qualitySources[dimension] && typeof qualitySources[dimension] === 'object' ? qualitySources[dimension] : {};
      const item = el('article','studio-detail-source');
      item.append(el('span','studio-detail-source-type','验收记录'),el('h3','',({core:'核心成效',quality:'必要质量',delivery:'交付',gap:'关键缺口',evidence:'证据'})[dimension]||dimension));
      item.append(el('p','',value));
      if (txt(source.owner) || txt(source.at)) item.append(el('small','',[txt(source.owner),txt(source.at)].filter(Boolean).join(' · ')));
      sourceList.append(item);
    });
    if (!sourceList.childElementCount) sourceList.append(el('p','studio-detail-muted','暂无可展示的证据来源。'));
    const evidenceFold=el('details','studio-detail-records');
    evidenceFold.append(el('summary','','查看证据与材料'),sourceList); host.append(evidenceFold);

    const rows=downloads[p.name]||[];
    if(rows.length){const pack=section('DOWNLOADS','可取回版本','downloads');const list=el('div','studio-detail-downloads');rows.forEach(([filename,title,note])=>{const row=el('article','studio-detail-download');row.append(el('div','',''+title),el('p','',note));const a=anchor('下载 ↓','/downloads/'+encodeURIComponent(filename),'studio-button');a.download=filename;row.append(a);list.append(row);});pack.append(list);host.append(pack);}
    const bottom=el('div','studio-detail-bottom-actions');
    const map=el('button','studio-detail-inline-action','打开研究地图 →');map.type='button';map.addEventListener('click',()=>window.Studio?.go?.(p.name,'map'));bottom.append(map);
    if(p.review&&p.review.key){const review=el('button','studio-detail-inline-action',p.review.ready&&!['accept','revise'].includes(p.review.decision)?'查看本人决定 →':'查看已记录决定 →');review.type='button';review.addEventListener('click',()=>window.Studio?.go?.(p.name,'review'));bottom.append(review)}host.append(bottom);
    for (const record of p.reviewHistory || []) {
      const label = {accept:'已通过', revise:'需修改', later:'暂不决定', withdraw:'已撤回'}[record.decision];
      host.append(el('p','studio-detail-lifecycle', '历史决定 · '+record.version+' · '+record.scope+' · '+label+' · '+record.at));
    }
    if(p.review&&window.renderReview){const reviewHost=el('div','studio-detail-review-host');reviewHost.id='studio-detail-review';reviewHost.tabIndex=-1;host.append(reviewHost);window.renderReview({host:reviewHost,project:p,refresh:()=>window.Studio?.refresh?.()});if(tab==='review')requestAnimationFrame(()=>reviewHost.scrollIntoView({behavior:'smooth',block:'start'}));}
  };
})();

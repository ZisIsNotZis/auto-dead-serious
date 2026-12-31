(() => {
  'use strict';
  window.Views ||= {};
  const text = (v, fallback = '') => typeof v === 'string' && v.trim() ? v.trim() : fallback;
  Views.batchHint='如需继续，请在对应项目的独立 Pi 或 Codex 会话中使用这些记录。';
  Views.decisionContext=p=>Array.from('[Studio 决定] '+text(p.participation)).slice(0,500).join('').trimEnd();
  Views.pendingAnswer=p=>!!p.participation && text(p.participation) && (p.comments||[]).slice().reverse().find(c=>
    c.status==='local' && !c.target && !c.round && !c.replies?.length && c.context===Views.decisionContext(p));
  const node = (tag, cls, value) => { const out = document.createElement(tag); if (cls) out.className = cls; if (value) out.textContent = value; return out; };
  const button = (label, action, cls = '') => { const b = node('button', cls, label); b.type = 'button'; b.addEventListener('click', action); return b; };
  const safeUrl = value => { if (typeof value !== 'string' || !value.trim()) return ''; try { const u = new URL(value, location.href); return u.origin === location.origin || u.protocol === 'https:' ? u.href : ''; } catch { return ''; } };
  const go = (p, tab) => window.Studio?.go?.(p.name, tab);
  const isImage = href => /\.(png|jpe?g|webp|gif)(?:[?#]|$)/i.test(href || '');
  const visual = (href, title, fallback, target = href) => {
    const a = document.createElement('button'); a.type='button'; a.className = 'studio-visual';
    if (target) a.addEventListener('click', () => target());
    else a.setAttribute('aria-disabled', 'true');
    if (isImage(href)) { const img = document.createElement('img'); img.src = href; img.alt = title; img.loading = 'lazy'; a.append(img); }
    else a.append(node('span', 'studio-placeholder', fallback));
    return a;
  };

  Views.home = (host, projects = [], metrics) => {
    if (!host) return;
    host.replaceChildren(); host.classList.remove('studio-home','studio-quality'); host.classList.add('studio-home');
    const rows = Array.isArray(projects) ? projects.filter(p => p && p.name && p.name !== 'Dashboard') : [];
    const unfinished=rows.filter(p=>p.stageLabel==='未完成');
    const link=node('a','studio-mini-action','未完成项目与交接 · '+unfinished.length);
    link.href='#unfinished';host.append(link);
    const pending = rows.filter(p => p.review?.ready && ['', 'withdraw', 'later'].includes(p.review.decision));
    const decisions = rows.filter(p => !!p.participation);
    const attention = rows.filter(p => !p.participation && p.attention && text(p.attention.what) && text(p.attention.why) && text(p.attention.ask));
    const artifacts = rows.filter(p => !p.leisure && !['历史资料','已退役','已替代'].includes(p.stageLabel) && p.artifact && safeUrl(p.artifact.url) && isImage(safeUrl(p.artifact.preview)));
    const priorities=['learn_draw','pelicanLab','agentic-animation','dimentionalTypography','noosphere'];
    const rank=p=>{const i=priorities.indexOf(p.name);return i<0?priorities.length:i;};
    const featured=[...artifacts].sort((a,b)=>rank(a)-rank(b))[0];
    const opening=node('section','studio-opening');
    if(featured) {
      const p=featured,a=p.artifact,preview=safeUrl(a.preview),section=node('section','studio-feature');
      section.append(node('div','studio-section-label','精选作品'));
      const card=node('div','studio-feature-card'); card.append(visual(preview,text(a.title,p.name),'',()=>go(p,'detail')));
      const details=node('div','studio-feature-copy'); details.append(node('h2','',text(a.title,p.name)),node('p','',text(a.caption,p.result||p.goal||'')));
      details.append(button('打开项目 →',()=>go(p,'detail'),'studio-action')); card.append(details); section.append(card); opening.append(section);
    }
    const focus=node('aside','studio-focus'); focus.append(node('h2','','想听听你的看法'));
    if(decisions.length)focus.append(node('p','studio-focus-scope',Views.batchHint));
    const choices=[...decisions.map(p=>({p,kind:'decision'})),...pending.map(p=>({p,kind:'review'})),...attention.map(p=>({p,kind:'attention'}))];
    const list=node('div','studio-focus-list');
    const paintChoices=items=>{list.replaceChildren();items.forEach(({p,kind})=>{
      const card=node('article',`studio-focus-card ${kind}`),copy=node('div','studio-focus-copy');
      copy.append(node('h3','',p.name));
      if(kind==='decision'){
        copy.append(node('p','studio-focus-question','可选问题 · '+text(p.participation)));
        const saved=node('p','studio-focus-ask');
        saved.hidden=true;copy.append(saved);
        const show=()=>{saved.hidden=false;saved.textContent='已答 · 仅保存在本机，不会自动发送';};
        saved.dataset.decisionName=p.name;
        saved.dataset.decisionQuestion=Views.decisionContext(p);
        if(Views.pendingAnswer(p))show();
        else fetch('/project?name='+encodeURIComponent(p.name),{cache:'no-store'})
          .then(r=>r.ok?r.json():null).then(d=>{
            if(d?.project?.name===p.name && d.project.participation===p.participation && Views.pendingAnswer(d.project))show();
          }).catch(()=>{});
        copy.append(button('查看项目 →',()=>go(p,'detail'),'studio-mini-action'));
        copy.append(button('回复决定 →',()=>window.Studio.feedback(p,{context:p.participation}),'studio-mini-action'));
      } else if(kind==='review'){
        copy.append(node('p','studio-focus-question',text(p.review.question,'验收问题待补充。')));
        copy.append(node('p','studio-focus-scope',text(p.review.scope,'范围待核实')));
        copy.append(button('打开验收 →',()=>go(p,'review'),'studio-mini-action'));
      } else {
        copy.append(node('p','studio-focus-question','可选反馈 · '+text(p.attention.what)));
        copy.append(node('p','studio-focus-scope',text(p.attention.why)));
        copy.append(node('p','studio-focus-ask',text(p.attention.ask)));
        const readUrl=safeUrl(p.entryUrl)||safeUrl(p.artifact?.url)||safeUrl((p.links||[]).find(x=>/阅读|试读|入口/.test(x.title||''))?.url);
        if(readUrl){const read=document.createElement('a');read.className='studio-mini-action';read.href=readUrl;read.target='_blank';read.rel='noopener noreferrer';read.textContent='先阅读 →';copy.append(read);}
        else {copy.append(node('p','studio-reading-missing','阅读入口尚未提供可点击链接'));copy.append(button('查看项目 →',()=>go(p,'detail'),'studio-mini-action'));}
        copy.append(button('反馈判断 →',()=>{go(p,'detail');window.Studio?.feedback?.(p,{context:p.attention.ask});},'studio-mini-action'));
      }
      card.append(copy);list.append(card);
    });
    };
    if(choices.length) {
      const visible=Math.max(3,decisions.length);paintChoices(choices.slice(0,visible));
      if(choices.length>visible){let expanded=false;const more=button(`其余 ${choices.length-visible} 项`,()=>{expanded=!expanded;paintChoices(expanded?choices:choices.slice(0,visible));more.textContent=expanded?'收起':`其余 ${choices.length-visible} 项`;},'studio-more');focus.append(list,more);}else focus.append(list);
    } else focus.append(node('p','studio-focus-empty','暂无待确认事项。'));
    opening.append(focus);host.append(opening);
    const section=node('section','studio-gallery-section'),head=node('div','studio-gallery-head');
    head.append(node('h2','','更多作品')); section.append(head);
    const grid=node('div','studio-gallery'),gallery=[...artifacts].sort((a,b)=>rank(a)-rank(b)).filter(p=>!featured||p.name!==featured.name).slice(0,8);
    gallery.forEach(p=>{const a=p.artifact,preview=safeUrl(a.preview),card=node('article','studio-work');
      card.append(visual(preview,text(a.title,p.name),'',()=>go(p,'detail')));
      const body=node('div','studio-work-copy');body.append(node('h3','',text(a.title,p.name)));
      body.append(button('查看 →',()=>go(p,'detail'),'studio-text-action'));card.append(body);
      const verdict=text(p.assessment?.verdict||a.caption||p.progress);
      if(verdict)card.append(node('p','studio-work-summary',verdict));
      grid.append(card);
    });
    if(!gallery.length) grid.append(node('p','studio-quiet','暂时没有其他带预览的作品。'));
    section.append(grid);host.append(section);
    const results=rows.filter(p=>!p.leisure&&p.stageLabel==='未完成'&&text(p.lastAttempt?.outcome));
    if(results.length){
      const outcomes=node('section','studio-outcomes'); outcomes.append(node('h2','','上次验收发现了什么？'));
      for(const p of results){
        const row=button('',()=>go(p,'detail'),'studio-outcome');
        row.append(node('strong','',p.name),node('span','',text(p.lastAttempt.outcome)));
        outcomes.append(row);
      }
      host.append(outcomes);
    }
  };

  Views.unfinished=(host,projects)=>{
    const rows=projects.filter(p=>p.stageLabel==='未完成');
    host.replaceChildren();host.classList.add('studio-home');
    host.append(node('h1','','未完成项目 · '+rows.length),node('p','','选择项目查看交接目录、上次结果和证据。Studio 不会启动任务。'));
    const add=p=>{
      const row=button('',()=>go(p,'detail'),'studio-outcome');
      const project=node('strong','',p.name);
      const repo=p.handoff?.repo;
      project.append(node('small','studio-detail-muted',' · '+(repo?'../'+repo+'/':'暂无交接目录')));
      row.append(project,node('span','',p.goal||p.result||'目标待核实'));
      host.append(row);
    };
    rows.forEach(add);
    const other=projects.filter(p=>p.handoff?.repo&&p.stageLabel!=='未完成');
    if(other.length){
      host.append(node('h2','','其他已登记交接的项目 · '+other.length));
      other.forEach(add);
    }
  };

  Views.quality = (host, projects = []) => {
    if (!host) return;
    host.replaceChildren(); host.classList.remove('studio-home','studio-quality'); host.classList.add('studio-quality');
    const header=node('header','studio-quality-head');
    header.append(node('p','studio-kicker','VIBE  /  复核'),node('h1','','质量与验收'),node('p','studio-deck','逐项查看核心成效、必要质量、交付可用性、证据和仍未解决的缺口。缺少记录的项目保持待核实。'));
    const nav=node('nav','studio-quality-nav'),reviews=document.createElement('a'),reviewed=document.createElement('a');
    reviews.href='#reviews'; reviews.textContent='需要我验收'; reviewed.href='#reviewed'; reviewed.textContent='已记录的决定'; nav.append(reviews,reviewed); header.append(nav); host.append(header);
    const search=document.createElement('input'); search.id='quality-search'; search.type='search'; search.setAttribute('aria-label','按项目名查询质量'); search.placeholder='查项目名'; search.className='studio-quality-search'; header.append(search);
    const matrix=node('section','studio-matrix'); matrix.id='quality-matrix-content'; host.append(matrix);
    if(window.renderQualityMatrix) window.renderQualityMatrix({host:matrix,projects,select:p=>go(p,'detail')});
    else matrix.append(node('p','studio-quiet','质量矩阵暂不可用。'));
  };
})();

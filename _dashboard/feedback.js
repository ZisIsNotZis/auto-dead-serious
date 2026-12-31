(() => {
  'use strict';
  window.Views ||= {};
  const node=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=String(value);return n;};
  const statusNames={conflict:'归属冲突，未投递',unavailable:'负责人暂不可用，未投递',uncertain:'未取得确认，请勿重发',local:'仅保存到本机收件',relayed:'已交给本机转交程序，尚未确认送达',accepted:'原生服务已接受',rejected:'原生服务拒绝',unknown:'投递状态未知'};
  const key=name=>`vibe-studio-feedback:${encodeURIComponent(name)}`;
  Views.feedback=(p,context={})=>{
    let host=context.host||context.element||context.container;
    let overlay=null;
    if(!host){overlay=node('div','sf-overlay');host=node('div','sf-drawer');overlay.append(host);document.body.append(overlay);}
    host.replaceChildren();host.classList.add('studio-feedback');
    const projects=Array.isArray(window.Studio?.projects)?window.Studio.projects:(Array.isArray(context.projects)?context.projects:(p&&typeof p==='object'?[p]:[]));
    const requested=typeof p==='string'?p:(p?.name||context.project||context.name||new URLSearchParams(location.search).get('name')||'');
    const head=node('header','sf-head');head.append(node('div','sf-kicker','VIBE STUDIO · FEEDBACK'),node('h2','','本机反馈'),node('p','','留言保存在本机，不会通知或启动任何会话。'));
    const layout=node('div','sf-grid'),rail=node('aside','sf-rail'),main=node('section','sf-main');layout.append(rail,main);host.append(head,layout);
    const projectSelect=node('select','sf-project');projectSelect.setAttribute('aria-label','选择项目');projects.forEach(x=>{const o=node('option','',x.name);o.value=x.name;projectSelect.append(o);});
    rail.append(node('label','sf-label','项目'),projectSelect);
    const ownerline=node('div','sf-person'),history=node('div','sf-history');rail.append(ownerline,node('h3','','反馈与回复'),history);
    const intro=node('p','sf-context');
    const contextInput=node('input','sf-context-input');contextInput.maxLength=300;contextInput.placeholder='成果或研究节点（可选）';contextInput.setAttribute('aria-label','成果或研究节点');
    const message=node('textarea','sf-message');message.maxLength=4000;message.placeholder='哪一点和你想的不一样？也可以只说说你喜欢的地方。';message.setAttribute('aria-label','反馈内容');
    const buttons=node('div','sf-actions'),localButton=node('button','sf-save','保存到本机收件');
    const status=node('p','sf-status','草稿保存在此浏览器。');
    const copy=node('button','sf-copy-decision','复制给独立会话');
    const note=node('p','sf-wake-note'),manual=node('textarea','sf-manual');
    localButton.type=copy.type='button';manual.readOnly=true;manual.hidden=true;
    buttons.append(localButton,copy);
    main.append(intro,node('label','sf-label','成果或研究节点'),contextInput,node('label','sf-label','反馈内容'),message,note,buttons,manual,status);
    let current, detailToken=0, busy=false;
    copy.onclick=async()=>{
      const answer=message.value.trim()||Views.pendingAnswer(current)?.message;
      if(!answer){status.textContent='请先写下你的决定。';return;}
      const full=['项目 · '+current.name,'待决定事项 · '+current.participation,'我的决定 · '+answer].join('\n');
      try{await navigator.clipboard.writeText(full);status.textContent='已复制。请粘贴到独立的 Pi 或 Codex 对话并发送。尚未投递。';}
      catch{manual.value=full;manual.hidden=false;manual.select();status.textContent='请复制选中文字，粘贴到独立的 Pi 或 Codex 对话并发送。';}
    };
    const render=()=>{
      const token=++detailToken;current=projects.find(x=>x.name===projectSelect.value)||((p&&typeof p==='object')?p:{});const name=current.name||projectSelect.value||'';
      if(name){history.replaceChildren(node('p','sf-empty','正在载入项目的完整反馈历史…'));fetch(`/project?name=${encodeURIComponent(name)}`).then(r=>r.ok?r.json():Promise.reject()).then(data=>{if(token!==detailToken||!data.project)return;current=data.project;renderDetails();}).catch(()=>{if(token===detailToken)history.replaceChildren(node('p','sf-empty','完整反馈历史暂不可用。草稿仍保存在本机。'));});}
      renderDetails();
    };
    function renderDetails(){
      const name=current?.name||projectSelect.value||'';
      ownerline.replaceChildren(node('strong','',name));
      const decision=!!current.participation&&!context?.artifact;copy.hidden=!decision;manual.hidden=true;note.textContent='';
      localButton.textContent=decision?'保存答复到本机':'保存到本机收件';
      if(decision){
        note.textContent=(Views.pendingAnswer(current)?'已答 · 已保存在本机，尚未投递。':'')+note.textContent+' '+Views.batchHint;
      }
      intro.textContent=decision?current.participation:current.goal||current.result||'围绕项目成果、研究节点或实际使用体验给出反馈。';
      message.value=localStorage.getItem(key(name))||'';contextInput.value=localStorage.getItem(`${key(name)}:context`)||'';
      history.replaceChildren();const rows=Array.isArray(current.comments)?current.comments.slice().reverse():[];
      if(!rows.length)history.append(node('p','sf-empty','暂无评论或负责人回复。本机收件不表示已送达。'));
      rows.forEach(c=>{
        const item=node('article','sf-item');
        item.append(node('p','sf-copy',c.message||''),node('div','sf-meta',[c.context,c.replies?.length?'已有回复':statusNames[c.status]||'状态未确认'].filter(Boolean).join(' · ')));
        const record=node('details','sf-meta');
        record.append(node('summary','','投递记录'),node('p','',[c.target,c.round,c.at].filter(Boolean).join(' · ')));
        (c.replies||[]).forEach(r=>{
          item.append(node('blockquote','sf-reply',r.message||''));
          record.append(node('p','',[r.owner,r.at].filter(Boolean).join(' · ')));
        });
        item.append(record);
        history.append(item);
      });
    }
    message.oninput=()=>localStorage.setItem(key(current?.name||''),message.value);
    contextInput.oninput=()=>localStorage.setItem(`${key(current?.name||'')}:context`,contextInput.value);
    projectSelect.onchange=()=>{status.textContent='草稿保存在此浏览器。';render();};
    async function submit(){
      if(busy)return;
      const text=message.value.trim(),name=current?.name||'';
      if(!text){status.textContent='请先写下反馈内容。';return;}
      const payload={project:name,message:text,context:contextInput.value.trim(),deliver:false,target:''};
      const batch=!context?.artifact&&!!current.participation?.trim();
      if(batch)payload.context=Views.decisionContext(current);
      busy=projectSelect.disabled=message.disabled=contextInput.disabled=localButton.disabled=true;
      status.textContent='正在保存到本机收件…';
      try{const response=await fetch('/feedback',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});let data={};try{data=await response.json();}catch{}if(!response.ok){status.textContent=`未完成，${data.error||`HTTP ${response.status}`}。不会自动重试。`;return;}
        status.textContent=(statusNames[data.status]||'本机已收件。')+' '+(data.reason||'');
        if(batch&&data.status==='local'){
          status.textContent='已答 · 仅保存在本机，尚未投递。'+Views.batchHint;
          for(const badge of document.querySelectorAll('[data-decision-name]')){
            if(badge.dataset.decisionName===name&&badge.dataset.decisionQuestion===payload.context){
              badge.hidden=false;badge.textContent='已答 · 仅保存在本机，不会自动发送';
            }
          }
        }
        current.comments ||= [];current.comments.push({id:data.id,message:text,context:payload.context,target:payload.target,round:payload.round,status:data.status,at:new Date().toISOString(),replies:[]});
        if(data.status==='relayed'||data.status==='local'||data.status==='accepted'||data.status==='rejected'){message.value='';contextInput.value='';localStorage.removeItem(key(name));localStorage.removeItem(`${key(name)}:context`);}render();
      }catch{status.textContent='请求结果不明。请先刷新历史核实，切勿直接重发。';}
      finally{busy=projectSelect.disabled=message.disabled=contextInput.disabled=localButton.disabled=false;}
    }
    localButton.onclick=submit;
    const close=node('button','sf-close','关闭反馈');close.type='button';close.onclick=()=>{if(typeof context.close==='function')context.close();else if(overlay)overlay.remove();else host.replaceChildren();};host.prepend(close);
    if(overlay)overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove();});
    projectSelect.value=projects.some(x=>x.name===requested)?requested:(projects[0]?.name||'');
    const initialContext=typeof context==='string'?context:(typeof context?.context==='string'?context.context:'');
    if(initialContext&&projectSelect.value){localStorage.setItem(`${key(projectSelect.value)}:context`,initialContext.slice(0,300));}
    render();
  };
})();

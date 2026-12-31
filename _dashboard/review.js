(() => {
  'use strict';

  const decisions = {
    accept: '通过本次验收',
    revise: '退回修改',
    later: '暂不决定',
    withdraw: '撤回已记录决定'
  };
  const stateByHost = new Map();

  const node = (tag, className, value) => {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (value != null) item.textContent = String(value);
    return item;
  };

  const renderReview = ({ host, project, refresh }) => {
    if (!host || !project) return;
    host.replaceChildren();
    const review = project.review && typeof project.review === 'object' ? project.review : null;
    const panel = node('section', 'vibe-review');
    panel.setAttribute('aria-labelledby', 'vibe-review-title');
    const heading = node('div', 'vibe-review-heading');
    heading.append(node('h3', '', project.name + ' · 本人验收'), node('span', 'vibe-review-boundary', '只记录本次范围内的判断'));
    heading.firstChild.id = 'vibe-review-title';
    const direct = node('a', 'vibe-review-entry', '项目直达链接');
    direct.href = '#project=' + encodeURIComponent(project.name);
    heading.append(direct);
    panel.append(heading);

    if (!review) {
      panel.append(node('p', 'vibe-review-empty', '当前没有登记可验收的版本与范围。'));
      host.append(panel);
      return;
    }

    panel.append(node('p', 'vibe-review-scope', `${review.version || '版本未提供'} · ${review.scope || '范围未提供'}`));
    if (review.url) {
      const link = node('a', 'vibe-review-entry', `打开试用入口${review.label ? `：${review.label}` : ''}`);
      link.href = review.url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      panel.append(link);
    }
    if (Array.isArray(review.steps) && review.steps.length) {
      const list = node('ol', 'vibe-review-steps');
      review.steps.forEach(step => list.append(node('li', '', step)));
      panel.append(list);
    }
    if (review.question) panel.append(node('p', 'vibe-review-question', review.question));

    const recorded = review.decision && decisions[review.decision];
    if (recorded) {
      const when = review.at ? ` · ${review.at}` : '';
      panel.append(node('p', 'vibe-review-recorded', `已记录：${recorded}${when}`));
    }

    if (!review.ready) {
      panel.append(node('p', 'vibe-review-empty', '仅供查阅，项目当前未开放验收。'));
      host.append(panel);
      return;
    }
    if (['accept','revise'].includes(review.decision)) {
      host.append(panel);
      return;
    }
    const form = node('form', 'feedback vibe-review-form');
    const message = node('textarea', 'vibe-review-message');
    message.maxLength = 2000;
    message.rows = 2;
    message.placeholder = '评语（可选）';
    message.setAttribute('aria-label', '验收评语，可选');
    const actions = node('div', 'vibe-review-actions');
    const choices = review.decision && review.decision !== 'withdraw' ? ['accept', 'revise', 'later', 'withdraw'] : ['accept', 'revise', 'later'];
    choices.forEach(decision => {
      const button = node('button', `vibe-review-button${decision === 'accept' ? ' primary' : ''}`, decisions[decision]);
      button.type = 'button';
      button.addEventListener('click', () => submit(decision));
      actions.append(button);
    });
    const status = node('p', 'vibe-review-status');
    status.setAttribute('aria-live', 'polite');
    form.addEventListener('submit', event => event.preventDefault());
    form.append(message, actions, status);
    panel.append(form);
    host.append(panel);

    const previous = stateByHost.get(review.key);
    if (previous && previous.key === review.key) message.value = previous.draft;
    message.addEventListener('input', () => stateByHost.set(review.key, { key: review.key, draft: message.value }));

    async function submit(decision) {
      if (!window.confirm(`${decisions[decision]}？将只记录对 ${review.version || '当前版本'}（${review.scope || '当前范围'}）的判断。`)) return;
      const buttons = [...actions.querySelectorAll('button')];
      buttons.forEach(button => { button.disabled = true; });
      status.className = 'vibe-review-status';
      status.textContent = '正在提交验收记录…';
      try {
        const response = await fetch('/review', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            project: project.name,
            key: review.key,
            decision,
            message: message.value.trim(),
            requestId: crypto.randomUUID()
          })
        });
        if (response.status === 409) {
          status.classList.add('error');
          status.textContent = '验收内容已变化，正在刷新项目资料。';
          if (typeof refresh === 'function') await refresh();
          return;
        }
        const result = await response.json().catch(() => null);
        if (!response.ok || !result || result.ok !== true) throw new Error('request failed');
        stateByHost.set(review.key, { key: review.key, draft: '' });
        status.textContent = '验收记录已保存。';
        if (typeof refresh === 'function') await refresh();
      } catch {
        status.classList.add('error');
        status.textContent = '未能确认验收记录已保存，请检查连接后再决定是否重试。';
      } finally {
        buttons.forEach(button => { button.disabled = false; });
      }
    }
  };

  const style = node('style', '', `
    .vibe-review{margin:0 0 12px;padding:15px 17px;border:1px solid #cad8bb;border-left:4px solid #557c48;border-radius:12px;background:#f7faef;color:#172522}
    .vibe-review-heading{display:flex;align-items:baseline;justify-content:space-between;gap:8px}.vibe-review h3{margin:0;font-size:16px}.vibe-review-boundary,.vibe-review-empty{color:#65736d;font-size:11px}
    .vibe-review-scope{margin:7px 0;color:#49634c;font-size:12px;font-weight:700}.vibe-review-entry{font-size:12px;font-weight:700}.vibe-review-steps{margin:9px 0;padding-left:22px;font-size:12px;line-height:1.55}.vibe-review-question{margin:8px 0;font-size:13px;font-weight:650;line-height:1.5}.vibe-review-recorded{margin:8px 0;padding:7px 9px;border-radius:8px;background:#e8efdf;font-size:12px;font-weight:700}
    .vibe-review-message{display:block;width:100%;min-height:42px;resize:vertical;padding:8px 9px;border:1px solid #d7dfd1;border-radius:8px;background:#fffefa;color:inherit;font:inherit;font-size:12px}.vibe-review-actions{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}.vibe-review-button{min-height:34px;padding:0 11px;border:1px solid #cbd7c5;border-radius:8px;background:#fffefa;color:#315848;font-size:12px;font-weight:700}.vibe-review-button.primary{background:#25574c;border-color:#25574c;color:white}.vibe-review-button:disabled{opacity:.55;cursor:wait}.vibe-review-status{min-height:16px;margin:6px 0 0;color:#52645a;font-size:11px}.vibe-review-status.error{color:#a14439}.vibe-review :focus-visible{outline:3px solid rgba(70,119,91,.38);outline-offset:2px}
    @media(max-width:520px){.vibe-review{padding:12px}.vibe-review-heading{align-items:flex-start;flex-direction:column;gap:2px}.vibe-review-actions{display:grid;grid-template-columns:1fr 1fr}.vibe-review-button{padding:0 6px}}
  `);
  document.head.append(style);
  window.renderReview = renderReview;
})();

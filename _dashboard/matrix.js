(() => {
  'use strict';

  const labels = [
    ['core', '核心成效'],
    ['quality', '必要质量'],
    ['delivery', '交付可用性'],
    ['evidence', '证据可信度'],
    ['gap', '关键缺口']
  ];

  const cellValue = (project, key) => {
    const completed = project.stageLabel
      ? project.stageLabel === '已完成'
      : project.phase === 'done' || project.lifecycle === 'done';
    if (key === 'gap' && completed) {
      return { text: '—', source: '' };
    }
    const recorded = project.quality && typeof project.quality[key] === 'string'
      ? project.quality[key].trim()
      : '';
    if (recorded) return { text: recorded, source: '' };
    if (key === 'core' && project.result && project.result.trim()) {
      return { text: project.result.trim(), source: '现有结果记录 · 待核实' };
    }
    if (key === 'gap' && project.gap && !/^[—–-]$/.test(project.gap.trim()) && project.gap.trim()) {
      return { text: project.gap.trim(), source: '现有差距记录 · 待核实' };
    }
    return { text: '待核实 · 尚未记录', source: '' };
  };

  window.renderQualityMatrix = ({ host, projects, select }) => {
    if (!host) return;
    const search = document.getElementById('quality-search');
    const signature = JSON.stringify(projects.map(p => [p.name, p.stageLabel, p.phase, p.lifecycle, p.result, p.gap, p.quality, p.qualitySources]));
    if (host._signature === signature) return;
    host._signature = signature;
    const old = host.querySelector('.quality-scroll');
    host.replaceChildren();
    if (!Array.isArray(projects) || projects.length === 0) {
      const empty = document.createElement('p');
      empty.className = 'quality-missing';
      empty.textContent = '项目资料载入后会显示在这里。';
      host.append(empty);
      return;
    }

    const scroll = document.createElement('div');
    scroll.className = 'quality-scroll';
    const table = document.createElement('table');
    table.className = 'quality-table';
    const head = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['项目', ...labels.map(([, label]) => label)].forEach(label => {
      const th = document.createElement('th');
      th.scope = 'col';
      th.textContent = label;
      headerRow.append(th);
    });
    head.append(headerRow);
    const body = document.createElement('tbody');
    const hasFacts = project => Number(Object.keys(project.quality || {}).length > 0);
    [...projects].sort((a,b) => hasFacts(b)-hasFacts(a)).forEach(project => {
      const row = document.createElement('tr');
      const nameCell = document.createElement('td');
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'quality-project';
      button.textContent = project.name || '未命名项目';
      button.setAttribute('aria-label', `深入查看项目 ${button.textContent}`);
      button.addEventListener('click', () => select(project));
      nameCell.append(button);
      row.append(nameCell);
      labels.forEach(([key]) => {
        const td = document.createElement('td');
        const value = cellValue(project, key);
        td.textContent = value.text;
        const completedGap = key === 'gap' && (project.stageLabel
          ? project.stageLabel === '已完成'
          : project.phase === 'done' || project.lifecycle === 'done');
        const source = completedGap ? null : project.qualitySources && project.qualitySources[key];
        const sourceText = source && typeof source === 'object'
          ? [source.owner === 'baseline' ? '基线文件' : source.owner && `负责人 ${source.owner}`, source.at && source.at.slice(0,10)].filter(Boolean).join(' · ')
          : '';
        const notes = [value.source, sourceText].filter(Boolean);
        if (notes.length) {
          const origin = document.createElement('span');
          origin.className = 'quality-origin';
          origin.textContent = notes.join(' · ');
          td.append(origin);
        } else if (value.text.startsWith('待核实')) {
          td.className = 'quality-missing';
        }
        row.append(td);
      });
      body.append(row);
    });
    table.append(head, body);
    scroll.append(table);
    host.append(scroll);
    const none = document.createElement('p');
    none.textContent = '没有匹配的项目，请更换项目名。';
    host.append(none);
    search.oninput = () => {
      const term = search.value.trim().toLowerCase();
      for (const tr of body.rows) tr.hidden = !tr.cells[0].textContent.toLowerCase().includes(term);
      none.hidden = [...body.rows].some(row => !row.hidden);
      scroll.scrollTop = 0;
    };
    search.oninput();
    if (old) {scroll.scrollLeft = old.scrollLeft; scroll.scrollTop = old.scrollTop;}
  };
})();

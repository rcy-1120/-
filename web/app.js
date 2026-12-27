(function () {
  'use strict';

  const {
    convert,
    formatFraction,
    DEFAULT_PRECISION,
    ConversionError,
  } = window.RadixCore;
  const {
    toMarkdown,
    buildShareUrl,
    parseShareState,
    reportFileName,
  } = window.RadixReport;

  const byId = (id) => document.getElementById(id);

  const STAGE_ORDER = ['integer', 'fraction', 'verify'];
  const STAGE_SHORT = {
    integer: '整数 · 除基取余',
    fraction: '小数 · 乘基取整',
    verify: '按权展开 · 验算',
  };
  const STAGE_SUB = {
    integer: '除基取余',
    fraction: '乘基取整',
    verify: '验算',
  };
  const CN_NUMBERS = {
    2: '二', 3: '三', 4: '四', 5: '五', 6: '六', 7: '七', 8: '八',
    9: '九', 10: '十', 11: '十一', 12: '十二', 13: '十三', 14: '十四',
    15: '十五', 16: '十六',
  };
  const EXAMPLES = {
    hex_integer: { raw: '255', source: 10, target: 16, precision: DEFAULT_PRECISION },
    binary_fraction: { raw: '10.5', source: 10, target: 2, precision: DEFAULT_PRECISION },
    hex_fraction: { raw: 'A.8', source: 16, target: 2, precision: DEFAULT_PRECISION },
    truncating: { raw: '0.1', source: 10, target: 2, precision: 8 },
  };

  const els = {
    form: byId('converterForm'),
    sourceBase: byId('sourceBase'),
    targetBase: byId('targetBase'),
    numberInput: byId('numberInput'),
    precisionInput: byId('precisionInput'),
    errorBox: byId('errorBox'),
    errorText: byId('errorText'),
    scopeNote: byId('scopeNote'),
    examples: Array.from(document.querySelectorAll('.example-btn')),
    pills: {
      integer: document.querySelector('.stage-pill[data-stage="integer"]'),
      fraction: document.querySelector('.stage-pill[data-stage="fraction"]'),
      verify: document.querySelector('.stage-pill[data-stage="verify"]'),
    },
    pillSubs: {
      integer: byId('pillSubInteger'),
      fraction: byId('pillSubFraction'),
      verify: byId('pillSubVerify'),
    },
    stepCounter: byId('stepCounter'),
    progressPercent: byId('progressPercent'),
    progressTrack: byId('progressTrack'),
    progressFill: byId('progressFill'),
    formulaPanel: byId('formulaPanel'),
    stepTitle: byId('stepTitle'),
    stageBadge: byId('stageBadge'),
    expression: byId('expression'),
    explanation: byId('explanation'),
    board: byId('board'),
    prevButton: byId('prevButton'),
    nextButton: byId('nextButton'),
    playButton: byId('playButton'),
    playIcon: byId('playIcon'),
    playLabel: byId('playLabel'),
    resetButton: byId('resetButton'),
    resultValue: byId('resultValue'),
    truncatedBadge: byId('truncatedBadge'),
    truncatedText: byId('truncatedText'),
    directionText: byId('directionText'),
    integerCount: byId('integerCount'),
    fractionCount: byId('fractionCount'),
    totalSteps: byId('totalSteps'),
    verifyPanel: byId('verifyPanel'),
    verifyStatus: byId('verifyStatus'),
    verifyDetail: byId('verifyDetail'),
    copyResultButton: byId('copyResultButton'),
    copyReportButton: byId('copyReportButton'),
    exportReportButton: byId('exportReportButton'),
    shareButton: byId('shareButton'),
    actionStatus: byId('actionStatus'),
  };

  const state = {
    result: null,
    index: 0,
    playing: false,
    timer: null,
  };

  function baseName(base) {
    const special = { 2: '二进制', 8: '八进制', 10: '十进制', 16: '十六进制' };
    return special[base] || `${CN_NUMBERS[base] || base}进制`;
  }

  function baseLabel(base) {
    return `${base} · ${baseName(base)}`;
  }

  function displayExpression(expression) {
    if (expression.includes(' → 取整')) {
      return expression.replace(' → 取整', '\n→ 取整');
    }
    if (expression.includes(' + ') && Array.from(expression).length > 24 && expression.includes(' = ')) {
      const index = expression.lastIndexOf(' = ');
      return expression.slice(0, index) + '\n= ' + expression.slice(index + 3);
    }
    return expression;
  }

  function populateBases() {
    const fill = (select) => {
      for (let base = 2; base <= 16; base += 1) {
        const option = document.createElement('option');
        option.value = String(base);
        option.textContent = baseLabel(base);
        select.appendChild(option);
      }
    };
    fill(els.sourceBase);
    fill(els.targetBase);
    els.sourceBase.value = '10';
    els.targetBase.value = '2';
  }

  function setPlayButton(playing) {
    state.playing = playing;
    els.playIcon.textContent = playing ? 'Ⅱ' : '▶';
    els.playLabel.textContent = playing ? '暂停' : '自动播放';
    els.playButton.setAttribute('aria-pressed', playing ? 'true' : 'false');
    els.playButton.title = playing ? '暂停（空格）' : '自动播放（空格）';
  }

  function stopPlayback() {
    if (state.timer !== null) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    setPlayButton(false);
  }

  function scheduleTick() {
    state.timer = window.setTimeout(playTick, 950);
  }

  function playTick() {
    state.timer = null;
    if (!state.playing || !state.result) return;
    if (state.index < state.result.steps.length - 1) {
      state.index += 1;
      renderStep();
      if (state.index === state.result.steps.length - 1) {
        stopPlayback();
        return;
      }
      scheduleTick();
    } else {
      stopPlayback();
    }
  }

  function togglePlay() {
    if (!state.result) return;
    if (state.playing) {
      stopPlayback();
      return;
    }
    if (state.index === state.result.steps.length - 1) {
      state.index = 0;
      renderStep();
    }
    setPlayButton(true);
    scheduleTick();
  }

  function updateControls() {
    const result = state.result;
    const toolButtons = [
      els.copyResultButton,
      els.copyReportButton,
      els.exportReportButton,
      els.shareButton,
    ];
    if (!result) {
      els.prevButton.disabled = true;
      els.nextButton.disabled = true;
      els.playButton.disabled = true;
      els.resetButton.disabled = true;
      toolButtons.forEach((button) => { button.disabled = true; });
      return;
    }
    const last = result.steps.length - 1;
    els.prevButton.disabled = state.index === 0;
    els.nextButton.disabled = state.index === last;
    els.playButton.disabled = false;
    els.resetButton.disabled = false;
    toolButtons.forEach((button) => { button.disabled = false; });
  }

  function updateStageStrip(result, activeStage) {
    const counts = result
      ? {
          integer: result.integerSteps.length,
          fraction: result.fractionSteps.length,
          verify: result.verificationSteps.length,
        }
      : null;
    STAGE_ORDER.forEach((stage) => {
      const pill = els.pills[stage];
      const sub = els.pillSubs[stage];
      if (counts) {
        sub.textContent = `${STAGE_SUB[stage]} · ${counts[stage]} 步`;
        pill.disabled = counts[stage] === 0;
      } else {
        sub.textContent = STAGE_SUB[stage];
        pill.disabled = true;
      }
      const active = activeStage === stage;
      pill.classList.toggle('active', active);
      pill.setAttribute('aria-pressed', active ? 'true' : 'false');
      if (active) pill.setAttribute('aria-current', 'step');
      else pill.removeAttribute('aria-current');
    });
  }

  function setResultFont(text) {
    const length = Array.from(text).length;
    let size = 'size-xl';
    if (length > 22) size = 'size-xs';
    else if (length > 15) size = 'size-sm';
    else if (length > 11) size = 'size-md';
    else if (length > 8) size = 'size-lg';
    els.resultValue.className = `result-value ${size}`;
  }

  function setVerifyPanel(kind, status, detail) {
    els.verifyPanel.dataset.state = kind;
    els.verifyStatus.textContent = status;
    els.verifyDetail.textContent = detail;
  }

  function setActionStatus(text, kind = 'info') {
    els.actionStatus.textContent = text;
    els.actionStatus.dataset.kind = kind;
  }

  async function copyText(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (_error) {
        // Fall through to the legacy path for file:// pages without clipboard permission.
      }
    }
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.focus();
    area.select();
    let copied = false;
    try {
      copied = document.execCommand('copy');
    } catch (_error) {
      copied = false;
    }
    area.remove();
    return copied;
  }

  function syncAddressBar(url) {
    try {
      const hash = new URL(url).hash;
      window.history.replaceState(null, '', hash);
      return true;
    } catch (_error) {
      try {
        window.location.hash = new URL(url).hash;
        return true;
      } catch (_fallbackError) {
        return false;
      }
    }
  }

  async function copyCurrentResult() {
    const result = state.result;
    if (!result) return false;
    const copied = await copyText(result.displayResult);
    if (copied) {
      setActionStatus(`已复制转换结果：${result.displayResult}`, 'ok');
    } else {
      setActionStatus('复制失败：请手动选中结果文本后复制。', 'error');
    }
    return copied;
  }

  async function copyCurrentReport() {
    const result = state.result;
    if (!result) return false;
    const copied = await copyText(toMarkdown(result));
    if (copied) {
      setActionStatus(`已复制完整 Markdown 报告（共 ${result.steps.length} 步）。`, 'ok');
    } else {
      setActionStatus('复制失败：请改用“导出报告”下载 Markdown 文件。', 'error');
    }
    return copied;
  }

  function exportCurrentReport() {
    const result = state.result;
    if (!result) return false;
    try {
      const blob = new Blob([toMarkdown(result)], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = reportFileName(result);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1500);
      setActionStatus(`已导出 ${link.download || reportFileName(result)}，请查看浏览器下载。`, 'ok');
      return true;
    } catch (_error) {
      setActionStatus('导出失败：当前浏览器不允许生成本地下载。', 'error');
      return false;
    }
  }

  async function shareCurrentStep() {
    const result = state.result;
    if (!result) return false;
    let url;
    try {
      url = buildShareUrl(window.location.href, result, state.index);
    } catch (_error) {
      setActionStatus('生成分享链接失败。', 'error');
      return false;
    }
    const copied = await copyText(url);
    syncAddressBar(url);
    if (copied) {
      setActionStatus(`已复制第 ${state.index + 1} / ${result.steps.length} 步的分享链接。`, 'ok');
    } else {
      setActionStatus('已把当前步骤写入地址栏，请手动复制地址分享。', 'info');
    }
    return copied;
  }

  function renderResultSummary(result) {
    els.resultValue.textContent = result.displayResult;
    setResultFont(result.displayResult);
    els.directionText.textContent = `${baseLabel(result.sourceBase)} ${result.normalizedInput}   →   ${baseName(result.targetBase)}`;
    els.integerCount.textContent = String(result.integerDigits.length);
    els.fractionCount.textContent = String(result.fractionalDigits.length);
    els.totalSteps.textContent = String(result.steps.length);

    if (result.truncated) {
      els.truncatedText.textContent = `近似结果：小数位达到上限 ${result.maxPrecision} 位`;
      els.truncatedBadge.hidden = false;
    } else {
      els.truncatedBadge.hidden = true;
    }

    const summary = result.verificationSteps[result.verificationSteps.length - 1];
    const total = formatFraction(summary.meta.total);
    const magnitude = formatFraction(result.magnitude);
    if (summary.meta.exact) {
      let detail = `与原数精确一致：按权展开求和 = ${total}，等于原数绝对值 ${magnitude}。`;
      if (result.isNegative) detail += '结果已保留负号。';
      setVerifyPanel('ok', '✓ 验算通过', detail);
    } else {
      const difference = formatFraction(summary.meta.difference);
      let detail = `达到精度上限：按权展开求和 = ${total}，与原数绝对值 ${magnitude} 相差 ${difference}。`;
      if (result.isNegative) detail += '结果已保留负号。';
      setVerifyPanel('approx', '≈ 近似结果', detail);
    }
  }

  function appendBoardTitle(text) {
    const title = document.createElement('div');
    title.className = 'board-title';
    title.textContent = text;
    els.board.appendChild(title);
  }

  function appendBoardHint(text, strong = false) {
    const hint = document.createElement('p');
    hint.className = strong ? 'board-hint strong' : 'board-hint';
    hint.textContent = text;
    els.board.appendChild(hint);
  }

  function appendDigitChips(digits) {
    const grid = document.createElement('div');
    grid.className = 'chip-grid';
    digits.forEach((digit, index) => {
      const chip = document.createElement('span');
      chip.className = index === digits.length - 1 ? 'digit-chip active' : 'digit-chip';
      chip.textContent = digit;
      grid.appendChild(chip);
    });
    els.board.appendChild(grid);
  }

  function appendVerifyTotal(labelText, valueText) {
    const box = document.createElement('div');
    box.className = 'verify-total-box';
    const label = document.createElement('p');
    label.className = 'verify-total-label';
    label.textContent = labelText;
    const value = document.createElement('p');
    value.className = 'verify-total-value';
    value.textContent = valueText;
    box.append(label, value);
    els.board.appendChild(box);
  }

  function renderEmptyBoard(titleText, descText) {
    els.board.replaceChildren();
    els.board.dataset.stage = 'neutral';
    const box = document.createElement('div');
    box.className = 'empty-board';
    const title = document.createElement('p');
    title.className = 'empty-board-title';
    title.textContent = titleText;
    const desc = document.createElement('p');
    desc.className = 'empty-board-desc';
    desc.textContent = descText;
    box.append(title, desc);
    els.board.appendChild(box);
  }

  function localStepIndex(result, index) {
    let cursor = index;
    if (cursor < result.integerSteps.length) return cursor;
    cursor -= result.integerSteps.length;
    if (cursor < result.fractionSteps.length) return cursor;
    return cursor - result.fractionSteps.length;
  }

  function renderBoard(result, step, localIndex) {
    els.board.replaceChildren();
    const stage = step.stage;
    els.board.dataset.stage = stage;

    if (stage === 'integer') {
      const digits = result.integerSteps
        .slice(0, localIndex + 1)
        .map((item) => item.meta.digit);
      appendBoardTitle(`${step.title}  ·  余数暂存（从低到高）`);
      appendDigitChips(digits);
      const complete = localIndex === result.integerSteps.length - 1;
      appendBoardHint(
        complete
          ? `整数部分读取完成：${result.integerDigits.join('')}`
          : '从下往上读取：全部除完后，把余数从右向左逆序排列。',
        complete
      );
      return;
    }

    if (stage === 'fraction') {
      const digits = result.fractionSteps
        .slice(0, localIndex + 1)
        .map((item) => item.meta.digit);
      appendBoardTitle(`${step.title}  ·  小数位暂存（从左到右）`);
      appendDigitChips(digits);
      let tail = '按产生顺序从左向右排列；每一位都是上一步乘积的整数部分。';
      if (localIndex === result.fractionSteps.length - 1) {
        tail = result.truncated
          ? '已达精度上限：小数位到此截断，因此最终结果只是近似值。'
          : '余下小数部分为 0：小数部分读取完成，结果为精确值。';
      }
      appendBoardHint(tail);
      return;
    }

    appendBoardTitle('按权展开  ·  位权项累计');
    if (step.kind === 'verify_sum') {
      appendVerifyTotal('最终合计', formatFraction(step.meta.total));
      appendBoardHint(
        step.meta.truncated
          ? '各位贡献相加得到当前结果的按权展开值；截断近似时它与原数会有差值。'
          : '各位贡献相加的结果就是验算值；它应与原数的绝对值一致。'
      );
    } else {
      appendVerifyTotal(`累计到“${step.title}”`, formatFraction(step.meta.accumulated));
      appendBoardHint(`当前项：${step.expression}`);
    }
  }

  function renderStep() {
    const result = state.result;
    if (!result) return;
    const step = result.steps[state.index];
    const total = result.steps.length;
    const percent = Math.round(((state.index + 1) / total) * 100);

    els.stepCounter.textContent = `第 ${state.index + 1} / ${total} 步`;
    els.progressPercent.textContent = `${percent}%`;
    els.progressFill.style.width = `${percent}%`;
    els.progressTrack.setAttribute('aria-valuenow', String(percent));
    els.progressTrack.setAttribute('aria-valuetext', `第 ${state.index + 1} / ${total} 步`);

    els.stepTitle.textContent = step.title;
    els.stageBadge.textContent = STAGE_SHORT[step.stage];
    els.expression.textContent = displayExpression(step.expression);
    els.explanation.textContent = step.explanation;
    els.formulaPanel.dataset.stage = step.stage;
    els.formulaPanel.classList.remove('animate');
    void els.formulaPanel.offsetWidth;
    els.formulaPanel.classList.add('animate');

    updateStageStrip(result, step.stage);
    renderBoard(result, step, localStepIndex(result, state.index));
    updateControls();
  }

  function convertNow() {
    stopPlayback();
    const raw = els.numberInput.value;
    const sourceBase = Number(els.sourceBase.value);
    const targetBase = Number(els.targetBase.value);
    const precisionText = els.precisionInput.value.trim();
    const precision = /^[+-]?\d+$/.test(precisionText) ? Number(precisionText) : precisionText;

    let result;
    try {
      result = convert(raw, sourceBase, targetBase, precision);
    } catch (error) {
      if (error instanceof ConversionError) {
        showError(error);
        return false;
      }
      showError({ message: '转换时发生未知错误，请检查输入后重试。' });
      return false;
    }

    state.result = result;
    state.index = 0;
    els.errorBox.hidden = true;
    els.errorText.textContent = '';
    els.scopeNote.hidden = false;
    els.numberInput.setAttribute('aria-invalid', 'false');
    setActionStatus('');
    renderResultSummary(result);
    renderStep();
    return true;
  }

  function showError(error) {
    state.result = null;
    state.index = 0;
    els.errorText.textContent = error.message;
    els.errorBox.hidden = false;
    els.scopeNote.hidden = true;
    els.numberInput.setAttribute('aria-invalid', 'true');
    setActionStatus('');

    els.resultValue.textContent = '—';
    setResultFont('—');
    els.truncatedBadge.hidden = true;
    els.directionText.textContent = '—';
    els.integerCount.textContent = '—';
    els.fractionCount.textContent = '—';
    els.totalSteps.textContent = '—';
    setVerifyPanel('idle', '等待有效转换', '输入通过校验后，这里会显示按权展开的验算结论。');
    setActionStatus('');

    els.stepCounter.textContent = '等待输入';
    els.progressPercent.textContent = '0%';
    els.progressFill.style.width = '0%';
    els.progressTrack.setAttribute('aria-valuenow', '0');

    els.formulaPanel.dataset.stage = 'neutral';
    els.stepTitle.textContent = '请修正左侧输入';
    els.stageBadge.textContent = '输入有误';
    els.expression.textContent = '输入校验未通过';
    els.explanation.textContent = error.message;
    updateStageStrip(null, null);
    renderEmptyBoard('演示轨迹会显示在这里', '修正输入后点击“开始演示”，即可重新生成步骤。');
    updateControls();
  }

  function renderIdle() {
    state.result = null;
    state.index = 0;
    els.resultValue.textContent = '—';
    setResultFont('—');
    els.truncatedBadge.hidden = true;
    els.directionText.textContent = '—';
    els.integerCount.textContent = '—';
    els.fractionCount.textContent = '—';
    els.totalSteps.textContent = '—';
    setVerifyPanel('idle', '等待有效转换', '输入通过校验后，这里会显示按权展开的验算结论。');
    setActionStatus('');
    els.stepCounter.textContent = '等待输入';
    els.progressPercent.textContent = '0%';
    els.progressFill.style.width = '0%';
    els.progressTrack.setAttribute('aria-valuenow', '0');
    els.formulaPanel.dataset.stage = 'neutral';
    els.stepTitle.textContent = '等待输入';
    els.stageBadge.textContent = '步骤演示';
    els.expression.textContent = '输入一个数，点击“开始演示”';
    els.explanation.textContent = '支持整数、小数、负数，以及含 A–F 的 11–16 进制数字。';
    updateStageStrip(null, null);
    renderEmptyBoard('演示轨迹会显示在这里', '余数收集、小数位提取和位权累计会随步骤展开。');
    updateControls();
  }

  function clearInput() {
    stopPlayback();
    els.numberInput.value = '';
    els.errorBox.hidden = true;
    els.errorText.textContent = '';
    els.scopeNote.hidden = false;
    els.numberInput.setAttribute('aria-invalid', 'false');
    renderIdle();
    els.numberInput.focus();
  }

  function loadExample(key) {
    const item = EXAMPLES[key];
    if (!item) return;
    els.numberInput.value = item.raw;
    els.sourceBase.value = String(item.source);
    els.targetBase.value = String(item.target);
    els.precisionInput.value = String(item.precision);
    convertNow();
  }

  function goNext() {
    if (!state.result) return false;
    stopPlayback();
    if (state.index < state.result.steps.length - 1) {
      state.index += 1;
      renderStep();
      return true;
    }
    return false;
  }

  function goPrevious() {
    if (!state.result) return false;
    stopPlayback();
    if (state.index > 0) {
      state.index -= 1;
      renderStep();
      return true;
    }
    return false;
  }

  function goFirst() {
    if (!state.result) return false;
    stopPlayback();
    const moved = state.index !== 0;
    state.index = 0;
    if (moved) renderStep();
    return moved;
  }

  function goLast() {
    if (!state.result) return false;
    stopPlayback();
    const last = state.result.steps.length - 1;
    const moved = state.index !== last;
    state.index = last;
    if (moved) renderStep();
    return moved;
  }

  function resetSteps() {
    if (!state.result) return false;
    stopPlayback();
    const moved = state.index !== 0;
    state.index = 0;
    if (moved) renderStep();
    return moved;
  }

  function jumpToStage(stage) {
    if (!state.result) return false;
    const index = state.result.steps.findIndex((item) => item.stage === stage);
    if (index < 0) return false;
    stopPlayback();
    state.index = index;
    renderStep();
    return true;
  }

  function bindEvents() {
    els.form.addEventListener('submit', (event) => {
      event.preventDefault();
      convertNow();
    });
    [els.sourceBase, els.targetBase].forEach((select) => {
      select.addEventListener('change', () => {
        if (els.numberInput.value.trim() !== '') convertNow();
      });
    });
    els.precisionInput.addEventListener('change', () => {
      if (els.numberInput.value.trim() !== '') convertNow();
    });
    byId('clearButton').addEventListener('click', clearInput);
    els.examples.forEach((button) => {
      button.addEventListener('click', () => loadExample(button.dataset.example));
    });
    els.prevButton.addEventListener('click', goPrevious);
    els.nextButton.addEventListener('click', goNext);
    els.playButton.addEventListener('click', togglePlay);
    els.resetButton.addEventListener('click', resetSteps);
    els.copyResultButton.addEventListener('click', copyCurrentResult);
    els.copyReportButton.addEventListener('click', copyCurrentReport);
    els.exportReportButton.addEventListener('click', exportCurrentReport);
    els.shareButton.addEventListener('click', shareCurrentStep);
    STAGE_ORDER.forEach((stage) => {
      els.pills[stage].addEventListener('click', () => jumpToStage(stage));
    });

    document.addEventListener('keydown', (event) => {
      const target = event.target;
      const tag = target && target.tagName ? target.tagName : '';
      if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag)) return;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        goPrevious();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        goNext();
      } else if (event.key === ' ' || event.code === 'Space') {
        if (target && target.closest && target.closest('button')) return;
        event.preventDefault();
        togglePlay();
      } else if (event.key === 'Home') {
        event.preventDefault();
        goFirst();
      } else if (event.key === 'End') {
        event.preventDefault();
        goLast();
      }
    });
  }

  function restoreFromLocation() {
    const shared = parseShareState(window.location.hash || window.location.search);
    if (!shared) return false;
    els.numberInput.value = shared.input;
    els.sourceBase.value = String(shared.sourceBase);
    els.targetBase.value = String(shared.targetBase);
    els.precisionInput.value = String(shared.precision);
    if (!convertNow()) return false;
    if (shared.step > 1 && state.result) {
      state.index = Math.min(shared.step - 1, state.result.steps.length - 1);
      renderStep();
      setActionStatus(`已从分享链接恢复到第 ${state.index + 1} / ${state.result.steps.length} 步。`, 'info');
    }
    return true;
  }

  function init() {
    populateBases();
    bindEvents();
    if (!restoreFromLocation()) loadExample('binary_fraction');
  }

  // Small public hook for browser-console inspection and automated checks.
  window.RadixDemo = Object.freeze({
    loadExample,
    convertNow,
    clearInput,
    goNext,
    goPrevious,
    goFirst,
    goLast,
    resetSteps,
    togglePlay,
    jumpToStage,
    copyCurrentResult,
    copyCurrentReport,
    exportCurrentReport,
    shareCurrentStep,
    getState() {
      return {
        index: state.index,
        playing: state.playing,
        result: state.result ? state.result.result : null,
        displayResult: state.result ? state.result.displayResult : null,
        totalSteps: state.result ? state.result.steps.length : 0,
        status: els.actionStatus ? els.actionStatus.textContent : '',
      };
    },
  });

  init();
})();

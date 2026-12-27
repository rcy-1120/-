/*
 * Radix Report 2.0 - Markdown export and shareable-link helpers.
 * Pure functions shared by the browser app and Node tests; no DOM access.
 */
(function (root, factory) {
  const core = root.RadixCore || (typeof require === 'function' ? require('./core.js') : null);
  const api = factory(core);
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else {
    root.RadixReport = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (core) {
  'use strict';

  const REPORT_VERSION = '2.0';
  const SHARE_VERSION = '1';

  function formatFraction(value) {
    if (!core || typeof core.formatFraction !== 'function') {
      throw new Error('RadixCore.formatFraction is required');
    }
    return core.formatFraction(value);
  }

  function escapeTable(text) {
    return String(text).trim().replace(/\s+/g, ' ').replace(/\|/g, '\\|');
  }

  function reportFileName(result) {
    return `radix-report-${result.normalizedInput.replace(/[^0-9A-Fa-f.+-]/g, '_')}-${result.sourceBase}to${result.targetBase}.md`;
  }

  function toMarkdown(result) {
    if (!result) throw new Error('a conversion result is required');
    const summary = result.verificationSteps[result.verificationSteps.length - 1];
    const status = result.truncated
      ? '≈ 近似结果（达到精度上限后截断）'
      : '✓ 精确结果';
    const lines = [
      '# 进位制转换演算报告',
      '',
      `> 由 Radix Lab Web ${REPORT_VERSION} 自动生成 · 全过程使用精确有理数演算`,
      '',
      '## 结果摘要',
      '',
      '| 项目 | 内容 |',
      '| --- | --- |',
      `| 原始输入 | \`${escapeTable(result.rawInput)}\` |`,
      `| 规范化输入 | \`${escapeTable(result.normalizedInput)}\` |`,
      `| 转换方向 | ${result.sourceBase} 进制 → ${result.targetBase} 进制 |`,
      `| 小数位数上限 | ${result.maxPrecision} 位 |`,
      `| 转换结果 | **\`${escapeTable(result.displayResult)}\`** |`,
      `| 结果性质 | ${status} |`,
      `| 位数统计 | 整数 ${result.integerDigits.length} 位 · 小数 ${result.fractionalDigits.length} 位 |`,
      `| 总步数 | ${result.steps.length} 步 |`,
      `| 按权展开值 | ${formatFraction(summary.meta.total)} |`,
      `| 与原数差值 | ${formatFraction(summary.meta.difference)} |`,
      '',
    ];
    if (result.truncated) {
      lines.push(
        '> **近似提示**：小数部分在达到上限后仍有剩余，因此结果是截断近似值，不是四舍五入，也不应当作精确值。',
        ''
      );
    }
    lines.push('## 分步演算', '');
    const groups = [
      ['整数部分 · 除基取余', result.integerSteps],
      ['小数部分 · 乘基取整', result.fractionSteps],
      ['按权展开 · 验算', result.verificationSteps],
    ];
    let serial = 1;
    groups.forEach(([heading, group]) => {
      lines.push(`### ${heading}（${group.length} 步）`, '');
      if (group.length === 0) {
        lines.push('本题没有这一类步骤。', '');
        return;
      }
      group.forEach((step) => {
        lines.push(
          `${serial}. **${step.title}**`,
          '',
          `   \`${step.expression}\``,
          '',
          `   ${step.explanation}`,
          ''
        );
        serial += 1;
      });
    });
    lines.push(
      '## 验算结论',
      '',
      summary.explanation,
      '',
      '---',
      '',
      '本报告由程序依据精确演算结果生成，适合课堂展示、错题复盘与学习存档。',
      ''
    );
    return lines.join('\n');
  }

  function buildShareQuery(result, index) {
    if (!result) throw new Error('a conversion result is required');
    const params = new URLSearchParams();
    params.set('radix', SHARE_VERSION);
    params.set('input', result.normalizedInput);
    params.set('from', String(result.sourceBase));
    params.set('to', String(result.targetBase));
    params.set('precision', String(result.maxPrecision));
    params.set('step', String(Math.max(0, Number.isFinite(index) ? Math.trunc(index) : 0) + 1));
    return params.toString();
  }

  function buildShareUrl(href, result, index) {
    const url = new URL(String(href));
    url.hash = buildShareQuery(result, index);
    return url.toString();
  }

  function boundedInt(value, min, max) {
    if (!/^\d+$/.test(String(value))) return null;
    const number = Number(value);
    if (!Number.isSafeInteger(number) || number < min || number > max) return null;
    return number;
  }

  function parseShareState(value) {
    let source = String(value || '').trim();
    if (!source) return null;
    if (/^[a-z][a-z0-9+.-]*:\/\//i.test(source)) {
      try {
        const url = new URL(source);
        source = url.hash ? url.hash.slice(1) : url.search.slice(1);
      } catch (_error) {
        return null;
      }
    }
    source = source.replace(/^[#?]+/, '');
    const params = new URLSearchParams(source);
    if (params.get('radix') !== SHARE_VERSION) return null;
    const input = params.get('input');
    const sourceBase = boundedInt(params.get('from'), 2, 16);
    const targetBase = boundedInt(params.get('to'), 2, 16);
    const precision = boundedInt(params.get('precision'), 1, 20);
    const step = boundedInt(params.get('step') || '1', 1, 100000);
    if (input === null || input.trim() === '' || sourceBase === null || targetBase === null || precision === null || step === null) {
      return null;
    }
    return { input, sourceBase, targetBase, precision, step };
  }

  return {
    REPORT_VERSION,
    SHARE_VERSION,
    reportFileName,
    toMarkdown,
    buildShareQuery,
    buildShareUrl,
    parseShareState,
  };
});

const assert = require('node:assert/strict');
const core = require('../core.js');
const report = require('../report.js');

let passed = 0;
function test(name, fn) {
  try {
    fn();
    passed += 1;
    console.log(`ok ${passed} - ${name}`);
  } catch (error) {
    console.error(`FAIL - ${name}`);
    throw error;
  }
}

test('Markdown report includes summary and every step for an exact conversion', () => {
  const result = core.convert('10.5', 10, 2, 12);
  const markdown = report.toMarkdown(result);
  assert.match(markdown, /^# 进位制转换演算报告/);
  assert.match(markdown, /\*\*`1010\.1`\*\*/);
  assert.match(markdown, /✓ 精确结果/);
  assert.match(markdown, /总步数 \| 11 步/);
  assert.match(markdown, /按权展开值 \| 10\.5/);
  assert.doesNotMatch(markdown, /近似提示/);
  for (const step of result.steps) {
    assert.ok(markdown.includes(step.expression), `missing expression: ${step.expression}`);
    assert.ok(markdown.includes(step.explanation), `missing explanation: ${step.title}`);
  }
  const numbered = markdown.match(/^\d+\. \*\*/gm) || [];
  assert.equal(numbered.length, result.steps.length);
});

test('truncated report keeps the approximation warning and exact difference', () => {
  const result = core.convert('0.1', 10, 2, 8);
  const markdown = report.toMarkdown(result);
  assert.match(markdown, /\*\*`≈ 0\.00011001`\*\*/);
  assert.match(markdown, /近似提示/);
  assert.match(markdown, /不是四舍五入/);
  assert.match(markdown, /与原数差值 \| 0\.00234375/);
  assert.match(markdown, /小数位数上限 \| 8 位/);
  assert.match(markdown, /整数 1 位 · 小数 8 位/);
});

test('negative conversion reports preserve sign and verification wording', () => {
  const result = core.convert('-A.8', 16, 2, 12);
  const markdown = report.toMarkdown(result);
  assert.match(markdown, /\*\*`-1010\.1`\*\*/);
  assert.match(markdown, /结果已保留负号/);
  assert.match(markdown, /规范化输入 \| `-A\.8`/);
});

test('share link round-trips input, bases, precision and current step', () => {
  const result = core.convert('-10.5', 10, 2, 12);
  const url = report.buildShareUrl('https://example.test/web/index.html?lang=zh#old', result, 6);
  assert.match(url, /^https:\/\/example\.test\/web\/index\.html\?lang=zh#radix=1&/);
  assert.ok(url.includes('input=-10.5'));
  assert.ok(url.includes('from=10'));
  assert.ok(url.includes('to=2'));
  assert.ok(url.includes('precision=12'));
  assert.ok(url.includes('step=7'));
  const parsed = report.parseShareState(url);
  assert.deepEqual(parsed, {
    input: '-10.5',
    sourceBase: 10,
    targetBase: 2,
    precision: 12,
    step: 7,
  });
  const restored = core.convert(parsed.input, parsed.sourceBase, parsed.targetBase, parsed.precision);
  assert.equal(restored.result, result.result);
  assert.equal(restored.steps.length, 11);
});

test('share parser reads fragments, queries and rejects malformed states', () => {
  assert.deepEqual(
    report.parseShareState('?radix=1&input=A.8&from=16&to=2&precision=12&step=3'),
    { input: 'A.8', sourceBase: 16, targetBase: 2, precision: 12, step: 3 }
  );
  assert.deepEqual(
    report.parseShareState('#radix=1&input=0.1&from=10&to=2&precision=8'),
    { input: '0.1', sourceBase: 10, targetBase: 2, precision: 8, step: 1 }
  );
  const invalid = [
    '',
    '#anchor',
    '#radix=2&input=10&from=10&to=2&precision=12&step=1',
    '#radix=1&input=&from=10&to=2&precision=12&step=1',
    '#radix=1&input=10&from=1&to=2&precision=12&step=1',
    '#radix=1&input=10&from=10&to=17&precision=12&step=1',
    '#radix=1&input=10&from=10&to=2&precision=0&step=1',
    '#radix=1&input=10&from=10&to=2&precision=12&step=abc',
    'not a url at all',
  ];
  for (const value of invalid) {
    assert.equal(report.parseShareState(value), null, `should reject: ${value}`);
  }
});

test('report filename is deterministic and path-safe', () => {
  const result = core.convert('A.8', 16, 2, 12);
  assert.equal(report.reportFileName(result), 'radix-report-A.8-16to2.md');
  const odd = { ...result, normalizedInput: '../bad/input:?' };
  assert.doesNotMatch(report.reportFileName(odd), /[/\\:]/);
});

console.log(`${passed} tests passed`);

const assert = require('node:assert/strict');
const core = require('../core.js');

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

function fracEq(value, n, d = 1n) {
  const bn = typeof n === 'bigint' ? n : BigInt(n);
  const bd = typeof d === 'bigint' ? d : BigInt(d);
  assert.equal(value.n * bd, bn * value.d, `expected ${value.n}/${value.d} == ${n}/${d}`);
}

test('formatFraction handles finite decimals and repeating rationals', () => {
  assert.equal(core.formatFraction(core.Frac.fromInt(0n)), '0');
  assert.equal(core.formatFraction(new core.Frac(21n, 2n)), '10.5');
  assert.equal(core.formatFraction(new core.Frac(-5n, 2n)), '-2.5');
  assert.equal(core.formatFraction(new core.Frac(1n, 3n)), '1/3');
});

test('10 decimal to binary reverses remainders', () => {
  const r = core.convert('10', 10, 2);
  assert.equal(r.result, '1010');
  assert.deepEqual(r.integerDigits, ['1', '0', '1', '0']);
  assert.deepEqual(r.integerSteps.map((s) => s.meta.remainder), [0, 1, 0, 1]);
  assert.equal(r.integerSteps[0].expression, '10 ÷ 2 = 5 …… 余 0');
  assert.equal(r.truncated, false);
  assert.equal(r.fractionSteps.length, 0);
  assert.equal(r.verificationSteps.at(-1).kind, 'verify_sum');
  assert.equal(r.verificationSteps.at(-1).meta.exact, true);
  fracEq(r.verificationSteps.at(-1).meta.total, 10);
});

test('10.5 decimal to binary produces 11 replayable steps', () => {
  const r = core.convert('10.5', 10, 2);
  assert.equal(r.result, '1010.1');
  assert.equal(r.steps.length, 11);
  assert.equal(r.fractionSteps.length, 1);
  assert.equal(r.fractionSteps[0].expression, '0.5 × 2 = 1 → 取整 1，余下 0');
  assert.equal(r.fractionSteps[0].meta.product.n, 1n);
  assert.equal(r.verificationSteps.length, 6);
  fracEq(r.verificationSteps.at(-1).meta.total, 21, 2);
  assert.equal(r.verificationSteps.at(-1).meta.difference.n, 0n);
});

test('255 decimal to hex uses uppercase A-F note', () => {
  const r = core.convert('255', 10, 16);
  assert.equal(r.result, 'FF');
  assert.equal(r.integerSteps[0].expression, '255 ÷ 16 = 15 …… 余 15（F）');
  fracEq(r.verificationSteps.at(-1).meta.total, 255);
});

test('hex fraction to binary stays exact', () => {
  const r = core.convert('a.8', 16, 2);
  assert.equal(r.result, '1010.1');
  assert.equal(r.normalizedInput, 'A.8');
  assert.equal(r.truncated, false);
  fracEq(r.verificationSteps.at(-1).meta.total, 21, 2);
});

test('hex fraction digit 15 is annotated as F', () => {
  const r = core.convert('0.9375', 10, 16);
  assert.equal(r.result, '0.F');
  assert.equal(r.fractionSteps[0].expression, '0.9375 × 16 = 15 → 取整 15（F），余下 0');
});

test('zero gets an explicit integer_zero step', () => {
  const r = core.convert('0', 10, 16);
  assert.equal(r.result, '0');
  assert.equal(r.integerSteps.length, 1);
  assert.equal(r.integerSteps[0].kind, 'integer_zero');
  assert.equal(r.fractionSteps.length, 0);
  assert.equal(r.verificationSteps.at(-1).meta.total.n, 0n);
});

test('non-terminating fraction is marked truncated with exact difference', () => {
  const r = core.convert('0.1', 10, 2, 8);
  assert.equal(r.result, '0.00011001');
  assert.equal(r.displayResult, '≈ 0.00011001');
  assert.equal(r.truncated, true);
  assert.equal(r.fractionalDigits.length, 8);
  const summary = r.verificationSteps.at(-1);
  assert.equal(summary.meta.exact, false);
  fracEq(summary.meta.difference, 3, 1280);
  assert.match(summary.explanation, /截断/);
});

test('negative values keep sign and verify magnitude', () => {
  const r = core.convert('-10.5', 10, 2);
  assert.equal(r.result, '-1010.1');
  assert.equal(r.isNegative, true);
  fracEq(r.verificationSteps.at(-1).meta.total, 21, 2);
  assert.match(r.verificationSteps.at(-1).explanation, /负号/);
});

test('normalization handles whitespace, plus, leading zeros and -0', () => {
  const r = core.convert('  +00010.5000  ', 10, 10);
  assert.equal(r.result, '10.5');
  assert.equal(r.normalizedInput, '10.5');
  assert.equal(core.convert('-0.000', 10, 2).result, '0');
  assert.equal(core.convert('.5', 10, 2).result, '0.1');
  assert.equal(core.convert('10.', 10, 2).result, '1010');
});

test('precision bounds 1 and 20 work', () => {
  const one = core.convert('0.1', 10, 2, 1);
  assert.equal(one.result, '0.0');
  assert.equal(one.displayResult, '≈ 0.0');
  assert.equal(one.truncated, true);
  const twenty = core.convert('0.1', 10, 2, 20);
  assert.equal(twenty.fractionalDigits.length, 20);
  assert.equal(twenty.verificationSteps.length, 22);
});

test('invalid inputs throw stable error codes', () => {
  const cases = [
    ['', 'EMPTY_INPUT', 10, 2, 12],
    ['102', 'INVALID_DIGIT', 2, 10, 12],
    ['G', 'INVALID_CHARACTER', 16, 2, 12],
    ['1.2.3', 'MULTIPLE_POINTS', 10, 2, 12],
    ['1-0', 'INVALID_SIGN_POSITION', 10, 2, 12],
    ['1'.repeat(33), 'TOO_MANY_DIGITS', 2, 10, 12],
    ['10', 'BASE_OUT_OF_RANGE', 1, 2, 12],
    ['10', 'BASE_OUT_OF_RANGE', 10, 17, 12],
    ['10', 'PRECISION_OUT_OF_RANGE', 10, 2, 0],
    ['10', 'PRECISION_OUT_OF_RANGE', 10, 2, 21],
  ];
  for (const [raw, code, source, target, precision] of cases) {
    assert.throws(() => core.convert(raw, source, target, precision), (e) => e instanceof core.ConversionError && e.code === code, `${raw}/${code}`);
  }
});

test('all base pairs pass independent round-trip checks', () => {
  const digits = '0123456789ABCDEF';
  function evalInBase(text, base) {
    let sign = 1n;
    if (text.startsWith('-')) { sign = -1n; text = text.slice(1); }
    const [ip, fp = ''] = text.split('.');
    let iv = 0n; for (const ch of (ip || '0')) iv = iv * BigInt(base) + BigInt(digits.indexOf(ch));
    let fn = 0n; for (const ch of fp) fn = fn * BigInt(base) + BigInt(digits.indexOf(ch));
    return new core.Frac(sign * (iv * (BigInt(base) ** BigInt(fp.length)) + fn), BigInt(base) ** BigInt(fp.length));
  }
  let checks = 0;
  const values = [0n, 1n, 2n, 7n, 16n, 21n, 37n, 255n];
  for (let s = 2; s <= 16; s++) {
    for (const v of values) {
      let n = v, raw = '';
      if (n === 0n) raw = '0';
      else { while (n > 0n) { raw = digits[Number(n % BigInt(s))] + raw; n /= BigInt(s); } }
      for (let t = 2; t <= 16; t++) {
        const r = core.convert(raw, s, t);
        assert.ok(evalInBase(r.result, t).equals(new core.Frac(v, 1n)), `${raw} ${s}->${t}`);
        checks++;
      }
    }
  }
  assert.equal(checks, 15 * 8 * 15);
});

test('fraction round-trip all base pairs stays within truncation bound', () => {
  const digits = '0123456789ABCDEF';
  function evalInBase(text, base) {
    const [ip, fp = ''] = text.split('.');
    let iv = 0n; for (const ch of (ip || '0')) iv = iv * BigInt(base) + BigInt(digits.indexOf(ch));
    let fn = 0n; for (const ch of fp) fn = fn * BigInt(base) + BigInt(digits.indexOf(ch));
    return new core.Frac(iv * (BigInt(base) ** BigInt(fp.length)) + fn, BigInt(base) ** BigInt(fp.length));
  }
  for (let s = 2; s <= 16; s++) {
    const original = evalInBase('1.1', s);
    for (let t = 2; t <= 16; t++) {
      const r = core.convert('1.1', s, t, 20);
      const actual = evalInBase(r.result, t);
      const diff = actual.sub(original).abs();
      if (r.truncated) assert.ok(diff.lt(new core.Frac(1n, BigInt(t) ** 20n)), `${s}->${t}`);
      else assert.ok(actual.equals(original), `${s}->${t}`);
    }
  }
});

console.log(`\n${passed} tests passed`);

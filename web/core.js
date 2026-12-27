/* Pure radix-conversion core for the web demonstrator.
 * Works in browsers (window.RadixCore) and Node (module.exports).
 * All arithmetic is exact: BigInt integers + normalized rational numbers.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.RadixCore = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const DIGITS = '0123456789ABCDEF';
  const MIN_BASE = 2;
  const MAX_BASE = 16;
  const MAX_INPUT_DIGITS = 32;
  const MIN_PRECISION = 1;
  const MAX_PRECISION_LIMIT = 20;
  const DEFAULT_PRECISION = 12;

  const absBig = (n) => (n < 0n ? -n : n);

  function gcd(a, b) {
    a = absBig(a);
    b = absBig(b);
    while (b !== 0n) {
      const t = a % b;
      a = b;
      b = t;
    }
    return a;
  }

  class Frac {
    constructor(n, d = 1n) {
      n = typeof n === 'bigint' ? n : BigInt(n);
      d = typeof d === 'bigint' ? d : BigInt(d);
      if (d === 0n) throw new RangeError('Denominator cannot be zero.');
      if (d < 0n) {
        n = -n;
        d = -d;
      }
      const g = gcd(n, d) || 1n;
      this.n = n / g;
      this.d = d / g;
    }

    static fromInt(value) {
      return new Frac(typeof value === 'bigint' ? value : BigInt(value), 1n);
    }

    add(other) {
      other = asFrac(other);
      return new Frac(this.n * other.d + other.n * this.d, this.d * other.d);
    }

    sub(other) {
      other = asFrac(other);
      return new Frac(this.n * other.d - other.n * this.d, this.d * other.d);
    }

    mul(other) {
      other = asFrac(other);
      return new Frac(this.n * other.n, this.d * other.d);
    }

    abs() {
      return new Frac(absBig(this.n), this.d);
    }

    isZero() {
      return this.n === 0n;
    }

    equals(other) {
      other = asFrac(other);
      return this.n === other.n && this.d === other.d;
    }

    compare(other) {
      other = asFrac(other);
      const left = this.n * other.d;
      const right = other.n * this.d;
      return left < right ? -1 : left > right ? 1 : 0;
    }

    lt(other) {
      return this.compare(other) < 0;
    }
  }

  function asFrac(value) {
    return value instanceof Frac
      ? value
      : Frac.fromInt(typeof value === 'bigint' ? value : BigInt(value));
  }

  class ConversionError extends Error {
    constructor(code, message, field = 'input') {
      super(message);
      this.name = 'ConversionError';
      this.code = code;
      this.message = message;
      this.field = field;
    }
  }

  function checkBase(base, field) {
    const label = { source_base: '源进制', target_base: '目标进制' }[field] || '进制';
    if (typeof base !== 'number' || !Number.isInteger(base) || base < MIN_BASE || base > MAX_BASE) {
      throw new ConversionError(
        'BASE_OUT_OF_RANGE',
        `${label}必须是 ${MIN_BASE} 到 ${MAX_BASE} 之间的整数。`,
        field
      );
    }
    return base;
  }

  function checkPrecision(maxPrecision) {
    if (
      typeof maxPrecision !== 'number' ||
      !Number.isInteger(maxPrecision) ||
      maxPrecision < MIN_PRECISION ||
      maxPrecision > MAX_PRECISION_LIMIT
    ) {
      throw new ConversionError(
        'PRECISION_OUT_OF_RANGE',
        `最大小数位数必须是 ${MIN_PRECISION} 到 ${MAX_PRECISION_LIMIT} 之间的整数。`,
        'max_precision'
      );
    }
    return maxPrecision;
  }

  /** Format exact rational: finite decimal if possible, else a/b. */
  function formatFraction(value) {
    value = asFrac(value);
    if (value.isZero()) return '0';
    const sign = value.n < 0n ? '-' : '';
    const numerator = absBig(value.n);
    const denominator = value.d;
    if (denominator === 1n) return sign + numerator.toString();

    let rest = denominator;
    let twos = 0;
    let fives = 0;
    while (rest % 2n === 0n) {
      rest /= 2n;
      twos += 1;
    }
    while (rest % 5n === 0n) {
      rest /= 5n;
      fives += 1;
    }
    if (rest !== 1n) return `${sign}${numerator}/${denominator}`;

    const places = Math.max(twos, fives);
    const scale = 10n ** BigInt(places);
    const scaled = numerator * (scale / denominator);
    const text = scaled.toString().padStart(places + 1, '0');
    const integerPart = text.slice(0, text.length - places);
    const fractionPart = text.slice(-places).replace(/0+$/, '');
    return fractionPart ? `${sign}${integerPart}.${fractionPart}` : sign + integerPart;
  }

  function parseNumber(raw, base) {
    base = checkBase(base, 'source_base');
    if (typeof raw !== 'string') {
      throw new ConversionError('INVALID_INPUT', '输入必须是文本。', 'input');
    }

    const original = raw;
    let text = raw.trim().toUpperCase();
    if (!text) throw new ConversionError('EMPTY_INPUT', '请输入要转换的数。', 'input');

    let isNegative = false;
    if (text[0] === '+' || text[0] === '-') {
      isNegative = text[0] === '-';
      text = text.slice(1);
      if (!text) throw new ConversionError('EMPTY_INPUT', '符号后面还需要数字。', 'input');
    }

    for (const char of text) {
      if (char === '+' || char === '-') {
        throw new ConversionError(
          'INVALID_SIGN_POSITION',
          '正负号只能出现在最前面，且只能有一个。',
          'input'
        );
      }
    }

    if ((text.match(/\./g) || []).length > 1) {
      throw new ConversionError('MULTIPLE_POINTS', '小数点最多只能出现一次。', 'input');
    }

    for (const char of text) {
      if (char !== '.' && !DIGITS.includes(char)) {
        throw new ConversionError(
          'INVALID_CHARACTER',
          '只能输入数字 0–9、字母 A–F、一个小数点和可选的前置正负号。',
          'input'
        );
      }
    }

    const digitsOnly = text.replace(/\./g, '');
    if (!digitsOnly) throw new ConversionError('EMPTY_INPUT', '请输入至少一位数字。', 'input');
    if (digitsOnly.length > MAX_INPUT_DIGITS) {
      throw new ConversionError(
        'TOO_MANY_DIGITS',
        `输入的数字位数不能超过 ${MAX_INPUT_DIGITS} 位（不含小数点与符号）。`,
        'input'
      );
    }

    const dot = text.indexOf('.');
    let integerText = dot >= 0 ? text.slice(0, dot) : text;
    const fractionalText = dot >= 0 ? text.slice(dot + 1) : '';
    integerText = integerText || '0';

    for (const char of digitsOnly) {
      if (DIGITS.indexOf(char) >= base) {
        throw new ConversionError(
          'INVALID_DIGIT',
          `数字“${char}”在 ${base} 进制中无效；该进制可用的最大数字是 ${DIGITS[base - 1]}。`,
          'input'
        );
      }
    }

    let integerValue = 0n;
    for (const char of integerText) {
      integerValue = integerValue * BigInt(base) + BigInt(DIGITS.indexOf(char));
    }

    let fraction = new Frac(0n, 1n);
    if (fractionalText.length > 0) {
      let numerator = 0n;
      for (const char of fractionalText) {
        numerator = numerator * BigInt(base) + BigInt(DIGITS.indexOf(char));
      }
      fraction = new Frac(numerator, BigInt(base) ** BigInt(fractionalText.length));
    }

    const normalizedInteger = integerText.split('').map((c) => DIGITS.indexOf(c));
    while (normalizedInteger.length > 1 && normalizedInteger[0] === 0) normalizedInteger.shift();
    const normalizedFraction = fractionalText.split('').map((c) => DIGITS.indexOf(c));
    while (normalizedFraction.length && normalizedFraction.at(-1) === 0) normalizedFraction.pop();

    if (integerValue === 0n && fraction.isZero()) isNegative = false;

    const canonical =
      (isNegative ? '-' : '') +
      normalizedInteger.map((d) => DIGITS[d]).join('') +
      (normalizedFraction.length ? '.' + normalizedFraction.map((d) => DIGITS[d]).join('') : '');
    const magnitude = Frac.fromInt(integerValue).add(fraction);

    return {
      rawInput: original,
      canonical,
      isNegative,
      integerValue,
      fraction,
      magnitude,
    };
  }

  function integerSteps(integerValue, targetBase) {
    if (integerValue === 0n) {
      const step = {
        kind: 'integer_zero',
        stage: 'integer',
        title: '整数部分为 0',
        expression: '整数部分 0 → 直接写作 0',
        explanation: '整数部分为 0，不需要继续除基，直接记为 0。',
        meta: { digit: '0', digitValue: 0, power: 0 },
      };
      return { steps: [step], digits: ['0'] };
    }

    const steps = [];
    const remainders = [];
    let current = integerValue;
    let power = 0;
    while (current > 0n) {
      const quotient = current / BigInt(targetBase);
      const remainder = current % BigInt(targetBase);
      const digit = DIGITS[Number(remainder)];
      const digitNote = remainder >= 10n ? `（${digit}）` : '';
      steps.push({
        kind: 'integer_division',
        stage: 'integer',
        title: `第 ${power + 1} 次除基`,
        expression: `${current} ÷ ${targetBase} = ${quotient} …… 余 ${remainder}${digitNote}`,
        explanation: `余数 ${remainder}（数字 ${digit}）是整数部分从低到高的第 ${power + 1} 位，对应位权 ${targetBase}^${power}。全部除完后，余数要从下往上读取。`,
        meta: {
          dividend: current,
          divisor: targetBase,
          quotient,
          remainder: Number(remainder),
          digit,
          digitValue: Number(remainder),
          power,
        },
      });
      remainders.push(digit);
      current = quotient;
      power += 1;
    }
    return { steps, digits: remainders.reverse() };
  }

  function fractionSteps(fraction, targetBase, maxPrecision) {
    const steps = [];
    const digits = [];
    let current = fraction;
    let position = 0;

    while (!current.isZero() && position < maxPrecision) {
      const before = current;
      const product = before.mul(Frac.fromInt(targetBase));
      const integerPart = product.n / product.d;
      const digit = DIGITS[Number(integerPart)];
      const nextFraction = product.sub(Frac.fromInt(integerPart));
      position += 1;
      const reachedLimit = position === maxPrecision && !nextFraction.isZero();
      const digitNote = integerPart >= 10n ? `（${digit}）` : '';
      let explanation;
      if (nextFraction.isZero()) {
        explanation = `取整数部分 ${integerPart}（记作 ${digit}）作为小数点后第 ${position} 位；余下的小数部分为 0，小数部分到此结束。`;
      } else if (reachedLimit) {
        explanation = `取整数部分 ${integerPart}（记作 ${digit}）作为小数点后第 ${position} 位；已达到最大精度 ${maxPrecision} 位，余下的小数部分不为 0，结果在此截断。`;
      } else {
        explanation = `取整数部分 ${integerPart}（记作 ${digit}）作为小数点后第 ${position} 位；余下的小数部分继续乘 ${targetBase}。`;
      }
      steps.push({
        kind: 'fraction_multiply',
        stage: 'fraction',
        title: `小数点后第 ${position} 位`,
        expression: `${formatFraction(before)} × ${targetBase} = ${formatFraction(product)} → 取整 ${integerPart}${digitNote}，余下 ${formatFraction(nextFraction)}`,
        explanation,
        meta: {
          before,
          product,
          digitValue: Number(integerPart),
          digit,
          nextFraction,
          position,
          reachedLimit,
        },
      });
      digits.push(digit);
      current = nextFraction;
    }

    return { steps, digits, remainingFraction: current, truncated: !current.isZero() };
  }

  function verificationSteps(integerDigits, fractionalDigits, targetBase, magnitude, isNegative, truncated) {
    const steps = [];
    let accumulated = new Frac(0n, 1n);
    let serial = 0;

    integerDigits.forEach((digit, index) => {
      const exponent = integerDigits.length - 1 - index;
      const value = Frac.fromInt(BigInt(DIGITS.indexOf(digit)) * BigInt(targetBase) ** BigInt(exponent));
      accumulated = accumulated.add(value);
      serial += 1;
      steps.push({
        kind: 'verify_term',
        stage: 'verify',
        title: `位权项 ${serial}`,
        expression: `${digit} × ${targetBase}^${exponent} = ${formatFraction(value)}`,
        explanation: `整数部分第 ${index + 1} 位是 ${digit}，位权为 ${targetBase}^${exponent}，这一位的贡献是 ${formatFraction(value)}。`,
        meta: {
          digit,
          digitValue: DIGITS.indexOf(digit),
          exponent,
          value,
          accumulated,
          part: 'integer',
        },
      });
    });

    fractionalDigits.forEach((digit, index) => {
      const exponent = -(index + 1);
      const value = new Frac(BigInt(DIGITS.indexOf(digit)), BigInt(targetBase) ** BigInt(index + 1));
      accumulated = accumulated.add(value);
      serial += 1;
      steps.push({
        kind: 'verify_term',
        stage: 'verify',
        title: `位权项 ${serial}`,
        expression: `${digit} × ${targetBase}^${exponent} = ${formatFraction(value)}`,
        explanation: `小数部分第 ${index + 1} 位是 ${digit}，位权为 ${targetBase}^${exponent}，这一位的贡献是 ${formatFraction(value)}。`,
        meta: {
          digit,
          digitValue: DIGITS.indexOf(digit),
          exponent,
          value,
          accumulated,
          part: 'fraction',
        },
      });
    });

    const total = steps.reduce((sum, step) => sum.add(step.meta.value), new Frac(0n, 1n));
    const difference = magnitude.sub(total).abs();
    const exact = !truncated;
    const expression = `${steps.map((step) => formatFraction(step.meta.value)).join(' + ')} = ${formatFraction(total)}`;
    let explanation;
    if (truncated) {
      explanation = `按权展开得到 ${formatFraction(total)}，与原数绝对值 ${formatFraction(magnitude)} 相差 ${formatFraction(difference)}；因为小数位数达到上限，当前结果被截断，只是近似值。`;
    } else {
      explanation = `所有位权项相加得到 ${formatFraction(total)}，与原数绝对值 ${formatFraction(magnitude)} 一致，验算通过。`;
    }
    if (isNegative) explanation += '原数为负，转换结果已保留负号。';

    steps.push({
      kind: 'verify_sum',
      stage: 'verify',
      title: '求和验算',
      expression,
      explanation,
      meta: {
        total,
        originalMagnitude: magnitude,
        difference,
        exact,
        truncated,
      },
    });
    return steps;
  }

  function convert(raw, sourceBase, targetBase, maxPrecision = DEFAULT_PRECISION) {
    sourceBase = checkBase(sourceBase, 'source_base');
    targetBase = checkBase(targetBase, 'target_base');
    maxPrecision = checkPrecision(maxPrecision);
    const parsed = parseNumber(raw, sourceBase);

    const integerPart = integerSteps(parsed.integerValue, targetBase);
    let fractionalPart;
    if (parsed.fraction.isZero()) {
      fractionalPart = { steps: [], digits: [], remainingFraction: new Frac(0n, 1n), truncated: false };
    } else {
      fractionalPart = fractionSteps(parsed.fraction, targetBase, maxPrecision);
    }

    let resultText = integerPart.digits.join('');
    if (fractionalPart.digits.length) resultText += '.' + fractionalPart.digits.join('');
    if (parsed.isNegative) resultText = '-' + resultText;

    const verifySteps = verificationSteps(
      integerPart.digits,
      fractionalPart.digits,
      targetBase,
      parsed.magnitude,
      parsed.isNegative,
      fractionalPart.truncated
    );
    const steps = integerPart.steps.concat(fractionalPart.steps, verifySteps);
    const displayResult = (fractionalPart.truncated ? '≈ ' : '') + resultText;

    return {
      rawInput: parsed.rawInput,
      normalizedInput: parsed.canonical,
      sourceBase,
      targetBase,
      maxPrecision,
      isNegative: parsed.isNegative,
      integerDigits: integerPart.digits,
      fractionalDigits: fractionalPart.digits,
      integerSteps: integerPart.steps,
      fractionSteps: fractionalPart.steps,
      verificationSteps: verifySteps,
      steps,
      truncated: fractionalPart.truncated,
      result: resultText,
      displayResult,
      magnitude: parsed.magnitude,
    };
  }

  return {
    DIGITS,
    MIN_BASE,
    MAX_BASE,
    MAX_INPUT_DIGITS,
    MIN_PRECISION,
    MAX_PRECISION_LIMIT,
    DEFAULT_PRECISION,
    Frac,
    ConversionError,
    formatFraction,
    parseNumber,
    convert,
  };
});

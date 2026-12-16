'use strict';

const FORBIDDEN_KEYS = new Set(['__proto__', 'constructor', 'prototype']);
const MAX_DEPTH = 32;

function isPlainObject(value) {
  if (value === null || typeof value !== 'object') {
    return false;
  }
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function mergeInto(target, source, depth) {
  if (depth > MAX_DEPTH) {
    throw new RangeError('merge depth limit exceeded');
  }
  for (const key of Object.keys(source)) {
    if (FORBIDDEN_KEYS.has(key)) {
      throw new TypeError(`forbidden key: ${key}`);
    }
    const value = source[key];
    if (isPlainObject(value)) {
      const existing = Object.hasOwn(target, key) ? target[key] : undefined;
      const next = isPlainObject(existing) ? existing : {};
      mergeInto(next, value, depth + 1);
      target[key] = next;
    } else {
      target[key] = value;
    }
  }
}

function safeMerge(target, ...sources) {
  for (const source of sources) {
    if (isPlainObject(source)) {
      mergeInto(target, source, 0);
    }
  }
  return target;
}

module.exports = { safeMerge };

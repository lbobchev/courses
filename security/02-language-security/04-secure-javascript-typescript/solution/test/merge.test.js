'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { safeMerge } = require('../src/merge.js');

test.afterEach(() => {
  delete Object.prototype.polluted;
});

test('merge combines nested plain objects', () => {
  const result = safeMerge({ a: { x: 1 }, keep: true }, { a: { y: 2 }, b: 3 });
  assert.deepEqual(result, { a: { x: 1, y: 2 }, keep: true, b: 3 });
});

test('merge accepts several sources', () => {
  assert.deepEqual(safeMerge({}, { a: 1 }, { b: 2 }, { a: 3 }), { a: 3, b: 2 });
});

test('merge rejects a __proto__ key from JSON', () => {
  const payload = JSON.parse('{"__proto__": {"polluted": "yes"}}');
  assert.throws(() => safeMerge({}, payload), TypeError);
  assert.equal({}.polluted, undefined);
});

test('merge rejects a nested constructor.prototype path', () => {
  const payload = JSON.parse('{"constructor": {"prototype": {"polluted": "yes"}}}');
  assert.throws(() => safeMerge({}, payload), TypeError);
  assert.equal({}.polluted, undefined);
});

test('merge rejects a forbidden key at depth', () => {
  const payload = JSON.parse('{"a": {"b": {"__proto__": {"polluted": "yes"}}}}');
  assert.throws(() => safeMerge({}, payload), TypeError);
  assert.equal({}.polluted, undefined);
});

test('merge does not follow inherited properties of the target', () => {
  Object.prototype.polluted = { inner: 1 };
  const result = safeMerge({}, { polluted: { inner: 2 } });
  assert.deepEqual(Object.getOwnPropertyDescriptor(result, 'polluted').value, { inner: 2 });
  assert.equal(Object.prototype.polluted.inner, 1);
});

test('merge stops at a depth limit', () => {
  let deep = {};
  const root = deep;
  for (let i = 0; i < 100; i += 1) {
    deep.n = {};
    deep = deep.n;
  }
  assert.throws(() => safeMerge({}, root), RangeError);
});

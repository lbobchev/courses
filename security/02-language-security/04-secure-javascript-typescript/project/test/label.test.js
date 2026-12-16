'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { isValidLabel } = require('../src/label.js');

test('isValidLabel accepts lowercase words joined by single hyphens', () => {
  for (const ok of ['a', 'abc', 'a-b', 'build-2026-12', 'x1-y2-z3']) {
    assert.equal(isValidLabel(ok), true, ok);
  }
});

test('isValidLabel rejects bad shapes', () => {
  for (const bad of ['', '-a', 'a-', 'a--b', 'A', 'a_b', 'a b', 'a.b', 'é', 42, null, undefined]) {
    assert.equal(isValidLabel(bad), false, String(bad));
  }
});

test('isValidLabel rejects more than 63 characters', () => {
  assert.equal(isValidLabel('a'.repeat(63)), true);
  assert.equal(isValidLabel('a'.repeat(64)), false);
});

test('isValidLabel answers fast for a backtracking attack string', () => {
  const attack = `${'a'.repeat(28)}!`;
  const start = process.hrtime.bigint();
  assert.equal(isValidLabel(attack), false);
  const ms = Number(process.hrtime.bigint() - start) / 1e6;
  assert.ok(ms < 50, `took ${ms} ms`);
});

test('isValidLabel answers fast for a very long input', () => {
  const start = process.hrtime.bigint();
  assert.equal(isValidLabel('a'.repeat(5_000_000)), false);
  const ms = Number(process.hrtime.bigint() - start) / 1e6;
  assert.ok(ms < 50, `took ${ms} ms`);
});

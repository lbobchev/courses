'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { resolveInside } = require('../src/pathguard.js');

function makeTree() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'pathguard-'));
  const base = path.join(root, 'public');
  fs.mkdirSync(path.join(base, 'docs'), { recursive: true });
  fs.writeFileSync(path.join(base, 'docs', 'a.txt'), 'a');
  fs.writeFileSync(path.join(root, 'secret.txt'), 'secret');
  return { root, base };
}

test('resolveInside returns the real path of an existing file', () => {
  const { root, base } = makeTree();
  try {
    assert.equal(resolveInside(base, 'docs/a.txt'), fs.realpathSync(path.join(base, 'docs', 'a.txt')));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside accepts a new file in an existing folder', () => {
  const { root, base } = makeTree();
  try {
    assert.equal(resolveInside(base, 'docs/new.txt'), path.join(fs.realpathSync(base), 'docs', 'new.txt'));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside rejects dot-dot traversal', () => {
  const { root, base } = makeTree();
  try {
    assert.throws(() => resolveInside(base, '../secret.txt'), RangeError);
    assert.throws(() => resolveInside(base, 'docs/../../secret.txt'), RangeError);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside rejects absolute paths and the base itself', () => {
  const { root, base } = makeTree();
  try {
    assert.throws(() => resolveInside(base, path.join(root, 'secret.txt')), RangeError);
    assert.throws(() => resolveInside(base, '.'), RangeError);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside rejects null bytes, empty input, and non-strings', () => {
  const { root, base } = makeTree();
  try {
    assert.throws(() => resolveInside(base, 'docs/a.txt\0.png'), TypeError);
    assert.throws(() => resolveInside(base, ''), TypeError);
    assert.throws(() => resolveInside(base, 42), TypeError);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside rejects a symlink that points outside', () => {
  const { root, base } = makeTree();
  try {
    fs.symlinkSync(root, path.join(base, 'escape'));
    assert.throws(() => resolveInside(base, 'escape/secret.txt'), RangeError);
    fs.symlinkSync(path.join(root, 'secret.txt'), path.join(base, 'link.txt'));
    assert.throws(() => resolveInside(base, 'link.txt'), RangeError);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('resolveInside allows a file name that starts with two dots', () => {
  const { root, base } = makeTree();
  try {
    fs.writeFileSync(path.join(base, '..notes'), 'n');
    assert.equal(resolveInside(base, '..notes'), fs.realpathSync(path.join(base, '..notes')));
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

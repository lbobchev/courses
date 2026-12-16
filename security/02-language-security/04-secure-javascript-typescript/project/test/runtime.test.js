'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

function runNode(args) {
  return spawnSync(process.execPath, args, { encoding: 'utf8' });
}

test('--disable-proto=delete removes the __proto__ accessor', () => {
  const result = runNode(['--disable-proto=delete', '-e', 'console.log(typeof ({}).__proto__)']);
  assert.equal(result.stdout.trim(), 'undefined');
});

test('permission model denies a read outside the allowed folder', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'perm-'));
  try {
    const allowed = path.join(dir, 'allowed');
    fs.mkdirSync(allowed);
    fs.writeFileSync(path.join(allowed, 'ok.txt'), 'ok');
    fs.writeFileSync(path.join(dir, 'denied.txt'), 'no');
    const script = path.join(dir, 'allowed', 'probe.js');
    fs.writeFileSync(
      script,
      `const fs = require('node:fs');
       const dir = ${JSON.stringify(dir)};
       console.log(fs.readFileSync(dir + '/allowed/ok.txt', 'utf8'));
       try { fs.readFileSync(dir + '/denied.txt'); console.log('read'); }
       catch (e) { console.log(e.code); }`
    );
    const result = runNode(['--permission', `--allow-fs-read=${allowed}`, script]);
    assert.equal(result.stdout.trim().split('\n').join(','), 'ok,ERR_ACCESS_DENIED');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test('permission model denies child processes by default', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'perm-'));
  try {
    const script = path.join(dir, 'probe.js');
    fs.writeFileSync(
      script,
      `try { require('node:child_process').execSync('true'); console.log('ran'); }
       catch (e) { console.log(e.code); }`
    );
    const result = runNode(['--permission', `--allow-fs-read=${dir}`, script]);
    assert.equal(result.stdout.trim(), 'ERR_ACCESS_DENIED');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

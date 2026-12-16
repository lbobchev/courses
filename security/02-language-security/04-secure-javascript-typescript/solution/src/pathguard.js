'use strict';

const fs = require('node:fs');
const path = require('node:path');

function resolveInside(baseDir, userPath) {
  if (typeof userPath !== 'string' || userPath.length === 0 || userPath.includes('\0')) {
    throw new TypeError('invalid path');
  }
  if (path.isAbsolute(userPath)) {
    throw new RangeError('absolute paths are not allowed');
  }
  const base = fs.realpathSync(baseDir);
  const candidate = path.resolve(base, userPath);
  let real;
  try {
    real = fs.realpathSync(candidate);
  } catch (err) {
    if (err.code !== 'ENOENT') {
      throw err;
    }
    real = path.join(fs.realpathSync(path.dirname(candidate)), path.basename(candidate));
  }
  const rel = path.relative(base, real);
  if (rel === '' || rel === '..' || rel.startsWith(`..${path.sep}`) || path.isAbsolute(rel)) {
    throw new RangeError('path escapes the base directory');
  }
  return real;
}

module.exports = { resolveInside };

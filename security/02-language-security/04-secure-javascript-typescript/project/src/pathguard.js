'use strict';

const path = require('node:path');

// TODO(5): reject non-strings, empty strings, null bytes and absolute paths.
// Resolve symbolic links with fs.realpathSync and throw a RangeError when the result
// is not inside baseDir. A new file in an existing folder is allowed.
function resolveInside(baseDir, userPath) {
  return path.join(baseDir, userPath);
}

module.exports = { resolveInside };

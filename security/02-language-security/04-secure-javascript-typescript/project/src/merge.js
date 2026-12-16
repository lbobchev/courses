'use strict';

// TODO(1): reject the keys __proto__, constructor and prototype with a TypeError,
// copy only own keys, and stop at a depth limit with a RangeError.
function safeMerge(target, source) {
  for (const key in source) {
    if (typeof source[key] === 'object' && source[key] !== null) {
      if (!target[key]) {
        target[key] = {};
      }
      safeMerge(target[key], source[key]);
    } else {
      target[key] = source[key];
    }
  }
  return target;
}

module.exports = { safeMerge };

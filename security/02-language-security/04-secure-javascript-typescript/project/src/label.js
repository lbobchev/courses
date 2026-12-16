'use strict';

// TODO(6): accept 1 to 63 characters. Allow lowercase letters and digits, with single hyphens
// between the parts. Use a check that runs in linear time. Remove the nested quantifier.
function isValidLabel(value) {
  return /^([a-z0-9]+-?)+$/.test(String(value));
}

module.exports = { isValidLabel };

'use strict';

const MAX_LABEL_LENGTH = 63;
const PART = /^[a-z0-9]+$/;

function isValidLabel(value) {
  if (typeof value !== 'string' || value.length < 1 || value.length > MAX_LABEL_LENGTH) {
    return false;
  }
  return value.split('-').every((part) => PART.test(part));
}

module.exports = { isValidLabel };

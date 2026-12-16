'use strict';

const ALLOWED_PROTOCOLS = new Set(['http:', 'https:', 'mailto:']);

class SafeHtml {
  constructor(value) {
    this.value = value;
  }

  toString() {
    return this.value;
  }
}

// TODO(2): encode & < > " ' and the backtick. Turn null and undefined into ''.
function escapeHtml(value) {
  return String(value);
}

function raw(markup) {
  return new SafeHtml(String(markup));
}

// TODO(3): escape each interpolated value. Keep SafeHtml values as they are.
// Render arrays item by item. Return a SafeHtml.
function html(strings, ...values) {
  let out = strings[0];
  for (let i = 0; i < values.length; i += 1) {
    out += String(values[i]) + strings[i + 1];
  }
  return new SafeHtml(out);
}

// TODO(4): return the text only for the protocols in ALLOWED_PROTOCOLS and for relative links.
// Return '#' for all other input.
function safeUrl(input) {
  return String(input);
}

module.exports = { escapeHtml, raw, html, safeUrl, SafeHtml };

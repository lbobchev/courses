'use strict';

const ESCAPES = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
  '`': '&#96;',
};

const ALLOWED_PROTOCOLS = new Set(['http:', 'https:', 'mailto:']);

class SafeHtml {
  constructor(value) {
    this.value = value;
  }

  toString() {
    return this.value;
  }
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"'`]/g, (ch) => ESCAPES[ch]);
}

function raw(markup) {
  return new SafeHtml(String(markup));
}

function render(value) {
  if (value instanceof SafeHtml) {
    return value.value;
  }
  if (Array.isArray(value)) {
    return value.map(render).join('');
  }
  return escapeHtml(value);
}

function html(strings, ...values) {
  let out = strings[0];
  for (let i = 0; i < values.length; i += 1) {
    out += render(values[i]) + strings[i + 1];
  }
  return new SafeHtml(out);
}

function safeUrl(input) {
  const text = String(input ?? '').trim();
  let url;
  try {
    url = new URL(text, 'https://relative.invalid/');
  } catch {
    return '#';
  }
  if (!ALLOWED_PROTOCOLS.has(url.protocol)) {
    return '#';
  }
  return text;
}

module.exports = { escapeHtml, raw, html, safeUrl, SafeHtml };

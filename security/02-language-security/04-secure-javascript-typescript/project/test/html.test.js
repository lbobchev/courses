'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { escapeHtml, raw, html, safeUrl } = require('../src/html.js');

test('escapeHtml encodes the five dangerous characters and the backtick', () => {
  assert.equal(escapeHtml(`<a href="x" t='y'>&\``), '&lt;a href=&quot;x&quot; t=&#39;y&#39;&gt;&amp;&#96;');
});

test('escapeHtml turns null and undefined into an empty string', () => {
  assert.equal(escapeHtml(null), '');
  assert.equal(escapeHtml(undefined), '');
});

test('html tag escapes interpolated values', () => {
  const name = '<img src=x onerror=alert(1)>';
  assert.equal(String(html`<p>${name}</p>`), '<p>&lt;img src=x onerror=alert(1)&gt;</p>');
});

test('html tag keeps the template text as written', () => {
  assert.equal(String(html`<b>${'ok'}</b>`), '<b>ok</b>');
});

test('html tag escapes a quote that would end an attribute', () => {
  const title = '" onmouseover="alert(1)';
  const out = String(html`<a title="${title}">x</a>`);
  assert.equal(out, '<a title="&quot; onmouseover=&quot;alert(1)">x</a>');
});

test('html tag does not escape nested html results or raw markup', () => {
  const item = html`<li>${'a<b'}</li>`;
  assert.equal(String(html`<ul>${[item, item]}</ul>`), '<ul><li>a&lt;b</li><li>a&lt;b</li></ul>');
  assert.equal(String(html`<p>${raw('<br>')}</p>`), '<p><br></p>');
});

test('html tag escapes plain strings inside arrays', () => {
  assert.equal(String(html`<p>${['<', '>']}</p>`), '<p>&lt;&gt;</p>');
});

test('safeUrl keeps http, https, mailto, and relative links', () => {
  assert.equal(safeUrl('https://example.com/a?b=1'), 'https://example.com/a?b=1');
  assert.equal(safeUrl('http://example.com'), 'http://example.com');
  assert.equal(safeUrl('mailto:team@example.com'), 'mailto:team@example.com');
  assert.equal(safeUrl('/docs/page'), '/docs/page');
});

test('safeUrl replaces script-capable schemes with #', () => {
  assert.equal(safeUrl('javascript:alert(1)'), '#');
  assert.equal(safeUrl('  JaVaScRiPt:alert(1)'), '#');
  assert.equal(safeUrl('java\tscript:alert(1)'), '#');
  assert.equal(safeUrl('data:text/html,<script>1</script>'), '#');
  assert.equal(safeUrl('vbscript:x'), '#');
});

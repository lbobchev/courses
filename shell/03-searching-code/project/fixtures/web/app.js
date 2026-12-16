const express = require("express");

function render(page) {
  // TODO: escape html
  return `<html><body>${page}</body></html>`;
}

function fetchUser(id) {
  return fetch(`/api/users/${id}`).then((r) => r.json());
}

module.exports = { render, fetchUser, express };

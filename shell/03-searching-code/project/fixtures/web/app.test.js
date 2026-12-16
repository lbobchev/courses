const { render } = require("./app");

test("render wraps the page", () => {
  expect(render("x")).toContain("<body>x</body>");
});

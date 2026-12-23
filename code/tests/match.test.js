const test = require("node:test"), assert = require("node:assert"), Match = require("../match.js");
const t = (title, more = {}) => ({ title, tags: [], skills: [], topics: [], group: "", text: "", people: [], day: "2026-01-01", ...more });

test("the best match comes first and says why", () => {
  const list = Match.rank([t("Chemistry of paint"), t("Control of a quadruped robot", { skills: ["Python"] }), t("Robot arm")], "I like robots, control and Python");
  assert.deepEqual(list.map((r) => r.t.title), ["Control of a quadruped robot", "Robot arm"]);
  assert.equal(list[0].hits, 3);
});
test("words that mean the same also count", () => {
  assert.equal(Match.rank([t("Humanoid walking")], "robotics").length, 1);
  assert.equal(Match.rank([t("Humanoid walking")], "AI").length, 0);
});
test("without words everything stays", () => assert.equal(Match.rank([t("A"), t("B")], "  ").length, 2));
test("C does not find every word with a c", () => assert.equal(Match.rank([t("Car with camera")], "C").length, 0));
test("strange input is only text", () => assert.equal(Match.rank([t("Robot")], "<script> .* ' OR 1").length, 0));
test("the email uses your words and leaves gaps that you see", () => {
  const mail = Match.letter({ lang: "en", thesis: t("Fast robot"), me: "Sara", study: "", good: "ROS 2", when: "", person: "Ann Bell" });
  assert.match(mail, /Dear Ann Bell/); assert.match(mail, /"Fast robot"/); assert.match(mail, /\[your course and university\]/); assert.match(mail, /ROS 2/);
  assert.match(Match.letter({ lang: "it", thesis: t("X"), me: "", study: "", good: "", when: "", person: "" }), /^Oggetto: /);
});
test("a match also says what is missing", () => { const [r] = Match.rank([t("Robot arm")], "robot, chemistry"); assert.deepEqual([r.why, r.miss], [["robot"], ["chemistry"]]); });
test("every proposal says how sure it is", () => {
  const state = (more, read = "2026-12-20") => Match.trust(t("X", more), read, "2026-12-23").state;
  assert.equal(state({ day: "2026-11-01" }), "fresh"); assert.equal(state({ day: "2025-11-01" }), "old"); assert.equal(state({ end: "2026-12-22" }), "closed"); assert.equal(state({ end: "2026-12-23", day: "2026-11-01" }), "fresh");
  assert.equal(state({}, "2026-10-01"), "unchecked"); assert.equal(state({}, null), "unchecked");
});
test("ten days later, also over the new year", () => assert.equal(Match.later("2026-12-25", 10), "2027-01-04"));

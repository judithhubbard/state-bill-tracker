#!/usr/bin/env node
// The governor's deadline for bills on the desk, by each state's own rule (profile.js's govDeadline()), for
// test/desk_check.py. Standard input: [[state, session, delivered, special session?], ...]; prints the days, in order
// (null: no deadline, or the profile gives none).
const { load } = require("./deadlines.js");
const rows = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(rows.map(([st, session, deliv, special]) => {
  try { return load(st, session, deliv).govDeadline(deliv, session, !!special) ?? null; } catch (e) { return null; }
})));

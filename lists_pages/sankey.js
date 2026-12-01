// The odds chart: how bills move from introduction to law, as a Sankey diagram. Shared by each state's Statistics tab
// (tracker.html's sankey(), which build_data.py puts this file in front of) and /compare/ (compare_site.py).
// odds: {step: [bills, of them law]} (build_data.py's insights() "odds"); fate: {where bills died: [died, back next
// session, later law]}; cfate: how bills that died in committee died there. o: the state's settings: {uni (one house),
// passedBoth (its words for it), exits (two names for the first exits, or null), heldLabel, linked (a function: are
// sessions linked, so "reintroduced next session" can be said), exec ("the governor"), num, esc}. Its styles are the
// pages' own (.sankey, .sk-*).
// How bills move: a Sankey diagram. Bills flow left to right through each step; at each step a band
// drops down to the bills that stopped there; how many were reintroduced the next session is in an ⓘ on its label.
// Bills that died in committee are split by what happened to them there.
function drawSankey(odds, fate, cfate, o) {
  // (No bill counted in it, as when the only past session has no next one to follow it to: no breakdown, and no room kept.)
  if (cfate && !Object.values(cfate).some((v) => (v || [0])[0] > 0)) cfate = null;
  const { uni: UNI, passedBoth: PASSED_BOTH, exits, heldLabel, linked, exec, num, esc } = o;
  // How bills that became law inside a larger bill are drawn (2026-12-01, two mocks for the owner): "a" (default), one grey
  // lane with a dashed edge, turning pale green only into its one ending; "b", a pale-green exit beside each step's own exit.
  const BRANCH = o.inStyle === "b";
  const n = (k) => (odds[k] || [0, 0])[0];
  const N = UNI ? [n("intro"), n("floor"), n("both")] : [n("intro"), n("floor"), n("house"), n("both")], law = (odds.intro || [0, 0])[1], vetoed = n("vetoed");
  const L3 = N.length - 1;  // the "passed" step
  if (!N[0] || !N[2]) return "";
  const W = 960, top = 30, H0 = 170, k = H0 / N[0], nodeW = 10, gap = 34;
  // Bills that stopped at a step but whose contents became law inside a larger bill (build_data.py's "in:<step>"): a third
  // ending. They leave each step at its top, as a lane running level along the top of the chart into "Became law inside a
  // larger bill", in the last column above "Became law"; the steps below move down by as much, so nothing crosses.
  const IN = UNI ? [n("in:intro"), n("in:floor") + n("in:house"), n("in:both")] : [n("in:intro"), n("in:floor"), n("in:house"), n("in:both")];
  const inAll = IN.reduce((a, v) => a + v, 0);
  const y = IN.map((_, i) => top + (BRANCH ? 0 : IN.slice(0, i).reduce((a, v) => a + v, 0) * k));  // each step's top
  // The lanes' drawn bottom (a thin lane is drawn 1.5px, so this can pass top + inAll * k): the ending node ends exactly
  // there, so lane and node meet edge to edge (2026-12-01, the owner: the lane ran a few pixels below the node).
  const laneEnd = IN.reduce((m, v, i) => (v ? Math.max(m, y[i] + Math.max(v * k, 1.5)) : m), top);
  const lawY = inAll && !BRANCH ? Math.max(y[L3] + IN[L3] * k, laneEnd + 8, top + 36) : top;  // "Became law"'s top
  // When there were vetoes, the veto is a step of its own: two narrower columns after "Passed both houses".
  const over = n("overridden"), allVetoes = vetoed + over, signed = law - over;
  const xs = [0, 1, 2, 3, 4].map((i) => 6 + i * 196);
  if (allVetoes) xs.splice(L3 + 1, 1, xs[L3] + 150, xs[L3] + 300);
  const lawX = xs[L3 + (allVetoes ? 2 : 1)];  // the last column: "Became law" (and the third ending above it)
  const h = (v) => Math.max(1.5, v * k);
  const band = (x0, a0, b0, x1, a1, b1, cls) => { const m = (x0 + x1) / 2;
    return `<path class="${cls}" d="M${x0},${a0} C${m},${a0} ${m},${a1} ${x1},${a1} L${x1},${b1} C${m},${b1} ${m},${b0} ${x0},${b0} Z"/>`; };
  const pct = (v, d = N[0]) => (v > 0 && v / d < 0.005 ? "&lt;1%" : `${Math.round((v / d) * 100)}%`);
  const back = (key) => { const f = fate?.[key]; return f && f[0] && linked() ? `${pct(f[1], f[0])} reintroduced next session` : ""; };
  const STEPS = UNI ? ["Introduced", "Approved by a committee", PASSED_BOTH] : ["Introduced", "Approved by a committee", "Passed one house", "Passed both houses"];
  // A state where every bill gets a floor vote (North Dakota) names the first two exits itself, and has no committee breakdown.
  const EXITS = [[exits?.[0] || "Died in committee", "committee"], [exits?.[1] || "Died awaiting a floor vote", "floor"], ["Passed one house only", "oneHouse"]];
  // Each exit sits just under the step it leaves to, so the exits step down instead of sharing one line.
  let exitTop = 0, bottom = 0;
  const label = (x, y, lines) => lines.filter(Boolean).map((l, i) => `<text class="sk-l${i ? "" : " sk-b"}" x="${x}" y="${y + i * 15}">${l}</text>`).join("");
  // An exit's name with how many came back next session: the name explains itself (a dotted underline; tracker.html's
  // hover box reads data-tip, the compare page the <title>), not a line of its own (2026-11-28, the owner: no ⓘ).
  const named = (name, key) => { const b = back(key); return b ? `<tspan class="term" data-tip="${b}"><title>${b}</title>${name}</tspan>` : name; };
  const gid = `skg${(drawSankey.n = (drawSankey.n || 0) + 1)}`;
  let g = `<defs><linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${lawX - 70}" x2="${lawX}" y1="0" y2="0">`
    + `<stop offset="0" class="sk-ing0"/><stop offset="1" class="sk-ing1"/></linearGradient></defs>`, labels = "";
  // The two shares at a split: the upper one centred on its band, the lower one just under it. On a thin band the lower
  // one is pushed down so the two never overlap (Congress's "Passed one house": 33% and 67% were drawn on top of each other).
  const split = (x, hUp, upper, lower, t0 = top) => { const y1 = t0 + Math.max(hUp / 2 + 4, 12), y2 = Math.max(t0 + hUp + 16, y1 + 15);
    return `<text class="sk-p" x="${x}" y="${y1}">${upper}</text><text class="sk-p" x="${x}" y="${y2}">${lower}</text>`; };
  for (let i = 0; i <= L3; i++) {
    g += `<rect class="sk-node" x="${xs[i]}" y="${y[i]}" width="${nodeW}" height="${h(N[i])}"/>`;
    labels += `<text class="sk-l" x="${xs[i]}" y="${top - 10}"><tspan class="sk-b">${STEPS[i]}</tspan> ${num(N[i])}</text>`;
    // Its bills that became law inside a larger bill: a lane from its top to the last column.
    const a = BRANCH ? 0 : IN[i] * k;
    if (IN[i] && !BRANCH) {
      // Grey, as the bills that stopped: each did stop here. Only its last stretch turns green, into the ending (the
      // gradient sk-ing), and a dashed edge sets it apart from the bills still moving.
      const x0 = xs[i] + nodeW, ha = Math.max(a, 1.5);
      g += `<rect fill="url(#${gid})" x="${x0}" y="${y[i]}" width="${lawX - x0}" height="${ha}"/>`
        + `<path class="sk-ind" d="M${x0},${y[i]} H${lawX}${ha >= 4 ? ` M${x0},${y[i] + ha} H${lawX}` : ""}"/>`;
    }
    // Its share, as on the other bands, where the lane is thick enough to hold it (so a split's shares add up).
    if (a >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + 6}" y="${y[i] + a / 2 + 4}">${pct(IN[i], N[i])}</text>`;
    if (i === L3) break;
    const t0 = y[i] + a;
    g += band(xs[i] + nodeW, t0, t0 + h(N[i + 1]), xs[i + 1], y[i + 1], y[i + 1] + h(N[i + 1]), "sk-go");
    // On each band: the share of the bills at this step that went this way.
    const out = N[i] - N[i + 1] - IN[i], ex = xs[i + 1];
    labels += split(xs[i] + nodeW + 6, h(N[i + 1]), pct(N[i + 1], N[i]), pct(out, N[i]), t0);
    if (BRANCH && IN[i]) {
      // Beside the exit: the bills that stopped here whose contents became law inside a larger bill.
      const legend = i === 0 && cfate && !exits ? 50 + 5 * 17 : 40;
      const iy = Math.max(top + h(N[i + 1]) + gap + h(out) + 10, top + h(N[i + 1]) + gap + legend);
      const s0 = t0 + h(N[i + 1]) + h(out);
      g += band(xs[i] + nodeW, s0, s0 + h(IN[i]), ex, iy, iy + h(IN[i]), "sk-inb") + `<rect class="sk-inn" x="${ex}" y="${iy}" width="${nodeW}" height="${h(IN[i])}"/>`;
      const tip = "The bill itself stopped here, but what it proposed was added to another bill that became law, such as the budget.";
      labels += label(ex + nodeW + 8, iy + 11, [`<tspan class="term" data-tip="${tip}"><title>${tip}</title>Became law inside a larger bill</tspan>`, `${num(IN[i])} · ${pct(IN[i])} of bills`]);
      labels += `<text class="sk-p" x="${xs[i] + nodeW + 6}" y="${Math.max(t0 + h(N[i + 1]) + 31, t0 + Math.max(h(N[i + 1]) / 2 + 4, 12) + 30)}">${pct(IN[i], N[i])}</text>`;
      bottom = Math.max(bottom, iy + Math.max(h(IN[i]), 30) + 10);
    }
    exitTop = y[i + 1] + h(N[i + 1]) + gap;
    bottom = Math.max(bottom, exitTop + Math.max(h(out), i === 0 && cfate ? 137 : 50));
    g += band(xs[i] + nodeW, t0 + h(N[i + 1]), y[i] + h(N[i]), ex, exitTop, exitTop + h(out), "sk-out");
    const [name, key] = EXITS[i];
    if (i === 0 && cfate && !exits) {
      // Died in committee, in four parts.
      const PARTS = [["none", "Never acted on", "sk-c0"], ["amended", "Revised by the sponsor, never voted on", "sk-c1"], ["held", heldLabel || "Held without a vote", "sk-c2"], ["defeated", "Voted down", "sk-c4"], ["passed", "Passed one committee, died in the next", "sk-c3"]]
        .filter(([pk]) => (cfate[pk] || [0])[0] > 0);
      const tot = PARTS.reduce((a, [pk]) => a + ((cfate[pk] || [0])[0]), 0) || 1;
      let y = exitTop;
      PARTS.forEach(([pk, , cls]) => { const hh = h(out) * ((cfate[pk] || [0])[0] / tot); g += `<rect class="${cls}" x="${ex}" y="${y}" width="${nodeW}" height="${hh}"/>`; y += hh; });
      labels += label(ex + nodeW + 8, exitTop + 11, [named(name, key), `${num(out)} · ${pct(out)} of bills`]);
      labels += PARTS.map(([pk, pl, cls], j) => { const [cn, , claw] = cfate[pk] || [0, 0, 0];
        return `<rect class="${cls}" x="${ex + nodeW + 8}" y="${exitTop + 50 + j * 17}" width="9" height="9"/><text class="sk-l" x="${ex + nodeW + 22}" y="${exitTop + 58 + j * 17}">${pl} ${cn && cn / tot < 0.005 ? `(${num(cn)} bills)` : pct(cn, tot)}</text>`; }).join("");
    } else {
      g += `<rect class="sk-exit" x="${ex}" y="${exitTop}" width="${nodeW}" height="${h(out)}"/>`;
      labels += label(ex + nodeW + 8, exitTop + 11, [named(name, key), `${num(out)} · ${pct(out)} of bills`]);
    }
  }
  // Passed both houses: signed, or vetoed. A veto is a step of its own (the governor said no); from it, the legislature
  // overrides it (back into "Became law") or the veto stands. Without vetoes the chart keeps five columns.
  if (!allVetoes) {
    const x4 = xs[L3 + 1], b0 = y[L3] + IN[L3] * k;
    g += band(xs[L3] + nodeW, b0, b0 + h(law), x4, lawY, lawY + h(law), "sk-law");
    labels += `<text class="sk-p" x="${xs[L3] + nodeW + 6}" y="${b0 + Math.max(h(law) / 2 + 4, 12)}">${pct(law, N[L3])}</text>`;
    g += `<rect class="sk-lawn" x="${x4}" y="${lawY}" width="${nodeW}" height="${h(law)}"/>`;
    labels += label(x4 + nodeW + 8, lawY + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`]);
    bottom = Math.max(bottom, lawY + h(law) + 20);
  } else {
    // Six columns: the vetoed node in the fifth, "Became law" and "Veto stood" in the sixth.
    // The veto band runs level under its label ("14% vetoed (874)") and bends down to the vetoed node only past the
    // label's end, so the band never crosses it (about 6.8px a character at the label's bold 11.5px).
    const vetoText = `${pct(allVetoes, N[L3])} vetoed (${num(allVetoes)})`, vetoEnd = xs[L3] + nodeW + 6 + vetoText.length * 6.8 + 6;
    const x4 = Math.max(xs[L3 + 1], vetoEnd + 34), x5 = xs[L3 + 2];
    const b0 = y[L3] + IN[L3] * k;                                     // the passed step's bills that went to the governor
    const vy = Math.max(b0, lawY) + h(signed) + 26;                    // the vetoed node, under the signed band
    const sy = Math.max(lawY + h(law) + 46, vy + h(over) + 30);        // "Veto stood", under the law label
    g += band(xs[L3] + nodeW, b0, b0 + h(signed), x5, lawY, lawY + h(signed), "sk-law");
    g += `<rect class="sk-veto" x="${xs[L3] + nodeW}" y="${b0 + h(signed)}" width="${vetoEnd - xs[L3] - nodeW}" height="${h(allVetoes)}"/>`
      + band(vetoEnd, b0 + h(signed), b0 + h(signed) + h(allVetoes), x4, vy, vy + h(allVetoes), "sk-veto");
    g += band(x4 + nodeW, vy, vy + h(over), x5, lawY + h(signed), lawY + h(law), "sk-law");
    if (vetoed) g += band(x4 + nodeW, vy + h(over), vy + h(allVetoes), x5, sy, sy + h(vetoed), "sk-veto");
    labels += split(xs[L3] + nodeW + 6, h(signed), `${pct(signed, N[L3])} signed`, vetoText, b0);
    g += `<rect class="sk-veton" x="${x4}" y="${vy}" width="${nodeW}" height="${h(allVetoes)}"/>`;
    // On the veto's two branches: how many the legislature overrode, and how many stood.
    if (over) labels += `<text class="sk-p" x="${x4 + nodeW + 6}" y="${vy - 6}">${num(over)} overridden</text>`;
    g += `<rect class="sk-lawn" x="${x5}" y="${lawY}" width="${nodeW}" height="${h(law)}"/>`;
    labels += label(x5 + nodeW + 8, lawY + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`,
      over ? `${num(over)} over ${exec}'s veto` : ""]);
    g += `<rect class="sk-veton" x="${x5}" y="${sy}" width="${nodeW}" height="${h(vetoed)}"/>`;
    labels += label(x5 + nodeW + 8, sy + 8, [named("Veto stood", "vetoed"), `${num(vetoed)} · ${pct(vetoed)} of bills`]);
    bottom = Math.max(bottom, sy + 45, vy + h(allVetoes) + 50);
  }
  // The third ending: above "Became law", in the same green, lighter. Its name explains itself (the tip).
  if (inAll && !BRANCH) {
    const xe = lawX, tip = "The bill itself stopped, but what it proposed was added to another bill that became law, such as the budget.";
    g += `<rect class="sk-inn" x="${xe}" y="${top}" width="${nodeW}" height="${laneEnd - top}"/>`;
    labels += label(xe + nodeW + 8, top + 11, [`<tspan class="term" data-tip="${tip}"><title>${tip}</title>Became law inside a larger bill</tspan>`, `${num(inAll)} · ${pct(inAll)} of bills`]);
  }
  const height = Math.max(bottom, y[L3] + h(N[L3]) + 20, top + H0) + 12;
  // The chart's numbers for a screen reader: each step's count and share, then laws and vetoes.
  const said = `How bills move from introduction to law: ${STEPS.map((t, i) => `${t.toLowerCase()} ${num(N[i])}${i ? ` (${pct(N[i])})` : ""}`).join(", ")}; became law ${num(law)} (${pct(law)})${inAll ? `; became law inside a larger bill ${num(inAll)} (${pct(inAll)})` : ""}${allVetoes ? `; vetoed ${num(allVetoes)}${over ? `, ${num(over)} of them overridden` : ""}` : ""}.`;
  return `<div class="sankey"><svg viewBox="0 0 ${W + 150} ${height}" role="img" aria-label="${esc(said.replace(/&lt;/g, "<"))}">${g}${labels}</svg></div>`;
}

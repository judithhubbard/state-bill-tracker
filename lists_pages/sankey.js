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
  const n = (k) => (odds[k] || [0, 0])[0];
  const N = UNI ? [n("intro"), n("floor"), n("both")] : [n("intro"), n("floor"), n("house"), n("both")], law = (odds.intro || [0, 0])[1], vetoed = n("vetoed");
  const L3 = N.length - 1;  // the "passed" step
  if (!N[0] || !N[2]) return "";
  const W = 960, top = 30, H0 = 170, k = H0 / N[0], nodeW = 10, gap = 34;
  // Bills that stopped at a step but whose contents became law inside a larger bill (build_data.py's "in:<step>"): a third
  // ending, drawn as an omnibus bill is made (2026-12-01, the owner's design): from the top of the step where they stopped,
  // a pale-green stream curves up onto the main flow at the next step and rides on top of it, as one stream, into its own
  // ending, "Became law inside a larger bill", just above "Became law". It goes through each later step as a pale segment
  // stacked on the step's bar (the larger bill passes those votes); the bars and counts are the bills themselves. The steps
  // move down by its width (S).
  const IN = UNI ? [n("in:intro"), n("in:floor") + n("in:house"), n("in:both")] : [n("in:intro"), n("in:floor"), n("in:house"), n("in:both")];
  const inAll = IN.reduce((a, v) => a + v, 0);
  const th = IN.map((v) => (v ? Math.max(v * k, 1.5) : 0));  // each part's width in the stream (a small one 1.5px)
  const S = th.reduce((a, v) => a + v, 0);
  const T = top + (inAll ? S : 0);
  const y = IN.map(() => T);  // each step's top
  // "Became law" under the ending, a little apart (two endings, not one bar), with room for the ending's two label lines.
  const lawY = inAll ? Math.max(T + 4, top + 34) : top;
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
  let g = "", labels = "";
  // The stream: part j (from step j) sits on the parts from earlier steps, which sit on the main flow, at the height it has
  // in the ending, from where it joins (column j + 1) straight across (2026-12-01, the owner: "go straight across rather
  // than bend up"). A later part rises through the stream to its place on top: drawn in one group with one opacity, the
  // parts make one shape, which only grows at each join.
  const cx = [...xs.slice(0, L3 + 1), lawX];
  const below = (j) => th.slice(0, j).reduce((a, v) => a + v, 0);  // the parts under part j
  if (inAll) g += `<g class="sk-in">`;
  IN.forEach((v, j) => {
    if (!v) return;
    // (Each part but the top one reaches half a pixel into the part above, so no anti-aliased seam shows between them.)
    const b = T - below(j), e = IN.slice(j + 1).some(Boolean) ? 0.5 : 0;
    // Up from the top of the step where they stopped, onto the main flow at the next step ...
    g += band(xs[j] + nodeW, T, T + th[j], cx[j + 1], b - th[j] - e, b, "");
    // ... then straight on with it into the ending.
    if (j + 1 < cx.length - 1) g += `<rect x="${cx[j + 1]}" y="${b - th[j] - e}" width="${lawX - cx[j + 1]}" height="${th[j] + e}"/>`;
  });
  if (inAll) g += `</g>`;
  // Each step it passes through: a pale segment stacked on the step's bar, as wide as the parts that have joined by then.
  for (let m = 1; m <= L3; m++) if (below(m) > 0)
    g += `<rect class="sk-inn" x="${xs[m]}" y="${T - below(m)}" width="${nodeW}" height="${below(m)}"/>`;
  // The two shares at a split: the upper one centred on its band, the lower one just under it. On a thin band the lower
  // one is pushed down so the two never overlap (Congress's "Passed one house": 33% and 67% were drawn on top of each other).
  const split = (x, hUp, upper, lower, t0 = top) => { const y1 = t0 + Math.max(hUp / 2 + 4, 12), y2 = Math.max(t0 + hUp + 16, y1 + 15);
    return `<text class="sk-p" x="${x}" y="${y1}">${upper}</text><text class="sk-p" x="${x}" y="${y2}">${lower}</text>`; };
  for (let i = 0; i <= L3; i++) {
    g += `<rect class="sk-node" x="${xs[i]}" y="${y[i]}" width="${nodeW}" height="${h(N[i])}"/>`;
    labels += `<text class="sk-l" x="${xs[i]}" y="${top - 10}"><tspan class="sk-b">${STEPS[i]}</tspan> ${num(N[i])}</text>`;
    // Its bills that became law inside a larger bill leave from its top (the stream above).
    const a = IN[i] * k;
    // Their share, as on the other bands, where the stream is thick enough to hold it (so a split's shares add up).
    if (a >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + 6}" y="${y[i] + a / 2 + 4}">${pct(IN[i], N[i])}</text>`;
    if (i === L3) break;
    const t0 = y[i] + a;
    g += band(xs[i] + nodeW, t0, t0 + h(N[i + 1]), xs[i + 1], y[i + 1], y[i + 1] + h(N[i + 1]), "sk-go");
    // On each band: the share of the bills at this step that went this way.
    const out = N[i] - N[i + 1] - IN[i], ex = xs[i + 1];
    labels += split(xs[i] + nodeW + 6, h(N[i + 1]), pct(N[i + 1], N[i]), pct(out, N[i]), t0);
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
  if (inAll) {
    const xe = lawX, tip = "The bill itself stopped, but what it proposed was added to another bill that became law, such as the budget.";
    g += `<rect class="sk-inn" x="${xe}" y="${top}" width="${nodeW}" height="${S}"/>`;
    labels += label(xe + nodeW + 8, top + 11, [`<tspan class="term" data-tip="${tip}"><title>${tip}</title>Became law inside a larger bill</tspan>`, `${num(inAll)} · ${pct(inAll)} of bills`]);
  }
  const height = Math.max(bottom, y[L3] + h(N[L3]) + 20, top + H0) + 12;
  // The chart's numbers for a screen reader: each step's count and share, then laws and vetoes.
  const said = `How bills move from introduction to law: ${STEPS.map((t, i) => `${t.toLowerCase()} ${num(N[i])}${i ? ` (${pct(N[i])})` : ""}`).join(", ")}; became law ${num(law)} (${pct(law)})${inAll ? `; became law inside a larger bill ${num(inAll)} (${pct(inAll)})` : ""}${allVetoes ? `; vetoed ${num(allVetoes)}${over ? `, ${num(over)} of them overridden` : ""}` : ""}.`;
  return `<div class="sankey"><svg viewBox="0 0 ${W + 150} ${height}" role="img" aria-label="${esc(said.replace(/&lt;/g, "<"))}">${g}${labels}</svg></div>`;
}

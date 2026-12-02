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
  // A narrow screen (o.narrow, a phone; 2026-12-01, the owner): the columns fit the width, the endings' names move into a
  // short list under the chart (each block marked with its number there), and shares show only inside bands that hold them.
  const NAR = !!o.narrow;
  const n = (k) => (odds[k] || [0, 0])[0];
  const N = UNI ? [n("intro"), n("floor"), n("both")] : [n("intro"), n("floor"), n("house"), n("both")], law = (odds.intro || [0, 0])[1], vetoed = n("vetoed");
  const L3 = N.length - 1;  // the "passed" step
  if (!N[0] || !N[2]) return "";
  const STEPS = UNI ? ["Introduced", "Approved by a committee", PASSED_BOTH] : ["Introduced", "Approved by a committee", "Passed one house", "Passed both houses"];
  // (Narrow: each step's name over its column in short lines, then its count.)
  const wrap = (t, max) => t.split(" ").reduce((ls, w) => { const l = ls[ls.length - 1]; if (l && (l + " " + w).length <= max) ls[ls.length - 1] = l + " " + w; else ls.push(w); return ls; }, []);
  const VW = NAR ? 360 : 1110, W = VW - 150, H0 = 170, k = H0 / N[0], nodeW = 10, gap = 34;
  const nCols = L3 + (vetoed + n("overridden") ? 2 : 1), colGap = NAR ? (VW - nodeW - 14) / nCols : 196;
  const stepLines = NAR ? STEPS.map((t) => wrap(t, Math.floor((colGap - 6) / 5.6))) : null;
  const top = NAR ? 14 * (Math.max(...stepLines.map((l) => l.length)) + 1) + 10 : 30;
  // Bills that stopped but whose contents became law inside a larger bill (build_data.py's "in:<step>"; with one house, a
  // floor vote and a passage are one step): at each step they leave as a third branch, pale green, under the step's grey
  // exit, and curve down to one ending at the bottom right, "Became law in an omnibus bill" (2026-12-01, the owner's
  // design). Each exit counts only the bills that ended there. (Bills that passed but became law inside a larger bill,
  // IN[L3], aren't drawn: a branch from the passed step down to the ending would cross the labels between.)
  const IN = UNI ? [n("in:intro"), n("in:floor") + n("in:house"), n("in:both")] : [n("in:intro"), n("in:floor"), n("in:house"), n("in:both")];
  // A later step's branch is drawn only where it's at least 4 units thick, so it reads as a flow; a thinner one joins the
  // first step's route, one combined branch (2026-12-02, the owner: Virginia's, Minnesota's, DC's and Michigan's 2-unit
  // branches looked like stray lines). DRAWN: the bills each step's branch carries; the ending counts them all.
  const THIN = 4, DRAWN = IN.slice(0, L3).map((v, i) => (i && v * k < THIN ? 0 : v));
  DRAWN[0] += IN.slice(1, L3).reduce((a, v, i) => a + v - DRAWN[i + 1], 0);
  const tIn = (v) => (v ? Math.max(v * k, 2) : 0);
  const branches = [];  // {x0, s0: its top at the step, t: its width, xe: the next column, where it reaches the ribbon, n}
  let lowest = 0;       // the lowest point of everything drawn above the ribbon
  const labelEnd = [];  // each exit's label's right end (estimated: about 6.3 units a bold character, 5.7 a plain one)
  // When there were vetoes, the veto is a step of its own: two narrower columns after "Passed both houses".
  const over = n("overridden"), allVetoes = vetoed + over, signed = law - over;
  const xs = [0, 1, 2, 3, 4, 5].map((i) => (NAR ? 2 : 6) + i * colGap);
  if (allVetoes && !NAR) xs.splice(L3 + 1, 1, xs[L3] + 150, xs[L3] + 300);
  const lawX = xs[L3 + (allVetoes ? 2 : 1)];  // the last column: "Became law", and the omnibus ending under it
  const h = (v) => Math.max(1.5, v * k);
  const band = (x0, a0, b0, x1, a1, b1, cls) => { const m = (x0 + x1) / 2;
    return `<path class="${cls}" d="M${x0},${a0} C${m},${a0} ${m},${a1} ${x1},${a1} L${x1},${b1} C${m},${b1} ${m},${b0} ${x0},${b0} Z"/>`; };
  const pct = (v, d = N[0]) => (v > 0 && v / d < 0.005 ? "&lt;1%" : `${Math.round((v / d) * 100)}%`);
  const back = (key) => { const f = fate?.[key]; return f && f[0] && linked() ? `${pct(f[1], f[0])} reintroduced next session` : ""; };
  // A state where every bill gets a floor vote (North Dakota) names the first two exits itself, and has no committee breakdown.
  const EXITS = [[exits?.[0] || "Died in committee", "committee"], [exits?.[1] || "Died awaiting a floor vote", "floor"], ["Passed one house only", "oneHouse"]];
  // Each exit sits just under the step it leaves to, so the exits step down instead of sharing one line.
  let exitTop = 0, bottom = 0;
  const label = (x, y, lines) => lines.filter(Boolean).map((l, i) => `<text class="sk-l${i ? "" : " sk-b"}" x="${x}" y="${y + i * 15}">${l}</text>`).join("");
  // An exit's name with how many came back next session: the name explains itself (a dotted underline; tracker.html's
  // hover box reads data-tip, the compare page the <title>), not a line of its own (2026-11-28, the owner: no ⓘ).
  const named = (name, key) => { const b = back(key); return b ? `<tspan class="term" data-tip="${b}"><title>${b}</title>${name}</tspan>` : name; };
  let g = "", labels = "";
  // Narrow: the endings' list ({sw: swatch class, name, line: count and share, parts}), and each block's number beside it.
  const key = [];
  const mark = (x, y, item) => { key.push(item); labels += `<text class="sk-num" x="${x + nodeW + 3}" y="${y + 9}">${key.length}</text>`; };
  // The two shares at a split: the upper one centred on its band, the lower one just under it. On a thin band the lower
  // one is pushed down so the two never overlap (Congress's "Passed one house": 33% and 67% were drawn on top of each other).
  const split = (x, hUp, upper, lower) => { const y1 = top + Math.max(hUp / 2 + 4, 12), y2 = Math.max(top + hUp + 16, y1 + 15);
    return `<text class="sk-p" x="${x}" y="${y1}">${upper}</text><text class="sk-p" x="${x}" y="${y2}">${lower}</text>`; };
  for (let i = 0; i <= L3; i++) {
    // (The first step's node reaches down to its branch's foot, which bills joined from later steps can put a little lower.)
    const foot = i ? 0 : h(N[1]) + h(N[0] - N[1] - IN[0]) + tIn(DRAWN[0]);
    g += `<rect class="sk-node" x="${xs[i]}" y="${top}" width="${nodeW}" height="${Math.max(h(N[i]), foot)}"/>`;
    if (NAR) labels += [...stepLines[i], num(N[i])].map((l, j, a) => `<text class="sk-l${j < a.length - 1 ? " sk-b" : ""}" x="${xs[i]}" y="${top - 8 - (a.length - 1 - j) * 14}">${l}</text>`).join("");
    else labels += `<text class="sk-l" x="${xs[i]}" y="${top - 10}"><tspan class="sk-b">${STEPS[i]}</tspan> ${num(N[i])}</text>`;
    if (i === L3) break;
    g += band(xs[i] + nodeW, top, top + h(N[i + 1]), xs[i + 1], top, top + h(N[i + 1]), "sk-go");
    // On each band: the share of the bills at this step that went this way.
    const ti = tIn(DRAWN[i]), out = N[i] - N[i + 1] - IN[i], ex = xs[i + 1];
    const s0 = top + h(N[i + 1]) + h(out);  // where its omnibus branch leaves, under the exit's band
    {
      // The shares at the split; the exit's is kept off the green branch under it (just below where it leaves).
      const y1 = top + Math.max(h(N[i + 1]) / 2 + 4, 12);
      let y2 = Math.max(top + h(N[i + 1]) + 16, y1 + 15);
      if (ti && ti < 13 && y2 > s0 - 2 && y2 - 11 < s0 + ti) y2 = s0 + ti + 11;  // (the text's box is about 11 high)
      if (!NAR) labels += `<text class="sk-p" x="${xs[i] + nodeW + 6}" y="${y1}">${pct(N[i + 1], N[i])}</text><text class="sk-p" x="${xs[i] + nodeW + 6}" y="${y2}">${pct(out, N[i])}</text>`;
      else {
        // (Only inside a band that holds it.)
        if (h(N[i + 1]) >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + 4}" y="${top + h(N[i + 1]) / 2 + 4}">${pct(N[i + 1], N[i])}</text>`;
        if (h(out) >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + 4}" y="${top + h(N[i + 1]) + h(out) / 2 + 4}">${pct(out, N[i])}</text>`;
      }
    }
    exitTop = top + h(N[i + 1]) + gap;
    bottom = Math.max(bottom, exitTop + Math.max(h(out), NAR ? 14 : i === 0 && cfate ? 137 : 50));
    lowest = Math.max(lowest, exitTop + h(out), exitTop + (NAR ? 12 : i === 0 && cfate ? 137 : 45));
    g += band(xs[i] + nodeW, top + h(N[i + 1]), top + h(N[i + 1]) + h(out), ex, exitTop, exitTop + h(out), "sk-out");
    if (ti) {
      // (The grey exit band's own curve, so a later branch can run along just under it: band() with these ends.)
      branches.push({ x0: xs[i] + nodeW, s0, t: ti, xe: ex, n: DRAWN[i], i, eb: exitTop + h(out) });
      // Its share, as on the other bands, where the band is thick enough to hold it (else the ending carries the number).
      if (ti >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + (NAR ? 4 : 6)}" y="${s0 + ti / 2 + 4}">${pct(DRAWN[i], N[i])}</text>`;
    }
    const [name, key] = EXITS[i];
    if (i === 0 && cfate && !exits) {
      // Died in committee, in four parts.
      const PARTS = [["none", "Never acted on", "sk-c0"], ["amended", "Revised by the sponsor, never voted on", "sk-c1"], ["held", heldLabel || "Held without a vote", "sk-c2"], ["defeated", "Voted down", "sk-c4"], ["passed", "Passed one committee, died in the next", "sk-c3"]]
        .filter(([pk]) => (cfate[pk] || [0])[0] > 0);
      const tot = PARTS.reduce((a, [pk]) => a + ((cfate[pk] || [0])[0]), 0) || 1;
      let y = exitTop;
      PARTS.forEach(([pk, , cls]) => { const hh = h(out) * ((cfate[pk] || [0])[0] / tot); g += `<rect class="${cls}" x="${ex}" y="${y}" width="${nodeW}" height="${hh}"/>`; y += hh; });
      const partShare = (cn) => (cn && cn / tot < 0.005 ? `(${num(cn)} bills)` : pct(cn, tot));
      if (NAR) mark(ex, exitTop, { sw: "sk-sw-exit", name, tip: back(key), line: `${num(out)} · ${pct(out)} of bills`,
        parts: PARTS.map(([pk, pl, cls]) => [cls, pl, partShare((cfate[pk] || [0])[0])]) });
      else {
        labels += label(ex + nodeW + 8, exitTop + 11, [named(name, key), `${num(out)} · ${pct(out)} of bills`]);
        // (Where a later omnibus branch has to run past this label (Virginia, West Virginia), its parts wrap to end before
        // the next column, so the branch can descend there; elsewhere one line each, as before.)
        const room = DRAWN.slice(1).some(Boolean), maxCh = room ? Math.floor((xs[i + 2] - 26 - (ex + nodeW + 22)) / 5.7) : 99;
        let yy = exitTop + 58, widest = 0;
        labels += PARTS.map(([pk, pl, cls]) => { const [cn] = cfate[pk] || [0], ls = wrap(`${pl} ${partShare(cn)}`, maxCh);
          // (Never the share alone on its line: "Passed by indefinitely" / "11%" becomes "Passed by" / "indefinitely 11%".)
          if (ls.length > 1 && ls[ls.length - 1] === partShare(cn)) { const prev = ls[ls.length - 2].split(" ");
            if (prev.length > 1) { ls[ls.length - 1] = `${prev.pop()} ${ls[ls.length - 1]}`; ls[ls.length - 2] = prev.join(" "); } }
          widest = Math.max(widest, ...ls.map((l) => l.length));
          const out_ = `<rect class="${cls}" x="${ex + nodeW + 8}" y="${yy - 8}" width="9" height="9"/>` + ls.map((l, j) => `<text class="sk-l" x="${ex + nodeW + 22}" y="${yy + j * 14}">${l}</text>`).join("");
          yy += 14 * (ls.length - 1) + 17;
          return out_; }).join("");
        labelEnd[i] = ex + nodeW + 8 + Math.max(name.length * 6.3, `${num(out)} · ${pct(out)} of bills`.length * 5.7, 14 + widest * 5.7);
        bottom = Math.max(bottom, yy);
        lowest = Math.max(lowest, yy - 8);
      }
    } else {
      g += `<rect class="sk-exit" x="${ex}" y="${exitTop}" width="${nodeW}" height="${h(out)}"/>`;
      if (NAR) mark(ex, exitTop, { sw: "sk-sw-exit", name, tip: back(key), line: `${num(out)} · ${pct(out)} of bills` });
      else {
        labels += label(ex + nodeW + 8, exitTop + 11, [named(name, key), `${num(out)} · ${pct(out)} of bills`]);
        labelEnd[i] = ex + nodeW + 8 + Math.max(name.length * 6.3, `${num(out)} · ${pct(out)} of bills`.length * 5.7);
      }
    }
  }
  // Passed both houses: signed, or vetoed. A veto is a step of its own (the governor said no); from it, the legislature
  // overrides it (back into "Became law") or the veto stands. Without vetoes the chart keeps five columns.
  if (!allVetoes) {
    const x4 = xs[L3 + 1];
    g += band(xs[L3] + nodeW, top, top + h(law), x4, top, top + h(law), "sk-law");
    if (!NAR || h(law) >= 13) labels += `<text class="sk-p" x="${xs[L3] + nodeW + 6}" y="${top + Math.max(h(law) / 2 + 4, 12)}">${pct(law, N[L3])}</text>`;
    g += `<rect class="sk-lawn" x="${x4}" y="${top}" width="${nodeW}" height="${h(law)}"/>`;
    if (NAR) mark(x4, top, { sw: "sk-sw-law", name: "Became law", line: `${num(law)} · ${pct(law)} of bills` });
    else labels += label(x4 + nodeW + 8, top + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`]);
  } else {
    // Six columns: the vetoed node in the fifth, "Became law" and "Veto stood" in the sixth.
    // The veto band runs level under its label ("14% vetoed (874)") and bends down to the vetoed node only past the
    // label's end, so the band never crosses it (about 6.8px a character at the label's bold 11.5px).
    const vetoText = `${pct(allVetoes, N[L3])} vetoed (${num(allVetoes)})`, vetoEnd = NAR ? xs[L3] + nodeW + 4 : xs[L3] + nodeW + 6 + vetoText.length * 6.8 + 6;
    const x4 = NAR ? xs[L3 + 1] : Math.max(xs[L3 + 1], vetoEnd + 34), x5 = NAR ? xs[L3 + 2] : xs[L3 + 2];
    const vy = top + h(signed) + 26;                                   // the vetoed node, under the signed band
    const sy = Math.max(top + h(law) + (NAR ? 16 : 46), vy + h(over) + (NAR ? 14 : 30));  // "Veto stood", under the law label
    g += band(xs[L3] + nodeW, top, top + h(signed), x5, top, top + h(signed), "sk-law");
    g += `<rect class="sk-veto" x="${xs[L3] + nodeW}" y="${top + h(signed)}" width="${vetoEnd - xs[L3] - nodeW}" height="${h(allVetoes)}"/>`
      + band(vetoEnd, top + h(signed), top + h(signed) + h(allVetoes), x4, vy, vy + h(allVetoes), "sk-veto");
    g += band(x4 + nodeW, vy, vy + h(over), x5, top + h(signed), top + h(law), "sk-law");
    if (vetoed) g += band(x4 + nodeW, vy + h(over), vy + h(allVetoes), x5, sy, sy + h(vetoed), "sk-veto");
    if (!NAR) labels += split(xs[L3] + nodeW + 6, h(signed), `${pct(signed, N[L3])} signed`, vetoText);
    else if (h(signed) >= 13) labels += `<text class="sk-p" x="${xs[L3] + nodeW + 4}" y="${top + h(signed) / 2 + 4}">${pct(signed, N[L3])} signed</text>`;
    g += `<rect class="sk-veton" x="${x4}" y="${vy}" width="${nodeW}" height="${h(allVetoes)}"/>`;
    // On the veto's two branches: how many the legislature overrode, and how many stood.
    if (over && !NAR) labels += `<text class="sk-p" x="${x4 + nodeW + 6}" y="${vy - 6}">${num(over)} overridden</text>`;
    g += `<rect class="sk-lawn" x="${x5}" y="${top}" width="${nodeW}" height="${h(law)}"/>`;
    if (NAR) mark(x5, top, { sw: "sk-sw-law", name: "Became law", line: `${num(law)} · ${pct(law)} of bills${over ? `, ${num(over)} over ${exec}'s veto` : ""}` });
    else labels += label(x5 + nodeW + 8, top + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`,
      over ? `${num(over)} over ${exec}'s veto` : ""]);
    g += `<rect class="sk-veton" x="${x5}" y="${sy}" width="${nodeW}" height="${h(vetoed)}"/>`;
    if (NAR) { if (vetoed) mark(x5, sy - 2, { sw: "sk-sw-veto", name: "Veto stood", tip: back("vetoed"), line: `${num(vetoed)} · ${pct(vetoed)} of bills` }); }
    else labels += label(x5 + nodeW + 8, sy + 8, [named("Veto stood", "vetoed"), `${num(vetoed)} · ${pct(vetoed)} of bills`]);
    bottom = Math.max(bottom, sy + (NAR ? 14 : 45), vy + h(allVetoes) + (NAR ? 14 : 50));
    lowest = Math.max(lowest, sy + (NAR ? 12 : 30), vy + h(allVetoes) + 10);
  }
  lowest = Math.max(lowest, top + h(N[L3]) + 10, top + h(law) + (NAR ? 12 : 40));
  const inDrawn = branches.reduce((a, b) => a + b.n, 0);
  if (inDrawn) {
    // The ribbon along the bottom: each branch curves down to it at the next column, the first one lowest, each later one
    // on top; then they run level into the ending's block.
    const tt = branches.reduce((a, b) => a + b.t, 0), rb = Math.max(lowest + 10, top + h(N[0]) + 10) + tt;
    let y1 = rb, rib = "";
    const lerp = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
    // A band whose top edge is the given cubic segments ([[p0, c1, c2, p3], ...]) and whose bottom edge is t below it.
    const bandOf = (segs, t) => {
      const top_ = segs.map(([a, b, c, d], j) => `${j ? "" : `M${a[0]},${a[1]} `}C${b[0]},${b[1]} ${c[0]},${c[1]} ${d[0]},${d[1]}`).join(" ");
      const back = segs.slice().reverse().map(([a, b, c, d]) => `C${c[0]},${c[1] + t} ${b[0]},${b[1] + t} ${a[0]},${a[1] + t}`).join(" ");
      const last = segs[segs.length - 1][3];
      return `<path d="${top_} L${last[0]},${last[1] + t} ${back} Z"/>`;
    };
    branches.forEach((b, j) => {
      const p = y1 - b.t;
      const past = b.i && labelEnd[b.i - 1] ? labelEnd[b.i - 1] + 8 : 0;  // the previous exit's label, to run past
      if (past && past < b.xe - 4) {
        // Along under the grey exit band (its own curve, cut where it passes the label) ...
        const m = (b.x0 + b.xe) / 2, P = [[b.x0, b.s0], [m, b.s0], [m, b.eb], [b.xe, b.eb]];
        let lo = 0, hi = 1;
        for (let k = 0; k < 40; k++) { const u = (lo + hi) / 2, x = (1 - u) ** 3 * P[0][0] + 3 * (1 - u) ** 2 * u * P[1][0] + 3 * (1 - u) * u * u * P[2][0] + u ** 3 * P[3][0]; if (x < past) lo = u; else hi = u; }
        const u = lo, a = lerp(P[0], P[1], u), bb = lerp(P[1], P[2], u), c = lerp(P[2], P[3], u), d = lerp(a, bb, u), e = lerp(bb, c, u), f = lerp(d, e, u);
        // ... then down onto the top of the ribbon, past the exit's own block and under its label.
        const xl = b.xe + 46, cm = (f[0] + xl) / 2, slope = (e[1] - d[1]) / ((e[0] - d[0]) || 1);  // (leaving along the curve it was on: no kink)
        rib += bandOf([[P[0], a, d, f], [f, [cm, f[1] + slope * (cm - f[0])], [cm, p], [xl, p]]], b.t) + `<rect x="${xl}" y="${p}" width="${lawX - xl}" height="${b.t}"/>`;
      } else rib += band(b.x0, b.s0, b.s0 + b.t, b.xe, p, p + b.t, "") + `<rect x="${b.xe}" y="${p}" width="${lawX - b.xe}" height="${b.t}"/>`;
      y1 = p;
    });
    // (One group with one opacity, so where the parts meet there is no seam or darker overlap.)
    g += `<g class="sk-in">${rib}</g><rect class="sk-lawn" x="${lawX}" y="${y1}" width="${nodeW}" height="${tt}"/>`;
    const tip = "A big bill that combines many smaller bills, often the budget.";
    if (NAR) mark(lawX, y1, { sw: "sk-sw-in", name: `Became law in an <span class="term" data-tip="${tip}" tabindex="0">omnibus</span> bill`, line: `${num(inDrawn)} · ${pct(inDrawn)} of bills` });
    else labels += label(lawX + nodeW + 8, y1 + 11, [`Became law in an <tspan class="term" data-tip="${tip}"><title>${tip}</title>omnibus</tspan> bill`, `${num(inDrawn)} · ${pct(inDrawn)} of bills`]);
    bottom = Math.max(bottom, rb + 12, y1 + (NAR ? 14 : 40));
  }
  const height = Math.max(bottom, top + H0) + 12;
  // The chart's numbers for a screen reader: each step's count and share, then laws and vetoes.
  const said = `How bills move from introduction to law: ${STEPS.map((t, i) => `${t.toLowerCase()} ${num(N[i])}${i ? ` (${pct(N[i])})` : ""}`).join(", ")}; became law ${num(law)} (${pct(law)})${inDrawn ? `; became law in an omnibus bill ${num(inDrawn)} (${pct(inDrawn)})` : ""}${allVetoes ? `; vetoed ${num(allVetoes)}${over ? `, ${num(over)} of them overridden` : ""}` : ""}.`;
  // Narrow: the endings, in the order of their numbers, each with its block's color (the committee's parts under it).
  const keyHtml = NAR ? `<ol class="sk-key">${key.map((it, j) => `<li><i class="sk-sw ${it.sw}">${j + 1}</i><span><b>${it.tip ? `<span class="term" data-tip="${it.tip}" tabindex="0">${it.name}</span>` : it.name}</b> ${it.line}${
    it.parts ? `<span class="sk-parts">${it.parts.map(([cls, pl, sh]) => `<span><i class="sk-sw sk-sw-${cls}"></i>${pl} ${sh}</span>`).join("")}</span>` : ""}</span></li>`).join("")}</ol>` : "";
  return `<div class="sankey${NAR ? " narrow" : ""}"><svg viewBox="0 0 ${VW} ${height}" role="img" aria-label="${esc(said.replace(/&lt;/g, "<"))}">${g}${labels}</svg>${keyHtml}</div>`;
}

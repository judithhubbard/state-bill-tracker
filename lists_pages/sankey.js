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
// Two strands (o.strand, 2026-12-22, the owner: Chicago's Mayor's and Alderpersons' ordinances): {odds: the top group's
// odds, same shape; names: ["The Mayor’s", "Alderpersons’"] for the strands; key: the legend's two names; of: ["the
// Mayor’s", "Alderpersons’"] after a share}. The top group's part of each band is drawn again over it, so it shows darker
// in the band's own color (the bands are translucent), and the group's numbers go beside each exit and the law.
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
  const ST = o.strand && o.strand.odds ? o.strand : null, gs = (kk) => ((ST?.odds || {})[kk] || [0, 0])[0];
  const top = (NAR ? 14 * (Math.max(...stepLines.map((l) => l.length)) + 1) + 10 : 30) + (ST ? 26 : 0);
  // Bills that stopped but whose contents became law inside a larger bill (build_data.py's "in:<step>"; with one house, a
  // floor vote and a passage are one step) go down the step's exit with the bills that died there, a pale green strip
  // along the bottom of its grey band, into the exit's block (its bottom part pale green), and from there run down to one
  // ending at the bottom right, "Became law in an omnibus bill" (2026-12-01, the owner's design; 2026-12-03, the owner:
  // they went to the committee first, so the green leaves from "Died in committee", not past it). The exit's label and
  // share count only the bills that died there; the green strip carries its own share. (Bills that passed but became law
  // inside a larger bill, IN[L3], aren't drawn: a branch from the passed step down to the ending would cross the labels
  // between.)
  const IN = UNI ? [n("in:intro"), n("in:floor") + n("in:house"), n("in:both")] : [n("in:intro"), n("in:floor"), n("in:house"), n("in:both")];
  // Each step's branch leaves from its own exit, where those bills stopped, however thin (2026-12-03, the owner; it
  // replaces 2026-12-02's rule, which joined a branch under 4 units to the first step's route because Virginia's,
  // Minnesota's, DC's and Michigan's 2-unit branches looked like stray lines, and which now drew bills that passed a house
  // out of "Died in committee"). Each is drawn at its true width (a branch under 1 unit as a fine line, sk-inl, so it
  // still shows); the least width, MIN_IN, applies once, to the merged ribbon and the ending, never branch by branch
  // (2026-12-03, the owner: thickened branches added up to "an unrepresentatively large final share"). DRAWN: the bills
  // each step's branch carries; the ending counts them all.
  // Under 1% of the chart's bills, they aren't drawn at all: one line under the chart says how many (2026-12-03, the
  // owner: California's 15 bills of 4,735).
  const GN = !ST ? null : UNI ? [gs("intro"), gs("floor"), gs("both")] : [gs("intro"), gs("floor"), gs("house"), gs("both")];
  const GIN = !ST ? null : UNI ? [gs("in:intro"), gs("in:floor") + gs("in:house"), gs("in:both")] : [gs("in:intro"), gs("in:floor"), gs("in:house"), gs("in:both")];
  const glaw = ST ? (ST.odds.intro || [0, 0])[1] : 0;
  const inAll = IN.slice(0, L3).reduce((s_, v) => s_ + v, 0), inFew = inAll > 0 && inAll / N[0] < 0.01;
  const DRAWN = IN.slice(0, L3).map((v) => (inFew ? 0 : v)), MIN_IN = 3;
  const tIn = (v) => (v ? v * k : 0);
  // Each drawn branch from its exit's block: {x0: the block's right side, a: the green part's top, t: its width, n,
  // foot: where its exit's label is beside the green part, the label's lowest point (its curve comes down below it
  // first and the label moves right of that; room: how far it can), else 0; put: which of later draws that label}.
  // Each curves smoothly down to the ribbon: no straight drops (the owner, 2026-12-03).
  const branches = [];
  let hair = "";  // the fine lines along branches under 1 unit
  const later = [];  // exits' labels drawn once the ribbon's place is known (put, below)
  const fine = (t) => t > 0 && t < 1;
  const mid = (x0, y0, x1, y1) => { const m = (x0 + x1) / 2; return `M${x0},${y0} C${m},${y0} ${m},${y1} ${x1},${y1}`; };
  // What the ribbon must pass under: [right end, lowest point] of each thing drawn above it. A branch runs level from
  // its exit's block when nothing to its right reaches down to its level, else it curves down just below the lowest
  // such thing (2026-12-03, the owner: no step down with nothing in the way).
  const obs = [];
  const ob = (x1, y) => obs.push([x1, y]);
  // (How far a branch may run before it reaches the ribbon: less than a column, so the branches join in order.)
  // When there were vetoes, the veto is a step of its own: two narrower columns after "Passed both houses".
  const over = n("overridden"), allVetoes = vetoed + over, signed = law - over;
  const xs = [0, 1, 2, 3, 4, 5].map((i) => (NAR ? 2 : 6) + i * colGap);
  if (allVetoes && !NAR) xs.splice(L3 + 1, 1, xs[L3] + 150, xs[L3] + 300);
  const lawX = xs[L3 + (allVetoes ? 2 : 1)];  // the last column: "Became law", and the omnibus ending under it
  const RUN = Math.min(90, colGap - 14);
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
  const key = [], endings = key;  // (endings: the same list, where an exit's own key, its name's, hides it)
  const mark = (x, y, item) => { key.push(item); labels += `<text class="sk-num" x="${x + nodeW + 3}" y="${y + 9}">${key.length}</text>`; };
  // The two shares at a split: the upper one centred on its band, the lower one just under it. On a thin band the lower
  // one is pushed down so the two never overlap (Congress's "Passed one house": 33% and 67% were drawn on top of each other).
  const split = (x, hUp, upper, lower) => { const y1 = top + Math.max(hUp / 2 + 4, 12), y2 = Math.max(top + hUp + 16, y1 + 15);
    return `<text class="sk-p" x="${x}" y="${y1}">${upper}</text><text class="sk-p" x="${x}" y="${y2}">${lower}</text>`; };
  // Two strands: each group's share that became law, with its swatch (the top group's drawn twice, as on its bands), under
  // "Became law"; on a phone, in its line; and the legend over the chart.
  const pctOf = (v, d) => (d ? `${Math.round((v / d) * 100)}%` : "–");
  const sw = (x, y, two) => `<rect class="sk-law" x="${x}" y="${y}" width="11" height="11" rx="2"/>${two ? `<rect class="sk-law sk-g" x="${x}" y="${y}" width="11" height="11" rx="2"/>` : ""}`;
  const strandLaw = (x, y) => !ST ? "" : [0, 1].map((j) => { const [d, l] = j ? [N[0] - GN[0], law - glaw] : [GN[0], glaw];
    return sw(x, y + j * 18 - 9, !j) + `<text class="sk-l" x="${x + 17}" y="${y + j * 18}"><tspan class="sk-b">${pctOf(l, d)}</tspan> of ${ST.of[j]}</text>`; }).join("");
  const strandNar = () => (!ST ? "" : `: ${pctOf(glaw, GN[0])} of ${ST.of[0]}, ${pctOf(law - glaw, N[0] - GN[0])} of ${ST.of[1]}`);
  if (ST) {
    const ly = NAR ? 12 : 14;
    labels += `<rect class="sk-go" x="${xs[0]}" y="${ly - 10}" width="12" height="12" rx="2"/><rect class="sk-go sk-g" x="${xs[0]}" y="${ly - 10}" width="12" height="12" rx="2"/>`
      + `<text class="sk-l" x="${xs[0] + 18}" y="${ly}">${ST.key[0]}</text>`;
    const x2 = xs[0] + 18 + ST.key[0].length * 6.4 + 22;
    labels += `<rect class="sk-go" x="${x2}" y="${ly - 10}" width="12" height="12" rx="2"/><text class="sk-l" x="${x2 + 18}" y="${ly}">${ST.key[1]}</text>`;
  }
  for (let i = 0; i <= L3; i++) {
    // (The first step's node reaches down to its branch's foot, which a thin branch's least width can put a little lower.)
    const foot = i ? 0 : h(N[1]) + h(N[0] - N[1] - IN[0]) + tIn(DRAWN[0]);
    g += `<rect class="sk-node" x="${xs[i]}" y="${top}" width="${nodeW}" height="${Math.max(h(N[i]), foot)}"/>`;
    if (NAR) labels += [...stepLines[i], num(N[i])].map((l, j, a) => `<text class="sk-l${j < a.length - 1 ? " sk-b" : ""}" x="${xs[i]}" y="${top - 8 - (a.length - 1 - j) * 14}">${l}</text>`).join("");
    else labels += `<text class="sk-l" x="${xs[i]}" y="${top - 10}"><tspan class="sk-b">${STEPS[i]}</tspan> ${num(N[i])}</text>`;
    if (i === L3) break;
    g += band(xs[i] + nodeW, top, top + h(N[i + 1]), xs[i + 1], top, top + h(N[i + 1]), "sk-go");
    if (ST) g += band(xs[i] + nodeW, top, top + GN[i + 1] * k, xs[i + 1], top, top + GN[i + 1] * k, "sk-go sk-g");
    // On each band: the share of the bills at this step that went this way.
    const ti = tIn(DRAWN[i]), out = N[i] - N[i + 1] - IN[i], ex = xs[i + 1];
    const s0 = top + h(N[i + 1]) + h(out);  // where the green strip runs at the step, under the bills that died
    if (ST) {
      // (Two strands: their names and counts on the first band, in place of the shares; on a phone only the legend names
      // them, "Alderpersons' 2,504" running into the next column, the review of 2026-12-22.)
      const gt = GN[1] * k, rt = h(N[1]) - gt;
      if (i === 0 && !NAR && gt >= 13) labels += `<text class="sk-p" x="${xs[0] + nodeW + 6}" y="${top + gt / 2 + 4}">${ST.names[0]} ${num(GN[0])}</text>`;
      if (i === 0 && !NAR && rt >= 13) labels += `<text class="sk-p" x="${xs[0] + nodeW + 6}" y="${top + gt + rt / 2 + 4}">${ST.names[1]} ${num(N[0] - GN[0])}</text>`;
    } else {
      // The shares at the split; the exit's is kept off the green strip under it.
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
    const a = exitTop + h(out);  // the exit block's green part's top
    bottom = Math.max(bottom, exitTop + Math.max(h(out) + ti, NAR ? 14 : (i === 0 && cfate ? 137 : 50) + (ST ? 30 : 0)));
    ob(ex + nodeW, a + ti);
    g += band(xs[i] + nodeW, top + h(N[i + 1]), s0, ex, exitTop, a, "sk-out");
    const gout = ST ? Math.max(0, GN[i] - GN[i + 1] - GIN[i]) : 0;
    if (gout) g += band(xs[i] + nodeW, top + h(N[i + 1]), top + h(N[i + 1]) + gout * k, ex, exitTop, exitTop + gout * k, "sk-out sk-g");
    // (Each group on a line of its own: on one line it ran into the next exit's label.)
    const gLines = ST ? [`${ST.names[0]} ${num(gout)}`, `${ST.names[1]} ${num(out - gout)}`] : [], gLine = gLines.join(" · "), gh2 = ST ? 30 : 0;
    if (ti) {
      g += band(xs[i] + nodeW, s0, s0 + ti, ex, a, a + ti, "sk-in") + `<rect class="sk-inn" x="${ex}" y="${a}" width="${nodeW}" height="${ti}"/>`;
      if (fine(ti)) hair += `<path d="${mid(xs[i] + nodeW, s0 + ti / 2, ex, a + ti / 2)} L${ex + nodeW},${a + ti / 2}"/>`;
      // Its share, as on the other bands, where the strip is thick enough to hold it (else the ending carries the number).
      if (ti >= 13) labels += `<text class="sk-p" x="${xs[i] + nodeW + (NAR ? 4 : 6)}" y="${s0 + ti / 2 + 4}">${pct(DRAWN[i], N[i])}</text>`;
    }
    // The exit's label's lowest point (its committee parts' below it): where it's beside the green part, the branch curves
    // down before it, and the label moves right of that curve.
    const [name, key] = EXITS[i], parted = i === 0 && cfate && !exits;
    const PARTS = parted ? [["none", "Never acted on", "sk-c0"], ["amended", "Revised by the sponsor, never voted on", "sk-c1"], ["held", heldLabel || "Held without a vote", "sk-c2"], ["defeated", "Voted down", "sk-c4"], ["passed", "Passed one committee, died in the next", "sk-c3"]]
      .filter(([pk]) => (cfate[pk] || [0])[0] > 0) : [];
    const tot = PARTS.reduce((s, [pk]) => s + ((cfate[pk] || [0])[0]), 0) || 1;
    const partShare = (cn) => (cn && cn / tot < 0.005 ? `(${num(cn)} bills)` : pct(cn, tot));
    // (Died in committee's parts, one line each; where the next exit's branch goes down at the next column (Minnesota,
    // Virginia), they wrap to end before it.)
    const room = DRAWN[i + 1] > 0;
    const partsAt = (sh, y0) => {
      const maxCh = room ? Math.floor((xs[i + 2] - 12 - (ex + nodeW + 22 + sh)) / 5.7) : 99;
      let yy = y0, widest = 0;
      const html = PARTS.map(([pk, pl, cls]) => { const [cn] = cfate[pk] || [0], ls = wrap(`${pl} ${partShare(cn)}`, maxCh);
        // (Never the share alone on its line: "Passed by indefinitely" / "11%" becomes "Passed by" / "indefinitely 11%".)
        if (ls.length > 1 && ls[ls.length - 1] === partShare(cn)) { const prev = ls[ls.length - 2].split(" ");
          if (prev.length > 1) { ls[ls.length - 1] = `${prev.pop()} ${ls[ls.length - 1]}`; ls[ls.length - 2] = prev.join(" "); } }
        widest = Math.max(widest, ...ls.map((l) => l.length));
        const o_ = `<rect class="${cls}" x="${ex + nodeW + 8 + sh}" y="${yy - 8}" width="9" height="9"/>` + ls.map((l, j) => `<text class="sk-l" x="${ex + nodeW + 22 + sh}" y="${yy + j * 14}">${l}</text>`).join("");
        yy += 14 * (ls.length - 1) + 17;
        return o_; }).join("");
      return [html, yy, widest];
    };
    // Where the label is beside the green part, the branch can't run under it: the label (on a phone, its number) moves
    // right of where the branch's curve has come down below it, which is known once the ribbon's place is (later, below),
    // and the branch runs along under it (Died in committee's parts too) before it curves down any further (2026-12-03,
    // the owner). maxSh: how far right it can go, before the next column's label (or, for parts free to run on, 90).
    const lw = NAR ? 12 : Math.max(name.length * 6.3, `${num(out)} · ${pct(out)} of bills`.length * 5.7, ...gLines.map((l) => l.length * 5.7));
    const maxSh = parted && !NAR && !room ? 90 : Math.max(0, colGap - 16 - lw - 8);
    const foot0 = NAR ? exitTop + 12 : parted ? partsAt(0, exitTop + 58 + gh2)[1] - 12 : exitTop + 30 + gh2;
    const beside = ti > 0 && foot0 + 3 > a;
    // (The parts wrap more when moved right: the lowest they can reach.)
    // (Beside the green part, the parts start a little higher, closer under the name, so the curve has less to clear.)
    const pTop = (beside ? 46 : 58) + gh2;
    const [, yyMax, widestMax] = parted && !NAR ? partsAt(beside ? maxSh : 0, exitTop + pTop) : [0, 0, 0];
    const labelFoot = parted && !NAR ? yyMax - 12 : foot0;
    if (ti) branches.push({ x0: ex + nodeW, a, t: ti, n: DRAWN[i], foot: beside ? labelFoot : 0, room: (NAR ? 3 : 8) + maxSh - 4 });
    // (The label's right end, estimated: about 6.3 units a bold character, 5.7 a plain one; on a phone, its number.)
    const lx = ex + nodeW + 8, sh0 = beside ? maxSh : 0;
    if (NAR) ob(lx + sh0 + 7, exitTop + 12);
    else if (!parted) ob(lx + sh0 + lw, exitTop + 31 + gh2);
    else ob(lx + sh0 + Math.max(lw, 14 + widestMax * 5.7), yyMax - 13);
    const item = { sw: "sk-sw-exit", name, tip: back(key), line: `${num(out)} · ${pct(out)} of bills${NAR && ST ? ` (${gLine})` : ""}` };
    if (parted) {
      // Died in committee, in four parts.
      let y = exitTop;
      PARTS.forEach(([pk, , cls]) => { const hh = h(out) * ((cfate[pk] || [0])[0] / tot); g += `<rect class="${cls}" x="${ex}" y="${y}" width="${nodeW}" height="${hh}"/>`; y += hh; });
      item.parts = PARTS.map(([pk, pl, cls]) => [cls, pl, partShare((cfate[pk] || [0])[0])]);
    } else g += `<rect class="sk-exit" x="${ex}" y="${exitTop}" width="${nodeW}" height="${h(out)}"/>`;
    // (On a phone the key keeps the exits' order: the number is given here, drawn where it goes.)
    const no = NAR ? endings.push(item) : 0;
    const et = exitTop;  // (exitTop moves on with the loop; a label drawn later needs its own)
    const put = (sh) => {
      sh = Math.min(sh, maxSh);
      if (NAR) labels += `<text class="sk-num" x="${ex + nodeW + 3 + sh}" y="${et + 9}">${no}</text>`;
      else {
        labels += label(lx + sh, et + 11, [named(name, key), item.line, ...gLines]);
        if (parted) {
          const [html, yy] = partsAt(sh, et + pTop);
          labels += html;
          bottom = Math.max(bottom, yy);
        }
      }
    };
    if (beside) { later.push(put); branches[branches.length - 1].put = later.length - 1; }
    else put(0);
  }
  // Passed both houses: signed, or vetoed. A veto is a step of its own (the governor said no); from it, the legislature
  // overrides it (back into "Became law") or the veto stands. Without vetoes the chart keeps five columns.
  if (!allVetoes) {
    const x4 = xs[L3 + 1];
    g += band(xs[L3] + nodeW, top, top + h(law), x4, top, top + h(law), "sk-law");
    if (ST) g += band(xs[L3] + nodeW, top, top + glaw * k, x4, top, top + glaw * k, "sk-law sk-g");
    if (!ST && (!NAR || h(law) >= 13)) labels += `<text class="sk-p" x="${xs[L3] + nodeW + 6}" y="${top + Math.max(h(law) / 2 + 4, 12)}">${pct(law, N[L3])}</text>`;
    g += `<rect class="sk-lawn" x="${x4}" y="${top}" width="${nodeW}" height="${h(law)}"/>`;
    if (NAR) mark(x4, top, { sw: "sk-sw-law", name: "Became law", line: `${num(law)} · ${pct(law)} of bills${strandNar()}` });
    else { labels += label(x4 + nodeW + 8, top + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`]) + strandLaw(x4 + nodeW + 8, top + 41); }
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
    if (ST) {
      // (The top group's part of each: its signed laws, its vetoes, the ones overridden and the ones that stood.)
      const gOver = gs("overridden"), gStood = gs("vetoed"), gAll = gOver + gStood, gSigned = glaw - gOver, s1 = top + h(signed);
      g += band(xs[L3] + nodeW, top, top + gSigned * k, x5, top, top + gSigned * k, "sk-law sk-g");
      if (gAll) g += `<rect class="sk-veto sk-g" x="${xs[L3] + nodeW}" y="${s1}" width="${vetoEnd - xs[L3] - nodeW}" height="${gAll * k}"/>`
        + band(vetoEnd, s1, s1 + gAll * k, x4, vy, vy + gAll * k, "sk-veto sk-g");
      if (gOver) g += band(x4 + nodeW, vy, vy + gOver * k, x5, s1, s1 + gOver * k, "sk-law sk-g");
      if (gStood) g += band(x4 + nodeW, vy + h(over), vy + h(over) + gStood * k, x5, sy, sy + gStood * k, "sk-veto sk-g");
    }
    if (!NAR && !ST) labels += split(xs[L3] + nodeW + 6, h(signed), `${pct(signed, N[L3])} became law`, vetoText);
    else if (h(signed) >= 13) labels += `<text class="sk-p" x="${xs[L3] + nodeW + 4}" y="${top + h(signed) / 2 + 4}">${pct(signed, N[L3])} became law</text>`;
    g += `<rect class="sk-veton" x="${x4}" y="${vy}" width="${nodeW}" height="${h(allVetoes)}"/>`;
    // On the veto's two branches: how many the legislature overrode, and how many stood.
    if (over && !NAR) labels += `<text class="sk-p" x="${x4 + nodeW + 6}" y="${vy - 6}">${num(over)} overridden</text>`;
    g += `<rect class="sk-lawn" x="${x5}" y="${top}" width="${nodeW}" height="${h(law)}"/>`;
    if (NAR) mark(x5, top, { sw: "sk-sw-law", name: "Became law", line: `${num(law)} · ${pct(law)} of bills${over ? `, ${num(over)} over ${exec}'s veto` : ""}${strandNar()}` });
    else labels += label(x5 + nodeW + 8, top + 11, ["Became law", `${num(law)} · ${pct(law)} of bills`,
      over ? `${num(over)} over ${exec}'s veto` : ""]) + strandLaw(x5 + nodeW + 8, top + 41 + (over ? 15 : 0));
    g += `<rect class="sk-veton" x="${x5}" y="${sy}" width="${nodeW}" height="${h(vetoed)}"/>`;
    if (NAR) { if (vetoed) mark(x5, sy - 2, { sw: "sk-sw-veto", name: "Veto stood", tip: back("vetoed"), line: `${num(vetoed)} · ${pct(vetoed)} of bills` }); }
    else labels += label(x5 + nodeW + 8, sy + 8, [named("Veto stood", "vetoed"), `${num(vetoed)} · ${pct(vetoed)} of bills`]);
    bottom = Math.max(bottom, sy + (NAR ? 14 : 45), vy + h(allVetoes) + (NAR ? 14 : 50));
    ob(VW, sy + (NAR ? 12 : 30)); ob(VW, vy + h(allVetoes) + 10);
  }
  ob(VW, top + h(N[L3]) + 10); ob(VW, top + h(law) + (NAR ? 12 : 40));
  if (ST && !NAR) { ob(VW, top + 80); bottom = Math.max(bottom, top + 84); }
  const inDrawn = branches.reduce((a, b) => a + b.n, 0);
  if (inDrawn) {
    // The ribbon along the bottom: each branch curves down to it from its exit's block, the first one lowest, each later
    // one on top; then they run level into the ending's block. Where branches have joined, the ribbon is their true
    // merged width or MIN_IN, whichever is more (Tj below); its bottom (rb) is the highest that keeps every branch at or
    // below its own block's green part and 10 below anything to its right, so a branch with nothing in its way runs level.
    let rb = 0, sum = 0;
    const T = branches.map((b) => Math.max(sum += b.t, MIN_IN));
    branches.forEach((b, j) => {
      const clear = Math.max(b.a, ...obs.filter(([x1]) => x1 > b.x0).map(([, y]) => y + 10));
      rb = Math.max(rb, clear + T[j]);
    });
    // Each branch curves down from its block to the ribbon, landing with its top on the ribbon's new top (where the least
    // width already covers it, inside it), before the next branch's block. Its curve's two control points are c1 after
    // its start and c2 before its end: both at the middle, a plain S, unless its label is beside it; then c1 is shorter,
    // as much as it takes for the curve to come down below the label within the room the label can move right.
    const Y = (u) => 3 * u * u - 2 * u * u * u;
    const X = (u, L, c1, c2) => 3 * (1 - u) * (1 - u) * u * c1 + 3 * (1 - u) * u * u * (L - c2) + u * u * u * L;
    let rib = "";
    branches.forEach((b, j) => {
      const p = rb - T[j], { x0, a, t } = b, lim = (j + 1 < branches.length ? branches[j + 1].x0 - nodeW : lawX) - 8;
      let L = p - a < 0.5 ? 0 : Math.max(20, Math.min(lim - x0, 180, Math.max(40, (p - a) * 1.1)));
      let c1 = L / 2, past = 0;
      if (L && b.foot) {
        // (u: where the curve's top edge has come down below the label; past: how far right it is there.)
        let lo = 0, hi = 1;
        for (let k = 0; k < 30; k++) { const u = (lo + hi) / 2; if (a + (p - a) * Y(u) < b.foot + 3) lo = u; else hi = u; }
        for (const f of [0.5, 0.4, 0.3, 0.22, 0.15, 0.1, 0.05]) { c1 = L * f; past = X(hi, L, c1, L / 2); if (past <= b.room) break; }
        // (Still too far: a shorter curve, steeper, rather than one through the label.)
        if (past > b.room) { const r = Math.max(b.room, 12) / past; L *= r; c1 *= r; past *= r; }
      }
      const xl = x0 + L;
      if (L) {
        rib += `<path d="M${x0},${a} C${x0 + c1},${a} ${xl - L / 2},${p} ${xl},${p} L${xl},${p + t} C${xl - L / 2},${p + t} ${x0 + c1},${a + t} ${x0},${a + t} Z"/>`;
        if (fine(t)) hair += `<path d="M${x0},${a + t / 2} C${x0 + c1},${a + t / 2} ${xl - L / 2},${p + t / 2} ${xl},${p + t / 2}"/>`;
      }
      b.rib = [xl, p];
      // Its label goes just right of where the curve has come down below it.
      if (b.put !== undefined) later[b.put](Math.max(0, Math.ceil(past + 4 - (NAR ? 3 : 8))));
    });
    // (The ribbon: from each branch's landing to the next one's, the merged width so far.)
    branches.forEach((b, j) => { const [xl, p] = b.rib, x1 = j + 1 < branches.length ? branches[j + 1].rib[0] : lawX;
      rib += `<rect x="${xl}" y="${p}" width="${x1 - xl}" height="${T[j]}"/>`; });
    const y1 = rb - T[T.length - 1];
    // (One group with one opacity, so where the parts meet there is no seam or darker overlap.)
    g += `<g class="sk-in">${rib}</g>${hair ? `<g class="sk-inl">${hair}</g>` : ""}<rect class="sk-lawn" x="${lawX}" y="${y1}" width="${nodeW}" height="${T[T.length - 1]}"/>`;
    const tip = "A big bill that combines many smaller bills, often the budget.";
    if (NAR) mark(lawX, y1, { sw: "sk-sw-in", name: `Became law in an <span class="term" data-tip="${tip}" tabindex="0">omnibus</span> bill`, line: `${num(inDrawn)} · ${pct(inDrawn)} of bills` });
    else labels += label(lawX + nodeW + 8, y1 + 11, [`Became law in an <tspan class="term" data-tip="${tip}"><title>${tip}</title>omnibus</tspan> bill`, `${num(inDrawn)} · ${pct(inDrawn)} of bills`]);
    bottom = Math.max(bottom, rb + 12, y1 + (NAR ? 14 : 40));
  }
  const height = Math.max(bottom, top + H0) + 12;
  // The chart's numbers for a screen reader: each step's count and share, then laws and vetoes.
  const said = `How bills move from introduction to law: ${STEPS.map((t, i) => `${t.toLowerCase()} ${num(N[i])}${i ? ` (${pct(N[i])})` : ""}`).join(", ")}; became law ${num(law)} (${pct(law)}${ST ? `; ${pctOf(glaw, GN[0])} of ${ST.of[0]} ${num(GN[0])}, ${pctOf(law - glaw, N[0] - GN[0])} of ${ST.of[1]} ${num(N[0] - GN[0])}` : ""})${inDrawn ? `; became law in an omnibus bill ${num(inDrawn)} (${pct(inDrawn)})` : ""}${allVetoes ? `; vetoed ${num(allVetoes)}${over ? `, ${num(over)} of them overridden` : ""}` : ""}.`;
  // Narrow: the endings, in the order of their numbers, each with its block's color (the committee's parts under it).
  const keyHtml = NAR ? `<ol class="sk-key">${key.map((it, j) => `<li><i class="sk-sw ${it.sw}">${j + 1}</i><span><b>${it.tip ? `<span class="term" data-tip="${it.tip}" tabindex="0">${it.name}</span>` : it.name}</b> ${it.line}${
    it.parts ? `<span class="sk-parts">${it.parts.map(([cls, pl, sh]) => `<span><i class="sk-sw sk-sw-${cls}"></i>${pl} ${sh}</span>`).join("")}</span>` : ""}</span></li>`).join("")}</ol>` : "";
  const fewLine = inFew ? `${num(inAll)} more ${inAll === 1 ? "bill" : "bills"} became law inside ${inAll === 1 ? "a larger bill" : "larger bills"}.` : "";
  return `<div class="sankey${NAR ? " narrow" : ""}"><svg viewBox="0 0 ${VW} ${height}" role="img" aria-label="${esc(said.replace(/&lt;/g, "<"))}${fewLine ? " " + fewLine : ""}">${g}${labels}</svg>${keyHtml}${fewLine ? `<p class="sk-few">${fewLine}</p>` : ""}</div>`;
}

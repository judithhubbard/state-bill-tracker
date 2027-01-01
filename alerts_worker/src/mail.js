// The emails' and pages' words and looks (notes/email-alerts.md). Plain tables-free HTML that mail apps keep, and the same
// as plain text. No pictures, no tracking.
const SITE = "https://statebilltracker.org";
const FROM = "State Bill Tracker <bills@statebilltracker.org>", REPLY = "statebilltracker@gmail.com";
const T = "#00777e", I = "#132a2e", M = "#46575c", L = "#dde4e7";
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

export const page = (title, body) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>${esc(title)} · State Bill Tracker</title><style>
:root{color-scheme:light dark;--p:#f5f7f8;--s:#fff;--i:${I};--m:${M};--l:${L};--t:${T};--b:#fff}
@media(prefers-color-scheme:dark){:root{--p:#0f1a1c;--s:#162427;--i:#e6eef0;--m:#a5b5b9;--l:#2c3d41;--t:#5cc5cb;--b:#0f1a1c}}
body{margin:0;background:var(--p);color:var(--i);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:520px;margin:48px auto;padding:28px;background:var(--s);border:1px solid var(--l);border-radius:12px}
@media(max-width:560px){main{margin:0;border:0;border-radius:0}}
.site{font-weight:700;text-decoration:none;font-size:15px}h1{font-size:26px;line-height:1.2;margin:16px 0}a{color:var(--t)}small{color:var(--m)}
button,.b{display:inline-block;font:600 16px system-ui,sans-serif;min-height:44px;padding:10px 20px;box-sizing:border-box;border:0;border-radius:8px;background:var(--t);color:var(--b);text-decoration:none;cursor:pointer}
fieldset{border:0;padding:0;margin:0 0 16px}legend{font-weight:700;padding:0 0 6px}label{display:flex;gap:12px;padding:8px 0;align-items:flex-start}h2{font-size:18px;margin:28px 0 4px}.row{display:flex;justify-content:space-between;align-items:center;gap:16px;margin:0;border-bottom:1px solid var(--l);padding:4px 0}button.quiet{background:none;color:var(--t);padding:0 4px;text-decoration:underline;font-weight:400}input{width:20px;height:20px;margin:2px 0;accent-color:var(--t)}
</style></head><body><main><a class="site" href="/">State Bill Tracker</a>${body}</main></body></html>`;

const shell = (body) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head><body style="margin:0;padding:24px 16px;background:#ffffff;color:${I};font:16px/1.5 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif"><div style="max-width:560px;margin:0 auto">${body}</div></body></html>`;
const button = (url, t) => `<a href="${esc(url)}" style="display:inline-block;padding:11px 20px;border-radius:8px;background:${T};color:#ffffff;font-weight:600;text-decoration:none">${esc(t)}</a>`;
const SIGN = "State Bill Tracker";

// again: the address is signed up already, so this is signing in another browser (its stars join only after the click).
// To the site's own inbox when someone confirms (index.js's /emails/confirm), 2026-12-17.
export function newSubscriberMail(got, n) {
  const say = `Someone signed up for bill emails, about ${got}. Subscribers now: ${n}.`;
  return { from: FROM, to: [REPLY], subject: `New email subscriber (${n} in all)`, html: shell(`<p style="margin:0">${esc(say)}</p>`), text: `${say}\n` };
}
// To the site's own inbox when the morning ran out of room (index.js's shortfall(), 2026-12-22): what was left undone.
export function shortMail(s, sent, cap) {
  const lines = [];
  if (s.people) lines.push(`${s.people} ${s.people === 1 ? "person" : "people"} with news got no email today (${sent} sent; the cap is ${cap} a day). They get it tomorrow.`);
  if (s.states) lines.push(`${s.states} ${s.states === 1 ? "state's" : "states'"} news wasn't taken in, so emails about bills there waited.`);
  if (s.lists) lines.push(`${s.lists} followed ${s.lists === 1 ? "list wasn't" : "lists weren't"} read today (about 90 fit in a morning).`);
  if (s.legislators) lines.push(`${s.legislators} followed ${s.legislators === 1 ? "legislator wasn't" : "legislators weren't"} read today (about 100 fit in a morning).`);
  const say = "The bill emails ran out of room this morning:";
  return { from: FROM, to: [REPLY], subject: "Bill emails: some held over today",
    html: shell(`<p style="margin:0 0 12px">${esc(say)}</p>${lines.map((l) => `<p style="margin:0 0 8px">${esc(l)}</p>`).join("")}`),
    text: `${say}\n\n${lines.join("\n")}\n` };
}
// To the site's own inbox the first time in a day the sign-up emails reach their cap (index.js's signup, 2026-12-29):
// what to weigh. Many confirmed means real people (a paid plan); few means made-up addresses (leave the cap).
export function capMail(asked, joined) {
  const say = `Sign-ups reached today's cap of 40 sign-up and sign-in emails (${asked} sent today, ${joined} confirmed so far). Anyone else signing up today is asked to try tomorrow.`;
  const weigh = "If most of them confirm, these are real people and it may be time for Resend's paid plan; if few do, they're probably made-up addresses and the cap is doing its job. The readership page shows how many were turned away.";
  return { from: FROM, to: [REPLY], subject: "Bill emails: sign-ups reached today's cap",
    html: shell(`<p style="margin:0 0 12px">${esc(say)}</p><p style="margin:0">${esc(weigh)}</p>`), text: `${say}\n\n${weigh}\n` };
}
export function confirmMail(to, n, url, again = false) {
  const ask = again ? (n < 0 ? "You asked for emails about a list, on a browser where you hadn’t signed in." : `You asked to sign in on another browser${n > 0 ? ` and add ${n === 1 ? "the bill" : `the ${n} bills`} on its watchlist to your emails` : ""}.`)
    : n < 0 ? "You asked for an email when a bill on a list moves." : n ? `You asked for an email when ${n === 1 ? "the bill on your watchlist moves" : `one of the ${n} bills on your watchlist moves`}.` : "You asked for an email when a bill on your watchlist moves.";
  const no = again ? "Didn’t ask for this? Ignore it, and nothing changes." : "Didn’t ask for this? Ignore it, and you won’t hear from us again.";
  const yes = again ? "Yes, sign me in" : "Yes, email me";
  return { from: FROM, to: [to], reply_to: REPLY, subject: again ? "Sign in to your bill emails" : "Confirm your bill emails",
    html: shell(`<p style="margin:0 0 20px">${ask}</p><p style="margin:0 0 24px">${button(url, yes)}</p><p style="margin:0;color:${M};font-size:14px">${no}</p>`),
    text: `${ask}\n\n${yes}: ${url}\n\n${no}\n` };
}

const date = (d, long) => new Date(`${d.slice(0, 10)}T12:00:00Z`).toLocaleDateString("en-US", { timeZone: "UTC", month: "short", day: "numeric", ...(long ? { weekday: "long" } : {}) });
const clock = (w) => { const m = /T(\d\d):(\d\d)/.exec(w || ""); if (!m || m[1] + m[2] === "0000") return ""; const h = +m[1]; return ` at ${h % 12 || 12}${m[2] === "00" ? "" : `:${m[2]}`} ${h < 12 ? "a.m." : "p.m."}`; };
const committee = (c) => (/\bfloor\b|committee|calendar/i.test(c) ? c : `${c} Committee`);
// Which step is the biggest news (the smallest number), for the subject and a bill's order.
const RANK = { law: 0, veto: 1, override: 2, voters: 3, gov: 4, pass: 5, fail: 6, agree: 7, died: 8, ended: 8, agenda: 9, moved: 9, off: 9, comm: 10, amend: 11, memo: 12 };
const rank = (s) => RANK[s.kind] ?? 13;
const NAMES = { us: "Congress", dc: "DC" };
const spaced = (n) => n.replace(/^([A-Z]+)(\d)/, "$1 $2");
// (As the site writes it, lists_pages/billfacts.js's numText(): Maine's "HLD307" is LD 307, Vermont's "SPR3" PR 3, and a
// special session's "SJRXC201" JR 201.)
const shown = (st, n) => {
  const m = /^([A-Z]{2,})X[A-I](\d+)$/.exec(n);
  if (m) return `${st === "ms" ? m[1].replace(/^[HS](?=JR$)/, "") : m[1].replace(/^([HS])\1$/, "$1")} ${m[2]}`;
  return st === "me" ? spaced(n).replace(/^[HS]LD /, "LD ") : st === "vt" ? spaced(n).replace(/^SPR /, "PR ") : spaced(n);
};
const placed = (b) => `${NAMES[b.st] || b.st.toUpperCase()} ${shown(b.st, b.n)}`;
const mid = (w) => w.charAt(0).toLowerCase() + w.slice(1);
// A step as a sentence: "Passed the Senate, Dec 8." A meeting: "It's on the Senate Health Committee's agenda for Tuesday, Dec 15 at 10 a.m."
function sentence(s, b) {
  // (A meeting moved: "It’s now on the Senate Health Committee's agenda for Thursday, Dec 17, not Dec 15." One gone from
  // the agenda before its day: "It’s no longer on the ... agenda for Tuesday, Dec 15." The data can't tell a canceled
  // meeting from a bill taken off one, so neither is said.)
  if (s.kind === "moved" || s.kind === "off") {
    const [c, was] = s.kind === "moved" ? [s.words.slice(0, s.words.lastIndexOf("|")), s.words.slice(s.words.lastIndexOf("|") + 1)] : [s.words, ""];
    const m = s.kind === "moved" && (b.a || []).find(([w, x]) => x === c && w.slice(0, 10) === s.day);
    const where = /floor/i.test(c) ? `${c} calendar` : `${committee(c)} agenda`;
    return s.kind === "moved" ? `It’s now on the ${where} for ${date(s.day, true)}${m ? clock(m[0]) : ""}, not ${date(was)}.` : `It’s no longer on the ${where} for ${date(s.day, true)}.`;
  }
  // (The executive's letter posted after the signing or veto: "The governor’s veto letter is posted, Dec 29."; 2026-12-27.)
  if (s.kind !== "agenda") return `${s.words.replace(/[.…]+$/, "").replace(/^Approved with changes$/, "Approved by committee with changes")}, ${date(s.day)}.`;
  const m = (b.a || []).find(([w, c]) => c === s.words && w.slice(0, 10) === s.day);
  const when = `${date(s.day, true)}${m ? clock(m[0]) : ""}`;
  if (/floor/i.test(s.words)) return `It’s on the ${s.words} calendar for ${when}.`.replace(/\.\.$/, ".");
  return `It’s on the ${committee(s.words)} agenda for ${when}.`.replace(/\.\.$/, ".");
}
const SUBJECT = { law: "became law", veto: "was vetoed", gov: "is on the governor’s desk", voters: "was decided by the voters", fail: "failed a vote", agree: "has a new final version", died: "died",
  agenda: "has a date", moved: "has a new date", off: "is no longer on an agenda", ended: "died when the session ended", comm: "had a committee vote", amend: "was changed", override: "had a veto override vote" };
const about = (s) => (s.kind === "pass" ? mid(s.words) : s.kind === "gov" && /president|mayor/i.test(s.words) ? `went to ${/president/i.test(s.words) ? "the president" : "the mayor"}` : s.kind === "override" && /fail/i.test(s.words) ? "had a veto override fail"
  : s.kind === "memo" ? (/veto/.test(s.words) ? "has its veto letter" : "has its signing memo") : SUBJECT[s.kind] || "moved");
// Bills that died when their session ended, and nothing else new: one notice for each state's session, not an entry for
// each bill (2027-01-01, the owner, of eleven entries alike: "I'm not sure it's useful"). Each bill is a line with its title;
// no "Stop emails about this bill", since it's over. At most DIED_MAX named, the starred ones first (a legislator's may be
// hundreds).
const DIED_MAX = 30;
const STATES = { al: "Alabama", ak: "Alaska", az: "Arizona", ar: "Arkansas", ca: "California", co: "Colorado", ct: "Connecticut", de: "Delaware", dc: "DC Council", fl: "Florida", ga: "Georgia", hi: "Hawaii", id: "Idaho", il: "Illinois", in: "Indiana", ia: "Iowa", ks: "Kansas", ky: "Kentucky", la: "Louisiana", me: "Maine", md: "Maryland", ma: "Massachusetts", mi: "Michigan", mn: "Minnesota", ms: "Mississippi", mo: "Missouri", mt: "Montana", ne: "Nebraska", nv: "Nevada", nh: "New Hampshire", nj: "New Jersey", nm: "New Mexico", ny: "New York", nc: "North Carolina", nd: "North Dakota", oh: "Ohio", ok: "Oklahoma", or: "Oregon", pa: "Pennsylvania", ri: "Rhode Island", sc: "South Carolina", sd: "South Dakota", tn: "Tennessee", tx: "Texas", ut: "Utah", vt: "Vermont", va: "Virginia", wa: "Washington", wv: "West Virginia", wi: "Wisconsin", wy: "Wyoming" };
const nth = (n) => `${n}${n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"}`;
const sessionWords = (st, s) => (st === "us" ? `the ${nth((+s - 1789) / 2 + 1)} Congress` : `the ${STATES[st] || st.toUpperCase()} session`);
function diedNotices(bills) {
  return [...new Set(bills.map((b) => `${b.st}:${b.s}`))].map((g) => {
    const xs = bills.filter((b) => `${b.st}:${b.s}` === g), own = (b) => !(b.lists || []).length && !(b.by || []).length;
    xs.sort((a, b) => !own(a) - !own(b) || a.key.localeCompare(b.key, "en", { numeric: true }));
    return { n: xs.length, head: `${xs.length === 1 ? "A bill" : `${xs.length} bills`} you follow died when ${sessionWords(xs[0].st, xs[0].s)} ended`,
      note: `${xs.length === 1 ? "To be considered again, it has" : "To be considered again, a bill has"} to be introduced in the new ${xs[0].st === "us" ? "Congress" : "session"}, with a new number.`,
      bills: xs.slice(0, DIED_MAX), more: Math.max(0, xs.length - DIED_MAX) };
  });
}
// Bills filed again in a new session under a new number (2027-01-01, the owner): "is back as" only where the
// legislature's own record names the earlier bill (to.k); "may be back as" where the site matched them, with the new one's
// title and sponsor to judge by. The old number first in both (the owner: the order swapped was confusing).
function backLine(b, to) {
  const old = shown(b.st, b.key.split(":")[2]), now = shown(b.st, to.n), pl = NAMES[b.st] || b.st.toUpperCase();
  const from = to.l ? (b.st === "us" ? "from the last Congress" : "from last session") : `from the ${b.s} session`;
  return { k: to.k, u: `${SITE}/${b.st}/bill/${to.s}/${to.n}`, t: to.t || "", by: to.by || "", pl, now, old, from,
    is: to.k ? "is back as" : "may be back as", subject: `${pl} ${old} ${to.k ? "is" : "may be"} back as ${now}`,
    text: `${pl} ${old} ${from} ${to.k ? "is" : "may be"} back as ${now}.` };
}
// The one thing to do, on the bill's page: none once the bill is decided.
function action(b) {
  const meet = (b.a || []).find(([w, c]) => !/floor/i.test(c));
  if (meet && b.x && b.x[0] === "comm") return "Write to the committee";
  return { comm: "Write to the committee chair", floor: "Write to your legislator", gov: "Write to the governor", agree: "Write to your legislator" }[(b.x || [])[0]] || "";
}
// What a person signed up for, as a sentence: "You signed up for emails about your watchlist and the list "Earth", up
// to once a day." (the owner, 2026-12-10). who: {often, stars, lists: [titles], members: [legislators' names with title],
// govs: [governors' names with title, followed: "the bills sent to Gov. Kathy Hochul"]}.
export function signedUp({ often = "d", stars = 1, lists = [], members = [], govs = [] } = {}) {
  const names = lists.length > 2 ? `${lists.length} lists` : lists.length ? `the list${lists.length > 1 ? "s" : ""} ${lists.map((t) => `“${t || "Untitled list"}”`).join(" and ")}` : "";
  const people = members.length > 2 ? `the bills of ${members.length} legislators` : members.length ? `bills by ${members.join(" and ")}` : "";
  const sent = govs.length ? `the bills sent to ${govs.join(" and ")}` : "";
  const parts = [stars || !(names || people || sent) ? "your watchlist" : "", names, people, sent].filter(Boolean);
  const what = parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}` : parts[0];
  return `You signed up for emails about ${what}, ${often === "w" ? "once a week, on Mondays" : "up to once a day"}.`;
}
// The contribution line (2026-12-17, the owner: "Chip in", never "Donate": the site isn't a charity), once a week at
// most (index.js). The link is site_meta.py's SUPPORT.
const CHIP = "https://buy.stripe.com/00w6oGfNWcyx4DI9R49EI00", CHIP_WORDS = "State Bill Tracker is free and run by one person.";
export function alertMail(to, bills, key, today, added = [], who = {}) {
  // (Filed again is its own block, and says more than that the old one died.)
  const back = [];
  for (const b of bills) {
    const to = b.steps.find((s) => s.to);
    if (!to) continue;
    back.push(backLine(b, to.to));
    b.steps = b.steps.filter((s) => s.kind !== "refiled" && s.kind !== "ended");
  }
  bills = bills.filter((b) => b.steps.length);
  for (const b of bills) {
    // (The whole title, but for the few that run on past 400 characters: ended at a whole word.)
    if (b.t.length > 400) b.t = `${b.t.slice(0, 400).replace(/\s+\S*$/, "").replace(/[,;:]$/, "")}…`;
    b.steps.sort((x, y) => rank(x) - rank(y) || y.day.localeCompare(x.day));
    b.over = b.steps.some((s) => ["law", "veto", "died", "ended", "voters", "memo"].includes(s.kind)) && !(b.x && b.x[0]);
    b.act = b.over ? "" : action(b);
    if (b.st === "us") b.act = b.act.replace("the governor", "the president").replace("your legislator", "your member of Congress");
    if (b.st === "dc") b.act = b.act.replace("the governor", "the mayor").replace("your legislator", "your councilmember");
  }
  const died = diedNotices(bills.filter((b) => b.steps.every((s) => s.kind === "ended"))), nDied = died.reduce((n, g) => n + g.n, 0);
  const whole = bills;
  bills = bills.filter((b) => !b.steps.every((s) => s.kind === "ended"));
  // (What a person can act on first, then the biggest news.)
  bills.sort((a, b) => !a.act - !b.act || rank(a.steps[0]) - rank(b.steps[0]) || a.key.localeCompare(b.key));
  const big = [...bills].sort((a, b) => rank(a.steps[0]) - rank(b.steps[0]))[0], more = whole.length + back.length - 1;
  const k = encodeURIComponent(key), set = `${SITE}/emails/settings?k=${k}`, unsub = `${SITE}/emails/unsubscribe?k=${k}`;
  const items = bills.map((b) => {
    const all = b.steps.map((s) => sentence(s, b)).filter((x, i, a) => a.indexOf(x) === i).slice(0, 4);
    const changed = all.join(" "), first = all[0].replace(/^It’s on /, "On ").replace(/\.$/, ""), also = all.slice(1).join(" ");
    const next = b.over || !b.x ? "" : `${b.x[1]}${b.x[0] === "gov" && b.d >= today ? `, by about ${date(b.d)}` : ""}.`;
    return { b, changed, first, also, next, stop: `${SITE}/emails/stop?k=${k}&b=${encodeURIComponent(b.key)}` };
  });
  // (The bills a list's author added: "Added to Earth list: NY S 120, NY A 5"; a legislator followed's new bills: "New bills
  // by Sen. Zellnor Myrie: NY S 120", 2026-12-12; a governor followed's: "Sent to Gov. Kathy Hochul: NY S 120", 2026-12-14.)
  const groups = [...new Set(added.map((x) => `${x.by || 0}|${x.title}`))];
  const news = groups.map((g) => {
    const by = g[0], title = g.slice(2), xs = added.filter((x) => `${x.by || 0}|${x.title}` === g);
    return { head: by === "2" ? `Sent to ${title}` : by === "1" ? `New bill${xs.length === 1 ? "" : "s"} by ${title}` : `Added to ${title || "a list"}`, links: xs.map((x) => {
      const [st, s, n] = x.bill.split(":");
      return [placed({ st, n }), `${SITE}/${st}/bill/${s}/${n}`];
    }) };
  });
  const byOnly = added.length && added.every((x) => x.by === 1), heads = [...new Set(added.map((x) => x.title))];
  const sentOnly = added.length && added.every((x) => x.by === 2);
  const line = (x) => `<p style="margin:0 0 10px">${x}</p>`;
  const from = (b) => [b.lists && b.lists.length ? `on ${b.lists.join(", ")}` : "", b.by && b.by.length ? `by ${b.by.join(" and ")}` : ""].filter(Boolean).join(", ");
  const diedSubject = nDied === 1 ? `${placed(whole.find((b) => b.steps.every((s) => s.kind === "ended")))} died when the session ended` : died.length === 1 ? died[0].head : `${nDied} bills you follow died when their sessions ended`;
  const sureAll = back.every((x) => x.k), backHead = `${back.length === 1 ? "A bill" : `${back.length} bills`} you follow ${sureAll ? (back.length === 1 ? "is back" : "are back") : "may be back"}`;
  const backNote = `To get emails about ${back.length === 1 ? "the new bill" : "a new bill"}, open it and star it.`, backMore = Math.max(0, back.length - DIED_MAX);
  const backSubject = `${back.length === 1 ? back[0].subject : backHead}${nDied && back.length === 1 ? `, and ${nDied} more` : ""}`;
  const link = (x, t) => `<a href="${esc(x.u)}" style="color:${T};font-weight:600;text-decoration:none;white-space:nowrap">${esc(t)}</a>`;
  const backHtml = back.length ? `<div style="padding:0 0 18px;margin:0 0 18px;border-bottom:1px solid ${L}"><p style="margin:0 0 4px;font-size:17px;line-height:1.4"><b>${esc(backHead)}</b></p><p style="margin:0 0 14px;font-size:15px;color:${M}">${esc(backNote)}</p>${back.slice(0, DIED_MAX).map((x) => `<p style="margin:0 0 12px;font-size:15px;line-height:1.4">${esc(`${x.pl} ${x.old} ${x.from} ${x.is}`)} ${link(x, x.now)}.${x.t || x.by ? `<br><span style="color:${M}">${esc(x.t)}${x.by ? `${x.t ? " " : ""}(${esc(x.by)})` : ""}</span>` : ""}</p>`).join("")}${backMore ? `<p style="margin:0;font-size:15px;color:${M}">and ${backMore} more</p>` : ""}</div>` : "";
  const backText = back.length ? `${backHead}\n${backNote}\n\n${back.slice(0, DIED_MAX).map((x) => `${x.text}${x.t ? ` ${x.t}` : ""}${x.by ? ` (${x.by})` : ""}\n${x.u}\n`).join("")}${backMore ? `and ${backMore} more\n` : ""}` : "";
  const diedHtml = died.map((g) => `<div style="padding:0 0 18px;margin:0 0 18px;border-bottom:1px solid ${L}"><p style="margin:0 0 4px;font-size:17px;line-height:1.4"><b>${esc(g.head)}</b></p><p style="margin:0 0 14px;font-size:15px;color:${M}">${esc(g.note)}</p>${g.bills.map((b) => `<p style="margin:0 0 10px;font-size:15px;line-height:1.4"><a href="${esc(b.u)}" style="color:${T};font-weight:600;text-decoration:none;white-space:nowrap">${esc(placed(b))}</a>${b.t ? ` ${esc(b.t)}` : ""}${from(b) ? ` <span style="color:${M}">(${esc(from(b))})</span>` : ""}</p>`).join("")}${g.more ? `<p style="margin:0;font-size:15px;color:${M}">and ${g.more} more</p>` : ""}</div>`).join("");
  const diedText = died.map((g) => `${g.head}\n${g.note}\n\n${g.bills.map((b) => `${placed(b)}${b.t ? `: ${b.t}` : ""}${from(b) ? ` (${from(b)})` : ""}\n${b.u}\n`).join("")}${g.more ? `and ${g.more} more\n` : ""}`).join("\n");
  return { from: FROM, to: [to], reply_to: REPLY, subject: big ? `${placed(big)} ${about(big.steps[0])}${more ? `, and ${more} more` : ""}` : back.length ? backSubject : nDied ? diedSubject : sentOnly ? `${added.length === 1 ? "A bill was" : `${added.length} bills were`} sent to ${heads.length === 1 ? heads[0] : "the governors you follow"}` : byOnly ? `${added.length === 1 ? "A new bill" : `${added.length} new bills`} by ${heads.length === 1 ? heads[0] : "legislators you follow"}` : `${added.length === 1 ? "A bill was" : `${added.length} bills were`} added to ${heads.length === 1 ? heads[0] : "your lists"}`,
    headers: { "List-Unsubscribe": `<${unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" },
    // (The change leads, in the biggest words; the title is small under it; what to do is a plain link: the owner, 2026-12-10.)
    html: shell(items.map(({ b, first, also, next, stop }) => `<div style="padding:0 0 18px;margin:0 0 18px;border-bottom:1px solid ${L}"><p style="margin:0 0 4px;font-size:17px;line-height:1.4"><a href="${esc(b.u)}" style="color:${T};font-weight:600;text-decoration:none;white-space:nowrap">${esc(placed(b))}</a> <b>${esc(first)}</b></p>${b.t ? `<p style="margin:0 0 4px;font-size:15px;color:${M}">${esc(b.t)}</p>` : ""}${also ? `<p style="margin:0 0 4px;font-size:15px">${esc(also)}</p>` : ""}${next ? `<p style="margin:0 0 4px;font-size:15px">Next: ${esc(next)}</p>` : ""}${b.lists && b.lists.length ? `<p style="margin:0 0 4px;font-size:14px;color:${M}">On ${esc(b.lists.join(", "))}</p>` : ""}${b.by && b.by.length ? `<p style="margin:0 0 4px;font-size:14px;color:${M}">By ${esc(b.by.join(" and "))}</p>` : ""}<p style="margin:8px 0 0;font-size:14px">${b.act ? `<a href="${esc(`${b.u}?contact`)}" style="color:${T}">${esc(b.act)}</a><span style="color:${M}"> &nbsp;·&nbsp; </span>` : ""}<a href="${esc(stop)}" style="color:${M}">Stop emails about this bill</a></p></div>`).join("") + backHtml + diedHtml
      + news.map((x) => line(`<b>${esc(x.head)}:</b> ${x.links.map(([t, u]) => `<a href="${esc(u)}" style="color:${T}">${esc(t)}</a>`).join(", ")}`)).join("")
      // (Two groups: the site, then these emails and what can be done about them; the owner, 2026-12-10.)
      + `<p style="margin:0 0 20px;font-size:15px"><a href="${SITE}/your-bills/" style="color:${T}">See all your bills</a> on <a href="${SITE}/" style="color:${T}">${SIGN}</a></p>${who.chip ? `<p style="margin:0 0 20px;font-size:14px;color:${M}">${CHIP_WORDS} <a href="${CHIP}" style="color:${M}">Chip in</a> to keep it going.</p>` : ""}<p style="margin:0;color:${M};font-size:14px">${esc(signedUp(who))}<br><a href="${esc(set)}" style="color:${M}">Change the frequency</a> &nbsp;·&nbsp; <a href="${esc(unsub)}" style="color:${M}">Unsubscribe</a></p>`),
    text: items.map(({ b, changed, next, stop }) => `${placed(b)}${b.lists && b.lists.length ? ` (on ${b.lists.join(", ")})` : ""}${b.by && b.by.length ? ` (by ${b.by.join(" and ")})` : ""}${b.t ? `: ${b.t}` : ""}\n${b.u}\nWhat changed: ${changed}\n${next ? `Next: ${next}\n` : ""}${b.act ? `${b.act}: ${b.u}?contact\n` : ""}Stop emails about this bill: ${stop}\n`).join("\n") + (items.length && (backText || diedText) ? "\n" : "") + [backText, diedText].filter(Boolean).join("\n") + news.map((x) => `${x.head}: ${x.links.map(([t]) => t).join(", ")}\n`).join("") + `\nAll your bills: ${SITE}/your-bills/\n${who.chip ? `\n${CHIP_WORDS} Chip in to keep it going: ${CHIP}\n` : ""}\n${signedUp(who)}\nChange the frequency: ${set}\nUnsubscribe: ${unsub}\n${SIGN}: ${SITE}\n` };
}

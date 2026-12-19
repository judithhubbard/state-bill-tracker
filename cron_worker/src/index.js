// state-cron (2026-12-19, the owner): starts the usage watch every hour.
//
// GitHub's scheduled runs start late or are skipped (the usage watch's 30-minute schedule ran every 4-7 hours), so
// Cloudflare's timer starts .github/workflows/usage-watch.yml each hour at :07; that run checks the day's Cloudflare use
// and starts the readership page when it hasn't run in the last 30 minutes. GitHub's own schedules stay as a backup.
//
// GITHUB_TOKEN is a secret: a fine-grained token for judithhubbard/state-bill-tracker with only "Actions: read and
// write", with no expiry (the owner, 2026-12-19). If it's revoked the timer fails quietly (Cloudflare's Workers >
// state-cron > Logs).

const RUN = (wf) => `https://api.github.com/repos/judithhubbard/state-bill-tracker/actions/workflows/${wf}/dispatches`;

// Busy weeks, downloaded every hour, not every two (2026-12-19, the owner: the site should show news soon after it's
// out): on these UTC days each state named is started alone at even hours (:07), the lanes taking it at odd hours, and
// its publish follows; a second run of a state waits for the first (download.yml's concurrency). Ends by itself. Only
// states whose download asks for what changed (not Ohio's or Massachusetts', which read hundreds to 1,500 records every
// run, nor the District's, inside the LegiScan job): docs/hosting.md.
const HOURLY = [
  // New York: the governor's year-end decisions.
  { states: ["ny"], from: "2026-12-19", to: "2026-12-23" },
  { states: ["ny"], from: "2026-12-28", to: "2027-01-02" },
  // Congress's last weeks (the 119th ends Jan 3) and the 120th's first bills; Michigan's year-end session (ends Dec 31)
  // and the governor's 14 days after.
  { states: ["us", "mi"], from: "2026-12-19", to: "2027-01-16" },
];

async function start(env, wf, inputs) {
  const r = await fetch(RUN(wf), {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "statebilltracker.org",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    body: JSON.stringify(inputs ? { ref: "main", inputs } : { ref: "main" }),
  });
  if (!r.ok) throw new Error(`GitHub said ${r.status} for ${wf}: ${(await r.text()).slice(0, 300)}`);
}

export default {
  async scheduled(event, env) {
    if (!env.GITHUB_TOKEN) throw new Error("no GITHUB_TOKEN secret");
    const now = new Date(event.scheduledTime), day = now.toISOString().slice(0, 10);
    await start(env, "usage-watch.yml");
    if (now.getUTCHours() % 2 !== 0) return;
    const sts = [...new Set(HOURLY.filter((w) => day >= w.from && day <= w.to).flatMap((w) => w.states))];
    if (sts.length) await start(env, "download.yml", { states: sts.join(",") });
  },
};

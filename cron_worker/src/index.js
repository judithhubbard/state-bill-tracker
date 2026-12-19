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

// New York's governor's year-end decisions (2026-12-19, the owner: the site should show them soon after they're
// announced): on these UTC days New York is downloaded every hour, not every two. The quick lane takes it at odd hours
// (:21, about 45 minutes); this starts it alone at even hours (:07), and its publish follows. Ends by itself.
const NY_HOURLY = [["2026-12-19", "2026-12-23"], ["2026-12-28", "2027-01-02"]];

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
    if (now.getUTCHours() % 2 === 0 && NY_HOURLY.some(([a, b]) => day >= a && day <= b)) await start(env, "download.yml", { states: "ny" });
  },
};

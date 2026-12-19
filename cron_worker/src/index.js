// state-cron (2026-12-19, the owner): starts the usage watch every hour.
//
// GitHub's scheduled runs start late or are skipped (the usage watch's 30-minute schedule ran every 4-7 hours), so
// Cloudflare's timer starts .github/workflows/usage-watch.yml each hour at :07; that run checks the day's Cloudflare use
// and starts the readership page when it hasn't run in the last 30 minutes. GitHub's own schedules stay as a backup.
//
// GITHUB_TOKEN is a secret: a fine-grained token for judithhubbard/state-bill-tracker with only "Actions: read and
// write", with no expiry (the owner, 2026-12-19). If it's revoked the timer fails quietly (Cloudflare's Workers >
// state-cron > Logs).

const WORKFLOW_URL =
  "https://api.github.com/repos/judithhubbard/state-bill-tracker/actions/workflows/usage-watch.yml/dispatches";

export default {
  async scheduled(event, env) {
    if (!env.GITHUB_TOKEN) throw new Error("no GITHUB_TOKEN secret");
    const r = await fetch(WORKFLOW_URL, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "statebilltracker.org",
        "X-GitHub-Api-Version": "2022-11-28",
      },
      body: JSON.stringify({ ref: "main" }),
    });
    if (!r.ok) throw new Error(`GitHub said ${r.status}: ${(await r.text()).slice(0, 300)}`);
  },
};

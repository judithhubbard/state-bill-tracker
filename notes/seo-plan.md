# Search engines: a plan (2026-11-28)

For the owner to decide on; no code changed yet. Measured on the live site on 2026-11-28.

## Where things stand

**What the owner has set up (from her messages):** Google Search Console, statebilltracker.org verified as a Domain
property (2026-11-23); a Googlebot 403 on /us/ (2026-11-27): the live test passed, she requested indexing and validated
the fix (a one-off); sitemap.xml submitted 2026-11-29 (first status "Couldn't fetch": check it reads Success). albanybilltracker.org's forwarding pages carry a canonical link to
their statebilltracker.org/ny/ page (since 2026-11-18, forward/page.html in the AlbanyBillTracker repo; checked live
2026-11-30), so Google is told where each page moved. Links she
has added: her Substack About page links to the site (2026-11-29).

**Traffic is small and none of it comes from search yet.** GoatCounter, Oct 29 – Nov 28: about 200 page views.
Most come with no referrer (typed or bookmarked) or from our own pages, then albanybilltracker.org (the old New York
site's forwarding pages), Facebook, Bluesky and LinkedIn. No visits came from Google or Bing. The site launched Nov 21,
so that's expected, but it means everything below is about the next few months.

**What search engines can read today**
- `robots.txt` allows everything and names the sitemap.
- `sitemap.xml` lists about 8,800 addresses: legislator pages (8,200), issue pages (400), past sessions (120), state pages
  (54), governors' pages (51) and the front page. **No bill is in it.**
- Every page has a title, a description and a canonical address. www.statebilltracker.org shows the same pages but
  names statebilltracker.org as the real address, which is right. statebilltracker.com forwards with a temporary (302)
  redirect.
- No page has structured data (the schema.org markup search engines use to show, say, a bill's status in results).

**The biggest gap: bills have no page a search engine can index.** People search for bills ("NY S9276", "New York
chatbot toys bill"), but:
- A state page like /ny/ draws its 13,000 bills in the browser from data files. A search engine that reads the page sees
  the title, the header and the "Loading 13,846 bills…" frame: about 1,300 words, none of them a bill.
- A bill's own address, /ny/bill/S9276, has a good title and description for link previews, but its body is one link and
  a script that moves the visitor on to /ny/#S9276. Google treats that as a redirect to /ny/ (it ignores everything after
  "#"), so the bill's page itself is never indexed.

**Smaller problems found**
- Past sessions' pages name the wrong canonical address: /ny/2023 says its real address is /ny/2023.html, which
  Cloudflare redirects back to /ny/2023. Search engines get a loop of "which one is real?" (the "Page with redirect"
  report in Search Console comes partly from this).
- Legislator and governor pages' main heading is "New York Bill Tracker", not the person's name; their titles are fine
  ("Asm. Anna Kelles · New York Bill Tracker").
- Bill titles in previews are cut mid-word at about 120 characters ("...would otherwise b · New York").
- The front page is large (568 KB of HTML: the map's data is in the page).

## What people are likely to search, and which page could answer

| Search | Example | Page that could rank | Today |
|---|---|---|---|
| A bill number | "NY S9276", "texas HB 1289" | the bill's own page | not indexable |
| A bill's subject in a state | "new york chatbot toy ban bill" | the bill's own page | not indexable |
| An issue across states | "states banning phones in schools" | /issues/&lt;id&gt;/ | indexable, little text |
| An issue in one state | "minnesota data center bill" | the issue page filtered to a state, or the bill | partly |
| A legislator | "anna kelles bills" | the legislator's page | indexable, thin |
| Who represents me | "who is my state senator tompkins county" | the state page's "Find your legislators" | drawn in the browser only |
| How a state makes laws | "how a bill becomes law in new york" | the How tab | drawn in the browser only |

Bill searches are by far the most common kind for a site like this (each bill is one search; there are 100,000+ bills).

## Recommendations, most useful first

1. **Give every bill a real page.** Make /ny/bill/S9276 a readable page instead of a redirect: the number, title, status
   in plain words, "What it does", the sponsors, the history's main steps, the governor's decision, and a clear "Open in
   the tracker" button (people who arrive from Google land there; the tracker stays the place to act). The Pages Function
   that already answers these addresses can write the page from the data the site already publishes, so it adds no files
   to the deployment (Cloudflare's limit is 20,000 files).
   - *Effect:* the largest by far: every bill becomes findable by number and subject.
   - *Effort:* medium (a few days): the page's design (calm, like the shared-bill view), and reading a bill's details in
     the Function.
   - *Risks:* the Function's request allowance (100,000 a day on the free plan: search crawlers could use a lot; cache
     pages at the edge for a day); two versions of a bill to keep consistent (the page and the tracker's panel).
2. **List the bills in sitemaps.** One sitemap per state and session, written by the Function or the build (sitemaps are
   files, about 60 more). Current sessions first; past sessions' laws next.
   - *Effect:* tells Google the bill pages exist; without it they're found only through links.
   - *Effort:* small, once 1 is done.
   - *Risk:* none worth noting.
3. **Fix the canonical addresses and headings.** Past sessions' canonical without ".html"; the legislator's and
   governor's name as the page's main heading; bill titles cut at a word, not mid-word; statebilltracker.com forwarding
   with a permanent (301) redirect once it's certain to stay (the "302 until settled" rule was for the move from Albany).
   - *Effect:* modest, but removes the errors Search Console reports.
   - *Effort:* small (an hour or two).
4. **Mark bills up as legislation.** schema.org's `Legislation` type (number, title, legislature, status, date,
   sponsors) on each bill page, and `Person` on legislator pages.
   - *Effect:* clearer results; possibly rich results later. Not a ranking boost by itself.
   - *Effort:* small, with 1.
5. **Put words on the pages search engines read.** On issue pages, a short plain paragraph on what the issue is and how
   many states acted, written into the page (most already have the description; add a sentence of counts). On state
   pages, the How tab's text and "Find your legislators" county list written into the page (they're drawn in the browser
   today), and links to the most recent laws.
   - *Effect:* issue and state pages can rank for "states that passed X" and "how a bill becomes law in Y".
   - *Effort:* small to medium.
   - *Risk:* page size; keep it to text, not data.
6. **Links from others.** Advocacy groups' shared lists and newsletters (the feeds), press, the old Albany site's
   readers. A few links from respected sites matter more than any page change. Ask groups that use the site to link to
   their state's page or an issue page.
   - *Effort:* the owner's time, not code.

Not recommended now: separate pages for each county or district ("who is my state senator" has strong competition from
official sites), or a blog.

## What to check in Search Console (only the owner can see it)

- **Performance → Search results**, last 28 days, then again monthly: export **Queries** and **Pages**. They show what
  people typed when the site appeared, and which pages appeared. Send the export (or a screenshot) to Claude.
- **Indexing → Pages**: how many pages are indexed, and the reasons for the rest. After change 1, the number of indexed
  pages should climb into the thousands over a few weeks.
- **Sitemaps**: that sitemap.xml was read without errors (and the bill sitemaps after change 2).
- **Core Web Vitals**: any page group marked slow (the front page is the likeliest).

## How to measure

Today: no search visits (GoatCounter), and whatever Search Console shows as the baseline. After changes 1-3: indexed
pages, search clicks per week, and the share of visits from search engines in GoatCounter's referrers, checked monthly.

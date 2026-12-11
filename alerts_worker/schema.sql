-- The bill emails' database (D1, "state-alerts"). Never stored: sides, actions logged, county, opens or clicks.
CREATE TABLE IF NOT EXISTS people (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, created INTEGER NOT NULL, often TEXT NOT NULL DEFAULT 'd', last_sent INTEGER NOT NULL DEFAULT 0, stars INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS bills (person TEXT NOT NULL, bill TEXT NOT NULL, since INTEGER NOT NULL, PRIMARY KEY (person, bill));
CREATE INDEX IF NOT EXISTS bills_bill ON bills (bill);
CREATE TABLE IF NOT EXISTS asks (hash TEXT PRIMARY KEY, email TEXT NOT NULL, bills TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS steps (key TEXT PRIMARY KEY, bill TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL, words TEXT NOT NULL, seen INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS steps_bill ON steps (bill);
CREATE TABLE IF NOT EXISTS info (bill TEXT PRIMARY KEY, json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS states (st TEXT PRIMARY KEY, day TEXT NOT NULL, n INTEGER NOT NULL, held INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS hits (k TEXT PRIMARY KEY, n INTEGER NOT NULL, expires INTEGER NOT NULL);
-- Lists a person asked for emails about; each list's bills as last read (added: 0 for those on it when first read); and the
-- bills a person stopped emails about. follows: every bill a person gets emails about, starred or on a list.
CREATE TABLE IF NOT EXISTS lists (person TEXT NOT NULL, slug TEXT NOT NULL, since INTEGER NOT NULL, PRIMARY KEY (person, slug));
CREATE TABLE IF NOT EXISTS list_bills (slug TEXT NOT NULL, bill TEXT NOT NULL, added INTEGER NOT NULL, PRIMARY KEY (slug, bill));
CREATE TABLE IF NOT EXISTS list_info (slug TEXT PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mutes (person TEXT NOT NULL, bill TEXT NOT NULL, PRIMARY KEY (person, bill));
CREATE VIEW IF NOT EXISTS follows AS SELECT person, bill, MIN(since) since FROM (
  SELECT b.person, b.bill, b.since FROM bills b JOIN people p ON p.id = b.person WHERE p.stars = 1
  UNION ALL SELECT l.person, x.bill, MAX(l.since, x.added) FROM lists l JOIN list_bills x ON x.slug = l.slug) f
  WHERE NOT EXISTS (SELECT 1 FROM mutes m WHERE m.person = f.person AND m.bill = f.bill) GROUP BY person, bill;
-- Addresses stopped by Resend's webhook (a hard bounce, a spam complaint, suppressed): a hash of each (as the sign-up limit's), never the address.
CREATE TABLE IF NOT EXISTS blocked (who TEXT PRIMARY KEY, why TEXT NOT NULL, day TEXT NOT NULL);

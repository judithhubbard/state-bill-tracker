#!/usr/bin/env python3
"""The national issue pages (/issues/ and /issues/<id>/), from each built state's data/issues_<session>.json
(build_data.py's write_issues(): each session's bills that issues.py matches). Run by build_site.sh after the states are
built, so a change here rebuilds no state; it also writes issues/summary.json (each issue's counts by year and state, and
the states with a session each year), which the front page's map reads.

Counts are by calendar year (last year, this year, and next year once a state lists prefiled bills): a bill counts in
every year it was alive, from the year it was introduced (its session's first year at the earliest, so a bill prefiled
in December counts in its session's year) through the year of its last action (the owner found New York's 2026 PFAS
view showing 4 of 24 bills when only the year introduced counted: two-year legislatures file most bills in year one);
laws count in the year they became law. Each issue has a page for all its years, 2015 on (index.html, the default)
whose All years view shows one year at a time on the same page (#all-2025; lists_pages/issueyear.js; until 2026-12-05 a
page per year, <year>.html), each year with a tile map shaded by the bills alive that year and the number that became law, a table by state
(under "Show as a table") and every bill, by state, linked to the bill on its state's page. States whose data has titles
only are marked as undercounted.

Usage: python3 issues_site.py SITE_DIR
"""
import html, json, os, re, sys

import issues
import site_fonts, site_meta

# How many of an issue's bills the older records (the light history, 2015-2022: titles and short summaries) keep, as
# measured on the full records since 2023 (test/issues/light_recall.py --write, refreshed by hand): {"all": {...},
# "issues": {id: {"est": share kept, "titles": share kept by titles alone}}}. The notes about those years say it.
try:
    RECALL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "issues_recall.json")))
except (OSError, ValueError):
    RECALL = {}


def miss_words(iid, kind="est"):
    """How many of the issue's bills the older records miss, in words: "about half", "about 1 in 4", "a few"."""
    kept = ((RECALL.get("issues") or {}).get(iid) or {}).get(kind) or (RECALL.get("all") or {}).get(kind)
    if not kept:
        return "some"
    miss = 1 - kept
    if miss > 0.6:
        return "more than half"
    n = round(1 / miss) if miss > 0 else 99
    return "about half" if n <= 2 else "a few" if n >= 10 else f"about 1 in {n}"


def missing(iid, kind="est"):
    """"so some bills on this issue are missing: about 1 in 4" (or "so a few bills on this issue are missing")."""
    w = miss_words(iid, kind)
    return f"so {w} bills on this issue are missing" if w in ("a few", "some") else f"so some bills on this issue are missing: {w}"


# States whose legislatures publish titles only (no summaries or "What it does"): matched on fewer words.
TITLES_ONLY = {"ak", "ar", "ma", "me", "ms", "mt", "nd", "ne", "nh", "ok", "vt"}
DESC = {
    "datacenters": "Bills about data centers and other very large electricity users: siting, power and water use, rates, tax breaks.",
    "pfas": "Bills about PFAS, the “forever chemicals”: bans in products, drinking water limits, firefighting foam, cleanup, and sewage sludge spread on farmland.",
    "ai": "Bills about artificial intelligence and algorithms: deepfakes, chatbots, automated decisions in hiring, insurance and health care, pricing and rent algorithms, facial recognition, and government use.",
    "kidsonline": "Bills about children online: social media rules for minors, age checks, app stores, design codes.",
    "phones": "Bills about students’ phones and other devices in schools: bans, policies, phone-free days.",
    "housing": "Bills about building more homes: zoning, accessory dwelling units, lot sizes, parking rules, housing plans.",
    "minwage": "Bills that set or change a minimum wage: the state rate, tipped and subminimum wages, local wages.",
    "repair": "Bills giving owners and independent shops the parts, tools and manuals to fix what they own.",
    "betting": "Bills about sports betting, online casinos, fantasy sports, sweepstakes games and prediction markets.",
    "drugcosts": "Bills about what prescription drugs cost: insulin caps, pharmacy benefit managers, affordability boards, 340B.",
    "abortion": "Bills about abortion: bans and limits, access and protections, abortion pills, and amendments for the voters.",
    "firearms": "Bills about guns: carry permits, background checks and sales, red flag orders, ghost guns, guns in schools.",
    "vouchers": "Bills about public money for private schooling: vouchers, education savings accounts, tax-credit scholarships.",
    "voting": "Bills about how people vote and how elections are run: voter ID, mail voting, registration, counting and audits, and how presidential electors are chosen.",
    "immigration": "Bills about immigration: working with federal enforcement, sanctuary policies, status checks, benefits, licenses and tuition.",
    "tenants": "Bills about renting a home: rent limits, evictions, leases, security deposits, fees and tenants’ rights.",
    "proptax": "Bills about property tax relief for homeowners and residents: homestead exemptions, assessment caps, freezes, credits.",
    "transgender": "Bills about transgender people: sports, health care for minors, birth certificates and IDs, bathrooms, schools, protections.",
    "dei": "Bills about diversity, equity and inclusion programs: offices, training, statements and hiring, bans and protections.",
    "cannabis": "Bills about cannabis: legal sales, medical cannabis, hemp-derived THC such as delta-8, and clearing old records.",
    "privacy": "Bills about consumer data privacy: what businesses may collect and sell, data brokers, biometric, health and location data.",
    "campaignfinance": "Bills about money in politics: contribution limits, spending and disclosure, PACs, public financing of campaigns.",
    "redistricting": "Bills about drawing legislative and congressional districts: commissions, maps, the rules for drawing them.",
    "paidleave": "Bills about paid leave: family and medical leave programs, paid sick and safe time, parental leave.",
    "childcare": "Bills about child care: help paying for it, licensing, the child care workforce and tax credits.",
    "ivf": "Bills about IVF and fertility: insurance coverage, embryos, surrogacy, donors and fertility fraud.",
    "fluoride": "Bills about adding fluoride to public drinking water: bans, local choice, and the levels allowed.",
    "nuclear": "Bills about nuclear power: new reactors and small modular reactors, lifting moratoriums, fusion, plants and their costs.",
    "wildfire": "Bills about wildfires: prevention and prescribed burns, utilities’ wildfire plans and liability, insurance, firefighting.",
    "earthquakes": "Bills about earthquakes and tsunamis: making buildings, schools, hospitals and bridges safer in an earthquake, early warning, earthquake insurance, fault maps, and earthquakes caused by wells.",
    "volcanoes": "Bills about volcanoes: eruptions and lava flows, insurance and relief in Hawaii’s lava zones, vog and ash, and volcano monitoring and warning.",
    "landslides": "Bills about landslides, mudslides and debris flows, including those after wildfires: mapping and warning, insurance, liability and repairs.",
    "flooding": "Bills about floods and rising seas: flood insurance and telling buyers and renters about flood risk, floodplain maps and building in them, levees, dams and stormwater, buyouts, flood warnings and stream gauges, coastal erosion and storm surge.",
    "ccs": "Bills about capturing carbon dioxide and storing it underground: CO2 pipelines, injection wells and state permits, who owns the pore space, long-term liability, direct air capture.",
    "oilgas": "Bills about drilling for oil and gas: fracking, setbacks and bans, wastewater and disposal wells, orphaned wells and plugging, methane and flaring, offshore drilling.",
    "noncompete": "Bills about noncompete agreements and other limits on workers taking a new job, for all workers or for doctors and others.",
    "strentals": "Bills about short-term rentals such as Airbnb: local rules, registration, taxes and booking platforms.",
    "water": "Bills about who gets water: water rights, groundwater, drought, conservation and interstate river compacts.",
    "psychedelics": "Bills about psilocybin, MDMA, ibogaine and other psychedelics: therapy programs, research, decriminalization.",
    "cryptoatm": "Bills about crypto ATMs (virtual currency kiosks): licensing, transaction limits and fraud protections.",
    "medicaidwork": "Bills about work or community engagement requirements for people on Medicaid.",
    "dst": "Bills about daylight saving time: permanent standard or daylight time, or leaving the yearly clock change.",
    "books": "Bills about challenges to and removal of books and materials in schools and libraries, and librarians’ liability.",
    "medicaldebt": "Bills about medical debt: credit reports, collection limits, interest, relief programs and hospital financial assistance.",
    "police": "Bills about police accountability: use of force, body cameras, misconduct records, decertification, oversight.",
    "deathpenalty": "Bills about the death penalty: abolishing or restoring it, which crimes it covers, and how executions are carried out.",
    "vaccines": "Bills about vaccines and public health powers: requirements and exemptions, access, mRNA, and limits on emergency health orders.",
    "unions": "Bills about unions and collective bargaining: bargaining rights, union dues, right-to-work, public employees and strikes.",
    "initiatives": "Bills about citizens’ initiatives and referendums: signatures, vote thresholds, petition circulators and ballot titles.",
    "rcv": "Bills about ranked-choice (instant-runoff) voting and approval voting: allowing, adopting or banning them.",
    "popularvote": "Bills about the National Popular Vote Interstate Compact, which gives a state’s electoral votes to the winner of the national popular vote once states with a majority of them join: joining, leaving or repealing it.",
    "utilityrates": "Bills about electric and gas bills: rates and rate cases, shutoffs, energy assistance, and who pays for grid upgrades.",
    "climate": "Bills about climate and clean energy: greenhouse gas limits, clean energy standards, carbon pricing, gas hookups, electric vehicles.",
    "esg": "Bills on politics in state investing and contracts: whether state funds may weigh environmental and social factors (\u201cESG\u201d), and boycotts of energy companies, gun makers or Israel.",
    "religion": "Bills about religion in public schools: Ten Commandments displays, chaplains, prayer, Bible courses and released time.",
    "childlabor": "Bills about child labor: work permits, hours and hazardous jobs for minors, penalties, and child performers’ and influencers’ earnings.",
    "protest": "Bills about protests and assembly: riot and unlawful assembly crimes, blocking roads, critical infrastructure, picketing homes, masks.",
    "kratom": "Bills about kratom and 7-OH (7-hydroxymitragynine): sales and age limits, labeling, bans and scheduling, consumer protection acts.",
    "coverage": "Bills about who has health insurance: single-payer and universal coverage, public options, Medicaid expansion and eligibility, state marketplaces and the Affordable Care Act's protections.",
    "assault": "Bills about sexual assault and domestic violence: rape kits, time limits for abuse cases, protective orders, stalking, sex trafficking, child sexual abuse and survivors' rights.",
    "homeless": "Bills about homelessness: bans on camping and sleeping in public, encampments, housing first, shelters and services.",
    "incometax": "Bills that change personal income tax rates, up or down: rate cuts, a flat tax, phasing out or ending the income tax, new top brackets and surtaxes on high incomes.",
    "grocerytax": "Bills about sales tax on groceries: exempting food, cutting the rate, letting towns drop their tax, grocery tax credits.",
    "tipstax": "Bills about income tax on tips and overtime pay: exemptions, deductions and subtractions, state and federal.",
    "retiretax": "Bills about income tax on Social Security, pensions, IRA payouts and military retired pay: exemptions, deductions and their income limits.",
    "familycredits": "Bills about child tax credits and earned income tax credits: new credits, amounts, refunds and who qualifies.",
    "gastax": "Bills about gas and diesel taxes and what electric cars pay instead: rates, holidays, registration fees, mileage-based road charges.",
    "filmtax": "Bills about tax credits and incentives for film, TV, digital media and live theater productions.",
    "estatetax": "Bills about estate and inheritance taxes: exemption amounts, rates, family farms and businesses, repeal.",
    "sintax": "Bills about taxes on cigarettes, vapes and other nicotine products, and on beer, wine and liquor.",
    "homeinsurance": "Bills about homeowners insurance: rates and cancellations, state insurers of last resort (Citizens, FAIR plans), fortified roofs and flood insurance.",
    "bail": "Bills about bail and pretrial release: cash bail, pretrial detention, release conditions, bail bond agents.",
    "overdose": "Bills about drug crimes and overdoses: fentanyl penalties, drug-induced homicide, naloxone, test strips, overdose prevention sites.",
    "contraception": "Bills about contraception: a right to birth control, insurance coverage, pharmacists prescribing it, emergency contraception.",
    "mentalhealth": "Bills about mental health crises and care: the 988 line, crisis teams, involuntary commitment, mental health in schools, insurance parity.",
    "foodadditives": "Bills about food dyes and additives: bans and warning labels, additives in school food, ultra-processed food.",
    "schoolmeals": "Bills about school meals: free meals for all students, school breakfast, lunch debt and lunch shaming.",
    "plastics": "Bills about plastics and packaging: bag and foam bans, producer responsibility for packaging, microplastics, bottle deposits, recycling labels.",
    "heat": "Bills that protect workers from heat: heat illness standards, water, rest and shade, and limits on local rules.",
    "samesex": "Bills about same-sex marriage: protecting marriage equality in state law, repealing old bans, or defining marriage as between a man and a woman.",
    "collegecost": "Bills about what college costs: tuition and fees, free community college, state financial aid and scholarships, student loans and loan forgiveness, textbooks, and 529 college savings.",
    "colleges": "Bills about how colleges and universities are run: tenure and faculty, free speech on campus, accreditation and governing boards, admissions, college athletes’ pay, hazing, sexual assault and safety on campus, closures and mergers, funding formulas and buildings, and students’ needs: food, housing, mental health, transfer credit and dual enrollment.",
}
# LEDE: the line under an issue page's title (2026-12-21, the owner: the full description "drags"): a few words of what's
# in it. DESC, the full one, stays in the page's description for search engines and link previews, and in the feeds.
LEDE = {
    "datacenters": "Where data centers go, the power and water they use, and their tax breaks.",
    "pfas": "Bans in products, drinking water limits, firefighting foam and cleanup.",
    "ai": "Deepfakes, chatbots, automated decisions, facial recognition and government use.",
    "kidsonline": "Social media rules for minors, age checks and app stores.",
    "phones": "Bans and limits on students’ phones in school.",
    "housing": "Zoning, backyard homes, lot sizes and parking rules.",
    "minwage": "The state rate, tipped wages and local minimum wages.",
    "repair": "Parts, tools and manuals to fix what you own.",
    "betting": "Sports betting, online casinos, sweepstakes games and prediction markets.",
    "drugcosts": "Insulin caps, pharmacy benefit managers and affordability boards.",
    "abortion": "Bans and limits, access and protections, and abortion pills.",
    "firearms": "Permits, background checks, red flag orders and ghost guns.",
    "vouchers": "Public money for private schooling: vouchers and savings accounts.",
    "voting": "Voter ID, mail voting, registration and counting.",
    "immigration": "Working with federal enforcement, sanctuary policies, benefits and licenses.",
    "tenants": "Rent, evictions, leases and tenants’ rights.",
    "proptax": "Homestead exemptions, assessment caps and freezes.",
    "transgender": "Sports, health care for minors, IDs, bathrooms and protections.",
    "dei": "Diversity offices, training and hiring: bans and protections.",
    "cannabis": "Legal sales, medical cannabis, hemp THC and clearing old records.",
    "privacy": "What businesses may collect and sell, and data brokers.",
    "campaignfinance": "Contribution limits, disclosure, PACs and public financing.",
    "redistricting": "Who draws the districts, and the rules for drawing them.",
    "paidleave": "Paid family and medical leave, and paid sick time.",
    "childcare": "Help paying for child care, licensing and the workforce.",
    "ivf": "Insurance coverage, embryos, surrogacy and donors.",
    "fluoride": "Bans, local choice and allowed levels in drinking water.",
    "nuclear": "New and small reactors, lifting moratoriums, and fusion.",
    "wildfire": "Prevention, utilities’ liability, insurance and firefighting.",
    "earthquakes": "Safer buildings, early warning and earthquake insurance.",
    "volcanoes": "Lava zones, insurance and relief, and volcano warnings.",
    "landslides": "Mapping, warnings, insurance and repairs.",
    "flooding": "Flood insurance and maps, levees and stormwater, and coastal erosion.",
    "ccs": "CO2 pipelines, underground storage and who owns the space.",
    "oilgas": "Fracking, setbacks, wastewater wells, orphaned wells and methane.",
    "noncompete": "Limits on noncompete agreements for workers.",
    "strentals": "Local rules, registration and taxes for rentals such as Airbnb.",
    "water": "Water rights, groundwater, drought and river compacts.",
    "psychedelics": "Psilocybin and other psychedelics: therapy, research and decriminalization.",
    "cryptoatm": "Licensing, limits and fraud protections for crypto kiosks.",
    "medicaidwork": "Work requirements for people on Medicaid.",
    "dst": "Permanent standard or daylight time.",
    "books": "Challenges to books in schools and libraries.",
    "medicaldebt": "Credit reports, collection limits and relief programs.",
    "police": "Use of force, body cameras, misconduct records and oversight.",
    "deathpenalty": "Abolishing or restoring it, and how executions are carried out.",
    "vaccines": "School requirements and exemptions, and emergency health orders.",
    "unions": "Bargaining rights, dues, right-to-work and strikes.",
    "initiatives": "Signatures, vote thresholds and petition rules.",
    "rcv": "Allowing, adopting or banning ranked-choice voting.",
    "popularvote": "Joining or leaving the National Popular Vote compact.",
    "utilityrates": "Electric and gas rates, shutoffs and energy assistance.",
    "climate": "Emission limits, clean energy standards and electric vehicles.",
    "esg": "ESG investing and state boycotts of companies.",
    "religion": "Ten Commandments displays, chaplains and prayer in public schools.",
    "childlabor": "Work permits, hours and hazardous jobs for minors.",
    "protest": "Riot laws, blocking roads, critical infrastructure and masks.",
    "kratom": "Sales and age limits, labels and bans on kratom and 7-OH.",
    "coverage": "Universal coverage, public options and Medicaid expansion.",
    "assault": "Rape kits, protective orders, stalking, trafficking and survivors’ rights.",
    "homeless": "Camping bans, encampments, shelters and services.",
    "incometax": "Cutting or raising income tax rates, and flat taxes.",
    "grocerytax": "Exempting food from sales tax, or cutting the rate.",
    "tipstax": "Income tax breaks on tips and overtime pay.",
    "retiretax": "Income tax on Social Security, pensions and retirement savings.",
    "familycredits": "Child tax credits and earned income tax credits.",
    "gastax": "Gas taxes, holidays and fees on electric cars.",
    "filmtax": "Tax credits for film, TV and theater productions.",
    "estatetax": "Exemptions, rates, family farms and repeal.",
    "sintax": "Taxes on cigarettes, vapes and alcohol.",
    "homeinsurance": "Rates, cancellations and state insurers of last resort.",
    "bail": "Cash bail, pretrial detention and release conditions.",
    "overdose": "Fentanyl penalties, naloxone and overdose prevention.",
    "contraception": "A right to birth control, coverage and pharmacist prescribing.",
    "mentalhealth": "The 988 line, crisis teams, commitment and insurance parity.",
    "foodadditives": "Bans and labels for food dyes and additives.",
    "schoolmeals": "Free school meals, breakfast and lunch debt.",
    "plastics": "Bag bans, packaging rules, bottle deposits and recycling.",
    "heat": "Heat illness rules: water, rest and shade at work.",
    "samesex": "Protecting or limiting same-sex marriage in state law.",
    "collegecost": "Tuition, financial aid, student loans and free community college.",
    "colleges": "Tenure, campus speech, governing boards, athletes’ pay and campus safety.",
}

def tokens():
    """The front page's color tokens (home.html's :root blocks, light and dark), so both kinds of page share one palette:
    blue and red for party only, teal for amounts of bills, green for "became law", gold for the visitor's own."""
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "home.html"), encoding="utf-8").read()
    m = re.search(r"<style>\s*(:root \{.*?)\n\* \{ box-sizing", src, re.S)
    if not m:
        raise SystemExit("issues: home.html's color tokens weren't found")
    return m.group(1)


# The same components as the front page (home.html): the year buttons, the tile map, the legend, the stage labels and the
# party badges.
CSS_PARTS = """
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.5 var(--body); padding: 32px 16px 64px; }
main { max-width: 1080px; margin: 0 auto; }
a { color: var(--navy); }
a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, summary:focus-visible { outline: 3px solid var(--hover); outline-offset: 2px; }
.crumbs { font-size: 14px; margin: 0 0 16px; display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 6px; }
.crumbs .sitenav { margin-left: auto; display: flex; flex-wrap: wrap; gap: 4px 16px; font: 600 13px/1.2 var(--body); }
.crumbs .sitenav a { text-decoration: none; }
h1 { font: 800 clamp(30px, 7vw, 42px)/1.08 var(--display); font-stretch: 85%; margin: 0 0 10px; }
h2 { font: 700 15px/1.2 var(--display); letter-spacing: .06em; text-transform: uppercase; color: var(--ink-2); margin: 32px 0 12px; }
h3 { font: 700 19px/1.2 var(--display); margin: 24px 0 8px; color: var(--navy); }
p.lede { color: var(--ink-2); margin: 0 0 20px; font-size: 17px; max-width: 760px; }
p.lede .facts { display: block; margin-top: 6px; font-size: 15px; }
p.lede .rel { display: block; margin-top: 6px; font-size: 14px; }
p.lede .rel a { color: var(--navy); }
.lede a.nw { white-space: nowrap; }  /* ("13 federal rules open for comment ›" kept on one line: the owner, 2026-12-30) */
/* The issue's head (2026-12-04, the owner): the description and This session's bar on the left, a small tile map on
   the right in every view (issueviews.js moves the map there, or under the session bar on a phone). */
.ihead { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 28px; align-items: start; }
@media (min-width: 700px) { .ihead { grid-template-columns: minmax(0, 1fr) 290px; } .ihead .ihr { grid-column: 2; grid-row: 1 / span 4; } }
.ihead .ihr:empty { display: none; }
.ihr .mapwrap, .ibar + .mapwrap { grid-template-columns: minmax(0, 1fr) !important; margin: 0 0 8px; }
.ihr .mapwrap .tiles a, .ihr .mapwrap .tiles span.off { font-size: 9px; }
/* No key and no law dots on the small map (the owner: a tile's tip says the numbers). */
.ihr .mapwrap .legend, .ibar + .mapwrap .legend, .ihr .mapwrap .tiles .lawn, .ibar + .mapwrap .tiles .lawn { display: none !important; }
.ibar + .mapwrap { max-width: 330px; margin: 10px 0 4px; }
h1 .h1st { color: var(--ink-2); font-weight: 700; }
h1 .h1x { font: 600 14px/1 var(--body); color: var(--navy); background: none; border: 0; padding: 0 0 0 10px; text-decoration: underline; cursor: pointer; vertical-align: middle; }
.note { color: var(--ink-2); font-size: 14px; }
.note abbr { text-decoration: none; cursor: help; }
/* The issues index and each place's issues (/issues/ and /<st>/issues/, 2026-12-30, the owner; the tiles since 2026-12-03,
   "option 4"): a place menu, a year picker and Find an issue over the issues by group, each group a soft tinted tile (two
   across, one on a phone), each issue a row of aligned numbers: its bills that year, the states with any (the index
   only) and the laws; the issues with none that year on a quiet line under the tile. */
.stools { display: none; flex-wrap: wrap; align-items: center; gap: 12px 20px; margin: 0 0 24px; }
.js .stools { display: flex; }
.stools input { font: inherit; padding: 6px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--sheet); color: var(--ink);
  width: 240px; max-width: 100%; }
.place { position: relative; display: inline-block; }
.place select { font: inherit; font-size: 14px; font-weight: 600; color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px;
  padding: 6px 30px 6px 12px; cursor: pointer; -webkit-appearance: none; appearance: none; }
.place::after { content: ""; position: absolute; right: 12px; top: 50%; width: 6px; height: 6px; margin-top: -5px; border: solid var(--ink-2);
  border-width: 0 1.5px 1.5px 0; transform: rotate(45deg); pointer-events: none; }
.place select:focus-visible { outline: 3px solid var(--hover); outline-offset: 1px; }
.yrs { display: inline-flex; flex-wrap: wrap; border: 1px solid var(--rule); border-radius: 8px; overflow: hidden; font-size: 14px; max-width: 100%; }
.yrs button { font: inherit; color: var(--ink-2); background: var(--sheet); border: 0; padding: 6px 12px; cursor: pointer; white-space: nowrap; }
.yrs button + button { border-left: 1px solid var(--rule); }
.yrs button[aria-pressed="true"] { background: var(--navy); color: var(--sheet); font-weight: 600; }
.yrs button:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
.groups { column-count: 2; column-gap: 20px; }
.groups section { --tint: color-mix(in srgb, var(--navy) 6%, var(--sheet)); background: var(--tint); border-radius: 14px; break-inside: avoid;
  margin: 0 0 20px; padding: 18px 22px 16px; min-width: 0; }
.groups .th, .ilist a { display: grid; grid-template-columns: minmax(0, 1fr) 3.6em 3.2em; align-items: baseline; column-gap: 8px; }
.groups.nat .th, .groups.nat .ilist a { grid-template-columns: minmax(0, 1fr) 3.6em 3.4em 3.2em; }
.groups.wr .th, .groups.wr .ilist a { grid-template-columns: minmax(0, 1fr) 3.6em 3.2em 3.2em; }
.ilist .r { text-align: right; font-variant-numeric: tabular-nums; font-size: 15px; color: var(--ink); } .ilist .r.z { color: var(--rule); }
.groups .th .r { overflow: visible; }
@media (max-width: 560px) { .groups.wr .th, .groups.wr .ilist a { grid-template-columns: minmax(0, 1fr) 3em 2.4em 2.7em; column-gap: 6px; } }
.groups .th { margin: 0 0 6px; }
.groups h2 { font: 700 20px/1.2 var(--display); letter-spacing: 0; text-transform: none; color: var(--ink); margin: 0; }
.groups .th span { font: 600 12px/1 var(--body); color: var(--ink-2); text-align: right; letter-spacing: .02em; }
.ilist { list-style: none; margin: 0; padding: 0; }
.ilist a { padding: 5px 0; border-top: 1px solid color-mix(in srgb, var(--rule) 70%, transparent); color: var(--navy); text-decoration: none;
  font-size: 16px; line-height: 1.4; }
.ilist li:first-child a { border-top: 0; }
.ilist a:hover .n { text-decoration: underline; }
.ilist .b, .ilist .s, .ilist .l { text-align: right; font-variant-numeric: tabular-nums; font-size: 15px; }
.ilist .b { color: var(--ink); }
.ilist .s { color: var(--ink-2); }
.ilist .l { color: var(--law-ink); font-weight: 600; }
.ilist .l.z { color: var(--rule); font-weight: 400; }
.quiet { margin: 10px 0 0; font-size: 13.5px; color: var(--ink-2); line-height: 1.5; }
.quiet a { color: var(--ink-2); }
.quiet a:not([hidden]) ~ a:not([hidden])::before { content: "·"; display: inline-block; margin: 0 .45em; }
@media (max-width: 760px) { .groups { column-count: 1; } .groups section { padding: 16px 16px 14px; } }
@media (max-width: 560px) { .yrs { flex-wrap: nowrap; } .yrs button { padding: 6px 9px; } .yrs .pf { display: none; }
  .groups.nat .th, .groups.nat .ilist a { grid-template-columns: minmax(0, 1fr) 3.6em 3.2em; } .groups .s { display: none; } }
.inone { color: var(--ink-2); margin: 0 0 24px; }
.tablewrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; font-size: 15px; }
th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--rule); }
th { font-weight: 600; color: var(--ink-2); font-size: 13px; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
td.sess { white-space: nowrap; }
tbody tr:last-child td { border-bottom: 0; }
.tools { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 12px; align-items: center; }
.tools input { font: inherit; padding: 6px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--sheet); color: var(--ink);
  min-width: 0; flex: 1 1 180px; }
.tools select { font: inherit; font-size: 15px; padding: 6px 10px; border: 1px solid var(--rule); border-radius: 8px; background: var(--sheet); color: var(--ink); max-width: 100%; }
ul.bills { list-style: none; margin: 0; padding: 0; background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; }
ul.bills li { padding: 8px 12px; border-bottom: 1px solid var(--rule); display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 12px; }
ul.bills li:last-child { border-bottom: 0; }
ul.bills li[data-stage="5"] { border-left: 4px solid var(--lawn); padding-left: 8px; background: color-mix(in srgb, var(--law-1) 50%, transparent); }
/* A bill that became law stands out: a green edge and a light green tint (its pips are dropped in the panel, so the
   label fits). */
.panel li:has(.stg.s5) > a { border-left: 4px solid var(--lawn); padding-left: 8px; background: color-mix(in srgb, var(--law-1) 50%, transparent); }
.panel li:has(.stg.s5) .tags .pips { display: none; }
ul.bills a { font-weight: 600; text-decoration: none; }
ul.bills a:hover { text-decoration: underline; }
/* A bill opens in place (2026-12-04, the owner: as on Your bills): its number is the button, and the whole row its target. */
ul.bills li { position: relative; }
ul.bills .rowbtn { justify-self: start; font: inherit; font-weight: 600; color: var(--navy); background: none; border: 0; padding: 0; margin: 0;
  text-align: left; cursor: pointer; }
ul.bills .rowbtn::after { content: ""; position: absolute; inset: 0; }
ul.bills .rowbtn:focus-visible { outline: none; }
ul.bills .rowbtn:focus-visible::after { outline: 3px solid var(--hover); outline-offset: -3px; }
/* Hovering a row underlines its number (the link over the button's unseen copy), not the state's name, which isn't a link of
   its own (2026-12-25). */
ul.bills li:has(> .rowbtn):hover > .numl a { text-decoration: underline; }
/* The number as a link to the bill's own page (num_button(), 2026-12-09): in the button's grid cell, over its unseen copy;
   only the link takes clicks. */
ul.bills li > .num, ul.bills li > .numl { grid-row: 1; grid-column: 1; }
ul.bills .rowbtn .ng { visibility: hidden; }
/* The two layers wrap and sit the same way, so the state's name stays beside the number ("Virginia HJ 1 / SJ 1" had the
   name a line below, 2026-12-15): a button centers its text, a span doesn't. */
ul.bills li > .rowbtn, ul.bills li > .numl { display: flex; flex-wrap: wrap; align-items: baseline; align-content: flex-start; align-self: stretch; text-align: left; }
ul.bills li > .numl a, ul.bills .rowbtn .ng { white-space: nowrap; }
ul.bills li > .numl { justify-self: start; position: relative; z-index: 1; pointer-events: none; font-weight: 600; }
ul.bills li > .numl a { pointer-events: auto; color: var(--navy); }
ul.bills li > .numl a:hover { text-decoration: underline; }
ul.bills li > .numl .rst { visibility: hidden; font: 600 12px/1.2 var(--body); letter-spacing: .03em; text-transform: uppercase; margin-right: 8px; }
ul.bills li:has(> .rowbtn[aria-expanded="true"]) { border-bottom-color: transparent; }
ul.bills li.emb { display: block; padding: 0 12px 10px; }
ul.bills li.hidden + li.emb { display: none; }
ul.bills li.emb .eload { margin: 0; padding: 8px 0; color: var(--ink-2); font-size: 14px; }
ul.bills li.emb .efoot { margin: 0; padding: 4px 0 0; font-size: 13.5px; }
/* An older bill's short panel (issueopen.js's litePanel()): what it does, a few facts, then where it's from. */
ul.bills li.emb .lite { margin: 0; padding: 4px 0 4px 14px; border-left: 3px solid var(--rule); font-size: 14.5px; color: var(--ink); }
ul.bills li.emb .lite p { margin: 0 0 10px; }
ul.bills li.emb .lite p.lw { line-height: 1.5; }
ul.bills li.emb .lite dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 4px 14px; margin: 0 0 10px; font-size: 14px; }
ul.bills li.emb .lite dt { color: var(--ink-2); font-weight: 600; }
ul.bills li.emb .lite dd { margin: 0; overflow-wrap: anywhere; }
ul.bills li.emb .lite p.lnote { margin: 0; font-size: 13px; color: var(--ink-2); }
@media (max-width: 479.98px) { ul.bills li.emb .lite dl { grid-template-columns: minmax(0, 1fr); gap: 0; } ul.bills li.emb .lite dd { margin-bottom: 6px; } }
/* The bar (issue_bar(), lists_pages/issueviews.js): the three views, the choices, the topics; it stays at the top as
   the page scrolls, and then names the issue and offers Follow. On a phone the choices fold under "Filters" and the
   topics scroll sideways. */
.ibar { position: sticky; top: 0; z-index: 30; margin: 6px -16px 0; padding: 0 16px; background: var(--paper); border-bottom: 1px solid var(--rule); }
.ibar.stuck { box-shadow: 0 2px 8px rgba(0, 0, 0, .08); }
.ib1 { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; }
.ibn { display: none; font: 700 17px/1.2 var(--display); color: var(--ink); white-space: nowrap; }
.ibar.stuck .ibn { display: inline; }
.ivw { display: flex; gap: 2px; }
.ivw a { font: 600 15px/1 var(--body); color: var(--ink-2); text-decoration: none; padding: 12px 11px 10px; border-bottom: 3px solid transparent; white-space: nowrap; }
.ivw a:hover { color: var(--ink); }
.ivw a[aria-current] { color: var(--ink); border-bottom-color: var(--navy); }
.ivw a:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
/* The choices as one sentence (2026-12-04, the owner's "Bar A"): "Showing [all bills] in [All states] from [any party]",
   each menu a word with a dotted underline and a small caret, no boxes; the year (All years only) before it. */
.fsent { margin: 0 0 0 auto; padding: 6px 0; font-size: 15px; line-height: 1.9; color: var(--ink-2); }
.fsent select { appearance: none; -webkit-appearance: none; font: inherit; font-weight: 600; color: var(--ink); cursor: pointer;
  background: transparent url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%23678' stroke-width='1.6'/%3E%3C/svg%3E") no-repeat right 2px center;
  border: 0; border-bottom: 1.5px dotted var(--ink-2); border-radius: 0; padding: 0 16px 0 0; margin: 0 2px; max-width: 100%; }
.fsent select:focus-visible { outline: 3px solid var(--hover); outline-offset: 2px; }
.fsent select option { background: var(--sheet); color: var(--ink); font-weight: 400; }
.fsent .sep { color: var(--ink-2); }
.ibfol { display: none; font: 600 13.5px/1 var(--body); color: var(--navy); background: none; border: 1px solid var(--navy); border-radius: 999px; padding: 6px 12px; cursor: pointer; white-space: nowrap; }
.ibar.stuck .ibfol { display: inline-block; }
/* The issue's topics as a line of words with counts: the chosen one bold and underlined, empty ones grey. */
.chips { display: flex; flex-wrap: wrap; gap: 2px 18px; padding: 2px 0 8px; }
.ifind { margin-left: auto; flex: 0 1 240px; min-width: 160px; }
.ifind input { width: 100%; font: 400 14.5px/1.3 var(--body); color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 6px; padding: 5px 9px; }
.ifind input:focus-visible { outline: 3px solid var(--hover); outline-offset: 1px; }
@media (max-width: 640px) { .ifind { flex-basis: 100%; margin-left: 0; } }
.chips button { font: 400 14.5px/1.3 var(--body); color: var(--ink-2); background: none; border: 0; border-bottom: 2px solid transparent; border-radius: 0;
  padding: 4px 0; white-space: nowrap; cursor: pointer; }
.chips button small { margin-left: 4px; font-size: 12.5px; color: var(--ink-2); }
.chips button:hover { color: var(--ink); }
.chips button[aria-pressed="true"] { color: var(--ink); font-weight: 600; border-bottom-color: var(--ink); }
.chips button.z { color: color-mix(in srgb, var(--ink-2) 55%, transparent); }
.chips button:focus-visible, .ibfol:focus-visible { outline: 3px solid var(--hover); outline-offset: 1px; }
@media (max-width: 599.98px) {
  .ivw a { font-size: 14px; padding: 11px 7px 9px; }
  .ibar.stuck .ibn, .ibar.stuck .ibfol { display: none; }
  .fsent { margin: 0; flex: 1 1 100%; padding: 0 0 4px; font-size: 14px; line-height: 1.8; }
  .chips { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
}
/* This session's counts as one bar (the owner's "Counts 1"): its bills by outcome in the rows' stage colors, each part
   and its key a link to its group. */
.isum { margin: 4px 0 8px; max-width: 760px; }
.isum .sh { font-size: 15px; color: var(--ink); margin: 0 0 6px; }
.isum .sbar { display: flex; height: 14px; border-radius: 3px; overflow: hidden; gap: 2px; }
.isum .sbar span { display: block; height: 100%; cursor: pointer; }
/* Progress colors, one set for the issue maps and the session bar (2026-12-21, the owner: they match the bills' own
   pips and labels): pale teal for filed or in committee, teal for out of a committee, gold for the governor's desk,
   green for a law, red for a veto, gray stripes for bills that won't pass. */
:root { --pg-1: #b9dcdc; --pg-1-ink: #132a2e; --pg-2: #2f7f86; --pg-2-ink: #ffffff; --pg-desk: #e0a100; --pg-law: #1fa652; --pg-veto: #a3302a; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --pg-1: #2a4a4c; --pg-1-ink: #e9f4f2; --pg-2: #5fb8b1; --pg-2-ink: #0e1a1b; --pg-desk: #f2b53e; --pg-law: #34d36b; --pg-veto: #f08a80; } }
:root[data-theme="dark"] { --pg-1: #2a4a4c; --pg-1-ink: #e9f4f2; --pg-2: #5fb8b1; --pg-2-ink: #0e1a1b; --pg-desk: #f2b53e; --pg-law: #34d36b; --pg-veto: #f08a80; }
.isum .k-l { background: var(--pg-law); }
.isum .k-d { background: var(--pg-desk); }
.isum .k-m { background: var(--pg-2); }
.isum .k-w { background: var(--pg-1); }
.isum .k-p { background: color-mix(in srgb, var(--pg-1) 55%, transparent); }
.isum .k-v { background: color-mix(in srgb, var(--pg-law) 40%, var(--st-0)); }
.isum .k-t { background: var(--pg-veto); }
.vgrp .vnote { margin: -4px 0 10px; color: var(--ink-2); font-size: 14px; }
.isum .k-x { background: repeating-linear-gradient(135deg, color-mix(in srgb, var(--ink-2) 14%, transparent) 0 4px, color-mix(in srgb, var(--ink-2) 26%, transparent) 4px 6px); }
.isum .skey .inl { opacity: .8; }
.isum .skey { display: flex; flex-wrap: wrap; gap: 4px 18px; margin: 7px 0 0; font-size: 14px; color: var(--ink-2); }
.isum .skey a, .isum .skey > span { color: inherit; text-decoration: none; display: inline-flex; align-items: center; gap: 6px; }
.isum .skey a:hover { color: var(--ink); text-decoration: underline; }
.isum .skey i { display: inline-block; width: 11px; height: 11px; border-radius: 2px; }
.isum .skey b { color: var(--ink); font-weight: 700; }
/* The views: This session's groups and Laws passed's states, from the list's rows (issueviews.js). */
.iview { margin-top: 14px; }
/* This session's groups in a column beside the bills (2026-12-15, the owner), the look of Your bills' column (common.css's
   .yl-sec, copied: issue pages don't load common.css); narrower than 1000px, "Jump to a group" above the bills. */
@media (min-width: 1000px) {
  .vlay { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 28px; align-items: start; }
  .vcol { position: sticky; top: 96px; max-height: calc(100vh - 110px); overflow-y: auto; margin-top: 22px; }
  .vjump { display: none !important; }
}
@media (max-width: 999.98px) { .vcol { display: none; } }
.vcol .yl-secl { display: flex; flex-direction: column; border-left: 1px solid var(--rule); }
.vcol .yl-sh { margin: 0 0 6px; font: 700 12px/1.3 var(--body); letter-spacing: .07em; text-transform: uppercase; color: var(--ink-2); }
.vcol .yl-sec { display: flex; align-items: baseline; gap: 8px; width: 100%; margin: 0 0 0 -1px; padding: 5px 8px 5px 11px; border: 0; border-left: 2px solid transparent; background: none;
  font: 400 14px/1.3 var(--body); color: var(--ink-2); text-align: left; cursor: pointer; border-radius: 0 6px 6px 0; }
.vcol .yl-sec:hover { color: var(--navy); background: color-mix(in srgb, var(--navy) 6%, transparent); }
.vcol .yl-sec.on { color: var(--ink); font-weight: 600; border-left-color: var(--navy); }
.vcol .yl-sec:focus-visible { outline: 2px solid var(--navy); outline-offset: -2px; }
.vcol .yl-st { flex: 1 1 auto; min-width: 0; }
.vcol .yl-sn { flex: 0 0 auto; font-size: 12.5px; color: var(--ink-2); font-weight: 400; font-variant-numeric: tabular-nums; }
.vjump { display: block; width: 100%; margin: 12px 0 4px; padding: 9px 10px; font: 600 15px/1.3 var(--body); color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; }
.vfirst { font-size: 14px; color: var(--ink-2); margin: 0 0 4px; }
.vfirst label { position: relative; display: inline-block; }
.vfirst .vlink { color: var(--navy); text-decoration: underline; cursor: pointer; }
.vfirst .vpick { position: absolute; inset: 0; opacity: 0; width: 100%; cursor: pointer; font-size: 16px; }
.vfirst label:focus-within .vlink { outline: 3px solid var(--hover); outline-offset: 2px; border-radius: 2px; }
.vgrp h2, #v-laws .vlede + h3, .vgrp > h2 { letter-spacing: 0; text-transform: none; }
.vgrp h2 { font: 700 19px/1.2 var(--display); color: var(--ink); margin: 24px 0 8px; }
.vgrp h2 small, .vst small { font: 400 14px/1 var(--body); color: var(--ink-2); margin-left: 4px; }
.vst { font: 700 16px/1.2 var(--display); color: var(--navy); margin: 16px 0 6px; }
.vmore { display: inline-block; margin: 8px 0 0; font: 600 14px/1.2 var(--body); color: var(--navy); background: none; border: 0; padding: 4px 0; cursor: pointer; text-decoration: underline; }
.vlede { font-size: 15px; color: var(--ink); margin: 8px 0 0; }
.vnone { color: var(--ink-2); margin: 16px 0; }
/* This session's bills that didn't pass, folded at the end. */
.vout > summary { cursor: pointer; list-style: none; }
.vout > summary::-webkit-details-marker { display: none; }
.vout > summary h2 { display: inline-flex; align-items: baseline; gap: 4px; }
.vout > summary h2::before { content: "▸"; font-size: 14px; color: var(--ink-2); margin-right: 4px; }
.vout[open] > summary h2::before { content: "▾"; }
.vout > summary:focus-visible { outline: 3px solid var(--hover); outline-offset: 2px; border-radius: 4px; }
/* All years with one state chosen: its bills by year beside the map. */
.vone h3 { margin: 0 0 4px; }
.vone .linkish { font: inherit; color: var(--navy); background: none; border: 0; padding: 0; text-decoration: underline; cursor: pointer; }
.yb { display: grid; gap: 3px; margin: 4px 0 8px; overflow-y: auto; }
.ybr { display: grid; grid-template-columns: 3em minmax(0, 1fr) 6.5em; gap: 8px; align-items: center; font-size: 13px; color: var(--ink-2); font-variant-numeric: tabular-nums; }
.ybt { display: flex; height: 10px; }
.ybt i { display: block; height: 100%; background: var(--heat-2); }
.ybt i.l { background: var(--lawn); }
.ybn { white-space: nowrap; }
ul.bills .rowbtn .rst { font: 600 12px/1.2 var(--body); letter-spacing: .03em; text-transform: uppercase; color: var(--ink-2); margin-right: 8px; }
ul.bills .rowbtn .rst.us { color: var(--navy); }
/* A "This bill would ..." excerpt as the row's first line, the official title under it. */
ul.bills .t.lead { font-weight: 400; }
.sframe { display: block; width: 100%; height: 0; border: 0; background: var(--sheet); }
.sframe.stale { visibility: hidden; height: 0 !important; }
#frames > .sframe { position: absolute; left: 0; top: 0; visibility: hidden; }
#frames > .sframe.over { visibility: visible; }
#frames > .sframe.over.stale { visibility: hidden; }
.t { grid-column: 1 / -1; overflow-wrap: anywhere; }
.why { grid-column: 1 / -1; color: var(--ink-2); font-size: 14px; overflow-wrap: anywhere; }
ul.bills li > .afterlaw { grid-column: 1 / -1; position: relative; z-index: 1; }
/* Each line two lines at most, "…" after (2026-12-04, the owner); the opened bill has it all. */
ul.bills .t, ul.bills .why { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; overflow: hidden; }
/* A budget or omnibus bill on the issue through one of its sections (write_issues()'s last column). */
.part { grid-column: 1 / -1; color: var(--ink-2); font-size: 12.5px; font-style: italic; }
.panel .tt .part { display: block; color: var(--ink-2); }
/* Where each bill is, as in every bill row (lists_pages/rows.css, added after these styles: css()): the pips and the
   colored label, then the date. Before them, the sponsors' party: D, R or D+R (none for committee bills). */
.tags { display: inline-flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px 6px; align-items: center; align-self: start; justify-self: end; }
.panel .stg { white-space: nowrap; }
/* In the bill lists the right side is four fixed columns, so the badges, pips, labels and dates line up down the list
   (2026-12-04, the owner: they shifted with the length of the date): the party (an empty slot for committee bills), the
   pips, the label (left in its slot; a long one, "Died in the State Government, Wagering, Tourism & Historic
   Preservation Committee", wraps within it) and the date (right, tabular figures). On a phone the date goes on the
   number's line and the other three on a line of their own under it, the label taking the room left. That phone layout
   runs to 700px: below it the four columns, the star and "+ My list" left the number a few letters' width ("A 6578B / S
   6955A" one word a line) and pushed the date past the row's right edge (a sideways scroll at 600-650px, 2026-12-14). */
ul.bills .tags { display: grid; grid-template-columns: 2.6em 40px 14em 6.6em; gap: 0 8px; align-items: start; justify-content: end; }
ul.bills .tags > .pty { justify-self: start; margin-top: 1px; }
ul.bills .tags > .pips { margin-top: 8px; }
ul.bills .stg { white-space: normal; text-align: left; justify-self: start; }
/* A law's chapter or act number after its status, "Became law · Chapter 412, 2025" (2026-12-05, the owner; law_no()); in
   Laws passed, where every row is a law, the number alone. A narrow label breaks before the number, not inside it. */
.stg .chn { display: inline-block; }
.stg .chn::before { content: "\\00b7  "; }
#v-laws .stg:has(.chn) .sw { display: none; }
#v-laws .stg .chn::before { content: none; }
ul.bills .tags > .stw { justify-self: end; text-align: right; white-space: nowrap; line-height: 20px; }
@media (max-width: 699.98px) {
  ul.bills li { grid-template-columns: 2.2em 40px minmax(0, 1fr) 6.6em; gap: 4px 8px; }
  ul.bills .tags { display: contents; }
  ul.bills li > .num, ul.bills li > .numl { grid-row: 1; grid-column: 1 / 4; }
  ul.bills .tags > .stw { grid-row: 1; grid-column: 4; }
  ul.bills .tags > .pty { grid-row: 2; grid-column: 1; }
  ul.bills .tags > .pips { grid-row: 2; grid-column: 2; }
  ul.bills .tags > .stg { grid-row: 2; grid-column: 3 / -1; }
}
.pty { display: inline-block; font: 700 11px/1.6 var(--body); padding: 0 5px; border-radius: 4px; white-space: nowrap; }
.pty.D { background: var(--ctl-d1); color: var(--ctl-d1-ink); }
.pty.R { background: var(--ctl-r1); color: var(--ctl-r1-ink); }
.pty.B { background: var(--tile-off); color: var(--tile-off-ink); }
.hidden, [hidden] { display: none !important; }
.vh { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
/* The year buttons (links here), as on the front page. */
.when { display: inline-flex; flex-wrap: wrap; border: 1px solid var(--rule); border-radius: 8px; overflow: hidden; margin: 0 0 16px; font-size: 14px; max-width: 100%; }
.when a { color: var(--ink-2); background: var(--sheet); padding: 6px 12px; text-decoration: none; }
.when a + a { border-left: 1px solid var(--rule); }
.when a[aria-current="page"] { background: var(--navy); color: var(--sheet); font-weight: 600; }
.when a:hover { color: var(--ink); }
.when a:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
/* On a phone the year row stays one line, as on the front page: tighter links. */
@media (max-width: 479.98px) { .when a { padding: 6px 9px; } .when .yw { display: none; } }
/* The year: one menu, "All years" (2015 on, the default) or a single year, newest first (as on the front page). */
.when.yr { position: relative; }
.when.yr select { font: inherit; font-weight: 600; border: 0; background: var(--sheet); color: var(--ink); padding: 6px 30px 6px 12px; cursor: pointer;
  -webkit-appearance: none; appearance: none; }
.when.yr::after { content: ""; position: absolute; right: 12px; top: 50%; width: 6px; height: 6px; margin-top: -5px; border: solid var(--ink-2);
  border-width: 0 1.5px 1.5px 0; transform: rotate(45deg); pointer-events: none; }
.when.yr select:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
.when.yr select option { background: var(--sheet); color: var(--ink); }
/* Bills from the older records (titles and short summaries only: fewer found): their part of a chart bar is striped. */
.cbar i.x, .legend i.xk { background-image: repeating-linear-gradient(135deg, color-mix(in srgb, var(--sheet) 62%, transparent) 0 2px, transparent 2px 4px); }
.legend i.xk { background-color: var(--ink-2); }
/* An older year's bill with no page on this site or its legislature's: its number as plain text. */
ul.bills a:not([href]) { color: var(--ink); text-decoration: none; }
.panel li a:not([href]):hover { background: none; }
/* The map and, beside it (below it on a phone), the counts, the legend and the notes. */
.mapwrap { display: grid; gap: 12px 24px; margin: 0 0 16px; }
.mapcol { min-width: 0; }
.mapcol .tiles { margin-bottom: 10px; }
/* The panel beside the map (below it on narrow screens), as on the front page: the counts and notes, or the bills of the
   state pointed at or clicked (pinned). It keeps the map column's height (contain: size), and its list scrolls, so
   pointing at states moves nothing. */
/* The issue pages' map is small (2026-12-04, the owner: "a mini-map"): about a third of the old size, beside the counts,
   the sponsors' bar and the notes, so the bills start on the first screen. */
/* Under the mini-map, one line of counts at the body's size: no card, no sponsors' bar (2026-12-04, the owner: "really
   big", "doesn't help much"; the party menu is in the bar); beside the map on a wide screen. Pointing at a tile names its state in the tile's tip; a
   click sets the State choice, and that state's bills by year show here instead. */
.mapwrap { grid-template-columns: minmax(0, 330px); gap: 6px 24px; align-items: start; }
@media (min-width: 700px) { .mapwrap { grid-template-columns: 330px minmax(0, 420px); } }
.mapwrap .panel { background: none; border: 0; border-radius: 0; padding: 0; max-height: none; height: auto; contain: none; overflow: visible; }
.mapwrap .panel #lede { font-size: 15px; margin: 0; color: var(--ink); }
.mapwrap .panel #pall, .mapwrap .panel .note, .mapwrap #pstate { display: none !important; }
.mapwrap .panel > #pdefault[hidden] { display: flex !important; }
.mapwrap .vone h3 { font: 600 15px/1.3 var(--body); color: var(--ink); }
.mapwrap .vone p { font-size: 14px; }
.mapwrap .tiles { gap: 2px; }
.mapwrap .tiles a, .mapwrap .tiles span.off { font-size: 10px; border-radius: 3px; padding-top: 0; justify-content: center; }
.mapwrap .tiles .lawn { min-width: 0; width: 5px; height: 5px; padding: 0; font-size: 0; bottom: 8%; box-shadow: 0 0 0 1px var(--sheet); }
.mapwrap .legend { font-size: 12px; }
.mapwrap .legend .lawk .lawn { min-width: 0; width: 7px; height: 7px; padding: 0; font-size: 0; }
.mapwrap .legend .lw-d { display: none; }
.mapwrap .tiles a.on { outline: 2px solid var(--ink); outline-offset: 1px; }
@media (max-width: 699.98px) { .panel { max-height: 260px; } .mapwrap .tiles a, .mapwrap .tiles span.off { aspect-ratio: 1.6; font-size: 9px; justify-content: center; padding-top: 0; } .mapwrap .tiles .lawn { width: 4px; height: 4px; bottom: 3px; } }
.panel { background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; padding: 12px 12px 4px; min-width: 0;
  display: flex; flex-direction: column; overflow: hidden; }
.panel > div { display: flex; flex-direction: column; flex: 1 1 auto; min-height: 0; }
#pdefault { overflow-y: auto; }
.panel p { margin: 0 0 10px; font-size: 14px; color: var(--ink-2); }
.panel #lede { font-size: 17px; color: var(--ink); margin-bottom: 12px; }
.panel h3 { font: 700 18px/1.2 var(--display); color: var(--navy); margin: 0 0 4px; }
.panel ul { list-style: none; margin: 0 -12px; padding: 0; border-top: 1px solid var(--rule); overflow-y: auto; flex: 1 1 auto; min-height: 0; }
.panel li { position: relative; }
.panel li a { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 1px 8px; align-items: baseline; padding: 6px 44px 6px 12px;
  border-bottom: 1px solid var(--rule); color: var(--ink); text-decoration: none; font-size: 14px; }
.panel li:last-child a { border-bottom: 0; }
.panel li a:hover, .panel li a:focus-visible { background: var(--paper); }
.panel li a:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
.panel li b { font: 600 14px/1.3 var(--body); color: var(--navy); white-space: nowrap; }
.panel .tt { grid-row: 2; grid-column: 1 / -1; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.panel .tt .why { color: var(--ink-2); }
.panel .tags { grid-row: 1; grid-column: 2; min-width: 0; max-width: 100%; }
.panel .tags > * { flex: none; }
.panel .tags > .stg { flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.star { position: absolute; right: 6px; top: 50%; margin-top: -16px; width: 32px; height: 32px; border: 0; background: none; cursor: pointer;
  font-size: 19px; line-height: 1; color: var(--ink-2); border-radius: 6px; padding: 0; }
.star[aria-pressed="true"] { color: var(--star, var(--law-mark)); }
.star:hover { background: var(--paper); }
/* A row's star and list button (rowButtons()), just after its number, above the row's own button (its ::after). */
ul.bills li:has(> .rbtns) { grid-template-columns: auto auto minmax(0, 1fr) auto; }
ul.bills li:has(> .rbtns) > .num { grid-row: 1; grid-column: 1; }
ul.bills li:has(> .rbtns) > .tags { grid-row: 1; grid-column: 4; }
ul.bills .rbtns { grid-row: 1; grid-column: 2; position: relative; z-index: 1; display: flex; align-items: center; gap: 4px; margin: -4px 0; align-self: start; }
ul.bills .rbtns .star { position: static; margin: 0; width: 28px; height: 28px; font-size: 18px; }
ul.bills .rbtns .nlbtn { height: 28px; border-radius: 6px; white-space: nowrap; }
@media (max-width: 699.98px) {
  ul.bills li:has(> .rbtns) { grid-template-columns: 2.2em 40px minmax(0, 1fr) 6.6em; }
  ul.bills li:has(> .rbtns) > .num { grid-column: 1 / 4; }
  ul.bills li:has(> .rbtns) > .tags { grid-column: auto; }
  ul.bills li:has(> .rbtns) .tags > .stg { grid-column: 3; }
  ul.bills li:has(> .rbtns) .tags > :is(.pty, .pips, .stg) { align-self: center; margin-top: 0; }
  ul.bills .rbtns { grid-row: 2; grid-column: 4; justify-self: end; margin: -10px -8px -10px 0; gap: 0; }
  ul.bills .rbtns .star { width: 40px; height: 40px; }
  ul.bills .rbtns .nlbtn { height: 40px; }
}
/* The list button (lists_pages/named.js) just left of the star. */
.panel li:has(.nlbtn) a { padding-right: 150px; }
.panel li .nlbtn { position: absolute; right: 40px; top: 50%; margin-top: -16px; height: 32px; border-radius: 6px; white-space: nowrap; }
.tiles a.sel { outline: 3px solid var(--ink); outline-offset: 1px; }
.tiles a.fed { aspect-ratio: auto; flex-direction: row; justify-content: center; padding-top: 0; }
/* (No ring of its own: an outline means a law that year, 2026-12-21, the .lawo rule.) */
.tiles .fed .fl { display: flex; flex-direction: column; align-items: center; line-height: 1.05; }
.tiles .fed small { font: 600 .62em/1.1 var(--body); letter-spacing: .1em; opacity: .8; }
@media (hover: hover) { .panel .tap { display: none; } }
@media (hover: none) { .panel .hov { display: none; } }
.tiles { display: grid; grid-template-columns: repeat(11, 1fr); gap: 4px; margin: 0; }
.tiles > * { position: relative; }
.tiles a, .tiles span.off { aspect-ratio: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; padding-top: 17%;
  border-radius: 6px; font: 700 clamp(10px, 2.6vw, 15px)/1 var(--display); text-decoration: none; }
.tiles span.off { background: transparent; color: var(--ink); border: 1px dashed var(--rule); }
.tiles span.wait { border: 0; box-shadow: inset 0 0 0 1px var(--rule); color: var(--ink-2); }
.tiles span.nodata { border: 0; color: var(--ink-2); background: repeating-linear-gradient(135deg, transparent 0 4px, var(--rule) 4px 5.5px);
  box-shadow: inset 0 0 0 1px var(--rule); }
.tiles a:hover, .tiles a:focus-visible { outline: 3px solid var(--hover); outline-offset: 1px; }
.tiles a.h0 { background: var(--tile-off); color: var(--ink); }
.tiles a.h1 { background: var(--heat-1); color: var(--heat-ink-1); }
.tiles a.h2 { background: var(--heat-2); color: var(--heat-ink-2); }
.tiles a.h3 { background: var(--heat-3); color: var(--heat-ink-3); }
/* The number of bills on the issue that became law: a green badge pinned to the tile's bottom (a dot on a phone). */
.lawn { display: inline-flex; align-items: center; justify-content: center; min-width: 1.6em; height: 1.6em; padding: 0 .3em;
  border-radius: 999px; background: var(--lawn); color: var(--lawn-ink); font: 700 clamp(9px, 2vw, 12px)/1 var(--body); }
.tiles .lawn { position: absolute; left: 50%; bottom: 7%; transform: translateX(-50%); box-shadow: 0 0 0 1.5px var(--sheet); }
@media (max-width: 479.98px) {
  .tiles .lawn { min-width: 0; width: 7px; height: 7px; padding: 0; font-size: 0; bottom: 12%; box-shadow: 0 0 0 1px var(--sheet); }
}
/* Sponsors' party, as on the front page: a thin bar along each tile's bottom (Democratic, both, Republican, none), the
   law badge just above it; in the panel a bigger bar whose parts set the "Sponsor's party" menu. */
.tiles a, .tiles span.off { padding-top: 13%; }
.tiles .pbar { position: absolute; left: 7px; right: 7px; bottom: 3px; height: 4px; display: flex; gap: 1px; border-radius: 2px;
  overflow: hidden; background: var(--sheet); box-shadow: 0 0 0 1px var(--sheet); pointer-events: none; }
.pbar i { min-width: 1px; flex: 0 1 0; }
.pD { background: var(--pty-d); } .pB { background: var(--pty-b); } .pR { background: var(--pty-r); } .pN { background: var(--pty-n); }
.tiles > :has(.pbar) .lawn { bottom: 9px; height: 1.45em; font-size: clamp(9px, 1.8vw, 11px); }
@media (max-width: 479.98px) {
  .tiles .pbar { left: 4px; right: 4px; bottom: 2px; height: 3px; box-shadow: none; }
  .tiles > :has(.pbar) .lawn { bottom: 6px; left: auto; right: 3px; transform: none; height: 6px; min-width: 0; width: 6px; font-size: 0; }
}
.legend .pbs { display: inline-flex; width: 24px; height: 5px; gap: 1px; border-radius: 2px; overflow: hidden; }
.legend .pbs i { flex: 1 1 0; }
.pbig { display: flex; height: 18px; gap: 2px; border-radius: 5px; overflow: hidden; margin: 2px 0 6px; flex: 0 0 auto; }
.pbig button { border: 0; padding: 0; min-width: 6px; flex: 0 1 0; cursor: pointer; }
.pbig.f button:not([aria-pressed="true"]), .pkey.f button:not([aria-pressed="true"]) i { opacity: .3; }
.panel .pkey { display: flex; flex-wrap: wrap; gap: 2px 12px; font-size: 13px; color: var(--ink-2); margin: 0 0 8px; }
.pkey button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; display: inline-flex; align-items: center;
  gap: 5px; font-variant-numeric: tabular-nums; border-radius: 3px; }
.pkey button i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; }
.pkey button:hover { color: var(--navy); text-decoration: underline; }
.pkey button[aria-pressed="true"] { color: var(--ink); font-weight: 700; }
.legend { color: var(--ink-2); font-size: 14px; margin: 0 0 12px; display: flex; gap: 6px 16px; flex-wrap: wrap; align-items: center; }
.legend .key { display: inline-flex; align-items: center; gap: 6px; }
.legend .sq { display: inline-block; width: 12px; height: 12px; border-radius: 3px; }
.legend .sq.h0 { background: var(--tile-off); } .legend .sq.h1 { background: var(--heat-1); }
.legend .sq.h2 { background: var(--heat-2); } .legend .sq.h3 { background: var(--heat-3); }
.legend .sq.wait { background: transparent; box-shadow: inset 0 0 0 1px var(--rule); }
/* No session (or no bills filed yet): outlined only, with no fill, so it doesn't look like "None" (as on the front page). */
.tiles span.wait { box-shadow: inset 0 0 0 1.5px var(--rule); }
.legend .sq.wait { box-shadow: inset 0 0 0 1.5px var(--rule); }
/* Shaded by how far the bills got, h0 none, h1 filed, h2 out of a committee; a law outlines the tile (2026-12-21, the owner,
   as the front page); the letters centered. */
.tiles a, .tiles span.off { justify-content: center; padding-top: 0; }
.tiles a.h1, .legend .sq.h1 { background: var(--pg-1); color: var(--pg-1-ink); }
.tiles a.h2, .legend .sq.h2, .legend .sq.lawo { background: var(--pg-2); color: var(--pg-2-ink); }
.tiles a.lawo { box-shadow: inset 0 0 0 3.5px var(--pg-law); }
.mapwrap .tiles a.lawo { box-shadow: inset 0 0 0 2px var(--pg-law); }
.legend .sq.lawo { box-shadow: inset 0 0 0 2.5px var(--pg-law); }
/* D.C. as a city: a small white dot on the line between Virginia and Maryland, as on the front page. */
.tiles .cdot { width: 13%; min-width: 6px; height: auto; min-height: 0; aspect-ratio: 1 !important; padding: 0 !important; border: 0 !important;
  border-radius: 50% !important; background: #fff !important; box-shadow: 0 0 0 2px #132a2e !important; font-size: 0 !important; z-index: 3;
  grid-row: 5 !important; grid-column: 9 !important; justify-self: start; align-self: center; transform: translate(calc(-50% - 2px), 100%); }
.mapwrap .tiles .cdot { box-shadow: 0 0 0 1.5px #132a2e !important; transform: translate(calc(-50% - 1px), 60%); }
/* Dark mode: the law badge on the palest squares gets a dark ring. */
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) .tiles .h3 .lawn { box-shadow: 0 0 0 2px var(--heat-ink-3); } }
:root[data-theme="dark"] .tiles .h3 .lawn { box-shadow: 0 0 0 2px var(--heat-ink-3); }
/* The legend's law badge: a number, or on phones a dot, as the squares show it. */
.lawk .lw-d { display: none; }
@media (max-width: 479.98px) {
  .mk .lawk .lw-n { display: none; } .mk .lawk .lw-d { display: inline; }
  .mk .lawk .lawn { min-width: 0; width: 7px; height: 7px; padding: 0; font-size: 0; }
}
/* Explained words (2026-11-28, the owner: no ⓘ; the words themselves): a dotted underline; hover, focus or a tap
   shows the explanation below (iterm(), as common.js's infoTerm()). */
.iterm { position: relative; text-decoration-line: underline; text-decoration-style: dotted; text-decoration-thickness: 1.5px;
  text-underline-offset: 3px; text-decoration-color: color-mix(in srgb, currentColor 45%, transparent); cursor: help; }
.iterm:hover, .iterm:focus { text-decoration-color: currentColor; }
.iterm:focus-visible { outline: 3px solid var(--hover); outline-offset: 2px; border-radius: 2px; }
.iterm .itip-t { display: none; position: absolute; z-index: 40; left: 0; top: calc(100% + 6px); width: max-content; max-width: min(260px, 70vw);
  padding: 8px 11px; border-radius: 6px; background: var(--sheet); color: var(--ink); border: 1px solid var(--rule); box-shadow: 0 6px 18px rgba(0,0,0,.14); font: 400 13px/1.45 var(--body); font-style: normal;
  text-align: left; letter-spacing: normal; text-transform: none; text-decoration: none; white-space: normal; }
.iterm.r .itip-t { left: auto; right: 0; }
.iterm:hover .itip-t, .iterm:focus .itip-t, button:focus-visible > .iterm .itip-t { display: block; }
/* An ⓘ with its explanation (as common.js's infoTip()). */
.itip { position: relative; display: inline-flex; align-items: center; justify-content: center; width: 16px; height: 16px; margin-left: 4px;
  border: 1.5px solid currentColor; border-radius: 50%; color: var(--ink-2); font: 700 10px/1 var(--body); font-style: italic; cursor: help;
  vertical-align: middle; text-decoration: none; }
.itip:focus-visible { outline: 3px solid var(--hover); outline-offset: 2px; }
.itip .itip-t { display: none; position: absolute; z-index: 40; left: -8px; top: calc(100% + 6px); width: max-content; max-width: min(260px, 70vw);
  padding: 8px 11px; border-radius: 6px; background: var(--sheet); color: var(--ink); border: 1px solid var(--rule); box-shadow: 0 6px 18px rgba(0,0,0,.14); font: 400 13px/1.45 var(--body); font-style: normal;
  text-align: left; letter-spacing: normal; text-transform: none; }
.itip.r .itip-t { left: auto; right: -8px; }
.itip:hover .itip-t, .itip:focus .itip-t { display: block; }
/* The asterisk on a titles-only state ("ast", not "star": the watchlist button's class, whose position moved it over the
   count). */
.itip.ast { width: auto; height: auto; border: 0; border-radius: 0; font: inherit; font-style: normal; color: inherit; margin-left: 0; vertical-align: baseline; }
.legend .sq.nodata { background: repeating-linear-gradient(135deg, transparent 0 4px, var(--rule) 4px 5.5px); box-shadow: inset 0 0 0 1px var(--rule); }
.legend .sq.off { background: transparent; border: 1px dashed var(--rule); }
/* "Map | Chart", as on the front page: the chart lies over the hidden map (same size, scrolls inside), one row per
   state with bills, most first, its bar split by sponsors' party; Congress below a rule, on the states' scale. */
.views { display: flex; flex-wrap: wrap; gap: 8px 10px; margin: 0 0 16px; }
.views .when { margin: 0; }
.when button { font: inherit; border: 0; background: var(--sheet); color: var(--ink-2); padding: 6px 12px; cursor: pointer; }
.when button[aria-pressed="true"] { background: var(--navy); color: var(--sheet); font-weight: 600; }
.when button:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
.mapbox { position: relative; margin: 0 0 10px; }
.mapbox.charted .tiles { visibility: hidden; }
.chart { display: none; }
.mapbox.charted .chart { display: flex; flex-direction: column; position: absolute; inset: 0; overflow-y: auto; overscroll-behavior: contain;
  background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; padding: 6px 0; }
/* The chart (2026-12-21, the owner's approved design; as the front page's): every bar the same length, showing only the
   sponsors' mix; Bills and Laws in columns under their headings; States, Congress and Cities in groups; rows under 10
   bills faded. */
.crow, .chead { display: grid; grid-template-columns: 8.6em minmax(0, 1fr) 3.4em 3.4em; align-items: center; gap: 8px; width: 100%; flex: 0 0 auto; min-height: 22px;
  font: 13.5px/1.2 var(--body); color: var(--ink); background: none; border: 0; padding: 2px 10px; cursor: pointer; text-align: left; }
.crow.few { opacity: .55; }
.crow.few:hover, .crow.few:focus-visible, .crow.few.sel { opacity: 1; }
.chead { position: sticky; top: -6px; z-index: 1; background: var(--sheet); cursor: default; padding-top: 4px; padding-bottom: 4px; border-bottom: 1px solid var(--rule); }
.chead .csort { grid-column: 1 / 3; display: flex; gap: 6px; }
.chead .csort button { font: inherit; font-size: 12.5px; color: var(--ink-2); background: none; border: 1px solid var(--rule); border-radius: 999px; padding: 1px 9px; cursor: pointer; }
.chead .csort button[aria-pressed="true"] { color: var(--navy); border-color: var(--navy); font-weight: 600; }
.chead .csort button:focus-visible { outline: 3px solid var(--hover); outline-offset: 1px; }
.chead .ch { font-size: 12px; font-weight: 600; color: var(--ink-2); text-align: right; }
.chart .cgrp { margin: 8px 10px 2px; font: 600 11.5px/1.3 var(--body); letter-spacing: .04em; text-transform: uppercase; color: var(--ink-2); }
.crow:hover { background: var(--paper); }
.crow:focus-visible { outline: 3px solid var(--hover); outline-offset: -3px; }
.crow.sel { background: var(--paper); box-shadow: inset 3px 0 0 var(--ink); font-weight: 700; }
.crow .cn { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.crow .ab { display: none; }
.crow .ct { display: flex; align-items: center; min-width: 0; }
.cbar { display: flex; gap: 1px; height: 12px; width: 100%; border-radius: 3px; overflow: hidden; }
.cbar i { flex: 0 1 0; min-width: 1px; }
.crow .cv, .crow .cl { font-variant-numeric: tabular-nums; font-size: 12.5px; text-align: right; }
.crow .cl { color: var(--ink-2); }
.chart .cnote { margin: 4px 10px 0; font-size: 12.5px; color: var(--ink-2); }
@media (max-width: 479.98px) {
  .crow, .chead { grid-template-columns: 2.4em minmax(0, 1fr) 2.8em 2.8em; padding: 2px 8px; gap: 6px; }
  .crow .full { display: none; }
  .crow .ab { display: inline; }
}
#legend { display: grid; }
#legend .kset { grid-area: 1 / 1; display: flex; gap: 6px 16px; flex-wrap: wrap; align-items: center; }
#legend .ck, #legend.charted .mk { visibility: hidden; }
#legend.charted .ck { visibility: visible; }
.legend .ck i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; }
details.table { margin: 0 0 8px; }
details.table summary { cursor: pointer; color: var(--navy); font-weight: 600; font-size: 15px; margin: 0 0 8px; }
/* The issue's feeds (feed_box()): quieter than "Show as a table", as the list editor's feed line. */
details.feedline { margin: 0 0 8px; }
details.feedline summary { cursor: pointer; color: var(--ink-2); font-weight: 600; font-size: 14px; margin: 0 0 8px; }
details.feedline p { margin: 0 0 8px; font-size: 14px; color: var(--ink-2); max-width: 62ch; }
details.feedline .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; max-width: 720px; }
details.feedline select, details.feedline input { font: inherit; font-size: 14px; padding: 6px 10px; border: 1px solid var(--rule);
  border-radius: 8px; background: var(--sheet); color: var(--ink); max-width: 100%; }
details.feedline input { flex: 1 1 260px; min-width: 0; }
details.feedline .btn { font: inherit; font-size: 14px; font-weight: 600; padding: 6px 14px; border: 1px solid var(--rule); border-radius: 8px;
  background: var(--sheet); color: var(--navy); cursor: pointer; }
details.feedline .btn:hover { border-color: var(--navy); }
section.fed h3 small { font: 400 14px/1.3 var(--body); color: var(--ink-2); }
footer { margin-top: 32px; color: var(--ink-2); font-size: 14px; }
"""


def css():
    # (A bill row's parts, the pips and the status label: lists_pages/rows.css, the same styles as every bill row.)
    rows = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "rows.css"), encoding="utf-8").read()
    return tokens() + CSS_PARTS + rows + SMAST_CSS


def later_note(f, b):
    """What happened to a law after it passed, under its title (2026-12-15, the owner): the session file's "afterLaw"
    ("afterLaw": build_data.py's law_notes(): [words, source, source name]), with its source linked, as tracker.html's laterNote()."""
    L = (f.get("afterLaw") or {}).get(b[2]) if b[4] == 5 else None
    if not L:
        return ""
    src = f' · <a href="{e(L[1])}" target="_blank" rel="noopener">{e(L[2] or "Source")} ↗</a>' if str(L[1]).startswith("https://") else ""
    cls = "afterlaw inforce" if len(L) > 3 and L[3] in IN_FORCE_NOTE else "afterlaw"
    return f'<span class="{cls}">{e(L[0])}{src}</span>'


def shade(stage, now=""):
    """The stage a row's colors show, as billfacts.js's shade(): a measure that went to the voters (stage 3) shows their
    result, approved as a law's, rejected as a veto's (2026-12-15, the owner)."""
    k = int(stage or 0)
    return 5 if k == 3 and re.match(r"Approved by (?:the )?voters", now or "") else 6 if k == 3 and re.match(r"Rejected by (?:the )?voters", now or "") else k


def pips(stage, st, now="", num=""):
    """A bill's progress as small pips, as BillFacts.pips(stage, uni, "mini", now, st) draws them (lists_pages/billfacts.js):
    five blocks, four in a one-house legislature (Nebraska's, the District's Council), filled up to its stage (the last outlined
    on the governor's desk), with the same
    hover tip naming the steps."""
    uni = st in ("ne", "dc") or len(st) == 3  # (a city's council: one house)
    ng = st == "ms" and bool(re.match(r"[HS]JR", num))  # (no governor: billfacts.js's noGov())
    n, k = (4 if uni or ng else 5), int(stage or 0)
    desk = k == 4
    filled = n if k >= 5 else n - 1 if desk else k if uni and k >= 3 else k + 1
    cells = "".join('<i class="on"></i>' if i < filled else '<i class="desk"></i>' if desk and i == filled else "<i></i>" for i in range(n))
    steps = ["In committee", "On the floor", "Adopted by one house", "Adopted by both houses"] if ng else (["In committee", "On the floor", "Passed"] if uni else ["In committee", "On the floor", "Passed one house", "Passed both houses"]) \
        + ["President" if st == "us" else "Mayor" if st == "dc" or len(st) == 3 else "Governor", "Law"]
    tip = " → ".join(steps) + (f"; now: {now}" if now else "")
    return f'<span class="pips s{k}{" uni" if uni or ng else ""} mini" aria-hidden="true" title="{e(tip)}">{cells}</span>'


def day(d):
    """"Oct 22, 2026", as the state pages write a day."""
    try:
        y, m, dd = (int(x) for x in d[:10].split("-"))
    except (ValueError, TypeError):
        return ""
    return f'{["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][m - 1]} {dd}, {y}'


HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{meta}<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..100,500..800&family=Public+Sans:wght@400;600;700&display=swap">
<style>{css}</style>
</head>
<body>
<main>
"""
# (The site's own fonts in place of Google's: site_fonts.py.)
HEAD = site_fonts.swap_google(HEAD, braces=True)

e = html.escape


# The issue pages' and the front page panel's "Sponsor's party" menu (build_data.py's sponsor_class()).
PARTY_NOTE = ("Sponsor&rsquo;s party is the party of a bill&rsquo;s main sponsors, not what the bill does: bills on the "
              "same issue often pull opposite ways, and party is a rough guide to which. &ldquo;Both parties&rdquo;: main "
              "sponsors from both, or at least one in five of its sponsors and co-sponsors from the other party. Committee "
              "bills and Nebraska&rsquo;s nonpartisan Legislature have no party.")


def party(b):
    """A bill row's sponsor-party class ("D", "R", "B" or ""; build_data.py's write_issues())."""
    return b[11] if len(b) > 11 else ""


PARTY_TAGS = {"D": ("D", "Sponsored by Democrats"), "R": ("R", "Sponsored by Republicans"),
              "B": ("D+R", "Sponsored by both parties")}


def party_tag(c):
    """The badge before a bill's stage: D, R or Both, or nothing for committee bills and unknown parties."""
    if c not in PARTY_TAGS:
        return ""
    short, words = PARTY_TAGS[c]
    return f'<span class="pty {c}" role="img" title="{words}" aria-label="{words}">{short}</span>'


_LAW_WORDS = {}


def law_word(st):
    """What the state calls a law's number, as its pages say it (profile.js's lawWord: "Act", "Public Law", "Session
    Law"; "Chapter" where it has none, as tracker.html's LAW_WORD)."""
    if st not in _LAW_WORDS:
        try:
            js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", st, "profile.js"), encoding="utf-8").read()
        except OSError:
            js = ""
        m = re.search(r'^\s*lawWord:\s*"([^"]+)"', js, re.M)
        _LAW_WORDS[st] = m.group(1) if m else "Chapter"
    return _LAW_WORDS[st]


def law_no(st, f, b):
    """A law's chapter or act number with its year, in the state's own words (2026-12-05, the owner): "Chapter 412, 2025",
    "Act 45, 2025", "Session Law 2025-13" (North Carolina), "Chapter 2023-16" (Florida's numbers carry the year), "Public
    Law 119-21" (Congress), "Chapters 715 and 716, 2024" (Virginia's identical bills); "" for a bill that isn't a law or
    whose record has no number. From the issues file's "ch" (build_data.py's write_issues()), or an older bill's facts."""
    if b[4] != 5:
        return ""
    ch = str((f.get("ch") or {}).get(b[2]) or "")
    if not ch and f.get("light") and len(b) > 15 and isinstance(b[15], dict):
        ch = str(b[15].get("ch") or "")
    if not ch or ch == "0":
        return ""
    year = (b[8] or "")[:4] if len(b) > 8 else ""
    word = law_word(st)
    m = re.fullmatch(r"(\d+) of (\d{4})", ch)  # (Hawaii's and Iowa's "176 of 2023")
    if m:
        ch, year = m.group(1), m.group(2)
    if st == "us" or re.fullmatch(r"\d{4}-\d+", ch):
        return f"{word} {ch}"
    if st == "nc" and year and ch.isdigit():
        return f"{word} {year}-{ch}"
    return f"{word}{'s' if ' and ' in ch else ''} {ch}" + (f", {year}" if year else "")


def stage_text(b):
    """A bill's status words, as its state's page words them: build_data.py's bill_labels() (lists_pages/billfacts.js)
    wrote them into the issues file."""
    return b[12] if len(b) > 12 else ""


def load(site, congress=False, cities=False):
    """{state: {"name", "files": [each session's issues file]}} for the states built; with congress=True, Congress's
    alone ({"us": ...}, or {} when it isn't built); with cities=True, the cities' (three-letter folders: /nyc/, /chi/).
    (D.C. stays with the states, as on the map.)"""
    out = {}
    for s in sorted(os.listdir(site)):
        folder = os.path.join(site, s, "data")
        # Congress (/us/) isn't a state: kept out of the issue pages' state counts, tables and maps. The front page's
        # map shows it as its own tile, from summary.json's "us" entries and bills.json's "us" list (main()).
        if (len(s) == 3) != cities or len(s) not in (2, 3) or (s == "us") != congress or not os.path.isdir(folder):
            continue
        files = []
        for name in sorted(os.listdir(folder)):
            if re.fullmatch(r"issues_\d{4}\.json", name):
                try:
                    files.append(json.load(open(os.path.join(folder, name), encoding="utf-8")))
                except ValueError:
                    pass
        if files:
            carried_once(files)
            out[s] = {"name": files[0]["name"], "files": files}
    return out


CARRIED = re.compile(r"(?:Carried over|Continued) to ", re.I)


def carried_once(files):
    """A bill continued into the next session under the same number (Virginia files the bills its committees continue
    again in the next year's folder: 2026's SB 717 is also 2027's SB 717) once, in the earlier session, whose record holds
    its story ("Continued to 2027, then left in committee"): the later copy goes when it has the same number and title in
    the next session, nothing dated in that session yet, and either no news after the earlier copy's (one history) or the
    earlier copy's status saying it was carried over (Virginia's 2024 records stop at "Carried over to 2025"; the 2025
    copy has "Left in committee", in November 2024). (Not by number
    and title alone: states file new bills under
    last session's numbers and titles: constitutional amendments again, Connecticut's leaders' reserved numbers, Texas's
    prefiled SJR 6 and 8 of 2027.)
    2026-12-22: the housing page listed SB 717 twice."""
    for f, g in zip(files, files[1:]):
        if f.get("light") or g.get("light") or g["session"] != f["session"] + (f.get("years") or 1):
            continue
        prev = {(b[2], b[3]): b for b in f["bills"]}
        start = str(g["session"])

        def repeat(b):
            a = prev.get((b[2], b[3]))
            return bool(a) and (b[5] or "")[:4] < start and ((b[5] or "") <= (a[5] or "") or bool(CARRIED.match(a[12] or "")))
        kept = [b for b in g["bills"] if not repeat(b)]
        if len(kept) < len(g["bills"]):
            g["bills"] = kept


def shown(num, others=(), st=""):
    """A bill number as people write it: "HB1005" -> "HB 1005"; with a record's other numbers, "A 11560 / S 8443".
    Maine's records are "HLD307"/"SLD307" (the house that has the paper, then its LD number): "LD 307"."""
    out = []
    for n in [num, *others]:
        m = re.match(r"([A-Z]{2,})X([A-I])(\d+)$", n)  # a special session's bill (billfacts.js's specialOf())
        if m:
            kind = re.sub(r"^[HS](?=JR$)", "", m.group(1)) if st == "ms" else re.sub(r"^([HS])\1$", r"\1", m.group(1))
            k = ord(m.group(2)) - 64
            out.append(f"{kind} {m.group(3)} ({k}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(k, 'th')} special)")
        else:
            out.append(re.sub(r"^([A-Z]+)(\d)", r"\1 \2", n))
    if st == "me":
        out = [re.sub(r"^[HS]LD ", "LD ", n) for n in out]
    elif st == "vt":  # (a Proposal of amendment: "SPR3" is "PR 3")
        out = [re.sub(r"^SPR ", "PR ", n) for n in out]
    return " / ".join(out)


def link(f, b, issue=None):
    """A bill on its state's page; a bill on the issue through one of its sections ("One part of a larger bill") carries
    the issue (#HR1&issue=vouchers), so its card opens with what the section does (tracker.html's issueBox()). An older
    year's bill (a light session's: no page on this site) links to the legislature's own page, or to nothing ("")."""
    if f.get("light"):
        return b[14] if len(b) > 14 else ""
    page = f["page"] if f["page"] != "./" else ""
    return f"../../{f['state']}/{page}#{re.sub(r'(?<=\d)[A-Z]$', '', b[2])}" + (f"&issue={issue}" if issue else "")


def num_link(href, text):
    """A bill's number: a link to its page, the legislature's in a new tab, or plain text when there's none."""
    if not href:
        return f'<a class="num">{e(text)}</a>'
    away = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
    return f'<a class="num" href="{e(href)}"{away}>{e(text)}</a>'


def row_id(st, f, b):
    """A bill row's id on the issue pages ("ca-2025-SB607"): its button's data-open, its box's id (emb-...), and its key in
    issues/<id>/light.json."""
    return re.sub(r"[^A-Za-z0-9]+", "-", f"{st}-{f['session']}-{re.sub(r'(?<=[0-9])[A-Z]$', '', b[2])}")


# How each issue's older bills' facts are kept (write_light()): "one" file, "split" by state, or "" (none).
LIGHT_MODE = {}
# Above this, one file per state (2026-12-04, the owner: Firearms' was 3.5 MB, 650 KB compressed, for one older bill).
# (Raised from 300 KB the same day: splitting most issues by state added about 1,200 files and took the deployment over
# build_site.sh's 19,500-file stop, under Cloudflare Pages' 20,000; now only the few biggest issues split.)
LIGHT_SPLIT = 2_500_000


def write_light(site, iid, states):
    """The older bills' facts for their short panels ({row id: build_data.py's light_facts()}), read by
    lists_pages/issueopen.js when one is first opened, so the pages don't carry them: issues/<id>/light.json, or for a big
    issue issues/<id>/light/<st>.json, one per state (LIGHT_MODE says which). Answers the bytes written."""
    import shutil
    by = {}
    for st, d in states.items():
        for f in d["files"]:
            if f.get("light"):
                for b in f["bills"]:
                    if iid in b[0] and len(b) > 15 and b[15]:
                        by.setdefault(st, {})[row_id(st, f, b)] = b[15]
    one, folder = os.path.join(site, "issues", iid, "light.json"), os.path.join(site, "issues", iid, "light")
    if os.path.exists(one):
        os.remove(one)
    if os.path.isdir(folder):
        shutil.rmtree(folder)
    if not by:
        LIGHT_MODE[iid] = ""
        return 0
    text = json.dumps({k: v for x in by.values() for k, v in x.items()}, separators=(",", ":"), ensure_ascii=False)
    if len(text) <= LIGHT_SPLIT:
        open(one, "w", encoding="utf-8").write(text)
        LIGHT_MODE[iid] = "one"
        return len(text.encode("utf-8"))
    os.makedirs(folder, exist_ok=True)
    size = 0
    for st, x in by.items():
        t = json.dumps(x, separators=(",", ":"), ensure_ascii=False)
        open(os.path.join(folder, f"{st}.json"), "w", encoding="utf-8").write(t)
        size += len(t.encode("utf-8"))
    LIGHT_MODE[iid] = "split"
    return size


# The topics' short names in the bar (2026-12-04, the owner: one or two words; the full name is the tip). A topic not
# here shows its full name. (Topics are keyed by their full names, which the data's filters carry.)
SHORT_TOPIC = {
    'Sludge on farmland': 'Farm sludge',
    'Deepfakes and elections': 'Election deepfakes',
    'Hiring, insurance and decisions': 'Hiring and decisions',
    'Age checks for adult websites': 'Age checks',
    'Design and privacy codes': 'Design codes',
    'Bans and limits': 'Bans',
    'Access and protections': 'Protections',
    'Medication abortion': 'Abortion pills',
    'Background checks and purchase rules': 'Background checks',
    'Ghost guns and devices': 'Ghost guns',
    'Firearms in schools': 'Guns in schools',
    'Mail and absentee voting': 'Mail voting',
    'Voter registration': 'Registration',
    'Election administration and security': 'Election security',
    'Presidential electors and popular vote': 'Electors',
    'Birth certificates and IDs': 'IDs',
    'Bathrooms and locker rooms': 'Bathrooms',
    'Discrimination protections': 'Protections',
    'Medical cannabis': 'Medical',
    'Hemp-derived THC': 'Hemp THC',
    'Buildings and retrofits': 'Buildings',
    'Early warning and monitoring': 'Early warning',
    'Earthquakes caused by wells': 'Wells',
    'Faults and hazard maps': 'Fault maps',
    'Pore space and liability': 'Pore space',
    'Class VI wells and primacy': 'Class VI wells',
    'Direct air capture': 'Air capture',
    'Setbacks and bans': 'Setbacks',
    'Orphan wells and plugging': 'Orphan wells',
    'Wastewater and disposal wells': 'Wastewater',
    'Methane and flaring': 'Methane',
    'Offshore drilling': 'Offshore',
    'Single payer and universal coverage': 'Single payer',
    'Marketplaces and the ACA': 'ACA marketplaces',
    'Domestic violence and stalking': 'Domestic violence',
    'Child sexual abuse': 'Child abuse',
    'Camping and sleeping bans': 'Camping bans',
    'Housing first and services': 'Housing first',
    'Gas and diesel taxes': 'Fuel taxes',
    'Electric vehicle fees and mileage charges': 'EV fees',
    'Naloxone and test strips': 'Naloxone',
    'Overdose prevention sites and harm reduction': 'Harm reduction',
    'Insurance coverage': 'Insurance',
    'Emergency contraception': 'Emergency',
    '988 and crisis response': '988 and crisis',
    'Labels and warnings': 'Labels',
    'Ultra-processed food': 'Ultra-processed',
    'Free meals for all': 'Free meals',
    'Meal debt and lunch shaming': 'Meal debt',
    'Bag and foam bans': 'Bag bans',
}


def current_spans(states, congress):
    """{state: its current session's label ("2025–26", "2026")}: This session's counts say which years they cover (the
    tip on "Current sessions", lists_pages/issueviews.js; 2026-12-04, the owner)."""
    out = {}
    for st, d in {**states, **(congress or {})}.items():
        for f in d["files"]:
            if f.get("page") == "./" and not f.get("light"):
                out[st] = f.get("label") or str(f["session"])
    return out


def issue_bar(issue, year_menu, year, by, names, has_us, one=None):
    """The bar under the issue's description (2026-12-04, the owner's structure), kept in view as the page scrolls: the
    three views (This session, Laws passed, All years), then one set of choices that every view follows (the year only
    in All years; the outcome, the state, the sponsors' party), and the issue's own topics as buttons with counts
    (lists_pages/issueviews.js draws the counts and the views; without scripts the bar stays hidden and All years shows)."""
    if year == "all":
        tabs = ('<a href="#session" data-v="session">This session</a><a href="#laws" data-v="laws">Laws passed</a>'
                '<a href="#all" data-v="all">All years</a>')
    else:
        tabs = '<a href="./">This session</a><a href="./#laws">Laws passed</a><a href="#all" data-v="all">All years</a>'
    states = "".join(f'<option value="{st}">{e(names[st])}</option>' for st in sorted(by, key=lambda s: names[s]) if by[st][0])
    if has_us:
        states += '<option value="us">Congress</option>'
    topics = "".join(f'<button type="button" data-t="f:{e(re.sub(r"[^a-z]+", "-", k.lower()))}" data-name="{e(k)}" title="{e(k)}" aria-pressed="false">{e(SHORT_TOPIC.get(k, k))}<small></small></button>'
                     for k in issue.get("filters", {}))
    # (Laws a court struck down or blocked: bill_items()'s "court"; issueviews.js drops the chip on an issue with none.)
    topics += ('<button type="button" data-t="f:court" data-name="Court rulings" title="Laws a court struck down or blocked, or a lawsuit challenges"'
               ' aria-pressed="false">Court rulings<small></small></button>') if topics else ""
    # (A box for words in a bill's number or title, at the end of the topics' row: 2026-12-14, the owner.)
    find = ('<span class="ifind"><input type="search" id="iq" placeholder="Find words or a number" aria-label="Find bills by words in their title or by number"'
            ' autocomplete="off" spellcheck="false" enterkeyhint="search"></span>')
    chips = (f'<div class="chips" id="chips" role="group" aria-label="Topics"><button type="button" data-t="" data-name="All" aria-pressed="true">All<small></small></button>{topics}{find}</div>'
             if topics else f'<div class="chips">{find}</div>')
    # (The choices as one sentence of words, no boxes: 2026-12-04, the owner's pick, "Bar A".)
    every = "Every state and Congress" if has_us else "Every state"
    return (f'<div class="ibar" id="ibar" hidden>\n<div class="ib1"><span class="ibn" aria-hidden="true">{e(issue["name"])}</span>'
            f'<nav class="ivw" aria-label="Views">{tabs}</nav>'
            f'<p class="fsent" id="ibsel"><span class="yrw">{year_menu}<span class="sep"> · </span></span>Showing '
            '<select id="outcome" aria-label="Outcome" autocomplete="off"><option value="">all bills</option><option value="law">bills that became law</option><option value="moving">bills that passed a committee</option></select>'
            # (A state's own page, /issues/<id>/<st>/: the choice is kept for the scripts, out of sight.)
            + (f'<span hidden>' if one else "")
            + f' in <select id="stsel" aria-label="State" title="{every}" autocomplete="off"><option value="">All states</option>{states}</select>'
            + ("</span>" if one else "")
            + ' from <select id="party" aria-label="Sponsors&rsquo; party" autocomplete="off"><option value="">any party</option><option value="D">Democrats</option><option value="B">both parties</option>'
            '<option value="R">Republicans</option><option value="-">committees</option></select></p>'
            f'<button type="button" class="ibfol">Follow</button></div>\n{chips}</div>')


def num_button(st, f, b, href, text):
    """A bill's number, as the button that opens the bill in place below its row (the whole row is its target): the
    state's own bill panel, drawn by the state's page in a frame (lists_pages/embed.js's Opener, as on Your bills and
    shared lists), or for a bill from the older records (no page on this site) a short panel from the row with the
    legislature's link. data-h: the state's page for the bill, or the legislature's (else empty)."""
    rid = row_id(st, f, b)
    # (2026-12-09, mock: the number links the bill's own page here, /ny/bill/S1234 (another session's
    # /ny/bill/2023/S1234), as on the lists' rows (watchrows.js): the button keeps the number's place unseen (its name in
    # aria-label), and the link (.numl) sits in the same grid cell over it; the rest of the row still opens the bill in
    # place. Not for an older year's bill: no page here.)
    if f.get("light"):
        return (f'<button type="button" class="num rowbtn" data-open="{rid}" data-h="{e(href)}" aria-expanded="false" '
                f'aria-controls="emb-{rid}">{e(text)}</button>')
    num = re.sub(r"(?<=\d)[A-Z]$", "", b[2])
    own = f"/{f['state']}/bill/{'' if f['page'] == './' else str(f['session']) + '/'}{num}"
    return (f'<button type="button" class="num rowbtn" data-open="{rid}" data-h="{e(href)}" aria-expanded="false" '
            f'aria-controls="emb-{rid}" aria-label="{e(text)}"><span class="ng">{e(text)}</span></button>'
            f'<span class="numl"><a href="{e(own)}" title="{e(text)} on its own page">{e(text)}</a></span>')


# The issue pages' first year (2026-11-29, the owner: back to 2015, from each state's light history).
EARLIEST = 2015


# Each issue's feeds (RSS 2.0; 2026-12-01, the owner: in time for January's new bills; a full "follow this issue" design
# waits for a mock): /issues/<id>/feed.xml, the newest bills on the issue in every state, and /issues/<id>/<st>.xml, one
# state's (Congress: us.xml). Only the bills of each state's current session (its main page's) and of the next one
# (prefiled bills), newest first by the day each was introduced (or prefiled): a day the record itself gives, the same
# on every build, where a "first matched" day would need a memory kept between builds (lost with the build cache) and
# would date every bill on day one. The cost: a bill that comes onto the issue later (amended) keeps its introduction's
# day, so in a busy issue it can fall below the feed's cut. One item per bill, its guid the bill (state, session,
# number), so a feed reader or newsletter tool shows each bill once; the status is where the bill was when the feed
# first listed it. The national feed is a file; the per-state ones (about 2,650 issue-state pairs with bills on
# 2026-12-01, and the site was already 17,269 files of Cloudflare Pages' 20,000 a deployment) are made on request by the
# site's Function (lists_pages/bill_worker.js's stateFeed()) from one file per issue, /issues/<id>/by-state.txt: a first
# line of JSON, {"head": [start, end], st: [start, end], ...} (byte offsets after that line), then the channel's head with
# {{NAME}} and {{ST}} to fill in and each state's items, so the Function decodes only the one state's (the largest file,
# Voting's, is about 1.7 MB; decoding it whole took about 2 ms of CPU of the free plan's 10).
FEED_MAX = 200
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MON3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def rfc822(d):
    """"2027-01-08" -> "Fri, 08 Jan 2027 12:00:00 GMT" (noon UTC: the records give days, not times; as the lists' feeds)."""
    from datetime import date
    t = date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    return f"{WEEKDAYS[t.weekday()]}, {t.day:02d} {MON3[t.month - 1]} {t.year} 12:00:00 GMT"


def x(s):
    """Text for XML."""
    return html.escape(str(s or ""), quote=False)


def short_title(t, n=110):
    """A headline's title: cut at a word near n characters, with "…" (the lists' feeds cut theirs the same way)."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    if len(t) <= n:
        return t
    c = t[:n]
    i = c.rfind(" ")
    return (c[:i] if i > n * 0.6 else c).rstrip(",;: ") + "…"


def feed_rows(iid, d):
    """A state's bills on the issue in its current and next sessions: [(day, dated, f, b)], dated False when the day is the
    last action's (an issues file written before the introduction days were kept)."""
    out = []
    for f in d["files"]:
        if f.get("light") or not (f["page"] == "./" or f.get("upcoming")):
            continue
        first = f.get("first") or {}
        for b in f["bills"]:
            if iid not in b[0]:
                continue
            when = first.get(b[2]) or ""
            dated = bool(re.match(r"\d{4}-\d\d-\d\d$", when))
            if not dated:
                when = (b[5] or "")[:10]
            if re.match(r"\d{4}-\d\d-\d\d$", when):
                out.append((when, dated, f, b))
    return out


def feed_item(iid, st, name, when, dated, f, b, with_state):
    """One bill's <item>: its number and title (and its state's name in the national feed), a link to its own page
    (/<st>/bill/<session>/<number>: with the session, so the link still names this bill after the state's main page moves
    to the next session), its status in the state page's words, the day, the sponsors' party."""
    num = re.sub(r"(?<=\d)[A-Z]$", "", b[2])
    numbers = shown(b[2], b[10] if len(b) > 10 else (), st)
    title = f"{numbers} · {short_title(b[3]).rstrip('.')}" + (f" ({name})" if with_state else "")
    link = f"{site_meta.root()}{st}/bill/{f['session']}/{num}"
    status = stage_text(b) or ("Prefiled" if f.get("upcoming") else "")
    why = (b[9].get(iid) if len(b) > 9 else "") or ""
    lines = [
        f"{name}, {f['label']} session. {'Prefiled' if f.get('upcoming') else 'Introduced'} {day(when)}." if dated
        else f"{name}, {f['label']} session. Last action {day(when)}.",
        f"Where it is now: {status}." if status else "",
        f"{PARTY_TAGS[party(b)][1]}." if party(b) in PARTY_TAGS else "",
        b[3] if len(b[3]) > 110 else "",
        ("One part of a larger bill: " if is_part(iid, b) else "") + why if why and why.lower() not in b[3].lower() else "",
    ]
    text = "".join(f"<p>{html.escape(t)}</p>" for t in lines if t)
    return (f"<item>\n<title>{x(title)}</title>\n<link>{x(link)}</link>\n"
            f'<guid isPermaLink="false">statebilltracker:{st}:{f["session"]}:{x(num)}</guid>\n'
            f"<pubDate>{rfc822(when)}</pubDate>\n<category>{x(name)}</category>\n<description>{x(text)}</description>\n</item>")


def feed_head(title, link, self_url, desc):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
            f"<title>{x(title)}</title>\n<link>{x(link)}</link>\n"
            f'<atom:link href="{x(self_url)}" rel="self" type="application/rss+xml"/>\n'
            f"<description>{x(desc)}</description>\n<language>en-us</language>\n<ttl>120</ttl>")


def ordered(rows):
    """[(day, state, dated, bill, file)], newest first; within a day by state, then number."""
    nkey = lambda n: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", n)]
    rows = sorted(rows, key=lambda r: (r[1], nkey(r[3][2])))
    return sorted(rows, key=lambda r: r[0], reverse=True)


def feeds(site, issue, states, congress):
    """Writes the issue's feed.xml and by-state.txt (above); gives the states with bills in them, {st: count}."""
    iid, root = issue["id"], site_meta.root()
    page = f"{root}issues/{iid}/"
    rows = ordered([(when, st, dated, b, f) for st, d in states.items() for when, dated, f, b in feed_rows(iid, d)])
    name = issue["name"]
    desc = (f"{DESC.get(iid, '')} The newest bills first, by the day each was introduced, in every state's current "
            "session on State Bill Tracker. Congress has its own feed.").strip()
    items = [feed_item(iid, st, states[st]["name"], when, dated, f, b, True) for when, st, dated, b, f in rows[:FEED_MAX]]
    head = feed_head(f"{name}: new bills in state legislatures · State Bill Tracker", page, page + "feed.xml", desc)
    body = head + (f"\n<lastBuildDate>{rfc822(rows[0][0])}</lastBuildDate>" if rows else "") + "\n" + "\n".join(items) + "\n</channel>\n</rss>\n"
    open(os.path.join(site, "issues", iid, "feed.xml"), "w", encoding="utf-8").write(body)
    # Each state's (and Congress's) items, for the Function.
    every = {**states, **congress}
    st_head = feed_head(f"{name}: new bills in {{{{NAME}}}} · State Bill Tracker", page + "#{{ST}}", page + "{{ST}}.xml",
                        f"{DESC.get(iid, '')} Bills in {{{{NAME}}}}, the newest first, by the day each was introduced.".strip())
    blocks, counts = {"head": st_head + "\n"}, {}
    for st in sorted(every):
        mine = ordered([(when, st, dated, b, f) for when, dated, f, b in feed_rows(iid, every[st])])
        counts[st] = len(mine)
        blocks[st] = "".join(x_ + "\n" for x_ in ([f"<lastBuildDate>{rfc822(mine[0][0])}</lastBuildDate>"] if mine else [])
                             + [feed_item(iid, st, every[st]["name"], when, dated, f, b, False) for when, _, dated, b, f in mine[:FEED_MAX]])
    index, at, body = {}, 0, []
    for k, text in blocks.items():
        raw = text.encode("utf-8")
        index[k] = [at, at + len(raw)]
        at += len(raw)
        body.append(raw)
    with open(os.path.join(site, "issues", iid, "by-state.txt"), "wb") as out:
        out.write(json.dumps(index, separators=(",", ":")).encode() + b"\n" + b"".join(body))
    return counts



def write_recent(site, issue, states, congress):
    """/issues/<id>/recent.json, for "Follow this issue" (lists_pages/issuefollow.js; 2026-12-01, the owner): the bills on
    the issue in each state's current and next sessions (as the feeds), {st: [[session, number, introduced, became law,
    last action, stage, and, when known, where in a long "What it does" in parts it matched: "offset|words" ("" when
    not), and the passage that matched where the title doesn't name the issue (why_shown())], ...]} (days "" when the record has none; the last two order the list on Your bills). The page tells what's new by the keys (state, session, number) it hasn't
    seen; the rows themselves come from the status pieces, as on the rest of Your bills. Much smaller than bills.json
    (every year, titles and all)."""
    iid, out = issue["id"], {}
    for st, d in {**states, **congress}.items():
        rows = []
        for f in d["files"]:
            if f.get("light") or not (f["page"] == "./" or f.get("upcoming")):
                continue
            first = f.get("first") or {}
            for b in f["bills"]:
                if iid in b[0]:
                    law = (b[8] if len(b) > 8 else "") if b[4] == 5 else ""
                    at = (f.get("at") or {}).get(b[2], {}).get(iid)
                    # (Why it's on the issue, where its title doesn't say: the issue page's line, why_shown().)
                    why = why_shown(iid, b)
                    rows.append([f["session"], b[2], (first.get(b[2]) or "")[:10], (law or "")[:10] or (1 if b[4] == 5 else ""), (b[5] or "")[:10], b[4]]
                                + ([at or ""] if at or why else []) + ([why] if why else []))
        if rows:
            out[st] = rows
    json.dump(out, open(os.path.join(site, "issues", iid, "recent.json"), "w"), separators=(",", ":"))

def feed_box(iid, names):
    """The issue page's "Get new bills by RSS" (folded, as the list editor's feed line: common.js's feedLine()): the
    address for every state, or one state's from the menu, with Copy."""
    root = site_meta.root()
    opts = "".join(f'<option value="{st}">{e(names[st])}</option>' for st in sorted(names, key=lambda s: names[s]) if st != "us")
    if "us" in names:
        opts += '<option value="us">Congress</option>'
    url = f"{root}issues/{iid}/feed.xml"
    return (f'<details class="feedline" id="feedBox"><summary>Get new bills by RSS</summary>'
            f'<p>New bills on this issue as they&rsquo;re introduced. Paste the address into a feed reader such as Feedly or '
            f'Inoreader; in Mailchimp, Substack or Buttondown, choose &ldquo;RSS to email&rdquo; and paste it; Slack&rsquo;s RSS '
            f'app posts it to a channel.</p>'
            f'<div class="row"><select id="feedSt" aria-label="Which bills"><option value="">All states</option>{opts}</select>'
            f'<input type="text" id="feedUrl" readonly value="{e(url)}" data-base="{e(root)}issues/{iid}/" aria-label="The feed&rsquo;s address">'
            f'<button type="button" class="btn" id="feedCopy">Copy</button></div></details>')


def site_link(href):
    """A bill's link from the site's top (the front page's panel): the issue page's "../../ny/#S1234" as "ny/#S1234"; a
    legislature's own address as it is."""
    return href[len("../../"):] if href.startswith("../../") else href


def is_part(iid, b):
    return iid in (b[13] if len(b) > 13 else [])


# The tile map's grid (row, column): the front page's (home.html's GRID, read from it: one copy).
def _grid():
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "home.html"), encoding="utf-8").read()
    m = re.search(r"\nconst GRID = \{(.*?)\};\n", src, re.S)
    if not m:
        raise SystemExit("issues: home.html's GRID wasn't found")
    return {code: (int(r), int(c)) for code, r, c in re.findall(r"\b([A-Z]{2}): \[(\d+), (\d+)\]", m.group(1))}


GRID = _grid()
SHORT = {"datacenters": "data centers", "pfas": "PFAS", "ai": "artificial intelligence", "kidsonline": "children online",
         "phones": "phones in schools", "housing": "housing supply", "minwage": "minimum wage", "repair": "right to repair",
         "betting": "sports betting", "drugcosts": "drug costs", "abortion": "abortion", "firearms": "firearms",
         "vouchers": "school vouchers", "voting": "voting", "immigration": "immigration",
         "tenants": "rent and tenants", "proptax": "property tax relief", "transgender": "transgender people", "dei": "DEI",
         "cannabis": "cannabis", "privacy": "data privacy", "campaignfinance": "campaign finance",
         "redistricting": "redistricting", "paidleave": "paid leave", "childcare": "child care", "ivf": "IVF and fertility",
         "fluoride": "fluoride", "nuclear": "nuclear energy", "wildfire": "wildfire", "earthquakes": "earthquakes", "volcanoes": "volcanoes", "landslides": "landslides", "flooding": "flooding", "ccs": "carbon capture", "oilgas": "oil and gas drilling", "noncompete": "noncompetes",
         "strentals": "short-term rentals", "water": "water rights", "psychedelics": "psychedelics", "cryptoatm": "crypto ATMs",
         "medicaidwork": "Medicaid work requirements", "dst": "daylight saving time", "books": "book bans",
         "medicaldebt": "medical debt", "police": "police accountability", "deathpenalty": "death penalty",
         "vaccines": "vaccines", "unions": "unions", "initiatives": "ballot initiative rules", "rcv": "ranked-choice voting", "popularvote": "popular vote compact",
         "utilityrates": "utility rates", "climate": "climate and clean energy", "esg": "investing and boycotts",
         "religion": "religion in schools", "childlabor": "child labor", "protest": "protest laws", "kratom": "kratom",
         "coverage": "health coverage", "assault": "sexual & domestic abuse",
         "homeless": "homelessness", "incometax": "income tax rates", "grocerytax": "grocery taxes", "tipstax": "taxes on tips and overtime",
         "retiretax": "taxes on retirement income", "familycredits": "child and earned income credits", "gastax": "gas taxes and EV fees",
         "filmtax": "film tax credits", "estatetax": "estate taxes", "sintax": "tobacco and alcohol taxes", "homeinsurance": "homeowners insurance",
         "bail": "bail and pretrial", "overdose": "drugs and overdoses", "contraception": "contraception",
         "mentalhealth": "mental health and 988", "foodadditives": "food additives", "schoolmeals": "school meals",
         "plastics": "plastics and packaging", "heat": "workplace heat", "samesex": "same-sex marriage",
         "collegecost": "college costs", "colleges": "colleges"}


def step(n):
    return 3 if n >= 15 else 2 if n >= 5 else 1 if n else 0


def covers(f, year):
    return f["session"] <= year < f["session"] + (f.get("years") or 1)


def met(f, year):
    """Whether the legislature met that year: a session file covering it, with bills introduced or acted on then (a
    two-year session's file covers an even year Texas's Legislature doesn't meet in; a few stray actions don't count)."""
    if not covers(f, year):
        return False
    if "active" not in f:
        return True
    n = f["active"].get(str(year), 0)
    return n > 0 if f.get("upcoming") else n >= max(5, 0.02 * (f.get("total") or 0))


def row_years(f, b):
    """A bill's years on the issue pages: (introduced, last year alive, year it became law or 0). Alive from its
    introduction (its session's first year at the earliest record) through its last action, but not past its session's
    end: Illinois and New Jersey close a General Assembly with a line on every pending bill in the next January, which
    isn't the bill moving then. (lists_pages/issueyear.js counts one year's bills from these, as year_view() does.)"""
    intro, law = (b[7] if len(b) > 7 else f["session"]), (b[8] if len(b) > 8 else "")
    last = min(int((b[5] or "0")[:4] or 0), f["session"] + (f.get("years") or 1) - 1)
    return intro, max(intro, last), int((law or "")[:4] or 0)


def year_view(iid, states, year, hi=None):
    """For one issue and calendar year: {state: (bills alive that year, became law that year, rows)}, the states with a
    session that year, and each state's session label and bill total. A bill is alive from the year it was introduced
    through the year of its last action, and in the year it became law. With hi, the years from year through hi ("All years"): each bill once, alive in
    any of them, a law if it became one in any of them; the sessions' labels joined and their totals added."""
    lo, hi = year, hi or year
    by, open_, info = {}, set(), {}
    for st, d in states.items():
        rows, seen, labels, total = [], set(), [], 0
        for f in d["files"]:
            if any(covers(f, y) for y in range(lo, hi + 1)):
                labels.append(f["label"])
                total += f.get("total") or 0
            if any(met(f, y) for y in range(lo, hi + 1)):
                open_.add(st)
            for b in f["bills"]:
                if iid not in b[0]:
                    continue
                intro, last, law = row_years(f, b)
                # A bill that became law in a year counts among that year's bills too (New Jersey's governor signs bills
                # in the January after its session ends: a law, with no bills, in that year's column otherwise).
                passed = lo <= law <= hi
                new = passed or (intro <= hi and lo <= last)
                key = (f["session"], b[2])
                if (new or passed) and key not in seen:
                    seen.add(key)
                    rows.append((f, b, new, passed))
        if labels:
            info[st] = (", ".join(labels), total)
        if rows:
            by[st] = (sum(1 for r in rows if r[2]), sum(1 for r in rows if r[3]), rows)
    return by, open_, info


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def facts_line(iid, by, names, ytext, upcoming, us_n=0, us_l=0, yin=None):
    """The issue page's sentence of counts, written into the page for readers and search engines (2026-11-28, the
    owner: SEO item 5): "In 2026, 31 states considered 412 bills on data centers; 27 became law in 14 states (most
    recent: Virginia HB 2084, October 2026). Congress: 9 bills, none became law." Plain text."""
    # (After "bills on": the short names, a few reworded to read as a phrase.)
    short = {"popularvote": "the National Popular Vote compact", "assault": "sexual assault and domestic violence",
             "heat": "heat protections for workers", "esg": "state investing and boycott rules"}.get(iid) or SHORT.get(iid, "this")
    n_bills = sum(v[0] for v in by.values())
    n_states = sum(1 for v in by.values() if v[0])
    nw = lambda n, w: f"{n:,} {w}{'' if n == 1 else 's'}"
    # ("Since 2015" on the All years page, not "In 2015–2027": the last year is next year's prefiled bills; 2026-12-04, the owner.)
    yin = yin or f"In {ytext}"
    if upcoming:
        out = (f"So far, {nw(n_states, 'state')} {'has' if n_states == 1 else 'have'} prefiled {nw(n_bills, 'bill')} on {short} for {ytext}."
               if n_bills else f"No bills on {short} have been prefiled for {ytext} yet.")
    elif not n_bills:
        out = f"{yin}, no state considered a bill on {short}."
    else:
        out = f"{yin}, {nw(n_states, 'state')} considered {nw(n_bills, 'bill')} on {short}"
        laws = [(b[8] or "", st, b) for st, (_, _, rows) in by.items() for f, b, new, passed in rows if passed and b[4] == 5]
        law_states = len({st for _, st, _ in laws})
        if laws:
            day_, st, b = max(laws, key=lambda x: x[0])
            when = f", {MONTHS[int(day_[5:7]) - 1]} {day_[:4]}" if re.match(r"\d{4}-\d{2}", day_) else ""
            out += (f"; {len(laws):,} became law in {nw(law_states, 'state')}"
                    f" (most recent: {names[st]} {shown(b[2], (), st)}{when}).")
        else:
            out += "; none became law."
    if us_n:
        out += f" Congress: {nw(us_n, 'bill')}" + ("" if upcoming else f", {us_l if us_l else 'none'} became law") + "."
    return out


def one_facts(iid, st, place, by, congress, yin):
    """A state's own page's sentence of counts (2026-12-13): "Since 2015, New York considered 412 bills on sexual assault
    and domestic violence; 61 became law (most recent: S 1270, November 2026)." Congress's page the same."""
    short = {"popularvote": "the National Popular Vote compact", "assault": "sexual assault and domestic violence",
             "heat": "heat protections for workers", "esg": "state investing and boycott rules"}.get(iid) or SHORT.get(iid, "this")
    if st == "us":
        by = year_view(iid, congress, EARLIEST, 9999)[0] if congress else {}
    n, laws_n, rows = by.get(st, (0, 0, []))
    nw = lambda k, w: f"{k:,} {w}{'' if k == 1 else 's'}"
    if not n:
        return f"{yin}, {place} considered no bills on {short}."
    out = f"{yin}, {place} considered {nw(n, 'bill')} on {short}"
    laws = [(b[8] or "", b) for f, b, new, passed in rows if passed and b[4] == 5]
    if laws:
        day_, b = max(laws, key=lambda x: x[0])
        when = f", {MONTHS[int(day_[5:7]) - 1]} {day_[:4]}" if re.match(r"\d{4}-\d{2}", day_) else ""
        return out + f"; {len(laws):,} became law (most recent: {shown(b[2], (), st)}{when})."
    return out + "; none became law."


def lower_name(name):
    """An issue's name inside a sentence: "Sexual assault and domestic violence" -> "sexual assault and domestic
    violence", leaving names that start with a capitalized word ("AI in elections", "ESG") as they are."""
    return name if name[1:2].isupper() else name[0].lower() + name[1:]


def badge(laws):
    return f'<span class="lawn" aria-hidden="true">{laws}</span>' if laws else ""


# Sponsors' party on the maps: each state's bills that year split D, B (both), R, and none (committee or unknown), left
# to right like the political spectrum (home.html draws the same bar from summary.json's counts).
PARTS = (("D", "Democrats"), ("B", "both parties"), ("R", "Republicans"), ("-", "committee or none"))


def far_of(by):
    """summary.json's "far": each place's bills that year that got out of a committee without becoming law in it (the
    front page's issue map shades by how far bills got: filed, passed a committee, became law; 2026-12-21, the owner)."""
    out = {}
    for st, v in by.items():
        k = sum(1 for _, b, new, passed in v[2] if new and not passed and 1 <= b[4] <= 6)
        if k:
            out[st] = k
    return out


def split(rows):
    """[D, B, R, none]: a state's bills alive that year by sponsors' party."""
    out = [0, 0, 0, 0]
    for _, b, new, _ in rows:
        if new:
            out["DBR".find(party(b)) if party(b) in ("D", "B", "R") else 3] += 1
    return out


def split_words(sp):
    return ", ".join(f"{k} {w}" for k, (_, w) in zip(sp, PARTS) if k)


def pbar(sp):
    """The thin bar along a tile's bottom: not drawn (the owner's choice 2026-11-17: hard to see on the green; the panel and
    the chart view show the split)."""
    return ""


def reach_class(n, far, laws):
    """A tile's shade by how far the bills got (2026-12-21, the owner, as the front page): h0 none, h1 filed, h2 one got out
    of a committee; a law outlines the tile (lawo) instead of a badge."""
    return "h2 lawo" if laws else "h2" if far else "h1" if n else "h0"


def tile_map(iid, by, names, open_, year, upcoming, nodata=(), spans=None, us=None):
    """The tile map, each state shaded by its bills on the issue introduced that year, with the number that became law,
    each square a link to the state's bills below. A state with no bills that year is "no session" when its legislature
    didn't meet (Texas in even years), "no data" when it met but the site has no data for that year (nodata), and "no
    bills filed yet" for next year."""
    out = []
    for code, (r, c) in GRID.items():
        st = code.lower()
        style = f"grid-row:{r + 1};grid-column:{c + 1}"
        if st not in names:
            out.append(f'<span class="off" style="{style}" title="Coming soon" aria-label="{code}, coming soon">{code}</span>')
            continue
        n, laws = by[st][:2] if st in by else (0, 0)
        if st not in open_ and not n and not laws:
            gap = not upcoming and st in nodata
            label = (f"{names[st]}: no bills filed yet for {year}" if upcoming else
                     f"{names[st]}: no data on this site for {year}" if gap else f"{names[st]}: no regular session in {year}")
            out.append(f'<span class="off {"nodata" if gap else "wait"}{" cdot" if st == "dc" else ""}" style="{style}" title="{e(label)}" aria-label="{e(code + ", " + label)}">{"" if st == "dc" else code}</span>')
            continue
        label = (f"{names[st]}: {n} bill{'' if n == 1 else 's'}{' prefiled' if upcoming else ''} in {year}" if n else f"{names[st]}: none in {year}")
        far = far_of({st: by[st]}).get(st, 0) if st in by else 0
        label += f", {far} passed a committee" if far else ""
        label += f", {laws} became law" if laws else ""
        # (All years: a state with fewer of them says which it has.)
        label += f" (data for {spans[st]})" if spans and st in spans else ""
        sp = split(by[st][2]) if st in by else [0, 0, 0, 0]
        said = f"; sponsors: {split_words(sp)}" if n else ""
        # (Its own page, /issues/<id>/<st>/, for search engines and a click with a modifier key; a plain click picks the
        # state on this page.)
        href = f"{st}/" if st in by and by[st][0] + by[st][1] else "#bills"
        span = f' data-span="{e(spans[st])}"' if spans and st in spans else ""
        out.append(f'<a href="{href}" data-st="{st}" data-name="{e(names[st])}"{span} class="{reach_class(n, far, laws)}{' cdot' if st == 'dc' else ''}" style="{style}" title="{e(label + said)}" aria-label="{e(code + ", " + label + said)}" role="button" aria-pressed="false" aria-controls="panel">{'' if st == 'dc' else code}{pbar(sp)}</a>')
    # Congress: one wide tile in the map's empty top row, as on the front page (2026-12-14, the owner: it couldn't be
    # picked on the map), shaded on the states' scale; clicking it picks Congress in the bar's "in" menu.
    if us and us[0] + us[1]:
        n, laws, far = (list(us) + [0])[:3]
        label = (f"Congress: {n} bill{'' if n == 1 else 's'}{' prefiled' if upcoming else ''} in {year}" + (f", {far} passed a committee" if far else "")
                 + (f", {laws} became law" if laws else ""))
        out.append(f'<a href="us/" data-st="us" data-name="Congress" class="fed {reach_class(n, far, laws)}" style="grid-row:1;grid-column:5 / span 3" title="{e(label)}" aria-label="{e(label)}" role="button" aria-pressed="false" aria-controls="panel"><span class="fl"><small>U.S.</small>Congress</span></a>')
    return ('<div class="mapbox" id="mapbox"><div class="tiles">' + "".join(out) + "</div>"
            '<div class="chart" id="chart" role="group" aria-label="States by number of bills"></div></div>')


def no_data(states, year):
    """The states whose legislature met that year but whose data for it isn't on the site: no session file covers the
    year (Indiana's, Utah's and Virginia's pages begin with 2024)."""
    return {st for st, d in states.items() if not any(covers(f, year) for f in d["files"])}


def ranges(ys):
    """[2017, 2018, 2019, 2021] -> "2017–2019, 2021"."""
    out, ys = [], sorted(ys)
    for y in ys:
        if out and y == out[-1][1] + 1:
            out[-1][1] = y
        else:
            out.append([y, y])
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in out)


def year_spans(states, years, default):
    """{state: "2017–2022, 2024–2027"} for each state whose data covers fewer than all the years the pages show (its
    older records begin later, or have a gap before its pages begin: Colorado's end with 2022, its pages begin with 2024).
    Next year's prefiled bills don't count: few states list them yet."""
    shown = [y for y in years if y <= default]
    out = {}
    for st, d in states.items():
        have = [y for y in shown if any(covers(f, y) for f in d["files"])]
        if len(have) < len(shown):
            out[st] = ranges(have) if have else "none"
    return out


# A bill row's party slot when its sponsors have no party (committee bills): kept, empty, so the pips, the status and the
# date line up down the list (2026-12-04, the owner).
EMPTY_PARTY = '<span class="pty none" aria-hidden="true"></span>'


# A status that says the bill is over (its session's "This session" groups leave it out): billfacts.js's words.
OVER = re.compile(r"^(?:Passed both houses, never|Died|Vetoed|Failed|Passed one house only|Passed the [A-Z][A-Za-z ]* only\b|Set aside|Sent to study|Voided|Withdrawn|Lost|Indefinitely|"
                  r"Held|Deferred|Tabled|Not passed|Carried over|Out of time|Ended|Vote failed|Defeated|Rejected|Killed|"
                  r"Voted down|Missed|Left in|Passed as part|Now part)")


def now_group(f, b):
    """A bill's group in "This session" (2026-12-04, the owner): "l" became law, "m" moving (out of a committee, not
    over: "Passed a committee"), "v" sent to the voters (or taken off the ballot), "w" waiting in committee ("In committee"), "x" over without becoming law; "" for a bill not from a state's current (or next,
    prefiled) session."""
    if f.get("light") or not (f.get("page") == "./" or f.get("upcoming")):
        return ""
    words = stage_text(b)
    if b[4] == 5:
        return "l"
    # (2026-12-21, the owner: a bill whose words became law inside another bill is with the laws, "l"; a veto is its own
    # group, "t"; out of time and over are one, "x", "won't pass this session".)
    if re.match(r"(?:Passed as part|Now part)", words):
        return "l"
    if b[4] == 6 or words.startswith("Vetoed"):
        return "t"
    # (A next session's bills, prefiled: their own group, 2026-12-14, the owner couldn't find them among "In committee".)
    if f.get("upcoming") and b[4] == 0:
        return "p"
    if OVER.match(words) or b[4] == 6:
        return "x"
    # (2026-12-14, the owner: bills on the governor's desk and bills whose session's floor votes are over were together
    # under "Passed a committee". The desk is its own group, "d"; once a session's floor votes are over (any of its bills
    # says so: billfacts.js's "· floor votes over"), its bills short of passing both houses are "o", out of time; a bill
    # that passed both still goes to the governor.)
    if b[4] == 4:
        return "d"
    if b[4] <= 2 and floor_over(f):
        return "x"
    # (Constitutional amendments and other measures that passed both houses and went to the voters stop at stage 3, and
    # were among "Passed a committee": their own group, "v", 2026-12-15: Arizona's HCR 2048, removed from the ballot.)
    if b[4] == 3 and re.search(r"\bvoters?\b|\bballot\b", words, re.I):
        return "v"
    return "m" if 1 <= b[4] <= 3 else "w" if b[4] == 0 else "x"


def floor_over(f):
    """Whether a session's floor votes are over: one of its bills' status words says so (cached on the file)."""
    if "_floor_over" not in f:
        f["_floor_over"] = any(stage_text(b).endswith("· floor votes over") for b in f.get("bills", []))
    return f["_floor_over"]


# A bill whose title says it's a budget or omnibus bill (2026-12-04, the owner: California's SB 1206, "Insurance:
# omnibus.", is on Earthquakes for one of its parts): "omnibus", "trailer bill", "Budget Act", or California's one-word
# budget trailer titles ("Housing.", "State government.").
OMNIBUS = re.compile(r"\bomnibus\b|\btrailer bill\b|\bBudget Act\b|\bbudget bill\b", re.I)


def is_omnibus(st, b):
    """Whether a row's bill is a budget or omnibus bill (OMNIBUS), so its line says "One part of a larger bill"."""
    return bool(OMNIBUS.search(b[3]) or (st == "ca" and re.fullmatch(r"[A-Z][a-z]+(?: [a-z]+)?\.", b[3] or "")))


def why_shown(iid, b):
    """The passage that put a bill on the issue (write_issues()'s excerpts), as an issue page's row shows it: only where the
    title doesn't already name the issue ("State government." needs it, "Hospitals: seismic safety." doesn't), else "".
    bill_items() and write_recent() (Your bills' followed issues, 2026-12-06) both use it."""
    why = (b[9].get(iid) if len(b) > 9 else "") or ""
    named = issues.matches(issues.BY_ID[iid], b[3]) if iid in issues.BY_ID else False
    return why if why and not named and why.lower() not in b[3].lower() else ""


COURT_WORDS = re.compile(r"court|blocked|struck|challeng|upheld|circuit", re.I)
# (A law in force all the same: its note in grey, as tracker.html's IN_FORCE_NOTE.)
IN_FORCE_NOTE = {"challenged", "upheld", "in effect again", "struck down, stayed"}


def bill_items(iid, st, mine):
    """A state's (or Congress's) bills on the issue, one line each: laws first, then the furthest along; within a stage,
    the latest action first. data-st: the state; data-g: its group in "This session" (now_group()); data-d: the last
    action's day (the views' order)."""
    items = []
    for f, b, new, passed in sorted(sorted(mine, key=lambda x: x[1][5], reverse=True), key=lambda x: (x[1][4] != 5, -x[1][4])):
        fl = " ".join(re.sub(r"[^a-z]+", "-", x.lower()) for x in (b[1].get(iid) or []))
        # (A law a court struck down or blocked, or a suit challenges: the "Court rulings" chip, 2026-12-15, the owner.
        # By the note's words: a note for a repeal alone doesn't count.)
        L = (f.get("afterLaw") or {}).get(b[2]) if b[4] == 5 else None
        if L and COURT_WORDS.search(L[0]):
            fl = (fl + " court").strip()
        why = (b[9].get(iid) if len(b) > 9 else "") or ""
        # On the issue through one of its sections (build_data.py's write_issues(), issues.part_issues()).
        part = '<span class="part">One part of a larger bill</span>' if iid in (b[13] if len(b) > 13 else []) or is_omnibus(st, b) else ""
        # (A bill from the older records, titles and short summaries only: data-x, its part of a chart bar striped.)
        k = ' data-x="1"' if f.get("light") else f' data-k="{f["session"]}|{e(b[2])}|{e(b[5] or "")}"'
        g = now_group(f, b)
        k += f' data-st="{st}" data-d="{e(b[5] or "")}" data-y="{b[7] or ""}"' + (f' data-g="{g}"' if g else "")
        # (The years it counts in, as year_view() counts them: "introduced last law", law 0 for none; the year menu picks
        # one year's bills from these, lists_pages/issueyear.js.)
        k += ' data-a="{} {} {}"'.format(*row_years(f, b))
        # A "This bill would ..." excerpt (issues.excerpt(): California's digests) leads, as "Would ...", the official title
        # under it (2026-12-04, the owner: titles such as "Housing." say nothing about why the bill is here).
        would = re.match(r"(?:\u2026 )?(?:This|The) bill (would\b.*)", why or "")
        # One plain line a row (2026-12-04, the owner: rows were dense): the "Would ..." sentence or the title, two lines
        # at most; the official title under a "Would ..." line goes into the opened bill (data-title: the older bills'
        # short panel; a state's own card shows it); the passage that matched only where the title doesn't already name
        # the issue ("State government." needs it, "Hospitals: seismic safety." doesn't).
        named = issues.matches(issues.BY_ID[iid], b[3]) if iid in issues.BY_ID else False
        if would:
            k += f' data-title="{e(b[3])}"'
        # (Where in a long "What it does" in parts it matched: its card, opened here, puts that part first.)
        at = (f.get("at") or {}).get(b[2], {}).get(iid)
        if at:
            k += f' data-at="{e(at)}"'
        # A law's chapter or act number after its status, "Became law · Chapter 412, 2025" (law_no()); "in 2024", for a law
        # from another year than the one shown, only where the number doesn't already say the year.
        lawn = law_no(st, f, b)
        words = stage_text(b) + (f" in {b[8][:4]}" if b[4] == 5 and not passed and b[8] and b[8][:4] not in lawn else "")
        # (Laws passed shows the number alone, the status words hidden: CSS_PARTS.)
        stg = f'<span class="sw">{e(words)}</span> <span class="chn">{e(lawn)}</span>' if lawn else e(words)
        items.append(f'<li data-stage="{b[4]}" data-f="{e(fl)}" data-p="{party(b) or "-"}" data-n="{int(new)}" data-l="{int(passed)}"{k}>{num_button(st, f, b, link(f, b, iid if is_part(iid, b) else None), shown(b[2], b[10] if len(b) > 10 else (), st))}'
                     f'<span class="tags">{party_tag(party(b)) or EMPTY_PARTY}{pips(shade(b[4], words), st, words, b[2])}<span class="stg s{shade(b[4], words)}">{stg}</span>'
                     + f'<span class="stw">{day(b[5]) if b[5] else ""}</span></span>'
                     + (f'<span class="t lead" title="Official title: {e(b[3])}">{e(would.group(1)[:1].upper() + would.group(1)[1:])}</span>{part}' if would else
                        f'<span class="t">{e(b[3])}</span>' + part
                        + (f'<span class="why">{e(why_shown(iid, b))}</span>' if why_shown(iid, b) else ""))
                     + later_note(f, b)
                     + '</li>')
    return "".join(items)


# The table's note, All years and one year.
TNOTE_ALL = "Each bill counts once, whichever years it was active in."
TNOTE_YEAR = ("A bill counts in each year from its introduction to its last action in its session (in a two-year legislature, "
              "most are filed in the first year and keep moving in the second); &ldquo;Became law&rdquo; counts the year it "
              "did, and the bill counts that year too.")
# The map's key: the shading, the law badge, and the tiles of states without bills.
KEYS = {"base": '<span class="key"><i class="sq h0"></i>No bills</span><span class="key"><i class="sq h1"></i>Filed</span>'
                '<span class="key"><i class="sq h2"></i>Passed a committee</span>',
        "law": '<span class="key lawk"><i class="sq lawo"></i>Became law</span>',
        "up": '<span class="key"><i class="sq wait"></i>No bills filed yet</span>',
        "wait": '<span class="key"><i class="sq wait"></i>No session that year</span>',
        "nd": '<span class="key"><i class="sq nodata"></i>No data for this year</span>',
        "off": '<span class="key"><i class="sq off"></i>Not on the site yet</span>'}
UPCOMING_NOTE = "Most legislatures start taking bills in January; these are the bills prefiled so far."


def light_note(iid, states, year):
    """An older year's note: what the older records have, and where their bills link (2026-11-29); "" when no state's
    data for the year is from them."""
    light_st = sorted(st for st, d in states.items() if any(f.get("light") and covers(f, year) for f in d["files"]))
    if not light_st:
        return ""
    n_data = sum(1 for d in states.values() if any(covers(f, year) for f in d["files"]))
    # (2026-12-06, the wording review: shorter, the subject first.)
    who = "most states here have" if len(light_st) * 2 > n_data else f"{len(light_st)} of the {n_data} states here {'has' if len(light_st) == 1 else 'have'}"
    return f"For {year}, {who} only each bill&rsquo;s title and a short summary, {missing(iid)}. Their bill numbers link to the legislature&rsquo;s site."


def year_data(iid, issue, states, years, default, thin, table_states):
    """What the All years view needs to show one year on the same page (2026-12-05, the owner: one page per issue instead
    of a page per year, for Cloudflare Pages' 20,000 files), read by lists_pages/issueyear.js: for each year, the states
    whose legislature met ("open"), those with no data here ("nd"), those with only titles from the older records ("t"),
    the table's session and bill total for each state in it ("s"), the older records' note ("ln"), "up" for next year's
    prefiled bills; and the words the view swaps in. Each bill's own years are on its row (data-a)."""
    out = {}
    for y in years:
        up = y > default
        d = {"open": sorted(st for st, s in states.items() if any(met(f, y) for f in s["files"]))}
        if up:
            d["up"] = 1
        else:
            d["nd"] = sorted(no_data(states, y))
        t = sorted(st for st, s in states.items() if any(f.get("light") and f.get("titles") and covers(f, y) for f in s["files"]))
        if t:
            d["t"] = t
        tab = {}
        for st in table_states:
            labels, total = [], 0
            for f in states[st]["files"]:
                if covers(f, y):
                    labels.append(f["label"])
                    total += f.get("total") or 0
            if labels:
                tab[st] = [", ".join(labels), total]
        d["s"] = tab
        ln = "" if up else light_note(iid, states, y)
        if ln:
            d["ln"] = ln
        out[str(y)] = d
    return {"name": issue["name"], "thin": thin, "y": out, "keys": KEYS, "unbuilt": any(code.lower() not in states for code in GRID),
            "upn": UPCOMING_NOTE, "lflag": itip(light_tip(iid), "ast", "*"), "tnote": TNOTE_YEAR}


STAR_TIP = "The legislature publishes only bill titles, so some of its bills on this issue may be missed."
LIGHT_TIP = "Only bill titles are on this site for this year, {} of its bills on this issue may be missing."


def light_tip(iid):
    """The asterisk's text on a state whose year here is its older records' titles alone."""
    w = miss_words(iid, "titles")
    return LIGHT_TIP.format("so some" if w == "some" else f"so {w}")


def itip(text, cls="", mark="i"):
    """An ⓘ (or another mark, the asterisk) that shows its text on hover or focus."""
    return (f'<span class="itip{" " + cls if cls else ""}" tabindex="0" role="note" aria-label="{e(text)}"><span aria-hidden="true">{mark}</span>'
            f'<span class="itip-t" aria-hidden="true">{e(text)}</span></span>')


def iterm(words, text, cls="", focus=True):
    """Words (html) that explain themselves: a dotted underline, the text below on hover or focus (2026-11-28, the owner: no
    ⓘ). focus=False inside a button (the button carries the text as its description)."""
    tab = ' tabindex="0"' if focus else ""
    return (f'<span class="iterm{" " + cls if cls else ""}"{tab} aria-description="{e(text)}">{words}'
            f'<span class="itip-t" aria-hidden="true">{e(text)}</span></span>')


def related_line(iid):
    """The issue's related issues (issues.RELATED), a quiet line of plain links under its description, or ""."""
    links = [f'<a href="../{r}/">{e(issues.BY_ID[r]["name"])}</a>' for r in issues.RELATED.get(iid, [])]
    return f'<span class="rel">Related: {" &middot; ".join(links)}</span>' if links else ""


def issue_page(issue, states, year, years, default, upcoming, congress=None, thin=(), spans=None, feed="", one=None, all_names=None,
               lazy=False, one_with=None, cities=None, site=None):
    """One issue's page for a year, or for "all": every year the pages cover (2015 on), each bill once, the issue's main
    page (index.html). thin: the years most states have only from the older records (titles and short summaries);
    spans: {state: "2017–2022, 2024–2027"} for the states with fewer years than that.
    one: a state's own page, /issues/<id>/<st>/ (2026-12-13, the owner: "New York bills on sexual assault" has a page
    of its own for search engines; its states and congress hold that state's alone, all_names every place's name); the
    map, the chart and the table are left out of sight. lazy: the issue's main page, whose list of every bill by state is
    a file of its own, list.html, read once the page is open (the biggest pages were 21 MB, past the 15 MB a search
    engine reads): returned as the third item, else ""."""
    iid = issue["id"]
    names = {st: d["name"] for st, d in states.items()}
    spans = spans or {}
    # year "all": every year the pages cover, each bill once ("All years", index.html).
    span = (years[0], years[-1]) if year == "all" else (year, year)
    ytext = f"{span[0]}–{span[1]}" if year == "all" else str(year)
    # (How the counts' sentences say the years: "Since 2015" for All years, whose last year may be next year's prefiled
    # bills; "In 2025" for one.)
    yin = f"Since {span[0]}" if year == "all" else f"In {year}"
    by, open_, info = year_view(iid, states, *span)
    nodata = set() if upcoming or year == "all" else no_data(states, year)
    rows, blocks, intro_n, laws_n, moving = [], [], 0, 0, 0
    # (Each state's list with its name, so Congress's goes in its place among them: 2026-12-04, the owner.)
    blocks_by = []
    for st in sorted(by, key=lambda s: names[s]):
        n, laws, mine = by[st]
        n_moving = sum(1 for f, b, new, _ in mine if new and 1 <= b[4] <= 4)
        intro_n, laws_n, moving = intro_n + n, laws_n + laws, moving + n_moving
        # (A state whose older year here is its light history's titles alone, without summaries: the same mark.)
        titles_only = year != "all" and any(f.get("light") and f.get("titles") and covers(f, year) for f in states[st]["files"])
        flag = itip(light_tip(iid) if titles_only else STAR_TIP, "ast", "*") if st in TITLES_ONLY or titles_only else ""
        label, total = info.get(st, ("", 0))
        if year == "all":
            label = spans.get(st) or f"{years[0]}–{years[-1]}"
        rows.append((n, f'<tr data-st="{st}"><th scope="row"><a href="{st}/">{e(names[st])}</a><span class="fl">{"&nbsp;" + flag if flag else ""}</span></th><td class="n">{n}</td>'
                        f'<td class="n">{laws}</td><td class="n">{n_moving}</td><td class="n">{f"{total:,}" if total else ""}</td>'
                        f'<td class="sess">{e(label)}</td></tr>'))
        own = e(names[st]) if one else f'<a href="{st}/">{e(names[st])}</a>'
        blocks_by.append((names[st], f'<section class="st" data-name="{e(names[st].lower())}"><h3 id="{st}">{own} '
                      f'<span class="note">(<span class="cnt">{n}</span><span class="fl">{flag}</span>)</span></h3><ul class="bills">{bill_items(iid, st, mine)}</ul></section>'))
    # Congress: its own line under the map and its own list after the states', never in the states' counts.
    us_n = us_l = us_f = 0
    fed_line = fed_block = ""
    if congress:
        us_by, _, _ = year_view(iid, congress, *span)
        if "us" in us_by:
            us_n, us_l, mine = us_by["us"]
            us_f = far_of(us_by).get("us", 0)
            fed_block = (f'<section class="st fed" data-name="congress"><h3 id="us">{"Congress" if one else '<a href="us/">Congress</a>'}{"" if one else " <small>(not in the states&rsquo; counts)</small>"} '
                         f'<span class="note">(<span class="cnt">{us_n}</span>)</span></h3><ul class="bills">{bill_items(iid, "us", mine)}</ul></section>')
        fed_line = (f'<p class="note" id="fedLine">Congress, not counted above: <b id="usN">{us_n}</b> bill{"" if us_n == 1 else "s"}{" prefiled" if upcoming else ""} {yin.lower()}'
                    + ("" if upcoming else f', <b id="usL">{us_l}</b> became law')
                    + (f'. <a href="#us">See Congress&rsquo;s bills</a>.' if fed_block else ".") + "</p>")
    if fed_block:
        blocks_by.append(("Congress", fed_block))
        fed_block = ""
    blocks = [x for _, x in sorted(blocks_by, key=lambda x: x[0])]
    in_states = len([1 for st in by if by[st][0]])
    rows.sort(key=lambda r: -r[0])
    quiet = [st for st in names if st not in open_ and st not in by]
    none = sorted(names[st] for st in open_ if st not in by)
    gaps = sorted(names[st] for st in quiet if st in nodata)
    nosession = sorted(names[st] for st in quiet if st not in nodata)
    unbuilt = any(code.lower() not in names for code in GRID)
    # The year: one menu (2026-11-29, the owner: every year from 2015 as one range, no split between older and newer
    # years), "All years" first, then each year, newest first; the choice shows that year on this page (#all-2025).
    sel = lambda y: " selected" if y == year else ""
    year_menu = (f'<select id="yearSel" aria-label="Year" autocomplete="off"><option value="all"{sel("all")}>All years</option>'
                 + "".join(f'<option value="{y}"{sel(y)}>{y}{" (prefiled)" if y > default else ""}</option>' for y in reversed(years))
                 + "</select>")
    up = "../../../" if one else "../../"
    # All years: "Since 2015" explains the older years in its tip, briefly (2026-12-04, the owner: "a lot of words"):
    # what the records before the full years keep, about how many bills they miss, and the states with fewer years.
    ylab = yin
    if year == "all" and (spans or thin):
        w = miss_words(iid)
        tip = ((f"Before {thin[-1] + 1} we have only titles and short summaries, so {w} bills on this issue are missed. " if thin else "")
               + " ".join(f"{names.get(st, st.upper())}&rsquo;s data covers {sp}." for st, sp in sorted(spans.items(), key=lambda x: names.get(x[0], x[0]))))
        ylab = iterm(yin, html.unescape(tip.strip()))
    lede_counts = (f'<span id="ylab">{ylab}</span>: <b id="nBills">{intro_n:,}</b> <span id="wBills">bill{"" if intro_n == 1 else "s"}</span><span id="wPre">{" prefiled" if upcoming else ""}</span> in <b id="nStates">{in_states}</b> <span id="wStates">state{"" if in_states == 1 else "s"}</span><span id="wUs"></span>'
                   + f'<span id="wLaws"{" hidden" if upcoming else ""}>; <b id="nLaws">{laws_n:,}</b> became law</span>' + ".")
    keys = [KEYS["base"]]
    # The chart view's keys (the party colors and the law badge), in the same place as the map's.
    # ("Sponsored by:", and "Other" explained: 2026-12-21, the owner's chart. No law badge or stripes: the chart's Laws
    # column says it, and the panel's note the older years.)
    ckeys = ['<span class="key">Sponsored by:</span>', '<span class="key"><i class="pD"></i>Democrats</span>', '<span class="key"><i class="pB"></i>Both parties</span>',
             '<span class="key"><i class="pR"></i>Republicans</span>',
             f'<span class="key"><i class="pN"></i>{iterm("Other", "Committees, the governor’s bills, and sponsors whose party isn’t recorded.")}</span>']
    if not upcoming:
        keys.append(KEYS["law"])
    if upcoming and quiet:
        keys.append(KEYS["up"])
    if not upcoming and nosession:
        keys.append(KEYS["wait"])
    if gaps:
        keys.append(KEYS["nd"])
    if unbuilt:
        keys.append(KEYS["off"])
    notes = []
    if upcoming:
        notes.append(UPCOMING_NOTE)
    # (No lists of the states with none, no session or no bills yet: the map shows them; the owner, 2026-12-04:
    # "unnecessary".)
    if gaps:
        notes.append(f"No {ytext} bills here{'' if year in thin else ' yet'} for {e(', '.join(gaps))}.")
    # Older years: what the light history has, and where its bills link (2026-11-29).
    ln = "" if year == "all" else light_note(iid, states, year)
    if ln:
        notes.append(ln)
    # (All years: what showing one year needs, lists_pages/issueyear.js.)
    ydata = ""
    if year == "all":
        ydata = ('<script type="application/json" id="iyears">'
                 + json.dumps(year_data(iid, issue, states, years, default, list(thin), sorted(by)), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
                 + "</script>")
    note_html = '<div id="ynotes">' + "".join(f'<p class="note">{x}</p>' for x in notes) + "</div>"
    # Link previews and the canonical link (site_meta.py): the default year's page is the issue's folder.
    facts = facts_line(iid, by, names, ytext, upcoming, us_n, us_l, yin)
    page_desc = f"{DESC.get(iid, '')} {facts}".strip()
    # (The default year's page is the issue's address: its title names no year.)
    page_title = f"{issue['name']}: bills in every state{'' if year == 'all' else ', ' + ytext}"
    if one:
        place = "Congress" if one == "us" else names[one]
        page_title = f"{place} bills on {lower_name(issue['name'])}"
        facts = one_facts(iid, one, place, by, congress, yin)
        page_desc = f"{DESC.get(iid, '')} {facts}".strip()
        meta = (site_meta.tags(f"{page_title} · State Bill Tracker", page_desc, site_meta.root() + f"issues/{iid}/{one}/",
                               image=site_meta.root() + f"cards/{one}.png", alt=f"{place} · State Bill Tracker")
                + crumbs_ld(one, place, ("Issues", f"{one}/issues/"), (issue["name"], f"issues/{iid}/{one}/")) + site_meta.analytics())
    else:
        meta = site_meta.tags(f"{page_title} · State Bill Tracker", page_desc,
                              site_meta.root() + f"issues/{iid}/" + ("" if year == "all" else f"{year}.html")) + site_meta.analytics()
    # (The issue's feed, for browsers and feed readers that look for one in the page: feeds().)
    meta += (f'<link rel="alternate" type="application/rss+xml" title="{e(issue["name"])}: new bills in state legislatures" '
             f'href="{e(site_meta.root())}issues/{iid}/{one + ".xml" if one else "feed.xml"}">\n')
    # (A state's page: Issues / Virginia, the state's issues, /va/issues/: 2026-12-30, the owner. The issue in every state
    # is the foot's "All states".)
    crumbs = (f'<p class="crumbs"><a href="{up}">State Bill Tracker</a> / <a href="../../">Issues</a> / <a href="{up}{one}/issues/">{e(place)}</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>' if one
              else f'<p class="crumbs"><a href="{up}">State Bill Tracker</a> / <a href="../">Issues</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>')
    # (A state's page for one issue is one of the state's own pages: its header, Issues the tab shown, 2026-12-31, the
    # owner. Where the state's page isn't built, site=None, the way back.)
    if one and site:
        crumbs = place_mast(site, one, "issues", place)
    others = ""
    if one:
        # The other places with bills on the issue, each its own page.
        rest = sorted((st for st in (all_names or {}) if st != one and st in (one_with or ())), key=lambda s: (s == "us", all_names[s]))
        others = (f'<p class="note others" style="margin:28px 0 8px;line-height:1.7"><a href="../">&larr; {e(issue["name"])} in every state</a>'
                  + f' &middot; <a href="{up}{one}/issues/">{e(place)}&rsquo;s other issues</a>' + (" &middot; Other places: " + " &middot; ".join(
            f'<a href="../{st}/">{e(all_names[st])}</a>' for st in rest) if rest else "") + "</p>")
    # (The list of every bill by state comes in list.html, then the scripts run: lazy.)
    late = '<script type="text/plain" class="ilate">' if lazy else "<script>"
    loader = ("""<script>
// The list of every bill by state (list.html, read once: the page itself stays small), then the page's scripts, in order.
fetch("list.html").then((r) => (r.ok ? r.text() : Promise.reject(r.status))).then((h) => {
  document.getElementById("iblocks").outerHTML = h;
}, () => {
  document.getElementById("iblocks").innerHTML = '<p class="note">The bills couldn&rsquo;t be loaded. <a href="">Try again</a>.</p>';
}).finally(() => {
  for (const s of document.querySelectorAll("script.ilate")) { const n = document.createElement("script"); n.textContent = s.textContent; s.replaceWith(n); }
});
</script>""" if lazy else "")
    body = HEAD.format(title=e(f"{page_title} · State Bill Tracker"), desc=e(page_desc), meta=meta, css=css() + FOLLOW_CSS) + f"""
{crumbs}
<div class="titlerow"><h1>{e(issue['name']) + (" in " + e(place) if one else "")}</h1><div id="ifollow" data-issue="{iid}" data-name="{e(issue['name'])}"{f' data-st="{one}"' if one else ""}></div></div>
<div class="ihead"><p class="lede">{e(LEDE.get(iid) or DESC.get(iid, ""))} <span class="facts">{e(facts)}</span>{related_line(iid) if not one else ""}{rules_link(iid, one)}</p><div class="ihr" id="ihr"></div></div>
<div id="idata" hidden data-light="{LIGHT_MODE.get(iid, "")}" data-year="{year}" data-base="{"../" if one else ""}" data-names="{e(json.dumps(all_names or {**names, **({"us": "Congress"} if congress else {})}, separators=(",", ":")))}" data-spans="{e(json.dumps(current_spans(states, congress), separators=(",", ":"), ensure_ascii=False))}"></div>
{ydata}
{issue_bar(issue, year_menu, year, by, names, us_n > 0, one)}
<div id="v-session" class="iview" hidden></div>
<div id="v-laws" class="iview" hidden></div>
<div id="v-all" class="iview">
<div class="views"{' hidden' if one else ''}>
<div class="when" id="vsw" role="group" aria-label="Show as"><button type="button" data-v="map" aria-pressed="true">Map</button><button type="button" data-v="chart" aria-pressed="false">Chart</button></div></div>
<div class="mapwrap"{' hidden' if one else ''}>
<div class="mapcol">
{tile_map(iid, by, names, open_, ytext, upcoming, nodata, spans if year == "all" else None, (us_n, us_l, us_f))}
<p class="legend" id="legend"><span class="kset mk">{"".join(keys)}</span><span class="kset ck">{"".join(ckeys)}</span></p>
</div>
<aside class="panel" id="panel">
<div id="pdefault">
<p id="lede">{lede_counts}</p>
<div id="pall"></div>
{note_html}

</div>
<div id="pstate" aria-live="polite" hidden></div>
</aside>
</div>
<h2 id="bills">{"Every bill" if one else "Every bill, by state"}</h2>
<p class="note" id="count" aria-live="polite"></p>
{'<div id="iblocks"><p class="note">Loading the bills…</p></div>' if lazy else "".join(blocks)}
<details class="table"{' hidden' if one else ''}><summary>Show as a table</summary>
<div class="tablewrap"><table>
<thead><tr><th scope="col">State</th><th scope="col" class="n" id="thB">{"Prefiled" if upcoming else "Bills"}</th><th scope="col" class="n">Became law</th><th scope="col" class="n">Passed a committee</th><th scope="col" class="n">All bills</th><th scope="col" id="thY">{"Years" if year == "all" else "Session"}</th></tr></thead>
<tbody>{"".join(r for _, r in rows)}</tbody></table></div>
<p class="note"><span id="tnote">{TNOTE_ALL if year == "all" else TNOTE_YEAR}</span> &ldquo;Passed a committee&rdquo;: out of committee, not yet law or vetoed. &ldquo;All bills&rdquo;: every bill in the state's <span id="tsess">{"sessions" if year == "all" else "session"}</span>, for scale.</p>
</details>
{feed}
</div>
{city_blocks(iid, cities, span) if cities and not one else ""}
{others}
<footer>Bills are found by the words in their titles and summaries, so a few are missed and a few are only partly about the issue. {"States&rsquo; bills for one city or county are under &ldquo;One place&rdquo;." if iid in issues.PLACES else "States&rsquo; bills for one city or county are left out."} Open a bill for its status, votes and who to contact. &middot; <a href="/about/">About</a> &middot; <a href="{site_meta.SUPPORT}">Support this site</a></footer>
</main>
{late}
// Both menus filter the bills, and the map, the counts line and the table follow them (counted from the list's own
// items: data-n, alive that year; data-l, became law that year; data-p, the sponsors' party). "Find a state" only
// hides states' lists. Congress's list (section.fed) is filtered too, and counted on its own line.
// (All years shows every year or one: YSEL, "all" or the year; lists_pages/issueyear.js sets these.)
let UPCOMING = {"true" if upcoming else "false"}, YIN = "{yin.lower()}", YSEL = "all";
// An old link to one state on this page (/issues/<id>/#va, the state pages' link until 2026-12-30, which this page never
// read: the owner found "#va" in the address and another state shown): that state's own page, where it has one (its
// map tile links there; a state with no bills on the issue links to "#bills").
if (!document.getElementById("ifollow")?.dataset.st) {{
  const m = /^#([a-z]{{2}})$/.exec(location.hash), a = m && document.querySelector(`.tiles a[data-st="${{m[1]}}"]`);
  if (a && /^[a-z]{{2}}[/]$/.test(a.getAttribute("href") || "")) location.replace(a.href);
}}
// The topic chosen (a chip: "f:<topic>", or ""; lists_pages/issueviews.js sets it).
let TOPIC = "";
const step = (n) => (n >= 15 ? 3 : n >= 5 ? 2 : n ? 1 : 0);
// Sponsors' party: each state's bills that year (as the Show menu filters them) split D, B, R and none, drawn as a thin
// bar on its tile (hidden when one party is chosen) and a bigger one in the panel, whose parts set the party menu.
const PARTS = [["D", "Democrats"], ["B", "Both parties"], ["R", "Republicans"], ["-", "Other"]];
// The panel's key, short enough for one line: "43 Dem · 1 both · 41 Rep".
const PSHORT = {{ D: "Dem", B: "both", R: "Rep", "-": "other" }};
const PCLASS = {{ D: "pD", B: "pB", R: "pR", "-": "pN" }};
// "Sponsors" in the panel's key is an explained word (iterm()): what sponsor's party means.
const PNOTE = {json.dumps(iterm("Sponsors", html.unescape(PARTY_NOTE)))};
const PWORDS = {{ D: "Democratic sponsors", B: "sponsors from both parties", R: "Republican sponsors", "-": "other sponsors (committees, the governor, or a party not recorded)" }};
let SPLIT = {{}}, PP_FOCUS = null;
// Of those, the bills from the older records (data-x: titles and short summaries only), by party (no longer drawn: the
// chart's stripes went 2026-12-21).
let XSPLIT = {{}};
const splitWords = (sp) => PARTS.map(([, w], i) => (sp[i] ? `${{sp[i]}} ${{w.replace(/^(?:Both|Other)/, (x) => x.toLowerCase())}}` : "")).filter(Boolean).join(", ");
const pbar = (sp) => (false && sp && sp.some(Boolean) ? `<span class="pbar" aria-hidden="true">${{PARTS.map(([c], i) => (sp[i] ? `<i class="${{PCLASS[c]}}" style="flex-grow:${{sp[i]}}"></i>` : "")).join("")}}</span>` : "");
function pbig(sp) {{
  if (!sp || !sp.some(Boolean)) return "";
  const pv = document.getElementById("party").value, f = pv ? " f" : "", on = (c) => String(pv === c);
  return `<div class="pbig${{f}}">${{PARTS.map(([c], i) => (sp[i] ? `<button type="button" class="${{PCLASS[c]}}" style="flex-grow:${{sp[i]}}" data-pp="${{c}}" aria-pressed="${{on(c)}}" tabindex="-1" aria-hidden="true" title="${{esc(`${{sp[i]}} with ${{PWORDS[c]}}`)}}"></button>` : "")).join("")}}</div>`
    + `<p class="pkey${{f}}"><span>${{PNOTE}}:</span>${{PARTS.map(([c, w], i) => (sp[i] ? `<button type="button" data-pp="${{c}}"${{c === "-" ? ` title="Committees, the governor&rsquo;s bills, and sponsors whose party isn&rsquo;t recorded"` : ""}} aria-pressed="${{on(c)}}" aria-label="${{esc(`${{sp[i]}} with ${{PWORDS[c]}}: ${{pv === c ? "show all bills" : "show only these"}}`)}}"><i class="${{PCLASS[c]}}"></i>${{sp[i]}} ${{PSHORT[c]}}</button>` : "")).join("")}}</p>`;
}}
function ppClick(e) {{
  const b = e.target.closest("[data-pp]");
  if (!b) return false;
  const sel = document.getElementById("party");
  sel.value = sel.value === b.dataset.pp ? "" : b.dataset.pp;
  countOnce(`issue/party filter/${{sel.value || "all"}}`);
  PP_FOCUS = b.closest(".pkey") ? b.dataset.pp : null;
  const box = b.closest("#pall") ? document.getElementById("pall") : pst;
  apply();
  if (PP_FOCUS) box.querySelector(`.pkey button[data-pp="${{PP_FOCUS}}"]`)?.focus();
  PP_FOCUS = null;
  return true;
}}
// The words in the bar's find box (#iq): every word in the bill's number, title or why it's here ("S6394" or "S 6394").
function textOk(li) {{
  const box = document.getElementById("iq"), q = box ? box.value.trim().toLowerCase() : "";
  if (!q) return true;
  if (!li._txt) li._txt = li.textContent.toLowerCase() + " " + li.textContent.toLowerCase().replace(/\\s+/g, "");
  return q.split(/\\s+/).every((w) => li._txt.includes(w));
}}
function apply() {{
  const q = document.getElementById("stsel").value, v = TOPIC, o = document.getElementById("outcome").value;
  const pv = document.getElementById("party").value;
  let shown = 0, bills = 0, laws = 0, states = 0, usBy = null;
  const by = {{}};
  for (const sec of document.querySelectorAll("section.st")) {{
    let any = 0, n = 0, l = 0, mv = 0, nx = 0, fr = 0;
    const sp = [0, 0, 0, 0], xs = [0, 0, 0, 0];
    for (const li of sec.querySelectorAll("li[data-stage]")) {{
      const s = +li.dataset.stage, f = li.dataset.f.split(" ");
      // (data-out: not in the year chosen, issueyear.js.)
      const shows = !li.dataset.out && textOk(li) && (!v || f.includes(v.slice(2))) && (!o || (o === "law" && s === 5) || (o === "moving" && s >= 1 && s <= 4));
      if (shows && li.dataset.n === "1") {{
        const i = Math.max(0, PARTS.findIndex(([c]) => c === li.dataset.p));
        sp[i]++;
        if (li.dataset.x) xs[i]++;
      }}
      const ok = shows && (!pv || li.dataset.p === pv);
      li.classList.toggle("hidden", !ok);
      if (!ok) continue;
      any++;
      if (li.dataset.n === "1") {{ n++; if (s >= 1 && s <= 4) mv++; if (li.dataset.x) nx++; if (s >= 1 && s <= 6 && li.dataset.l !== "1") fr++; }}
      if (li.dataset.l === "1") l++;
    }}
    sec.querySelector(".cnt").textContent = any;
    const vis = any && (!q || sec.querySelector("h3").id === q);
    sec.classList.toggle("hidden", !vis);
    if (vis) shown += any;
    if (sec.classList.contains("fed")) {{
      SPLIT.us = sp; XSPLIT.us = xs;
      const un = document.getElementById("usN"), ul = document.getElementById("usL");
      if (un) un.textContent = n;
      if (ul) ul.textContent = l;
      usBy = [n, l, 0, nx, fr];
      const wu = document.getElementById("wUs");
      if (wu) wu.textContent = n ? `, and ${{n.toLocaleString()}} in Congress` : "";
      continue;
    }}
    by[sec.querySelector("h3").id] = [n, l, mv, nx, fr];
    SPLIT[sec.querySelector("h3").id] = sp;
    XSPLIT[sec.querySelector("h3").id] = xs;
    bills += n; laws += l; states += n ? 1 : 0;
  }}
  document.getElementById("count").textContent = (v || o || q || pv) ? `Showing ${{shown.toLocaleString()}} bill${{shown === 1 ? "" : "s"}}.` : "";
  document.getElementById("nBills").textContent = bills.toLocaleString();
  document.getElementById("nStates").textContent = states;
  document.getElementById("wBills").textContent = bills === 1 ? "bill" : "bills";
  document.getElementById("wStates").textContent = states === 1 ? "state" : "states";
  const nl = document.getElementById("nLaws");
  if (nl) nl.textContent = laws.toLocaleString();
  const all = [0, 0, 0, 0];
  for (const [st, sp] of Object.entries(SPLIT)) if (st !== "us") sp.forEach((k, i) => {{ all[i] += k; }});
  document.getElementById("pall").innerHTML = pbig(all);
  for (const a of document.querySelectorAll(".tiles a[data-st]")) {{
    const [n, l, , , fr] = (a.dataset.st === "us" ? usBy : by[a.dataset.st]) || [0, 0, 0, 0, 0], code = a.dataset.st.toUpperCase();
    // (Shaded by how far the bills got, a law outlining the tile: tile_map()'s reach_class().)
    a.className = (a.dataset.st === "us" ? "fed " : "") + (l ? "h2 lawo" : fr ? "h2" : n ? "h1" : "h0") + (a.dataset.st === "dc" ? " cdot" : "")
      + (a.dataset.st === pinned ? " sel" : "") + (a.dataset.st === q ? " on" : "");
    for (const old of a.querySelectorAll(".lawn, .pbar")) old.remove();
    const sp = !pv && n ? SPLIT[a.dataset.st] : null;
    if (sp) a.insertAdjacentHTML("beforeend", pbar(sp));
    const label = (n ? `${{a.dataset.name}}: ${{n}} bill${{n === 1 ? "" : "s"}}${{UPCOMING ? " prefiled" : ""}} ${{YIN}}` : `${{a.dataset.name}}: none ${{YIN}}`)
      + (fr ? `, ${{fr}} passed a committee` : "") + (l ? `, ${{l}} became law` : "") + (a.dataset.span && YSEL === "all" ? ` (data for ${{a.dataset.span}})` : "") + (sp ? `; sponsors: ${{splitWords(sp)}}` : "");
    a.title = label;
    a.setAttribute("aria-label", `${{code}}, ${{label}}`);
  }}
  drawChart(by, usBy, pv);
  for (const tr of document.querySelectorAll("tr[data-st]")) {{
    const [n, l, mv] = by[tr.dataset.st] || [0, 0, 0], td = tr.querySelectorAll("td.n");
    td[0].textContent = n; td[1].textContent = l; td[2].textContent = mv;
    tr.classList.toggle("hidden", !n && !l);
  }}
  // (The cities: every one, or the chosen state's; none, and the heading goes too.)
  let cn = 0;
  for (const c of document.querySelectorAll("section.city")) {{ const on = !q || c.dataset.in === q; c.classList.toggle("hidden", !on); cn += on; }}
  document.getElementById("citybox")?.classList.toggle("hidden", !cn);
  if (showing) showState(showing);
  if (typeof IV !== "undefined") IV?.draw();
}}
// The panel: pointing at a state (or focusing it) lists its bills on the issue, as the menus filter them; clicking pins
// it (a tap does, on a phone). Stars write the state's watchlist in this browser, as on the state's page and the front
// page ("abt:<st>:watch"; New York's "abt:watch").
const pdef = document.getElementById("pdefault"), pst = document.getElementById("pstate"), tiles = document.querySelector(".tiles");
const canHover = matchMedia("(hover: hover)").matches;
let pinned = null, showing = null;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }}[c]));
const WKEY = (st) => `abt:${{st}}:watch`;
function readWatch(st) {{
  try {{ const o = JSON.parse(localStorage.getItem(WKEY(st)) || "{{}}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {{}}; }} catch (e) {{ return {{}}; }}
}}
function writeWatch(st, o) {{ try {{ localStorage.setItem(WKEY(st), JSON.stringify(o)); }} catch (e) {{}} }}
const baseNum = (n) => n.replace(/(\\d)[A-Z]$/, "$1");
function starBtn(st, k, label) {{
  const [session, num] = k.split("|"), on = `${{session}}:${{baseNum(num)}}` in readWatch(st);
  return `<button type="button" class="star" data-st="${{st}}" data-k="${{esc(k)}}" aria-pressed="${{on}}" aria-label="${{esc(`${{on ? "On your watchlist" : "Add to your watchlist"}}: ${{label}}`)}}" title="${{on ? "On your watchlist" : "Add to your watchlist"}}">${{on ? "★" : "☆"}}</button>`;
}}
// Beside the star: the bill on the visitor's own lists (lists_pages/named.js).
function listBtn(st, k, label) {{
  const [session, num] = k.split("|");
  return window.NamedLists?.ready() ? NamedLists.button(NamedLists.code(st, session, num), label) : "";
}}
const FILTER_WORDS = () => {{
  const o = document.getElementById("outcome"), p = document.getElementById("party");
  const t = TOPIC ? document.querySelector(`#chips button[data-t="${{TOPIC}}"]`)?.dataset.name || "" : "";
  return [t.toLowerCase(), o.value ? o.options[o.selectedIndex].text.toLowerCase() : "", p.value ? `sponsors: ${{p.options[p.selectedIndex].text}}` : ""].filter(Boolean).join(", ");
}};
function showState(st) {{
  showing = st;
  pst.hidden = !st; pdef.hidden = !!st;
  if (!st) return;
  const tile = tiles.querySelector(`a[data-st="${{st}}"]`), name = tile ? tile.dataset.name : st === "us" ? "Congress" : st.toUpperCase();
  const h = document.getElementById(st), sec = h && h.closest("section.st");
  const items = sec ? [...sec.querySelectorAll("li[data-stage]:not(.hidden)")] : [];
  const n = items.filter((li) => li.dataset.n === "1").length, l = items.filter((li) => li.dataset.l === "1").length;
  const fw = FILTER_WORDS(), only = fw ? ` (${{fw}})` : "";
  const links = st === pinned ? ` ${{items.length ? `<a href="#${{st}}" data-jump>Jump to its bills below</a> · ` : ""}}<a href="#" data-close>Close</a>` : "";
  pst.innerHTML = `<h3>${{esc(name)}}</h3><p>${{n ? `${{n}} bill${{n === 1 ? "" : "s"}}${{UPCOMING ? " prefiled" : ""}} ${{YIN}}` : `No bills ${{YIN}}`}}${{only}}${{l ? `, ${{l}} became law` : ""}}.${{links}}</p>`
    + pbig(SPLIT[st])
    + (items.length ? `<ul>${{items.map((li) => {{
      const a = li.querySelector(".num"), why = li.querySelector(".why"), t = li.querySelector(".t").textContent, part = li.querySelector(".part");
      // (A bill here opens in the list below, in place: lists_pages/issueopen.js.)
      const to = ` href="#emb-${{esc(a.dataset.open)}}" data-go="${{esc(a.dataset.open)}}"`;
      return `<li><a${{to}} title="${{esc(t)}}"><b>${{esc(a.textContent)}}</b>${{li.querySelector(".tags").outerHTML}}`
        + `<span class="tt">${{esc(why ? t.replace(/[.\\s]+$/, "") : t)}}${{part ? `<span class="part"><i>${{esc(part.textContent)}}</i>${{why ? `: ${{esc(why.textContent)}}` : ""}}</span>`
          : why ? `<span class="why">: ${{esc(why.textContent)}}</span>` : ""}}</span></a>`
        + `${{li.dataset.k ? listBtn(st, li.dataset.k, a.textContent) + starBtn(st, li.dataset.k, a.textContent) : ""}}</li>`;
    }}).join("")}}</ul>` : "");
}}
function pin(st) {{
  pinned = st;
  for (const t of tiles.querySelectorAll("a[data-st]")) {{ t.classList.toggle("sel", t.dataset.st === pinned); t.setAttribute("aria-pressed", String(t.dataset.st === pinned)); }}
  for (const t of chartEl.querySelectorAll("button.crow")) {{ t.classList.toggle("sel", t.dataset.st === pinned); t.setAttribute("aria-pressed", String(t.dataset.st === pinned)); }}
  showState(pinned);
}}
// "Map | Chart": the chart (one bar per state with bills, most first, split by sponsors' party; Congress below, on the
// states' scale) is drawn by apply() with the map. The choice is kept in the address (?view=chart) and in this browser,
// shared with the front page.
const chartEl = document.getElementById("chart"), vsw = document.getElementById("vsw");
let CHART = false;
try {{ CHART = localStorage.getItem("abt:issueview") === "chart"; }} catch (e) {{}}
{{ const v = new URLSearchParams(location.search).get("view"); if (v === "chart" || v === "map") CHART = v === "chart"; }}
// The chart's order, "Most bills" or "Most laws" (2026-12-21, the owner), kept while the page is open.
let CSORT = "bills";
const isCity = (st) => st === "dc" || st.length === 3;
function chartRow(st, name, n, l, sp, pv) {{
  const fw = FILTER_WORDS(), words = `${{name}}: ${{n ? `${{n}} bill${{n === 1 ? "" : "s"}}${{UPCOMING ? " prefiled" : ""}} ${{YIN}}` : `none ${{YIN}}`}}${{fw ? ` (${{fw}})` : ""}}`
    + (l ? `, ${{l}} became law` : "") + (sp && !pv && n ? `; sponsors: ${{splitWords(sp)}}` : "");
  // (Every bar the whole width: each party's share of the place's bills; with one party chosen, its color.)
  const parts = pv ? `<i class="${{PCLASS[pv]}}" style="flex-grow:1"></i>` : !sp || !sp.some(Boolean) ? `<i class="pN" style="flex-grow:1"></i>`
    : PARTS.map(([c], i) => (sp[i] ? `<i class="${{PCLASS[c]}}" style="flex-grow:${{sp[i]}}"></i>` : "")).join("");
  return `<button type="button" class="crow${{n < 10 ? " few" : ""}}${{st === pinned ? " sel" : ""}}" data-st="${{st}}" title="${{esc(words)}}" aria-label="${{esc(words)}}" aria-pressed="${{st === pinned}}" aria-controls="panel">`
    + `<span class="cn"><span class="full">${{esc(name)}}</span><span class="ab">${{st === "us" ? "U.S." : st.toUpperCase()}}</span></span>`
    + `<span class="ct">${{n ? `<span class="cbar" aria-hidden="true">${{parts}}</span>` : ""}}</span>`
    + `<span class="cv" aria-hidden="true">${{n}}</span><span class="cl" aria-hidden="true">${{l}}</span></button>`;
}}
let LAST_CHART = null;
function drawChart(by, usBy, pv) {{
  LAST_CHART = [by, usBy, pv];
  const CITY = {{ dc: "Washington, D.C.", nyc: "New York City", chi: "Chicago", sea: "Seattle", mke: "Milwaukee" }};
  const name = (st) => tiles.querySelector(`a[data-st="${{st}}"]`)?.dataset.name || CITY[st] || st.toUpperCase();
  const order = (a, b) => (CSORT === "laws" ? b[1][1] - a[1][1] || b[1][0] - a[1][0] : b[1][0] - a[1][0] || b[1][1] - a[1][1]) || name(a[0]).localeCompare(name(b[0]));
  const rows = Object.entries(by).filter(([, [n, l]]) => n || l).sort(order);
  const row = ([st, [n, l]]) => chartRow(st, name(st), n, l, SPLIT[st], pv);
  const states = rows.filter(([st]) => !isCity(st)), cities = rows.filter(([st]) => isCity(st));
  const sortBtn = (v, w) => `<button type="button" data-csort="${{v}}" aria-pressed="${{CSORT === v}}">${{w}}</button>`;
  let html = `<div class="chead"><span class="csort" role="group" aria-label="Order">${{sortBtn("bills", "Most bills")}}${{sortBtn("laws", "Most laws")}}</span>`
    + `<span class="ch">Bills</span><span class="ch">Laws</span></div>`;
  html += states.length ? `<p class="cgrp">States</p>` + states.map(row).join("") : `<p class="cnote">No state has bills that match.</p>`;
  if (usBy && (usBy[0] || usBy[1])) html += `<p class="cgrp">Congress</p>` + row(["us", usBy]);
  if (cities.length) html += `<p class="cgrp">Cities</p>` + cities.map(row).join("");
  chartEl.innerHTML = html;
}}
chartEl.addEventListener("click", (e) => {{
  const cs = e.target.closest("[data-csort]");
  if (!cs || !LAST_CHART) return;
  e.stopPropagation();
  CSORT = cs.dataset.csort;
  countUse(`issue/chart/order ${{CSORT}}`);
  drawChart(...LAST_CHART);
  chartEl.querySelector(`[data-csort="${{CSORT}}"]`)?.focus();
}});
function setChart() {{
  for (const b of vsw.querySelectorAll("button")) b.setAttribute("aria-pressed", String((b.dataset.v === "chart") === CHART));
  document.getElementById("mapbox").classList.toggle("charted", CHART);
  document.getElementById("legend").classList.toggle("charted", CHART);
  tiles.inert = CHART;
}}
// Visit counting (GoatCounter, added by the build once launched): anonymous events, never what anyone typed.
function countUse(name, tries = 0) {{
  if (window.goatcounter?.count) {{ try {{ window.goatcounter.count({{ path: name, title: name, event: true }}); }} catch (e) {{}} return; }}
  if (document.querySelector("script[data-goatcounter]") && tries < 6) setTimeout(() => countUse(name, tries + 1), 2000);
}}
const COUNTED = new Set();
function countOnce(name) {{ if (!COUNTED.has(name)) {{ COUNTED.add(name); countUse(name); }} }}
vsw.addEventListener("click", (e) => {{
  const b = e.target.closest("button[data-v]");
  if (!b || (b.dataset.v === "chart") === CHART) return;
  CHART = b.dataset.v === "chart";
  countOnce(`issue/view/${{CHART ? "chart" : "map"}}`);
  try {{ localStorage.setItem("abt:issueview", CHART ? "chart" : "map"); }} catch (e) {{}}
  try {{ history.replaceState(null, "", (CHART ? "?view=chart" : location.pathname) + location.hash); }} catch (e) {{}}
  setChart();
}});
chartEl.addEventListener("pointerover", (e) => {{
  const b = e.target.closest("button.crow");
  if (b && !pinned && canHover) showState(b.dataset.st);
}});
chartEl.addEventListener("mouseleave", () => {{ if (!pinned && canHover) showState(null); }});
chartEl.addEventListener("focusin", (e) => {{ const b = e.target.closest("button.crow"); if (b && !pinned) showState(b.dataset.st); }});
chartEl.addEventListener("focusout", (e) => {{ if (!pinned && !chartEl.contains(e.relatedTarget)) showState(null); }});
chartEl.addEventListener("click", (e) => {{
  const b = e.target.closest("button.crow");
  if (!b) return;
  pin(pinned === b.dataset.st ? null : b.dataset.st);
  if (!pinned && canHover) showState(b.dataset.st);
}});
tiles.addEventListener("pointerover", (e) => {{
  const a = e.target.closest("a[data-st]");
  if (a && !pinned && canHover) showState(a.dataset.st);
}});
tiles.addEventListener("mouseleave", () => {{ if (!pinned && canHover) showState(null); }});
tiles.addEventListener("focusin", (e) => {{ const a = e.target.closest("a[data-st]"); if (a && !pinned) showState(a.dataset.st); }});
tiles.addEventListener("focusout", (e) => {{ if (!pinned && !tiles.contains(e.relatedTarget)) showState(null); }});
// The tiles act as buttons (role="button"): Space presses them too.
tiles.addEventListener("keydown", (e) => {{ const a = e.target.closest("a[data-st]"); if (a && e.key === " ") {{ e.preventDefault(); a.click(); }} }});
tiles.addEventListener("click", (e) => {{
  const a = e.target.closest("a[data-st]");
  if (!a) return;
  e.preventDefault();
  // (The State choice in the bar: the views then show that state's bills; a state with none shows "No bills".)
  const sel = document.getElementById("stsel");
  if (![...sel.options].some((o) => o.value === a.dataset.st)) {{ pin(pinned === a.dataset.st ? null : a.dataset.st); return; }}
  sel.value = sel.value === a.dataset.st ? "" : a.dataset.st;
  countOnce("issue/state chosen on the map");
  pin(null);
  apply();
}});
document.getElementById("pall").addEventListener("click", ppClick);
pst.addEventListener("click", (e) => {{
  if (ppClick(e)) return;
  if (e.target.closest("[data-close]")) {{ e.preventDefault(); const was = pinned; pin(null); (CHART ? chartEl.querySelector(`button.crow[data-st="${{was}}"]`) : tiles.querySelector(`a[data-st="${{was}}"]`))?.focus(); return; }}
  const b = e.target.closest("button.star");
  if (b) toggleStar(b);
}});
// A star (in the panel or a row of the list): the bill on this browser's watchlist or off it; every star of the bill on
// the page shown again, the one clicked keeping the focus.
function toggleStar(b) {{
  const [session, num, last] = b.dataset.k.split("|"), w = readWatch(b.dataset.st), k = `${{session}}:${{baseNum(num)}}`;
  if (k in w) delete w[k]; else {{ w[k] = {{ seen: new Date().toISOString().slice(0, 10), stance: null }};  // (A new star is seen now, 2026-12-18, the owner: a bill just starred showed as news on Your bills, the page it was starred on knowing an older last step.)
  countUse("issue/starred"); countUse(`issue/starred${{location.pathname}}`); countUse(`starred/${{b.dataset.st}}/${{baseNum(num)}}`); }}
  writeWatch(b.dataset.st, w);
  const label = b.getAttribute("aria-label").replace(/^(On|Add to) your watchlist: /, ""), inRow = !!b.closest("ul.bills");
  for (const s of document.querySelectorAll(`button.star[data-st="${{b.dataset.st}}"][data-k="${{CSS.escape(b.dataset.k)}}"]`)) s.outerHTML = starBtn(b.dataset.st, b.dataset.k, label);
  (inRow ? document.querySelector(`ul.bills li[data-st="${{b.dataset.st}}"][data-k="${{CSS.escape(b.dataset.k)}}"] button.star`) : pst.querySelector(`button.star[data-k="${{CSS.escape(b.dataset.k)}}"]`))?.focus();
}}
// Each bill of this session in the list: its star and list button beside its number (2026-12-05, the owner: as on every
// bill row), added once the page is read (named.js comes after this script), a few hundred rows at a time.
function rowButtons() {{
  const lis = [...document.querySelectorAll("ul.bills li[data-k]")];
  const step = () => {{
    for (const li of lis.splice(0, 400)) {{
      const n = li.querySelector(".num");
      if (!n || li.querySelector(":scope > .rbtns")) continue;
      const label = [...n.childNodes].map((c) => c.textContent.trim()).filter(Boolean).join(" ");
      n.insertAdjacentHTML("afterend", `<span class="rbtns">${{starBtn(li.dataset.st, li.dataset.k, label)}}${{listBtn(li.dataset.st, li.dataset.k, label)}}</span>`);
    }}
    if (lis.length) setTimeout(step, 0);
  }};
  step();
}}
document.addEventListener("click", (e) => {{
  const b = e.target.closest("ul.bills .rbtns button.star");
  if (b) toggleStar(b);
}});
if (document.readyState === "loading") addEventListener("DOMContentLoaded", rowButtons); else rowButtons();
// The year menu shows that year in All years, on this page (#all-2025; "All years", #all), so Back goes to the year
// before (lists_pages/issueyear.js draws it).
document.getElementById("yearSel").addEventListener("change", (e) => {{ countOnce(`issue/year/${{e.target.value}}`); location.hash = e.target.value === "all" ? "all" : `all-${{e.target.value}}`; }});
document.getElementById("outcome").addEventListener("change", (e) => {{ countOnce(`issue/outcome/${{e.target.value || "all"}}`); apply(); }});
document.getElementById("party").addEventListener("change", (e) => {{ countOnce(`issue/party filter/${{e.target.value || "all"}}`); apply(); }});
document.getElementById("stsel").addEventListener("change", (e) => {{ countOnce("issue/state chosen"); apply(); }});
let IQT = 0;
document.getElementById("iq")?.addEventListener("input", () => {{ clearTimeout(IQT); IQT = setTimeout(() => {{ countOnce("issue/words searched"); apply(); }}, 200); }});
document.querySelector("details.table")?.addEventListener("toggle", (e) => {{ if (e.target.open) countOnce("issue/table opened"); }});
// The feed's address: every state's, or one state's (issues_site.py's feeds(); the site's Function makes those).
const feedUrl = document.getElementById("feedUrl");
document.getElementById("feedBox")?.addEventListener("toggle", (e) => {{ if (e.target.open) countOnce("issue/feed opened"); }});
document.getElementById("feedSt")?.addEventListener("change", (e) => {{ feedUrl.value = feedUrl.dataset.base + (e.target.value ? `${{e.target.value}}.xml` : "feed.xml"); }});
document.getElementById("feedCopy")?.addEventListener("click", (e) => {{
  const b = e.currentTarget, done = () => {{ b.textContent = "Copied"; setTimeout(() => {{ b.textContent = "Copy"; }}, 1800); }};
  countOnce(`issue/feed copied/${{document.getElementById("feedSt").value || "all"}}`);
  feedUrl.select();
  if (navigator.clipboard) navigator.clipboard.writeText(feedUrl.value).then(done, () => {{}});
}});
feedUrl?.addEventListener("focus", () => feedUrl.select());
// Links into a state's pages: from the panel beside the map, or the table.
document.addEventListener("click", (e) => {{
  const a = e.target.closest("a[href]");
  if (!a || e.defaultPrevented) return;
  const from = a.closest("#pstate") ? "panel" : a.closest("details.table") ? "table" : "";
  if (from) countUse(`issue/to a state/${{from}}`);
}});
// Firefox and Safari keep a menu's choice when the page is reloaded or reached with Back.
// apply() also draws the panel's party bar (and keeps the menus' choices after a reload or Back).
// (Each menu on its default, whatever the browser kept from an earlier visit: every state, any; the year is the
// address's, issueyear.js.)
for (const id of ["stsel", "outcome", "party", "iq"]) {{ const x = document.getElementById(id); if (x) x.value = ""; }}
document.getElementById("yearSel").value = "all";
apply();
setChart();
</script>
{late}{OPEN_JS}</script>
{late}{NAMED_JS}</script>
{late}{YEAR_JS}</script>
{late}{VIEWS_JS}</script>
{late}{FOLLOW_JS}</script>
{loader}
</body>
</html>
"""
    return body, {"bills": intro_n, "states": in_states, "laws": laws_n, "by": {st: by_entry(v, year == "all") for st, v in by.items()},
                  "far": far_of(by)}, open_, (
        "".join(blocks) if lazy else "")


# Following an issue (2026-12-01, the owner): "Follow this issue in [place]" beside the title, lists_pages/issuefollow.js
# and issuefollow.css, put inside each issue page; Your bills (/your-bills/#issues) reads recent.json (write_recent()).
# Bills opened in place (2026-12-04): embed.js's Opener (the part for single bills, as on Your bills) and
# lists_pages/issueopen.js, which wires the rows to it.
_EMBED = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "embed.js")).read()
# (With embed.js's relay of the frames' events to GoatCounter, which skips framed pages: 2026-12-05.)
_RELAY_AT = _EMBED.index("// The state pages in these frames can't count")
_RELAY = _EMBED[_RELAY_AT:_EMBED.index("\n}\n", _RELAY_AT) + 3]
OPEN_JS = (_RELAY + _EMBED[_EMBED.index("// One bill opened in place"):] + "\n"
           + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "issueopen.js")).read()).replace("</", "<\\/")
# The list button beside each star (lists_pages/named.js), saving to the lists Worker (LISTS_API, as build_site.sh).
NAMED_JS = (open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "named.js")).read()
            + "\nNamedLists.setApi(" + json.dumps(os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev")) + "); NamedLists.wire();\n").replace("</", "<\\/")
# The views (This session, Laws passed, All years), the bar's topics and the visitor's state first: lists_pages/issueviews.js.
VIEWS_JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "issueviews.js")).read().replace("</", "<\\/")
# One year in All years, on the same page (2026-12-05: no page per year): lists_pages/issueyear.js.
YEAR_JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "issueyear.js")).read().replace("</", "<\\/")
FOLLOW_JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "issuefollow.js")).read().replace("</", "<\\/")
# ---- Rules open for comment (the owner, 2026-12-22 and 2026-12-23: a page of their own per issue, not a group among the
# bills; notes/todo.md "Rules open for comment") ----
# states/us/rules.py's data/us/rules.json: the federal proposed rules whose comment period is open, each with the issues
# it's on. The issue page says "3 rules open for comment ›" (rules_link()) only while one is; the rules page,
# /issues/<id>/rules/, lists them soonest deadline first, each with "Comment ›" (Regulations.gov's form) and "I did
# this", which logs the comment in this browser (abt:rules:log, {document number: [entries]}) for Your actions.
_RULES = None
# The places whose proposed rules the pages list, each read from data/<st>/rules.json: Congress's job writes the federal
# ones (states/us/rules.py), New York's job New York's (states/registers/ny.py, from the State Register; 2026-12-31).
RULE_PLACES = {"us": "Federal", "ny": "New York"}
RULE_REGISTER = {"us": "Federal Register", "ny": "State Register"}


def _load_rules():
    """(open, closed): the rules whose comments are open today, soonest deadline first, and those closed in the last year
    (each file's "closed", with what became of each; a rule whose deadline passed since the last download joins them
    here), every place's together, each record with its place as "st". New York's notices about one company or one job
    title (states/registers/ny.py's "narrow") and any it held back ("check": "title differs") are left out."""
    global _RULES
    if _RULES is None:
        from datetime import date
        today = date.today().isoformat()
        op, shut = [], []
        for st in RULE_PLACES:
            try:
                d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", st, "rules.json"), encoding="utf-8"))
            except (OSError, ValueError):
                d = {}
            for r in d.get("rules", []) + d.get("closed", []):
                if r.get("narrow") or r.get("check") == "title differs" or not r.get("doc") or not r.get("title"):
                    continue
                r = dict(r, st=st)
                (op if (r.get("due") or "") >= today and r.get("out") not in ("withdrawn", "revised") else shut).append(r)
        op.sort(key=lambda r: (r.get("due") or "", r["title"]))
        shut.sort(key=lambda r: r.get("due") or "", reverse=True)
        _RULES = (op, shut)
    return _RULES


def rules_for(iid):
    return [r for r in _load_rules()[0] if iid in r.get("issues", [])]


def closed_for(iid):
    return [r for r in _load_rules()[1] if iid in r.get("issues", [])]


def rule_path(r):
    """A rule's own page, under its place's rules (the owner, 2026-12-31: a page to share; rules live with their place,
    as bills do, so the site holds more states): /ny/rules/PKR-48-26-00001-P/, /us/rules/2026-24239/."""
    return f'{r["st"]}/rules/{r["doc"]}/'


def place_title(st):
    """A place's rules page's heading: "New York rules open for comment", "Federal rules open for comment"."""
    return f"{RULE_PLACES[st]} rules open for comment"


_PLACE_PAGES = {}


def changed_meta(*days):
    """The day a page last changed, for the sitemap's <lastmod> (tools/sitemap.py reads it): rules are open about 60 days,
    so search engines should find a new one soon (2026-12-31)."""
    d = max((x for x in days if x), default="")
    return f'<meta name="sbt:changed" content="{d[:10]}">\n' if re.fullmatch(r"\d{4}-\d\d-\d\d", d[:10]) else ""


def rule_day(r):
    """When a rule's page last changed: its notice, or what became of it after."""
    return max(r.get("published") or "", r.get("date") or "")


def crumbs_ld(st, name, *more):
    """A place's page's way back for search engines (2026-12-31: Google shows "State Bill Tracker › New York › Rules" in
    place of a bare address, as for bills and legislators: build_data.py): the site, the place, then more ((name, path))."""
    root = site_meta.root()
    items = [("State Bill Tracker", root), (name, f"{root}{st}/")] + [(n, root + u) for n, u in more]
    return ('<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": k, "name": n, "item": u} for k, (n, u) in enumerate(items, 1)]},
        ensure_ascii=False).replace("<", "\\u003c") + "</script>\n")


def place_mast(site, st, cur, name):
    """A place's own pages beside its bills (its issues, /ny/issues/; its rules, /ny/rules/ and each rule's page) open with
    its header as its bills' page has it: its name, the site's links and the same row of tabs, links here, cur ("issues"
    or "rules") the one shown (2026-12-31, the owner: how New York's rules fit with the rest of its pages). The name,
    How's words and whether it has a Rules tab come from the place's page as built (site/<st>/index.html: build_data.py's
    frame_tabs()), so the two say the same; a place not built here (an ONLY= build) gets its name's (name: "New York",
    "Congress")."""
    if st not in _PLACE_PAGES:
        try:
            with open(os.path.join(site, st, "index.html"), encoding="utf-8") as fh:
                page = fh.read(400000)
        except OSError:
            page = ""
        title = re.search(r'<h1><a id="homeLink"[^>]*>([^<]+)</a>', page)
        how = re.search(r'data-view="how"[^>]*><span class="tab-long">([^<]+)</span>', page)
        _PLACE_PAGES[st] = (html.unescape(title[1]) if title else f"{name} Bill Tracker",
                            html.unescape(how[1]) if how else f"How a bill becomes law in {name}",
                            bool(re.search(r'<a class="view-tab" id="tabRules" href="[^"]*">', page)) if page else st in RULE_PLACES)
    title, how, rules = _PLACE_PAGES[st]
    tab = lambda label, href, me=False, end=False: (f'<a class="view-tab{" view-tab-end" if end else ""}" href="/{st}/{href}"'
                                                    + (' aria-current="page"' if me else "") + f">{label}</a>")
    row = (tab("Bills", "") + tab("Issues", "issues/", cur == "issues")
           + (tab("Rules", "rules/", cur == "rules") if rules or cur == "rules" else "")
           + tab("&#9733; Watchlist", "#watch")
           + tab('<span class="tab-long">Statistics</span><span class="tab-short">Statistics</span><span class="tab-tiny">Stats</span>', "#stats")
           + tab(f'<span class="tab-long">{e(how)}</span><span class="tab-short">How laws are made</span><span class="tab-tiny">How</span>', "#how", end=True))
    return (f'<header class="smast"><div class="smast-top"><p class="smast-t"><a href="/{st}/">{e(title)}</a></p>'
            '<nav class="sitenav" aria-label="Site"><a href="/">&larr; State Bill Tracker</a><a href="/your-bills/">Your bills</a>'
            '<a href="/your-legislators/">Your legislators</a><a class="about" href="/about/">About</a></nav></div>'
            f'<nav class="stabs" aria-label="{e(name)}">{row}</nav></header>')


# The header's styles (place_mast()): as the bills' page draws them (tracker.html's .views, .view-tab). Its row is
# .stabs, not .views: an issue's page has a .views of its own (Map, Chart), which issueviews.js hides.
SMAST_CSS = """
.smast-top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 6px 24px; margin: 0 0 14px; }
.smast-t { margin: 0; font: 800 clamp(26px, 4vw, 34px)/1.05 var(--display); font-stretch: 80%; letter-spacing: -.01em; }
.smast-t a { color: var(--ink); text-decoration: none; }
.smast .sitenav { display: flex; flex-wrap: wrap; gap: 4px 16px; font: 600 13px/1.2 var(--body); }
.smast .sitenav a { text-decoration: none; }
.smast .sitenav a:hover, .smast .sitenav a:focus-visible { text-decoration: underline; }
.smast .stabs { display: flex; flex-wrap: wrap; gap: 4px; border-bottom: 2px solid var(--ink); margin: 0 0 26px; }
.smast .view-tab { padding: 8px 14px; font: 700 16px/normal var(--display); font-stretch: 85%; color: var(--ink-2); border-radius: 5px 5px 0 0; text-decoration: none; display: inline-flex; align-items: center; }
.smast .view-tab:hover { color: var(--ink); background: var(--chip); }
.smast .view-tab[aria-current="page"] { background: var(--ink); color: var(--paper); }
.smast .view-tab-end { margin-left: auto; }
.smast .tab-short, .smast .tab-tiny { display: none; }
.smast ~ h1, .smast ~ .titlerow h1 { font-size: 30px; margin-bottom: 8px; }
@media (max-width: 760px) {
  .smast .view-tab { padding: 7px 10px; font-size: 15px; }
  .smast .tab-long { display: none; } .smast .tab-short { display: inline; } .smast .view-tab-end { margin-left: 0; }
  .smast .sitenav { order: -1; width: 100%; gap: 4px 22px; font-size: 14px; } .smast .sitenav .about { display: none; }
  .smast-top { gap: 10px; }
  .smast ~ h1, .smast ~ .titlerow h1 { font-size: 25px; }
}
@media (max-width: 560px) { .smast .tab-short { display: none; } .smast .tab-tiny { display: inline; } .smast .stabs { gap: 2px; } .smast .view-tab { padding: 7px; font-size: 14.5px; } }
@media (max-width: 360px) { .smast .view-tab { padding: 6px; font-size: 14px; } }
"""


def rule_fate(r):
    """What became of a rule after its comments closed, in words, with its link: ("Final rule published Apr 2, 2027", url)."""
    words = {"final": "Final rule published", "adopted": "Adopted", "withdrawn": "Withdrawn", "revised": "A revised proposal came out",
             "reopened": "Comments reopened"}
    if not r.get("out") in words:
        return "", ""
    return f'{words[r["out"]]}{" " + day(r["date"]) if r.get("date") else ""}', r.get("url") or ""


def rules_link(iid, one=None):
    # (The National Popular Vote compact's own page: "The compact: 222 of 270 electoral votes ›", npv_page.py.)
    if iid == "popularvote":
        # (The table read here, not npv_page.py: the page is build_site.sh's own step, so a change to it rebuilds no state.)
        try:
            d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", "npv", "compact.json"), encoding="utf-8"))
            have = sum(d["ev2020"][j["st"]] for j in d["joined"])
            return f'<span class="rel rlink"><a href="{"../" if one else ""}compact/">The compact: {have} of 270 electoral votes &rsaquo;</a></span>'
        except (OSError, ValueError, KeyError):
            return ""
    # (A state's issue page counts federal rules and that state's: the page linked groups them by place.)
    n = len([r for r in rules_for(iid) if not one or r["st"] in ("us", one)])
    if not n:
        return ""
    return f'<span class="rel rlink"><a href="{"../" if one else ""}rules/">{n} rule{"" if n == 1 else "s"} open for comment &rsaquo;</a></span>'


RULES_CSS = """
.rback { margin: -6px 0 18px; } .rback a { color: var(--navy); }
.rlede { max-width: 760px; } .rtips { list-style: none; padding: 0; margin: 14px 0 26px; max-width: 760px; color: var(--ink-2); font-size: 15px; line-height: 1.5; }
.rtips li { padding-left: 16px; position: relative; margin: 3px 0; } .rtips li::before { content: "\u2022"; position: absolute; left: 2px; }
.rcards { list-style: none; padding: 0; margin: 0; max-width: 860px; border: 1px solid var(--rule); border-radius: 10px; background: var(--sheet); }
.rcard { display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; padding: 14px 16px 16px; border-top: 1px solid var(--rule); }
.rcard:first-child { border-top: 0; }
.rcard .ag { font-size: 12.5px; letter-spacing: .06em; text-transform: uppercase; font-weight: 600; color: var(--ink-2); }
.rcard .due { grid-column: 2; grid-row: 1; justify-self: end; font-size: 13px; font-weight: 600; color: var(--st-3-ink); white-space: nowrap; }
.rcard .t, .rcard .why, .rcard .ract { grid-column: 1 / -1; }
.rcard .t { font-weight: 700; font-size: 16.5px; line-height: 1.35; margin-top: 2px; } .rcard .t a { color: inherit; text-decoration: none; } .rcard .t a:hover { text-decoration: underline; }
.rcard .why { color: var(--ink-2); line-height: 1.45; margin-top: 3px; }
.rcard .ract { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-top: 10px; font-size: 14px; }
.rcard .cbtn { display: inline-block; font: inherit; font-weight: 600; padding: 5px 14px; border: 1px solid var(--navy); border-radius: 999px; color: var(--navy); background: none; text-decoration: none; cursor: pointer; }
.rcard .cbtn:hover { background: var(--navy); color: var(--sheet); }
.rdid { font: inherit; background: none; border: 0; padding: 0; color: var(--navy); text-decoration: underline; text-underline-offset: 2px; cursor: pointer; }
.rdone { color: var(--st-5-ink); font-weight: 600; } .rdone button { font: inherit; font-weight: 400; background: none; border: 0; padding: 0; color: var(--navy); text-decoration: underline; cursor: pointer; margin-left: 6px; }
.rcard .cn, .rcard .cn a { color: var(--ink-2); }
.rclosed { margin: 26px 0 0; max-width: 860px; } .rclosed > summary { cursor: pointer; font-weight: 700; font-size: 17px; margin-bottom: 10px; color: var(--ink); }
.rcard .due.shut { color: var(--ink-2); font-weight: 600; } .rcard .fate { color: var(--ink); } .rcard .fate a { color: var(--navy); }
.rnone { color: var(--ink-2); max-width: 760px; }
.rcard .ron { grid-column: 1 / -1; font-size: 13.5px; color: var(--ink-2); margin-top: 8px; } .rcard .ron a { color: var(--navy); }
.rsrc { color: var(--ink-2); font-size: 13.5px; margin: 12px 0 0; max-width: 860px; }
.rcard .rmorebtn { font: inherit; background: none; border: 0; padding: 0; color: var(--navy); cursor: pointer; }
.rcard .rmorebtn::after { content: ""; display: inline-block; width: 5px; height: 5px; margin: 0 0 3px 7px; border: solid currentColor; border-width: 0 1.5px 1.5px 0; transform: rotate(45deg); }
.rcard .rmorebtn[aria-expanded="true"]::after { transform: rotate(-135deg); margin-bottom: 0; }
.rcard .rmore { grid-column: 1 / -1; margin: 12px 0 0; padding: 12px 14px; border-radius: 8px; background: color-mix(in srgb, var(--navy) 5%, var(--sheet)); font-size: 15px; line-height: 1.5; display: grid; gap: 10px; }
.rcard .rmore[hidden] { display: none; }
.rcard .rmore p { margin: 0; max-width: 72ch; }
.rcard .rmore .rk { display: block; font-size: 12.5px; letter-spacing: .06em; text-transform: uppercase; font-weight: 600; color: var(--ink-2); margin-bottom: 2px; }
.rcard .rmore .rwhen { color: var(--ink-2); font-size: 14px; } .rcard .rmore a { color: var(--navy); }
.rshare { display: inline-flex; align-items: center; gap: 5px; font: inherit; background: none; border: 0; padding: 0; color: var(--navy); cursor: pointer; }
.rcard .rshare { margin-left: auto; font-weight: 600; }
.rshare svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
.rshare.done { color: var(--st-5-ink); }
/* Your side and the comment's draft (a rule's own page and a New York card's More) */
.rside2 { display: flex; align-items: center; gap: 12px; font-size: 15px; }
.rside2 .seg { display: inline-flex; border: 1px solid var(--rule); border-radius: 8px; background: var(--sheet); overflow: hidden; }
.rside2 .seg button { font: inherit; font-size: 14.5px; padding: 5px 14px; border: 0; background: none; color: var(--ink); cursor: pointer; }
.rside2 .seg button + button { border-left: 1px solid var(--rule); }
.rside2 .seg button[aria-pressed="true"] { background: var(--navy); color: var(--sheet); font-weight: 600; }
details.wbox { border: 1.5px solid var(--navy); border-radius: 8px; background: var(--sheet); }
details.wbox > summary, a.wbox { cursor: pointer; list-style: none; display: grid; gap: 2px; padding: 12px 14px; border-radius: 7px; }
a.wbox { border: 1.5px solid var(--navy); background: var(--sheet); text-decoration: none; }
details.wbox > summary::-webkit-details-marker { display: none; }
details.wbox > summary:hover, a.wbox:hover { background: var(--chip); }
details.wbox[open] > summary { border-bottom: 1px solid var(--rule); border-radius: 7px 7px 0 0; }
.wh { font-size: 17px; font-weight: 700; color: var(--navy); } .wc { display: inline-block; margin-left: 2px; transition: transform .15s; } details.wbox[open] .wc { transform: rotate(90deg); }
.ws { font-size: 14px; color: var(--ink-2); }
.wb { padding: 12px 14px 14px; display: grid; gap: 8px; font-size: 15px; line-height: 1.45; }
.wb > * { margin: 0; } .wb a { color: var(--navy); }
.wb .to, .wb .subj { color: var(--ink-2); font-size: 14.5px; overflow-wrap: anywhere; } .wb .subj b { color: var(--ink); font-weight: 600; }
.wb .lbl { font-size: 13px; font-weight: 600; color: var(--ink-2); margin-top: 4px; }
.wb .fld { width: 100%; box-sizing: border-box; font: 15px/1.45 var(--body); padding: 8px 10px; border: 1px solid var(--rule); border-radius: 6px; background: var(--paper, var(--sheet)); color: var(--ink); }
.wb textarea.fld { min-height: 96px; resize: vertical; }
.wb .send { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; margin-top: 4px; }
.wb .send button { font: 600 14.5px var(--body); padding: 6px 14px; border-radius: 999px; border: 1px solid var(--navy); color: var(--navy); background: var(--sheet); cursor: pointer; }
.wb .send .go { background: var(--navy); color: var(--sheet); }
.wb .send label { font-size: 14px; color: var(--ink-2); } .wb .send select { font: inherit; color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 6px; padding: 3px 6px; }
.wb .note { color: var(--ink-2); font-size: 13.5px; }
.wb .ask { padding: 10px 12px; border-radius: 8px; background: color-mix(in srgb, var(--gold, #c9a227) 16%, var(--sheet)); display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; }
.wb .ask button { font: 600 14px var(--body); padding: 4px 12px; border-radius: 999px; border: 1px solid var(--navy); color: var(--navy); background: var(--sheet); cursor: pointer; }
.wb .ask .yes { background: var(--navy); color: var(--sheet); }
@media (max-width: 560px) { .rcard { grid-template-columns: 1fr; } .rcard .due { grid-column: 1; grid-row: auto; justify-self: start; } .rcard .rshare { margin-left: 0; } }
"""

# A rule's own page (the owner's design, 2026-12-31: action first): what it is, then one tinted card (the deadline, your
# side, "Write a comment ›" opening the draft, "I sent a comment" and "Share this rule"), then what the notice says.
RULE_PAGE_CSS = """
.rp { max-width: 780px; }
.rp .eyebrow { font-size: 12.5px; letter-spacing: .08em; text-transform: uppercase; font-weight: 600; color: var(--ink-2); margin: 6px 0 6px; }
.rp h1 { margin: 0 0 8px; font-size: clamp(26px, 3.4vw, 32px); line-height: 1.12; }  /* (under the place's header, smaller than its name: 2026-12-31) */
.rp .rline { font-size: 18px; line-height: 1.45; margin: 0 0 20px; max-width: 62ch; }
.actcard { padding: 18px 18px 14px; border-radius: 12px; background: color-mix(in srgb, var(--navy) 7%, var(--sheet)); display: grid; gap: 14px; margin: 0 0 30px; }
.actcard > * { margin: 0; }
.dl { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; }
.dl b { font: 700 21px/1.2 var(--display); color: var(--ink); } .dl span { color: var(--st-3-ink); font-weight: 700; }
.actcard.shut .dl b { color: var(--ink-2); } .actcard .fate a { color: var(--navy); }
.quiet { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 22px; font-size: 14.5px; } .quiet .rdidbox:empty { display: none; }
.rp h2 { font-size: 12.5px; letter-spacing: .08em; text-transform: uppercase; font-weight: 700; color: var(--ink-2); margin: 0 0 8px; }
.rp section { margin: 0 0 24px; } .rp section > p { margin: 0; line-height: 1.5; max-width: 68ch; }
.rp .more { margin: 8px 0 0; font-size: 14.5px; } .rp a { color: var(--navy); }
.rp dl { display: grid; grid-template-columns: 9.5em 1fr; gap: 6px 16px; margin: 0; line-height: 1.45; }
.rp dt { color: var(--ink-2); } .rp dd { margin: 0; overflow-wrap: anywhere; }
.rp .zone { border-top: 1px solid var(--rule); padding-top: 22px; }
.rp .solofoot { font-weight: 600; margin-top: 18px; } .rp .solofoot a { text-decoration: none; }
@media (max-width: 560px) { .rp dl { grid-template-columns: 1fr; gap: 0; } .rp dd { margin-bottom: 8px; } .actcard { padding: 14px; } .dl b { font-size: 19px; } }
.rp .rsumrest { margin: 8px 0 0; } .rp .rsumrest p { margin: 0; line-height: 1.5; max-width: 68ch; } .rp .rsumrest > summary { cursor: pointer; color: var(--navy); font-weight: 600; }
.rp .rsumrest[open] > summary { margin-bottom: 6px; }
"""

# /rules/: a side bar to narrow the list (where, agency, issue) beside the search and the cards; on a phone, where as
# chips and "Agency, issue" opening the rest (the owner, 2026-12-31: "Should there be search options, with a side bar?").
RULE_LIST_CSS = """
.rlay { display: grid; grid-template-columns: 230px minmax(0, 1fr); gap: 36px; align-items: start; margin-top: 8px; }
.rsb { position: sticky; top: 16px; font-size: 14.5px; }
.rsb .sg { margin: 0 0 22px; } .rsb h2 { font-size: 12px; letter-spacing: .08em; text-transform: uppercase; font-weight: 700; color: var(--ink-2); margin: 0 0 6px; }
.rsb ul { list-style: none; margin: 0; padding: 0; }
.rsb .opt { display: flex; width: calc(100% + 16px); justify-content: space-between; gap: 10px; padding: 4px 8px; margin: 0 -8px; border: 0; border-radius: 6px; font: inherit; text-align: left; color: var(--ink); background: none; cursor: pointer; line-height: 1.3; }
.rsb .opt:hover { background: color-mix(in srgb, var(--navy) 6%, transparent); }
.rsb .opt[aria-pressed="true"] { background: var(--navy); font-weight: 700; color: var(--sheet); } .rsb .opt[aria-pressed="true"] .c { color: inherit; }
.rsb .c { color: var(--ink-2); font-variant-numeric: tabular-nums; font-weight: 400; }
.rsb li.x { display: none; } .rsb .sg.all li.x { display: block; } .rsb li[hidden] { display: none !important; }
.rsb .sm { font: inherit; font-size: 14px; color: var(--navy); background: none; border: 0; padding: 0; margin: 4px 0 0; cursor: pointer; }
.rsb .filters { display: none; }
.rbar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px; margin: 0 0 14px; }
.rbar input { width: min(380px, 100%); font: inherit; padding: 8px 12px; border: 1px solid var(--rule); border-radius: 8px; background: var(--sheet); color: var(--ink); }
.rbar .cnt { color: var(--ink-2); font-size: 14.5px; }
.rlay .rcards, .rlay .rclosed, .rlay .rsrc { max-width: none; } .rtips { margin: 10px 0 18px; }
@media (max-width: 760px) {
  .rlay { grid-template-columns: 1fr; gap: 0; }
  .rsb { position: static; display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
  .rsb .sg { display: none; margin: 0; width: 100%; } .rsb .sg.where { display: block; width: auto; } .rsb .sg.where h2 { display: none; }
  .rsb .sg.where ul { display: flex; flex-wrap: wrap; gap: 6px; }
  .rsb .sg.where .opt { width: auto; margin: 0; border: 1px solid var(--rule); border-radius: 999px; padding: 4px 12px; white-space: nowrap; gap: 6px; }
  .rsb .filters { display: inline-block; font: inherit; color: var(--navy); background: none; border: 1px solid var(--rule); border-radius: 999px; padding: 4px 12px; white-space: nowrap; cursor: pointer; }
  .rsb.open .sg { display: block; } .rsb.open .sg.where { width: auto; }
}
.rother { margin: 6px 0 0; font-size: 14px; } .rother a { color: var(--navy); }
"""

LINK_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>'

RULES_JS = """<script>
// The rules' pages (issues_site.py): "I did this" / "I sent a comment" (logged in this browser, abt:rules:log, for Your
// actions on /your-bills/), More, Share, the days left, and a New York rule's comment: your side (abt:rules:side), why it
// matters to you (abt:rules:why), your name and town (abt:signoff, the bills' own) and the way you send (abt:sendwith, the
// bills' own), the draft built in place, sent by email or copied. Nothing of it leaves the browser.
(() => {
  const KEY = "abt:rules:log";
  const getJ = (k) => { try { return JSON.parse(localStorage.getItem(k) || "{}") || {}; } catch (e) { return {}; } };
  const putJ = (k, o) => { try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} };
  const getS = (k) => { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } };
  const putS = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const day = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  const md = (d) => new Date(`${d}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  const count = (path, title) => { try { window.goatcounter?.count?.({ path, title, event: true }); } catch (e) {} };
  const SEND_WITH = [["gmail", "Gmail"], ["outlook", "Outlook"], ["yahoo", "Yahoo Mail"], ["app", "your email app"]];
  function draw(el) {
    const es = getJ(KEY)[el.dataset.doc] || [], box = el.querySelector(".rdidbox");
    if (!box) return;
    if (el.dataset.closed) { box.innerHTML = es.length ? `<span class="rdone">&check; You commented ${md(es[es.length - 1].d)}</span>` : ""; return; }
    box.innerHTML = es.length ? `<span class="rdone">&check; You commented ${md(es[es.length - 1].d)}<button type="button" data-undo>Undo</button></span>`
      : `<button type="button" class="rdid" data-did>${el.dataset.didword || "I did this"}</button>`;
  }
  const rules = () => [...document.querySelectorAll("[data-doc][data-due]")];
  rules().forEach(draw);
  { const sides = getJ("abt:rules:side"); for (const b of document.querySelectorAll("[data-side]")) b.setAttribute("aria-pressed", String(sides[b.closest("[data-doc]")?.dataset.doc] === b.dataset.side)); }
  // (The days left, counted on the day it's read: the page is built every few hours.)
  for (const s of document.querySelectorAll("[data-left]")) {
    const n = Math.round((new Date(`${s.dataset.left}T12:00`) - new Date(`${day()}T12:00`)) / 864e5);
    s.textContent = n > 1 ? `${n} days left` : n === 1 ? "1 day left" : n === 0 ? "Last day" : "";
  }
  const log = (el) => {
    const o = getJ(KEY), k = el.dataset.doc;
    (o[k] ||= []).push({ id: Date.now(), d: day(), how: "Comment", who: el.dataset.who, title: el.dataset.title, due: el.dataset.due, href: el.dataset.page || location.pathname });
    putJ(KEY, o);
    for (const x of rules()) if (x.dataset.doc === k) draw(x);
    count(`rules/commented/${k}`, "Commented on a rule");
  };
  // The draft (a New York rule: by email to the person the notice names).
  const sideOf = (k) => getJ("abt:rules:side")[k] || "";
  const lineOf = (el) => {
    const s = sideOf(el.dataset.doc), what = `the proposed rule \u201c${el.dataset.title}\u201d (I.D. No. ${el.dataset.doc})`;
    return s === "support" ? `I support ${what}.` : s === "oppose" ? `I oppose ${what}.` : `I am writing about ${what}.`;
  };
  const textOf = (el) => {
    const why = (getJ("abt:rules:why")[el.dataset.doc] || "").trim(), sign = getS("abt:signoff").trim();
    return { to: el.dataset.email ? [el.dataset.email] : [], subject: `Comment on ${el.dataset.doc}, ${el.dataset.title}`,
      body: `To the ${el.dataset.who}:\\n\\n${lineOf(el)}${why ? `\\n\\n${why}` : ""}\\n\\nThank you,\\n${sign || "[Your name, your town]"}` };
  };
  const sendUrl = (how, to, subject, body) => {
    const q = encodeURIComponent;
    if (how === "gmail") return `https://mail.google.com/mail/?view=cm&fs=1&to=${q(to.join(","))}&su=${q(subject)}&body=${q(body)}`;
    if (how === "outlook") return `https://outlook.office.com/mail/deeplink/compose?to=${q(to.join(","))}&subject=${q(subject)}&body=${q(body)}`;
    if (how === "yahoo") return `https://compose.mail.yahoo.com/?to=${q(to.join(","))}&subject=${q(subject)}&body=${q(body)}`;
    return `mailto:${to.map(q).join(",")}?subject=${q(subject)}&body=${q(body)}`;
  };
  function fill(el, wb) {
    const k = el.dataset.doc, id = k.replace(/[^\\w-]/g, ""), how = getS("abt:sendwith") || "app", name = (SEND_WITH.find(([v]) => v === how) || SEND_WITH[3])[1];
    const t = textOf(el), why = getJ("abt:rules:why")[k] || "", sign = getS("abt:signoff");
    wb.innerHTML = `${t.to.length ? `<p class="to">To: <a href="mailto:${esc(t.to[0])}">${esc(t.to[0])}</a></p>` : ""}
      <p class="subj"><b>Subject:</b> ${esc(t.subject)}</p>
      <p>To the ${esc(el.dataset.who)}:</p><p data-line>${esc(lineOf(el))}</p>
      <label class="lbl" for="rw-${id}">Why it matters to you</label>
      <textarea id="rw-${id}" class="fld" rows="4" data-why placeholder="How the rule would affect you, your family or your work, with specifics">${esc(why)}</textarea>
      <p>Thank you,</p>
      <label class="lbl" for="rs-${id}">Your name and town</label>
      <input id="rs-${id}" class="fld" data-sign value="${esc(sign)}" placeholder="Your name and town" autocomplete="name">
      <div class="send">${t.to.length ? `<button type="button" class="go" data-send>Open in ${esc(name)}</button>` : ""}<button type="button" data-copy>Copy message</button>${t.to.length ? `<label>Send with <select data-with>${SEND_WITH.map(([v, l]) => `<option value="${v}"${v === how ? " selected" : ""}>${esc(l.charAt(0).toUpperCase() + l.slice(1))}</option>`).join("")}</select></label>` : ""}</div>
      <p class="note">The agency has to consider every comment before the rule is final.${el.dataset.mail ? ` ${t.to.length ? "Or mail a letter to" : "Mail it to"} ${esc(el.dataset.mail)}.` : ""}</p>`;
  }
  const ask = (wb) => { if (!wb.querySelector(".ask")) wb.insertAdjacentHTML("beforeend", `<p class="ask"><b>Did you send it?</b> <button type="button" class="yes" data-sent-yes>Yes, note it</button><button type="button" data-sent-no>Not yet</button></p>`); };
  document.addEventListener("toggle", (e) => {
    const d = e.target;
    if (!d.matches?.("details.wbox") || !d.open) return;
    const el = d.closest("[data-doc]"), wb = d.querySelector(".wb");
    if (el && wb && !wb.childElementCount) { fill(el, wb); count(`rules/write/${el.dataset.doc}`, "Opened a rule's comment draft"); }
  }, true);
  document.addEventListener("input", (e) => {
    const el = e.target.closest?.("[data-doc]");
    if (!el) return;
    if (e.target.matches("[data-why]")) { const o = getJ("abt:rules:why"); if (e.target.value.trim()) o[el.dataset.doc] = e.target.value; else delete o[el.dataset.doc]; putJ("abt:rules:why", o); }
    else if (e.target.matches("[data-sign]")) putS("abt:signoff", e.target.value);
  });
  document.addEventListener("change", (e) => {
    const sel = e.target.closest?.("[data-with]");
    if (!sel) return;
    putS("abt:sendwith", sel.value);
    const btn = sel.closest(".send")?.querySelector("[data-send]"), name = (SEND_WITH.find(([v]) => v === sel.value) || [])[1];
    if (btn && name) btn.textContent = `Open in ${name}`;
  });
  async function share(btn, el) {
    const url = new URL(el.dataset.page, location.href).href, label = btn.querySelector("span") || btn, was = label.textContent;
    count(`rules/share/${el.dataset.doc}`, "Shared a rule");
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      try { await navigator.share({ title: el.dataset.title, url }); return; } catch (err) { if (err && err.name === "AbortError") return; }
    }
    try { await navigator.clipboard.writeText(url); label.textContent = "Link copied"; btn.classList.add("done"); setTimeout(() => { label.textContent = was; btn.classList.remove("done"); }, 1800); }
    catch (err) { prompt("Copy this link:", url); }
  }
  function openMore(el, more) {
    const open = more.getAttribute("aria-expanded") !== "true", box = document.getElementById(more.getAttribute("aria-controls"));
    more.setAttribute("aria-expanded", String(open));
    more.textContent = open ? "Less" : "More";
    if (box) box.hidden = !open;
    if (open) count(`rules/more/${el.dataset.doc}`, "Opened a rule's More");
    return box;
  }
  document.addEventListener("click", async (e) => {
    const el = e.target.closest("[data-doc][data-due]");
    if (!el) return;
    const k = el.dataset.doc;
    const more = e.target.closest(".rmorebtn");
    if (more) { openMore(el, more); return; }
    // ("Comment by email ›" on a New York card: its More opens with the draft open.)
    if (e.target.closest("[data-write]")) {
      const mb = el.querySelector(".rmorebtn");
      if (mb && mb.getAttribute("aria-expanded") !== "true") openMore(el, mb);
      const d = el.querySelector("details.wbox");
      if (d) { d.open = true; d.scrollIntoView({ block: "nearest", behavior: "smooth" }); setTimeout(() => d.querySelector("[data-why]")?.focus({ preventScroll: true }), 50); }
      return;
    }
    const sb = e.target.closest("[data-side]");
    if (sb) {
      const o = getJ("abt:rules:side"), v = sb.dataset.side;
      if (o[k] === v) delete o[k]; else o[k] = v;
      putJ("abt:rules:side", o);
      for (const b of el.querySelectorAll("[data-side]")) b.setAttribute("aria-pressed", String(o[k] === b.dataset.side));
      const ln = el.querySelector("[data-line]");
      if (ln) ln.textContent = lineOf(el);
      return;
    }
    const sd = e.target.closest("[data-send], [data-copy]");
    if (sd) {
      const t = textOf(el), wb = sd.closest(".wb");
      if (sd.dataset.send != null) {
        const how = getS("abt:sendwith") || "app", a = document.createElement("a");
        a.href = sendUrl(how, t.to, t.subject, t.body);
        if (how !== "app") { a.target = "_blank"; a.rel = "noopener"; }
        document.body.append(a); a.click(); a.remove();
        count(`rules/sent/${how}`, "Sent a rule comment");
      } else {
        const txt = `${t.to.length ? `To: ${t.to.join(", ")}\\n` : ""}Subject: ${t.subject}\\n\\n${t.body}`, was = sd.textContent;
        try { await navigator.clipboard.writeText(txt); sd.textContent = "Copied"; setTimeout(() => { sd.textContent = was; }, 1600); } catch (err) { prompt("Copy this message:", txt); }
        count("rules/copied", "Copied a rule comment");
      }
      if (wb) ask(wb);
      return;
    }
    if (e.target.closest("[data-sent-yes]")) { e.target.closest(".ask")?.remove(); log(el); return; }
    if (e.target.closest("[data-sent-no]")) { e.target.closest(".ask")?.remove(); return; }
    const sh = e.target.closest(".rshare");
    if (sh) { share(sh, el); return; }
    // (Who goes on to comment on a federal rule: the form is on regulations.gov, so the click is all the site sees. 2026-12-30.)
    if (e.target.closest(".cbtn, a.wbox")) count(`rules/comment/${k}`, "Went to comment on a rule");
    if (e.target.closest("[data-did]")) log(el);
    else if (e.target.closest("[data-undo]")) {
      const o = getJ(KEY);
      (o[k] || []).pop();
      if (!(o[k] || []).length) delete o[k];
      putJ(KEY, o);
      for (const x of rules()) if (x.dataset.doc === k) draw(x);
    }
  });
  addEventListener("storage", (e) => { if (e.key === KEY) rules().forEach(draw); });
})();
</script>"""


_ISSUE_NAMES = {i["id"]: i["name"] for i in issues.ISSUES}


def rule_on(r, up):
    """'On: Child care · Immigration', each the issue's rules page (the all-rules page's cards)."""
    ons = [i for i in r.get("issues", []) if i in _ISSUE_NAMES]
    return ('<span class="ron">On ' + " &middot; ".join(f'<a href="{up}issues/{i}/rules/">{e(_ISSUE_NAMES[i])}</a>' for i in ons) + "</span>") if ons else ""


def _summary(r, n):
    """The agency's summary, at most about n characters, without the heading a New York notice's text can open with
    ("9 NYCRR Part 452Vessel Operation Underground This new Part ...")."""
    s = re.sub(r"\s+", " ", r.get("summary") or "").strip()
    m = re.match(r"\d+ NYCRR (?:Part|Subpart|Section|§) ?[\w.-]*?\d(?=[A-Z])", s)
    if m and s[m.end():].lower().startswith(r["title"].lower()):
        s = s[m.end() + len(r["title"]):].lstrip(" .:")
    return _cut(s, n)


def _cut(s, n):
    """s at most about n characters, ended at a sentence (an agency's summary on a card or a rule's page)."""
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= n:
        return s
    cut = s[:n]
    # (A sentence's end: a period after a word, not an abbreviation's: "U.S. Coast Guard", "No. 5", "Inc.".)
    ends = [m.end(1) for m in re.finditer(r"(\S+)\.(?= [A-Z\u201c\"(])", cut)
            if not re.fullmatch(r"(?:[A-Za-z]\.)*[A-Z]|No|Nos|Inc|Co|Corp|Jr|Sr|St|Mr|Ms|Mrs|Dr|vs|Sec|Art|Ch|Pt", m.group(1))]
    k = ends[-1] if ends else -1
    return cut[:k + 1] if k > n // 3 else cut.rsplit(" ", 1)[0] + " \u2026"


def _agency(r):
    """The agency as cards and pages show it: "Gaming Commission" after "New York ·", not "New York State Gaming
    Commission" (the draft's greeting keeps its whole name)."""
    a = r.get("agency") or ""
    return re.sub(r"^New York State (?=[A-Z])", "", a) if r["st"] == "ny" else a


def _due(r):
    return day(r["due"]).rsplit(",", 1)[0] if r.get("due") else ""


def _notice(r):
    """The notice's link and its words: "The notice in the State Register ›"."""
    if r["st"] == "us":
        return r.get("url") or "", "The notice in the Federal Register"
    return r.get("notice") or "", "The notice in the State Register"


def _when(r):
    """'Proposed Dec 2, 2026 · 60 days for comments · No hearing scheduled'."""
    from datetime import date
    bits = []
    if r.get("published"):
        bits.append(f'Proposed {day(r["published"])}')
        if r.get("due"):
            n = (date.fromisoformat(r["due"]) - date.fromisoformat(r["published"])).days
            if n > 0:
                bits.append(f"{n} days for comments")
    if r["st"] == "ny":
        bits.append("Public hearing: " + e(r["hearing"]) if r.get("hearing") else "No hearing scheduled")
    return " &middot; ".join(bits)


def _attrs(r, page, did="I did this"):
    """The data a rule's scripts read, on its card or its page's tinted card."""
    a = (f'data-doc="{e(r["doc"])}" data-st="{e(r["st"])}" data-who="{e(r.get("agency") or "")}" data-title="{e(r["title"])}" '
         f'data-due="{e(r.get("due") or "")}" data-page="/{e(rule_path(r))}" data-didword="{e(did)}"')
    if r["st"] == "ny":
        a += f' data-email="{e(r.get("email") or "")}" data-mail="{e(r.get("mail") or "")}"'
    return a


def rule_write(r):
    """A New York rule's "Your side" and "Write a comment ›" (the draft is drawn when it opens: RULES_JS's fill())."""
    if r["st"] != "ny":
        return ""
    to = "By email to the " + e(r["agency"]) if r.get("email") else "By letter to the " + e(r["agency"])
    return ('<div class="rside2"><span>Your side</span><span class="seg">'
            '<button type="button" data-side="support" aria-pressed="false">Support</button>'
            '<button type="button" data-side="oppose" aria-pressed="false">Oppose</button></span></div>'
            f'<details class="wbox"><summary><span class="wh">Write a comment <span class="wc">&rsaquo;</span></span>'
            f'<span class="ws">{to}. Anyone can comment.</span></summary><div class="wb"></div></details>')


def rule_more(r, closed=False):
    """A rule's More (2026-12-30, the owner: "ways to allow users to expand these to see more"): a New York rule's side and
    draft while it's open, the agency's own summary, when it was proposed and how long comments were open, and the full
    notice. ("" when there's nothing more to say.)"""
    if not (r.get("summary") or r.get("published")):
        return "", ""
    url, words = _notice(r)
    full = r.get("full") or ""
    box = (f'<div class="rmore" id="rm-{e(r["doc"])}" hidden>'
           + (rule_write(r) if not closed else "")
           + (f'<p><span class="rk">The agency&rsquo;s summary</span>{e(_summary(r, 500))}'
              + (f' <a href="{e(full)}">The full text &rsaquo;</a>' if full else "") + "</p>" if r.get("summary") else "")
           + f'<p class="rwhen">{_when(r)}' + (f' &middot; <a href="{e(url)}">{words} &rsaquo;</a>' if url else "") + "</p>"
           + "</div>")
    btn = f'<button type="button" class="rmorebtn" aria-expanded="false" aria-controls="rm-{e(r["doc"])}">More</button>'
    return btn, box


def rule_card(r, closed=False, on="", up="../", place=False):
    """One rule in a list (/rules/ and an issue's rules page): its title links to its own page. up: the way to the site's
    root from the list. place: "New York · " before the agency (the all-rules page, where places mix)."""
    more, box = rule_more(r, closed)
    page = up + rule_path(r)
    ag = (RULE_PLACES[r["st"]] + " &middot; " if place else "") + e(_agency(r))
    share = f'<button type="button" class="rshare">{LINK_SVG}<span>Share</span></button>'
    filt = f' data-iss="{e(" ".join(r.get("issues", [])))}"'
    if closed:
        said, url = rule_fate(r)
        word = {"final": "How the agency answered comments", "withdrawn": "The notice", "adopted": "The notice"}.get(r.get("out") or "", "Read it")
        fate = (f'{e(said)} &middot; <a href="{e(url)}">{word} &rsaquo;</a>' if said and url
                else "Not adopted yet" if r["st"] == "ny" else "No final rule yet")
        why = f'<span class="why">{e(r["line"])}</span>' if r.get("line") else ""
        return (f'<li class="rcard closed" {_attrs(r, page)} data-closed="1"{filt}>'
                f'<span class="ag">{ag}</span><span class="due shut">Comments closed {e(day(r["due"]))}</span>'
                f'<span class="t"><a href="{e(page)}">{e(r["title"])}</a></span>{why}'
                f'<span class="ract"><span class="fate">{fate}</span><span class="rdidbox"></span>{more}{share}</span>{box}{on}</li>')
    if r["st"] == "us":
        comment = f'https://www.regulations.gov/commenton/{r["regdoc"]}' if r.get("regdoc") else r.get("url") or ""
        btn = f'<a class="cbtn" href="{e(comment)}">Comment &rsaquo;</a>'
    else:
        btn = f'<button type="button" class="cbtn" data-write>{"Comment by email" if r.get("email") else "Comment"} &rsaquo;</button>'
    n = r.get("comments")
    n = int(n) if str(n or "").isdigit() else 0
    seen = (f'<a href="https://www.regulations.gov/docket/{e(r["docket"])}/comments">{n:,} comment{"" if n == 1 else "s"} so far</a>' if n and r.get("docket")
            else f"{n:,} comments so far" if n else "")
    return (f'<li class="rcard" {_attrs(r, page)}{filt}>'
            f'<span class="ag">{ag}</span><span class="due">Comments due {e(_due(r))}</span>'
            f'<span class="t"><a href="{e(page)}">{e(r["title"])}</a></span><span class="why">{e(r.get("line") or "")}</span>'
            f'<span class="ract">{btn}<span class="rdidbox"></span>'
            f'{f"<span class=cn>{seen}</span>" if seen else ""}{more}{share}</span>{box}{on}</li>')


RULE_TIPS = ('<ul class="rtips"><li>Say how the rule would affect you, with specifics.</li>'
             '<li>The agency has to consider every comment before the rule is final.</li></ul>')


def _rule_groups(rs, closed=False, on=None, up="../"):
    """The cards under "Federal agencies" and "New York agencies" (an issue's rules page)."""
    out = ""
    for st, place in RULE_PLACES.items():
        mine = [r for r in rs if r["st"] == st]
        if mine:
            out += (f'<h2 style="font-size:19px;margin:{"0" if not out else "22px"} 0 10px">{place} agencies</h2>' if not closed else "") + \
                   f'<ul class="rcards">{"".join(rule_card(r, closed, on(r) if on else "", up) for r in mine)}</ul>'
    return out


def write_rules(site, issue):
    """/issues/<id>/rules/: the issue's rules open for comment, or nothing (and no page) when none is."""
    iid, rs, shut = issue["id"], rules_for(issue["id"]), closed_for(issue["id"])
    if not rs and not shut:
        return 0
    name = issue["name"]
    title = f"{name}: rules open for comment"
    who = " and ".join(sorted({RULE_PLACES[r["st"]] for r in rs + shut}, key=lambda p: p != "Federal"))
    desc = f"{who} rules on {name.lower()} that agencies have proposed and are taking public comments on, with deadlines."
    body = HEAD.format(title=e(f"{title} · State Bill Tracker"), desc=e(desc),
                       meta=site_meta.tags(f"{title} · State Bill Tracker", desc, site_meta.root() + f"issues/{iid}/rules/") + site_meta.analytics(),
                       css=css() + RULES_CSS) + f"""
<p class="crumbs"><a href="../../../">State Bill Tracker</a> / <a href="../../">Issues</a> / <a href="../">{e(name)}</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>
<div class="titlerow"><h1>Rules open for comment</h1></div>
<p class="rback"><a href="../">&larr; {e(name)} bills</a> &middot; <a href="../../../rules/">All rules open for comment</a></p>
<p class="lede rlede">Rules {who.replace("Federal", "federal")} agencies have proposed. Anyone can comment before the deadline.</p>
{RULE_TIPS}
{_rule_groups(rs, up="../../../") if rs else '<p class="rnone">No rules on this issue are open for comment right now.</p>'}
{f"""<details class="rclosed"><summary>Comments closed ({len(shut)})</summary>
{_rule_groups(shut, True, up="../../../")}</details>""" if shut else ""}
<p class="rsrc">Each line on what a rule would do is from the agency&rsquo;s notice in {" or ".join(("the Federal Register" if st == "us" else "New York&rsquo;s State Register") for st in RULE_PLACES if any(r["st"] == st for r in rs + shut))}.</p>
</main>
{RULES_JS}
</body>
</html>
"""
    os.makedirs(os.path.join(site, "issues", iid, "rules"), exist_ok=True)
    open(os.path.join(site, "issues", iid, "rules", "index.html"), "w", encoding="utf-8").write(body)
    return len(rs)


def write_rule_page(site, r, closed=False):
    """A rule's own page, /rules/<st>/<doc>/ (the owner, 2026-12-31: "We do need a way for people to share a rule page"):
    action first, then what the notice says. Kept while the rule is on the closed list (a year), saying what became of it."""
    place, page = RULE_PLACES[r["st"]], rule_path(r)
    up = "../../../"
    url, words = _notice(r)
    head = f'{r["title"]}: {place} proposed rule'
    desc = (f'Comments due {day(r["due"])}. ' if not closed and r.get("due") else "") + (r.get("line") or "")
    if closed:
        said, furl = rule_fate(r)
        fate = (f'{e(said)} &middot; <a href="{e(furl)}">The notice &rsaquo;</a>' if said and furl
                else "Not adopted yet." if r["st"] == "ny" else "No final rule yet.")
        act = (f'<div class="actcard shut" {_attrs(r, page, "I sent a comment")} data-closed="1">'
               f'<p class="dl"><b>Comments closed {e(day(r["due"]))}</b></p><p class="fate">{fate}</p>'
               f'<div class="quiet"><span class="rdidbox"></span><button type="button" class="rshare">{LINK_SVG}<span>Share this rule</span></button></div></div>')
    else:
        if r["st"] == "us":
            comment = f'https://www.regulations.gov/commenton/{r["regdoc"]}' if r.get("regdoc") else r.get("url") or ""
            write = (f'<a class="wbox" href="{e(comment)}"><span class="wh">Comment on Regulations.gov <span class="wc">&rsaquo;</span></span>'
                     f'<span class="ws">Anyone can comment. Comments there are public, usually with your name.</span></a>')
        else:
            write = rule_write(r)
        act = (f'<div class="actcard" {_attrs(r, page, "I sent a comment")}>'
               f'<p class="dl"><b>Comments due {e(_due(r))}</b><span data-left="{e(r["due"])}"></span></p>{write}'
               f'<div class="quiet"><span class="rdidbox"></span><button type="button" class="rshare">{LINK_SVG}<span>Share this rule</span></button></div></div>')
    full = r.get("full") or ""
    # (The whole summary the notice gives, its first part shown and the rest folded under it: 2026-12-31, the summary's own
    # words, the places, companies and laws it names, are what people search for. The reader keeps 3,000 characters,
    # ended here at a sentence.)
    first, whole = _summary(r, 900), _summary(r, 2990)
    rest = whole[len(first):].strip() if whole.startswith(first) else ""
    what = (f'<section><h2>The agency&rsquo;s summary</h2><p>{e(first)}</p>'
            + (f'<details class="rsumrest"><summary>The rest of the summary</summary><p>{e(rest)}</p></details>' if len(rest) > 60 else "")
            + (f'<p class="more"><a href="{e(full)}">The full text &rsaquo;</a></p>' if full else "") + "</section>") if r.get("summary") else ""
    rows = []
    if r.get("published"):
        rows.append(("Proposed", f'{day(r["published"])}, in the {RULE_REGISTER[r["st"]]}' + (f' (I.D. No. {e(r["doc"])})' if r["st"] == "ny" else "")))
    if r["st"] == "ny":
        rows.append(("Hearing", e(r["hearing"]) if r.get("hearing") else "None scheduled"))
        if r.get("statute"):
            rows.append(("Under", e(r["statute"])))
        if r.get("mail"):
            rows.append(("Comments to", e(r["mail"]) + (f' &middot; <a href="mailto:{e(r["email"])}">{e(r["email"])}</a>' if r.get("email") else "")))
    else:
        if r.get("docket"):
            rows.append(("Docket", f'<a href="https://www.regulations.gov/docket/{e(r["docket"])}">{e(r["docket"])}</a>'))
        n = int(r["comments"]) if str(r.get("comments") or "").isdigit() else 0
        if n:
            rows.append(("Comments so far", f'<a href="https://www.regulations.gov/docket/{e(r["docket"])}/comments">{n:,}</a>' if r.get("docket") else f"{n:,}"))
    ons = [i for i in r.get("issues", []) if i in _ISSUE_NAMES]
    if ons:
        # (Each to the issue's page for the rule's place, its bills on the issue with the rules beside them, where the place
        # has bills on it; else the issue's rules: 2026-12-31, the owner, "should bills and rules be linked?")
        st_page = lambda i: os.path.exists(os.path.join(site, "issues", i, r["st"], "index.html"))
        rows.append(("Issues", " &middot; ".join(f'<a href="{up}issues/{i}/{r["st"] + "/" if st_page(i) else "rules/"}">{e(_ISSUE_NAMES[i])}</a>' for i in ons)))
    notice = (f'<section><h2>From the notice</h2><dl>{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)}</dl>'
              + (f'<p class="more"><a href="{e(url)}">{words} &rsaquo;</a></p>' if url else "") + "</section>")
    body = HEAD.format(title=e(f"{head} · State Bill Tracker"), desc=e(desc),
                       meta=site_meta.tags(f"{head} · State Bill Tracker", desc, site_meta.root() + page)
                       + crumbs_ld(r["st"], "Congress" if r["st"] == "us" else place, ("Rules", f'{r["st"]}/rules/'), (r["title"], page))
                       + changed_meta(rule_day(r)) + site_meta.analytics(),
                       css=css() + RULES_CSS + RULE_PAGE_CSS) + f"""
{place_mast(site, r["st"], "rules", "Congress" if r["st"] == "us" else place)}
<article class="rp">
<p class="eyebrow">{place} proposed rule &middot; {e(_agency(r))}</p>
<h1>{e(r["title"])}</h1>
{f'<p class="rline">{e(r["line"])}</p>' if r.get("line") else ""}
{act}
<div class="zone">
{what}
{notice}
<p class="solofoot"><a href="../">{e(place_title(r["st"]))} &rsaquo;</a></p>
</div>
</article>
</main>
{RULES_JS}
</body>
</html>
"""
    os.makedirs(os.path.join(site, page), exist_ok=True)
    open(os.path.join(site, page, "index.html"), "w", encoding="utf-8").write(body)


def write_all_rules(site):
    """The rules open for comment, by place (the owner, 2026-12-31: one page for every place wouldn't hold 50 states, and
    New York's rules belong with New York's pages): each place's rules page, /ny/rules/ and /us/rules/ (place_rules());
    each rule's own page under it; /rules/, the first page: a search across every place, the places with rules open and
    the federal rules due soonest (rules_hub()). And the site's files: /rules/status.json, each rule's deadline and what
    became of it, for Your bills' Your actions ({document number: [due, outcome, its day, its link]}); /rules/by-issue.json;
    /rules/places.json, each place's count of rules open, for the link on a state's page ({st: n}); /rules/all.json, the
    open rules for the first page's search."""
    op, shut = _load_rules()
    # (Only places built here: a build of a few states, ONLY="wy sd", makes no /ny/ folder holding rules alone.)
    op, shut = ([r for r in xs if os.path.isdir(os.path.join(site, r["st"]))] for xs in (op, shut))
    os.makedirs(os.path.join(site, "rules"), exist_ok=True)
    dump = lambda name, o: json.dump(o, open(os.path.join(site, "rules", name), "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    dump("status.json", {r["doc"]: [r.get("due") or "", r.get("out") or "", r.get("date") or "", r.get("url") or ""] for r in shut + op})
    # (And each issue's open rules, {issue id: [[document number, deadline], ...]}, for Your bills' followed issues:
    # "2 rules open for comment ›", with "1 new" for one opened since last seen. The owner, 2026-12-23.)
    by = {}
    for r in op:
        for iid in r.get("issues", []):
            by.setdefault(iid, []).append([r["doc"], r.get("due") or ""])
    dump("by-issue.json", by)
    dump("places.json", {st: n for st in RULE_PLACES if (n := sum(r["st"] == st for r in op))})
    dump("all.json", [[r["st"], r["doc"], r["title"], _short_agency(_agency(r)), r.get("due") or "", r.get("line") or ""] for r in op])
    for r in op:
        write_rule_page(site, r)
    for r in shut:
        write_rule_page(site, r, closed=True)
    for st in RULE_PLACES:
        mine, gone = [r for r in op if r["st"] == st], [r for r in shut if r["st"] == st]
        if mine or gone:
            place_rules(site, st, mine, gone)
    rules_hub(site, op, shut)
    return len(op) + len(shut)


def _short_agency(a):
    return re.sub(r"^(?:New York State |U\.S\. )?(?:Department of |Office of |Office for |Division of )?(?:the )?", "", a) or a


def rule_source(st):
    return {"us": "From the Federal Register.",
            "ny": "From the State Register, the Department of State&rsquo;s weekly notices."}.get(st, "") + \
        " Each line on what a rule would do is from the agency&rsquo;s notice."


def place_rules(site, st, op, shut):
    """A place's rules page, /ny/rules/: its rules open for comment, soonest deadline first, with a side bar to narrow
    them (agency, issue; ?agency=...&issue=... in the address) and a search, those closed in the last year folded below
    (the owner, 2026-12-23 and 2026-12-31). Linked from the place's own page (tracker.html's rulesLine())."""
    from collections import Counter
    up, place = "../../", RULE_PLACES[st]
    ags = Counter(r.get("agency") or "" for r in op)
    shorts = Counter(_short_agency(a) for a in ags)
    iss = Counter(i for r in op for i in r.get("issues", []) if i in _ISSUE_NAMES)

    def opts(cls, head, key, items, top=99, more=""):
        li = "".join(f'<li{" class=x" if k >= top else ""}><button type="button" class="opt" data-f="{key}" data-v="{e(v)}" aria-pressed="{"true" if v == "" else "false"}">'
                     f'<span>{e(label)}</span><span class="c">{n}</span></button></li>' for k, (v, label, n) in enumerate(items))
        return (f'<section class="sg {cls}"><h2>{head}</h2><ul>{li}</ul>'
                + (f'<button type="button" class="sm" data-all>{more}</button>' if len(items) > top else "") + "</section>")
    side = (opts("agency", "Agency", "agency", [("", "All agencies", len(op))] + [(a, _short_agency(a) if shorts[_short_agency(a)] == 1 else a, n) for a, n in ags.most_common()],
                 top=8, more="More agencies")
            + (opts("issue", "Issue", "issue", [("", "All issues", len(op))] + [(i, _ISSUE_NAMES[i], n) for i, n in iss.most_common()], top=9, more="More issues") if iss else ""))
    title = place_title(st)
    who = "federal agencies" if st == "us" else f"{place}&rsquo;s state agencies"
    # (The description says "regulations" too, the word most people search with: 2026-12-31.)
    desc = (f"Proposed rules (regulations) from {who}, printed in the {RULE_REGISTER[st]} and open for public comment, with "
            "deadlines and a way to comment.").replace("&rsquo;", "\u2019")
    body = HEAD.format(title=e(f"{title} · State Bill Tracker"), desc=e(desc),
                       meta=site_meta.tags(f"{title} · State Bill Tracker", desc, site_meta.root() + f"{st}/rules/")
                       + crumbs_ld(st, "Congress" if st == "us" else place, ("Rules", f"{st}/rules/"))
                       + changed_meta(*(rule_day(r) for r in op + shut)) + site_meta.analytics(),
                       css=css() + RULES_CSS + RULE_LIST_CSS) + f"""
{place_mast(site, st, "rules", "Congress" if st == "us" else place)}
<div class="titlerow"><h1>{e(title)}</h1></div>
<p class="lede rlede">Rules {who} have proposed. Anyone can comment before the deadline.</p>
{RULE_TIPS}
<div class="rlay">
<aside class="rsb" id="rsb" aria-label="Narrow the rules">{side}<button type="button" class="filters" aria-expanded="false">Agency, issue &#9662;</button></aside>
<div>
<div class="rbar"><input id="rfind" type="search" placeholder="Find a rule" aria-label="Find a rule" autocomplete="off"><span class="cnt" id="rcnt">{len(op)} rule{"" if len(op) == 1 else "s"}, due soonest first</span></div>
<p class="rnone" id="rnomatch" hidden>No rule matches.</p>
{f'<ul class="rcards" id="ropen">{"".join(rule_card(r, on=rule_on(r, up), up=up) for r in op)}</ul>' if op else '<p class="rnone">No rules are open for comment right now.</p>'}
{f"""<details class="rclosed"><summary>Comments closed (<span id="rshut">{len(shut)}</span>)</summary>
<ul class="rcards">{"".join(rule_card(r, True, rule_on(r, up), up=up) for r in shut)}</ul></details>""" if shut else ""}
<p class="rsrc">{rule_source(st)}</p>
<p class="rother"><a href="{up}rules/">Rules open for comment in other places&nbsp;&rsaquo;</a></p>
</div></div>
</main>
{RULES_JS}
<script>
// Narrowing the list: the side bar's choices (agency, issue), kept in the address (?agency=...&issue=..., so a narrowed
// list can be shared), and the search: the cards holding every word typed. Each choice's count follows the other choice
// and the words; a choice with none is hidden. The closed ones open when one matches (the owner, 2026-12-23).
(() => {{
  const box = document.getElementById("rfind"), det = document.querySelector("details.rclosed"), sb = document.getElementById("rsb");
  if (!box) return;
  const cards = [...document.querySelectorAll(".rcard")], F = {{ agency: "", issue: "" }};
  const q = new URLSearchParams(location.search);
  for (const k in F) F[k] = q.get(k) || "";
  const fits = (c, f) => (!f.agency || c.dataset.who === f.agency) && (!f.issue || (c.dataset.iss || "").split(" ").includes(f.issue));
  const go = () => {{
    const ws = box.value.toLowerCase().trim().split(/\\s+/).filter(Boolean);
    const said = new Map(cards.map((c) => [c, ws.every((w) => c.textContent.toLowerCase().includes(w))]));
    let open = 0, shut = 0;
    for (const c of cards) {{
      const ok = fits(c, F) && said.get(c);
      c.hidden = !ok;
      if (ok) c.dataset.closed ? shut++ : open++;
    }}
    for (const b of sb.querySelectorAll(".opt")) {{
      const f = {{ ...F, [b.dataset.f]: b.dataset.v }}, n = cards.filter((c) => !c.dataset.closed && said.get(c) && fits(c, f)).length;
      b.querySelector(".c").textContent = n;
      b.parentElement.hidden = !n && b.dataset.v !== "" && F[b.dataset.f] !== b.dataset.v;
    }}
    const ro = document.getElementById("ropen");
    if (ro) ro.hidden = !open;
    if (det) {{ det.hidden = !shut && (ws.length > 0 || F.agency || F.issue); if (ws.length && shut) det.open = true; const s = document.getElementById("rshut"); if (s) s.textContent = shut; }}
    document.getElementById("rnomatch").hidden = open + shut > 0;
    document.getElementById("rcnt").textContent = `${{open}} rule${{open === 1 ? "" : "s"}}, due soonest first`;
    for (const b of sb.querySelectorAll(".opt")) b.setAttribute("aria-pressed", String(F[b.dataset.f] === b.dataset.v));
  }};
  sb.addEventListener("click", (e) => {{
    const o = e.target.closest(".opt");
    if (o) {{
      F[o.dataset.f] = F[o.dataset.f] === o.dataset.v ? "" : o.dataset.v;
      const p = new URLSearchParams();
      for (const k in F) if (F[k]) p.set(k, F[k]);
      history.replaceState(null, "", location.pathname + (p.toString() ? `?${{p}}` : ""));
      go();
      return;
    }}
    const all = e.target.closest("[data-all]");
    if (all) {{ const g = all.closest(".sg"); g.classList.toggle("all"); all.textContent = g.classList.contains("all") ? "Fewer" : all.dataset.was || all.textContent; return; }}
    const f = e.target.closest(".filters");
    if (f) {{ sb.classList.toggle("open"); f.setAttribute("aria-expanded", String(sb.classList.contains("open"))); }}
  }});
  for (const b of sb.querySelectorAll("[data-all]")) b.dataset.was = b.textContent;
  box.addEventListener("input", go);
  go();
}})();
</script>
</body>
</html>
"""
    os.makedirs(os.path.join(site, st, "rules"), exist_ok=True)
    open(os.path.join(site, st, "rules", "index.html"), "w", encoding="utf-8").write(body)


RULE_HUB_CSS = """
.rbar.hub input { width: min(520px, 100%); }
.rplaces { list-style: none; margin: 4px 0 34px; padding: 0; max-width: 860px; border-top: 1px solid var(--rule); }
.rplaces li { border-bottom: 1px solid var(--rule); }
.rplaces a { display: flex; align-items: center; gap: 16px; padding: 13px 4px; text-decoration: none; color: var(--ink); }
.rplaces a:hover .pn { text-decoration: underline; }
.rplaces .pl { display: flex; align-items: baseline; flex-wrap: wrap; gap: 2px 16px; flex: 1; }
.rplaces .pn { font-size: 19px; font-weight: 700; color: var(--navy); min-width: 9em; }
.rplaces .pi { color: var(--ink-2); font-size: 15px; font-variant-numeric: tabular-nums; } .rplaces .pi b { color: var(--ink); font-weight: 400; font-size: 16px; }
.rplaces .go { color: var(--navy); font-weight: 700; font-size: 20px; }
@media (max-width: 760px) { .rplaces .pl { flex-direction: column; } }
.rhub h2 { font-size: 19px; margin: 0 0 10px; }
.rhits { list-style: none; margin: 0 0 30px; padding: 0; max-width: 820px; }
.rhits li { padding: 11px 0; border-bottom: 1px solid var(--rule); }
.rhits a { font-weight: 700; } .rhits .w { display: block; color: var(--ink-2); font-size: 14.5px; margin-top: 2px; }
.rmore { margin: 10px 0 0; font-weight: 600; }
"""


def rules_hub(site, op, shut):
    """/rules/, the rules' first page: a search across every place (/rules/all.json, read on the first word), the places
    with rules open, each its own page, the visitor's state first (abt:laststate), and the federal rules due soonest."""
    rows = []
    for st in RULE_PLACES:
        mine = [r for r in op if r["st"] == st]
        if not mine and not any(r["st"] == st for r in shut):
            continue
        nxt = next((_due(r) for r in mine if r.get("due")), "")
        rows.append(f'<li data-st="{st}"><a href="../{st}/rules/"><span class="pl"><span class="pn">{e(RULE_PLACES[st])}</span>'
                    f'<span class="pi"><b>{len(mine)} open</b>{f" &middot; next due {e(nxt)}" if nxt else ""}</span></span><span class="go" aria-hidden="true">&rsaquo;</span></a></li>')
    fed = [r for r in op if r["st"] == "us"]
    soon = (f'<section class="rsoon" id="rsoon"><h2>Federal rules due soonest</h2>'
            f'<ul class="rcards">{"".join(rule_card(r, on=rule_on(r, "../"), up="../") for r in fed[:4])}</ul>'
            + (f'<p class="rmore"><a href="../us/rules/">All {len(fed)} federal rules &rsaquo;</a></p>' if len(fed) > 4 else "") + "</section>") if fed else ""
    title = "Rules open for comment"
    names = [RULE_PLACES[st] for st in RULE_PLACES if any(r["st"] == st for r in op)]
    desc = "Proposed rules (regulations) that government agencies are taking public comments on, with deadlines and a way to comment: " + ", ".join(names) + "."
    body = HEAD.format(title=e(f"{title} · State Bill Tracker"), desc=e(desc),
                       meta=site_meta.tags(f"{title} · State Bill Tracker", desc, site_meta.root() + "rules/")
                       + changed_meta(*(rule_day(r) for r in op + shut)) + site_meta.analytics(),
                       css=css() + RULES_CSS + RULE_LIST_CSS + RULE_HUB_CSS) + f"""
<p class="crumbs"><a href="../">State Bill Tracker</a> / <a href="../issues/">Issues</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>
<div class="titlerow"><h1>{title}</h1></div>
<p class="lede rlede">Rules that government agencies have proposed. Anyone can comment before the deadline.</p>
{RULE_TIPS}
<div class="rhub">
<div class="rbar hub"><input id="rfind" type="search" placeholder="Find a rule" aria-label="Find a rule" autocomplete="off"><span class="cnt" id="rcnt" hidden></span></div>
<ul class="rhits" id="rhits" hidden></ul>
<div id="rrest">
<ul class="rplaces" id="rplaces">{"".join(rows)}</ul>
{soon}
</div>
<p class="rsrc">{"; ".join(("Federal rules from the Federal Register" if st == "us" else f"{e(RULE_PLACES[st])}&rsquo;s from its State Register")
                            for st in RULE_PLACES if any(r["st"] == st for r in op + shut))}. Each line on what a rule would do is from the agency&rsquo;s notice.</p>
</div>
</main>
{RULES_JS}
<script>
// The visitor's state first (the last state page they visited, abt:laststate), and the search: every open rule in every
// place (all.json: [place, document number, title, agency, deadline, line], read on the first word typed), the rules
// holding every word, as links to their own pages, in place of the places while words are in the box.
(() => {{
  const NAMES = {json.dumps(RULE_PLACES)};
  try {{ const st = localStorage.getItem("abt:laststate"), li = st && document.querySelector(`#rplaces li[data-st="${{st}}"]`); if (li && li.previousElementSibling) li.parentElement.prepend(li); }} catch (e) {{}}
  const box = document.getElementById("rfind"), hits = document.getElementById("rhits"), rest = document.getElementById("rrest"), cnt = document.getElementById("rcnt");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }}[c]));
  const mdy = (d) => new Date(`${{d}}T12:00`).toLocaleDateString("en-US", {{ month: "short", day: "numeric" }});
  let ALL = null, loading = null;
  const go = async () => {{
    const ws = box.value.toLowerCase().trim().split(/\\s+/).filter(Boolean);
    rest.hidden = ws.length > 0; hits.hidden = cnt.hidden = !ws.length;
    if (!ws.length) return;
    if (!ALL) {{ loading ||= fetch("all.json").then((r) => (r.ok ? r.json() : [])).catch(() => []); ALL = await loading; }}
    const got = ALL.filter((r) => {{ const t = `${{r[2]}} ${{r[3]}} ${{r[5]}} ${{NAMES[r[0]] || ""}} ${{r[1]}}`.toLowerCase(); return ws.every((w) => t.includes(w)); }});
    cnt.textContent = got.length ? `${{got.length}} rule${{got.length === 1 ? "" : "s"}}, due soonest first` : "";
    hits.innerHTML = got.length ? got.slice(0, 40).map((r) => `<li><a href="../${{esc(r[0])}}/rules/${{encodeURIComponent(r[1])}}/">${{esc(r[2])}}</a>`
      + `<span class="w">${{esc(NAMES[r[0]] || "")}} &middot; ${{esc(r[3])}}${{r[4] ? ` &middot; Comments due ${{mdy(r[4])}}` : ""}}</span></li>`).join("")
      + (got.length > 40 ? `<li class="w">${{got.length - 40}} more: add a word</li>` : "") : `<li>No rule matches.</li>`;
  }};
  box.addEventListener("input", go);
  if (box.value) go();
}})();
</script>
</body>
</html>
"""
    open(os.path.join(site, "rules", "index.html"), "w", encoding="utf-8").write(body)


FOLLOW_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "issuefollow.css")).read()


# Each city's state, for the cities' list on an issue's page: with a state chosen, only its cities show (2026-12-30, the
# owner: Chicago, New York City and Seattle under New Jersey's bills). A new city goes here too (KeyError otherwise).
CITY_STATE = {"chi": "il", "mke": "wi", "nyc": "ny", "sea": "wa"}


def city_blocks(iid, cities, span):
    """The cities' bills on the issue (2026-12-21, the owner): a list of their own after the states', every year, never
    in the states' map, counts, table or filters (section.city, not section.st, which the page's scripts count). Each
    city's heading links to its own page; its bills open in place like the states' (issueopen.js reads the heading's
    id for the city's name)."""
    by = year_view(iid, cities, *span)[0]
    secs = []
    for st in sorted(by, key=lambda s: cities[s]["name"]):
        n, laws, mine = by[st]
        if not n:
            continue
        name = cities[st]["name"]
        secs.append(f'<section class="city" data-name="{e(name.lower())}" data-in="{CITY_STATE[st]}"><h3 id="{st}"><a href="../../{st}/">{e(name)}</a> '
                    f'<span class="note">({n} bill{"" if n == 1 else "s"}{f", {laws} became law" if laws else ""})</span></h3>'
                    f'<ul class="bills">{bill_items(iid, st, mine)}</ul></section>')
    if not secs:
        return ""
    return ('<div id="citybox"><h2 id="cities">Cities</h2><p class="note">City councils&rsquo; bills on this issue, every year we have. '
            'Not in the states&rsquo; counts or map above.</p>' + "".join(secs) + "</div>")


def by_entry(v, light=False):
    """summary.json's count for a state: [bills, laws], then its bills by sponsors' party, D, B, R (the rest have none);
    with light (All years), then those of its bills from the older records by party, D, B, R, none (the chart stripes
    their part of the bar; a single year's are all or none of a state's: summary.json's "lightst"). Trailing zeros left
    off."""
    out = [v[0], v[1], *split(v[2])[:3]]
    if light:
        out += split([r for r in v[2] if r[0].get("light")])
    while len(out) > 2 and not out[-1]:
        out.pop()
    return out


def panel_row(iid, st, f, b):
    """A bill's line in the front page's panel (bills.json): [number, title, why, stage, link, kind, number for the star
    ("" for an older record's bill: no page here, so no watchlist), session, last action's day, sponsors' party, the
    years it counts in as [first, last] (as year_view(): from its introduction through its last action in its session),
    the year it became law (0), status words, 1 if on the issue through one of its sections, and 1 if from the older
    records (titles and short summaries only; left off otherwise)]."""
    intro = b[7] if len(b) > 7 else f["session"]
    last = min(int((b[5] or "0")[:4] or 0), f["session"] + (f.get("years") or 1) - 1)
    law = b[8] if len(b) > 8 else ""
    return [shown(b[2], b[10] if len(b) > 10 else (), st), b[3], (b[9].get(iid) if len(b) > 9 else "") or "", b[4],
            site_link(link(f, b, iid if is_part(iid, b) else None)), b[6],
            "" if f.get("light") else b[2], f["session"], b[5], party(b), [intro, max(intro, last)], int(law[:4] or 0),
            stage_text(b), int(is_part(iid, b))] + ([1] if f.get("light") else [])


# The issues index (/issues/) and each place's issues (/<st>/issues/, "Virginia bills by issue"; 2026-12-30, the owner):
# a place menu, a year picker (the years most states have in full, each a place met in, and All years) and the issues by
# group, each with its bills and laws that year (the index: and the states with any), linked to the issue's page at that
# year. The year the page opens on is drawn here, for search engines and readers without scripts; BY_ISSUE_JS redraws
# the same for another year (#2025, #all). An issue with none that year is on a quiet line under its group.
def by_issue_data(summary, st, name, years, thin_years, default, opened, pages_of):
    shown = [y for y in years if y not in thin_years]
    if st:
        ys = [str(y) for y in shown if st in opened.get(str(y), ()) or any((s["y"].get(str(y), {}).get("by", {}).get(st) or [0, 0])[:2] != [0, 0] for s in summary)]
        met = [int(y) for y, sts in opened.items() if y != "all" and st in sts]
        first = min(met) if met else (int(ys[0]) if ys else default)
    else:
        ys, first = [str(y) for y in shown], years[0]
    past = [y for y in ys if int(y) <= default]
    start = str(default) if str(default) in ys else (past[-1] if past else (ys[0] if ys else "all"))
    ys.append("all")
    # (The sentence names issues in full, lowercased but for names like PFAS and Medicaid's: "voting and elections (58)".)
    low = lambda x: x["name"] if x["name"][1:2].isupper() or x["id"] in ("medicaidwork", "popularvote") else x["name"][:1].lower() + x["name"][1:]
    order = {g: k for k, g in enumerate(issues.GROUPS)}
    items = []
    for x in sorted(summary, key=lambda x: (order.get(x["group"], len(order)), x["name"].lower())):
        c = {}
        for y in ys:
            v = x["y"].get(y) or {}
            if st:
                b = (v.get("by", {}).get(st) or [0, 0])[:2]
                if b != [0, 0]:
                    c[y] = b
            elif v.get("bills") or v.get("laws"):
                c[y] = [v.get("bills", 0), v.get("laws", 0), v.get("states", 0)]
        items.append({"id": x["id"], "name": x["name"], "g": x["group"] if x["group"] in order else "Other", "s": low(x),
                      "q": f'{x["name"]} {SHORT.get(x["id"], "")}'.lower(), "p": 1 if not st or st in pages_of.get(x["id"], ()) else 0, "c": c})
    bills = "bills in Congress" if st == "us" else f"{name} bills"
    return {"st": st, "name": name, "bills": bills, "years": ys, "start": start, "now": str(default), "first": first,
            "groups": [g for g in [*issues.GROUPS, "Other"] if any(i["g"] == g for i in items)], "issues": items}


def by_issue_href(d, i, y):
    return (f'/issues/{i["id"]}/{d["st"]}/' if d["st"] and i["p"] else f'/issues/{i["id"]}/') + ("#all" if y == "all" else f"#all-{y}")


def by_issue_rules(d, st):
    """A place whose rules the site reads (RULE_PLACES): each issue's rules open for comment, the place's and federal ones
    as the issue's page for the place counts them (rules_link()), a column after Laws on its issues page (2026-12-31, the
    owner: "On the Issues page, should bills and rules be linked?"). Open now, whatever the year shown."""
    if st not in RULE_PLACES or not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", st, "rules.json")):
        return
    d["rules"] = {i["id"]: k for i in d["issues"] if (k := sum(1 for r in rules_for(i["id"]) if r["st"] in ("us", st)))}
    tip = "Federal agencies&rsquo; rules open for comment now" if st == "us" else f"Rules open for comment now: {e(d['name'])}&rsquo;s agencies&rsquo; and federal ones"
    d["rulesHead"] = '<span class="r">' + iterm("Rules", html.unescape(tip)) + "</span>"


def by_issue_tiles(d, y):
    """The groups' tiles for year y (BY_ISSUE_JS's tiles() draws the same)."""
    out, yr, nat = [], "any year" if y == "all" else y, not d["st"]
    rules = d.get("rules")  # (a place whose rules the site reads: its rules open for comment on each issue, by_issue_rules())
    for g in d["groups"]:
        xs = [i for i in d["issues"] if i["g"] == g]
        has = [i for i in xs if y in i["c"]]
        none = [i for i in xs if y not in i["c"]]
        def row(i):
            b, l, *n = i["c"][y]
            k = rules.get(i["id"], 0) if rules is not None else None
            return (f'<li data-q="{e(i["q"])}"><a href="{by_issue_href(d, i, y)}"><span class="n">{e(i["name"])}</span><span class="b">{b:,}</span>'
                    + (f'<span class="s">{n[0]}</span>' if nat else "") + f'<span class="l{"" if l else " z"}">{f"{l:,}" if l else "&ndash;"}</span>'
                    + ("" if k is None else f'<span class="r{"" if k else " z"}">{k if k else "&ndash;"}</span>') + '</a></li>')
        out.append(f'<section><div class="th"><h2>{e(g)}</h2><span class="b">Bills</span>{"<span class=s>States</span>" if nat else ""}<span class="l">Laws</span>{d.get("rulesHead", "")}</div>'
                   + (f'<ul class="ilist">{"".join(row(i) for i in has)}</ul>' if has else "")
                   + (f'<p class="quiet">None in {yr}: ' + "".join(f'<a href="{by_issue_href(d, i, y)}" data-q="{e(i["q"])}">{e(i["name"])}</a>' for i in none) + "</p>" if none else "")
                   + "</section>")
    return "".join(out)


def by_issue_sentence(d, y):
    """A place's sentence for year y: its three issues with the most bills and two with the most laws (BY_ISSUE_JS's
    sentence() says the same)."""
    c = lambda i, k: i["c"].get(y, [0, 0])[k]
    top = lambda k, m: sorted([i for i in d["issues"] if c(i, k)], key=lambda i: (-c(i, k), i["name"].lower()))[:m]
    def named(xs, k):
        w = [f'{i["s"]} ({c(i, k):,})' for i in xs]
        return ", ".join(w[:-1]) + " and " + w[-1] if len(w) > 1 else w[0]
    bs, ls = top(0, 3), top(1, 2)
    if not bs:
        return f'No {d["bills"]} on these issues {"yet" if y == "all" else "in " + y}.'
    when = (f'Since {d["first"]}, the most {d["bills"]} were on' if y == "all" else f'Of the {d["bills"]} prefiled for {y}, the most are on' if int(y) > int(d["now"])
            else f'In {y}, the most {d["bills"]} were on' if int(y) < int(d["now"]) else f'In {y}, the most {d["bills"]} are on')
    return f"{when} {named(bs, 0)}." + (f" The most became law on {named(ls, 1)}." if ls else "")


def by_issue_body(d, names):
    """The place menu, year picker and Find box, then the tiles."""
    order = sorted([k for k in names if k != "us"], key=lambda k: names[k]) + (["us"] if "us" in names else [])
    menu = ('<label class="place"><select id="place" aria-label="State" autocomplete="off">'
            + f'<option value=""{"" if d["st"] else " selected"}>Every state</option>'
            + "".join(f'<option value="{k}"{" selected" if k == d["st"] else ""}>{e(names[k])}</option>' for k in order) + "</select></label>")
    label = lambda y: "All years" if y == "all" else f'{y}<span class="pf"> (prefiled)</span>' if int(y) > int(d["now"]) else y
    btns = "".join(f'<button type="button" data-y="{y}" aria-pressed="{str(y == d["start"]).lower()}">{label(y)}</button>' for y in d["years"])
    return (f'<script>document.documentElement.classList.add("js")</script>\n'
            f'<div class="stools">{menu}<div class="yrs" role="group" aria-label="Year">{btns}</div>'
            '<input id="find" type="search" placeholder="Find an issue" aria-label="Find an issue" autocomplete="off"></div>\n'
            '<p class="inone" id="none" hidden>No issue by that name.</p>\n'
            f'<div class="groups{"" if d["st"] else " nat"}{" wr" if d.get("rules") is not None else ""}" id="sg">{by_issue_tiles(d, d["start"])}</div>')


def by_issue_script(d):
    return ('<script id="sdata" type="application/json">' + json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            + "</script>\n" + BY_ISSUE_JS)


def by_issue_page(d, names, site=None):
    st, name = d["st"], d["name"]
    h1 = "Bills in Congress by issue" if st == "us" else f"{name} bills by issue"
    said = by_issue_sentence(d, d["start"])
    desc = f'{said} Each issue&rsquo;s bills and laws, year by year since {d["first"]}.'.replace("&rsquo;", "\u2019")
    meta = site_meta.tags(f"{h1} · State Bill Tracker", desc, site_meta.root() + f"{st}/issues/", image=site_meta.root() + f"cards/{st}.png",
                          alt=f"{name} · State Bill Tracker") + crumbs_ld(st, name, ("Issues", f"{st}/issues/")) + site_meta.analytics()
    # (Its header is the state's, Issues the tab shown: 2026-12-31, the owner. Where the state's page isn't built, the way back.)
    crumbs = (f'<p class="crumbs"><a href="/">State Bill Tracker</a> / <a href="/issues/">Issues</a> / <a href="/{st}/">{e(name)}</a>'
              '<span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>')
    return HEAD.format(title=e(f"{h1} · State Bill Tracker"), desc=e(desc), css=css(), meta=meta) + f"""
{place_mast(site, st, "issues", name) if site else crumbs}
<h1>{e(h1)}</h1>
<p class="lede" id="slede">{e(said)}</p>
{by_issue_body(d, names)}
<footer><a href="/about/">About</a> &middot; <a href="{site_meta.SUPPORT}">Support this site</a></footer>
</main>
{by_issue_script(d)}
</body>
</html>
"""


BY_ISSUE_JS = """<script>
// The place menu, the year picker and Find an issue (issues_site.py's by_issue_page(): the page as built shows the year it
// opens on; tiles() and sentence() draw the same as by_issue_tiles() and by_issue_sentence() for another).
(() => {
  const D = JSON.parse(document.getElementById("sdata").textContent);
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const n = (x) => x.toLocaleString("en-US");
  const and = (w) => (w.length > 1 ? w.slice(0, -1).join(", ") + " and " + w[w.length - 1] : w[0] || "");
  const href = (i, y) => (D.st && i.p ? `/issues/${i.id}/${D.st}/` : `/issues/${i.id}/`) + (y === "all" ? "#all" : `#all-${y}`);
  function tiles(y) {
    const yr = y === "all" ? "any year" : y;
    return D.groups.map((g) => {
      const xs = D.issues.filter((i) => i.g === g), has = xs.filter((i) => i.c[y]), none = xs.filter((i) => !i.c[y]);
      const row = (i) => {
        const [b, l, s] = i.c[y];
        const k = D.rules ? D.rules[i.id] || 0 : null;
        return `<li data-q="${esc(i.q)}"><a href="${href(i, y)}"><span class="n">${esc(i.name)}</span><span class="b">${n(b)}</span>`
          + (D.st ? "" : `<span class="s">${s}</span>`) + `<span class="l${l ? "" : " z"}">${l ? n(l) : "&ndash;"}</span>`
          + (k === null ? "" : `<span class="r${k ? "" : " z"}">${k || "&ndash;"}</span>`) + `</a></li>`;
      };
      return `<section><div class="th"><h2>${esc(g)}</h2><span class="b">Bills</span>${D.st ? "" : "<span class=s>States</span>"}<span class="l">Laws</span>${D.rulesHead || ""}</div>`
        + (has.length ? `<ul class="ilist">${has.map(row).join("")}</ul>` : "")
        + (none.length ? `<p class="quiet">None in ${yr}: ` + none.map((i) => `<a href="${href(i, y)}" data-q="${esc(i.q)}">${esc(i.name)}</a>`).join("") + "</p>" : "")
        + "</section>";
    }).join("");
  }
  function sentence(y) {
    const c = (i, k) => (i.c[y] || [0, 0])[k];
    const top = (k, m) => D.issues.filter((i) => c(i, k)).sort((a, b) => c(b, k) - c(a, k) || a.name.toLowerCase().localeCompare(b.name.toLowerCase())).slice(0, m);
    const named = (xs, k) => and(xs.map((i) => `${esc(i.s)} (${n(c(i, k))})`));
    const bs = top(0, 3), ls = top(1, 2);
    if (!bs.length) return `No ${esc(D.bills)} on these issues ${y === "all" ? "yet" : "in " + y}.`;
    const when = y === "all" ? `Since ${D.first}, the most ${esc(D.bills)} were on` : +y > +D.now ? `Of the ${esc(D.bills)} prefiled for ${y}, the most are on`
      : +y < +D.now ? `In ${y}, the most ${esc(D.bills)} were on` : `In ${y}, the most ${esc(D.bills)} are on`;
    return `${when} ${named(bs, 0)}.` + (ls.length ? ` The most became law on ${named(ls, 1)}.` : "");
  }
  // Find an issue: the rows and quiet names holding every word typed; a group with none left is hidden.
  function narrow() {
    const words = $("find").value.toLowerCase().trim().split(/ +/).filter(Boolean);
    let any = false;
    for (const sec of document.querySelectorAll("#sg section")) {
      let shown = 0;
      for (const el of sec.querySelectorAll("[data-q]")) {
        const ok = words.every((w) => el.dataset.q.includes(w));
        (el.closest("li") || el).hidden = !ok;
        shown += ok;
      }
      const q = sec.querySelector(".quiet");
      if (q) q.hidden = !q.querySelector("a:not([hidden])");
      sec.hidden = !shown;
      any ||= shown > 0;
    }
    $("none").hidden = any;
  }
  function draw(y) {
    $("sg").innerHTML = tiles(y);
    if (D.st) $("slede").innerHTML = sentence(y);
    for (const b of document.querySelectorAll(".yrs button")) b.setAttribute("aria-pressed", String(b.dataset.y === y));
    narrow();
  }
  const pick = () => { const h = location.hash.slice(1); return D.years.includes(h) ? h : D.start; };
  document.querySelector(".yrs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-y]");
    if (!b) return;
    history.replaceState(null, "", b.dataset.y === D.start ? location.pathname + location.search : "#" + b.dataset.y);
    draw(b.dataset.y);
  });
  $("place").addEventListener("change", (e) => { location.href = (e.target.value ? `/${e.target.value}/issues/` : "/issues/") + location.hash; });
  $("find").addEventListener("input", narrow);
  addEventListener("hashchange", () => draw(pick()));
  // (A year in the address, or a browser that keeps the box's text after Back.)
  if (pick() !== D.start) draw(pick()); else if ($("find").value) narrow();
})();
</script>"""


def main(site):
    from datetime import date
    states, congress, cities = load(site), load(site, congress=True), load(site, cities=True)
    if not states:
        print("issues: no state has data/issues_<session>.json; not built")
        return
    # (The check for docs/data-traps.md's "A carried-over bill listed twice": none left with one history in two sessions.)
    for st, d in {**states, **cities}.items():
        for f, g in zip(d["files"], d["files"][1:]):
            same = {(b[2], b[3], b[5]) for b in f["bills"]} & {(b[2], b[3], b[5]) for b in g["bills"]}
            if same:
                print(f"issues: LOOK {st}: {len(same)} bills listed in both {f['session']} and {g['session']} (e.g. {sorted(same)[0][0]}): carried_once()")
    default = date.today().year
    upcoming_years = {f["session"] for d in states.values() for f in d["files"] if f.get("upcoming")}
    have = lambda y: sum(1 for d in states.values() if any(covers(f, y) for f in d["files"]))
    # Every year from EARLIEST (2015) that any state has data for, through this year, and next year once any state lists
    # prefiled bills: one range (2026-11-29, the owner), "All years" (the issue's main page) or one year at a time.
    years = [y for y in range(EARLIEST, default + 1) if have(y)] + ([default + 1] if default + 1 in upcoming_years else [])
    # The years most states have only from the older records (the light history: titles and short summaries, from fewer
    # states): before the first year nearly all states (90%) have in full. The chart stripes those records' bills.
    full = lambda y: sum(1 for d in states.values() if any(covers(f, y) and not f.get("light") for f in d["files"]))
    first = default - 1
    while full(first - 1) >= 0.9 * len(states):
        first -= 1
    thin_years = [y for y in years if y < first]
    # ({year: [states with data, those of them with only the older records]}: the front page's panel says so for one of
    # those years; "lightst" names the latter, whose chart bars are striped.)
    light_of = lambda y: sorted(st for st, d in states.items() if any(covers(f, y) for f in d["files"])
                                and not any(covers(f, y) and not f.get("light") for f in d["files"]))
    cover = {str(y): [have(y), len(light_of(y))] for y in years if y <= default}
    lightst = {str(y): light_of(y) for y in years if y <= default and light_of(y)}
    # The states with fewer years than that ("All years": the panel's note and each tile's tip).
    spans = year_spans(states, years, default)
    os.makedirs(os.path.join(site, "issues"), exist_ok=True)
    summary, opened, thin_y, feed_n, state_pages, rules_n, pages_of = [], {}, {}, 0, 0, 0, {}
    # The legislatures that met each year but whose data for it isn't on the site (the front page's map marks them "no
    # data", apart from "no session").
    nodata = {str(y): sorted(no_data(states, y)) for y in years if y <= default}
    for issue in issues.ISSUES:
        iid = issue["id"]
        os.makedirs(os.path.join(site, "issues", iid), exist_ok=True)
        per_year, parts = {}, {}
        # The issue's feeds (feed.xml, and by-state.txt for the per-state ones) and the pages' box offering them.
        fed = feeds(site, issue, states, congress)
        write_recent(site, issue, states, congress)
        write_light(site, iid, {**states, **congress})
        rules_n += write_rules(site, issue)
        feed_n += sum(1 for st, n in fed.items() if n and st != "us")
        fbox = feed_box(iid, {**{st: d["name"] for st, d in states.items()}, **{st: d["name"] for st, d in congress.items()}})
        for y in years:
            by, open_, _ = year_view(iid, states, y)
            # Congress: its own entries, apart from the states' totals ("N bills in M states" leaves it out).
            us_by, us_open, _ = year_view(iid, congress, y) if congress else ({}, set(), {})
            # The cities (New York City, Chicago) for the front page's map and chart (2026-12-22, the owner: pointing at a
            # city should show it): in the totals, as D.C. is, but not counted as states.
            c_by, c_open, _ = year_view(iid, cities, y) if cities else ({}, set(), {})
            # The bills on the issue through one of their sections, with what the section does: parts.json, read by the
            # bill-link Function (lists_pages/bill_worker.js: a shared /us/bill/HR1?issue=vouchers previews the section)
            # and the state's page (the box at the top of the bill's card: tracker.html's issueBox()).
            for st, (_, _, rows) in {**by, **us_by, **c_by}.items():
                for f, b, _, _ in rows:
                    if is_part(iid, b):
                        parts[f"{f['state']}:{f['session']}:{re.sub(r'(?<=\d)[A-Z]$', '', b[2])}"] = (b[9].get(iid) if len(b) > 9 else "") or ""
            # (No page per year since 2026-12-05: the issue's page shows one year in All years, #all-2025, and
            # _redirects (build_site.sh) sends the old addresses there; Cloudflare Pages takes 20,000 files.)
            info = {"bills": sum(v[0] for v in {**by, **c_by}.values()), "states": sum(1 for v in by.values() if v[0]),
                    "laws": sum(v[1] for v in {**by, **c_by}.values()), "by": {st: by_entry(v) for st, v in {**by, **c_by}.items()},
                    "far": far_of({**by, **us_by, **c_by})}
            if us_by:
                info["by"]["us"] = by_entry(us_by["us"])
            per_year[str(y)] = info
            opened[str(y)] = sorted(open_ | us_open | c_open)
        # "All years": every year above, each bill once: the issue's main page.
        # (Its list of every bill by state is list.html, read by the page once open: 2026-12-13, the biggest pages were
        # 21 MB, past the 15 MB a search engine reads of a page.)
        page, info, open_, listing = issue_page(issue, states, "all", years, default, False, congress, thin_years, spans, fbox, lazy=True, cities=cities)
        open(os.path.join(site, "issues", iid, "index.html"), "w", encoding="utf-8").write(page)
        open(os.path.join(site, "issues", iid, "list.html"), "w", encoding="utf-8").write(listing)
        # (all.html, "All years" until 2026-11-29, and the years' pages, <year>.html, until 2026-12-05: _redirects sends
        # their addresses to this page, build_site.sh.)
        all_by, _, _ = year_view(iid, states, years[0], years[-1])
        us_by = year_view(iid, congress, years[0], years[-1])[0] if congress else {}
        c_by = year_view(iid, cities, years[0], years[-1])[0] if cities else {}
        # Each state's own page on the issue, /issues/<id>/<st>/ (Congress's, us/), for the places with bills on it
        # (2026-12-13, the owner: a search for "New York bills on sexual assault" finds a page about just that).
        all_names = {**{st: d["name"] for st, d in states.items()}, **({"us": "Congress"} if congress else {})}
        with_bills = {st for st, v in {**all_by, **us_by}.items() if v[0] or v[1]}
        for st in sorted(with_bills):
            sub = {st: states[st]} if st != "us" else {}
            spage = issue_page(issue, sub, "all", years, default, False, congress if st == "us" else None, thin_years,
                               {st: spans[st]} if st in spans else {}, "", one=st, all_names=all_names, one_with=with_bills, site=site)[0]
            os.makedirs(os.path.join(site, "issues", iid, st), exist_ok=True)
            open(os.path.join(site, "issues", iid, st, "index.html"), "w", encoding="utf-8").write(spage)
        state_pages += len(with_bills)
        pages_of[iid] = with_bills
        if us_by:
            info["by"]["us"] = by_entry(us_by["us"], True)
            info["far"].update(far_of(us_by))
        # (The cities, as in each year above: the front page's, not the issue page's own counts, which leave them out.)
        info = {**info, "by": dict(info["by"]), "far": dict(info["far"])}
        for st, v in c_by.items():
            info["by"][st] = by_entry(v, True)
            info["bills"] += v[0]
            info["laws"] += v[1]
        info["far"].update(far_of(c_by))
        per_year["all"] = info
        opened["all"] = sorted(open_ | set(us_by) | {st for st, v in c_by.items() if v[0]})
        # The front page map's panel (home.html): each state's bills, one line each, laws first, then the furthest along,
        # then the latest action; each bill once, with the years it counts in (2026-11-29: one list for every year, rather
        # than one per year, which repeated a two-year session's bills).
        panel = {st: [panel_row(iid, st, f, b) for f, b, _, _ in sorted(sorted(rows, key=lambda x: x[1][5], reverse=True),
                                                                          key=lambda x: (x[1][4] != 5, -x[1][4]))]
                 for st, (n, laws, rows) in {**all_by, **us_by, **c_by}.items()}
        json.dump(panel, open(os.path.join(site, "issues", iid, "bills.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        json.dump({"short": SHORT.get(iid, issue["name"]), "name": issue["name"], "bills": parts},
                  open(os.path.join(site, "issues", iid, "parts.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        # (The front page carries summary.json: All years and the recent years' counts. The older years' one at a time
        # are in summary-early.json, which it fetches when one of them is chosen: about 35 KB gzipped, which the front
        # page would otherwise carry for every visitor.)
        summary.append({"id": iid, "name": issue["name"], "group": issue.get("group", ""),
                        "short": SHORT.get(iid, issue["name"]), "miss": miss_words(iid), "y": {k: v for k, v in per_year.items() if k == "all" or int(k) not in thin_years}})
        thin_y[iid] = {k: v for k, v in per_year.items() if k != "all" and int(k) in thin_years}
    # The issues by group (issues.GROUPS), each with its counts in a year picked (by_issue_page(); the national index's
    # names only, with this year's counts on hover, 2026-12-03 to 2026-12-30).
    all_names = {**{st: d["name"] for st, d in states.items()}, **({"us": "Congress"} if congress else {})}
    nat = by_issue_data(summary, None, "", years, thin_years, default, opened, pages_of)
    lede = "Bills on the same issue in every state, and which ones became law."
    # (A sentence of counts for search engines only, 2026-11-28; off the page since 2026-12-03, the owner: "terrible".)
    top_b = sorted(summary, key=lambda s: -s["y"][str(default)]["bills"])[:3]
    top_l = sorted(summary, key=lambda s: -s["y"][str(default)]["laws"])[:3]
    idx_facts = (f"{len(summary)} issues, from data centers to school meals. The most bills in {default}: "
                 + ", ".join(f"{s['name'].lower() if s['name'][1:2].islower() else s['name']} ({s['y'][str(default)]['bills']:,})" for s in top_b)
                 + "; the most new laws: "
                 + ", ".join(f"{s['name'].lower() if s['name'][1:2].islower() else s['name']} ({s['y'][str(default)]['laws']:,})" for s in top_l) + ".")
    index = HEAD.format(title=f"Issues across the states: bills on {len(summary)} subjects in every state · State Bill Tracker",
                        desc=e(f"{lede} {idx_facts}"), css=css(),
                        meta=site_meta.tags("Issues across the states · State Bill Tracker", f"{lede} {idx_facts}", site_meta.root() + "issues/") + site_meta.analytics()) + f"""
<p class="crumbs"><a href="../">State Bill Tracker</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>
<h1>Issues across the states</h1>
<p class="lede">{e(lede).replace("the same issue", iterm("the same issue", "Found by words in bills' titles and summaries. Congress is on each issue's page."), 1)}{f' <a class="nw" href="../rules/">{len(_load_rules()[0])} rule{"" if len(_load_rules()[0]) == 1 else "s"} open for comment &rsaquo;</a>' if _load_rules()[0] else ""}</p>
{by_issue_body(nat, all_names)}
<footer><a href="/about/">About</a> &middot; <a href="{site_meta.SUPPORT}">Support this site</a></footer>
</main>
{by_issue_script(nat)}
</body>
</html>
"""
    open(os.path.join(site, "issues", "index.html"), "w", encoding="utf-8").write(index)
    # Each place's issues, /<st>/issues/ ("Virginia bills by issue": 2026-12-30, the owner), beside its bills' index.
    places = [st for st in all_names if os.path.isdir(os.path.join(site, st))]
    for st in places:
        d = by_issue_data(summary, st, all_names[st], years, thin_years, default, opened, pages_of)
        by_issue_rules(d, st)
        os.makedirs(os.path.join(site, st, "issues"), exist_ok=True)
        open(os.path.join(site, st, "issues", "index.html"), "w", encoding="utf-8").write(by_issue_page(d, all_names, site))
    write_all_rules(site)
    json.dump({"years": years, "thin": thin_years, "cover": cover, "lightst": lightst, "spans": spans, "states": len(states),
               "default": default, "open": opened, "nodata": nodata, "groups": issues.GROUPS, "issues": summary},
              open(os.path.join(site, "issues", "summary.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(thin_y, open(os.path.join(site, "issues", "summary-early.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    # (Each issue's bills and states in the year the issue pages open on, for a bill's "Issue: Artificial intelligence ·
    # 887 bills in 46 states ›" (tracker.html's topicLine(); 2026-12-19, the owner): a small file, not summary.json.)
    json.dump({"year": default, "n": {s["id"]: [s["y"][str(default)]["bills"], s["y"][str(default)]["states"]] for s in summary
                                      if s["y"].get(str(default), {}).get("bills")}},
              open(os.path.join(site, "issues", "counts.json"), "w"), separators=(",", ":"))
    print("issues:", ", ".join(f"{s['name']} {s['y'][str(default)]['bills']}" for s in summary), "; years", years,
          "; fewer states and titles only:", ", ".join(f"{y} ({cover[str(y)][0]} states, {cover[str(y)][1]} light)" for y in thin_years),
          f"; {len(spans)} states with fewer years; {state_pages} state pages; {len(places)} places' issues pages; feeds: {len(summary)} national, {feed_n} issue-state pairs with bills (made on request); {rules_n} rules open for comment on issue pages")


if __name__ == "__main__":
    main(sys.argv[1])

# Online testimony, comment and position systems by state (2026-12-02)

From a review of other legislation trackers (2026-12-02). Each row was checked against the source named, except where
marked. For the action panel: a link to the state's official form at the committee step, shown while a hearing is posted,
with a tip saying what it involves (the owner: speaking is intimidating; most people only register a position or send
written comments). Most systems open when the hearing is posted and close at or near it.

| State | What | URL pattern | Source |
|---|---|---|---|
| WA | (a) Comment on a bill to your legislators (support/oppose/neutral). (b) Committee Sign In: testify, written testimony, or state a position without testifying; opens when the hearing is posted, sign-in closes 1 h before; written until 24 h after the start | (a) https://app.leg.wa.gov/pbc/bill/{number} (b) https://app.leg.wa.gov/csi/House, /csi/Senate, /csi/Joint | app.leg.wa.gov/pbc/bill/1090; leg.wa.gov how-to-testify |
| OR | Written testimony on bills with a hearing, until 48 h after the meeting starts; posted publicly | https://olis.oregonlegislature.gov/liz/{2025R1}/Testimony/{committee code} | olis …/Testimony/HRULES |
| IL | Witness slip (proponent/opponent/no position) from the hearing page; account optional; new slip per hearing | https://ilga.gov/House/hearings/details/{committeeId}/{hearingId} ("Create Witness Slip"); my.ilga.gov | ilga.gov example; my.ilga.gov FAQ |
| TX House | Public comment on agenda items until the hearing adjourns; compiled and posted | https://comments.house.texas.gov/home?c={committee code, e.g. c490} (in each hearing notice) | capitol.texas.gov hearing notice |
| TX Senate | Witness registration (For/Against/On); no online written form found | — | witness lists |
| CO | Written testimony and remote sign-up once scheduled, until the committee acts | https://leg.colorado.gov/testimony | CCI 2026 guide; Senate participation page |
| CT | Written testimony by hearing and bill, per committee; posted publicly | https://cga.ct.gov/aspx/CGATestimonySub/CGAtestimonysubmission.aspx?comm_code={code} | form |
| HI | Online testimony (account) | https://www.capitol.hawaii.gov/submittestimony | PAR guide 2026 |
| NE | (a) Comments for the hearing record once set, until 8 a.m. Central hearing day; (b) ongoing comments (not the record) | https://nebraskalegislature.gov/bills/add_statement.php (from the bill page) | committees/public-input.php |
| ME | Written testimony by hearing, committee, bill | https://legislature.maine.gov/testimony | House guide |
| NH House | Online sign-in (support/oppose) and written testimony per hearing (170,000+ sign-ins in 2025); Senate has its own remote sign-in | https://gc.nh.gov/house/committees/remotetestimony/ | submitted list; Citizens Count |
| MD | Witness sign-up and written testimony (PDF) via MyMGA, 10 a.m.–6 p.m. two business days before (House 2026) | https://mgaleg.maryland.gov/mgawebsite/Legislation/WitnessSignup/{BILL}?ys={2025RS} | example; 2026 House guidelines |
| VA House | Written comments per committee and bill, published; Senate by email (Committeeoperations@senate.virginia.gov) | https://hodspeak.house.virginia.gov/committees/{H11}/bill_feedback | form; VGA guide |
| CA | Advocates Portal position letters (account); Senate committees want them 7 days before | https://calegislation.lc.ca.gov/Advocates | Senate Judiciary policy |
| AZ | Request to Speak (for/against/neutral); account enabled in person at the Capitol | https://apps.azleg.gov/RequestToSpeak/ | FAQ; ACLU AZ |
| NV | NELIS Opinion Poll on each bill (account); public tallies | bill Overview on NELIS; https://www.leg.state.nv.us/assembly/opinionpoll/ | opinion poll; report |
| NY Senate | Aye/nay and comments on each Senate bill page (account) | https://www.nysenate.gov/legislation/bills/{year}/{S1234} | example |
| IA | Public comments on subcommittee meetings (published) | https://www.legis.iowa.gov/committees/subcommitteePublicComments | page |
| MI House | Written testimony for agenda items until 11:59 p.m. meeting day; Senate by email | https://house.mi.gov/SubmitTestimony | form; Senate how-to |
| MO | House electronic witness form; Senate witness registration | https://house.mo.gov/WitnessTestimonyFAQ.aspx; https://www.senate.mo.gov/senatewitnesssystem/ | FAQ; guide |
| MT | Participation portal: remote testimony sign-up, written comment, messages to a committee or up to 5 legislators | https://legmt.gov/participate | page |
| ND | Submit testimony from the bill's Hearings tab; posted at …/bill-testimony/bt{num}.html | ndlegis.gov bill page Hearings tab | example |
| SD | Required online registration to testify per agenda item; written by committee email 24 h ahead | https://sdlegislature.gov/Testify/{meetingId} | example; SDPB 2026 |
| ID | Remote and written testimony registration on each committee's tab (Idaho residents) | https://legislature.idaho.gov/sessioninfo/{year}/standingcommittees/{CODE}/ | remote-testimony |
| WY | Online Hotline: support/oppose and a short comment to chosen legislators (in session) | https://wyoleg.gov/postComments/OnLineHotline.aspx | hotline |
| AK | Public Opinion Message (50 words) to legislators, in session | https://www.akleg.gov/poms; https://akleg.gov/pages/testify.php | POM; testify |
| KY | Online request to testify (exact path unconfirmed) | apps.legislature.ky.gov | press |
| IN | Online appearance form at hearings (per press) | cap.iga.in.gov/standing_appearance_form | IndyStar 2024 |
| OH | Testimony and witness information uploaded per committee | committee pages, ohiohouse.gov / ohiosenate.gov | guides |
| UT | Public comment at the chair's discretion; sign-up on committee/meeting page | le.utah.gov committee pages | guidelines |
| MA | Online testimony via MyLegislature on the hearing page, or committee email | https://malegislature.gov/Events/Hearings/Detail/{id} | how-to |
| DC | Hearing Management System: register and submit testimony per hearing | dccouncil.gov hearing pages | how to testify |

Email only (address in each hearing notice): MN House, KS, NJ (OLSAide{committee}@njleg.org), RI, VT, DE, WI (portal
for the budget only), NM (varies; Zoom sign-up). Paper only: FL Senate, LA (witness cards). Not determined: AL, AR, GA,
MS, NC, OK, PA, SC, TN, WV, and the Senates of MN, KS, FL.

## Second round (2026-12-03): what was wired, and what wasn't

Read on official pages (robots.txt checked on each host; a handful of requests each).

- **SD:** /Testify/{id} takes the agenda's DocumentId (SessionCommittees/Documents, which fetch.py already reads); the
  agenda itself prints "Register electronically to testify: https://sdlegislature.gov/testify/304368". The LRC's release
  of 2026-01-12 (mylrc.sdlegislature.gov/api/Documents/PressRelease/293759.pdf): registration required to testify; at
  least 24 hours ahead; in person, remote or written. The form: For, Against or Presenting per item, comments up to
  4,000 characters, attachments, no account; closes 12 hours after the start. Unconfirmed: whether registrations are public.
- **MA:** /Events/Hearings/Detail/{EventId} (the id hearings() reads). No single form: MyLegislature sign-up where a
  committee turns it on, else a Google Form or email in the description (hearings 5820, 5826); written testimony "may be
  made publicly available at the discretion of the Chairs".
- **ID:** /sessioninfo/{year}/standingcommittees/{CODE}/#hcode-tab-style2testimony-registration-remote-in-person (the
  agendas' own "Register to Testify" link). HAGR, HAPP, HREV, HTRA, HWAY, JFAC and SFIN had no such tab in 2026. LSO's
  Remote Testimony Registration guide (Feb 2025): Idaho residents; a for-or-against choice without speaking, in person,
  phone, Zoom or written; information may be public except email and address.
- **CT:** www.cga.ct.gov/aspx/CGATestimonySub/CGAtestimonysubmission.aspx?comm_code=JUD answered 200 from a GitHub run
  (this computer fails the TLS handshake): "Written Testimony Submission", PDF uploads, "Submit Anonymously", "all
  submitted testimony is public record", staff review before publishing. Codes from committee.csv (trailing spaces
  stripped); public hearings are the events feed's PHR and PHC.
- **CO:** leg.colorado.gov/testimony forwards to sites.coleg.gov/public-testimony, a React app whose routes take no
  parameters (the chosen hearing item is kept in sessionStorage): no deep link. Its own About/FAQ/Help text: sign-up
  needed for all testimony; For, Against, Neutral, Amend, Questions only; in person, remote (Zoom) or written (1,500
  characters or a document); remote closes when the hearing begins; written and registration information are public
  records posted with the meeting's staff summary; no account. (Its API, api.coleg.gov/witness/RTAll, needs a key
  embedded in the app: not used.)
- **MI House:** house.mi.gov/SubmitTestimony (reachable with data/mi/ca.pem; robots allows all): one form, committee then
  meeting then agenda item chosen on it; query parameters don't preselect. Position card and/or written testimony (PDF
  optional), name and email, public online with each bill, until 11:59 p.m. meeting day. The Senate: by email.
- **DC:** lims.dccouncil.gov/hearings (HMS). No hearing id in the PublicData API, LIMS's pages robots-barred (`Disallow:
  /`): the general page. HMS FAQ (dccouncil.gov, 2023): Register to Testify (name, email, no account), Submit Testimony
  (written, added to the hearing's page); the notice sets the deadlines.
- **IL (wired 2026-12-03 from Open States' events, states/il/NOTES.md; before that:)** witness slips are made from ilga.gov/{House|Senate}/hearings/details/{committeeId}/{hearingId}; the
  ids are only on www.ilga.gov's committee and hearing pages (robots.txt allows them, Crawl-delay 10, /api barred), not
  on ftp.ilga.gov. states/il/NOTES.md says www.ilga.gov turns automated requests away (it answered 200 on 2026-12-03):
  the owner's call whether to read a few committee hearing pages a day.
- **IA (not wired):** the meetings list (/committees/meetings/meetingsListChamber?chamber=H&reqType=SUB&bDate=…&eDate=…,
  allowed) gives each subcommittee meeting's id; the public comment form's link for an upcoming meeting couldn't be
  confirmed out of session. Names and comments are public records. Re-check in January 2027.
- **Email-only states:** NJ: COMMITTEE.TXT's Phone column ("(609)847-3865 or e-mail: OLSAideAJU@njleg.org"; 52 of 57
  committees); the FAQ: testimony "is a public record and may be posted on the Legislature's website". NJ also has a
  per-meeting online Register to Testify form when the agendaInfo API's IsRegistrationLinkOn is "Y" (not wired). DE: the
  meetings grid's AgendaComments ("Written remarks ... may be submitted to ... SenateAgriculture@delaware.gov"; every House
  meeting "HouseCommitteeComment@delaware.gov"); taken until 24 hours after (Senate) or close of business the next day
  (House); part of the official record. NM: Senate committees' agendas ("To provide written comments or to join as a
  participant, please email SJC.Zoom@nmlegis.gov"); the House's agendas give HJC@nmlegis.gov etc. only for amendments,
  substitutes and handouts, 24 hours before (not wired). MN House: each meeting card's notice names the committee staff
  for testimony and handouts (PDF; deadlines vary, often noon the business day before; "submitted written testimony is
  public"); some bills "invite only". KS: committee pages behind a Cloudflare challenge, here and from GitHub (2026-12-03):
  not wired. VT: committee assistants on legislature.vermont.gov/committee/detail pages (crawl-delay 30); "Information for
  Witnesses": PDF to the committee assistant 24 hours ahead, posted on the committee's page; our agendas come from
  LegiScan, with no notice text: not wired (a weekly read of ~33 committee pages would do it; owner's call). RI: notices
  are under robots-barred paths; committee pages (CommitteeMembers.aspx) list a clerk's address (HouseJudiciary@…, the
  Senate's shared slegislation@rilegislature.gov); testimony is posted online: not wired (not "from the notice"; owner's
  call). WI: hearing notices and committee pages name no address: none.

## Third round (2026-12-03): the owner's answers

- **Email rows draft the message.** Every "Email the committee" row (NJ, DE, NM Senate, MN House, VT, RI) opens a draft
  like the other Draft rows: "Testimony on <bill>", the bill and its title, the visitor's side, a line for their reasons,
  their saved name and town. Each tip says what to include, whether it's public (as the state's own page says), and that
  writing to the chair or one's own legislators is separate and still worth doing.
- **VT:** each committee's Committee Assistant from /committee/detail/<year>/<id> (mailto:, "Committee Assistant"), weekly
  at crawl delay 30 (states/committee_emails.py). House Appropriations names none. The "Information for Witnesses"
  sheet: written comments as a PDF to the Committee Assistant at least 24 hours ahead, posted on the committee's page;
  witnesses are invited. The row closes 24 hours before the meeting.
- **RI:** each committee page's "Clerk: ... | Email: ..." (House committees' own, HouseJudiciary@rilegislature.gov; the
  Senate's shared slegislation@, Finance's SenateFinance@), weekly. "Important information on written testimony"
  (SiteAssets/WrittenTestimony.pdf): name or organization, bill number, viewpoint; posted on the General Assembly's site.
  House Small Business's page has a typo ("@rillegislature.gov"): left out (only @rilegislature.gov is taken).
- **NJ:** www.njleg.gov/api/committeeRegisterToTestify/allRegistrations (the Committee Registrations page's source) lists
  each meeting whose Register to Testify form is open; the form is /live-proceedings/<date>/<code>/<type>/register-to-testify
  (name, email, phone, the bill, in favor or opposed, whether you wish to testify; no account). Read every run; linked in
  place of the email when open (none on 2026-12-03).
- **IL:** the owner said yes to reading the hearing pages from GitHub at the crawl delay, stopping at the first block.
  The first request (www.ilga.gov/robots.txt, from this computer, 2026-12-03) was answered 403 "Access Denied ...
  Automated Request Blocked ... Automated systems should retrieve files from the repository rather than scraping
  ILGA.gov." Not built; nothing more asked. Next step is the owner's (ask the webmaster).

"""Link previews (Open Graph and Twitter card tags) and canonical links, for every page of statebilltracker.org: the
front page (build_site.sh), each state's pages (build_data.py's github_page()), the issue pages (issues_site.py) and
the page-not-found page. Addresses are the public ones once launched (LAUNCHED=1), else the preview's (SITE_BASE, or
statebilltracker.pages.dev). The preview image, /og-image.png, is tools/og-image.png (made by tools/og_image.sh)."""
import html
import os


def attr(s):
    """Text for a double-quoted attribute (apostrophes left as they are)."""
    return html.escape(s, quote=False).replace('"', "&quot;")

PUBLIC = "https://statebilltracker.org/"
PREVIEW = "https://statebilltracker.pages.dev/"
SITE_NAME = "State Bill Tracker"
# GoatCounter's site code for the whole site (<code>.goatcounter.com); counted only once launched. A state's own
# profile.py GOATCOUNTER_CODE, if set, takes its place on that state's pages.
GOATCOUNTER = "statebilltracker"
# Automated browsers (headless Chrome, a browser driven by a program, no screen, a user agent naming a bot) aren't
# counted as visitors (2026-12-14, the owner: a crawler's 1,248 loads of Massachusetts bill pages in one night). Once
# the owner makes a second GoatCounter site for them, its code goes here and they're counted there instead.
GOATCOUNTER_CRAWLERS = "statebilltracker-crawlers"


def counter_tag(code, crawlers=None):
    """The visit counter's script (2026-12-14). A page counts as a visit in `code` once a person shows they're there: a
    mouse move, a touch, a click, a key or a wheel (a crawler that runs a real browser does none of these: one that
    called itself desktop Chrome on Linux loaded 1,500 Massachusetts bill pages in a night, screen and all). Until then
    the page and its events wait; after five seconds with no sign of a person they go to the crawler site instead (and
    an automated browser that says so, headless or driven, always does). Events sent before count.js loads wait too.
    A reader who sits still also counts as a person (2026-12-15, the owner: the crawler site held about 15 visits a day
    from Windows, Mac and phones, a quarter of the real count): a page still open, on screen and in the front window
    after 30 seconds, except on desktop Linux, which the crawlers claim to be (2,694 of the crawler site's 2,724 visits
    on Dec 14-15). GoatCounter's count.js reads goatcounter.endpoint at each count when no script carries
    data-goatcounter, so one page can send to either site."""
    crawlers = GOATCOUNTER_CRAWLERS if crawlers is None else crawlers
    main = f"https://{code}.goatcounter.com/count"
    crawl = f"https://{crawlers}.goatcounter.com/count" if crawlers else ""
    return ("<script>(function(){var n=navigator,u=n.userAgent||'';"
            "var bot=n.webdriver||!(screen&&screen.width)||/HeadlessChrome|Lighthouse|PhantomJS|bot\\b|crawl|spider|slurp/i.test(u);"
            f"var M='{main}',C='{crawl}',g=window.goatcounter={{no_onload:true,endpoint:M}},q=[],real=null,who='';"
            # (Each count a third of a second after the last (2026-12-24): a state page sends four at once, the page, visit/
            # first, watchlist/... and unique/..., and the last didn't arrive: Dec 22 had 9 visit/first and 10 unique/dwm,
            # Dec 24 2 and none, though every first visit is new for the month too.)
            "var at=0;function send(e,v){if(!e)return;var d=Math.max(0,at-Date.now());at=Date.now()+d+350;"
            "setTimeout(function(){g.endpoint=e;try{real(v);}catch(x){}},d);}"
            # (A bill opened from its own address arrives as #SB129&share, and the page shows it at that address, with its
            # canonical, which GoatCounter counts the page under, a moment later (tracker.html's soloAddress()): the page
            # view waits for that, up to 8 seconds, else a quick visitor or a test browser counted the session's page,
            # /nh/2027 for NH SB129, the counting audit, 2026-12-30. One wait at a time.)
            "var T0=Date.now(),pend=0;"
            "function flush(){if(!real||!who)return;if(/[#&]share(&|$)/.test(location.hash)&&Date.now()-T0<8000){if(!pend)pend=setTimeout(function(){pend=0;flush();},250);return;}"
            "var e=who==='p'?M:C;send(e,undefined);while(q.length)send(e,q.shift());}"
            "g.count=function(v){if(real&&who)send(who==='p'?M:C,v);else q.push(v);};"
            # (Desktop Linux counts on a click, key, touch or wheel, not a mouse move alone (2026-12-18, the owner): a scraper
            # calling itself Chrome 159 on Linux, from rented home connections, moves the mouse and was counted.)
            "var lin=/Linux/.test(u)&&!/Android/.test(u);"
            "var ev=lin?['pointerdown','touchstart','keydown','wheel']:['pointerdown','pointermove','touchstart','keydown','wheel'];"
            "function person(){if(who==='p'||bot)return;ev.forEach(function(k){removeEventListener(k,person,true);});"
            "var was=who;who='p';if(was==='c')q=[];seen();flush();}"
            # (2026-12-18, the owner: "I want to know unique visitors".) Once per browser each day, week (from Monday) and
            # month, on any page: unique/day, unique/week, unique/month, so a week's unique/week events are its different
            # visitors (tools/readership.py). abt:seen holds the last day, week and month sent; nothing about the person.
            # One event with the periods that are new for this browser ("unique/dwm", "unique/dw", "unique/d"): three
            # events sent at once didn't all arrive (2026-12-18: 4 for the week, 6 for the month, both begun that day).
            # (Days, weeks and months are Eastern, as GoatCounter's and the readership page's are: 2026-12-19, the owner;
            # UTC before, so a visit at 6 p.m. and another at 8 p.m. Eastern were two days.)
            "function seen(){try{var L=localStorage,t=new Date(),d;try{d=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(t);}catch(x){}"
            "if(!/^\\d{4}-\\d\\d-\\d\\d$/.test(d||''))d=new Date(t-5*36e5).toISOString().slice(0,10);var o=new Date(d+'T12:00:00Z');"
            "o.setUTCDate(o.getUTCDate()-(o.getUTCDay()+6)%7);var w=o.toISOString().slice(0,10),s={};"
            "try{s=JSON.parse(L.getItem('abt:seen')||'{}')||{};}catch(x){}"
            "var f='';[['d',d],['w',w],['m',d.slice(0,7)]].forEach(function(a){if(s[a[0]]!==a[1]){s[a[0]]=a[1];f+=a[0];}});"
            "if(f)g.count({path:'unique/'+f,title:'Different visitors',event:true});"
            "L.setItem('abt:seen',JSON.stringify(s));}catch(x){}}"
            # (Desktop Linux not at all, from 2026-12-19: the Chrome 159 scraper on rented home connections now clicks and
            # scrolls too, 77% of the people counter's day. Its visits go to the crawler counter with the rest; the few real
            # people on desktop Linux are left out of the people counts, which say so.)
            "if(!bot&&!lin)ev.forEach(function(k){addEventListener(k,person,{capture:true,passive:true});});"
            "setTimeout(function(){if(!who){who='c';flush();}},bot?0:5000);"
            "if(!bot&&!lin)setTimeout(function(){if(who!=='p'&&document.visibilityState==='visible'&&document.hasFocus())person();},30000);"
            # (A click on any contribute link, with where it was: support/clicked/footer, /about (the About page's own
            # link), /note (the "Glad this helped" note) or /other; 2026-12-19, the owner. Counts only.)
            "addEventListener('click',function(e){var a=e.target&&e.target.closest&&e.target.closest('a[href*=\"buy.stripe.com\"]');if(!a)return;"
            "var w=a.closest('footer')?'footer':a.closest('.supportnote')?'note':/^\\/about/.test(location.pathname)?'about':'other';"
            "g.count({path:'support/clicked/'+w,title:'Contribute link clicked',event:true});},true);"
            "var s=document.createElement('script');s.async=true;s.src='https://gc.zgo.at/count.js';"
            "s.onload=function(){real=g.count;g.count=function(v){if(who)send(who==='p'?M:C,v);else q.push(v);};flush();};"
            "document.head.appendChild(s);})();</script>\n")


# Contributions: the State Bill Tracker Stripe account's Payment Link (visitors choose the amount). Linked from the About
# page and the footers, and from the state pages' "Glad this helped" note (support_meta()).
SUPPORT = "https://buy.stripe.com/00w6oGfNWcyx4DI9R49EI00"


def launched():
    return os.environ.get("LAUNCHED", "0") == "1"


def root():
    """The site's top address, ending in "/"."""
    if launched():
        return PUBLIC
    base = os.environ.get("SITE_BASE") or PREVIEW
    return base if base.endswith("/") else base + "/"


def support_meta():
    """The contribution link for a state's pages (tracker.html's supportNote() reads it)."""
    return f'<meta name="support" content="{attr(SUPPORT)}">\n' if SUPPORT else ""


def yours_tag():
    """The header's "Your bills" count (lists_pages/yoursnum.js, 2026-12-22): on every page with the header, beside the
    visit counter; its comment lines left out."""
    import os
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists_pages", "yoursnum.js"), encoding="utf-8").read()
    return "<script>" + "\n".join(l for l in src.split("\n") if not l.lstrip().startswith("//")) + "</script>\n"


def counter(code=None):
    """The visit counter's tag alone, once launched, for plain pages with no header (the bills index, the How pages): those
    built 2026-12-21 had none, so their visits weren't counted (the counting audit, 2026-12-30)."""
    code = GOATCOUNTER if code is None else code
    return counter_tag(code) if launched() and code else ""


def analytics(code=None):
    """The visit counter's tag, once launched ("" before: the preview isn't counted), and the header's Your bills count."""
    code = GOATCOUNTER if code is None else code
    if not (launched() and code):
        return yours_tag()
    return counter_tag(code) + yours_tag()


def state_root(public_url, site_url):
    """A state's folder address: its public one once launched, else the one it's built for."""
    return public_url if launched() else site_url


def tags(title, desc, url, canonical=True, image="", alt=""):
    """The head tags for one page. title and desc are plain text (escaped here). image: a 1200x630 card's address
    (a state's /cards/<st>.png), else the site's."""
    t, d, u = attr(title), attr(desc), attr(url)
    img = attr(image or root() + "og-image.png")
    out = (f'<meta property="og:type" content="website">\n'
           f'<meta property="og:site_name" content="{SITE_NAME}">\n'
           f'<meta property="og:title" content="{t}">\n'
           f'<meta property="og:description" content="{d}">\n'
           f'<meta property="og:url" content="{u}">\n'
           f'<meta property="og:image" content="{img}">\n'
           f'<meta property="og:image:width" content="1200">\n'
           f'<meta property="og:image:height" content="630">\n'
           f'<meta property="og:image:alt" content="{attr(alt) if image and alt else SITE_NAME}">\n'
           f'<meta name="twitter:card" content="summary_large_image">\n'
           f'<meta name="twitter:title" content="{t}">\n'
           f'<meta name="twitter:description" content="{d}">\n'
           f'<meta name="twitter:image" content="{img}">\n')
    if canonical:
        out += f'<link rel="canonical" href="{u}">\n'
    return out

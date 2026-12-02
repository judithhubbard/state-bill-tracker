"""A patient get for servers that drop connections mid-handshake now and then (malegislature.gov, www.palegis.us,
docs.legis.wisconsin.gov: "SSL: UNEXPECTED_EOF_WHILE_READING"): up to four tries, 3, 6 and 9 seconds apart, as the
downloads do. A 404 (or the codes in `missing`) returns None at once."""
import time, urllib.error


def get(ctx, url, missing=(404,), tries=4, **kw):
    for attempt in range(tries):
        try:
            return ctx.get(url, tries=1, **kw)
        except urllib.error.HTTPError as e:
            if e.code in missing:
                return None
            if e.code in (401, 403) or attempt == tries - 1:
                raise
        except Exception:
            if attempt == tries - 1:
                raise
        time.sleep(3 * (attempt + 1))

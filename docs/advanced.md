# Transport
<!-- agent-hint
covers: modes and settings
source: pypsychonaut/_transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

Requests go through a `CloudflareSession` of [unblock_requests](https://github.com/TigreGotico/unblock_requests). The wiki pages and `psychonautwiki.org/w/api.php` are on the wiki. The GraphQL API is `api.psychonautwiki.org`.

## Modes

| Mode | Effect |
| :--- | :--- |
| `curl_cffi` | the default. It needs the extra `stealth`, and uses `requests` without it |
| `requests` | plain `requests` |
| `flaresolverr` | a GET goes through a FlareSolverr server. A POST goes direct |
| `wayback` | each request goes to the Internet Archive |

The GraphQL calls are POST requests. In `wayback` mode they go to the archive too, so they do not work. `fetch_page_text` and the effects command read JSON from `w/api.php`, so they work in the modes `curl_cffi` and `requests` only. Use `wayback` for `get_substance_list` and `get_substance_index`. The GraphQL API needs no Cloudflare bypass.

A server address alone selects `flaresolverr`.

```py
import pypsychonaut as pw

pw.PsychonautWiki(flaresolverr_url="http://localhost:8191")
pw.PsychonautWiki(wayback=True)
pw.PsychonautWiki(wayback_fallback=True)    # the archive after a failed GET
```

An argument wins over its own variable. A mode in `PYPSYCHONAUT_TRANSPORT` wins over a server address.

| Variable | Value |
| :--- | :--- |
| `PYPSYCHONAUT_TRANSPORT` | a mode |
| `PYPSYCHONAUT_FLARESOLVERR_URL` | the server address |
| `PYPSYCHONAUT_FLARESOLVERR_TIMEOUT` | time for one solve in ms, 60000 |
| `PYPSYCHONAUT_WAYBACK_FALLBACK` | `1` reads the archive after a failed GET |

---
[← Prev](api.md) · [Home](index.md) · [Next →](dataset.md)

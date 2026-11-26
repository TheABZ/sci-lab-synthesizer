"""Best-effort public research with independent provider failures and offline theory."""

from datetime import datetime, timezone
import os
from urllib.parse import quote, urlencode

from bs4 import BeautifulSoup
import requests

def plain(value):
    return BeautifulSoup(str(value or ""), "html.parser").get_text(" ", strip=True)


def research(exp, offline=False, timeout=4.0, session=None):
    """Return built-in equations plus clearly separated external source material.

    API text is supplementary: it never changes or executes an analytical model.
    Each service gets one attempt with connect/read timeouts. Search metadata is
    a discovery aid, not proof that a paper supports the model.
    """
    result = {"query": exp.title, "theory": exp.theory, "equation": exp.equation,
              "variants": exp.variants.copy(), "summary": "", "equations_from_source": [],
              "references": [{"title": "OpenStax science textbook: background reading",
                              "url": exp.reference_url, "source": "built-in reading", "authors": "OpenStax", "year": "n.d."}],
              "youtube_search": "https://www.youtube.com/results?" + urlencode({"search_query": exp.title + " undergraduate laboratory demonstration"}),
              "providers": {}, "retrieved_at": datetime.now(timezone.utc).isoformat()}
    if offline:
        result["providers"] = {name: "offline: built-in fallback" for name in ("wikipedia", "crossref", "openalex")}
        return result
    own_session = session is None
    session = session or requests.Session()

    def get(url, **kwargs):
        headers = {"User-Agent": "sci-lab-synthesizer/0.1 (educational laboratory simulator)"}
        headers.update(kwargs.pop("headers", {}))
        response = session.get(url, timeout=(timeout, timeout), headers=headers, **kwargs)
        response.raise_for_status()
        return response

    titles = {"simple_pendulum": "Pendulum", "compound_pendulum": "Kater's pendulum",
              "hookes_law": "Hooke's law", "ohms_law": "Ohm's law", "convex_lens": "Thin lens"}
    title = titles.get(exp.key, exp.title)
    failures = (requests.RequestException, ValueError, KeyError, TypeError, AttributeError, IndexError)
    try:
        try:
            payload = get("https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(title, safe="")).json()
            result["summary"] = plain(payload.get("extract"))
            if not result["summary"]:
                raise ValueError("Empty summary")
            result["references"].append({"title": title, "url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_")),
                                         "source": "Wikipedia summary (CC BY-SA; see page history)", "authors": "Wikipedia contributors", "year": "n.d."})
            result["providers"]["wikipedia"] = "summary retrieved"
        except failures:
            result["providers"]["wikipedia"] = "unavailable: built-in fallback"
        if result["summary"]:
            try:
                html = get("https://en.wikipedia.org/w/rest.php/v1/page/" + quote(title, safe="") + "/html").text
                soup = BeautifulSoup(html, "html.parser")
                equations = [node.get("alttext", "") for node in soup.find_all("math")]
                result["equations_from_source"] = list(dict.fromkeys(e for e in equations if e))[:6]
            except failures:
                result["providers"]["wikipedia_equations"] = "unavailable: built-in equations used"
        try:
            payload = get("https://api.crossref.org/works", params={"query.bibliographic": exp.title + " experiment", "rows": 3}).json()
            refs = []
            for item in payload["message"]["items"]:
                doi = item.get("DOI")
                if item.get("title") and doi:
                    authors = ", ".join(plain(a.get("family")) for a in (item.get("author") or [])[:4]) or "Author not supplied"
                    date = (item.get("published") or {}).get("date-parts", [["n.d."]])
                    refs.append({"title": plain(item["title"][0]), "url": "https://doi.org/" + quote(doi, safe="/"),
                                 "source": "Crossref discovery; relevance unverified", "authors": authors, "year": str(date[0][0])})
            result["references"].extend(refs)
            result["providers"]["crossref"] = f"{len(refs)} discovery records"
        except failures:
            result["providers"]["crossref"] = "unavailable: built-in fallback"
        try:
            headers = {}
            if os.getenv("OPENALEX_API_KEY"):
                headers["Authorization"] = "Bearer " + os.environ["OPENALEX_API_KEY"]
            payload = get("https://api.openalex.org/works", params={"search": exp.title + " experiment", "per-page": 3}, headers=headers).json()
            refs = []
            for item in payload["results"]:
                url = item.get("doi") or item.get("id")
                if item.get("display_name") and url:
                    refs.append({"title": plain(item["display_name"]), "url": url,
                                 "source": "OpenAlex discovery; relevance unverified", "authors": ", ".join(plain(a["author"]["display_name"]) for a in (item.get("authorships") or [])[:4]) or "Author not supplied",
                                 "year": str(item.get("publication_year") or "n.d.")})
            known = {ref["url"].lower() for ref in result["references"]}
            result["references"].extend(ref for ref in refs if ref["url"].lower() not in known)
            result["providers"]["openalex"] = f"{len(refs)} discovery records"
        except failures:
            result["providers"]["openalex"] = "unavailable: built-in fallback"
    finally:
        if own_session:
            session.close()
    return result

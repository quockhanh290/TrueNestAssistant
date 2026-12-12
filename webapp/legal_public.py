"""Public, read-only rendering of the current legal documents."""
import html


def _og(title):
    """OGAUDIT 11/12: the privacy link goes out in a bot message; its preview = the doc title + the landing image."""
    try:
        try:
            import share      # the server's copy (webapp/ on sys.path, as server.py imports it)
        except ImportError:
            from webapp import share
        return share._og_meta({"site_name": "TrueNest", "title": title, "image": share.LANDING_OG_IMAGE})
    except Exception:
        return ""


def render(kind, lang):
    from account import legal_docs
    lang = lang if lang in ("vi", "en") else "en"
    doc = legal_docs.doc(kind, lang)
    chunks = ["<!doctype html><html lang=\"", lang, "\"><meta charset=\"utf-8\">",
              "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
              "<title>", html.escape(doc["title"]), "</title>", _og(doc["title"]),
              "<main><h1>", html.escape(doc["title"]), "</h1>"]
    if doc.get("head"):
        chunks.extend(("<p>", html.escape(doc["head"]), "</p>"))
    for section in doc["sections"]:
        chunks.extend(("<section><h2>", html.escape(section["h"]), "</h2>"))
        for block in section["blocks"]:
            if "p" in block:
                chunks.extend(("<p>", html.escape(block["p"]), "</p>"))
            elif "h3" in block:
                chunks.extend(("<h3>", html.escape(block["h3"]), "</h3>"))
            elif "ul" in block:
                chunks.append("<ul>")
                for item in block["ul"]:
                    chunks.extend(("<li>", html.escape(item["text"])))
                    if item["sub"]:
                        chunks.extend(("<ul>", "".join("<li>" + html.escape(x) + "</li>" for x in item["sub"]), "</ul>"))
                    chunks.append("</li>")
                chunks.append("</ul>")
            elif "ol" in block:
                chunks.extend(("<ol>", "".join("<li>" + html.escape(x) + "</li>" for x in block["ol"]), "</ol>"))
            elif "table" in block:
                chunks.append("<table>")
                for row in block["table"]:
                    chunks.extend(("<tr>", "".join("<td>" + html.escape(x) + "</td>" for x in row), "</tr>"))
                chunks.append("</table>")
            elif "fee" in block:
                chunks.extend(("<p>", html.escape(str(block["fee"])), "</p>"))
        chunks.append("</section>")
    chunks.append("</main></html>")
    return "".join(chunks), 200

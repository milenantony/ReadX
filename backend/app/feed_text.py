from html.parser import HTMLParser
from urllib.parse import urlsplit

# Only these publishers have been reviewed for in-app display of feed text.
FEED_TEXT_HOSTS = {
    "techcrunch-hiring": "techcrunch.com",
    "techcrunch-layoffs": "techcrunch.com",
    "kubernetes": "kubernetes.io",
}

class FeedTextParser(HTMLParser):
    block_elements = {"p", "div", "br", "li", "blockquote", "pre", "h1", "h2", "h3", "h4", "tr"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.hidden: str | None = None

    def handle_starttag(self, tag, attrs):
        if self.hidden:
            return
        if tag in {"script", "style"}:
            self.hidden = tag
        elif tag in self.block_elements:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden:
                self.hidden = None
        elif tag in self.block_elements:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def publisher_feed_text(entry, source_slug: str, original_url: str) -> str | None:
    hostname = urlsplit(original_url).hostname
    if source_slug not in FEED_TEXT_HOSTS or hostname != FEED_TEXT_HOSTS[source_slug]:
        return None
    entries = [*entry.get("content", []), entry.get("summary_detail", {})]
    for item in entries:
        raw = item.get("value")
        if not raw:
            continue
        if item.get("type") == "text/plain":
            text = raw.strip()
        else:
            parser = FeedTextParser()
            parser.feed(raw)
            parser.close()
            text = "\n\n".join(
                line for part in "".join(parser.parts).splitlines() if (line := " ".join(part.split()))
            )
        if text:
            return text
    return None

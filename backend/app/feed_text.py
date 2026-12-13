import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

# These publishers have been reviewed for in-app display of feed text.
FEED_TEXT_HOSTS = {
    "techcrunch-hiring": "techcrunch.com",
    "techcrunch-layoffs": "techcrunch.com",
    "kubernetes": "kubernetes.io",
    "rust": "blog.rust-lang.org",
}
MAX_ASSETS = 8


def resource_url(raw: str, base: str) -> str | None:
    if not raw or raw.startswith("#") or any(char.isspace() or char == "\\" for char in raw):
        return None
    try:
        url = urljoin(base, raw)
        parts = urlsplit(url)
        if (
            len(url) <= 2048 and parts.scheme in {"http", "https"} and parts.hostname
            and parts.username is None and parts.password is None
        ):
            return url
    except ValueError:
        pass
    return None


class FeedTextParser(HTMLParser):
    headings = {"h1", "h2", "h3", "h4"}
    block_elements = {"p", "div", "br", "li", "blockquote", "tr"} | headings

    def __init__(self, original_url: str, include_assets: bool):
        super().__init__()
        self.original_url = original_url
        self.include_assets = include_assets
        self.parts: list[str] = []
        self.hidden: str | None = None
        self.in_code = False
        self.images: dict[str, dict[str, str]] = {}
        self.links: dict[str, dict[str, str]] = {}
        self.anchor: str | None = None
        self.anchor_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if self.hidden:
            return
        if tag in {"script", "style"}:
            self.hidden = tag
        elif tag == "pre":
            self.in_code = True
            self.parts.append("\n```\n")
        elif tag in self.block_elements:
            self.parts.append("\n## " if tag in self.headings else "\n")
        elif self.include_assets and tag == "img" and len(self.images) < MAX_ASSETS:
            attributes = dict(attrs)
            url = resource_url(attributes.get("src") or "", self.original_url)
            if url and urlsplit(url).scheme == "https" and urlsplit(url).hostname == FEED_TEXT_HOSTS["kubernetes"]:
                self.images.setdefault(url, {"url": url, "alt": (attributes.get("alt") or "").strip()[:300]})
        elif self.include_assets and tag == "a" and len(self.links) < MAX_ASSETS:
            self.anchor = resource_url(dict(attrs).get("href") or "", self.original_url)
            self.anchor_parts = []

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden:
                self.hidden = None
        elif tag == "pre":
            self.in_code = False
            self.parts.append("\n```\n")
        elif tag in self.block_elements:
            self.parts.append("\n")
        elif tag == "a" and self.anchor:
            label = " ".join("".join(self.anchor_parts).split())[:200]
            if label and self.anchor != self.original_url:
                self.links.setdefault(self.anchor, {"url": self.anchor, "label": label})
            self.anchor = None

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data if self.in_code else re.sub(r"\s+", " ", data))
            if self.anchor:
                self.anchor_parts.append(data)



INCIDENT_HOSTS = {
    "cloudflare-status": "www.cloudflarestatus.com",
    "openai-status": "status.openai.com",
    "claude-status": "status.claude.com",
}
INCIDENT_STATES = r"Investigating|Identified|Monitoring|Resolved|Update|Scheduled|In progress|Verifying|Completed"
STATUS_UPDATE = re.compile(
    rf"^([A-Z][a-z]{{2}}\s+\d{{1,2}},\s+\d{{1,2}}:\d{{2}}\s+UTC)\s*\n\s*({INCIDENT_STATES})\b",
    re.MULTILINE | re.IGNORECASE,
)
CURRENT_STATUS = re.compile(rf"^Status:\s*({INCIDENT_STATES})\b", re.MULTILINE | re.IGNORECASE)
COMPONENT = re.compile(r"^(.{1,100}) \((Operational|Degraded Performance|Partial Outage|Major Outage|Under Maintenance)\)$", re.IGNORECASE)


def incident_facts(entry, original_url: str) -> str | None:
    raw = entry.get("summary")
    if not raw:
        return None
    parser = FeedTextParser(original_url, include_assets=False)
    parser.feed(raw)
    parser.close()
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines() if line.strip()]
    text = "\n".join(lines)
    updates = [f"{date} — {state}" for date, state in STATUS_UPDATE.findall(text)]
    if updates:
        return "\n".join(updates)
    status = CURRENT_STATUS.search(text)
    if not status:
        return None
    facts = [f"Status: {status.group(1)}"]
    if "Affected components" in lines:
        components = lines[lines.index("Affected components") + 1:]
        facts.extend(line for line in components if COMPONENT.fullmatch(line))
    return "\n".join(facts)


def publisher_feed_content(entry, source_slug: str, original_url: str) -> tuple[str | None, dict | None]:
    hostname = urlsplit(original_url).hostname
    if source_slug in INCIDENT_HOSTS and INCIDENT_HOSTS[source_slug] == hostname:
        return incident_facts(entry, original_url), None
    allowed_host = FEED_TEXT_HOSTS.get(source_slug)
    if not allowed_host or allowed_host != hostname:
        return None, None
    entries = [*entry.get("content", []), entry.get("summary_detail", {})]
    for item in entries:
        raw = item.get("value")
        if not raw:
            continue
        if item.get("type") == "text/plain":
            text = raw.strip()
            if text:
                return text, None
            continue
        parser = FeedTextParser(original_url, include_assets=source_slug in {"kubernetes", "rust"})
        parser.feed(raw)
        parser.close()
        segments = re.split(r"^\x60{3}$", "".join(parser.parts), flags=re.MULTILINE)
        formatted = [
            "```\n" + segment.strip("\n") + "\n```" if index % 2
            else "\n\n".join(line for part in segment.splitlines() if (line := " ".join(part.split())))
            for index, segment in enumerate(segments)
        ]
        text = "\n\n".join(part for part in formatted if part)
        if text or parser.images or parser.links:
            assets = {"images": list(parser.images.values()), "links": list(parser.links.values())}
            return text or None, assets if any(assets.values()) else None
    return None, None

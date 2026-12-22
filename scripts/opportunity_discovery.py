from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import re
import time
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "discovered_opportunities.json"


# ============================================================
# GOOGLE NEWS FEEDS
# ============================================================
#
# OpportunityBridge is a GLOBAL opportunities platform.
#
# These feeds intentionally avoid Tanzania-only or
# Africa-only discovery rules.
#
# The goal is to discover opportunities from:
#
# - Worldwide scholarships
# - International student opportunities
# - Fellowships
# - Grants
# - Global internships
# - Remote and worldwide jobs
# - Global career opportunities
# - Free online courses
# - International training programs
# - Study abroad opportunities
#
# Google News RSS may return publishers from different
# countries depending on the query and available news.
#
# The "gl=US" setting is only used as the Google News
# language/edition configuration and does NOT mean that
# OpportunityBridge is limited to the United States.
# ============================================================

FEEDS = {
    "Google News - Global Scholarships":
        "https://news.google.com/rss/search?q=scholarships+fully+funded+international+students&hl=en&gl=US&ceid=US:en",

    "Google News - International Scholarships":
        "https://news.google.com/rss/search?q=international+student+scholarships+worldwide&hl=en&gl=US&ceid=US:en",

    "Google News - Global Fellowships and Grants":
        "https://news.google.com/rss/search?q=fellowships+grants+international+students+worldwide&hl=en&gl=US&ceid=US:en",

    "Google News - Global Internships":
        "https://news.google.com/rss/search?q=international+internships+students+worldwide&hl=en&gl=US&ceid=US:en",

    "Google News - Remote Jobs":
        "https://news.google.com/rss/search?q=remote+jobs+worldwide+careers&hl=en&gl=US&ceid=US:en",

    "Google News - Global Jobs":
        "https://news.google.com/rss/search?q=jobs+careers+international+worldwide&hl=en&gl=US&ceid=US:en",

    "Google News - Free Online Courses":
        "https://news.google.com/rss/search?q=free+online+courses+students+worldwide&hl=en&gl=US&ceid=US:en",

    "Google News - Online Training":
        "https://news.google.com/rss/search?q=free+online+training+certificates+students&hl=en&gl=US&ceid=US:en",

    "Google News - Study Abroad":
        "https://news.google.com/rss/search?q=study+abroad+international+students+opportunities&hl=en&gl=US&ceid=US:en",

    "Google News - International Student Opportunities":
        "https://news.google.com/rss/search?q=international+students+opportunities+education+careers&hl=en&gl=US&ceid=US:en",
}


# ============================================================
# DISCOVERY KEYWORDS
# ============================================================
#
# These keywords are intentionally GLOBAL.
#
# Do not add country-specific terms here unless the platform
# later introduces a separate regional discovery system.
#
# The discovery system should be able to find opportunities
# relevant to users in:
#
# - Africa
# - Europe
# - North America
# - South America
# - Asia
# - Middle East
# - Oceania
# - and other regions worldwide
#
# Country-specific opportunities can still be discovered
# naturally from the article title/description.
# ============================================================

KEYWORDS = [
    # --------------------------------------------------------
    # SCHOLARSHIPS
    # --------------------------------------------------------

    "scholarship",
    "scholarships",
    "fully funded",
    "fully-funded",
    "funded scholarship",
    "funded scholarships",
    "tuition scholarship",
    "tuition scholarships",
    "merit scholarship",
    "merit scholarships",
    "academic scholarship",
    "academic scholarships",

    # --------------------------------------------------------
    # FELLOWSHIPS
    # --------------------------------------------------------

    "fellowship",
    "fellowships",
    "funded fellowship",
    "funded fellowships",
    "research fellowship",
    "research fellowships",

    # --------------------------------------------------------
    # GRANTS
    # --------------------------------------------------------

    "grant",
    "grants",
    "student grant",
    "student grants",
    "education grant",
    "education grants",
    "research grant",
    "research grants",

    # --------------------------------------------------------
    # INTERNSHIPS
    # --------------------------------------------------------

    "internship",
    "internships",
    "student internship",
    "student internships",
    "paid internship",
    "paid internships",
    "summer internship",
    "summer internships",
    "international internship",
    "international internships",

    # --------------------------------------------------------
    # JOBS
    # --------------------------------------------------------

    "job",
    "jobs",
    "career",
    "careers",
    "employment",
    "graduate jobs",
    "graduate careers",
    "student jobs",
    "entry level jobs",
    "entry-level jobs",
    "early career",

    # --------------------------------------------------------
    # REMOTE WORK
    # --------------------------------------------------------

    "remote job",
    "remote jobs",
    "remote work",
    "work from home",
    "work-from-home",
    "worldwide remote",
    "remote career",
    "remote careers",

    # --------------------------------------------------------
    # COURSES
    # --------------------------------------------------------

    "course",
    "courses",
    "online course",
    "online courses",
    "free course",
    "free courses",
    "free online course",
    "free online courses",

    # --------------------------------------------------------
    # TRAINING
    # --------------------------------------------------------

    "training",
    "online training",
    "free training",
    "professional training",
    "career training",
    "skills training",

    # --------------------------------------------------------
    # CERTIFICATIONS
    # --------------------------------------------------------

    "certificate",
    "certificates",
    "certification",
    "certifications",
    "free certificate",
    "free certificates",
    "free certification",
    "free certifications",

    # --------------------------------------------------------
    # EDUCATION
    # --------------------------------------------------------

    "students",
    "student opportunity",
    "student opportunities",
    "education opportunity",
    "education opportunities",
    "higher education",
    "university opportunity",
    "university opportunities",

    # --------------------------------------------------------
    # INTERNATIONAL EDUCATION
    # --------------------------------------------------------

    "international students",
    "international student",
    "international education",
    "study abroad",
    "study abroad scholarships",
    "study abroad opportunities",
    "global education",
    "global scholarship",

    # --------------------------------------------------------
    # GLOBAL / INTERNATIONAL
    # --------------------------------------------------------

    "international",
    "worldwide",
    "global",
    "international opportunity",
    "international opportunities",
    "global opportunity",
    "global opportunities",

    # --------------------------------------------------------
    # UNDERGRADUATE
    # --------------------------------------------------------

    "undergraduate",
    "undergraduate scholarship",
    "undergraduate scholarships",
    "bachelor scholarship",
    "bachelor scholarships",

    # --------------------------------------------------------
    # GRADUATE / POSTGRADUATE
    # --------------------------------------------------------

    "graduate scholarship",
    "graduate scholarships",
    "postgraduate scholarship",
    "postgraduate scholarships",
    "masters scholarship",
    "master's scholarship",
    "phd scholarship",
    "doctoral scholarship",

    # --------------------------------------------------------
    # CAREER DEVELOPMENT
    # --------------------------------------------------------

    "career development",
    "career opportunities",
    "career program",
    "career programmes",
    "career program",
    "professional development",
    "professional opportunities",

    # --------------------------------------------------------
    # DIGITAL / TECHNOLOGY SKILLS
    # --------------------------------------------------------

    "digital skills",
    "technology training",
    "tech training",
    "coding course",
    "coding courses",
    "programming course",
    "programming courses",
    "data science course",
    "artificial intelligence course",
    "ai course",
]


# ============================================================
# DISCOVERY SETTINGS
# ============================================================

FEED_TIMEOUT = 15
ARTICLE_TIMEOUT = 8
FEED_RETRIES = 2
ARTICLE_RETRIES = 1
MAX_DISCOVERIES = 300

USER_AGENT = (
    "OpportunityBridge Opportunity Discovery Bot/2.0 "
    "(+https://absmg.github.io/)"
)


# ============================================================
# URL HELPERS
# ============================================================

def normalize_url(url):
    """
    Normalize a URL without changing its destination.

    This is used mainly for deduplication and comparison.
    """

    if not url:
        return ""

    url = str(url).strip()

    if not url:
        return ""

    # Remove surrounding whitespace and quotes.
    url = url.strip(
        "\"'<> "
    )

    # Decode HTML entities that sometimes appear in feeds.
    url = (
        url
        .replace("&amp;", "&")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
    )

    # Ensure a valid scheme.
    if url.startswith("//"):
        url = "https:" + url

    if not re.match(
        r"^https?://",
        url,
        re.IGNORECASE
    ):
        return url

    try:

        parsed = urllib.parse.urlsplit(
            url
        )

        scheme = parsed.scheme.lower()
        hostname = (
            parsed.hostname.lower()
            if parsed.hostname
            else ""
        )

        if not hostname:
            return url

        # Preserve explicit port when present.
        netloc = hostname

        try:

            port = parsed.port

            if port:
                default_port = (
                    443
                    if scheme == "https"
                    else 80
                )

                if port != default_port:
                    netloc = (
                        f"{hostname}:{port}"
                    )

        except Exception:
            pass

        path = parsed.path or "/"

        # Remove repeated trailing slashes.
        if path != "/":
            path = path.rstrip("/")

        # Remove common tracking parameters.
        tracking_parameters = {
            "utm_source",
            "utm_medium",
            "utm_campaign",
            "utm_term",
            "utm_content",
            "utm_id",
            "gclid",
            "fbclid",
            "mc_cid",
            "mc_eid",
            "ref",
            "referrer",
        }

        query_pairs = []

        for key, value in urllib.parse.parse_qsl(
            parsed.query,
            keep_blank_values=True
        ):

            if key.lower() in tracking_parameters:
                continue

            query_pairs.append(
                (
                    key,
                    value
                )
            )

        query = urllib.parse.urlencode(
            query_pairs,
            doseq=True
        )

        normalized = urllib.parse.urlunsplit(
            (
                scheme,
                netloc,
                path,
                query,
                "",
            )
        )

        return normalized

    except Exception:

        return url


def is_http_url(url):
    """
    Return True only for HTTP/HTTPS URLs.
    """

    if not url:
        return False

    try:

        parsed = urllib.parse.urlparse(
            url
        )

        return (
            parsed.scheme.lower()
            in {
                "http",
                "https",
            }
            and bool(parsed.netloc)
        )

    except Exception:

        return False


def is_google_news_url(url):
    """
    Detect Google News URLs.

    Google News URLs are useful as a fallback, but the system
    should prefer the resolved publisher/article URL whenever
    possible.
    """

    if not url:
        return False

    try:

        hostname = (
            urllib.parse.urlparse(
                url
            ).hostname
            or ""
        ).lower()

        return (
            hostname == "news.google.com"
            or hostname.endswith(
                ".news.google.com"
            )
        )

    except Exception:

        return False


def looks_like_homepage(url):
    """
    Detect obvious publisher homepages.

    This does NOT reject the URL completely because some valid
    opportunities can genuinely be hosted on a homepage. It is
    mainly used to prefer an article URL over a publisher root.
    """

    if not url:
        return True

    try:

        parsed = urllib.parse.urlparse(
            url
        )

        path = (
            parsed.path
            or ""
        ).strip("/")

        return (
            bool(parsed.netloc)
            and path == ""
            and not parsed.query
        )

    except Exception:

        return False


def choose_best_url(
    google_news_url="",
    resolved_url="",
    publisher_url="",
):
    """
    Select the best URL for verification.

    Priority:
    1. Resolved publisher article URL.
    2. Publisher URL as a fallback when resolution fails.
    3. Google News URL only when no publisher URL is available.

    Google News URLs remain preserved separately in news_url.
    """

    candidates = [
        resolved_url,
        publisher_url,
    ]

    # Prefer a resolved, specific publisher article URL.
    for candidate in candidates:

        normalized = normalize_url(
            candidate
        )

        if not is_http_url(
            normalized
        ):
            continue

        if is_google_news_url(
            normalized
        ):
            continue

        if looks_like_homepage(
            normalized
        ):
            continue

        return normalized

    # When article resolution fails, retain the publisher URL.
    # The verification stage can inspect its links for the
    # matching article instead of treating Google News as
    # the primary source.
    if is_http_url(
        publisher_url
    ):

        normalized_publisher_url = normalize_url(
            publisher_url
        )

        if not is_google_news_url(
            normalized_publisher_url
        ):

            return normalized_publisher_url

    # Final fallback: retain the Google News URL if no
    # usable publisher URL is available.
    if is_http_url(
        google_news_url
    ):

        return normalize_url(
            google_news_url
        )

    return ""


# ============================================================
# TEXT HELPERS
# ============================================================

def clean_text(text):
    if not text:
        return ""

    text = re.sub(
        r"<[^>]+>",
        " ",
        str(text)
    )

    text = (
        text
        .replace("&amp;", "&")
        .replace("&nbsp;", " ")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def parse_date(value):
    if not value:
        return ""

    try:

        parsed = parsedate_to_datetime(
            value
        )

        if parsed.tzinfo is None:

            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(
            timezone.utc
        ).isoformat()

    except Exception:

        return value


# ============================================================
# HTTP HELPERS
# ============================================================

def build_request(url):
    return urllib.request.Request(
        url,
        headers={
            "User-Agent":
                USER_AGENT,

            "Accept":
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8",

            "Accept-Language":
                "en-US,en;q=0.9",
        },
    )


def fetch_bytes(
    url,
    timeout,
    retries,
):
    """
    Fetch bytes with retries.

    Returns:
        (content, final_url, error_message)
    """

    last_error = ""

    for attempt in range(
        1,
        retries + 1
    ):

        try:

            request = build_request(
                url
            )

            with urllib.request.urlopen(
                request,
                timeout=timeout
            ) as response:

                content = response.read(5 * 1024 * 1024 + 1)
                if len(content) > 5 * 1024 * 1024:
                    return b"", "", "Response exceeded 5 MB limit"

                final_url = (
                    response.geturl()
                    or url
                )

                return (
                    content,
                    normalize_url(
                        final_url
                    ),
                    "",
                )

        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
        ) as error:

            last_error = str(
                error
            )

            if attempt < retries:

                time.sleep(
                    min(
                        attempt,
                        3
                    )
                )

        except Exception as error:

            last_error = str(
                error
            )

            if attempt < retries:

                time.sleep(
                    min(
                        attempt,
                        3
                    )
                )

    return (
        b"",
        "",
        last_error,
    )


def fetch_feed(url):
    """
    Fetch a Google News RSS feed.
    """

    content, _, error = fetch_bytes(
        url,
        timeout=FEED_TIMEOUT,
        retries=FEED_RETRIES,
    )

    if error:

        raise RuntimeError(
            f"Feed request failed: {error}"
        )

    return content



_GOOGLE_NEWS_CACHE = {}


def _google_news_rpc_url(content, news_url):
    """
    Resolve current Google News opaque article IDs through Google's
    internal batchexecute endpoint.

    This endpoint is undocumented and may change.
    """
    try:
        html = content.decode("utf-8", errors="replace")

        signature_match = re.search(
            r'data-n-a-sg=["\']([^"\']+)["\']',
            html
        )
        timestamp_match = re.search(
            r'data-n-a-ts=["\']([^"\']+)["\']',
            html
        )

        if not signature_match or not timestamp_match:
            return "", "Google News signature or timestamp missing"

        article_id = urllib.parse.urlparse(news_url).path.rstrip("/").split("/")[-1]

        if not article_id:
            return "", "Google News article ID missing"

        signature = signature_match.group(1)
        timestamp = timestamp_match.group(1)

        payload = [
            "garturlreq",
            [
                [
                    "X", "X", ["X", "X"], None, None, 1, 1,
                    "US:en", None, 1, None, None, None, None,
                    None, 0, 1
                ],
                "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0
            ],
            article_id,
            timestamp,
            signature
        ]

        inner = json.dumps(payload, separators=(",", ":"))
        outer = [[["Fbv4je", inner]]]

        body = urllib.parse.urlencode({
            "f.req": json.dumps(outer, separators=(",", ":"))
        }).encode("utf-8")

        request = urllib.request.Request(
            "https://news.google.com/_/DotsSplashUi/data/batchexecute",
            data=body,
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                "Origin": "https://news.google.com",
                "Referer": "https://news.google.com/",
                "Accept-Language": "en-US,en;q=0.9",
            },
            method="POST",
        )

        response_text = ""
        last_rpc_error = ""

        # Retry temporary Google News rate limits and server errors.
        for rpc_attempt in range(3):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=ARTICLE_TIMEOUT
                ) as response:
                    response_bytes = response.read(2 * 1024 * 1024 + 1)

                    if len(response_bytes) > 2 * 1024 * 1024:
                        return "", "Google News RPC response exceeded 2 MB"

                    response_text = response_bytes.decode(
                        "utf-8",
                        errors="replace"
                    )
                    last_rpc_error = ""
                    break

            except urllib.error.HTTPError as error:
                last_rpc_error = f"Google News RPC HTTP {error.code}"

                if error.code not in (429, 500, 502, 503, 504):
                    return "", f"{last_rpc_error}: {error.reason}"

                if rpc_attempt < 2:
                    retry_after = error.headers.get("Retry-After", "")
                    try:
                        wait_seconds = int(retry_after)
                    except (TypeError, ValueError):
                        wait_seconds = 2 ** (rpc_attempt + 1)

                    time.sleep(max(1, min(wait_seconds, 10)))

            except (
                urllib.error.URLError,
                TimeoutError,
                ConnectionError,
            ) as error:
                last_rpc_error = f"Google News RPC network error: {error}"

                if rpc_attempt < 2:
                    time.sleep(2 ** (rpc_attempt + 1))

        if not response_text:
            return "", last_rpc_error or "Google News RPC request failed"

        response_text = response_text.lstrip(")]}'")

        def find_result(value, depth=0):
            if depth > 30:
                return ""

            if isinstance(value, str):
                candidate = value.strip()

                if candidate.startswith("[") or candidate.startswith("{"):
                    try:
                        decoded = json.loads(candidate)
                    except (TypeError, ValueError):
                        return ""
                    return find_result(decoded, depth + 1)

                return ""

            if isinstance(value, list):
                if (
                    len(value) >= 2
                    and value[0] == "garturlres"
                    and isinstance(value[1], str)
                ):
                    return value[1]

                for child in value:
                    result = find_result(child, depth + 1)
                    if result:
                        return result

            elif isinstance(value, dict):
                for child in value.values():
                    result = find_result(child, depth + 1)
                    if result:
                        return result

            return ""

        for line in response_text.splitlines():
            line = line.strip()

            if not line or not line.startswith("["):
                continue

            try:
                parsed = json.loads(line)
            except ValueError:
                continue

            result_url = find_result(parsed)

            if result_url:
                parsed_url = urllib.parse.urlparse(result_url)

                if (
                    parsed_url.scheme in ("http", "https")
                    and parsed_url.hostname
                    and not is_google_news_url(result_url)
                    and not parsed_url.username
                    and not parsed_url.password
                ):
                    return normalize_url(result_url), ""

                return "", "Google returned an invalid publisher URL"

        return "", "Publisher URL not found in Google News response"

    except Exception as error:
        return "", f"Google News RPC failed: {error}"


def resolve_article_url(news_url):
    """
    Resolve a Google News RSS URL to the publisher/article URL.

    First tries the normal redirect. If that remains on Google News,
    uses the current signature/timestamp RPC method.

    Returns:
        (resolved_url, error)
    """
    if not is_http_url(news_url):
        return "", "Invalid article URL"

    normalized_input = normalize_url(news_url)

    if not is_google_news_url(normalized_input):
        return normalized_input, ""

    if normalized_input in _GOOGLE_NEWS_CACHE:
        return _GOOGLE_NEWS_CACHE[normalized_input]

    content, final_url, error = fetch_bytes(
        news_url,
        timeout=ARTICLE_TIMEOUT,
        retries=ARTICLE_RETRIES,
    )

    if final_url and is_http_url(final_url):
        normalized = normalize_url(final_url)

        if normalized and not is_google_news_url(normalized):
            result = (normalized, "")
            _GOOGLE_NEWS_CACHE[normalized_input] = result
            return result

    if content:
        resolved, rpc_error = _google_news_rpc_url(
            content,
            news_url
        )

        if resolved:
            result = (resolved, "")
            _GOOGLE_NEWS_CACHE[normalized_input] = result
            return result

        error = rpc_error

    result = (
        "",
        error or "Could not resolve Google News URL"
    )

    return result


# ============================================================
# FEED PARSING
# ============================================================

def parse_feed(
    xml_data,
    source_name,
):
    """
    Parse one RSS feed.

    Every discovered item keeps both:
    - news_url
    - source_url

    source_url now points to the resolved article URL
    whenever Google News can be resolved.

    publisher_url is preserved separately.
    """

    root = ET.fromstring(
        xml_data
    )

    items = []

    for item in root.findall(
        ".//item"
    ):

        title = clean_text(
            item.findtext(
                "title",
                default=""
            )
        )

        news_url = clean_text(
            item.findtext(
                "link",
                default=""
            )
        )

        description = clean_text(
            item.findtext(
                "description",
                default=""
            )
        )

        published = parse_date(
            item.findtext(
                "pubDate",
                default=""
            )
        )

        # Google News RSS normally provides publisher
        # information inside the <source> element.
        source_element = item.find(
            "source"
        )

        publisher_name = ""
        publisher_url = ""

        if source_element is not None:

            publisher_name = clean_text(
                source_element.text or ""
            )

            publisher_url = clean_text(
                source_element.get(
                    "url",
                    ""
                )
            )

        combined = (
            f"{title} {description}"
        ).lower()

        matched_keywords = [
            keyword
            for keyword in KEYWORDS
            if keyword.lower()
            in combined
        ]

        if not matched_keywords:
            continue

        # ----------------------------------------------------
        # RESOLVE GOOGLE NEWS URL
        # ----------------------------------------------------

        resolved_url = ""
        resolution_error = ""

        if is_google_news_url(
            news_url
        ):

            (
                resolved_url,
                resolution_error,
            ) = resolve_article_url(
                news_url
            )

        else:

            resolved_url = normalize_url(
                news_url
            )

        # ----------------------------------------------------
        # SELECT BEST SOURCE URL
        # ----------------------------------------------------

        source_url = choose_best_url(
            google_news_url=news_url,
            resolved_url=resolved_url,
            publisher_url=publisher_url,
        )

        # ----------------------------------------------------
        # DISCOVERY ITEM
        # ----------------------------------------------------

        item_data = {
            "title":
                title,

            "source":
                source_name,

            "publisher_name":
                publisher_name,

            "publisher_url":
                normalize_url(
                    publisher_url
                ),

            "news_url":
                normalize_url(
                    news_url
                ),

            "resolved_url":
                normalize_url(
                    resolved_url
                ),

            "article_url":
                normalize_url(
                    resolved_url
                ),

            "source_url":
                source_url,

            "published":
                published,

            "matched_keywords":
                matched_keywords,

            "url_resolution":
                (
                    "resolved"
                    if resolved_url
                    and not is_google_news_url(
                        resolved_url
                    )
                    else "fallback"
                ),

            "url_resolution_error":
                resolution_error,

            "discovered_at":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "status":
                "needs_verification",
        }

        items.append(
            item_data
        )

    return items


# ============================================================
# DUPLICATE HELPERS
# ============================================================

def normalize_title_for_dedupe(
    title
):
    """
    Normalize title for fallback title-based deduplication.
    """

    title = clean_text(
        title
    ).lower()

    title = re.sub(
        r"[^a-z0-9\s]",
        " ",
        title
    )

    title = re.sub(
        r"\s+",
        " ",
        title
    )

    return title.strip()


def remove_duplicates(
    items
):
    """
    Deduplicate primarily by URL.

    Previous implementation deduplicated only by title.
    This could allow the same article to appear under
    different URLs or discard useful items with slightly
    different titles.

    New order:
        1. normalized resolved/article/source URL
        2. normalized title fallback
    """

    unique_by_url = {}
    unique_by_title = {}

    for item in items:

        resolved_url = normalize_url(
            item.get(
                "resolved_url",
                ""
            )
        )

        source_url = normalize_url(
            item.get(
                "source_url",
                ""
            )
        )

        article_url = normalize_url(
            item.get(
                "article_url",
                ""
            )
        )

        news_url = normalize_url(
            item.get(
                "news_url",
                ""
            )
        )

        title_key = normalize_title_for_dedupe(
            item.get(
                "title",
                ""
            )
        )

        # Prefer actual resolved/article URL.
        url_candidates = [
            resolved_url,
            article_url,
            source_url,
        ]

        selected_url = ""

        for candidate in url_candidates:

            if not candidate:
                continue

            if is_google_news_url(
                candidate
            ):
                continue

            selected_url = candidate
            break

        # If no publisher/article URL exists,
        # use Google News URL as last-resort identity.
        if not selected_url:

            if news_url:

                selected_url = news_url

        # ----------------------------------------------------
        # URL DEDUPLICATION
        # ----------------------------------------------------

        if selected_url:

            if selected_url in unique_by_url:

                existing = unique_by_url[
                    selected_url
                ]

                # Prefer an item with a resolved URL.
                if (
                    item.get(
                        "resolved_url",
                        ""
                    )
                    and not existing.get(
                        "resolved_url",
                        ""
                    )
                ):

                    unique_by_url[
                        selected_url
                    ] = item

                continue

            unique_by_url[
                selected_url
            ] = item

            continue

        # ----------------------------------------------------
        # TITLE FALLBACK DEDUPLICATION
        # ----------------------------------------------------

        if title_key:

            if title_key not in unique_by_title:

                unique_by_title[
                    title_key
                ] = item

    # Merge URL-based and title-based discoveries.
    results = list(
        unique_by_url.values()
    )

    url_identity_titles = {
        normalize_title_for_dedupe(
            item.get(
                "title",
                ""
            )
        )
        for item in results
    }

    for title_key, item in unique_by_title.items():

        if (
            title_key
            and title_key not in url_identity_titles
        ):

            results.append(
                item
            )

    return results


# ============================================================
# DISCOVERY QUALITY SORTING
# ============================================================

def discovery_priority(
    item
):
    """
    Give resolved article URLs priority when sorting.

    Newer articles remain important, but URL quality also
    matters because verification depends on reaching the
    actual opportunity page.
    """

    score = 0

    resolved_url = normalize_url(
        item.get(
            "resolved_url",
            ""
        )
    )

    source_url = normalize_url(
        item.get(
            "source_url",
            ""
        )
    )

    if (
        resolved_url
        and not is_google_news_url(
            resolved_url
        )
    ):

        score += 100

    if (
        source_url
        and not is_google_news_url(
            source_url
        )
    ):

        score += 50

    if item.get(
        "matched_keywords"
    ):

        score += min(
            len(
                item.get(
                    "matched_keywords",
                    []
                )
            ),
            10
        )

    published = item.get(
        "published",
        ""
    )

    return (
        score,
        published,
    )


# ============================================================
# MAIN DISCOVERY PIPELINE
# ============================================================

def main():

    print("=" * 60)
    print(
        "OPPORTUNITYBRIDGE GLOBAL DISCOVERY SYSTEM"
    )
    print("=" * 60)

    print("")
    print(
        "Discovery mode: Global Google News RSS "
        "with article URL resolution"
    )

    print(
        "Geographic targeting: GLOBAL"
    )

    print(
        "Regional targeting: NONE"
    )

    print(
        f"Maximum discoveries saved: "
        f"{MAX_DISCOVERIES}"
    )

    all_items = []

    resolution_success = 0
    resolution_failures = 0

    for source_name, feed_url in FEEDS.items():

        print(
            f"\nChecking: {source_name}"
        )

        print(
            f"Feed: {feed_url}"
        )

        try:

            xml_data = fetch_feed(
                feed_url
            )

            items = parse_feed(
                xml_data,
                source_name
            )

            print(
                f"Found: {len(items)} relevant items"
            )

            for item in items:

                if item.get(
                    "url_resolution"
                ) == "resolved":

                    resolution_success += 1

                else:

                    resolution_failures += 1

            all_items.extend(
                items
            )

        except Exception as error:

            print(
                f"ERROR: {error}"
            )

    print("")
    print(
        "Resolving/deduplicating discovery URLs..."
    )

    before_dedupe = len(
        all_items
    )

    all_items = remove_duplicates(
        all_items
    )

    after_dedupe = len(
        all_items
    )

    print(
        f"Before deduplication: "
        f"{before_dedupe}"
    )

    print(
        f"After deduplication: "
        f"{after_dedupe}"
    )

    # --------------------------------------------------------
    # SORT
    # --------------------------------------------------------

    all_items.sort(
        key=discovery_priority,
        reverse=True,
    )

    # --------------------------------------------------------
    # LIMIT
    # --------------------------------------------------------

    saved_items = all_items[
        :MAX_DISCOVERIES
    ]

    # --------------------------------------------------------
    # STATISTICS
    # --------------------------------------------------------

    resolved_count = sum(
        1
        for item in saved_items
        if (
            item.get(
                "resolved_url",
                ""
            )
            and not is_google_news_url(
                item.get(
                    "resolved_url",
                    ""
                )
            )
        )
    )

    fallback_count = sum(
        1
        for item in saved_items
        if (
            not item.get(
                "resolved_url",
                ""
            )
            or is_google_news_url(
                item.get(
                    "resolved_url",
                    ""
                )
            )
        )
    )

    publisher_homepage_count = sum(
        1
        for item in saved_items
        if looks_like_homepage(
            item.get(
                "source_url",
                ""
            )
        )
    )

    # --------------------------------------------------------
    # OUTPUT PAYLOAD
    # --------------------------------------------------------

    payload = {
        "generated_at":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "total":
            len(saved_items),

        "discovery_limit":
            MAX_DISCOVERIES,

        "total_before_limit":
            len(all_items),

        "feed_count":
            len(FEEDS),

        "geographic_scope":
            "global",

        "regional_restriction":
            None,

        "url_resolution": {
            "resolved_articles":
                resolved_count,

            "fallback_google_news":
                fallback_count,

            "publisher_homepage_sources":
                publisher_homepage_count,

            "resolution_successes":
                resolution_success,

            "resolution_failures":
                resolution_failures,
        },

        "items":
            saved_items,
    }

    # --------------------------------------------------------
    # SAVE
    # --------------------------------------------------------

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT.write_text(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # FINAL LOG
    # --------------------------------------------------------

    print("\n" + "=" * 60)

    print(
        "GLOBAL DISCOVERY COMPLETED"
    )

    print(
        f"Saved {len(saved_items)} discoveries."
    )

    print(
        f"Total before limit: {len(all_items)}"
    )

    print(
        f"Resolved article URLs: {resolved_count}"
    )

    print(
        f"Fallback Google News URLs: {fallback_count}"
    )

    print(
        f"Publisher homepage source URLs: "
        f"{publisher_homepage_count}"
    )

    print(
        f"URL resolution successes: "
        f"{resolution_success}"
    )

    print(
        f"URL resolution failures: "
        f"{resolution_failures}"
    )

    print(
        "Geographic scope: GLOBAL"
    )

    print(
        f"Output: {OUTPUT}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()


from flask import Flask, request, render_template_string, redirect
import sqlite3
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import sys
import os
import json
import re

app = Flask(__name__)

# Vercel functions have a writable, temporary /tmp directory.
# Locally, keep using the project's existing SQLite database.
DATABASE = "/tmp/newsmind.db" if os.environ.get("VERCEL") else "newsmind.db"


def detect_category(title, description):
    text = f"{title} {description}".lower()

    category_keywords = {
        "Sports": ["cricket", "football", "soccer", "tennis", "ipl", "olympics", "fifa", "judo", "esports"],
        "Technology & AI": ["artificial intelligence", " AI ", "technology", "software", "robot", "chip", "cyber"],
        "Business": ["business", "stock market", "shares", "economy", "economic", "company", "companies", "trade", "finance", "financial", "startup", "startups", "investor", "investors", "investment", "investments", "funding", "bank", "banking", "revenue", "profit", "tax", "market", "ipo", "acquisition", "commerce"], "stock market", "shares", "economy", "economic", "company", "companies", "trade", "finance", "financial", "startup", "startups", "investor", "investors", "investment", "investments", "funding", "bank", "banking", "revenue", "profit", "tax", "market", "ipo", "acquisition", "commerce"], "stock market", "shares", "economy", "economic", "company", "companies", "trade", "finance", "financial", "startup", "startups", "investor", "investors", "investment", "investments", "funding", "bank", "banking", "revenue", "profit", "tax", "market", "ipo", "acquisition", "commerce"],
        "Science": ["science", "space", "nasa", "isro", "research", "scientist", "climate"],
        "Health": ["health", "medical", "hospital", "disease", "medicine", "doctor"],
        "Entertainment": ["movie", "film", "music", "actor", "actress", "celebrity", "hollywood"],
        "Politics": ["election", "government", "minister", "parliament", "political", "president", "prime minister"],
        "World Affairs": ["war", "diplomacy", "international relations", "foreign affairs", "sanctions"]
    }

    for category, keywords in category_keywords.items():
        if any(re.search(rf"\b{re.escape(word.strip())}\b", text) for word in keywords):
            return category

    return "General"
def initialize_serverless_database():
    """Create a temporary SQLite database from the bundled news snapshot."""
    if not os.environ.get("VERCEL"):
        return

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publisher TEXT,
            title TEXT NOT NULL,
            description TEXT,
            link TEXT NOT NULL UNIQUE,
            published TEXT,
            collected_at TEXT,
            category TEXT
        )
    """)

    snapshot_path = os.path.join(os.path.dirname(__file__), "news_data.json")
    try:
        with open(snapshot_path, "r", encoding="utf-8") as file:
            snapshot = json.load(file)

        for article in snapshot:
            title = article.get("title", "").strip()
            link = article.get("link", "").strip()
            if not title or not link:
                continue

            cursor.execute("""
                INSERT OR IGNORE INTO articles
                (publisher, title, description, link, published, collected_at, category)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                article.get("publisher", "Unknown publisher"),
                title,
                article.get("description", ""),
                link,
                article.get("published", ""),
                "",
                article.get("category") or detect_category(title, article.get("description", ""))
            ))
            cursor.execute("""
            SELECT id, title, description
            FROM articles
            WHERE category IS NULL OR category = '' OR category = 'General'
        """)
        uncategorised_articles = cursor.fetchall()

        for article_id, title, description in uncategorised_articles:
            new_category = detect_category(title or "", description or "")
            cursor.execute(
                "UPDATE articles SET category = ? WHERE id = ?",
                (new_category, article_id)
            )
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not load bundled news snapshot: {error}")

    connection.commit()
    connection.close()


initialize_serverless_database()


def search_live_news(topic):
    search_url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(topic)
        + "&hl=en-IN&gl=IN&ceid=IN:en"
    )

    articles = []

    topic_words = set(topic.lower().split())

    stop_words = {
        "the", "is", "in", "on", "of", "a", "an",
        "and", "to", "for", "with", "about", "news"
    }

    topic_words = topic_words - stop_words

    try:
        req = urllib.request.Request(
            search_url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(req, timeout=20) as response:
            root = ET.fromstring(response.read())

        for item in root.findall(".//item"):
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            description = item.findtext(
                "description", default=""
            ).strip()
            published = item.findtext(
                "pubDate", default=""
            ).strip()

            title_lower = title.lower()
            description_lower = description.lower()

            title_matches = sum(
                word in title_lower for word in topic_words
            )

            description_matches = sum(
                word in description_lower for word in topic_words
            )

            relevance_score = (
                title_matches * 3
            ) + description_matches

            if title and link and relevance_score >= 3:
                articles.append({
                    "publisher": item.findtext(
                        "source", default="Google News"
                    ).strip() or "Google News",
                    "title": title,
                    "description": description,
                    "published": published,
                    "link": link,
                    "relevance_score": relevance_score
                })

        articles.sort(
            key=lambda article: article["relevance_score"],
            reverse=True
        )

    except Exception as error:
        print(f"Live news search failed: {error}")

    return articles

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NewsMind AI | Global Intelligence</title>

<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    background: #0b1020;
    color: #edf2ff;
    font-family: Arial, sans-serif;
}

header {
    padding: 22px 6%;
    border-bottom: 1px solid #252d43;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.logo {
    font-size: 24px;
    font-weight: bold;
    color: #ffffff;
}

.logo span {
    color: #72a7ff;
}

.status {
    color: #61dba0;
    font-size: 13px;
}

.container {
    width: 88%;
    max-width: 1250px;
    margin: 40px auto;
}

.hero {
    padding: 35px;
    border: 1px solid #293653;
    border-radius: 18px;
    background: linear-gradient(120deg, #17264a, #111a30);
}

.hero h1 {
    font-size: 34px;
    margin-bottom: 12px;
}

.hero p {
    color: #aab8d2;
    line-height: 1.7;
}

.stats {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
    margin: 25px 0;
}

.stat {
    background: #141d32;
    border: 1px solid #293653;
    padding: 22px;
    border-radius: 14px;
}

.stat h2 {
    font-size: 29px;
    color: #78aaff;
    margin-top: 12px;
}

.stat p {
    color: #9cabc4;
    font-size: 13px;
}

.search-area {
    margin: 35px 0 22px;
}

.search-area h2 {
    margin-bottom: 15px;
}

form {
    display: flex;
    gap: 10px;
}

input {
    flex: 1;
    padding: 15px;
    border: 1px solid #34415d;
    background: #141d32;
    color: white;
    border-radius: 9px;
    outline: none;
    font-size: 15px;
}

button {
    padding: 14px 25px;
    background: #3979e8;
    border: none;
    border-radius: 9px;
    color: white;
    cursor: pointer;
    font-weight: bold;
}

button:hover {
    background: #5590fa;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    margin: 30px 0 18px;
}

.article {
    background: #141d32;
    border: 1px solid #293653;
    border-radius: 13px;
    padding: 23px;
    margin-bottom: 15px;
}

.publisher {
    color: #7eaeff;
    font-size: 12px;
    font-weight: bold;
    margin-bottom: 12px;
}

.article h3 {
    font-size: 19px;
    line-height: 1.5;
    margin-bottom: 10px;
}

.description {
    color: #aab8d2;
    font-size: 14px;
    line-height: 1.7;
    margin-bottom: 14px;
}

.date {
    color: #8291aa;
    font-size: 12px;
    margin-bottom: 17px;
}

.article a {
    color: #79aaff;
    text-decoration: none;
    font-size: 14px;
}

.article a:hover {
    text-decoration: underline;
}

.empty {
    padding: 35px;
    text-align: center;
    background: #141d32;
    border-radius: 12px;
    color: #aab8d2;
}

footer {
    text-align: center;
    padding: 35px;
    color: #8291aa;
    font-size: 12px;
}

@media(max-width: 650px) {
    .stats {
        grid-template-columns: 1fr;
    }

    .hero h1 {
        font-size: 25px;
    }

    form {
        flex-direction: column;
    }

    .container {
        width: 92%;
    }
}

.navbar {
    display: flex;
    align-items: center;
    gap: 28px;
}

.navbar a {
    color: #aab8d2;
    text-decoration: none;
    font-size: 14px;
    font-weight: bold;
    padding: 8px 12px;
    border-radius: 7px;
    transition: all 0.2s ease;
}

.navbar a:hover,
.navbar a.active {
    color: #78aaff;
    background: #17264a;
}
/* HOMEPAGE MOBILE RESPONSIVE IMPROVEMENTS */
@media (max-width: 768px) {
    body {
        overflow-x: hidden;
    }

    header {
        padding: 14px 5%;
        flex-wrap: wrap;
        gap: 12px;
    }

    .logo {
        font-size: 21px;
    }

    .navbar {
        gap: 8px;
    }

    .navbar a {
        font-size: 13px;
        padding: 8px;
    }

    .status {
        display: none;
    }

    .container {
        width: 92%;
        margin: 22px auto;
    }

    .hero {
        padding: 22px 18px;
    }

    .hero h1 {
        font-size: clamp(23px, 6vw, 30px);
        line-height: 1.3;
    }

    .hero p {
        font-size: 14px;
    }

    .stats {
        grid-template-columns: 1fr;
        gap: 12px;
        margin: 18px 0;
    }

    .stat {
        padding: 17px;
    }

    .search-area {
        margin: 25px 0;
    }

    .search-area form {
        display: flex;
        flex-direction: column;
        gap: 10px;
    }

    .search-area input,
    .search-area select,
    .search-area button {
        width: 100%;
        min-width: 0;
        min-height: 46px;
    }

    .article {
        padding: 18px;
    }

    .article h3 {
        font-size: 17px;
    }

    .description {
        font-size: 13px;
    }

    footer {
        padding: 25px 15px;
    }
}

@media (max-width: 380px) {
    .navbar {
        gap: 3px;
    }

    .navbar a {
        font-size: 12px;
        padding: 7px 6px;
    }

    .hero h1 {
        font-size: 22px;
    }
}
</style>
</head>

<body>


<header>
    <div class="logo">NewsMind <span>AI.</span></div>

    <nav class="navbar">
        <a href="/" class="active">Home</a>
        <a href="/research">AI Research</a>
    </nav>

    <div class="status">● News intelligence platform</div>
</header>

<div class="container">

    <section class="hero">
        <h1>Global News Intelligence — Powered by NewsMind AI.</h1>
        <p>
            Discover international developments, explore news
            sources and research global stories with AI.
        </p>
    </section>

    <section class="stats">
        <div class="stat">
            <p>Stored Articles</p>
            <h2>{{ total }}</h2>
        </div>

        <div class="stat">
            <p>News Publishers</p>
            <h2>{{ publishers }}</h2>
        </div>

        <div class="stat">
            <p>Search Results</p>
            <h2>{{ results_count }}</h2>
        </div>
    </section>

    <section class="search-area">
        <h2>Explore Global News</h2>

        <form method="GET">
            <input
                type="text"
                name="q"
                value="{{ query }}"
                placeholder="Search countries, topics or headlines..."
/>
<select name="category">
    <option value="" {% if category == '' %}selected{% endif %}>All Categories</option>
    <option value="Politics" {% if category == 'Politics' %}selected{% endif %}>Politics</option>
    <option value="Technology & AI" {% if category == 'Technology & AI' %}selected{% endif %}>Technology & AI</option>
    <option value="Business" {% if category == 'Business' %}selected{% endif %}>Business</option>
    <option value="Sports" {% if category == 'Sports' %}selected{% endif %}>Sports</option>
    <option value="World Affairs" {% if category == 'World Affairs' %}selected{% endif %}>World Affairs</option>
    <option value="Science" {% if category == 'Science' %}selected{% endif %}>Science</option>
    <option value="Entertainment" {% if category == 'Entertainment' %}selected{% endif %}>Entertainment</option>
    <option value="Health" {% if category == 'Health' %}selected{% endif %}>Health</option>
    <option value="General" {% if category == 'General' %}selected{% endif %}>General</option>
</select>
            <button type="submit">Search News</button>
    </form>
    </section>

    
    {% if show_refresh %}
    <form action="/refresh" method="POST">
        <button type="submit">Refresh Latest News</button>
    </form>
    {% endif %}
    
    
    <div class="section-heading">
        <h2>{{ heading }}</h2>
    </div>

    {% if articles %}

        {% for article in articles %}

        <article class="article">

            <div class="publisher">
                {{ article.publisher }}
            </div>

            <h3>{{ article.title }}</h3>

            <p class="description">
                {{ article.description or "No description available." }}
            </p>

            <div class="date">
                Published: {{ article.published or "Date unavailable" }}
            </div>

            <a href="{{ article.link }}"
               target="_blank"
               rel="noopener noreferrer">
                Read Original Article →
            </a>

        </article>

        {% endfor %}

    {% else %}

        <div class="empty">
            <h3>No matching articles found.</h3>
            <p>Try another search term.</p>
        </div>

    {% endif %}

</div>

<footer>
    NewsMind AI · Global Research Platform · Public Web Version
</footer>

</body>
</html>
"""


def get_news(query="", category=""):

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM articles")
    total = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(DISTINCT publisher)
        FROM articles
    """)
    publishers = cursor.fetchone()[0]

    if query:
        search = f"%{query}%"

        cursor.execute("""
                SELECT *
                FROM articles
                WHERE (
                    title LIKE ?
                    OR description LIKE ?
                    OR publisher LIKE ?
                )
                AND (? = '' OR category = ?)
                ORDER BY id DESC
                LIMIT 50
            """, (search, search, search, category, category))

        heading = "Search Results"

    else:
        cursor.execute("""
           SELECT *
FROM articles
WHERE (? = '' OR category = ?)
        ORDER BY
    datetime(
        substr(published, 13, 4) || '-' ||
        CASE substr(published, 9, 3)
            WHEN 'Jan' THEN '01'
            WHEN 'Feb' THEN '02'
            WHEN 'Mar' THEN '03'
            WHEN 'Apr' THEN '04'
            WHEN 'May' THEN '05'
            WHEN 'Jun' THEN '06'
            WHEN 'Jul' THEN '07'
            WHEN 'Aug' THEN '08'
            WHEN 'Sep' THEN '09'
            WHEN 'Oct' THEN '10'
            WHEN 'Nov' THEN '11'
            WHEN 'Dec' THEN '12'
        END || '-' ||
        substr(published, 6, 2) || ' ' ||
        substr(published, 18, 8)
    ) DESC
LIMIT 30
        """, (category, category))

        heading = "Latest Collected News"

    articles = cursor.fetchall()

    connection.close()

    return total, publishers, articles, heading


@app.route("/")
def home():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    total, publishers, articles, heading = get_news(query, category)

    # Search live Google News when a topic has been entered.
    if query:
        live_articles = search_live_news(query)

        # Keep only articles matching the selected category.
        if category:
            live_articles = [
                article for article in live_articles
                if detect_category(
                    article.get("title", ""),
                    article.get("description", "")
                ) == category
            ]

        # Combine saved and live results without duplicate links.
        combined = [dict(article) for article in articles]
        existing_links = {article["link"] for article in combined}

        for article in live_articles:
            if article["link"] not in existing_links:
                combined.append(article)
                existing_links.add(article["link"])

        articles = combined[:30]

        if category:
            heading = f"{category} News Results"
        else:
            heading = "Search Results"

    return render_template_string(
        HTML,
        total=total,
        publishers=publishers,
        articles=articles,
        results_count=len(articles),
        heading=heading,
        query=query,
        category=category,
        show_refresh=not bool(os.environ.get("VERCEL"))
    )
def refresh_news():
    if os.environ.get("VERCEL"):
        return (
            "Manual database refresh is disabled on the serverless deployment. "
            "Use AI Research to search live Google News results.",
            501
        )

    try:
        subprocess.run(
            [sys.executable, "news_collector.py"],
            check=True
        )

        subprocess.run(
            [sys.executable, "database.py"],
            check=True
        )

        return redirect("/")

    except subprocess.CalledProcessError as error:
       return f"News update failed: {error}", 500
    


def find_relevant_articles(topic, limit=8):

    import re

    stopwords = {
        "in", "on", "the", "and", "of", "for",
        "to", "a", "an", "with", "about", "by",
        "from", "is", "are", "what", "how"
    }

    words = re.findall(r"[a-z0-9]+", topic.lower())

    # Treat Artificial Intelligence and AI as the same concept.
    groups = []

    if "artificial" in words and "intelligence" in words:
        groups.append(("ai", ["artificial intelligence", "ai"]))
        words = [
            word for word in words
            if word not in ("artificial", "intelligence")
        ]

    elif "ai" in words:
        groups.append(("ai", ["artificial intelligence", "ai"]))
        words.remove("ai")

    for word in words:
        if word not in stopwords and len(word) > 1:
            groups.append((word, [word]))

    if not groups:
        return []

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("""
        SELECT publisher, title, description, link, published
        FROM articles
    """)

    articles = cursor.fetchall()
    connection.close()

    ranked_articles = []

    for article in articles:

        title = (article["title"] or "").lower()
        description = (article["description"] or "").lower()

        title_words = set(re.findall(r"[a-z0-9]+", title))
        description_words = set(
            re.findall(r"[a-z0-9]+", description)
        )

        score = 0
        all_groups_matched = True

        for group_name, alternatives in groups:

            title_match = False
            description_match = False

            for alternative in alternatives:

                if " " in alternative:
                    if alternative in title:
                        title_match = True

                    if alternative in description:
                        description_match = True

                else:
                    if alternative in title_words:
                        title_match = True

                    if alternative in description_words:
                        description_match = True

            if not title_match and not description_match:
                all_groups_matched = False
                break

            if title_match:
                score += 5

            if description_match:
                score += 2

        if all_groups_matched:
            ranked_articles.append((score, article))

    ranked_articles.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        article
        for score, article in ranked_articles[:limit]
    ]

     
@app.route("/research", methods=["GET", "POST"])
def research():

    import json
    import urllib.request

    report = ""
    sources = []
    error = ""
    topic = ""

    if request.method == "POST":

        topic = request.form.get("topic", "").strip()

        if topic:

    
         database_articles = find_relevant_articles(topic)

         live_articles = search_live_news(topic)

         articles = [dict(article) for article in database_articles]

         existing_links = {
                article["link"] for article in articles
            }

         for article in live_articles:
                if article["link"] not in existing_links:
                    articles.append(article)
                    existing_links.add(article["link"])

        # Keep the prompt small enough for serverless execution and faster reports.
        articles = articles[:15]

        print(f"Database articles found: {len(database_articles)}")
        print(f"Live articles found: {len(live_articles)}")


        sources = [dict(article) for article in articles]

        if not articles:
                error = "No matching articles found. Try another topic."

        else:
            
                research_material = ""

                for number, article in enumerate(articles, 1):
                    research_material += f"""
SOURCE [{number}]
Publisher: {article['publisher']}
Headline: {article['title']}
Description: {article['description']}
Published: {article['published']}
Link: {article['link']}
"""

                prompt = f"""
You are NewsMind AI, a strict and evidence-based news research assistant.

RESEARCH TOPIC:
{topic}

AVAILABLE SOURCE MATERIAL:
{research_material}

IMPORTANT SOURCE LIMITATIONS:
You only have access to the publisher, headline, description,
publication date, and link of each collected article.

You do NOT have the full article text unless explicitly provided.
Never pretend that you have read the full articles.

NEWS VERIFICATION RULES:
- Never automatically label a news claim as verified.
- Treat each article as a report from its publisher, not proof of the claim.
- Identify claims supported by multiple independent publishers.
- Do not count duplicate articles or syndicated copies as independent confirmation.
- Clearly distinguish confirmed, single-source, conflicting, and unverified claims.
- If sources disagree, explain the disagreement.
- Check publication dates and distinguish old reports from new developments.
- Give preference to original reporting and reputable publishers.
- Never invent evidence, sources, or verification.
- If evidence is insufficient, explicitly say "Not independently verified."
- Do not confuse the number of articles with the strength of evidence.

REPORT STRUCTURE:

1. Executive Summary
Give a short overview of what the available sources report.

2. Main Developments
Explain the important developments supported by the sources.

3. Why This Topic Matters
Explain the significance only when the available information
supports it.

4. Source Comparison
Identify similarities, differences, and conflicting claims.

5. Information Gaps
Explain what important information is still missing.

6. Conclusion
Give a balanced conclusion based only on available evidence.

STRICT FACT-CHECKING RULES:
- Use ONLY the supplied source material.
- Do not invent facts, statistics, dates, or quotations.
- Do not add information from general knowledge.
- Do not present allegations as proven facts.
- Do not claim independent verification.
- Explain disagreements between sources.
- Never fill missing information with guesses.

CITATION RULES:
- Cite factual statements using [1], [2], etc.
- Use only source numbers actually supplied.
- Place citations immediately after supported statements.
- Never invent sources or citation numbers.

Write in clear, professional, neutral English.
Be specific, balanced, and transparent about uncertainty.
"""

                try:
                    gemini_api_key = os.environ.get("GEMINI_API_KEY")

                    if gemini_api_key:
                        gemini_data = {
                            "contents": [
                                {
                                    "role": "user",
                                    "parts": [{"text": prompt}]
                                }
                            ],
                            "generationConfig": {
                                "temperature": 0.2,
                                "maxOutputTokens": 1800
                            }
                        }

                        ai_request = urllib.request.Request(
                            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent",
                            data=json.dumps(gemini_data).encode("utf-8"),
                            headers={
                                "Content-Type": "application/json",
                                "x-goog-api-key": gemini_api_key
                            }
                        )

                        with urllib.request.urlopen(
                            ai_request, timeout=45
                        ) as response:
                            result = json.loads(
                                response.read().decode("utf-8")
                            )

                        candidates = result.get("candidates", [])
                        parts = (
                            candidates[0].get("content", {}).get("parts", [])
                            if candidates else []
                        )
                        report = "\n".join(
                            part.get("text", "") for part in parts
                        ).strip()

                        if not report:
                            error = "The online AI model returned an empty response. Please try again."
                    elif os.environ.get("VERCEL"):
                        error = (
                            "Online AI research is not configured yet. "
                            "The site owner must add GEMINI_API_KEY in Vercel Project Settings."
                        )
                    else:
                        # Preserve the existing local Ollama workflow.
                        local_data = {
                            "model": "qwen2.5:3b",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": prompt
                                }
                            ],
                            "stream": False
                        }

                        ai_request = urllib.request.Request(
                            "http://localhost:11434/api/chat",
                            data=json.dumps(local_data).encode("utf-8"),
                            headers={"Content-Type": "application/json"}
                        )

                        with urllib.request.urlopen(
                            ai_request, timeout=300
                        ) as response:
                            result = json.loads(
                                response.read().decode("utf-8")
                            )

                        report = result["message"]["content"]

                except Exception as e:
                    error = f"AI connection error: {e}"


    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>NewsMind AI Research</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">

        <style>
            body {
                background: #0b1020;
                color: #edf2ff;
                font-family: Arial, sans-serif;
                padding: 30px;
                line-height: 1.7;
            }

            .container {
                max-width: 900px;
                margin: auto;
            }

            input {
                width: 70%;
                padding: 15px;
                background: #141d32;
                color: white;
                border: 1px solid #34415d;
                border-radius: 8px;
            }

            button {
                padding: 15px 22px;
                background: #3979e8;
                color: white;
                border: none;
                border-radius: 8px;
                cursor: pointer;
            }

            .card {
                background: #141d32;
                border: 1px solid #293653;
                padding: 22px;
                border-radius: 12px;
                margin-top: 22px;
            }

           .report {
    white-space: normal;
    line-height: 1.7;
}
.report h1,
.report h2,
.report h3 {
    margin: 24px 0 12px;
    line-height: 1.3;
}

.report p {
    margin-bottom: 14px;
}

.report ul,
.report ol {
    margin: 10px 0 18px;
    padding-left: 28px;
}

.report li {
    margin-bottom: 8px;
}

.source-item {
    padding: 16px 18px;
    margin-bottom: 12px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid #2b3a56;
    border-radius: 10px;
}


.report-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin: 16px 0 22px;
}

.meta-badge {
    display: inline-block;
    padding: 8px 14px;
    background: #172944;
    border: 1px solid #304767;
    border-radius: 20px;
    color: #b9d5ff;
    font-size: 13px;
    font-weight: 500;
}

.report-heading {
    font-size: 24px;
    font-weight: 700;
    color: #e8f1ff;
    padding-bottom: 14px;
    border-bottom: 2px solid #304f78;
    margin-bottom: 18px;
    line-height: 1.4;
}

.source-title {
    margin: 0 0 12px;
    line-height: 1.6;
}

.source-link {
    display: inline-block;
    color: #79aaff;
    text-decoration: none;
    font-weight: 500;
}
/* AI RESEARCH MOBILE RESPONSIVE */
@media (max-width: 768px) {
    body {
        padding: 16px !important;
        overflow-x: hidden;
    }

    header {
        display: flex !important;
        flex-direction: column;
        align-items: flex-start !important;
        justify-content: flex-start !important;
        gap: 12px;
        padding: 16px 5% !important;
    }

    .navbar {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
    }

    .container {
        width: 100%;
        max-width: 100%;
        margin: 22px auto;
    }

    h1 {
        font-size: 25px;
        line-height: 1.3;
    }

    form {
        display: flex;
        flex-direction: column;
        gap: 10px;
    }

    form input,
    input[name="topic"] {
        width: 100%;
        max-width: 100%;
        min-height: 48px;
        font-size: 16px;
    }

    button {
        width: 100%;
        min-height: 46px;
    }

    .card {
        padding: 16px;
        margin-top: 16px;
    }

    .report-heading {
        font-size: 20px;
    }

    .report {
        overflow-wrap: anywhere;
        line-height: 1.65;
    }

    .report-meta {
        gap: 8px;
    }

    .meta-badge {
        font-size: 12px;
        padding: 7px 10px;
    }

    .source-item {
        padding: 13px;
    }

    .source-title,
    .source-link {
        overflow-wrap: anywhere;
    }
}

@media (max-width: 380px) {
    body {
        padding: 12px !important;
    }

    h1 {
        font-size: 22px;
    }

    .report-heading {
        font-size: 18px;
    }
}
.source-link:hover {
    text-decoration: underline;
}
 {
    text-decoration: underline;
}

            a {
                color: #79aaff;
            }

            .error {
                color: #ff8888;
            }
        
.navbar {
    display: flex;
    align-items: center;
    gap: 28px;
}

.navbar a {
    color: #aab8d2;
    text-decoration: none;
    font-size: 14px;
    font-weight: bold;
    transition: color 0.2s ease;
}

.navbar a:hover,
.navbar a.active {
    color: #78aaff;
}
/* MOBILE RESPONSIVE IMPROVEMENTS */
@media (max-width: 768px) {
    body {
        overflow-x: hidden;
    }

    header {
        padding: 15px 5%;
        flex-wrap: wrap;
        gap: 12px;
    }

    .logo {
        font-size: 21px;
    }

    .navbar {
        gap: 8px;
    }

    .navbar a {
        font-size: 13px;
        padding: 8px;
    }

    .status {
        display: none;
    }

    .container {
        width: 92%;
        margin: 22px auto;
    }

    .hero {
        padding: 22px 18px;
    }

    .hero h1 {
        font-size: clamp(23px, 6vw, 30px);
        line-height: 1.3;
    }

    .hero p {
        font-size: 14px;
    }

    .stats {
        grid-template-columns: 1fr;
        gap: 12px;
        margin: 18px 0;
    }

    .stat {
        padding: 17px;
    }

    .stat h2 {
        font-size: 25px;
    }

    .search-area {
        margin: 25px 0;
    }

    .search-area form {
        display: flex;
        flex-direction: column;
        gap: 10px;
    }

    .search-area input,
    .search-area select,
    .search-area button {
        width: 100%;
        min-width: 0;
        min-height: 46px;
    }

    .article {
        padding: 18px;
    }

    .article h3 {
        font-size: 17px;
    }

    .description {
        font-size: 13px;
    }

    .section-heading {
        margin: 24px 0 15px;
    }

    footer {
        padding: 25px 15px;
    }
}

@media (max-width: 380px) {
    .navbar {
        gap: 3px;
    }

    .navbar a {
        font-size: 12px;
        padding: 7px 6px;
    }

    .hero h1 {
        font-size: 22px;
    }
}
        </style>
    </head>

    <body>
        
<header style="display:flex; justify-content:space-between; align-items:center; padding:20px 6%; border-bottom:1px solid #252d43;">
    <div class="logo">NewsMind <span>AI.</span></div>

    <nav class="navbar">
        <a href="/">Home</a>
        <a href="/research" class="active">AI Research</a>
    </nav>
</header>

        <div class="container">

            <h1>NewsMind <span style="color:#79aaff">AI.</span></h1>

            <p>Global News Research Assistant</p>

            <p>
                Ask a question about news stored in your database.
            </p>

            <form method="POST">
                <input
                    name="topic"
                    placeholder="Enter a topic, e.g. Israel"
                    value="{{ topic }}"
                    required
                >
                <button type="submit">Research</button>
            </form>

            {% if error %}
                <div class="card error">{{ error }}</div>
            {% endif %}

            {% if report %}
                <div class="card">
                    <h2 class="report-heading">AI Research Report</h2>
                   
<div class="report-meta">
    <span class="meta-badge">
        Research topic: {{ topic }}
    </span>

    <span class="meta-badge">
        Matching articles: {{ sources|length }}
    </span>
</div>

                    <div class="report" id="report-content">{{ report }}</div>
                </div>
            {% endif %}

            {% if sources %}
                <div class="card">
                    <h2>Original Sources</h2>

                   
{% for source in sources %}
    <div class="source-item">
        <p class="source-title">
            <strong>[{{ loop.index }}]</strong>
            {{ source.publisher }}: {{ source.title }}
        </p>

        <a class="source-link"
           href="{{ source.link }}"
           target="_blank"
           rel="noopener noreferrer">
            Read original article
        </a>
    </div>
        {% endfor %}

    </div>
{% endif %}

            <p style="margin-top:35px">
                <a href="/">← Back to News Dashboard</a>
            </p>

        </div>
    
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/dompurify@3.2.6/dist/purify.min.js"></script>

<script>
document.addEventListener("DOMContentLoaded", function () {
    const report = document.getElementById("report-content");

    if (report && window.marked && window.DOMPurify) {
        const markdown = report.textContent;
        const formatted = marked.parse(markdown);

        report.innerHTML = DOMPurify.sanitize(formatted);
    }
});
</script>

    </body>
    </html>
    """, report=report, sources=sources, error=error, topic=topic)

if __name__ == "__main__":
    print("NewsMind AI website is starting...")
    print("Open http://127.0.0.1:5000 in your browser")

    app.run(
        debug=not bool(os.environ.get("VERCEL")),
        host="127.0.0.1",
        port=5000
    )

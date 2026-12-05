
import sqlite3
import json
import urllib.request
from datetime import datetime, timezone

def classify_category(title, description):
    prompt = f"""
    Classify this news article into exactly ONE category.

    Categories:
    Politics, Business, Technology & AI, Science,
    Sports, Entertainment, Health, World Affairs, General.

    Headline: {title}
    Description: {description}

    Return ONLY the category name.
    """

    payload = {
        "model": "qwen2.5:3b",
        "prompt": prompt,
        "stream": False
    }

    try:
        request = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))

        category = result.get("response", "").strip()
        print("AI RAW RESPONSE:", repr(category))

        allowed = [
            "Politics", "Business", "Technology & AI",
            "Science", "Sports", "Entertainment",
            "Health", "World Affairs", "General"
        ]

        for item in allowed:
            if category.lower().strip(" .") == item.lower():
                return item

        return "General"

    except Exception as error:
        print("AI categorisation error:", error)
        return "General"

DATABASE_NAME = "newsmind.db"
NEWS_FILE = "news_data.json"


def save_news():
    # Connect to the database
    connection = sqlite3.connect(DATABASE_NAME)
    cursor = connection.cursor()

    # Create the articles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publisher TEXT,
            title TEXT NOT NULL,
            description TEXT,
            link TEXT NOT NULL UNIQUE,
            published TEXT,
            collected_at TEXT
        )
    """)

    # Add category column if it does not exist
    cursor.execute("PRAGMA table_info(articles)")
    columns = [column[1] for column in cursor.fetchall()]

    if "category" not in columns:
        cursor.execute(
            "ALTER TABLE articles ADD COLUMN category TEXT"
        )

    connection.commit()

    # Read collected news
    try:
        with open(NEWS_FILE, "r", encoding="utf-8") as file:
            articles = json.load(file)
    except FileNotFoundError:
        print("News file not found. Run news_collector.py first.")
        connection.close()
        return
    except json.JSONDecodeError:
        print("News file contains invalid JSON.")
        connection.close()
        return

    added = 0
    duplicates = 0

    # Insert articles without repeating existing links
    
    
    for article in articles:
        try:
            publisher = article.get("publisher", "")
            title = article.get("title", "")
            description = article.get("description", "")
            link = article.get("link", "")

            # Check whether the article already exists
            cursor.execute(
                "SELECT 1 FROM articles WHERE link = ?",
                (link,)
            )

            if cursor.fetchone():
                # Update existing article description if available
                if description:
                    cursor.execute(
                        "UPDATE articles SET description = ? WHERE link = ?",
                        (description, link)
                    )

                duplicates += 1
                continue

            # Ask Ollama AI to classify the article
            category = classify_category(title, description)

            # Insert new article
            cursor.execute("""
                INSERT OR IGNORE INTO articles
                (publisher, title, description, link,
                 published, collected_at, category)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                publisher,
                title,
                description,
                link,
                article.get("published", ""),
                datetime.now(timezone.utc).isoformat(),
                category
            ))

            if cursor.rowcount == 1:
                added += 1
            else:
                duplicates += 1

        except sqlite3.Error as error:
            print("Article storage error:", error)


    
    # Categorise existing articles with missing categories
    cursor.execute("""
        SELECT id, title, description
        FROM articles
        WHERE category IS NULL OR category = ''
        LIMIT 100
    """)

    uncategorised = cursor.fetchall()

    print("\n===== AI CATEGORISATION =====")

    for article_id, title, description in uncategorised:
        category = classify_category(title, description)

        cursor.execute("""
            UPDATE articles
            SET category = ?
            WHERE id = ?
        """, (category, article_id))

        print(f"{category}: {title}")

    print("Articles categorised:", len(uncategorised))

    connection.commit()

    # Count all stored articles
    cursor.execute("SELECT COUNT(*) FROM articles")
    total = cursor.fetchone()[0]

    print("\n========== NEWSMIND DATABASE ==========")
    print("New articles saved:", added)
    print("Duplicate articles skipped:", duplicates)
    print("Total articles in database:", total)
    print("Database location:", DATABASE_NAME)
    print("\nDATABASE SUCCESSFULLY UPDATED!")

    connection.close()


if __name__ == "__main__":
    save_news()

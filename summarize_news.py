
import sqlite3
import json
import urllib.request

DATABASE = "newsmind.db"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"


def summarize_article(article):

    publisher, title, description, link, published = article

    prompt = f"""
You are NewsMind AI, a careful global news research assistant.

Analyse the following news article information.

PUBLISHER: {publisher}
HEADLINE: {title}
DESCRIPTION: {description}
PUBLICATION DATE: {published}

Instructions:
1. Explain the story in simple English.
2. Identify the main development.
3. Explain why it matters.
4. Use only the supplied information.
5. Do not invent facts, quotes or details.
6. If information is insufficient, say so clearly.
7. Do not claim this article has been independently verified.

Write a concise summary with clear headings.
"""

    data = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=240) as response:
        result = json.loads(response.read().decode("utf-8"))

    print("\n========== AI NEWS SUMMARY ==========")
    print("\nHeadline:", title)
    print("Publisher:", publisher)
    print("Published:", published)
    print("\nAI ANALYSIS:\n")
    print(result["message"]["content"])
    print("\nOriginal article:", link)
    print("\n=====================================")


def main():

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT publisher, title, description, link, published
        FROM articles
        ORDER BY id DESC
        LIMIT 3
    """)

    articles = cursor.fetchall()
    connection.close()

    if not articles:
        print("No articles found in the database.")
        return

    print("NewsMind AI is researching", len(articles), "articles...")

    for article in articles:
        try:
            summarize_article(article)

        except Exception as error:
            print("Could not analyse this article:", error)


if __name__ == "__main__":
    main()

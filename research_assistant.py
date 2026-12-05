
import sqlite3
import json
import urllib.request

DATABASE = "newsmind.db"
MODEL = "qwen2.5:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"


def search_news(topic):

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    search_term = f"%{topic}%"

    cursor.execute("""
        SELECT publisher, title, description, link, published
        FROM articles
        WHERE title LIKE ?
        OR description LIKE ?
        ORDER BY id DESC
        LIMIT 8
    """, (search_term, search_term))

    articles = cursor.fetchall()
    connection.close()

    return articles


def ask_ai(question, articles):

    if not articles:
        print("\nNo matching articles found in your database.")
        print("Try another topic or collect more news first.")
        return

    research_material = ""

    for number, article in enumerate(articles, start=1):

        publisher, title, description, link, published = article

        research_material += f"""
SOURCE [{number}]
Publisher: {publisher}
Headline: {title}
Description: {description}
Published: {published}
Article URL: {link}

"""

    prompt = f"""
You are NewsMind AI, a careful global news research assistant.

USER QUESTION:
{question}

AVAILABLE NEWS ARTICLES:
{research_material}

YOUR TASK:

1. Answer using only the supplied articles.
2. Explain the relevant developments in simple English.
3. Identify important similarities or differences between reports.
4. Mention when the available information is insufficient.
5. Never invent facts or claim independent verification.
6. Cite supporting articles using [1], [2], etc.
7. Distinguish reported allegations from established facts.

At the end, provide a short conclusion.

Remember: These are collected articles, not independently
verified evidence.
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

    print("\n========== NEWSMIND AI RESEARCH ==========")
    print("\nYour question:", question)
    print("\nArticles found:", len(articles))
    print("\nAI RESEARCH REPORT:\n")
    print(result["message"]["content"])

    print("\n========== ORIGINAL SOURCES ==========")

    for number, article in enumerate(articles, start=1):
        print(f"\n[{number}] {article[1]}")
        print("Publisher:", article[0])
        print("Link:", article[3])

    print("\n========== RESEARCH COMPLETED ==========")


def main():

    print("\n===================================")
    print("       NEWSMIND AI RESEARCH")
    print("===================================")

    question = input("\nWhat would you like to research? ")

    if not question.strip():
        print("Please enter a research question.")
        return

    print("\nSearching your news database...")

    articles = search_news(question)

    print("Found", len(articles), "matching articles.")

    try:
        ask_ai(question, articles)

    except Exception as error:
        print("\nResearch error:", error)


if __name__ == "__main__":
    main()

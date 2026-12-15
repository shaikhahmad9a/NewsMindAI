import json
import urllib.request
import xml.etree.ElementTree as ET
import re
from html import unescape

NEWS_SOURCES = {
    # INTERNATIONAL NEWS
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
    "NPR World": "https://feeds.npr.org/1004/rss.xml",
    "DW News": "https://rss.dw.com/rdf/rss-en-all",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "France 24": "https://www.france24.com/en/rss",
    "New York Times World": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "CBC World": "https://www.cbc.ca/webfeed/rss/rss-world",
    
    # JAPAN NEWS
    "The Japan Times": "https://www.japantimes.co.jp/feed/",
    "Kyodo News": "https://english.kyodonews.net/rss/all.xml",
    "Japan Today": "https://japantoday.com/feed",
        # UNITED STATES NEWS
    "ABC News": "https://abcnews.go.com/abcnews/usheadlines",
    "CBS News": "https://www.cbsnews.com/latest/rss/us",
    "NBC News": "https://feeds.nbcnews.com/nbcnews/public/news",
    "PBS NewsHour": "https://www.pbs.org/newshour/feeds/rss/headlines",
    "Politico": "https://rss.politico.com/politics-news.xml",
    "The Hill": "https://thehill.com/feed/",

    # BUSINESS AND ECONOMY
    "NPR Business": "https://feeds.npr.org/1006/rss.xml",
    "CBC Business": "https://www.cbc.ca/webfeed/rss/rss-business",

    # TECHNOLOGY AND AI
    "BBC Technology": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "TechCrunch": "https://techcrunch.com/feed/",
    "Wired": "https://www.wired.com/feed/rss",

    # SCIENCE
    "NPR Science": "https://feeds.npr.org/1007/rss.xml",

    # SPORTS
        # SPORTS
    "France 24 Sports": "https://www.france24.com/en/sport/rss",
    "ESPNcricinfo": "https://www.espncricinfo.com/rss/content/story/feeds/0.xml"
}



def collect_news():
    articles = []

    for publisher, feed_url in NEWS_SOURCES.items():
        print(f"\nCollecting news from {publisher}...")

        try:
            request = urllib.request.Request(
                feed_url,
                headers={"User-Agent": "NewsMindAI/1.0"}
            )

            with urllib.request.urlopen(request, timeout=20) as response:
                xml_data = response.read()

            root = ET.fromstring(xml_data)

            items = root.findall(".//item")
            collected_count = 0

            for item in items:
                title = item.findtext("title", default="").strip()
                link = item.findtext("link", default="").strip()

                raw_description = item.findtext(
                    "description", default=""
                ).strip()

                description = unescape(raw_description)
                description = re.sub(r"<[^>]*>", " ", description)
                description = re.sub(
                    r"&[a-zA-Z0-9#]+;", " ", description
                )
                description = re.sub(r"\s+", " ", description).strip()

                published = item.findtext(
                    "pubDate", default=""
                ).strip()

                if title and link:
                    articles.append({
                        "publisher": publisher,
                        "title": title,
                        "description": description,
                        "link": link,
                        "published": published
                    })
                    collected_count += 1

            print(
                f"Successfully collected {collected_count} "
                f"articles from {publisher}."
            )

        except Exception as error:
            print(f"Could not collect from {publisher}: {error}")

    return articles



if __name__ == "__main__":
    news = collect_news()

    print("\n========== GLOBAL NEWS ==========")

    for number, article in enumerate(news, start=1):
        print(f"\n{number}. {article['title']}")
        print(f"Publisher: {article['publisher']}")
        print(f"Published: {article['published']}")
        print(f"Link: {article['link']}")

    print(f"\nTotal articles collected: {len(news)}")


    print("\n========== SOURCE REPORT ==========")

    source_counts = {}

    for article in news:
        publisher = article["publisher"]
        source_counts[publisher] = source_counts.get(publisher, 0) + 1

    for publisher, count in source_counts.items():
        print(f"{publisher}: {count} articles")

    print(f"\nWorking publishers: {len(source_counts)}")

    with open("news_data.json", "w", encoding="utf-8") as file:
        json.dump(news, file, indent=4, ensure_ascii=False)

    print("\nNews successfully saved to news_data.json")



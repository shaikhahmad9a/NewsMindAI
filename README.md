# NewsMindAI
### AI-Powered News Research and Intelligence Platform

NewsMindAI is a web-based news research platform that collects news from multiple publishers, searches live news through Google News RSS, organises articles into categories, and uses AI to generate structured research reports.

## Live Website

https://newsmindai-nine.vercel.app

## Features

- News collection from multiple international publishers using RSS feeds.
- Live topic-based news search using Google News RSS.
- Publisher identification and original article links.
- Keyword-based news relevance scoring.
- Automatic category detection for news articles.
- Category filters for Sports, Business, Technology & AI, Politics, Science, Health, Entertainment and World Affairs.
- AI-generated research reports with numbered source citations.
- Source comparison and identification of information gaps.
- Responsive web interface.
- Local AI support through Ollama and online AI support through Google Gemini.

## Technology Stack

- **Backend:** Python, Flask
- **Frontend:** HTML, CSS
- **Database:** SQLite
- **Local AI:** Ollama, Qwen 2.5 3B
- **Online AI:** Google Gemini API
- **News Sources:** RSS feeds, Google News RSS
- **Deployment:** GitHub and Vercel

## How It Works

1. NewsMindAI collects articles from configured RSS publishers.
2. Articles are stored in a JSON snapshot and a local SQLite database.
3. Users can search news by keywords and filter articles by category.
4. The research feature searches stored articles and live Google News RSS results.
5. Matching articles are ranked using keyword-based relevance scoring.
6. Duplicate article links are removed.
7. Selected headlines and descriptions are provided to an AI model.
8. The AI generates a structured research report with source citations and information gaps.

## Local Installation

### Requirements

- Python 3
- Git
- Ollama
- Qwen 2.5 3B model

### Setup

Clone the repository:

```bash
git clone https://github.com/shaikhahmad9a/NewsMindAI.git
cd NewsMindAI


# NewsMindAI

### AI-Powered News Research Assistant

NewsMindAI is a Python-based news research platform that combines live news collection, keyword-based relevance scoring, and locally powered AI to generate structured research reports.

## Features

- Live news search using Google News RSS.
- News collection from multiple publishers.
- Publisher identification and source links.
- Keyword-based relevance scoring and ranking.
- AI-generated research reports.
- Source citations and original article links.
- Local AI inference using Ollama.

## Technology Stack

- Python
- Flask
- SQLite
- Ollama
- Qwen 2.5 3B
- HTML, CSS and JavaScript
- Google News RSS

## How It Works

1. Users enter a topic to research.
2. NewsMindAI searches its local database and Google News RSS.
3. Articles are combined and duplicate links are removed.
4. A keyword-based scoring system ranks relevant articles.
5. Selected article headlines and descriptions are provided to the local AI model.
6. The AI generates a structured research report with source citations.

## Installation

### Requirements

- Python
- Ollama
- Qwen 2.5 3B model

### Setup

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd NewsMindAI
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

Install Flask:

```bash
pip install flask
```

Install and start Ollama, then download the model:

```bash
ollama pull qwen2.5:3b
```

Run the application:

```bash
python app.py
```

Open:

http://127.0.0.1:5000

## Important Limitations

- News search depends on available RSS feeds and Google News results.
- Relevance scoring uses keyword matching, not semantic understanding.
- AI reports use collected headlines and descriptions, not necessarily full articles.
- AI-generated reports may contain errors.
- Multiple articles do not automatically establish independent verification.
- Local Ollama is required to generate AI reports.

## Project Status

Developed as an independent AI and news research project.

## Future Improvements

- Better contextual news relevance.
- Independent source corroboration.
- Duplicate story detection.
- Improved research performance.
- Public deployment.

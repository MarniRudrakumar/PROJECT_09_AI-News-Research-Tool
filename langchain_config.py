
import os
from dotenv import load_dotenv
from newsapi import NewsApiClient
from groq import Groq
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langdetect import detect, LangDetectException

# Load .env from the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_STT_MODEL = os.getenv(
    "GROQ_STT_MODEL", "whisper-large-v3-turbo"
)

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

if not NEWS_API_KEY:
    raise ValueError("NEWS_API_KEY is missing in .env")

# Groq clients
groq_client = Groq(api_key=GROQ_API_KEY)

groq = ChatGroq(
    api_key=GROQ_API_KEY,
    model=GROQ_MODEL,
    temperature=0.2
)

# NewsAPI client
newsapi = NewsApiClient(api_key=NEWS_API_KEY)


def transcribe_audio(audio_bytes, file_name="voice_query.wav"):
    """Convert recorded speech into text."""
    result = groq_client.audio.transcriptions.create(
        file=(file_name, audio_bytes),
        model=GROQ_STT_MODEL,
        response_format="json",
        temperature=0.0
    )

    return (result.text or "").strip()


def detect_language(article):
    """Detect the language of an article."""
    title = article.get("title") or ""
    description = article.get("description") or ""
    article_text = title + " " + description

    if not article_text.strip():
        return "Unknown"

    try:
        return detect(article_text)
    except LangDetectException:
        return "Unknown"


def get_news_articles(query, from_date=None, to_date=None):
    """Fetch news articles from NewsAPI."""
    response = newsapi.get_everything(
        q=query,
        sort_by="publishedAt",
        page_size=10,
        from_param=from_date,
        to=to_date
    )

    return response.get("articles", [])


def summarize_articles(articles):
    """Prepare article information for the AI model."""
    summaries = []

    for index, article in enumerate(articles, start=1):
        title = article.get("title") or "Unavailable"
        description = (
            article.get("description") or "Description unavailable"
        )
        source = (
            (article.get("source") or {}).get("name")
            or "Unknown source"
        )
        published_date = article.get("publishedAt") or "Unknown"
        url = article.get("url") or ""
        language = detect_language(article)

        summaries.append(
            f"Article {index}\n"
            f"Title: {title}\n"
            f"Description: {description}\n"
            f"Language: {language}\n"
            f"Source: {source}\n"
            f"Published: {published_date}\n"
            f"URL: {url}\n"
        )

    return "\n\n".join(summaries)


template = """
You are an AI assistant helping an equity research analyst.

Research Query:
{query}

News Articles:
{summaries}

Prepare a clear research report with these sections:

1. Executive Summary
2. Key News Developments
3. Potential Business or Market Implications
4. Relevant Risks and Uncertainties
5. Sources and Article Links

Rules:
- Use only the information in the supplied articles.
- Do not invent facts, statistics, or sources.
- Separate reported facts from possible implications.
- Mention when the available information is insufficient.
- Use simple, professional language.
"""

prompt = PromptTemplate(
    template=template,
    input_variables=["query", "summaries"]
)

llm_chain = prompt | groq | StrOutputParser()

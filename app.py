
import os
import io
import csv
import json
import hashlib
from datetime import date, timedelta
from xml.sax.saxutils import escape

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from newsapi import NewsApiClient
from langdetect import detect

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch


# =====================================================
# 1. APPLICATION CONFIGURATION
# =====================================================

load_dotenv(override=True)

st.set_page_config(
    page_title="AI News Research Tool",
    page_icon="📰",
    layout="wide"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_STT_MODEL = "whisper-large-v3-turbo"

if not GROQ_API_KEY:
    st.error("GROQ_API_KEY is missing in your .env file.")
    st.stop()

if not NEWS_API_KEY:
    st.error("NEWS_API_KEY is missing in your .env file.")
    st.stop()

groq_client = Groq(api_key=GROQ_API_KEY)
news_client = NewsApiClient(api_key=NEWS_API_KEY)


# =====================================================
# 2. SESSION STATE
# =====================================================

defaults = {
    "articles": [],
    "report": "",
    "search_query": "",
    "searched_query": "",
    "last_audio_hash": None,
    "research_status": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 3. LANGUAGE DETECTION
# =====================================================

def detect_language(text):

    try:
        return detect(text)

    except Exception:
        return "Unknown"


# =====================================================
# 4. VOICE TRANSCRIPTION
# =====================================================

def transcribe_audio(audio_bytes):

    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = "voice_query.wav"

    result = groq_client.audio.transcriptions.create(
        file=audio_file,
        model=GROQ_STT_MODEL,
        response_format="text"
    )

    if isinstance(result, str):
        return result.strip()

    return getattr(result, "text", "").strip()


# =====================================================
# 5. NEWS SEARCH
# =====================================================

def get_news_articles(query, from_date, to_date):

    response = news_client.get_everything(
        q=query,
        from_param=from_date.strftime("%Y-%m-%d"),
        to=to_date.strftime("%Y-%m-%d"),
        language="en",
        sort_by="relevancy",
        page_size=20
    )

    return response.get("articles", [])


# =====================================================
# 6. ARTICLE SUMMARIZATION
# =====================================================

def summarize_articles(articles):

    summaries = []

    for index, article in enumerate(articles, start=1):

        title = article.get("title") or "No title"

        description = (
            article.get("description") or ""
        )

        content = article.get("content") or ""

        source = article.get(
            "source", {}
        ).get("name", "Unknown")

        summaries.append(f"""
ARTICLE {index}

Title: {title}

Source: {source}

Description: {description}

Content: {content}
""")

    return "\n\n".join(summaries)


# =====================================================
# 7. AI RESEARCH REPORT
# =====================================================

def generate_research_report(query, summaries):

    response = groq_client.chat.completions.create(

        model=GROQ_MODEL,

        messages=[

            {
                "role": "system",

                "content": """
You are a professional AI news research assistant.

Analyze the provided news articles and generate
a detailed professional research report.

Use the following sections:

1. Executive Summary
2. Introduction
3. Background
4. Key Findings
5. Latest Developments
6. Different Perspectives
7. Impact and Implications
8. Challenges
9. Future Outlook
10. Conclusion
11. References

Instructions:

- Use professional and simple English.
- Use only information supported by the articles.
- Do not invent facts or statistics.
- Identify conflicting information.
- Explain developments clearly.
- Mention source names where available.
- State when information is insufficient.
"""
            },

            {
                "role": "user",

                "content": f"""
Research Topic: {query}

News Articles:

{summaries}

Prepare a complete research report.
"""
            }

        ],

        temperature=0.2,
        max_completion_tokens=4000
    )

    return response.choices[0].message.content


# =====================================================
# 8. COMPLETE RESEARCH WORKFLOW
# =====================================================

def perform_research(query, from_date, to_date):

    query = query.strip()

    if not query:
        st.warning("Please enter a research topic.")
        return

    st.session_state.search_query = query

    # Clear previous results
    st.session_state.report = ""
    st.session_state.articles = []
    st.session_state.research_status = False

    try:

        with st.spinner("🔎 Searching news articles..."):

            articles = get_news_articles(
                query,
                from_date,
                to_date
            )

        if not articles:

            st.warning(
                "No news articles found. "
                "Try another topic or date range."
            )

            return

        st.session_state.articles = articles

        with st.spinner(
            "🤖 AI is analyzing articles and generating your report..."
        ):

            summaries = summarize_articles(articles)

            report = generate_research_report(
                query,
                summaries
            )

        if not report:

            st.error("AI returned an empty research report.")
            return

        st.session_state.report = report

        st.session_state.searched_query = query

        st.session_state.research_status = True

        st.success("Research completed successfully!")

    except Exception as e:

        st.error(f"Research failed: {e}")


# =====================================================
# 9. TXT REPORT GENERATION
# =====================================================

def create_txt():

    report = f"""
AI NEWS RESEARCH REPORT

Research Topic: {st.session_state.searched_query}

Generated Date: {date.today()}

========================================

{st.session_state.report}

========================================

Total Articles: {len(st.session_state.articles)}

NEWS SOURCES:

"""

    for index, article in enumerate(
        st.session_state.articles,
        start=1
    ):

        report += f"""
{index}. {article.get('title', 'No title')}

Source: {article.get('source', {}).get('name', 'Unknown')}

URL: {article.get('url', '')}

"""

    return report


# =====================================================
# 10. PDF REPORT GENERATION
# =====================================================

def create_pdf():

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        textColor=colors.darkblue,
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = styles["BodyText"]

    story = []

    story.append(
        Paragraph(
            "AI NEWS RESEARCH REPORT",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "<b>Research Topic:</b> "
            + escape(st.session_state.searched_query),
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Generated Date:</b> {date.today()}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Total Articles:</b> {len(st.session_state.articles)}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 25))

    for line in st.session_state.report.splitlines():

        clean_line = line.strip()

        if not clean_line:

            story.append(Spacer(1, 7))

            continue

        if clean_line.startswith("#"):

            heading = clean_line.lstrip("#").strip()

            story.append(
                Paragraph(
                    escape(heading),
                    heading_style
                )
            )

        elif clean_line.startswith("- ") or clean_line.startswith("* "):

            bullet = clean_line[2:].strip()

            story.append(
                Paragraph(
                    "&#8226; " + escape(bullet),
                    body_style
                )
            )

        else:

            story.append(
                Paragraph(
                    escape(clean_line),
                    body_style
                )
            )

            story.append(Spacer(1, 5))

    story.append(PageBreak())

    story.append(
        Paragraph(
            "NEWS ARTICLE REFERENCES",
            styles["Heading1"]
        )
    )

    for index, article in enumerate(
        st.session_state.articles,
        start=1
    ):

        title = escape(
            article.get("title") or "No title"
        )

        source = escape(
            article.get("source", {}).get("name", "Unknown")
        )

        url = escape(
            article.get("url") or ""
        )

        story.append(
            Paragraph(
                f"<b>{index}. {title}</b>",
                styles["Normal"]
            )
        )

        story.append(
            Paragraph(
                f"Source: {source}",
                styles["Normal"]
            )
        )

        if url:

            story.append(
                Paragraph(
                    f"URL: {url}",
                    styles["Normal"]
                )
            )

        story.append(Spacer(1, 12))

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================================
# 11. CSV ARTICLE DOWNLOAD
# =====================================================

def create_csv():

    buffer = io.StringIO()

    writer = csv.writer(buffer)

    writer.writerow([
        "Title",
        "Source",
        "Author",
        "Published Date",
        "Description",
        "URL"
    ])

    for article in st.session_state.articles:

        writer.writerow([

            article.get("title", ""),

            article.get(
                "source", {}
            ).get("name", ""),

            article.get("author", ""),

            article.get("publishedAt", ""),

            article.get("description", ""),

            article.get("url", "")

        ])

    return buffer.getvalue().encode("utf-8-sig")


# =====================================================
# 12. JSON ARTICLE DOWNLOAD
# =====================================================

def create_json():

    return json.dumps(
        st.session_state.articles,
        indent=4,
        ensure_ascii=False
    )


# =====================================================
# 13. DOWNLOAD SECTION
# IMPORTANT: ONLY ONE INSTANCE OF EACH BUTTON
# =====================================================

def download_dashboard():

    if not st.session_state.report:
        return

    st.markdown("---")

    st.header("📥 Research Downloads")

    st.success(
        "Your research report is ready! "
        "Choose your preferred download format."
    )

    st.caption(
        f"Research Topic: {st.session_state.searched_query}"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(

            label="📄 DOWNLOAD PDF REPORT",

            data=create_pdf(),

            file_name="AI_Research_Report.pdf",

            mime="application/pdf",

            use_container_width=True,

            key="unique_pdf_download"

        )

    with col2:

        st.download_button(

            label="📝 DOWNLOAD TXT REPORT",

            data=create_txt(),

            file_name="AI_Research_Report.txt",

            mime="text/plain",

            use_container_width=True,

            key="unique_txt_download"

        )

    col3, col4 = st.columns(2)

    with col3:

        st.download_button(

            label="📊 DOWNLOAD CSV ARTICLES",

            data=create_csv(),

            file_name="Research_Articles.csv",

            mime="text/csv",

            use_container_width=True,

            key="unique_csv_download"

        )

    with col4:

        st.download_button(

            label="📁 DOWNLOAD JSON DATA",

            data=create_json(),

            file_name="Research_Data.json",

            mime="application/json",

            use_container_width=True,

            key="unique_json_download"

        )


# =====================================================
# 14. MAIN DASHBOARD HEADER
# =====================================================

st.title("📰 AI NEWS RESEARCH TOOL")

st.markdown("""
### AI-Powered News Research and Analysis

Search news topics, record your voice, generate
AI research reports and download your results.
""")

st.markdown("---")


# =====================================================
# 15. SIDEBAR SETTINGS
# =====================================================

st.sidebar.title("⚙️ Research Settings")

today = date.today()

from_date = st.sidebar.date_input(
    "From Date",
    value=today - timedelta(days=7),
    max_value=today
)

to_date = st.sidebar.date_input(
    "To Date",
    value=today,
    min_value=from_date,
    max_value=today
)

st.sidebar.markdown("---")

st.sidebar.write("AI Model:", GROQ_MODEL)

st.sidebar.write("Voice Model:", GROQ_STT_MODEL)

st.sidebar.markdown("---")

st.sidebar.info(
    "AI News Research Tool\n\n"
    "Python | Streamlit | Groq | NewsAPI"
)


# =====================================================
# 16. VOICE SEARCH
# =====================================================

st.header("🎤 Voice Research Search")

st.write(
    "Record your voice. After recording, "
    "the application automatically converts "
    "your speech into text and starts research."
)

audio_data = st.audio_input(
    "Click here to record your research query",
    key="voice_recorder"
)

if audio_data is not None:

    audio_bytes = audio_data.getvalue()

    audio_hash = hashlib.sha256(
        audio_bytes
    ).hexdigest()

    if audio_hash != st.session_state.last_audio_hash:

        st.session_state.last_audio_hash = audio_hash

        try:

            with st.spinner(
                "🎤 Converting voice into text..."
            ):

                recognized_text = transcribe_audio(
                    audio_bytes
                )

            if recognized_text:

                st.success(
                    "Voice transcription successful!"
                )

                st.write(
                    "**Recognized Research Topic:**",
                    recognized_text
                )

                st.session_state.search_query = recognized_text

                perform_research(
                    recognized_text,
                    from_date,
                    to_date
                )

                st.rerun()

            else:

                st.warning(
                    "No speech detected. Please record again."
                )

        except Exception as e:

            st.error(
                f"Voice transcription error: {e}"
            )


# =====================================================
# 17. MANUAL RESEARCH SEARCH
# =====================================================

st.markdown("---")

st.header("🔎 Manual Research Search")

with st.form("manual_research_form"):

    query = st.text_input(

        "Enter your research topic",

        value=st.session_state.search_query,

        placeholder=(
            "Example: Artificial Intelligence in Healthcare"
        )

    )

    search_button = st.form_submit_button(

        "🔍 SEARCH AND GENERATE AI REPORT",

        use_container_width=True

    )

if search_button:

    perform_research(
        query,
        from_date,
        to_date
    )

    st.rerun()


# =====================================================
# 18. DOWNLOAD SECTION AT TOP
# This is the ONLY call to download_dashboard()
# =====================================================

if st.session_state.report:

    download_dashboard()


# =====================================================
# 19. AI RESEARCH REPORT
# =====================================================

if st.session_state.report:

    st.markdown("---")

    st.header("📑 AI Research Report")

    st.write(
        "**Research Topic:**",
        st.session_state.searched_query
    )

    st.markdown(
        st.session_state.report
    )


# =====================================================
# 20. NEWS ARTICLE RESULTS
# =====================================================

if st.session_state.articles:

    st.markdown("---")

    st.header("📰 Research News Articles")

    st.write(
        f"Total Articles Found: "
        f"{len(st.session_state.articles)}"
    )

    for index, article in enumerate(
        st.session_state.articles,
        start=1
    ):

        title = article.get("title") or "Untitled Article"

        with st.expander(
            f"{index}. {title}"
        ):

            source = article.get(
                "source", {}
            ).get("name", "Unknown")

            st.write(
                "**Source:**",
                source
            )

            st.write(
                "**Author:**",
                article.get("author") or "Unknown"
            )

            st.write(
                "**Published:**",
                article.get("publishedAt") or "Unknown"
            )

            description = (
                article.get("description")
                or "No description available."
            )

            st.write(
                "**Description:**",
                description
            )

            st.write(
                "**Detected Language:**",
                detect_language(
                    description
                )
            )

            url = article.get("url")

            if url:

                st.markdown(
                    f"[Read Full Article]({url})"
                )


# =====================================================
# 21. FOOTER
# =====================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center;">

        <h3>📰 AI News Research Tool</h3>

        <p>
        AI-Powered News Research and Analysis
        </p>

        <p>
        Python | Streamlit | Groq AI | NewsAPI
        </p>

    </div>
    """,
    unsafe_allow_html=True
)

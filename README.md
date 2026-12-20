# News Research Tool

## 1. Project Overview

The News Research Tool is an AI-powered application designed to retrieve and summarize recent news articles based on user research queries.

It helps equity research analysts understand important news developments, business implications, and potential risks.

## 2. Technologies Used

- Python – Main programming language
- Streamlit – Web application interface
- NewsAPI – Retrieves news articles
- LangChain – Connects the prompt and language model
- Groq – Provides the AI language model
- python-dotenv – Manages environment variables

## 3. Project Structure

```text
news_research_tool/
│
├── app.py
├── langchain_config.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## 4. Installation

Install Python and open the project folder in VS Code.

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## 5. API Configuration

Create a `.env` file in the project folder.

Add your API credentials:

```text
GROQ_API_KEY=your-groq-api-key
NEWS_API_KEY=your-newsapi-key
GROQ_MODEL=openai/gpt-oss-120b
```

Replace the example API key values with your own credentials.

Never share or upload API keys publicly.

## 6. How to Run the Application

Open the terminal in the project folder and execute:

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal, usually:

```text
http://localhost:8501
```

## 7. Application Workflow

1. User enters a research query.
2. Streamlit receives the query.
3. NewsAPI retrieves relevant news articles.
4. Python processes article metadata.
5. LangChain prepares the prompt.
6. Groq generates an AI-powered summary.
7. Streamlit displays the summary and article details.

## 8. Usage

Enter a company, industry, or market topic in the search box.

Examples:

- Artificial intelligence investments
- Electric vehicle market
- Semiconductor industry
- Reliance Industries
- Global supply chain disruptions

Click the Get News button to retrieve and summarize related articles.

## 9. Limitations

- News retrieval depends on the NewsAPI plan and availability.
- Article descriptions may not contain the complete article.
- Summary quality depends on the retrieved article information and language model.
- AI-generated information should be verified against original sources.
- API limits and network connectivity may affect functionality.

## 10. Security

- Store API keys in the `.env` file.
- Do not commit `.env` to GitHub.
- Use deployment-platform secrets when deploying the application.

## 11. Conclusion

The News Research Tool demonstrates how Python, Streamlit, NewsAPI, LangChain, and Groq can be integrated to build an AI-powered news research application.

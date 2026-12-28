
# AgentFlow AI – Multi-Agent AI Workspace

An intelligent multi-agent AI workspace built with Python, Streamlit, LangGraph and Groq. It brings multiple specialized AI agents together to handle coding assistance, data analysis, research and document-based question answering through a unified interface.

## Overview

AgentFlow AI is designed to provide an organized workspace where different AI agents collaborate to handle different types of user requests.

Instead of relying on a single AI workflow, the application uses specialized agents coordinated through an orchestration layer.

## Key Features

- **Multi-Agent Architecture:** Specialized agents for different tasks.
- **Coding Agent:** Assists with programming-related requests.
- **Data Agent:** Supports data-related tasks and analysis.
- **Research Agent:** Handles research-oriented queries.
- **RAG Agent:** Supports retrieval-based document question answering.
- **Document Processing:** Processes supported PDF, TXT and DOCX documents.
- **Data Processing:** Supports CSV and Excel data files.
- **Memory Service:** Provides conversation-related memory functionality.
- **Interactive UI:** Streamlit-based application interface.
- **LLM Integration:** Uses Groq for AI-powered responses.

## Multi-Agent Architecture

The application uses LangGraph to organize agent workflows.

### Specialized Agents

| Agent | Responsibility |
|---|---|
| Coding Agent | Programming assistance |
| Data Agent | Data analysis tasks |
| Research Agent | Research-related queries |
| RAG Agent | Document-based question answering |
| Orchestrator | Coordinates agent workflows |

### Supporting Services

- LLM Service
- Document Service
- Data Service
- Memory Service
- Vector Service

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Agent Orchestration | LangGraph |
| LLM Provider | Groq |
| Data Processing | Pandas, NumPy |
| Visualization | Matplotlib, Plotly |
| Machine Learning | Scikit-learn |
| Document Processing | PyPDF, python-docx |
| Configuration | Python-dotenv |
| Data Validation | Pydantic |

## Project Structure

```text
AgentFlow-AI/
│
├── agents/
│   ├── __init__.py
│   ├── coding_agent.py
│   ├── data_agent.py
│   ├── orchestrator.py
│   ├── rag_agent.py
│   ├── research_agent.py
│   └── state.py
│
├── services/
│   ├── __init__.py
│   ├── data_service.py
│   ├── document_service.py
│   ├── llm_service.py
│   ├── memory_service.py
│   └── vector_service.py
│
├── utils/
│   ├── __init__.py
│   ├── helpers.py
│   └── validators.py
│
├── sample_data/
│   └── sales.csv
│
├── sample_documents/
│   └── sample.txt
│
├── app.py
├── config.py
├── styles.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Sonali-Karli/AgentFlow-AI.git
cd AgentFlow-AI
```

### 2. Create a virtual environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Configure your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Add any additional credentials required by the configured services.

**Security:** Never upload your `.env` file or expose API keys in the repository.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access the application.

## Example Use Cases

- Get assistance with programming questions.
- Work with uploaded CSV and Excel datasets.
- Ask questions about uploaded documents.
- Perform research-related tasks.
- Interact with specialized AI agents through one workspace.

## Configuration

The application uses centralized configuration through `config.py`.

Environment variables and application settings are managed through Python-dotenv and Streamlit secrets.

## Future Enhancements

- Improved semantic search and retrieval.
- Enhanced multi-agent coordination.
- Advanced conversation memory.
- More data visualization capabilities.
- Improved error handling and monitoring.
- Additional specialized AI agents.

## Author

**Sonali Karli**

Computer Engineering Student | Python Developer | Generative AI Enthusiast

GitHub: [Sonali-Karli](https://github.com/Sonali-Karli)

---

*AgentFlow AI – One Workspace, Multiple Intelligent Agents.*

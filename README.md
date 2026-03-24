# Scientific Knowledge Graph 🧠

A full-stack application that transforms scientific research papers (PDFs) into an interactive Knowledge Graph. By leveraging Large Language Models (LLMs) and Graph Databases, this tool extracts key entities (Concepts, Methods, Datasets) and their relationships, allowing you to intuitively explore, search, and query scientific literature.

![Knowledge Graph Visualization](visualisation%20(3).png)

## ✨ Features

- **📄 PDF Ingestion**: Upload scientific papers in PDF format. The system automatically parses the text, extracts metadata (title, DOI, year), and chunks the document.
- **🤖 LLM-Powered Entity Extraction**: Uses OpenAI models (via OpenRouter) and LangChain to extract scientific entities (`Concepts`, `Methods`, `Datasets`) and their relationships (`INTRODUCES`, `USES_METHOD`, `MENTIONS`).
- **🕸️ Graph Storage**: Stores extracted entities and relationships in a Neo4j Graph Database, preventing duplication and building a vast, interconnected web of knowledge.
- **💬 RAG Question Answering**: Ask natural language questions about the ingested papers. The system dynamically generates Cypher queries to fetch context from the graph and provide accurate answers.
- **🔍 Concept Search**: Search for specific concepts, methods, or datasets and view their direct connections within the graph.
- **📊 Interactive Graph Visualization**: Explore the entire Knowledge Graph visually directly within the Streamlit UI.

## 🏗️ Architecture

- **Frontend**: [Streamlit](https://streamlit.io/) for an interactive and user-friendly web interface.
- **Backend API**: [FastAPI](https://fastapi.tiangolo.com/) for handling uploads, querying the graph, and serving RAG endpoints.
- **Knowledge Graph**: [Neo4j](https://neo4j.com/) for storing and querying complex relationships.
- **LLM Orchestration**: [LangChain](https://python.langchain.com/) for PDF processing, prompt management, and Cypher Query Generation (Graph RAG).
- **Deployment**: [Docker & Docker Compose](https://www.docker.com/) for seamless containerized orchestration.

## 📋 Prerequisites

Before you begin, ensure you have the following installed:
- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/) (Recommended)
- Python 3.11+ (If running locally without Docker)
- An active Neo4j Database (AuraDB or local instance)
- An OpenRouter API Key

## ⚙️ Environment Variables

Create a `.env` file in the root directory and populate it with your credentials:

```env
# Neo4j Database Credentials
NEO4J_URI=neo4j+s://<your-db-id>.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-neo4j-password

# LLM API Key (OpenRouter / OpenAI)
OPENROUTER_API_KEY=your-openrouter-api-key
```

## 🚀 Setup & Installation

### Option 1: Running with Docker (Recommended)

1. Clone the repository and navigate to the project directory.
2. Ensure your `.env` file is properly configured.
3. Build and start the containers using Docker Compose:

```bash
docker-compose up --build -d
```

The application will be accessible at:
- **Streamlit UI**: `http://localhost:8501`
- **FastAPI Docs**: `http://localhost:8000/docs`

To stop the containers:
```bash
docker-compose down
```

### Option 2: Running Locally

1. Create a virtual environment and activate it:
```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

3. Initialize the Neo4j schema (Constraints and Indexes):
```bash
python schema.py
```

4. Start the FastAPI backend:
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

5. In a new terminal, start the Streamlit frontend:
```bash
streamlit run app.py
```

## 📂 Project Structure

```text
├── api/
│   └── main.py              # FastAPI endpoints (/ingest, /ask, /search, /graph)
├── ingestion/
│   ├── entity_extractor.py  # LLM prompt and JSON extraction logic
│   ├── neo4j_client.py      # Neo4j ingestion and Cypher MERGE queries
│   └── pdf_pipeline.py      # PDF parsing, chunking, and merging logic
├── rag/
│   └── qa_chain.py          # LangChain GraphCypherQAChain for QA
├── app.py                   # Streamlit Frontend application
├── schema.py                # Script to initialize Neo4j constraints/indexes
├── docker-compose.yml       # Docker Compose configuration
├── Dockerfile               # Dockerfile for building the Python environment
├── requirements.txt         # Python dependencies
└── .env                     # Environment variables (not tracked by Git)
```

## 💡 Usage

1. **📤 Upload Paper**: Navigate to the "Upload Paper" tab in the Streamlit UI. Upload a scientific PDF. The backend will parse it, extract entities, and store them in Neo4j.
2. **🕸️ Graph View**: Go to the "Graph View" tab to visualize the newly ingested nodes and their relationships.
3. **💬 Ask Question**: Go to the "Ask Question" tab and ask questions like: *"What methods are used in the paper?"* or *"What datasets are mentioned?"*
4. **🔍 Search Concept**: Use the "Search Concept" tab to look up a specific term (e.g., "Attention Mechanism") and see how it connects to other papers and entities.

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

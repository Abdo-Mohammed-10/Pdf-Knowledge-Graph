# api/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from ingestion.pdf_pipeline import ingest_pdf
from rag.qa_chain import ask
from langchain_neo4j import Neo4jGraph
from dotenv import load_dotenv
import tempfile
import os

load_dotenv()

app = FastAPI(title="Scientific Knowledge Graph API")

graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USER"),
    password=os.getenv("NEO4J_PASSWORD"),
    database="09882ef9",
    refresh_schema=False
    
)

# models
class QuestionRequest(BaseModel):
    question: str

class SearchRequest(BaseModel):
    concept: str
    
# endpoints
@app.get("/")
def root():
    return {"message": "Welcome to the Scientific Knowledge Graph API!"}

@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    try:
        result = ingest_pdf(tmp_path)
        return {"status": "success", **result}
    finally:
        os.unlink(tmp_path)

@app.post("/ask")
def ask_question(req: QuestionRequest):
    result = ask(req.question)
    return result    

@app.get("/search/{concept}")
def search_concept(concept: str):
    result = graph.query("""
        MATCH (n)
        WHERE toLower(n.name) CONTAINS toLower($concept)
           OR toLower(n.title) CONTAINS toLower($concept)
        OPTIONAL MATCH (n)-[r]->(m)
        RETURN n.name AS name, n.title AS title,
               labels(n) AS type,
               collect({relation: type(r), target: coalesce(m.name, m.title)}) AS connections
        LIMIT 10
    """, params={"concept": concept})
    return {"concept": concept, "results": result}

@app.get("/graph")
def get_graph():
    nodes_data = graph.query("""
        MATCH (n)
        RETURN id(n) AS id,
               coalesce(n.name, n.title, n.id) AS label,
               labels(n) AS type
        LIMIT 100
    """)
    
    edges_data = graph.query("""
        MATCH (a)-[r]->(b)
        RETURN id(a) AS source,
               id(b) AS target,
               type(r) AS relation
        LIMIT 200
    """)
    
    return {"nodes": nodes_data, "edges": edges_data}
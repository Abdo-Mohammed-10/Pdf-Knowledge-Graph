from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import re
import os

load_dotenv()

graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USER"),
    password=os.getenv("NEO4J_PASSWORD"),
    database="09882ef9",
    refresh_schema=True
)

llm = ChatOpenAI(
    model_name="gpt-4o-mini",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0
)

CYPHER_GENERATION_TEMPLATE = """
Task: Generate a Cypher statement to query a research paper knowledge graph.
Return ONLY the raw Cypher query — no markdown, no backticks, no explanation.

Schema:
Nodes:
- Paper {{title: string, doi: string, abstract: string, year: string}}
- Concept {{name: string, description: string}}
- Method {{name: string, description: string}}
- Dataset {{id: string, description: string}}
- Author {{name: string}}

Relationships:
- (:Paper)-[:INTRODUCES]->(:Concept)
- (:Paper)-[:USES_METHOD]->(:Method)
- (:Paper)-[:MENTIONS]->(:Dataset)
- (:Author)-[:WROTE]->(:Paper)

Rules:
- Do NOT filter by a specific paper title unless the user explicitly mentions one.
- Do NOT add comments or placeholders like "// Replace with...".
- For general questions, return all matching nodes across all papers.
- Always return human-readable properties (name, title, id, description).
- LIMIT 10 results.

Examples:
Q: What concepts are introduced?
A: MATCH (p:Paper)-[:INTRODUCES]->(c:Concept) RETURN p.title AS paper, c.name AS concept, c.description AS description LIMIT 10

Q: What methods are used?
A: MATCH (p:Paper)-[:USES_METHOD]->(m:Method) RETURN p.title AS paper, m.name AS method, m.description AS description LIMIT 10

Q: What datasets are mentioned?
A: MATCH (p:Paper)-[:MENTIONS]->(d:Dataset) RETURN p.title AS paper, d.id AS dataset, d.description AS description LIMIT 10

Question: {question}
Cypher Query:
"""

CYPHER_PROMPT = PromptTemplate(
    input_variables=["question"],
    template=CYPHER_GENERATION_TEMPLATE
)

QA_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""
You are a scientific research assistant. Answer based ONLY on the graph context provided.
If the context is empty, say "No data found in the knowledge graph for this query."

Context: {context}
Question: {question}
Answer:
"""
)


def clean_cypher(cypher: str) -> str:
    """Strip markdown code fences and inline comments from generated Cypher."""
    cypher = re.sub(r"```(?:cypher)?\s*", "", cypher)
    cypher = re.sub(r"```", "", cypher)
    cypher = re.sub(r"//[^\n]*", "", cypher)
    return cypher.strip()


class CleanCypherQAChain:
    """Wrapper around GraphCypherQAChain that cleans Cypher before execution."""

    def __init__(self, graph, llm, cypher_prompt, qa_prompt):
        self.graph = graph
        self.llm = llm
        self.cypher_chain = cypher_prompt | llm | StrOutputParser()
        self.qa_prompt = qa_prompt
        self.qa_chain = qa_prompt | llm | StrOutputParser()

    def invoke(self, inputs: dict) -> dict:
        question = inputs.get("query", "")

        raw_cypher = self.cypher_chain.invoke({"question": question})
        clean = clean_cypher(raw_cypher)
        print(f"\nGenerated Cypher:\n{clean}\n")

        try:
            context = self.graph.query(clean)
        except Exception as e:
            print(f"Cypher execution error: {e}")
            context = []

        print(f"Full Context:\n{context}\n")

        answer = self.qa_chain.invoke({
            "context": str(context),
            "question": question
        })

        return {
            "result": answer,
            "intermediate_steps": [{"query": clean, "context": context}]
        }


chain = CleanCypherQAChain(
    graph=graph,
    llm=llm,
    cypher_prompt=CYPHER_PROMPT,
    qa_prompt=QA_PROMPT,
)


def ask(question: str) -> dict:
    result = chain.invoke({"query": question})
    answer = result.get("result") or "Not found in the knowledge graph."
    steps = result.get("intermediate_steps", [])

    context_list = []
    for step in steps:
        if isinstance(step, dict) and "context" in step:
            context_list = step["context"]
            break

    return {
        "question": question,
        "answer": answer,
        "context": context_list
    }
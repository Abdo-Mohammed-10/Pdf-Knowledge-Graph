from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

class KnowledgeGraphClient:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI"),
            auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
        )

    def ingest_paper(self, paper: dict, entities: dict):
        """
        Ingest a single paper and its extracted entities into Neo4j.
        """
        try:
            with self.driver.session() as session:
                session.execute_write(self._create_graph, paper, entities)
            print(f"✅ Ingested and Synced: {paper.get('title', 'Unknown Title')}")
        except Exception as e:
            print(f"[Error] Failed to ingest paper '{paper.get('title', '')}': {e}")

    @staticmethod
    def _create_graph(tx, paper, entities):
        # Create or merge paper node
        tx.run("""
            MERGE (p:Paper {doi: $doi})
            SET p.title = $title,
                p.year = $year,
                p.abstract = $abstract
        """, **paper)

        # Authors
        for author in paper.get("authors", []):
            try:
                tx.run("""
                    MERGE (a:Author {name: $name})
                    WITH a
                    MATCH (p:Paper {doi: $doi})
                    MERGE (a)-[:WROTE]->(p)
                """, name=author, doi=paper["doi"])
            except Exception as e:
                print(f"[Warning] Failed to ingest author '{author}': {e}")

        # Concepts
        for concept in entities.get("concepts", []):
            try:
                tx.run("""
                    MERGE (c:Concept {name: $name})
                    SET c.description = $description
                    WITH c
                    MATCH (p:Paper {doi: $doi})
                    MERGE (p)-[:INTRODUCES]->(c)
                """, name=concept["name"], description=concept.get("description", ""), doi=paper["doi"])
            except Exception as e:
                print(f"[Warning] Failed to ingest concept '{concept.get('name', '')}': {e}")

        # Methods
        for method in entities.get("methods", []):
            try:
                tx.run("""
                    MERGE (m:Method {name: $name})
                    SET m.description = $description
                    WITH m
                    MATCH (p:Paper {doi: $doi})
                    MERGE (p)-[:USES_METHOD]->(m)
                """, name=method["name"], description=method.get("description", ""), doi=paper["doi"])
            except Exception as e:
                print(f"[Warning] Failed to ingest method '{method.get('name', '')}': {e}")

        # Datasets
        for dataset in entities.get("datasets", []):
            try:
                tx.run("""
                    MERGE (d:Dataset {id: $id})
                    SET d.description = $description
                    WITH d
                    MATCH (p:Paper {doi: $doi})
                    MERGE (p)-[:MENTIONS]->(d)
                """, id=dataset["id"], description=dataset.get("description", ""), doi=paper["doi"])
            except Exception as e:
                print(f"[Warning] Failed to ingest dataset '{dataset.get('id', '')}': {e}")

    def close(self):
        self.driver.close()
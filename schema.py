# setup_schema.py
from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

constraints = [
    "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Paper) REQUIRE p.doi IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (a:Author) REQUIRE a.name IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Concept) REQUIRE c.name IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (m:Method) REQUIRE m.name IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Dataset) REQUIRE d.id IS UNIQUE",
]

indexes = [
    "CREATE INDEX IF NOT EXISTS FOR (p:Paper) ON (p.title)",
    "CREATE INDEX IF NOT EXISTS FOR (c:Concept) ON (c.name)",
    "CREATE INDEX IF NOT EXISTS FOR (m:Method) ON (m.name)",
    "CREATE INDEX IF NOT EXISTS FOR (d:Dataset) ON (d.id)",
]

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
)

with driver.session() as session:
    for constraint in constraints:
        session.run(constraint)
        print(f"✅ Constraint created: {constraint}")

    for index in indexes:
        session.run(index)
        print(f"✅ Index created: {index}")

print("\n🎉 Schema ready and fully initialized!")
driver.close()
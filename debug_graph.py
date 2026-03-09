# debug_graph.py
# شغّله عشان تشوف إيه اللي موجود فعلاً في Neo4j
from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
)

def run(q):
    with driver.session(database="09882ef9") as s:
        return [dict(r) for r in s.run(q)]

print("=" * 60)
print("NODE LABELS in DB:")
for r in run("CALL db.labels() YIELD label RETURN label"):
    print(f"  • {r['label']}")

print("\nRELATIONSHIP TYPES in DB:")
for r in run("CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"):
    print(f"  • {r['relationshipType']}")

print("\nSAMPLE NODES (first 5 of each label):")
for r in run("CALL db.labels() YIELD label RETURN label"):
    lbl = r['label']
    rows = run(f"MATCH (n:{lbl}) RETURN properties(n) AS props LIMIT 3")
    print(f"\n  [{lbl}]")
    for row in rows:
        print(f"    {row['props']}")

print("\nSAMPLE RELATIONSHIPS (first 10):")
for r in run("MATCH (a)-[r]->(b) RETURN labels(a)[0] AS from, type(r) AS rel, labels(b)[0] AS to LIMIT 10"):
    print(f"  ({r['from']})-[:{r['rel']}]->({r['to']})")

print("\nTOTAL COUNTS:")
print("  Nodes:", run("MATCH (n) RETURN count(n) AS c")[0]['c'])
print("  Rels: ", run("MATCH ()-[r]->() RETURN count(r) AS c")[0]['c'])

driver.close()

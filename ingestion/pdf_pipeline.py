# pdf_pipeline.py
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv
import os
import re
from pathlib import Path
import sys
import hashlib

sys.path.append(str(Path(__file__).parent.parent))
load_dotenv()

from ingestion.entity_extractor import extract_entities
from ingestion.neo4j_client import KnowledgeGraphClient


def extract_metadata_from_text(text: str, filename: str = "") -> dict:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    title = lines[0][:200] if lines else (filename or "Unknown Title")

    doi_match = re.search(r"10\.\d{4,9}/[^\s\"<>]+", text)
    doi = doi_match.group(0).rstrip(".,)") if doi_match else (
        "doi-" + hashlib.md5(title.encode()).hexdigest()[:10]
    )

    year_match = re.search(r"\b(19|20)\d{2}\b", text)
    year = year_match.group(0) if year_match else "Unknown"

    return {"title": title, "doi": doi, "year": year, "authors": []}


def merge_entities(all_entities: list) -> dict:
    """
    Merge entity dicts from multiple chunks.
    Deduplicates by name/id to avoid redundant Neo4j writes.
    """
    merged = {"concepts": [], "methods": [], "datasets": [], "relationships": []}

    seen_concepts = set()
    seen_methods  = set()
    seen_datasets = set()
    seen_rels     = set()

    for ent in all_entities:
        for c in ent.get("concepts", []):
            key = c.get("name", "").strip().lower()
            if key and key not in seen_concepts:
                seen_concepts.add(key)
                merged["concepts"].append(c)

        for m in ent.get("methods", []):
            key = m.get("name", "").strip().lower()
            if key and key not in seen_methods:
                seen_methods.add(key)
                merged["methods"].append(m)

        for d in ent.get("datasets", []):
            key = d.get("id", "").strip().lower()
            if key and key not in seen_datasets:
                seen_datasets.add(key)
                merged["datasets"].append(d)

        for r in ent.get("relationships", []):
            key = (r.get("relation", ""), r.get("to_name", "").strip().lower())
            if key[1] and key not in seen_rels:
                seen_rels.add(key)
                merged["relationships"].append(r)

    return merged


def ingest_pdf(file_path: str) -> dict:
    print(f"\n📄 Loading: {file_path}")
    loader = PyPDFLoader(file_path)
    documents = loader.load()
    print(f"✅ Loaded {len(documents)} pages")

    splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
    chunks = splitter.split_documents(documents)
    print(f"✅ Split into {len(chunks)} chunks")

    full_text = "\n".join(d.page_content for d in documents)
    metadata = extract_metadata_from_text(full_text, Path(file_path).stem)
    print(f"📝 Title : {metadata['title']}")
    print(f"🔑 DOI   : {metadata['doi']}")

    # Extract entities from EVERY chunk then merge
    print(f"\n🤖 Extracting entities from {len(chunks)} chunks...")
    all_entities = []

    for i, chunk in enumerate(chunks):
        print(f"  chunk {i+1}/{len(chunks)} ...", end=" ", flush=True)
        ent = extract_entities(chunk.page_content, metadata["title"])
        c = len(ent.get("concepts",  []))
        m = len(ent.get("methods",   []))
        d = len(ent.get("datasets",  []))
        print(f"C:{c} M:{m} D:{d}")
        if c or m or d:
            all_entities.append(ent)

    # Merge & deduplicate across all chunks
    entities = merge_entities(all_entities)
    print(f"\n📊 Merged totals:")
    print(f"   Concepts  : {len(entities['concepts'])}")
    print(f"   Methods   : {len(entities['methods'])}")
    print(f"   Datasets  : {len(entities['datasets'])}")
    print(f"   Relations : {len(entities['relationships'])}")

    if not any([entities["concepts"], entities["methods"], entities["datasets"]]):
        print("\n⚠️  No entities found — check OPENROUTER_API_KEY or PDF content.")
        return {"nodes": 0, "relationships": 0, "chunks": len(chunks)}

    paper = {
        "doi":      metadata["doi"],
        "title":    metadata["title"],
        "year":     metadata["year"],
        "abstract": full_text[:2000],
        "authors":  metadata["authors"],
    }

    print(f"\n💾 Saving to Neo4j...")
    client = KnowledgeGraphClient()
    try:
        client.ingest_paper(paper, entities)
    finally:
        client.close()

    total_nodes = (
        len(entities["concepts"]) +
        len(entities["methods"])  +
        len(entities["datasets"])
    )
    print(f"\n🎉 Done! Nodes: {total_nodes} | Rels: {len(entities['relationships'])} | Chunks: {len(chunks)}")
    return {
        "nodes":         total_nodes,
        "relationships": len(entities["relationships"]),
        "chunks":        len(chunks),
    }
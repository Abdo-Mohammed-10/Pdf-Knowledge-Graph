import json
import re
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)


def extract_json(text: str) -> dict:
    """
    Robustly extract the first complete JSON object from a string.
    Works by finding the first '{' and walking the string to find its matching '}'.
    No regex recursion needed.
    """
    start = text.find("{")
    if start == -1:
        raise ValueError("No '{' found in response")

    depth = 0
    in_string = False
    escape = False

    for i, ch in enumerate(text[start:], start=start):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])

    raise ValueError("No complete JSON object found in response")


def extract_entities(abstract: str, paper_title: str) -> dict:
    """
    Extract scientific entities and relationships from a paper chunk.
    Returns a dict with keys: concepts, methods, datasets, relationships.
    """
    # Escape braces in title for f-string safety
    safe_title = paper_title.replace("{", "{{").replace("}", "}}")

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        temperature=0,
        max_tokens=1500,
        messages=[
            {
                "role": "system",
                "content": f"""You are a scientific NLP expert. Extract entities from research paper text.

STRICT SCHEMA RULES:
1. "concepts": Major topics or theories. Use {{"name": "...", "description": "..."}}
2. "methods": Algorithms or techniques. Use {{"name": "...", "description": "..."}}
3. "datasets": Specific named data collections. Use {{"id": "...", "description": "..."}}
4. "relationships": Only these types:
   - "INTRODUCES"  (Paper -> Concept)
   - "USES_METHOD" (Paper -> Method)
   - "MENTIONS"    (Paper -> Dataset)

Return ONLY a raw JSON object. No markdown, no backticks, no explanation.
Example output:
{{
  "concepts": [{{"name": "Attention Mechanism", "description": "Allows models to focus on relevant input parts"}}],
  "methods": [{{"name": "Scaled Dot-Product Attention", "description": "Attention computed via dot products scaled by sqrt(d_k)"}}],
  "datasets": [{{"id": "WMT 2014 English-to-German", "description": "Translation benchmark dataset"}}],
  "relationships": [
    {{"from_label": "Paper", "from_name": "{safe_title}", "relation": "INTRODUCES", "to_label": "Concept", "to_name": "Attention Mechanism"}},
    {{"from_label": "Paper", "from_name": "{safe_title}", "relation": "USES_METHOD", "to_label": "Method", "to_name": "Scaled Dot-Product Attention"}},
    {{"from_label": "Paper", "from_name": "{safe_title}", "relation": "MENTIONS", "to_label": "Dataset", "to_name": "WMT 2014 English-to-German"}}
  ]
}}"""
            },
            {
                "role": "user",
                "content": f"Text:\n{abstract}"
            }
        ]
    )

    content = response.choices[0].message.content.strip()

    try:
        data = extract_json(content)

        # Ensure all keys exist
        for key in ["concepts", "methods", "datasets", "relationships"]:
            if key not in data or not isinstance(data[key], list):
                data[key] = []

        # Deduplicate
        def dedupe(items, key="name"):
            seen, unique = set(), []
            for item in items:
                k = str(item.get(key, "")).strip().lower()
                if k and k not in seen:
                    seen.add(k)
                    unique.append(item)
            return unique

        data["concepts"]      = dedupe(data["concepts"],      key="name")
        data["methods"]       = dedupe(data["methods"],       key="name")
        data["datasets"]      = dedupe(data["datasets"],      key="id")
        data["relationships"] = dedupe(data["relationships"], key="to_name")

        return data

    except Exception as e:
        print(f"[Warning] JSON parse failed: {e}")
        print(f"[Debug] Raw response snippet: {content[:300]}")
        return {"concepts": [], "methods": [], "datasets": [], "relationships": []}
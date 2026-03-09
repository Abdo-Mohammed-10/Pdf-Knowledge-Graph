# app.py
import streamlit as st
import requests
import json

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Scientific Knowledge Graph",
    page_icon="🧠",
    layout="wide"
)

# Sidebar 
st.sidebar.title("🧠 Scientific KG")
page = st.sidebar.radio(
    "Navigation",
    ["📤 Upload Paper", "💬 Ask Question", "🔍 Search Concept", "🕸️ Graph View"]
)

# Upload
if page == "📤 Upload Paper":
    st.title("📤 Upload Scientific Paper")
    st.write("Upload a PDF and it will be converted into a Knowledge Graph.")

    uploaded_file = st.file_uploader("Choose a PDF", type="pdf")

    if uploaded_file:
        st.info(f"📄 File: {uploaded_file.name}")

        if st.button("🚀 Ingest into Knowledge Graph"):
            with st.spinner("Processing PDF... this may take a minute ⏳"):
                response = requests.post(
                    f"{API_URL}/ingest",
                    files={"file": (uploaded_file.name, uploaded_file, "application/pdf")}
                )

            if response.status_code == 200:
                result = response.json()
                st.success("✅ Paper ingested successfully!")
                col1, col2, col3 = st.columns(3)
                col1.metric("Nodes Created", result.get("nodes", 0))
                col2.metric("Relationships", result.get("relationships", 0))
                col3.metric("Chunks Processed", result.get("chunks", 0))
            else:
                st.error(f"❌ Error: {response.text}")

elif page == "💬 Ask Question":
    st.title("💬 Ask the Knowledge Graph")
    st.write("Ask any question about the ingested papers.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Input
    if question := st.chat_input("Ask a question about the papers..."):
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking... 🤔"):
                response = requests.post(
                    f"{API_URL}/ask",
                    json={"question": question}
                )

            if response.status_code == 200:
                answer = response.json().get("answer", "No answer found.")
                st.write(answer)
                st.session_state.messages.append({"role": "assistant", "content": answer})
            else:
                st.error("❌ Error getting answer")

# Search Concept
elif page == "🔍 Search Concept":
    st.title("🔍 Search for a Concept")
    st.write("Find any concept, method, or entity in the Knowledge Graph.")

    concept = st.text_input("Enter concept name", placeholder="e.g. Attention, Transformer, BERT")

    if st.button("Search") and concept:
        with st.spinner("Searching..."):
            response = requests.get(f"{API_URL}/search/{concept}")

        if response.status_code == 200:
            results = response.json().get("results", [])

            if results:
                st.success(f"Found {len(results)} results for '{concept}'")
                for item in results:
                    with st.expander(f"📌 {item.get('label') or item.get('name') or item.get('title')} — {item.get('type', [])}"):
                        connections = item.get("connections", [])
                        if connections and connections[0].get("relation"):
                            st.write("**Connections:**")
                            for conn in connections:
                                if conn.get("relation"):
                                    st.write(f"  → `{conn['relation']}` → **{conn['target']}**")
                        else:
                            st.write("No connections found.")
            else:
                st.warning(f"No results found for '{concept}'")

# Graph View
elif page == "🕸️ Graph View":
    st.title("🕸️ Knowledge Graph Visualization")

    if st.button("🔄 Load Graph"):
        with st.spinner("Loading graph..."):
            response = requests.get(f"{API_URL}/graph")

        if response.status_code == 200:
            data = response.json()
            nodes = data.get("nodes", [])
            edges = data.get("edges", [])

            st.success(f"✅ {len(nodes)} nodes | {len(edges)} edges")

            nodes_js = json.dumps([{
                "id": n["id"],
                "label": str(n.get("label") or "")[:30],
                "group": n.get("type", ["Unknown"])[0] if n.get("type") else "Unknown"
            } for n in nodes])

            edges_js = json.dumps([{
                "from": e["source"],
                "to": e["target"],
                "label": e.get("relation", "")
            } for e in edges])

            html = f"""
            <html>
            <head>
                <script src="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.js"></script>
                <link href="https://cdnjs.cloudflare.com/ajax/libs/vis/4.21.0/vis.min.css" rel="stylesheet"/>
                <style>
                    #graph {{ width: 100%; height: 600px; border: 1px solid #ddd; border-radius: 8px; }}
                </style>
            </head>
            <body>
                <div id="graph"></div>
                <script>
                    var nodes = new vis.DataSet({nodes_js});
                    var edges = new vis.DataSet({edges_js});
                    var container = document.getElementById('graph');
                    var options = {{
                        nodes: {{ shape: 'dot', size: 16, font: {{ size: 12 }} }},
                        edges: {{ arrows: 'to', font: {{ size: 10 }} }},
                        physics: {{ stabilization: true }},
                        groups: {{
                            Concept: {{ color: {{ background: '#97C2FC' }} }},
                            Method:  {{ color: {{ background: '#FB7E81' }} }},
                            Paper:   {{ color: {{ background: '#7BE141' }} }},
                            Author:  {{ color: {{ background: '#FFA807' }} }},
                            Dataset: {{ color: {{ background: '#C2FABC' }} }}
                        }}
                    }};
                    new vis.Network(container, {{nodes: nodes, edges: edges}}, options);
                </script>
            </body>
            </html>
            """
            st.components.v1.html(html, height=620)
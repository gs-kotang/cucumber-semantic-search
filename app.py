"""Streamlit UI for Cucumber Semantic Search and RAG-based test generation."""

import streamlit as st
import psycopg2
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from config import (
    get_db_connection_string,
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSION,
    DEFAULT_TOP_K,
    LLM_BASE_URL,
    LLM_MODEL,
    RAG_TOP_K,
)


@st.cache_resource
def load_embedding_model():
    """Load the sentence transformer model (cached)."""
    return SentenceTransformer(EMBEDDING_MODEL)


def get_db_connection():
    """Get database connection."""
    try:
        return psycopg2.connect(get_db_connection_string())
    except Exception as e:
        st.error(f"Database connection error: {e}")
        st.info("Make sure PostgreSQL is running. Start it with: `docker-compose up -d`")
        return None


def search_scenarios(query: str, top_k: int = DEFAULT_TOP_K):
    """Search for similar scenarios using hybrid semantic + full-text search."""
    model = load_embedding_model()
    conn = get_db_connection()
    
    if not conn:
        return []
    
    try:
        # Generate embedding for the query
        query_embedding = model.encode([query])[0]
        query_embedding_str = str(query_embedding.tolist())
        
        # Perform hybrid semantic + full-text search
        cursor = conn.cursor()
        
        # We compute:
        # - semantic_score: 1 - cosine distance
        # - ft_score: ts_rank over scenario_tsv (BM25-style full-text score)
        # - combined_score: weighted combination for ordering
        search_sql = """
        SELECT
            id,
            feature_file,
            feature_name,
            scenario_name,
            scenario_text,
            scenario_gherkin,
            1 - (embedding <=> %s::vector) AS semantic_score,
            ts_rank(scenario_tsv, plainto_tsquery('english', %s)) AS ft_score,
            (0.5 * (1 - (embedding <=> %s::vector)) +
             0.5 * ts_rank(scenario_tsv, plainto_tsquery('english', %s))) AS combined_score
        FROM cucumber_scenarios
        ORDER BY combined_score DESC
        LIMIT %s
        """
        
        cursor.execute(
            search_sql,
            (
                query_embedding_str,  # for semantic_score
                query,                # for ft_score
                query_embedding_str,  # for combined_score
                query,                # for combined_score
                top_k,
            ),
        )
        results = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        # Format results
        formatted_results = []
        for row in results:
            formatted_results.append({
                'id': row[0],
                'feature_file': row[1],
                'feature_name': row[2],
                'scenario_name': row[3],
                'scenario_text': row[4],
                'scenario_gherkin': row[5],
                'semantic_score': float(row[6]),
                'ft_score': float(row[7]),
                'similarity': float(row[6]),
                'combined_score': float(row[8]),
            })
        
        return formatted_results
    
    except Exception as e:
        st.error(f"Search error: {e}")
        if conn:
            conn.close()
        return []


def get_all_feature_files():
    """Get list of all feature files."""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT feature_file FROM cucumber_scenarios ORDER BY feature_file")
        files = [row[0] for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        return files
    except Exception as e:
        st.error(f"Error fetching feature files: {e}")
        if conn:
            conn.close()
        return []


# --- RAG: Retrieve similar scenarios and generate new one with local LLM ---

RAG_SYSTEM_PROMPT = """You are a test author. Generate exactly one Cucumber/Gherkin scenario.

Rules:
- Output only valid Gherkin. Use keywords: Feature, Scenario, Given, When, Then, And, But.
- Put each keyword and its step on a new line. Indent steps under Feature/Scenario (e.g. 2 spaces).
- Do not output plain English sentences. Every step must start with a Gherkin keyword.
- Do not add markdown, code fences, or explanations. Only the scenario text.
- Match the style and granularity of the example scenarios provided."""


def generate_test_case_rag(intent: str, top_k: int = RAG_TOP_K):
    """
    RAG: retrieve similar scenarios, then generate a new scenario with the local LLM.
    Returns (generated_scenario_text, retrieved_scenarios) or (None, retrieved_scenarios) on error.
    """
    retrieved = search_scenarios(intent, top_k=top_k)
    if not retrieved:
        return None, []

    # Use raw Gherkin for context when available so the LLM sees real syntax
    context_parts = []
    for i, r in enumerate(retrieved, 1):
        block = r.get('scenario_gherkin') or r['scenario_text']
        context_parts.append(f"--- Example {i} ({r['scenario_name']}) ---\n{block}")
    context = "\n\n".join(context_parts)

    user_prompt = f"""Here are similar existing Cucumber scenarios from our codebase (in Gherkin format):

{context}

Generate a new scenario for: {intent}

Output format (Gherkin only, no other text):
Feature: <feature name>
  Scenario: <scenario name>
    Given ...
    When ...
    Then ..."""

    try:
        client = OpenAI(base_url=LLM_BASE_URL, api_key="not-needed")
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
        )
        generated = response.choices[0].message.content
        if generated:
            generated = generated.strip()
            if generated.startswith("```"):
                for sep in ("```gherkin", "```"):
                    if generated.startswith(sep):
                        generated = generated[len(sep) :].strip()
                        break
                if generated.endswith("```"):
                    generated = generated[:-3].strip()
        return generated or None, retrieved
    except Exception as e:
        st.error(f"LLM error: {e}")
        return None, retrieved


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Cucumber Semantic Search",
        page_icon="🔍",
        layout="wide"
    )
    
    st.title("🔍 Cucumber Semantic Search")
    st.markdown("Search scenarios or generate new test cases using similar examples (RAG)")
    
    tab_search, tab_generate = st.tabs(["🔍 Search", "✨ Generate test case"])
    
    # --- Search tab (existing behavior) ---
    with tab_search:
        with st.sidebar:
            st.header("Filters")
            feature_files = get_all_feature_files()
            selected_file = st.selectbox(
                "Filter by Feature File",
                options=["All"] + feature_files,
                key="search_file"
            )
            
            st.header("Settings")
            top_k = st.slider(
                "Number of Results",
                min_value=1,
                max_value=20,
                value=DEFAULT_TOP_K,
                help="Number of similar scenarios to return",
                key="search_top_k"
            )
        
        query = st.text_input(
            "Enter your search query",
            placeholder="e.g., Is user registration tested? or Are there tests for payment processing?",
            help="Ask questions about your test scenarios in natural language",
            key="search_query"
        )
        
        if query:
            with st.spinner("Searching..."):
                results = search_scenarios(query, top_k)
            
            if results:
                if selected_file != "All":
                    results = [r for r in results if r['feature_file'] == selected_file]
                
                if results:
                    st.success(f"Found {len(results)} similar scenario(s)")
                    for i, result in enumerate(results, 1):
                        with st.expander(
                            f"**{i}. {result['scenario_name']}** "
                            f"(Similarity: {result['similarity']:.3f})",
                            expanded=(i == 1)
                        ):
                            col1, col2 = st.columns([2, 1])
                            with col1:
                                st.markdown(f"**Feature:** {result['feature_name']}")
                                st.markdown(f"**File:** `{result['feature_file']}`")
                            with col2:
                                st.metric("Similarity Score", f"{result['similarity']:.3f}")
                            st.markdown("---")
                            st.markdown("**Scenario Text:**")
                            st.code(result['scenario_text'], language=None)
                else:
                    st.info("No results for the selected filter. Try removing the filter or a different query.")
            else:
                st.warning("No results found. Try a different query.")
                st.info("Example queries: Is user registration tested? | Show me checkout scenarios")
        else:
            st.info("💡 Example queries: Is user registration tested? | Show me checkout scenarios | What tests exist for inventory management?")
    
    # --- Generate test case tab (RAG) ---
    with tab_generate:
        st.markdown("Describe the scenario you want; we'll find similar ones and use a local LLM to generate a new test case.")
        
        with st.sidebar:
            st.header("RAG / LLM")
            rag_top_k = st.slider(
                "Number of example scenarios",
                min_value=1,
                max_value=10,
                value=RAG_TOP_K,
                help="How many similar scenarios to use as context for the LLM",
                key="rag_top_k"
            )
            st.caption(f"LLM: {LLM_MODEL}")
            st.caption(f"API: {LLM_BASE_URL}")
        
        intent = st.text_area(
            "What scenario do you want to generate?",
            placeholder="e.g., User resets password via email link and can log in with new password",
            height=100,
            key="generate_intent"
        )
        
        if st.button("Generate test case", type="primary", key="generate_btn"):
            if not intent or not intent.strip():
                st.warning("Please describe the scenario you want.")
            else:
                with st.spinner("Retrieving similar scenarios and generating..."):
                    generated, retrieved = generate_test_case_rag(intent.strip(), top_k=rag_top_k)
                
                if retrieved:
                    with st.expander("Similar scenarios used as context", expanded=False):
                        for i, r in enumerate(retrieved, 1):
                            st.markdown(f"**{i}. {r['scenario_name']}** (score: {r['similarity']:.3f})")
                            block = r.get('scenario_gherkin') or r['scenario_text']
                            st.code(block, language="gherkin")
                            st.markdown("")
                
                if generated:
                    st.success("Generated scenario")
                    st.code(generated, language="gherkin")
                else:
                    if not retrieved:
                        st.warning("No similar scenarios found. Add some feature files and run embedding generation first.")
                    else:
                        st.error("Generation failed. Check that your local LLM is running and config (LLM_BASE_URL, LLM_MODEL) is correct.")
    
    st.markdown("---")
    st.markdown(
        "<small>Powered by sentence-transformers, pgvector, and local LLM (RAG)</small>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()


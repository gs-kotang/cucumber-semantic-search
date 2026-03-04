"""Streamlit UI for Cucumber Semantic Search."""

import streamlit as st
import psycopg2
import numpy as np
from sentence_transformers import SentenceTransformer
from config import (
    get_db_connection_string,
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSION,
    DEFAULT_TOP_K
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
                'semantic_score': float(row[5]),
                'ft_score': float(row[6]),
                'similarity': float(row[5]),  # keep for backward-compatible UI
                'combined_score': float(row[7]),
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


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Cucumber Semantic Search",
        page_icon="🔍",
        layout="wide"
    )
    
    st.title("🔍 Cucumber Semantic Search")
    st.markdown("Search your Cucumber test scenarios using natural language queries")
    
    # Sidebar for filters
    with st.sidebar:
        st.header("Filters")
        feature_files = get_all_feature_files()
        selected_file = st.selectbox(
            "Filter by Feature File",
            options=["All"] + feature_files
        )
        
        st.header("Settings")
        top_k = st.slider(
            "Number of Results",
            min_value=1,
            max_value=20,
            value=DEFAULT_TOP_K,
            help="Number of similar scenarios to return"
        )
    
    # Main search interface
    query = st.text_input(
        "Enter your search query",
        placeholder="e.g., Is user registration tested? or Are there tests for payment processing?",
        help="Ask questions about your test scenarios in natural language"
    )
    
    if query:
        with st.spinner("Searching..."):
            results = search_scenarios(query, top_k)
        
        if results:
            # Apply file filter if selected
            if selected_file != "All":
                results = [r for r in results if r['feature_file'] == selected_file]
            
            if results:
                st.success(f"Found {len(results)} similar scenario(s)")
                
                # Display results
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
                st.info("No results found for the selected filter. Try removing the filter or adjusting your query.")
        else:
            st.warning("No results found. Try a different query.")
            st.info("Example queries:")
            st.code("""
- Is user registration tested?
- Are there tests for payment processing?
- Show me checkout scenarios
- What tests exist for inventory management?
            """)
    else:
        # Show example queries when no search is performed
        st.info("💡 Example queries you can try:")
        st.markdown(
            "- Is user registration tested?\n"
            "- Are there tests for payment processing?\n"
            "- Show me checkout scenarios\n"
            "- What tests exist for inventory management?\n"
            "- Find scenarios related to book reviews\n"
            "- Are there tests for adding items to cart?"
        )
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<small>Powered by sentence-transformers and pgvector</small>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()


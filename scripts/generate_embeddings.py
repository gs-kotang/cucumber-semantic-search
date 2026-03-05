"""Generate vector embeddings for Cucumber scenarios and store in PostgreSQL."""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from sentence_transformers import SentenceTransformer
from scripts.parse_cucumber import CucumberParser
from config import (
    get_db_connection_string,
    FEATURES_DIR,
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSION
)


def load_embedding_model():
    """Load the sentence transformer model."""
    print(f"Loading embedding model: {EMBEDDING_MODEL}...")
    model = SentenceTransformer(EMBEDDING_MODEL)
    print("Model loaded successfully")
    return model


def generate_embeddings(scenarios, model):
    """Generate embeddings for all scenarios."""
    print(f"\nGenerating embeddings for {len(scenarios)} scenario(s)...")
    
    scenario_texts = [scenario['scenario_text'] for scenario in scenarios]
    embeddings = model.encode(scenario_texts, show_progress_bar=True)
    
    print(f"Generated {len(embeddings)} embedding(s)")
    return embeddings


def store_in_database(scenarios, embeddings):
    """Store scenarios and embeddings in PostgreSQL."""
    try:
        conn = psycopg2.connect(get_db_connection_string())
        cursor = conn.cursor()
        
        print(f"\nStoring {len(scenarios)} scenario(s) in database...")
        
        # Clear existing data
        cursor.execute("TRUNCATE TABLE cucumber_scenarios")
        
        # Insert scenarios with embeddings
        # Note: scenario_tsv is populated via to_tsvector on scenario_text; scenario_gherkin is raw Gherkin for RAG
        insert_sql = """
        INSERT INTO cucumber_scenarios 
        (feature_file, feature_name, scenario_name, scenario_text, scenario_gherkin, embedding, scenario_tsv)
        VALUES (%s, %s, %s, %s, %s, %s, to_tsvector('english', %s))
        """
        
        for scenario, embedding in zip(scenarios, embeddings):
            # Convert numpy array to list for PostgreSQL
            embedding_list = embedding.tolist()
            
            cursor.execute(
                insert_sql,
                (
                    scenario["feature_file"],
                    scenario["feature_name"],
                    scenario["scenario_name"],
                    scenario["scenario_text"],
                    scenario.get("scenario_gherkin") or scenario["scenario_text"],
                    str(embedding_list),  # pgvector expects string representation
                    scenario["scenario_text"],
                ),
            )
        
        conn.commit()
        
        # Verify insertion
        cursor.execute("SELECT COUNT(*) FROM cucumber_scenarios")
        count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print(f"Successfully stored {count} scenario(s) in database")
        
    except psycopg2.OperationalError as e:
        print(f"Database connection error: {e}")
        print("\nMake sure PostgreSQL is running and the database is set up.")
        print("Run: python scripts/setup_database.py")
        sys.exit(1)
    except Exception as e:
        print(f"Error storing in database: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """Main function to generate and store embeddings."""
    print("="*80)
    print("Generating Vector Embeddings for Cucumber Scenarios")
    print("="*80)
    print()
    
    # Parse feature files
    parser = CucumberParser(FEATURES_DIR)
    scenarios = parser.parse_all_features()
    
    if not scenarios:
        print("No scenarios found. Please check your feature files.")
        sys.exit(1)
    
    print(f"\nTotal scenarios to process: {len(scenarios)}")
    
    # Load embedding model
    model = load_embedding_model()
    
    # Generate embeddings
    embeddings = generate_embeddings(scenarios, model)
    
    # Store in database
    store_in_database(scenarios, embeddings)
    
    print("\n" + "="*80)
    print("Embedding generation completed successfully!")
    print("="*80)


if __name__ == "__main__":
    main()


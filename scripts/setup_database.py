"""Setup PostgreSQL database with pgvector extension and schema."""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from config import get_db_connection_string, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, EMBEDDING_DIMENSION


def create_database_if_not_exists():
    """Create database if it doesn't exist."""
    try:
        # Connect to postgres database to create our database
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database='postgres'  # Connect to default postgres database
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (DB_NAME,)
        )
        exists = cursor.fetchone()
        
        if not exists:
            print(f"Creating database '{DB_NAME}'...")
            cursor.execute(f'CREATE DATABASE {DB_NAME}')
            print(f"Database '{DB_NAME}' created successfully")
        else:
            print(f"Database '{DB_NAME}' already exists")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error creating database: {e}")
        sys.exit(1)


def setup_schema():
    """Create pgvector extension and cucumber_scenarios table."""
    try:
        conn = psycopg2.connect(get_db_connection_string())
        cursor = conn.cursor()
        
        # Enable pgvector extension
        print("Enabling pgvector extension...")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        print("pgvector extension enabled")
        
        # Drop table if exists (for clean setup)
        print("Dropping existing table if exists...")
        cursor.execute("DROP TABLE IF EXISTS cucumber_scenarios")
        
        # Create table
        print("Creating cucumber_scenarios table...")
        create_table_sql = f"""
        CREATE TABLE cucumber_scenarios (
            id SERIAL PRIMARY KEY,
            feature_file VARCHAR(255) NOT NULL,
            feature_name TEXT,
            scenario_name TEXT,
            scenario_text TEXT NOT NULL,
            scenario_gherkin TEXT,
            embedding vector({EMBEDDING_DIMENSION}),
            scenario_tsv tsvector,
            created_at TIMESTAMP DEFAULT NOW()
        )
        """
        cursor.execute(create_table_sql)
        print("Table created successfully")
        
        # Create index for vector similarity search
        # Note: IVFFlat index requires at least rows = lists, so we use a small number
        # For very small datasets, sequential scan might be faster anyway
        print("Creating vector index...")
        try:
            cursor.execute("""
                CREATE INDEX ON cucumber_scenarios 
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 10)
            """)
            print("Vector index created successfully")
        except Exception as e:
            print(f"Note: Could not create IVFFlat index (this is OK for small datasets): {e}")
            print("Sequential scan will be used for searches (acceptable for small datasets)")
        
        # Create full-text search index on scenario_text (tsvector)
        print("Creating full-text (tsvector) index...")
        try:
            cursor.execute("""
                CREATE INDEX idx_cucumber_scenarios_tsv
                ON cucumber_scenarios
                USING GIN (scenario_tsv)
            """)
            print("Full-text index created successfully")
        except Exception as e:
            print(f"Note: Could not create full-text index: {e}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("\nDatabase setup completed successfully!")
        
    except psycopg2.OperationalError as e:
        print(f"Database connection error: {e}")
        print("\nMake sure PostgreSQL is running and accessible.")
        print("You can start it with: docker-compose up -d")
        sys.exit(1)
    except Exception as e:
        print(f"Error setting up schema: {e}")
        sys.exit(1)


def main():
    """Main function to setup database."""
    print("="*80)
    print("Setting up PostgreSQL database with pgvector")
    print("="*80)
    print()
    
    create_database_if_not_exists()
    setup_schema()


if __name__ == "__main__":
    main()


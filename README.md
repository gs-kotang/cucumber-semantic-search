# Cucumber Semantic Search POC

A proof-of-concept system for semantic search on Cucumber test scenarios. This allows you to query your test scenarios using natural language questions like "Is user registration tested?" or "Are there tests for payment processing?".

## Overview

This POC demonstrates how to:
- Parse Cucumber/Gherkin feature files using proper Gherkin parsing
- Generate vector embeddings from test scenarios using sentence-transformers
- Store embeddings in PostgreSQL with pgvector extension
- Perform semantic search to find relevant test scenarios
- **Generate new test cases (RAG)**: retrieve similar scenarios and use a local LLM to generate a new scenario
- Provide an interactive web UI using Streamlit

## Architecture

```
Cucumber Feature Files → Gherkin Parser → Scenario Text → 
Sentence Transformers → Vector Embeddings → PostgreSQL (pgvector) → 
Semantic Search → Streamlit UI
```

## Project Structure

```
grt/
├── features/                    # Cucumber feature files (10 scenarios)
│   ├── user_registration.feature
│   ├── user_login.feature
│   ├── product_search.feature
│   ├── add_to_cart.feature
│   ├── checkout.feature
│   ├── payment.feature
│   ├── order_tracking.feature
│   ├── book_reviews.feature
│   ├── wishlist.feature
│   └── inventory_management.feature
├── scripts/
│   ├── parse_cucumber.py        # Parse .feature files and extract scenarios
│   ├── generate_embeddings.py   # Generate vector embeddings
│   └── setup_database.py        # Initialize PostgreSQL schema and pgvector
├── app.py                       # Streamlit UI application
├── config.py                    # Configuration settings
├── requirements.txt             # Python dependencies
├── docker-compose.yml           # PostgreSQL with pgvector setup
└── README.md                    # This file
```

## Prerequisites

- Python 3.9 or higher
- Docker and Docker Compose (for PostgreSQL)
- pip (Python package manager)

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Note:** The first time you run this, sentence-transformers will download the model (~80MB). This happens automatically.

### 2. Start PostgreSQL with pgvector

```bash
docker-compose up -d
```

This will start a PostgreSQL container with the pgvector extension enabled. The database will be accessible on `localhost:5432`.

### 3. Setup Database Schema

```bash
python scripts/setup_database.py
```

This script will:
- Create the database if it doesn't exist
- Enable the pgvector extension
- Create the `cucumber_scenarios` table
- Create the vector index for efficient similarity search

### 4. Generate Embeddings

```bash
python scripts/generate_embeddings.py
```

This script will:
- Parse all `.feature` files in the `features/` directory
- Extract scenarios using Gherkin parser
- Generate vector embeddings using sentence-transformers
- Store scenarios and embeddings in PostgreSQL

### 5. Launch the Streamlit UI

```bash
streamlit run app.py
```

The UI will open in your browser at `http://localhost:8501`

## Usage

### Searching for Scenarios

1. Open the Streamlit UI (see step 5 above)
2. Enter a natural language query in the search box, for example:
   - "Is user registration tested?"
   - "Are there tests for payment processing?"
   - "Show me checkout scenarios"
   - "What tests exist for inventory management?"
3. View the results showing similar scenarios with similarity scores
4. Use the sidebar to filter by feature file or adjust the number of results

### Generating a test case (RAG)

1. Open the **"✨ Generate test case"** tab in the Streamlit UI
2. Ensure a local LLM is running (e.g. [Ollama](https://ollama.ai) with `ollama run llama3.2`)
3. Describe the scenario you want (e.g. "User resets password via email and logs in with new password")
4. Click **Generate test case**. The app retrieves similar scenarios from your corpus and asks the LLM to generate a new Gherkin scenario in the same style
5. Optionally expand "Similar scenarios used as context" to see which scenarios were used

**Configuration:** Set `LLM_BASE_URL` (default `http://localhost:11434/v1` for Ollama) and `LLM_MODEL` (e.g. `llama3.2`) in `.env` or `config.py`.

### Example Queries

- "Is user registration tested?"
- "Are there tests for payment processing?"
- "Show me checkout scenarios"
- "What tests exist for inventory management?"
- "Find scenarios related to book reviews"
- "Are there tests for adding items to cart?"

## How It Works

### Parsing Approach

We use proper Gherkin parsing (not string manipulation):
- The `gherkin-official` library parses `.feature` files according to Gherkin syntax rules
- We extract structured data: feature name, scenario name, and all steps (Given/When/Then/And/But)
- We combine these into a single "scenario text" string that captures the semantic meaning
- This structured text is what gets embedded, making semantic search more accurate

### Embedding Generation

- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (lightweight, fast, good quality)
- **Dimension**: 384-dimensional vectors
- Each scenario's combined text is converted to a vector embedding

### Semantic Search

- User queries are converted to embeddings using the same model
- PostgreSQL with pgvector performs cosine similarity search
- Results are ranked by similarity score (1.0 = identical, 0.0 = completely different)

## Configuration

You can customize the system by modifying `config.py` or setting environment variables:

- `DB_HOST`: PostgreSQL host (default: localhost)
- `DB_PORT`: PostgreSQL port (default: 5432)
- `DB_NAME`: Database name (default: cucumber_db)
- `DB_USER`: Database user (default: cucumber_user)
- `DB_PASSWORD`: Database password (default: cucumber_pass)
- `EMBEDDING_MODEL`: Sentence transformer model (default: sentence-transformers/all-MiniLM-L6-v2)
- `FEATURES_DIR`: Directory containing feature files (default: features)
- `DEFAULT_TOP_K`: Default number of search results (default: 5)
- `LLM_BASE_URL`: Local LLM API base URL (default: http://localhost:11434/v1 for Ollama)
- `LLM_MODEL`: Model name for generation (default: llama3.2)
- `RAG_TOP_K`: Number of similar scenarios to use as context when generating (default: 5)

## Technology Stack

- **Python 3.9+**: Programming language
- **sentence-transformers**: Local embedding generation (open source)
- **PostgreSQL 15+**: Database
- **pgvector**: Vector similarity search extension
- **Streamlit**: Web UI framework
- **gherkin-official**: Parse Cucumber/Gherkin files
- **psycopg2**: PostgreSQL adapter
- **python-dotenv**: Environment configuration
- **openai**: Client for OpenAI-compatible APIs (used for local LLM: Ollama, LM Studio, etc.)

## Troubleshooting

### Database Connection Errors

If you see database connection errors:
1. Make sure PostgreSQL is running: `docker-compose ps`
2. Start PostgreSQL if needed: `docker-compose up -d`
3. Wait a few seconds for the database to be ready

### No Results Found

If searches return no results:
1. Make sure embeddings were generated: `python scripts/generate_embeddings.py`
2. Check that feature files exist in the `features/` directory
3. Verify the database has data: Connect to PostgreSQL and run `SELECT COUNT(*) FROM cucumber_scenarios;`

### Model Download Issues

If the model fails to download:
- Check your internet connection
- The model will be cached after first download (~80MB)
- You can manually download from Hugging Face if needed

## Adding New Feature Files

When you add or modify Cucumber `.feature` files in the `features/` directory, you need to regenerate embeddings so that the database stays in sync with the test scenarios.

From the project root:

```bash
# Activate the virtual environment
source venv/bin/activate

# Regenerate embeddings (parses all .feature files and refreshes DB rows)
python scripts/generate_embeddings.py
```

This script will:
- Parse all `.feature` files in the `features/` directory using the Gherkin parser
- Extract scenarios and build the combined `scenario_text` for each scenario (used for embeddings and full-text search)
- Store raw Gherkin for each scenario (`scenario_gherkin`) for RAG so the LLM sees real syntax
- Generate fresh vector embeddings using sentence-transformers
- Truncate and repopulate the `cucumber_scenarios` table
- Recompute the `scenario_tsv` full-text column for each row

If the database schema was updated (e.g. a new `scenario_gherkin` column), run `python scripts/setup_database.py` once to recreate the table, then run `python scripts/generate_embeddings.py` again.

Because this is a small-scale POC (10–100 scenarios), the script **rebuilds all embeddings from scratch** for simplicity instead of doing incremental updates. For larger deployments, you could optimize this by only upserting changed/new scenarios.

If you are using a remote PostgreSQL instance (for example, when deploying the Streamlit app), make sure your `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` environment variables (or values in `config.py`) point to that remote database before running the command.

## Limitations

This is a POC with the following limitations:
- Designed for small-scale use (10-100 scenarios)
- Single embedding model (not fine-tuned for test scenarios)
- Basic UI without advanced filtering options
- No authentication or multi-user support

## Future Enhancements

Potential improvements for production use:
- Fine-tune embedding model on test scenario data
- Add more advanced filtering and search options
- Support for scenario outlines and data tables
- Integration with CI/CD pipelines
- Multi-user support with authentication
- Export/import functionality
- Analytics and usage tracking

## License

This is a proof-of-concept project. Use as needed.

## Support

For issues or questions, please check the troubleshooting section above or review the code comments in the scripts.


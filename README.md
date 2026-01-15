# Multi-Agent Infographic System

A LangGraph-based system that automatically generates infographics using multiple AI agents working in parallel.

## Architecture

```
Query → Orchestrator (RAG + Style) → SVG Template → 
Planning → Subagents (visualization) → Synthesizer → Final SVG
```

### Key Components

1. **RAG Retriever**: Finds similar infographic examples based on user query
2. **Orchestrator**: Transforms query, retrieves examples, generates base SVG, and plans visualizations
3. **Subagents**: Execute individual visualization tasks in parallel
4. **Synthesizer**: Combines all elements into final infographic

## Setup

1. **Create virtual environment (Required on macOS):**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure API keys:**
Copy `config.example.toml` to `config.toml` and add your keys:
- Anthropic API key (required)
- OpenAI API key (required for RAG embeddings)
- Tavily API key (optional, for web search)
- LangSmith API key (optional, for tracing)

3. **Setup infographic examples:**
```bash
# Compute embeddings for the included example templates
python compute_example_embeddings.py
```

4. **Create data folder (optional):**
Place any CSV files in the `data/` folder for visualizations.

5. **Enable LangSmith tracing (optional):**
Set `tracing = true` in the `[langsmith]` section of `config.toml` to track all LLM calls, agent decisions, and workflow execution in LangSmith.

## Usage

Run with a query:
```bash
python3 main.py "Climate change impacts on global temperature"
```

Or run interactively:
```bash
python3 main.py
```

## Output

The system generates organized output directories:
```
outputs/
└── Your_Query_Name/
    ├── base_template.png
    ├── elements/ (SVG files)
    ├── elements_png/ (PNG conversions)
    ├── final_infographic.png
    └── references.md
```

## Features

- **RAG-based styling**: Retrieves similar infographic examples to guide design
- **Query transformation**: Converts casual queries to structured descriptions
- **Dynamic task planning**: Orchestrator analyzes template and plans visualizations
- **Parallel execution**: Multiple subagents work simultaneously
- **Tool integration**: Web search, CSV data, matplotlib charts, icons
- **Pure SVG output**: Scalable, editable final result
- **LangSmith tracing**: Full observability of agent interactions and decisions
- **Extensible examples**: Add your own infographic templates for the RAG system

## Managing Infographic Examples

Add your own example templates to improve the RAG system:

```bash
# Add a new example
python manage_embeddings.py create \
  --id "my_example" \
  --description "Modern timeline showing tech evolution" \
  --svg-file "path/to/template.svg" \
  --style "modern" \
  --layout "timeline"

# List all examples
python manage_embeddings.py list

# Search for similar examples
python manage_embeddings.py search "tech timeline"
```

See `examples/README.md` for more details.

## Limitations

- Requires Claude models (Opus 4, Sonnet 4) and OpenAI embeddings
- API costs vary based on complexity
- SVG generation quality depends on example templates
- RAG effectiveness improves with more diverse examples

## Example Queries

- "Global renewable energy adoption trends"
- "COVID-19 vaccination rates by country"
- "Machine learning algorithm comparison"
- "Startup funding stages explained"

## Sample Data Available

The `data/` folder contains example CSV files:
- `global_temperature_anomaly.csv` - Climate trends
- `ai_adoption_by_industry.csv` - AI adoption rates
- `covid_vaccination_rates.csv` - Vaccination statistics
- `startup_funding_stages.csv` - Startup funding data
- `renewable_energy_growth.csv` - Renewable energy capacity

## Troubleshooting

- **Missing API keys**: Check `config.toml` has all required keys
- **Model errors**: Models updated to use `claude-3-5-sonnet-20241022`
- **SVG errors**: Check `outputs/subagent_svgs/` for individual elements
- **Network errors**: Ensure API endpoints are accessible
- **Dependencies**: Use virtual environment as shown in setup

## Additional Documentation

- `query_examples.md` - Detailed query examples with CSV usage
- `workflow_diagram.md` - Visual workflow and architecture details
- `SETUP_ISSUES.md` - Common issues and solutions
- `limitations.md` - System limitations and design decisions

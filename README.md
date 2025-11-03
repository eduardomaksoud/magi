# Multi-Agent Infographic System

A LangGraph-based system that automatically generates infographics using multiple AI agents working in parallel.

## Architecture

```
Query → Stability AI (template) → Claude (SVG conversion) → 
Opus (planning) → Subagents (visualization) → Opus (composition) → Final SVG
```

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
- Stability AI API key (required)
- Tavily API key (optional, for web search)
- LangSmith API key (optional, for tracing)

3. **Create data folder (optional):**
Place any CSV files in the `data/` folder for visualizations.

4. **Enable LangSmith tracing (optional):**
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

The system generates:
- Base template image: `outputs/base_images/`
- SVG draft: `outputs/svg_drafts/`
- Individual elements: `outputs/subagent_svgs/`
- Final infographic: `outputs/final/`

## Features

- **Dynamic task planning**: Orchestrator analyzes template and plans visualizations
- **Parallel execution**: Multiple subagents work simultaneously
- **Tool integration**: Web search, CSV data, matplotlib charts, icons
- **Refinement loop**: Optional iteration to improve quality
- **Pure SVG output**: Scalable, editable final result
- **LangSmith tracing**: Full observability of agent interactions and decisions

## Limitations

- Requires specific Claude models (Opus 4, Sonnet 4)
- API costs approximately $5-10 per infographic
- SVG generation can be unreliable
- See `limitations.md` for detailed analysis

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

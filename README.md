# MAGI — Multi-Agent Infographic Generation

MAGI is a LangGraph pipeline that turns a plain-text topic into a fully composed infographic. It uses multiple AI agents in parallel to research the topic via Tavily and produce SVG visualization elements, which are then composed into a final image by an image generation model.

Results produced by MAGI were reported in [dissertation link coming soon].

---

## How it works

![MAGI pipeline](workflow.png)

The pipeline runs in four stages:

1. **Orchestrator** — reads the query and plans N visualization elements (typically 3–6)
2. **Visualization Subagents** — run in parallel, one per element; each researches the topic and produces an SVG component using the toolset below
3. **Synthesizer** — takes all element PNGs and composes them into candidate infographics using an image generation model
4. **Judge** — scores each candidate on usefulness, legibility, design, and aesthetics; selects the best

Each subagent has access to:
- **Web search** (Tavily) — for facts and statistics
- **Dataset search** (Tavily) — finds public CSV/Excel datasets to load in charts
- **Matplotlib code execution** — generates chart SVGs
- **Iconify API** — fetches SVG icons
- **SVG vision analysis** — uses a vision model to verify element quality before finalizing

---

## Requirements

### Python

Python **3.10 or higher** is required (the codebase uses `X | Y` union type syntax).

```bash
python3 --version   # should print 3.10+
```

### System dependency: Cairo

The pipeline converts SVGs to PNGs using [cairosvg](https://cairosvg.org), which requires the Cairo graphics library to be installed at the system level.

**macOS (Homebrew):**
```bash
brew install cairo
```

**Ubuntu / Debian:**
```bash
sudo apt-get install libcairo2-dev pkg-config python3-dev
```

**Windows:** Follow the [CairoSVG installation guide](https://cairosvg.org/documentation/).

### API keys

| Key           | Required for                                        | Where to get                          |
| ------------- | --------------------------------------------------- | ------------------------------------- |
| **Anthropic** | Anthropic suite (orchestrator, subagents, judge)    | [console.anthropic.com](https://console.anthropic.com) → API Keys |
| **OpenAI**    | OpenAI suite, or `gpt-image-2` synthesis (default)  | [platform.openai.com](https://platform.openai.com) → API Keys |
| **Google**    | Google suite, or Gemini image synthesis             | [aistudio.google.com](https://aistudio.google.com) → Get API Key |
| **Tavily**    | Web search and dataset search (always required)     | [app.tavily.com](https://app.tavily.com) → API Keys |
| LangSmith     | Optional — pipeline tracing only                    | [smith.langchain.com](https://smith.langchain.com) |

**Minimum to run the Anthropic suite: Anthropic + OpenAI + Tavily.**

The Anthropic suite uses Anthropic models for all text agents but falls back to OpenAI's `gpt-image-2` for image synthesis (the step that assembles elements into a final infographic). If you want to avoid OpenAI entirely, use the Google suite instead.

---

## Installation

**1. Clone the repository**
```bash
git clone <repo-url>
cd infographic-multi-agent
```

**2. Create a virtual environment**
```bash
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

**3. Install Python dependencies**
```bash
pip install -r requirements.txt
```

**4. Verify the installation**
```bash
python -c "import cairosvg; print('cairosvg OK')"
python -c "from graphs.workflow import create_infographic_workflow; print('pipeline OK')"
```

If the first command fails with `OSError: no library called "cairo"`, install Cairo at the system level (see Requirements above) and then re-run `pip install cairosvg`.

---

## Configuration

**1. Copy the example config**
```bash
cp config.example.toml config.toml
```

**2. Fill in your API keys**

Open `config.toml` and replace the placeholder values under `[api]`:
```toml
[api]
anthropic_api_key = "sk-ant-..."
openai_api_key    = "sk-..."
google_api_key    = "AIza..."
tavily_api_key    = "tvly-..."
```

Keys for providers you are not using can be left as-is — they will not be validated unless that provider is selected by the active suite.

**3. Choose a suite**

A suite defines which provider and model handles each agent role. The default suite used is the first one defined in `config.toml` — which is `anthropic` in the example.

| Suite       | Text agents            | Image synthesis         | Keys required                   |
| ----------- | ---------------------- | ----------------------- | ------------------------------- |
| `anthropic` | Claude (Opus + Sonnet) | `gpt-image-2` (OpenAI)  | Anthropic + OpenAI + Tavily     |
| `openai`    | GPT-4o                 | `gpt-image-2` (OpenAI)  | OpenAI + Tavily                 |
| `google`    | Gemini 2.5 Pro/Flash   | Gemini image generation | Google + Tavily                 |

You pass the suite at runtime with `--suite <name>`. If omitted, the first suite defined in `config.toml` is used.

---

## Usage

**Basic — pass topic as argument:**
```bash
python main.py "Global rise of renewable energy"
```

**Interactive — prompted for topic:**
```bash
python main.py
# Enter infographic topic: Global rise of renewable energy
```

**With a specific suite:**
```bash
python main.py --suite openai "Ocean plastic pollution"
python main.py --suite google "Income inequality across nations"
```

### Expected runtime

A typical run takes **3–10 minutes** depending on topic complexity and provider. The subagent stage (parallel) is usually the longest. Progress is printed to the terminal as each stage completes.

### Cost estimates (approximate)

| Suite       | Typical cost per run |
| ----------- | -------------------- |
| `anthropic` | $0.50 – $2.00        |
| `openai`    | $0.30 – $1.50        |
| `google`    | $0.10 – $0.80        |

Image synthesis (`gpt-image-2` or Gemini) is typically the largest line item.

---

## Output

Each run creates a folder under `outputs/`:

```
outputs/Global_rise_of_renewable_energy/
├── elements/
│   ├── svg/               SVG files for each visualization element
│   └── png/               PNG conversions of each element
├── candidates/            Candidate infographics from the image model
├── selected/
│   └── infographic.png    Final selected infographic
├── sources.md             Web sources cited by subagents
├── scores.json            Judge scores for each candidate
├── metrics.json           Token usage and timing per element and stage
└── trace.json             Full pipeline trace (prompts, tool calls, outputs)
```

The final result is always at `selected/infographic.png`.

---

## Configuration reference

All settings live in `config.toml` (copied from `config.example.toml`). Only the values below are read by the pipeline.

### `[api]`
| Key                 | Description              |
| ------------------- | ------------------------ |
| `anthropic_api_key` | Anthropic API key        |
| `openai_api_key`    | OpenAI API key           |
| `google_api_key`    | Google AI Studio API key |
| `tavily_api_key`    | Tavily search API key    |

### `[langsmith]`
| Key        | Default | Description                       |
| ---------- | ------- | --------------------------------- |
| `tracing`  | `false` | Set to `true` to enable LangSmith |
| `endpoint` | —       | LangSmith endpoint URL            |
| `api_key`  | —       | LangSmith API key                 |
| `project`  | —       | LangSmith project name            |

### `[agents.orchestrator]`
| Key            | Default  | Description                                       |
| -------------- | -------- | ------------------------------------------------- |
| `max_tokens`   | 8192     | Max output tokens for the planning step           |
| `temperature`  | 0.2      | Sampling temperature                              |
| `max_elements` | _(none)_ | Cap the number of visualization elements planned  |

### `[agents.subagent]`
| Key              | Default | Description                      |
| ---------------- | ------- | -------------------------------- |
| `max_tokens`     | 16000   | Max output tokens per subagent   |
| `max_iterations` | 10      | Max tool-use steps per subagent  |

### `[agents.vision]`
| Key           | Default | Description                        |
| ------------- | ------- | ---------------------------------- |
| `max_tokens`  | 1000    | Max tokens for SVG vision analysis |
| `temperature` | 0.3     | Sampling temperature               |

### `[agents.synthesizer]`
| Key              | Default  | Description                                  |
| ---------------- | -------- | -------------------------------------------- |
| `image_count`    | 3        | Number of candidate infographics to generate |
| `image_size`     | `"auto"` | Output image size (OpenAI parameter)         |
| `image_quality`  | `"high"` | Output image quality (OpenAI parameter)      |
| `background`     | `"auto"` | Background mode (OpenAI parameter)           |
| `input_fidelity` | `"high"` | Reference image fidelity (OpenAI parameter)  |

### `[agents.judge]`
| Key           | Default | Description                              |
| ------------- | ------- | ---------------------------------------- |
| `max_tokens`  | 4096    | Max tokens for the scoring step          |
| `temperature` | 0.1     | Sampling temperature (low = consistent)  |

### `[suites.*]`
Each suite defines provider + model per agent role. You can add custom suites by following the existing pattern:

```toml
[suites.my_suite.orchestrator]
provider = "anthropic"   # "anthropic" | "openai" | "google"
model    = "claude-opus-4-5-20251101"

[suites.my_suite.synthesizer]
image_model = "gpt-image-2"   # or "gemini-2.0-flash-preview-image-generation"
```

---

## Troubleshooting

**`OSError: no library called "cairo"` or `cairosvg` import fails**
Install the Cairo system library — see [Requirements → System dependency](#system-dependency-cairo) above.

**`API key not set or is a placeholder`**
Your `config.toml` still has a `"your_..._api_key_here"` value. Replace it with a real key.

**`No module named 'langgraph'` or similar import error**
You are not in the virtual environment. Run `source venv/bin/activate` first.

**Subagents time out or hit recursion limits**
Reduce `agents.subagent.max_iterations` or set `agents.orchestrator.max_elements` to `3` or `4` in `config.toml`.

**Pipeline crashes at the synthesizer stage**
Check that your OpenAI key (or Google key for the Google suite) has access to image generation and has billing enabled — image generation requires a funded account.

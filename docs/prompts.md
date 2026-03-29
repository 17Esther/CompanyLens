# AI Prompts & Tools Used During Development

## Development Tools

- **Cursor IDE** with Claude for code generation, architecture review, and iterative improvement
- **Google Gemini 2.5 Flash** as the runtime AI model for memo generation, structured extraction, and evaluation

## Key Prompts Used While Building

### Architecture & Scope
> "Rate my project based on the hackathon brief. I want to build a corporate finance autopilot..."

Used to validate scope, identify gaps (agentic tool-calling, RAG, evaluation), and prioritize improvements.

### Agentic Workflow
> "Design a Gemini function-calling agent with real DB tools (RAG search, financials, DCF) to autonomously gather data and produce an investor memo"

Led to `backend/app/ai/agent.py` — a ReAct-style agent loop where the model decides which tools to call and in what order.

### RAG Implementation
> "Implement document chunking and TF-IDF retrieval over ingested SEC filings and web content using scikit-learn"

Led to `backend/app/ai/rag.py` — overlapping chunking + TF-IDF vectors + cosine similarity search.

### Financial Model Design
> "Build a segment-level 3-case forecast model for Alphabet with Search, YouTube, Cloud, and Other revenue drivers, plus DCF valuation"

Led to `backend/app/analysis/forecast.py` — forward projections with editable assumptions.

## Runtime AI Prompts

The full prompt templates used by the system at runtime are in the codebase:

| File | Purpose |
|------|---------|
| `backend/app/ai/prompts.py` | Sequential pipeline prompts: positioning, financial analysis, scenario commentary, advisory, memo compilation |
| `backend/app/ai/agent.py` | Agentic system prompt with tool descriptions and output format specification |
| `backend/app/ai/evaluation.py` | Self-evaluation rubric scoring memo quality on 5 dimensions |

## Structured Output

The positioning step uses Gemini's JSON structured output mode with a Pydantic schema (`PositioningAnalysis`) to extract typed fields — business model, competitive moat, revenue streams, risks, and sources — rather than free-form text. This demonstrates combining LLM generation with typed extraction and validation.

## Evaluation Rubric

The self-evaluation step scores generated memos on:
1. **Factual grounding** — Are claims backed by specific data?
2. **Citation coverage** — Are [SEC], [IR], [Market], [Model] tags used appropriately?
3. **Completeness** — Are all required memo sections present?
4. **Analytical depth** — Does analysis go beyond surface description?
5. **Professional tone** — Is writing concise and investor-appropriate?

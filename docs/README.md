# BakhawAI documentation

BakhawAI is a mangrove planting guide chatbot for the Philippines. The model (Gemini) chooses what to do; Python runs the tools.

## Tools

| Tool | What it does | Doc |
|---|---|---|
| `recommend_species` | Ranks species for a planting site | [recommend_species.md](tools/recommend_species.md) |
| `planting_guide` | Page-cited planting and nursery points | [planting_guide.md](tools/planting_guide.md) |
| `seedling_calculator` | Counts seedlings for an area | [seedling_calculator.md](tools/seedling_calculator.md) |
| `search_knowledge` | Searches the cited notes (RAG) | [search_knowledge.md](tools/search_knowledge.md) |

## Other parts

| Topic | Doc |
|---|---|
| Decide-and-tool loop, model, keys, prompt and guardrails | [agent.md](agent.md) |
| Conversation and site memory | [memory.md](memory.md) |
| Knowledge base, data tables and how to rebuild them | [knowledge.md](knowledge.md) |
| Server API and web page | [web.md](web.md) |
| Running, testing, deploying, troubleshooting | [setup.md](setup.md) |

## Flow

```
browser -> POST /api/chat -> decide (Gemini) --> answer
                               ^      |
                               |      v
                               +--- tool (Python)     at most 4 decisions per message
```

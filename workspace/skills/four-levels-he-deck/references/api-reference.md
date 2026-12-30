# צורת הקריאה הנכונה בכל רמה

הקוד נבדק מול הגרסאות שב-requirements.txt. החליפו את `CELL_DATA`, `organelle_lookup`, `MITO` והנתונים בשמות מה-brief. המשתנים `llm` ו-`workdir` מוגדרים מראש ואין להגדיר אותם בשקופית.

## רמה 1: כלי (runs_locally: true)
```python
from langchain_core.tools import tool

CELL_DATA = {
    "MITO": {"name": "Mitochondria",
             "function": "Energy production (ATP)"},
}

@tool
def organelle_lookup(code: str) -> dict:
    """Look up an organelle in the local catalog."""
    missing = {"error": "Unknown code"}
    return CELL_DATA.get(code.upper(), missing)

print(organelle_lookup.invoke({"code": "MITO"}))
```

## רמה 2: גרף (runs_locally: true, depends_on: שקופית הקוד של רמה 1)
```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    code: str
    facts: dict

def lookup(state):
    return {"facts": organelle_lookup.invoke(state["code"])}

builder = StateGraph(State)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
builder.add_edge("lookup", END)
print(builder.compile().invoke({"code": "MITO"}))
```

## רמה 3: סוכן (runs_locally: false, depends_on: שקופית הקוד של רמה 1)
```python
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model=llm,
    tools=[organelle_lookup],
    system_prompt="Answer in Hebrew. Use organelle_lookup.",
    checkpointer=InMemorySaver(),
)
config = {"configurable": {"thread_id": "student-1"}}
question = "What is MITO?"
result = agent.invoke(
    {"messages": [("user", question)]}, config)
print(result["messages"][-1].content)
```

## רמה 4: מסגרת עבודה (runs_locally: false, depends_on: שקופית הקוד של רמה 1)
```python
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

backend = FilesystemBackend(
    root_dir=str(workdir), virtual_mode=True)
guide_agent = create_deep_agent(
    model=llm,
    tools=[organelle_lookup],
    backend=backend,
    skills=["/skills/"],
    system_prompt="Plan first, then write the guide.",
)
task = "Write a short guide about MITO to /guide.md"
guide_agent.invoke({"messages": [("user", task)]})
print((workdir / "guide.md").is_file())
```

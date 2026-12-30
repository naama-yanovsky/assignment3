"""תהליך הסוכן: brief -> outline -> בדיקות -> build_deck -> עד שני סבבי תיקון.

Python מנהל את גבולות הלולאה. הסוכן כותב את התוכן ומפעיל את הכלים.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.callbacks import BaseCallbackHandler

from . import paths
from .checks import LIMITS, check_outline, check_pptx, parse_outline, run_local_examples
from .export import check_pdf, export_pdf
from .tools import load_sources, make_tools, scenario_tool

MAX_REPAIR_ROUNDS = 2            # אחרי הבנייה הראשונה
MAX_MODEL_CALLS_PER_ROUND = 45   # לכל סבב, כולל הראשון
MAX_SECONDS = 1500               # לא מתחילים סבב חדש אחרי הזמן הזה
SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{8,}|lsv2_[A-Za-z0-9_]+|Bearer\s+\S+)")

SYSTEM = """You build one Hebrew teaching deck by following the four-levels-he-deck skill.
Your first call must be read_file on /skills/four-levels-he-deck/SKILL.md. Then read /brief.json, /sources.json,
/sources_text/facts.md and the skill references. Only then write slides, in order, with save_slides.
Do not call build_deck before validate_outline returned valid true. Do not stop before build_deck returned ok.
Change slides only with save_slides. Never use edit_file or write_file on outline.json.
Copy imports and call shapes from api-reference.md and adapt the names to the brief. Never invent an API.
Write the slide content yourself from the brief. Never report success unless build_deck returned status ok."""


class Trace(BaseCallbackHandler):
    """לוג מצומצם: שם כלי, קלט ותוצאה מקוצרים, זמן. בלי מפתחות ובלי חשיבה פנימית."""

    def __init__(self, file: Path, mode: str):
        self.file, self.mode, self.calls, self.tokens = file, mode, 0, {"input": 0, "output": 0}
        self.round, self.open = 0, {}

    def write(self, **event):
        event = {"time": datetime.now().isoformat(timespec="seconds"), "mode": self.mode, "round": self.round, **event}
        with self.file.open("a", encoding="utf-8") as f:
            f.write(SECRET.sub("[hidden]", json.dumps(event, ensure_ascii=False)) + "\n")

    def on_chat_model_start(self, serialized, messages, **kw):
        self.calls += 1

    def on_llm_end(self, response, **kw):
        for gen in response.generations:
            use = getattr(getattr(gen[0], "message", None), "usage_metadata", None) or {}
            self.tokens["input"] += use.get("input_tokens", 0)
            self.tokens["output"] += use.get("output_tokens", 0)

    def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kw):
        args = {k: v for k, v in (inputs or {}).items() if k != "runtime"}
        if "slides" in args:
            args = {"slides": [(s.get("id") if isinstance(s, dict) else getattr(s, "id", "?")) for s in args["slides"]]}
        self.open[run_id] = (serialized.get("name"), time.time())
        self.write(event="tool_start", tool=serialized.get("name"), args=str(args)[:300])

    def on_tool_end(self, output, *, run_id, **kw):
        name, t = self.open.pop(run_id, ("?", time.time()))
        self.write(event="tool_end", tool=name, ms=int((time.time() - t) * 1000),
                   result=str(getattr(output, "content", output))[:400])

    def on_tool_error(self, error, *, run_id, **kw):
        name, _ = self.open.pop(run_id, ("?", 0))
        self.write(event="tool_error", tool=name, result=str(error)[:300])


def get_model():
    """המודל נבחר ב-.env. ברירת המחדל של הקורס היא OpenAI, ואפשר גם ספק אחר."""
    from dotenv import load_dotenv
    from langchain.chat_models import init_chat_model
    load_dotenv(paths.ROOT / ".env", override=False)
    name = os.environ.get("MODEL_NAME", "").strip()
    provider = os.environ.get("MODEL_PROVIDER", "openai").strip()
    key_name = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
                "google_genai": "GOOGLE_API_KEY"}.get(provider)
    if not name or (key_name and not os.environ.get(key_name)):
        raise RuntimeError(f"חסר MODEL_NAME או {key_name} בקובץ .env (ראי .env.example)")
    return init_chat_model(name, model_provider=provider, timeout=180, max_retries=2)


def _agent(model, run_dir: Path):
    from deepagents import create_deep_agent
    from deepagents.backends import FilesystemBackend
    return create_deep_agent(
        model=model, tools=make_tools(run_dir), system_prompt=SYSTEM, skills=["/skills/"],
        backend=FilesystemBackend(root_dir=str(paths.WORKSPACE), virtual_mode=True),
        middleware=[ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS_PER_ROUND, exit_behavior="end")])


def _verify(run_dir: Path, name: str) -> tuple[list[dict], int]:
    """בדיקה עצמאית מהדיסק. לא נשענת על מה שהסוכן אמר."""
    spec = run_dir / "outline.json"
    if not spec.is_file():
        return [{"check": "file", "where": "outline.json", "message": "הסוכן לא כתב outline"}], 0
    try:
        data = json.loads(spec.read_text(encoding="utf-8"), strict=False)
    except json.JSONDecodeError as exc:
        return [{"check": "json", "where": "outline.json", "message": f"JSON לא תקין: {exc}"}], 0
    outline, errors = parse_outline(data)
    if not outline:
        return errors, 0
    errors = check_outline(outline, load_sources(), scenario_tool()) + run_local_examples(outline)[1]
    pptx = run_dir / f"{name}.pptx"
    errors += check_pptx(pptx, outline)
    built = run_dir / f"{name}.spec.json"
    if built.is_file() and json.loads(built.read_text(encoding="utf-8")) != outline.model_dump():
        errors.append({"check": "file", "where": name, "message": "ה-outline השתנה אחרי הבנייה; צריך לבנות שוב"})
    return errors, len(outline.slides)


def run(model=None, mode: str = "agent") -> dict:
    """מריץ את התהליך המלא ומחזיר דוח סופי עם סטטוס מפורש."""
    model = model or get_model()
    run_dir = paths.WORKSPACE / "runs" / datetime.now().strftime(f"{mode}_%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True)
    virtual = "/" + run_dir.relative_to(paths.WORKSPACE).as_posix()
    trace = Trace(run_dir / "trace.jsonl", mode)
    agent = _agent(model, run_dir)
    started, rounds, errors, before = time.time(), [], [], None
    status = "not_started"
    for n in range(MAX_REPAIR_ROUNDS + 1):
        if n and time.time() - started > MAX_SECONDS:
            status = "stopped_time_limit"
            break
        trace.round, name, calls0 = n, f"deck_r{n}", trace.calls
        if n == 0:
            task = (f"Create the full deck from /brief.json. Your outline is saved at {virtual}/outline.json "
                    f"by save_slides. Call build_deck with output_name {name}.")
        else:
            task = (f"Repair round {n} of {MAX_REPAIR_ROUNDS}. The checks failed with this report:\n"
                    + json.dumps(errors[:25], ensure_ascii=False, indent=1)
                    + f"\nRead {virtual}/outline.json, fix only the slides in the report with save_slides, validate, "
                      f"then call build_deck with spec_path {virtual}/outline.json and output_name {name}.")
        failure = None
        try:
            agent.invoke({"messages": [{"role": "user", "content": task}]},
                         {"callbacks": [trace], "recursion_limit": 250})
        except Exception as exc:   # שגיאת רשת, מפתח או מודל: עוצרים ומדווחים, לא מתחזים להצלחה
            failure = SECRET.sub("[hidden]", f"{type(exc).__name__}: {exc}")[:400]
            trace.write(event="agent_error", result=failure)
        errors, count = _verify(run_dir, name)
        pdf_how = None
        if not errors:
            pdf, pdf_how = export_pdf(run_dir / f"{name}.pptx")
            errors += check_pdf(pdf, count)
        now = {(e["check"], e["where"], e["message"]) for e in errors}
        rounds.append({"round": n, "output": f"{name}.pptx", "slide_count": count, "errors": errors,
                       "fixed_since_last": sorted(f"{c} | {w} | {m}" for c, w, m in (before or set()) - now),
                       "model_calls": trace.calls - calls0, "agent_error": failure, "pdf_exporter": pdf_how})
        (run_dir / f"report_r{n}.json").write_text(json.dumps(rounds[-1], ensure_ascii=False, indent=2), encoding="utf-8")
        before = now
        if not errors:
            status = "ok"
            break
        if all(e["check"] == "pdf" for e in errors):
            status = "ok_without_pdf"     # ה-PPTX תקין; ייצוא ידני מתועד
            break
        if failure:
            status = "stopped_model_error"
            break
        status = "stopped_repair_limit"
    events = [json.loads(line) for line in trace.file.read_text(encoding="utf-8").splitlines()] if trace.file.is_file() else []
    skill_read = any(e.get("tool") == "read_file" and e["event"] == "tool_start" and paths.SKILL_VIRTUAL in e["args"] for e in events)
    final = {"status": status, "mode": mode, "run_dir": str(run_dir.relative_to(paths.ROOT)),
             "model": getattr(model, "model_name", None) or getattr(model, "model", type(model).__name__),
             "skill_read_by_agent": skill_read, "limits": {"repair_rounds": MAX_REPAIR_ROUNDS,
             "model_calls_per_round": MAX_MODEL_CALLS_PER_ROUND, "seconds": MAX_SECONDS, "layout": LIMITS},
             "evaluator_model_calls": 0, "model_calls": trace.calls, "tokens": trace.tokens,
             "seconds": round(time.time() - started, 1), "rounds": rounds, "remaining_errors": errors}
    (run_dir / "final_report.json").write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return final

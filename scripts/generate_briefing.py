"""Server-side AI curation. Runs in GitHub Actions, never in the browser.

Requires: OPENAI_API_KEY secret, `pip install openai`.
The previous valid briefing remains untouched after search / validation failure.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "data" / "briefing.json"
MODEL = os.environ.get("OPENAI_MODEL", "gpt-6.2-sol")
LOCAL_TZ = ZoneInfo("Europe/Berlin")
TODAY = datetime.now(LOCAL_TZ).date()

SOURCE_SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string"}, "url": {"type": "string"}},
    "required": ["label", "url"],
    "additionalProperties": False,
}
NEWS_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string"},
        "headline": {"type": "string"},
        "summary": {"type": "string"},
        "why_it_matters": {"type": "string"},
        "event_date": {"type": "string"},
        "sources": {"type": "array", "items": SOURCE_SCHEMA},
    },
    "required": ["category", "headline", "summary", "why_it_matters", "event_date", "sources"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "important": {"type": "array", "items": NEWS_SCHEMA},
        "positive": {"type": "array", "items": NEWS_SCHEMA},
        "closing": {"type": "string"},
    },
    "required": ["important", "positive", "closing"],
    "additionalProperties": False,
}


def normalized(url: str) -> str:
    """Compare source URL identity without fragments and tracking parameters."""
    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        return ""
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/") or "/", "", "", ""))


def valid_date(day: str) -> bool:
    try:
        d = datetime.strptime(day, "%Y-%m-%d").date()
        return TODAY - timedelta(days=8) <= d <= TODAY
    except (ValueError, TypeError):
        return False


def available_web_urls(response) -> set[str]:
    """Use URLs actually consulted by the research tool, not URLs guessed by the model."""
    urls: set[str] = set()
    for item in response.output:
        obj = item.model_dump() if hasattr(item, "model_dump") else item
        if obj.get("type") == "web_search_call":
            for source in obj.get("action", {}).get("sources", []) or []:
                if isinstance(source, dict):
                    v = normalized(str(source.get("url", "")))
                    if v:
                        urls.add(v)
        if obj.get("type") == "message":
            for section in obj.get("content", []) or []:
                for annotation in section.get("annotations", []) or []:
                    v = normalized(str(annotation.get("url", "")))
                    if v:
                        urls.add(v)
    return urls


def previously_seen() -> tuple[str, list[str]]:
    try:
        previous = json.loads(TARGET.read_text(encoding="utf-8"))
        if previous.get("demo"):
            return "", []
        headlines = [item.get("headline", "") for item in previous.get("important", []) + previous.get("positive", [])]
        return previous.get("date", ""), [s for s in headlines if s]
    except (OSError, ValueError, TypeError):
        return "", []


def validate_result(result: dict, allowed_urls: set[str]) -> dict:
    """Reject unsourced stories and refuse to overwrite last good briefing on errors."""
    if not allowed_urls:
        raise ValueError("Web search returned no verifiable source URLs")
    if not isinstance(result, dict) or not isinstance(result.get("important"), list) or not isinstance(result.get("positive"), list):
        raise ValueError("Invalid response structure")
    output = {"important": [], "positive": []}
    used_titles: set[str] = set()
    for field, maximum in (("important", 5), ("positive", 2)):
        for article in result[field][:maximum]:
            if not isinstance(article, dict) or not valid_date(article.get("event_date", "")):
                continue
            title = str(article.get("headline", "")).strip()
            text = str(article.get("summary", "")).strip()
            why = str(article.get("why_it_matters", "")).strip()
            if len(title) < 12 or len(text) < 30 or not why or title.casefold() in used_titles:
                continue
            source_list = []
            for source in article.get("sources", []):
                url = str(source.get("url", ""))
                if normalized(url) in allowed_urls:
                    source_list.append({"label": str(source.get("label", "Originalquelle"))[:90], "url": url})
            if not source_list:
                continue
            used_titles.add(title.casefold())
            output[field].append({
                "id": f"{TODAY.isoformat()}-{field}-{len(output[field])+1}",
                "category": str(article.get("category", "MELDUNG"))[:55],
                "headline": title[:160],
                "summary": text[:650],
                "why_it_matters": why[:400],
                "event_date": article["event_date"],
                "sources": source_list[:4],
            })
    if not output["important"] and not output["positive"]:
        raise ValueError("No new item passed the source/date checks; preserving previous briefing")
    return {
        "date": TODAY.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "demo": False,
        "important": output["important"],
        "positive": output["positive"],
        "closing": str(result.get("closing", "Für heute bist du informiert."))[:350],
    }


def main():
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY secret is missing; never put it in the frontend")
    previous_date, headlines = previously_seen()
    from openai import OpenAI
    client = OpenAI(timeout=180)
    query = f"""Stelle ein redaktionell sorgfältiges deutsches MORGENBRIEFING für {TODAY.isoformat()} zusammen.
    Suche über Web Search nach neuen belegten Entwicklungen seit dem letzten erfolgreichen Briefing ({previous_date or 'unbekannt'}).
    Recherchiere nicht bloß allgemeine Trends. Bitte wirklich Websuche benutzen.
    Höchstens 5 politisch/gesellschaftlich/wirtschaftlich und technologisch wichtige Meldungen aus Deutschland und der Welt,
    plus maximal 2 nachweislich positive substantielle Fortschritte in Wissenschaft, Medizin, Umwelt oder Gesellschaft.
    KI, Weltraum, Forschung und Verbrauchertechnologie besonders berücksichtigen, aber kein künstliches KI-Hype-Füllen;
    keine wiederholten Miniupdates aus einem separaten AGI/ASI-Newsmonitor.
    Für jede Meldung gib das echte Ereignisdatum im Format YYYY-MM-DD, eine neutrale Überschrift, 1-3 Sätze Zusammenfassung,
    1 Satz warum relevant und 1-3 DIREKTE QUELLENURLS aus der tatsächlich durchgeführten Suche.
    Verwende etablierte Qualitätsmedien sowie relevante Primärquellen; Reddit allein ist kein Beleg. Für wissenschaftliche
    Erfolge müssen Veröffentlichungs- bzw. Studienergebnisse klar sein. Keine Behauptung ohne überprüfbaren direkten Link.
    Erwähne kein Datum in der Zukunft; unterscheide Vorschläge, Studien und tatsächlich abgeschlossene Ereignisse.
    Keine Inhalte älter als 8 Tage. Wenn es wenig Relevantes gibt, gib weniger Meldungen zurück. Keine Wiederholungen:
    {json.dumps(headlines, ensure_ascii=False)}.
    Schluss: ein ruhiger Satz 'Was heute zählt'.
    Antworte ausschließlich im verlangten JSON-Schema."""
    response = client.responses.create(
        model=MODEL,
        tools=[{"type": "web_search"}],
        tool_choice="required",
        include=["web_search_call.action.sources"],
        text={"format": {"type": "json_schema", "name": "morgenklar_briefing", "strict": True, "schema": SCHEMA}},
        input=query,
        max_output_tokens=4200,
    )
    output = json.loads(response.output_text)
    actual_urls = available_web_urls(response)
    briefing = validate_result(output, actual_urls)
    tmp = TARGET.with_suffix(".tmp")
    tmp.write_text(json.dumps(briefing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(TARGET)
    print(f"Updated {TODAY} with {len(briefing['important'])} important, {len(briefing['positive'])} positive; {len(actual_urls)} verified URLs")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"No valid new briefing. Preserving previous file. Reason: {exc}", file=sys.stderr)
        sys.exit(1)

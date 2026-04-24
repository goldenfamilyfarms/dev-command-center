from __future__ import annotations
import os

class LLMClient:
    def __init__(self, provider: str | None = None):
        self.provider = provider or os.getenv("LLM_PROVIDER", "offline")

    def summarize(self, prompt: str, fallback_title: str = "Summary") -> str:
        if self.provider == "offline":
            return self._offline_summary(prompt, fallback_title)
        if self.provider == "openai":
            try:
                from openai import OpenAI
                client = OpenAI()
                resp = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    messages=[{"role":"user","content":prompt}],
                    temperature=0.2,
                )
                return resp.choices[0].message.content or ""
            except Exception as e:
                return f"LLM error, using fallback.\n\n{self._offline_summary(prompt, fallback_title)}\n\nError: {e}"
        return self._offline_summary(prompt, fallback_title)

    def _offline_summary(self, prompt: str, title: str) -> str:
        lines = [l for l in prompt.splitlines() if l.strip()]
        excerpt = "\n".join(lines[:80])
        return f"# {title}\n\nOffline summary mode is enabled. Review the source details below and refine manually or set LLM_PROVIDER=openai.\n\n```text\n{excerpt[:6000]}\n```"

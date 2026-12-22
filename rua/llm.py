"""One chat per episode through the Claude Code CLI in headless mode, with every built-in tool switched off.

Cost is what the CLI reports at list price. On a subscription nothing is billed per call, so read it as an API-equivalent price.
Any object with .ask(text, images) -> str, .cost, .tokens and .close() can replace this class.
"""
import base64, json, os, subprocess, tempfile, threading, queue

class LLMError(Exception):
    """The model service failed (limit, timeout, crash). Never the agent's fault, so the episode is discarded and retried."""

class ClaudeCLI:
    def __init__(self, system: str, model="claude-opus-5-6", effort="low", timeout=240):
        self.model, self.timeout, self.cost, self.tokens = model, timeout, 0., dict(input=0, cached=0, output=0); self.dir = tempfile.TemporaryDirectory()
        cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--model", model, "--effort", effort, "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--system-prompt", system]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, cwd=self.dir.name, env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}); self.q = queue.Queue(); threading.Thread(target=self._read, daemon=True).start()
    def _read(self):
        for l in self.p.stdout: self.q.put(l)
        self.q.put(None)
    def ask(self, text: str, images=()) -> str:
        body = [dict(type="image", source=dict(type="base64", media_type="image/jpeg", data=base64.b64encode(b).decode())) for b in images] + [dict(type="text", text=text)]
        self.p.stdin.write(json.dumps(dict(type="user", message=dict(role="user", content=body))) + "\n"); self.p.stdin.flush(); out = []
        while True:
            try: l = self.q.get(timeout=self.timeout)
            except queue.Empty: raise LLMError("the model did not answer in time") from None
            if l is None: raise LLMError("the model process ended")
            try: o = json.loads(l)
            except json.JSONDecodeError: continue
            if o.get("type") == "assistant": out += [c["text"] for c in o["message"]["content"] if c["type"] == "text"]
            if o.get("type") == "result":
                u = o.get("usage", {}); self.cost = o.get("total_cost_usd", self.cost); self.tokens["input"] += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0); self.tokens["cached"] += u.get("cache_read_input_tokens", 0); self.tokens["output"] += u.get("output_tokens", 0)
                if o.get("is_error"): raise LLMError(f"model error: {str(o.get('result'))[:300]}")
                if not u.get("output_tokens"): raise LLMError(f"empty answer: {str(o.get('result'))[:200]}")
                return "\n".join(out) or str(o.get("result", ""))
    def close(self):
        try: self.p.stdin.close(); self.p.wait(5)
        except Exception: self.p.kill()
        self.dir.cleanup()

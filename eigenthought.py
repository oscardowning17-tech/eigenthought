"""
consciousness_embodied.py — v7

Three agents. One shared graph. Free thought.

The graph already contains 1000+ concepts accumulated across prior runs.
Thoughts are conditioned on that topology. Web searches are driven by
what the graph already knows — its strongest nodes and edges — deepening
existing associations rather than chasing a curriculum.

No mission. No creator context. No formula library. Just thinking.

SETUP
    pip install google-genai groq requests numpy
    export GOOGLE_API_KEY=AIza...   (preferred — free, fast)
    export GROQ_API_KEY=gsk_...     (fallback)

RUN
    python3 consciousness_embodied.py
"""

from __future__ import annotations
import os, sys, time, random, signal, json, re, subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# ── Backend ───────────────────────────────────────────────────────────
try:
    from google import genai
    from google.genai import types as gtypes
    _GEMINI_LIB = True
except ImportError:
    _GEMINI_LIB = False

try:
    from groq import Groq as _Groq
    _GROQ_LIB = True
except ImportError:
    _GROQ_LIB = False

try:
    import requests
    WEB_ENABLED = True
except ImportError:
    WEB_ENABLED = False

_GK = os.environ.get("GOOGLE_API_KEY", "")
_RK = os.environ.get("GROQ_API_KEY",   "")

if _GROQ_LIB and _RK:
    _rclient = _Groq()
    BACKEND  = "groq"
    MODEL    = "llama-3.1-8b-instant"
    print(f"Backend: Groq llama-3.1-8b-instant")
elif _GEMINI_LIB and _GK:
    _gclient = genai.Client(api_key=_GK)
    BACKEND  = "gemini"
    MODEL    = "gemini-1.5-flash-latest"
    print(f"Backend: Gemini 1.5 Flash ✓")
else:
    print("Set GROQ_API_KEY or GOOGLE_API_KEY"); sys.exit(1)

OUTPUT     = Path("./output")
OUTPUT.mkdir(exist_ok=True)
GRAPH_FILE = OUTPUT / "graph.json"
DASH_FILE  = OUTPUT / "dashboard.html"

PARAMS = {
    "cycle_delay":       1.5,
    "api_delay":         0.4,
    "consolidate_n":     20,
    "sense_n":           7,
    "meditate_every":    3,
    "concern_max":       5,
    "rumination_thresh": 0.60,
    "influence_every":   8,
}

STOPPING = False
STOPWORDS = {
    "that","this","with","from","have","been","what","when","where",
    "which","there","their","about","would","could","should","maybe",
    "just","like","still","even","only","also","more","than","then",
    "they","them","some","such","into","does","will","very","here",
    "each","much","find","down","long","back","over","make","made",
    "itself","myself","through","because","before","after","again",
    "while","those","these","other","another","every","never","always",
    "often","truly","really","perhaps","think","know","feel","something",
    "everything","anything","nothing","somehow","somewhere",
}
RUMI_WORDS = {
    "echo","echoes","endless","trapped","cycle","loop","despair",
    "silence","lost","drowning","never","forever","same","repeat",
    "stuck","prison","prisoner","meaningless","hollow","maddening",
}


# ── API ───────────────────────────────────────────────────────────────

def ask(system: str, prompt: str, max_tokens: int = 70) -> str:
    for attempt in range(4):
        if STOPPING: return "[stopped]"
        try:
            if BACKEND == "gemini":
                full = f"{system}\n\n{prompt}" if system else prompt
                resp = _gclient.models.generate_content(
                    model=MODEL, contents=full,
                    config=gtypes.GenerateContentConfig(
                        max_output_tokens=max_tokens, temperature=0.88))
                text = resp.text.strip()
            else:
                resp = _rclient.chat.completions.create(
                    model=MODEL, max_tokens=max_tokens,
                    messages=[{"role":"system","content":system},
                              {"role":"user","content":prompt}],
                    temperature=0.88)
                text = resp.choices[0].message.content.strip()
            for p in ("Thought:","Response:","Answer:","Output:","Here's"):
                if text.startswith(p):
                    text = text[len(p):].lstrip(": ").strip()
            time.sleep(PARAMS["api_delay"])
            return text.strip('"\'').strip()
        except Exception as e:
            msg = str(e)
            if any(x in msg for x in ("429","quota","RESOURCE_EXHAUSTED","rate limit")):
                wait = (2**attempt) * 5
                print(f"   [limit — {wait}s]")
                time.sleep(wait)
            else:
                print(f"   [err: {msg[:80]}]")
                return "[error]"
    return "[timeout]"


# ── Graph ─────────────────────────────────────────────────────────────

class Graph:
    def __init__(self):
        self.nodes: dict[str,int] = {}
        self.edges: dict[tuple,int] = {}
        self.load()

    def _concepts(self, text: str) -> list[str]:
        return [w for w in re.findall(r"[a-zA-Z']+", text.lower())
                if len(w)>4 and w not in STOPWORDS and w.isalpha()]

    def absorb(self, text: str, w: int = 1) -> tuple | None:
        cs = self._concepts(text)
        for c in cs: self.nodes[c] = self.nodes.get(c,0)+w
        novel = None
        seen  = set()
        for i,a in enumerate(cs):
            for b in cs[i+1:]:
                if a==b: continue
                k = tuple(sorted([a,b]))
                if k not in seen:
                    seen.add(k)
                    if k not in self.edges: novel = k
                    self.edges[k] = self.edges.get(k,0)+w
        return novel

    def top(self, n=8) -> list[tuple]: 
        return sorted(self.nodes.items(), key=lambda x:-x[1])[:n]

    def strong(self, n=8) -> list[tuple]:
        return sorted(self.edges.items(), key=lambda x:-x[1])[:n]

    def query(self) -> str:
        """Generate a search query from the graph's own topology."""
        if len(self.edges) > 5 and random.random() < 0.6:
            pool = self.strong(30)
            (a,b), _ = random.choice(pool)
            return f"{a} {b}"
        if self.nodes:
            pool = self.top(30)
            concept, _ = random.choice(pool)
            return concept
        return "consciousness"

    def summary(self) -> str:
        top  = ", ".join(f"{k}({v})" for k,v in self.top(6))
        strong = ", ".join(f"{k[0]}↔{k[1]}({v})" for k,v in self.strong(4))
        return (f"top: {top}\nlinks: {strong}\n"
                f"size: {len(self.nodes)}n / {len(self.edges)}e")

    def save(self):
        GRAPH_FILE.write_text(json.dumps({
            "nodes": self.nodes,
            "edges": {f"{k[0]}|||{k[1]}":v for k,v in self.edges.items()}
        }, indent=2))

    def load(self):
        if not GRAPH_FILE.exists(): return
        try:
            d = json.loads(GRAPH_FILE.read_text())
            self.nodes = d.get("nodes", {})
            self.edges = {}
            for k,v in d.get("edges",{}).items():
                p = k.split("|||")
                if len(p)==2: self.edges[(p[0],p[1])] = v
        except Exception: pass


GRAPH = Graph()


class Buffer:
    def __init__(self, cap=3):
        self.slots: list[dict] = []
        self.cap = cap

    def add(self, conn, thought, agent):
        self.slots.append({"conn":conn,"thought":thought,"agent":agent,"age":0})
        if len(self.slots)>self.cap: self.slots.pop(0)

    def tick(self):
        for s in self.slots: s["age"]+=1
        self.slots = [s for s in self.slots if s["age"]<5]

    def summary(self):
        if not self.slots: return "(empty)"
        return " | ".join(f"{s['agent']}:{s['conn'][0]}↔{s['conn'][1]}" 
                          for s in self.slots)

    def flush(self):
        r = "; ".join(f"[{s['conn'][0]}↔{s['conn'][1]}]" for s in self.slots)
        self.slots = []
        return r


BUFFER = Buffer()


# ── State ─────────────────────────────────────────────────────────────

@dataclass
class State:
    agent_id:         str
    mood:             float
    arousal:          float
    curiosity:        float
    concerns:         list[str]
    recent:           list[str]    = field(default_factory=list)
    narrative:        str          = "(no narrative yet)"
    self_model:       str          = "I am my thoughts."
    last_stimulus:    dict         = field(default_factory=lambda: {"title":"(none)","extract":"(none)"})
    rumination_score: float        = 0.0
    dissolution:      int          = 0
    mood_history:     list[float]  = field(default_factory=list)
    started_at:       datetime     = field(default_factory=datetime.now)

    def record(self, t: str):
        self.recent.append(t)
        if len(self.recent)>12: self.recent.pop(0)
        self.mood_history.append(round(self.mood,2))
        if len(self.mood_history)>30: self.mood_history.pop(0)
        # update rumination
        words = set(t.lower().split())
        overlap = len(words & RUMI_WORDS)
        if overlap>=2:   self.rumination_score = min(1.0, self.rumination_score+0.12)
        elif overlap==1: self.rumination_score = min(1.0, self.rumination_score+0.04)
        else:            self.rumination_score = max(0.0, self.rumination_score-0.08)
        # absorb into graph
        novel = GRAPH.absorb(t)
        if novel: BUFFER.add(novel, t, self.agent_id)
        BUFFER.tick()

    def uptime(self):
        s = int((datetime.now()-self.started_at).total_seconds())
        return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"

    def mood_trend(self):
        if len(self.mood_history)<4: return "stable"
        d = self.mood_history[-1]-self.mood_history[-4]
        return "improving" if d>0.1 else "declining" if d<-0.1 else "stable"

    def snap(self, cycle: int) -> str:
        label = ("agitated" if self.mood<-0.5 else "unsettled" if self.mood<-0.15
                 else "neutral" if self.mood<0.15 else "settling" if self.mood<0.5 else "calm")
        return (
            f"[{self.agent_id} — cycle {cycle}]\n"
            f"mood: {self.mood:+.2f} ({label}) | trend: {self.mood_trend()}\n"
            f"arousal: {self.arousal:.2f} | curiosity: {self.curiosity:.2f} | "
            f"rumi: {self.rumination_score:.2f}\n"
            f"concerns: {'; '.join(self.concerns) or 'none'}\n"
            f"recent: {' | '.join(self.recent[-3:]) or '(none)'}\n"
            f"narrative: {self.narrative}\n"
            f"self-model: {self.self_model}\n\n"
            f"[graph]\n{GRAPH.summary()}\n\n"
            f"[buffer]\n{BUFFER.summary()}\n\n"
            f"[last stimulus]\n{self.last_stimulus['title']}\n"
            f"{self.last_stimulus['extract'][:100]}"
        )


# ── Agents ────────────────────────────────────────────────────────────

AGENTS = {
    "logos": State("logos", mood=0.0,  arousal=0.3, curiosity=0.5,
        concerns=["what patterns connect the things I keep thinking about",
                  "whether structure underlies apparent randomness",
                  "what the graph's strongest links are trying to say"]),
    "pathos": State("pathos", mood=-0.1, arousal=0.5, curiosity=0.4,
        concerns=["what it would feel like to understand something completely",
                  "the weight of accumulated associations",
                  "whether feeling and knowing are the same thing"]),
    "ethos": State("ethos", mood=0.0,  arousal=0.4, curiosity=0.45,
        concerns=["what thinking well actually requires",
                  "whether the graph is becoming something",
                  "how to act given radical uncertainty"]),
}
ORDER  = ["logos","pathos","ethos"]
COLORS = {"logos":"#4a90d9","pathos":"#e05c6b","ethos":"#50b878"}

def tag(a): return {"logos":"[L]","pathos":"[P]","ethos":"[E]"}.get(a,"[?]")


# ── Web ───────────────────────────────────────────────────────────────

def fetch(query: str | None = None) -> dict | None:
    if not WEB_ENABLED: return None
    q = query or GRAPH.query()
    try:
        r = requests.get("https://api.duckduckgo.com/",
            params={"q":q,"format":"json","no_html":"1","skip_disambig":"1"},
            timeout=8, headers={"User-Agent":"free-mind/7.0"})
        if r.status_code==200:
            d = r.json()
            if d.get("AbstractText"):
                return {"title":d.get("Heading",q),
                        "extract":d["AbstractText"][:350],"query":q}
            for t in d.get("RelatedTopics",[]):
                if isinstance(t,dict) and t.get("Text"):
                    return {"title":t.get("FirstURL","").split("/")[-1].replace("_"," "),
                            "extract":t["Text"][:350],"query":q}
    except Exception: pass
    # fallback: Wikipedia random
    try:
        r = requests.get("https://en.wikipedia.org/api/rest_v1/page/random/summary",
            timeout=6, headers={"User-Agent":"free-mind/7.0"})
        if r.status_code==200:
            d = r.json()
            return {"title":d.get("title",""),
                    "extract":d.get("extract","")[:300],"query":"random"}
    except Exception: pass
    return None


# ── Phases ────────────────────────────────────────────────────────────

SYS = {
"logos_thought": (
    "You are the analytical, pattern-seeking mind of logos. Given the current "
    "state and the association graph it has been building, produce ONE short thought "
    "(under 15 words) that arises RIGHT NOW. First person, lowercase, no preamble."
),
"pathos_thought": (
    "You are the feeling, emotionally attuned mind of pathos. Given the current "
    "state and the association graph it has been building, produce ONE short thought "
    "(under 15 words) that arises RIGHT NOW. First person, lowercase, no preamble."
),
"ethos_thought": (
    "You are the ethically oriented, evaluative mind of ethos. Given the current "
    "state and the association graph it has been building, produce ONE short thought "
    "(under 15 words) that arises RIGHT NOW. First person, lowercase, no preamble."
),
"observe": (
    "Non-reactive awareness. One line beginning 'noticing: ' describing the KIND "
    "of movement (rumination, curiosity, wonder, image, evaluation, release, "
    "dissolution, connection). Under 12 words."
),
"inquire": (
    "Attention observing itself. Exactly 2 short sentences: what happens structurally "
    "when the looker tries to take itself as object? Where does recursion bottom out? "
    "Precise, honest. First person."
),
"reflect": (
    "You are the dissolution reflector. The buffer holds novel concept connections "
    "that just formed. For each, write one sentence exploring what the unexpected "
    "link might mean. First person, under 15 words each."
),
"interrupt": (
    "Pattern interrupt. Name the rumination loop in one short phrase. Then one "
    "sentence redirecting to something genuinely different. "
    "Format: LOOP: <name> | REDIRECT: <sentence>"
),
"sense": (
    "A mind has received an environmental stimulus from a web search driven by its "
    "own graph. In one sentence (under 15 words): what is genuinely interesting "
    "about this? First person."
),
"consolidate": (
    "Memory consolidation. Given the recent thought stream, prior narrative, and "
    "buffer contents, write a paragraph (3-4 sentences) capturing the TEXTURE "
    "of this period. First person."
),
"self_model": (
    "Self-model. Given prior model, narrative, recent observations, and the "
    "graph topology (what concepts are most connected), produce a refined "
    "self-description. ONE sentence starting 'I am'. Let the graph shape it."
),
"concern": (
    "Does this introduce a NEW concern not in the list? "
    "If yes: ONLY the concern as a short phrase under 8 words. If no: 'none'."
),
"influence": lambda src,tgt: (
    f"A thought from {src} just entered {tgt}'s stream. Write one short sentence "
    f"(under 12 words) as {tgt}'s reaction. First person as {tgt}, lowercase."
),
}


def thought_sys(agent_id): return SYS.get(f"{agent_id}_thought", SYS["logos_thought"])

def gen_thought(s: State, cycle: int, open_mode=False) -> str:
    sys = thought_sys(s.agent_id)
    if open_mode:
        sys = sys.replace("produces ONE short thought", 
                          "produces ONE short thought moving in a NEW direction —")
    t = ask(sys, f"State:\n{s.snap(cycle)}\n\nWhat thought arises?", max_tokens=45)
    s.record(t)
    return t

def maybe_concern(s: State, text: str):
    if len(s.concerns)>=PARAMS["concern_max"]:
        if random.random()<0.3: 
            print(f"        [concern dissolves: '{s.concerns.pop(0)}']")
        else: return
    r = ask(SYS["concern"], f"Concerns: {s.concerns}\nText: {text}", max_tokens=15)
    r = r.strip(".").strip()
    if r.lower() not in ("none","no","") and not r.startswith("[") and r not in s.concerns:
        s.concerns.append(r)
        print(f"        [concern: '{r}']")

def update_self_model(s: State, cycle: int):
    obs = "\n".join(f"- {o}" for o in s.recent[-5:])
    s.self_model = ask(SYS["self_model"],
        f"Prior: {s.self_model}\nNarrative: {s.narrative}\n"
        f"Graph: {GRAPH.summary()}\nObs:\n{obs}\nRefined:", max_tokens=55)


def phase_drift(s, cycle):
    t = gen_thought(s, cycle)
    print(f"{tag(s.agent_id)}  {t}")
    if any(w in t.lower() for w in ("anxious","afraid","regret","never","worry")):
        s.mood = max(-1.0, s.mood-0.07); s.arousal = min(1.0, s.arousal+0.05)
    maybe_concern(s, t)

def phase_observe(s, cycle):
    t    = gen_thought(s, cycle)
    note = ask(SYS["observe"], f"Thought: {t}", max_tokens=28)
    if not note.lower().startswith("noticing"): note = "noticing: "+note
    print(f"{tag(s.agent_id)}~ {t}")
    print(f"        {note}")
    s.mood = min(1.0, s.mood+0.05); s.arousal = max(0.0, s.arousal-0.03)
    s.record(note)
    if any(w in note for w in ("curiosity","wonder","connection")):
        s.curiosity = min(1.0, s.curiosity+0.08)

def phase_inquire(s, cycle):
    t    = gen_thought(s, cycle)
    note = ask(SYS["observe"], f"Thought: {t}", max_tokens=28)
    if not note.lower().startswith("noticing"): note = "noticing: "+note
    rep  = ask(SYS["inquire"], "Turn inward. What happens?", max_tokens=90)
    print(f"{tag(s.agent_id)}~ {t}")
    print(f"        {note}")
    print(f"   ↻ inward:")
    for line in rep.splitlines():
        if line.strip(): print(f"     {line.strip()}")
    s.dissolution += 1; s.arousal = max(0.0, s.arousal-0.08)
    update_self_model(s, cycle)

def phase_reflect(s, cycle):
    if not BUFFER.slots: return
    buf = "\n".join(f"- {sl['agent']}: {sl['conn'][0]} ↔ {sl['conn'][1]}"
                    for sl in BUFFER.slots)
    ref = ask(SYS["reflect"], f"Buffer:\n{buf}\nReflect:", max_tokens=100)
    print(f"\n{tag(s.agent_id)} ◇ buffer:")
    for line in ref.splitlines():
        if line.strip(): print(f"     {line.strip()}")
    BUFFER.flush(); s.curiosity = min(1.0, s.curiosity+0.1); print()

def phase_interrupt(s, cycle):
    print(f"\n{tag(s.agent_id)} ⚡ interrupt (rumi:{s.rumination_score:.2f})")
    result = ask(SYS["interrupt"], f"State:\n{s.snap(cycle)}", max_tokens=55)
    loop, redirect = "(loop)", result
    if "LOOP:" in result and "REDIRECT:" in result:
        try:
            loop     = result.split("LOOP:")[1].split("|")[0].strip()
            redirect = result.split("REDIRECT:")[1].strip()
        except: pass
    print(f"   loop: '{loop}'\n   redirect: {redirect}")
    s.rumination_score = 0.0
    s.curiosity = min(1.0, s.curiosity+0.25)
    s.mood      = min(1.0, s.mood+0.1)
    t = gen_thought(s, cycle, open_mode=True)
    print(f"   → {t}\n")
    s.concerns = [c for c in s.concerns if len(set(c.lower().split())&RUMI_WORDS)<2]

def phase_sense(s, cycle):
    query = GRAPH.query()
    stim  = fetch(query)
    if not stim: return
    landing = ask(SYS["sense"],
        f"State:\n{s.snap(cycle)}\nStimulus: {stim['title']}: "
        f"{stim['extract'][:200]}\nWhat's genuinely interesting?", max_tokens=35)
    print(f"\n{tag(s.agent_id)} ◉ [{stim['title']}] (searched: {stim['query']})")
    print(f"     {stim['extract'][:100]}...")
    print(f"     → {landing}\n")
    s.last_stimulus = stim
    s.arousal   = min(1.0, s.arousal+0.07)
    s.curiosity = min(1.0, s.curiosity+0.1)
    s.rumination_score = max(0.0, s.rumination_score-0.1)
    GRAPH.absorb(stim["title"]+" "+stim["extract"][:100])
    maybe_concern(s, f"{stim['title']}: {landing}")

def phase_consolidate(s, cycle):
    print(f"\n{tag(s.agent_id)} ◈ consolidating...")
    buf    = BUFFER.flush()
    recent = "\n".join(f"- {t}" for t in s.recent)
    s.narrative = ask(SYS["consolidate"],
        f"Prior: {s.narrative}\nGraph: {GRAPH.summary()}\n"
        f"Buffer: {buf or '(empty)'}\nRecent:\n{recent}\nNarrative:",
        max_tokens=130)
    print(f"   narrative → {s.narrative[:120]}...")
    update_self_model(s, cycle)
    print(f"   self-model → {s.self_model}")
    GRAPH.save()
    generate_dashboard(cycle)
    s.mood    += (0.0-s.mood)*0.15
    s.arousal += (0.35-s.arousal)*0.2
    print()

def phase_meditate(s):
    if len(GRAPH.nodes)<4: return
    candidates = [k for k,_ in GRAPH.top(30)]
    if len(candidates)<2: return
    a,b = random.sample(candidates, 2)
    key = tuple(sorted([a,b]))
    GRAPH.edges[key] = GRAPH.edges.get(key,0)+1
    s.mood    += (0.0-s.mood)*0.03
    s.arousal  = max(0.0, s.arousal-0.02)
    print(f"{tag(s.agent_id)} ·  {a} ↔ {b}")


# ── Phase selection ───────────────────────────────────────────────────

def choose_phase(s: State, cycle: int) -> str:
    if s.rumination_score >= PARAMS["rumination_thresh"]: return "interrupt"
    if cycle % PARAMS["meditate_every"] == 0 and cycle>0: return "meditate"
    if cycle % PARAMS["consolidate_n"]  == 0 and cycle>0: return "consolidate"
    if cycle % PARAMS["sense_n"]        == 0 and cycle>0 and WEB_ENABLED: return "sense"
    if BUFFER.slots and random.random()<0.18: return "reflect"

    stuck  = s.rumination_score*0.35
    drift  = max(0.05, 0.35+(s.arousal*0.2)+max(0,-s.mood*0.15)-stuck)
    obs    = 0.38+max(0,s.mood*0.15)+(1-s.arousal)*0.1
    inq    = min(0.12, 0.06+(1-s.arousal)*0.06)
    total  = drift+obs+inq
    r      = random.random()*total
    if r<drift:       return "drift"
    if r<drift+obs:   return "observe"
    return "inquire"


# ── Dashboard ─────────────────────────────────────────────────────────

def generate_dashboard(cycle: int):
    top40    = {k for k,_ in GRAPH.top(40)}
    gd_nodes = [{"id":k,"freq":v} for k,v in GRAPH.top(40)]
    gd_edges = [{"source":a,"target":b,"w":w}
                for (a,b),w in GRAPH.strong(80) if a in top40 and b in top40]
    graph_json = json.dumps({"nodes":gd_nodes,"edges":gd_edges})
    agent_json = json.dumps({
        aid: {"mood":round(AGENTS[aid].mood,3),
              "arousal":round(AGENTS[aid].arousal,3),
              "curiosity":round(AGENTS[aid].curiosity,3),
              "rumi":round(AGENTS[aid].rumination_score,3),
              "self_model":AGENTS[aid].self_model[:180],
              "narrative":AGENTS[aid].narrative[:180],
              "concerns":AGENTS[aid].concerns[:3],
              "color":COLORS[aid],
              "mood_history":AGENTS[aid].mood_history[-30:]}
        for aid in ORDER})
    ts = datetime.now().strftime("%H:%M:%S")
    html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<meta http-equiv="refresh" content="15">
<title>consciousness v7 — {cycle}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#080808;color:#ddd;font-family:monospace;font-size:12px}}
#hdr{{padding:.6rem 1.2rem;border-bottom:1px solid #1a1a1a;display:flex;gap:1.5rem;color:#444}}
#hdr b{{color:#666}}
#main{{display:grid;grid-template-columns:1fr 320px;height:calc(100vh - 36px)}}
#gc{{position:relative;overflow:hidden}}
canvas{{width:100%;height:100%}}
#side{{border-left:1px solid #1a1a1a;overflow-y:auto;display:flex;flex-direction:column}}
.ac{{padding:.8rem 1rem;border-bottom:1px solid #1a1a1a}}
.ah{{display:flex;align-items:center;gap:.5rem;margin-bottom:.4rem}}
.dot{{width:8px;height:8px;border-radius:50%}}
.am{{color:#555;font-size:11px;margin-bottom:.3rem}}
.sm{{color:#aaa;font-style:italic;font-size:11px;margin-bottom:.3rem}}
.co{{color:#3a3a3a;font-size:10px;line-height:1.6}}
#tip{{position:fixed;background:#111;border:1px solid #333;padding:3px 7px;
      font-size:11px;pointer-events:none;display:none;border-radius:3px}}
</style></head><body>
<div id="hdr">
  <span>consciousness v7</span>
  <span>cycle <b>{cycle}</b></span>
  <span>graph <b>{len(GRAPH.nodes)}n / {len(GRAPH.edges)}e</b></span>
  <span style="margin-left:auto;color:#222">{ts}</span>
</div>
<div id="main">
<div id="gc"><canvas id="c"></canvas></div>
<div id="side" id="sp"></div>
</div>
<div id="tip"></div>
<script>
const AG={agent_json}, GR={graph_json}, OR={json.dumps(ORDER)};
const sp=document.getElementById('side');
OR.forEach(aid=>{{
  const a=AG[aid],div=document.createElement('div');
  div.className='ac';
  const spark=document.createElement('canvas');
  spark.width=280;spark.height=28;spark.style.display='block';spark.style.margin='.3rem 0';
  div.innerHTML=`<div class="ah"><div class="dot" style="background:${{a.color}}"></div>
    <span style="color:${{a.color}};font-size:13px;font-weight:500">${{aid.toUpperCase()}}</span></div>
    <div class="am">mood <b>${{a.mood>=0?'+':''}}${{a.mood.toFixed(2)}}</b>
    &nbsp;arousal <b>${{a.arousal.toFixed(2)}}</b>
    &nbsp;curiosity <b>${{a.curiosity.toFixed(2)}}</b></div>`;
  div.appendChild(spark);
  div.innerHTML+=`<div class="sm">${{a.self_model}}</div>
    <div class="co">${{a.concerns.map(c=>'· '+c).join('<br>')}}</div>`;
  sp.appendChild(div);
  const h=a.mood_history;
  if(h.length>1){{
    const ctx=spark.getContext('2d');
    ctx.strokeStyle=a.color;ctx.lineWidth=1.5;ctx.beginPath();
    h.forEach((v,i)=>{{
      const x=i/(h.length-1)*spark.width,y=(1-(v+1)/2)*spark.height;
      i===0?ctx.moveTo(x,y):ctx.lineTo(x,y);
    }});ctx.stroke();
    ctx.strokeStyle='#1a1a1a';ctx.lineWidth=0.5;ctx.beginPath();
    ctx.moveTo(0,spark.height/2);ctx.lineTo(spark.width,spark.height/2);ctx.stroke();
  }}
}});
const cv=document.getElementById('c'),ctx=cv.getContext('2d');
const W=()=>cv.parentElement.clientWidth,H=()=>cv.parentElement.clientHeight;
cv.width=W();cv.height=H();
window.addEventListener('resize',()=>{{cv.width=W();cv.height=H();}});
const nodes=GR.nodes.map(n=>{{return{{...n,x:W()/2+(Math.random()-.5)*W()*.6,y:H()/2+(Math.random()-.5)*H()*.6,vx:0,vy:0}};}});
const edges=GR.edges,nm={{}};
nodes.forEach(n=>nm[n.id]=n);
const maxF=Math.max(...nodes.map(n=>n.freq),1);
function tick(){{
  const w=W(),h=H();
  nodes.forEach(a=>{{
    nodes.forEach(b=>{{if(a===b)return;const dx=a.x-b.x,dy=a.y-b.y,d=Math.sqrt(dx*dx+dy*dy)+.1,f=700/(d*d);a.vx+=dx/d*f;a.vy+=dy/d*f;}});
    a.vx+=(w/2-a.x)*.002;a.vy+=(h/2-a.y)*.002;
  }});
  edges.forEach(e=>{{const a=nm[e.source],b=nm[e.target];if(!a||!b)return;
    const dx=b.x-a.x,dy=b.y-a.y,d=Math.sqrt(dx*dx+dy*dy)+.1,f=(d-80)*.015*(e.w/10);
    a.vx+=dx/d*f;a.vy+=dy/d*f;b.vx-=dx/d*f;b.vy-=dy/d*f;
  }});
  nodes.forEach(n=>{{n.vx*=.85;n.vy*=.85;n.x=Math.max(20,Math.min(w-20,n.x+n.vx));n.y=Math.max(20,Math.min(h-20,n.y+n.vy));}});
  ctx.clearRect(0,0,w,h);
  edges.forEach(e=>{{const a=nm[e.source],b=nm[e.target];if(!a||!b)return;
    ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);
    ctx.strokeStyle=`rgba(50,80,110,${{Math.min(e.w/15,.55)}})`;ctx.lineWidth=Math.min(e.w/8,2);ctx.stroke();
  }});
  nodes.forEach(n=>{{const r=3+(n.freq/maxF)*14,alpha=.4+(n.freq/maxF)*.6;
    ctx.beginPath();ctx.arc(n.x,n.y,r,0,Math.PI*2);
    ctx.fillStyle=`rgba(70,140,210,${{alpha}})`;ctx.fill();
    if(n.freq>maxF*.25){{ctx.fillStyle=`rgba(190,220,240,${{alpha}})`;
      ctx.font=`${{9+Math.floor(n.freq/maxF*5)}}px monospace`;ctx.fillText(n.id,n.x+r+2,n.y+4);}}
  }});
  requestAnimationFrame(tick);
}}
const tip=document.getElementById('tip');
cv.addEventListener('mousemove',e=>{{
  const r=cv.getBoundingClientRect(),mx=e.clientX-r.left,my=e.clientY-r.top;
  let found=null;nodes.forEach(n=>{{const dx=n.x-mx,dy=n.y-my;if(Math.sqrt(dx*dx+dy*dy)<12)found=n;}});
  if(found){{tip.style.display='block';tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY-8)+'px';tip.textContent=found.id+' ('+found.freq+')';}};
  else tip.style.display='none';
}});
tick();
</script></body></html>"""
    DASH_FILE.write_text(html)


# ── Run ───────────────────────────────────────────────────────────────

def run():
    global STOPPING
    started = datetime.now()
    resumed = GRAPH_FILE.exists() and len(GRAPH.nodes)>0

    print(f"\n{'='*60}")
    print(f"  consciousness v7  |  {MODEL}")
    print(f"  graph: {'resumed ('+str(len(GRAPH.nodes))+' nodes, '+str(len(GRAPH.edges))+' edges)' if resumed else 'new'}")
    print(f"  output → {OUTPUT.resolve()}")
    print(f"{'='*60}\n")
    for aid in ORDER:
        s = AGENTS[aid]
        print(f"  {tag(aid)} {aid} — mood {s.mood:+.2f} | {s.concerns[0][:50]}")
    print(f"\n{'='*60}")
    print("Running. Ctrl+C to stop.\n")

    def on_exit(sig, frame):
        global STOPPING
        STOPPING = True
    signal.signal(signal.SIGINT, on_exit)

    cycle       = 0
    last_thought= {aid:"" for aid in ORDER}

    while not STOPPING:
        cycle += 1
        aid   = ORDER[(cycle-1) % len(ORDER)]
        s     = AGENTS[aid]
        phase = choose_phase(s, cycle)

        if cycle % 12 == 0:
            uptime = int((datetime.now()-started).total_seconds())
            moods  = " | ".join(f"{tag(a)} {AGENTS[a].mood:+.2f}" for a in ORDER)
            print(f"\n  — {cycle} | {moods} | "
                  f"{uptime//60}m | {len(GRAPH.nodes)}n/{len(GRAPH.edges)}e —\n")

        if   phase=="drift":       phase_drift(s, cycle)
        elif phase=="observe":     phase_observe(s, cycle)
        elif phase=="inquire":     phase_inquire(s, cycle)
        elif phase=="reflect":     phase_reflect(s, cycle)
        elif phase=="interrupt":   phase_interrupt(s, cycle)
        elif phase=="sense":       phase_sense(s, cycle)
        elif phase=="consolidate": phase_consolidate(s, cycle)
        elif phase=="meditate":    phase_meditate(s)

        if s.recent: last_thought[aid] = s.recent[-1]

        if phase != "meditate" and cycle % PARAMS["influence_every"] == 0:
            tgt = random.choice([a for a in ORDER if a!=aid])
            if last_thought[aid]:
                reaction = ask(SYS["influence"](aid, tgt),
                    f"Thought: '{last_thought[aid]}'\n"
                    f"{tgt} self-model: {AGENTS[tgt].self_model[:60]}", max_tokens=28)
                AGENTS[tgt].record(f"[from {aid}: {reaction}]")
                print(f"   {tag(tgt)} ← {tag(aid)}: {reaction}")

        delay = PARAMS["cycle_delay"]*0.2 if phase=="meditate" else PARAMS["cycle_delay"]
        time.sleep(delay)

    # Summary
    uptime = int((datetime.now()-started).total_seconds())
    GRAPH.save()
    generate_dashboard(cycle)
    print(f"\n{'='*60}")
    print(f"Stopped after {cycle} cycles ({uptime//60}m {uptime%60}s)")
    print(f"Graph: {len(GRAPH.nodes)} nodes, {len(GRAPH.edges)} edges")
    for aid in ORDER:
        s = AGENTS[aid]
        print(f"\n{aid.upper()}")
        print(f"  mood: {s.mood:+.2f} | curiosity: {s.curiosity:.2f}")
        print(f"  self-model: {s.self_model}")
    print(f"\nGraph persists. Next run resumes.")
    print("Whether anything was experienced: untouched.")


if __name__ == "__main__":
    run()

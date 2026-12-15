"""Pack real Precision Learning content into one standalone, scripted HTML demo."""
import base64, json, os, re, sys

D = os.path.join(os.path.dirname(__file__), "data")
TEMPLATE = os.path.join(os.path.dirname(__file__), "template.html")
OUT = sys.argv[1]

def load(name):
    return json.load(open(os.path.join(D, name + ".json")))

images = {}
def img(url):
    if not url:
        return url
    m = re.search(r"/api/media/(img-[\w-]+)", url)
    if not m:
        return url
    key = m.group(1)
    if key not in images:
        with open(os.path.join(D, key + ".jpg"), "rb") as f:
            images[key] = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
    return "img:" + key

DROP = {"ontologyNodeId", "generationLogId", "misconceptionSignals", "prompt", "simulationId"}

def clean_block(b, sim_html=None, pfx=""):
    out = {k: v for k, v in b.items() if k not in DROP}
    if b["kind"] == "media":
        out["url"] = img(b.get("url"))
    if b["kind"] == "interactive" and sim_html is not None:
        out["html"] = sim_html
    out["id"] = pfx + re.sub(r"^lesson:", "", b["id"])
    return out

def lesson(name, title=None, sim_html=None, pfx=""):
    l = load(name)["lesson"]
    outline = (l.get("plan") or {}).get("outline") or []
    sections = [o.get("section") for o in outline] if outline and len(outline) == len(l["blocks"]) and any(o.get("section") for o in outline) else None
    return {
        "title": title or l["title"],
        "layout": "cycle" if l.get("templateId") == "tpl:5e" else "plain",
        "sections": sections,
        "blocks": [clean_block(b, sim_html, pfx) for b in l["blocks"]],
    }

def path(pid):
    return load("path-" + pid)

def courses(p, content_for):
    out = []
    for c in p["courses"]:
        mods = []
        for m in c["modules"]:
            mods.append({
                "id": m["moduleId"], "title": m["title"], "unit": m.get("unit"), "assessment": m.get("assessment"),
                "est": m["estMinutes"], "lesson": content_for.get(m["lessonId"]),
            })
        out.append({"number": c["number"], "title": c["title"], "est": c["estMinutes"], "modules": mods})
    return out

sim_cell = open(os.path.join(D, "sim-cell2.html")).read()
sim_mkt = open(os.path.join(D, "sim-mkt.html")).read()
PRACTICE = {}
for line in open(os.path.join(D, "practice.jsonl")):
    x = json.loads(line); PRACTICE[x["conceptId"]] = x

def rem(name, pfx, drop_kinds=(), title=None):
    """A real remediation lesson, with block ids made unique for the experience it is shown in."""
    l = lesson(name, title=title, pfx=pfx + ":")
    # These lessons were written for other test learners; address the demo learner instead.
    l["blocks"] = json.loads(re.sub(r"\b(Alex|Sam|Emma|Mateo)\b", "Jordan", json.dumps(l["blocks"], ensure_ascii=False)))
    l["blocks"] = [b for b in l["blocks"] if b["kind"] not in drop_kinds and not (b["kind"] == "media" and not b.get("url"))]
    return l

def legend(caption, notes):
    """Numbered parts from a generated diagram's caption ("1 Nucleus · 2 …"), each with a one-line note."""
    head = re.split(r"\s+[—-]\s+", caption)[0]
    parts = [re.sub(r"^\d+\s+", "", p.strip()) for p in head.split("·")]
    return [{"n": i + 1, "label": p, "note": notes[i] if i < len(notes) else ""} for i, p in enumerate(parts)]

def media_of(l):
    return next(b for b in l["blocks"] if b["kind"] == "media")

def no_caption(l):
    """In the visual experience the numbered legend replaces the caption."""
    for b in l["blocks"]:
        if b["kind"] == "media":
            b["caption"] = ""
    return l

# ---------- Precision Learning: one real lesson per experience ----------
cv = rem("r-415e0f56", "vis", drop_kinds=("text", "worked_example")); cv_cap = media_of(cv)["caption"]
cell_hands = lesson("cell-pl3", pfx="try:")
CELL_PL = {
    "misconception": "Every cell has the same parts.",
    "confidence": dict(rem("cell-pl", "conf", drop_kinds=("worked_example",)), mode="rounds",
                       reasons=["it’s a short challenge in three rounds", "a diagram carries the main idea", "kept short"]),
    "visual": dict(no_caption(cv), mode="visual", reasons=["a diagram carries the main idea", "almost no reading"],
                   legend=legend(cv_cap, [
                       "The manager’s office. It keeps the DNA instructions and decides what gets made.",
                       "The workspace. Everything floats here and most reactions happen here.",
                       "The protein station. Ribosomes read the instructions and build proteins.",
                       "The delivery route. The ER folds new proteins and moves them along.",
                       "Packing and shipping. The Golgi finishes proteins and sends them where they’re needed.",
                       "Recycling. Lysosomes break down waste and worn-out parts.",
                       "Different cell types: a nerve, a gut, a muscle and an immune cell. Same kinds of stations, different amounts, because each has a different job."]),
                   compare={"title": "Same parts? Count the crew", "a": "Pancreas cell (makes insulin)", "b": "Red blood cell (carries oxygen)", "unit": "",
                            "rows": [["Ribosomes", 10, 0], ["ER units", 5, 0], ["Golgi stacks", 4, 0], ["Lysosomes", 3, 0], ["Nucleus", 1, 0]],
                            "note": "Two cells, two jobs, two very different crews. The red blood cell drops its factory to make room for oxygen."}),
    "hands_on": {"mode": "hands_on", "title": "Cell Job Lab: Staff Two Cells", "reasons": ["you learn it by building it", "the simulation checks your work", "kept short"],
                 "blocks": [
                     {"id": "try:task", "kind": "text", "role": "intro", "markdown": "Two cells, two jobs. A **pancreas cell** must make and ship insulin. A **red blood cell** must carry as much oxygen as it can.\n\nAdd or remove organelles in each one until both meet their goal. Watch the drawing and the meters: the cell tells you what is slowing it down."},
                     {"id": "try:sim", "kind": "interactive", "html": sim_cell,
                      "description": "Add or remove organelles to staff each cell for its job.",
                      "challenge": {"goal": "Get both cells to their goal, then check.",
                                    "key": [{"report": "insulin", "op": "at_least", "value": 80, "feedback": "The pancreas cell isn’t shipping enough insulin yet. Find the slowest step and add more of it."},
                                            {"report": "rbcNucleus", "op": "equals", "value": "removed", "feedback": "The red blood cell still has its nucleus. It takes space and makes the cell too stiff."},
                                            {"report": "oxygen", "op": "at_least", "value": 90, "feedback": "The red blood cell needs more room for hemoglobin. Which parts does it not need for carrying oxygen?"}],
                                    "success": "Both cells are staffed for their jobs. Same building blocks, very different crews."}},
                     dict(next(b for b in cell_hands["blocks"] if b["kind"] == "misconception")),
                     dict(next(b for b in cell_hands["blocks"] if b["kind"] == "check" and "Golgi to pack" in b["question"]), question="Last one. True or false: a red blood cell uses its Golgi to pack oxygen."),
                 ]},
    "reading": dict(rem("r-22381b6e", "read", drop_kinds=("media",)), mode="reading", reasons=["it’s explained in words", "with questions to think about"], minutes=6,
                    glossary=[["Organelle", "A part inside a cell with its own job."], ["Nucleus", "Holds the DNA instructions and directs the cell."],
                              ["Ribosome", "Builds proteins from the instructions."], ["Endoplasmic reticulum (ER)", "Folds and moves new proteins and makes fats."],
                              ["Golgi apparatus", "Finishes, packs and ships proteins."], ["Lysosome", "Breaks down waste and old parts."],
                              ["Cell specialization", "How a cell’s parts and their amounts fit the job it does."]],
                    reflect=[["Why would a bread bakery want more ovens than a cupcake bakery?", "Because its main product needs more of that station. Cells do the same: a cell that ships lots of protein keeps more ER and Golgi."],
                             ["If every cell had identical organelles, what would be strange about a red blood cell?", "It would carry a nucleus, ER and Golgi it never uses, leaving less room for the hemoglobin that carries oxygen."]]),
    "step_by_step": dict(rem("r-7e996646", "step"), mode="steps",
                         reasons=["it walks through one example step by step", "one idea at a time"]),
    "inline": dict(rem("r-030172fa", "jit"), mode="inline", reasons=["it targets the mistake in your answers", "a diagram compares two cells"]),
}

mv = rem("r-e933ee64", "vis", drop_kinds=("text", "worked_example")); mv_cap = media_of(mv)["caption"]
MKT_PL = {
    "misconception": "Marketing equals advertising.",
    "confidence": dict(rem("mkt-pl", "conf"), mode="rounds",
                       reasons=["it’s a short challenge in three rounds", "a diagram carries the main idea", "kept short"]),
    "visual": dict(no_caption(mv), mode="visual", reasons=["a diagram carries the main idea", "almost no reading"],
                   legend=legend(mv_cap, [
                       "Everything points at the customer. Value is judged by them, not by the seller.",
                       "Create: find out what students want and design a smoothie they’ll love.",
                       "What it costs the cart to make one smoothie.",
                       "The business, organised around delivering value.",
                       "Communicate: a clear sign that says what it is and who it’s for. Advertising lives here.",
                       "What the customer gives up. Value is benefit compared with this.",
                       "Deliver: a fast, friendly hand-off right after class.",
                       "The result: customers choose it because all three parts work."]),
                   compare={"title": "Megaphone vs compass: what customers get", "a": "Ads only", "b": "Create + communicate + deliver", "unit": "",
                            "rows": [["People who hear about it", 9, 7], ["People who try it", 6, 6], ["People who come back", 1, 5], ["Would recommend it", 1, 5]],
                            "note": "Ads can bring people in once. Value is what brings them back."}),
    "hands_on": {"mode": "hands_on", "title": "BrightBean Value Lab: Spend $10k", "reasons": ["you learn it by trying it", "the simulation checks your plan", "kept short"],
                 "blocks": [
                     {"id": "try:task", "kind": "text", "role": "intro", "markdown": "BrightBean sells a $52 monthly coffee subscription. You have **$10,000** to grow it this quarter.\n\nSpend it on the megaphone (ads) or the compass (customer research and reliable delivery), then see who is still subscribed three months later."},
                     {"id": "try:sim", "kind": "interactive", "html": sim_mkt,
                      "description": "Split a $10k budget between ads, customer fit and delivery, and watch who stays.",
                      "challenge": {"goal": "Spend the full $10k and keep at least 230 subscribers after three months.",
                                    "key": [{"report": "adsShare", "op": "at_most", "value": 60, "feedback": "Most of the money went on ads. People tried it, then left. What makes them stay?"},
                                            {"report": "subscribers", "op": "at_least", "value": 230, "feedback": "Close, but not enough people stay. Balance bringing people in with giving them a reason to stay."}],
                                    "success": "Plan approved: ads bring people in, and value keeps them. That’s the marketing concept."}},
                     dict(next(b for b in rem("mkt-pl2", "try")["blocks"] if b["kind"] == "misconception")),
                     dict(next(b for b in rem("mkt-pl", "try")["blocks"] if b["kind"] == "check" and "Round 3" in b["question"]), question=re.sub(r"^Round 3:\s*", "Last one. ", next(b for b in rem("mkt-pl", "try")["blocks"] if b["kind"] == "check" and "Round 3" in b["question"])["question"])),
                 ]},
    "reading": dict(rem("r-192b6bde", "read", drop_kinds=("media",)), mode="reading", reasons=["it’s explained in words", "with questions to think about"], minutes=5,
                    glossary=[["Marketing concept", "Start from what customers want, then organise the business to deliver it better than others."],
                              ["Customer value", "What the customer feels they get compared with what they give up."],
                              ["Create value", "Design a product that meets a real need."], ["Communicate value", "Explain clearly who it’s for and why. Advertising is one way."],
                              ["Deliver value", "Get it to customers reliably and well."]],
                    reflect=[["Think of something you buy again and again. Was it the ad that made you come back?", "Usually not. You come back because it works, it’s easy to get and it’s worth what you pay. That’s create and deliver, not just communicate."],
                             ["In the relay, which leg is advertising, and why can’t it win the race alone?", "Advertising is the communicate leg. If create or deliver drops the baton, customers don’t choose you, however loud the ads are."]]),
    "step_by_step": dict(rem("mkt-pl2", "step"), mode="steps", reasons=["it walks through one example step by step", "one idea at a time"]),
    "inline": dict(rem("r-5072ce14", "jit"), mode="inline", reasons=["it targets the mistake in your answers", "it walks the whole loop"]),
}

PRACTICE_SCRIPT = {
    "cell": {"concept": "concept:grade-7-cell-biology--organelles-and-functions", "lessons": ["cell-l1", "cell-l2"], "turns": [
        ["No. Most cells share some parts, but cell types differ. A plant cell has chloroplasts and a cell wall, and a muscle cell doesn't. Cells can also have different amounts of each organelle.",
         "Good start. So what do the main organelles actually do? Walk me through the nucleus, ribosomes, ER, Golgi and lysosomes."],
        ["The nucleus holds the DNA and controls the cell. Ribosomes make proteins. The ER moves proteins through the cell, the Golgi packages and ships them, and lysosomes break down waste. The cytoplasm is where the reactions happen.",
         "That’s accurate. Can you give me an example of a cell whose organelles match its job?"],
        ["A pancreas cell makes lots of insulin, so it has many ribosomes and lots of ER and Golgi. A red blood cell loses its nucleus so it has more room for hemoglobin to carry oxygen.",
         "Great examples. So how would you fix your two diagrams?"],
        ["I would redraw the plant cell with chloroplasts and a cell wall, and label the muscle cell with many mitochondria. I'd add a note that most cells share core organelles, but the amounts and some parts differ.",
         "That’s a much better diagram. Thanks for walking me through it."]],
        "keys": [["nucleus", "ribosome", "golgi", "lysosome"], ["differ", "different", "not all", "not every"], ["pancreas", "red blood", "insulin", "hemoglobin"], ["redraw", "label", "relabel", "fix"]]},
    "mkt": {"concept": "concept:principles-of-marketing-course--marketing-concept-and-value", "lessons": ["mkt-l1"], "turns": [
        ["Fair question. Before we talk price, can I ask how you book appointments today, and how many get missed each week?",
         "We use a paper book and phone calls. Maybe eight no-shows a week, and my front desk spends hours on the phone."],
        ["Thanks, that helps. Marketing isn't just the ads. It's creating a service that solves a real problem, explaining it honestly, and delivering it reliably. The ads are only the communicate part.",
         "Okay, but another tool is $10 a month cheaper. Why would I pay more?"],
        ["Value is more than the price. Because you said you lose about eight appointments a week, automatic reminders could cut those no-shows, and online booking saves your front desk hours on the phone. That's worth far more than $10 a month.",
         "That could add up. How would I know it actually works for us?"],
        ["Let's set up a free two-week trial. We'll track your no-shows and the time spent on calls, then compare the total benefit with the cost before you decide.",
         "That’s fair. Let’s set up the trial."]],
        "keys": [["how", "?", "today", "each week"], ["create", "deliver", "not just", "isn't just", "only the communicate"], ["value", "time", "saves", "no-shows", "reminders"], ["because you said", "trial", "compare", "demo"]]},
}
for k, ps in PRACTICE_SCRIPT.items():
    sc = PRACTICE[ps["concept"]]
    ps["scenario"] = {f: sc[f] for f in ("title", "persona", "setting", "learnerRole", "learnerGoal", "openingLine", "maxTurns")}
    ps["scenario"]["criteria"] = [c["text"] for c in sc["criteria"]]
    del ps["concept"]

# ---------- Grade 9 Cell Biology ----------
pc = path("prog-0850429d")
cell_lessons = {
    "cell-l1": lesson("cell-l1"),
    "cell-l2": lesson("cell-l2"),
    "cell-l3": lesson("cell-l3", title="Module quiz: Cell Structures and Their Functions"),
}
cell = {
    "key": "cell", "id": pc["program"]["id"], "title": pc["program"]["title"], "tagline": pc["program"]["tagline"],
    "audience": "k12", "unitWord": "Unit", "role": "Grade 9 student",
    "concept": "cell types and organelles",
    "diagnostic": [
        dict(pc["diagnostic"][0], answer=1, skips=None),
        dict(pc["diagnostic"][2], answer=0, skips="From Cells to Interacting Organ Systems"),
        dict(pc["diagnostic"][3], answer=0, skips=None),
        dict(pc["diagnostic"][4], answer=2, skips="How a Cell Stores Genetic Information"),
        dict(pc["diagnostic"][5], answer=0, skips="How Genes Help Skin Cells Do Their Job"),
    ],
    "gap": [{"title": r["title"], "target": r["target"], "p": 0.0} for r in pc["gap"]["rows"]],
    "gapGain": {"cell-l1": [0, 0.38], "cell-l2": [0, 0.33], "cell-l3": [0, 0.12], "precision": [0, 0.12]},
    "courses": courses(pc, {
        "lesson:grade-9-cell-biology--cell-types-and-organelles:standard:9f41a91a": "cell-l1",
        "lesson:grade-9-cell-biology--membrane-selectivity:standard:985d42fe": "cell-l2",
        "lesson:assessment-prog-0850429d-as-module-cell-structures": "cell-l3",
    }),
    "lessons": cell_lessons,
    "precision": CELL_PL, "practice": PRACTICE_SCRIPT["cell"],
}

# ---------- Marketing 101 ----------
pm = path("prog-b82c7911")
mkt_lessons = {
    "mkt-l1": lesson("mkt-l1"),
    "mkt-l2": lesson("mkt-l2", title="Module quiz: Marketing, Customer Value, and Ethics"),
}
mkt = {
    "key": "mkt", "id": pm["program"]["id"], "title": pm["program"]["title"], "tagline": pm["program"]["tagline"],
    "audience": "higher_ed", "unitWord": "Week", "role": "First-year business student",
    "concept": "marketing concept and customer value",
    "diagnostic": [
        dict(pm["diagnostic"][0], answer=1, skips=None),
        dict(pm["diagnostic"][1], answer=0, skips=None),
        dict(pm["diagnostic"][3], answer=0, skips="Choosing a research design and method"),
        dict(pm["diagnostic"][4], answer=0, skips="Sampling and measurement"),
        dict(pm["diagnostic"][5], answer=2, skips="Following the consumer decision process"),
    ],
    "gap": [{"title": r["title"], "target": r["target"], "p": 0.0} for r in pm["gap"]["rows"]],
    "gapGain": {"mkt-l1": [0, 0.41], "mkt-l2": [0, 0.29], "precision": [0, 0.12]},
    "courses": courses(pm, {
        "lesson:principles-of-marketing-course--marketing-concept-and-value:standard:67d787d5": "mkt-l1",
        "lesson:assessment-prog-b82c7911-as-module-marketing-fundamentals": "mkt-l2",
    }),
    "lessons": mkt_lessons,
    "precision": MKT_PL, "practice": PRACTICE_SCRIPT["mkt"],
}

for p in (cell, mkt):
    for d in p["diagnostic"]:
        d.pop("conceptId", None)

probe = json.dumps([cell, mkt])
data = {"programs": [cell, mkt], "images": {k: v for k, v in images.items() if f"img:{k}" in probe}}
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
html = open(TEMPLATE).read().replace("/*__DATA__*/null", blob)
open(OUT, "w").write(html)
print(f"wrote {OUT}: {len(html)/1e6:.2f} MB, {len(images)} images")

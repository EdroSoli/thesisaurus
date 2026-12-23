"""Collects open thesis proposals from public pages: university groups and companies.

Only facts are kept: title, group, date, keywords, a short excerpt and the link. Email addresses are not collected.
The page of the group is always the real source. Start it with: python collect.py
"""
import html
import io
import json
import re
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
AGENT = {"User-Agent": "Thesisaurus/1.0 (student project that links to thesis proposals)", "Accept-Language": "en,it"}
EXCERPT = 230
POLIMI = "Politecnico di Milano"

# A topic is found by words in the title, the tags and the text.
TOPICS = {
    "Robotics": r"robot|exoskelet|humanoid|quadruped|hexapod|manipulat|gripper|legged|cobot|end.effector",
    "Control and automation": r"\bcontrol(?!ling)|regelung|regler|steuerung|automatisier|automation|automazion|controllo|\bmpc\b|\bplc\b|actuator|state estimation|drives?\b",
    "Vehicles": r"fahrzeug|motorrad|bremssystem|brake|vehicle|veicol|automotive|autonomous driving|tyre|\brail|train |freight|powertrain|glosa|adas|racing|driving",
    "AI and data": r"\bki\b|\bki-|künstliche intelligenz|sprachmodell|machine learning|deep learning|neural|\bai\b|artificial intelligence|intelligenza artificiale|computer vision|reinforcement learning|\bllm|data.driven|language model|dataset|genai|on-device|speech|3d reconstruction|synthetic media|data science|social media|generative|data analy",
    "Space and aerospace": r"space|spazi|satellit|orbit|aircraft|aerospa|aeronaut|drone|\buavs?\b|flight|\bvolo\b|helicopter|elicotter|rocket|propuls|thruster|planetary",
    "Structures and vibration": r"schwingung|akusti|strukturdynamik|\bnvh\b|vibrat|vibraz|structur|struttur|\bmodal|nonlinear dynamics|wind engineering|galloping|bridge|cable|metamaterial|acoustic|finite element|topology optim",
    "Mechanical design": r"konstruktion|geometrieoptimierung|getriebe|mechanical design|\bcad\b|prototyp|3d.print|additive|mechanism|flexure|compliant|progettazione|design of",
    "Electronics and MEMS": r"dc-dc|wandler|\bimu\b|elektronisch|\bmems\b|circuit|electronic|elettronic|semiconduct|fpga|microcontroll|sensor|sensori|antenna|radar|risc-v|photonic|transistor|power electronics|embedded",
    "Biomedical": r"biomed|rehabilit|riabilit|medical|clinical|patient|gait|muscle|muscular|surg|neuro|prosthe|health|cognitive|in vitro|tissue|cancer",
    "Energy": r"wärmepumpe|energie|energy|energia|power system|battery|batteri|fusion|nuclear|hydrogen|\bheat pump|photovolt|wind turbine|wind farm|hvac|hvdc|grid|magnet",
    "Software and networks": r"software|algorithm|model checking|formal|compiler|accelerator|graph|cyber|sicurezza informatica|network|telecom|5g|6g|cloud|blockchain|protocol|web app|database|programming|virtual reality|simulator|simulatore",
    "Manufacturing": r"fertigung|lackier|schweiß|prüfstand|manufactur|produzion|production|logistic|supply chain|quality|qualità|industrial|digital twin|\bmes\b|\bmrp\b|process optim|maintenance|manutenzion",
    "Chemistry and materials": r"werkstoff|korrosion|mikrostruktur|polyamid|kunststoff|chemi|chimic|reactor|catalys|methanol|polymer|material|composite|corrosion|coating|plasma|co2",
}
SKILLS = {"Python": r"\bpython\b", "MATLAB": r"\bmatlab\b", "Simulink": r"\bsimulink\b", "C++": r"\bc\+\+", "C": r"\bC language|embedded C\b|\bC/C\+\+", "ROS": r"\bROS ?2?\b", "CAD": r"\bcad\b|solidworks|\binventor\b|\bcatia\b|creo", "FEM": r"\bfem\b|\bfea\b|finite element|abaqus|ansys|comsol|elementi finiti",
          "CFD": r"\bcfd\b|openfoam", "Machine learning": r"machine learning|deep learning|pytorch|tensorflow|neural network", "Computer vision": r"computer vision|opencv|image processing", "Electronics": r"electronic|circuit|pcb|arduino|raspberry|microcontroll",
          "Control theory": r"control theory|\bpid\b|\bmpc\b|predictive control|control design|control system", "Lab work": r"experimental|laborator|test bench|prototype|wind tunnel|sperimental", "Simulation": r"simulat|simulaz|gazebo|multibody"}
FLAT = lambda text: unicodedata.normalize("NFKC", text)


def read(url, data=None, wait=30, raw=False):
    """Read a public page. Try again when the internet is slow."""
    head = {**AGENT, **({"Content-Type": "application/json"} if data is not None else {}), **({"Accept": "application/json"} if data is not None or "/wday/" in url else {})}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=head), timeout=wait) as answer:
                page = answer.read(9_000_000)
                return page if raw else page.decode("utf-8", "replace")
        except OSError as problem:
            if attempt == 2:
                raise
            time.sleep((25 if getattr(problem, "code", 0) == 429 else 3) * (attempt + 1))         # 429 means: ask more slowly


def text(code):
    code = re.sub(r"<(script|style)\b.*?</\1>", " ", code or "", flags=re.S | re.I)
    return re.sub(r"\s+", " ", FLAT(html.unescape(re.sub(r"<[^>]+>", " ", code)))).strip()


NAME = r"(?:(?:Prof|Dr|Ing|PhD|Eng)\.?(?:ssa)?\s+)*[A-ZÀ-Ý][\w'’-]+(?:\s+(?:[A-ZÀ-Ý][\w'’-]+|d[aei]l?|van|von)){1,3}"


def supervisors(body):
    """Names after 'Supervisors:' at the start of a proposal."""
    m = re.search(r"\b(?:Supervisors?|Contacts?|Advisors?|Relator[ei])\s*:\s*(" + NAME + r"(?:\s*(?:,|and|&|/|–|-)\s*" + NAME + ")*)", body[:900])
    names = [re.sub(r"^(?:(?:Prof|Dr|Ing|PhD|Eng)\.?(?:ssa)?\s+)+", "", n.strip()) for n in re.split(r"\s*(?:,|\band\b|&|/|–)\s*", m[1])] if m else []
    return [re.sub(r"\s+(?:Location|Keywords?|Motivation|Email|Co|Thesis|Description|Duration|Project|Department|Politecnico|Abstract|Context|Background|Starting|Start).*$", "", n) for n in names if " " in n]


START = r"Project description|Motivation of the study|Motivation|Description|Abstract|Context|Background|Introduction|Overview|Objectives?|Aim of the (?:thesis|study|project)|Aim|State of the art"


def excerpt(words):
    """A few words, so that people know if they want to open the page."""
    words = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "", words).strip()
    if re.match(r"\W*(?:Supervisors?|Contacts?|Advisors?|Keywords?|Location)\b", words):         # begin where the story begins
        start = re.search(rf"\b(?:{START})\b", words[:900])
        words = words[start.start():] if start else ""
    words = re.sub(r"^General Introduction on nuclear fusion \(.*?\)\s*", "", words)
    words = re.sub(rf"^(?:(?:and )?(?:{START}|Job description)\b\s*(?:and motivation)?\s*[:.–-]*\s*)+", "", words)
    if len(words) <= EXCERPT:
        return words
    return words[:EXCERPT].rsplit(" ", 1)[0].rstrip(",;:. ") + "..."


def topics(title, tags, body):
    """Two points for a word in the title or the tags, one for the text. The best four stay."""
    found = {}
    for name, words in TOPICS.items():
        strong, weak = len(re.findall(words, title + " " + " ".join(tags), re.I)), len(re.findall(words, body, re.I))
        if strong or weak >= 2:
            found[name] = strong * 4 + min(weak, 5)
    return sorted(found, key=lambda k: (-found[k], k))[:4]


def make(key, title, url, group, body="", tags=(), day="", end="", kind="university", org=POLIMI, place="Milan", people=(), course=""):
    title = re.sub(r"\s+", " ", FLAT(title)).strip(" -–—|")
    tags = list(dict.fromkeys(t for t in (re.sub(r"^[^\w(]+", "", FLAT(html.unescape(t))).strip() for t in tags) if t))
    if not title or not re.match(r"https?://", url):
        return None
    return {"id": key, "title": title, "url": url, "kind": kind, "org": org, "group": group, "place": place, "day": day, "end": end, "people": [p.title() if p.isupper() else p for p in (people or supervisors(body)) if p][:4], "course": course,
            "tags": tags[:8], "topics": topics(title, tags, body) or ["Other"], "skills": [s for s, w in SKILLS.items() if re.search(w, title + " " + body, 0 if s in ("C", "ROS") else re.I)][:7],
            "text": excerpt(body), "paid": bool(re.search(r"\bpaid\b|rimborso spese|expense allowance|scholarship available|retribuit", title + " " + " ".join(tags) + " " + body, re.I))}


# --- One function for every source ---------------------------------------------------------------------------------------

def polimi_mechanics(fetch=read):
    """Meccanica dei Sistemi, the thesis portal of the Department of Mechanical Engineering."""
    found, page = [], 1
    while page < 10:
        posts = json.loads(fetch(f"https://www.sistesi.mecc.polimi.it/wp-json/wp/v2/posts?per_page=100&page={page}&_embed=wp:term"))
        for p in posts:
            tags = [t["name"] for group in p.get("_embedded", {}).get("wp:term", []) for t in group]
            if not any(t.lower() in ("in progress", "restricted", "assigned", "closed", "completed") for t in tags):
                found.append(make(f"mecc-{p['id']}", text(p["title"]["rendered"]), p["link"], "Mechanical Systems, Dept. of Mechanical Engineering", text(p["content"]["rendered"]), tags, p["date"][:10], org=POLIMI))
        if len(posts) < 100:
            break
        page += 1
    return found


def polimi_electronics(fetch=read):
    """DEIB: electronics, information and bioengineering. All proposals are on one page."""
    url, found = "https://www.deib.polimi.it/eng/theses", []
    for block in re.split(r"<div class='title_columnmain'>", fetch(url))[1:]:
        title, number = re.search(r"<strong>(.*?)</strong>", block, re.S), re.search(r"id=['\"](\d+)['\"]", block)
        if not title or not number:
            continue
        people = re.findall(r"<b>(.*?)</b>", block.split("Description:")[0])
        course = re.search(r"Study course:\s*([^<]+)", block)
        body = text(block.split("Description:", 1)[1]) if "Description:" in block else ""
        found.append(make(f"deib-{number[1]}", text(title[1]), url, "Electronics, Information and Bioengineering (DEIB)", re.sub(r"Hide Description.*", "", body), day="", people=[text(p) for p in people], course=text(course[1]) if course else ""))
    return found


def polimi_space(fetch=read):
    """SPLab, the Space Propulsion Laboratory."""
    url, found = "https://splab.polimi.it/?page_id=864", []
    for part in re.split(r"\((?=(?:OPEN|Under scrutiny|CLOSED|ASSIGNED|TAKEN)\))", text(fetch(url)), flags=re.I)[1:]:
        state, rest = part.split(")", 1)
        title = re.split(r"PoliMi Advisor|Advisor|Availability", rest, maxsplit=1)[0].strip()
        if state.lower() == "open" and 8 < len(title) < 200:
            body = rest.split("Location:", 1)[-1]
            found.append(make("splab-" + slug(title), title, url, "Space Propulsion Laboratory (SPLab)", re.sub(r"^\s*SPLab \(POLIMI\)\s*", "", body), ["Space"]))
    return found


def polimi_chemistry(fetch=read):
    """SUPER, the process engineering group of the chemistry department."""
    url, found = "https://super.chem.polimi.it/available-theses/", []
    page = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "", text(fetch(url).split("<main", 1)[-1]))
    for m in re.finditer(r"([^:;]{12,200}?) Area: (.{3,90}?); Type: (.{3,30}?) Advisor: (.{3,80}?) Description: (.*?) Keywords: (.*?) Place:", page):
        title = re.sub(r"^.*?\bmotivation\.\s*", "", m[1]).strip()
        while (cut := re.sub(r"^(?:it|,|(?:Flavio Manenti|Carlo Pirola|Francesco Negri|Luis Felipe Sanchez|Loretta Salano|Simone Caspani))\s*,?\s+", "", title)) != title:
            title = cut
        title = title[:1].upper() + title[1:]
        if "PhD" not in m[3]:
            found.append(make("super-" + slug(title), title, url, "SUPER group, Chemistry and Chemical Engineering", m[5], [x.strip() for x in m[6].split(",")] + ["Chemical engineering"], people=[re.sub(r"^(?:Prof|Ing|Dr)\.? ", "", p.strip()) for p in m[4].split(",")]))
    return found


def bologna_robotics(fetch=read):
    """IRMA L@B, the industrial robotics laboratory of Bologna."""
    url, found = "https://irmalab.org/education/thesis-proposals/", []
    master = fetch(url).split("MASTER THESIS", 1)[-1].split("BACHELOR THESIS", 1)[0].split("Interested students", 1)[0]
    for item in re.findall(r"<li\b.*?</li>", master, re.S):
        title, _, partner = text(item).partition("(In collaboration with:")
        title, partner = title.strip(), partner.strip(" )")
        if 12 < len(title) < 200 and partner:
            found.append(make("irma-" + slug(title), title[:1].upper() + title[1:], url, "IRMA L@B, Industrial Robotics and Mechatronics", f"In collaboration with {partner}." if partner else "", ["Robotics", partner], org="University of Bologna", place="Bologna", people=["Marco Carricato"]))
    return found


def company_topic(whole):
    """The topic itself, without the introduction of the company and without the list of requirements."""
    for sign in (r"seguent[ei] (?:argoment[oi]|tematic\w+|attività)\s*:?", r"following (?:topics?|activities)\s*:", r"tesi di laurea (?:sul tema|sulla tematica|su|nell'ambito|in ambito)[^:.]{0,60}?:", r"tesi di laurea (?:sul tema|sulla tematica)", r"(?:Attività|Obiettiv[oi]|Tematica|Argomento)[^.:]{0,40}:"):
        if start := re.search(sign, whole, re.I):
            return re.split(r"Titolo di studio|Competenze|Requisiti|Conoscenze|Education|Seniority|Primary Location", whole[start.end():], maxsplit=1)[0].strip(" :;·•-–\"“”")
    return ""


CITY = {"Milano": "Milan", "Roma": "Rome", "Torino": "Turin", "Napoli": "Naples", "Venezia": "Venice", "Firenze": "Florence", "Genova": "Genoa"}


def leonardo(fetch=read, pause=1.5):
    """Leonardo, the aerospace company. Its public job list has many thesis positions."""
    base, seen, found = "https://leonardocompany.wd3.myworkdayjobs.com/wday/cxs/leonardocompany/LeonardoCareerSite", {}, []
    for word in ("tesi", "thesis", "tesi di laurea"):
        for start in range(0, 100, 20):
            jobs = json.loads(fetch(base + "/jobs", json.dumps({"appliedFacets": {}, "limit": 20, "offset": start, "searchText": word}).encode()))["jobPostings"]
            seen.update({j["externalPath"]: j for j in jobs if re.search(r"\btesi\b|thes[ie]s", j.get("title", ""), re.I)})
            time.sleep(pause)
            if len(jobs) < 20:
                break
    for path in seen:
        d = json.loads(fetch(base + path))["jobPostingInfo"]
        if d.get("country", {}).get("descriptor") == "Italy":
            whole = text(d.get("jobDescription"))
            body = company_topic(whole)
            title = re.sub(r"^(?:ELI-)?(?:Stage ?- ?)?Tesi\s*[-/:]?\s*", "", d["title"], flags=re.I).replace("_", " ").strip()
            if len(title) < 32 and body:                    # "SW" alone says nothing
                title += ": " + re.split(r"[;·•.]", body.strip(" ·•-"))[0].strip()[:110]
            place = re.sub(r"\s+", " ", re.sub(r"^IT - ", "", d.get("location", "Italy")).split(" - ")[0]).title()
            place = CITY.get(place, place)
            found.append(make("leo-" + d["jobReqId"], title[:1].upper() + title[1:], d["externalUrl"], "Thesis in the company", body, [], d.get("startDate", ""), d.get("endDate", ""), "company", "Leonardo", place))
            found[-1]["paid"] = "rimborso spese" in whole or "expense" in whole.lower()
        time.sleep(pause)
    return found


def sections(page, tag="h2"):
    """Cut a page at its titles: (title, the code until the next title)."""
    page = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S | re.I)
    parts = re.split(rf"<{tag}\b[^>]*>(.*?)</{tag}>", page, flags=re.S | re.I)
    return [(text(a), b) for a, b in zip(parts[1::2], parts[2::2])]


def after(label, body, end=r"Supervisors?|Co-Supervisors?|Skills|Code|Topic|Description|Keywords|Number of positions|Prerequisites|Study Courses|APPLY|Detailed Proposal"):
    """The words behind a label like 'Keywords:'."""
    m = re.search(rf"\b{label}\s*:\s*(.*?)(?=\s*\b(?:{end})\b\s*:?|$)", body, re.S)
    return m[1].strip() if m else ""


def names(line):
    line = re.sub(r"\([^)]*\)|\S+@\S+", " ", line)
    return [n for n in (re.sub(r"^(?:(?:Prof|Dr|Ing|PhD)\.?\s*)+|,?\s*PhD$", "", x).strip(" .–-") for x in re.split(r",(?!\s*PhD)|;|&| and ", line)) if re.fullmatch(r"[A-ZÀ-Ý][\w'’.-]*(?: ?[A-ZÀ-Ýd][\w'’.-]*){1,3}", n)]


def polimi_milling(fetch=read):
    """PoliMill, the machining laboratory of the mechanical department."""
    url, found = "https://www.polimill.polimi.it/en/proposte-di-tesi/", []
    for title, code in sections(fetch(url)):
        body = text(code)
        if "Supervisor" in body and "Abstract" in body:
            found.append(make("polimill-" + slug(title), title, url, "PoliMill, milling and Industry 4.0", after("Abstract", body, "Detailed Proposal"), [k.strip() for k in after("Keywords", body).split(",")], people=names(after("Supervisor", body)) + names(after("Co-Supervisor", body))))
    return found


def polimi_structures(fetch=read):
    """SIAMS, structural integrity of aircraft."""
    url, found = "https://siams.polimi.it/thesis/", []
    page = sections(fetch(url))
    for title, code in page:
        body, _, who = text(code).partition(" Contact ")
        if who and len(body) > 120:
            found.append(make("siams-" + slug(title), title, url, "SIAMS, aerospace structures", body, ["Aerospace", "Structures"], people=names(re.split(r"\s[–-]\s", who)[0])))
    return found


def polimi_additive(fetch=read):
    """IC Labs of the mechanical department. These are research projects: the student asks which part can be a thesis."""
    found = []
    for p in json.loads(fetch("https://www.ic.polimi.it/wp-json/wp/v2/project?per_page=100&_embed=wp:term")):
        tags = [t["name"] for group in p.get("_embedded", {}).get("wp:term", []) for t in group]
        found.append(make(f"ic-{p['id']}", text(p["title"]["rendered"]), p["link"], "IC Labs, additive manufacturing and AI", text(p["excerpt"]["rendered"]), tags))
        found[-1]["project"] = True
    return found


def brescia_robotics(fetch=read):
    """CARI, the robotics laboratory of Brescia. Every topic says if it is free."""
    url, found = "https://cari.unibs.it/thesis", []
    for title, code in sections(fetch(url)):
        body = text(code)
        if re.search(r"\bAVAILABLE\b", body) and not re.search(r"\b(?:NOT AVAILABLE|ASSIGNED|TAKEN)\b", body):
            found.append(make("cari-" + slug(title), title, url, "CARI, collaborative robotics", re.sub(r"\s*\bAVAILABLE\b.*", "", body), ["Robotics"], org="University of Brescia", place="Brescia"))
    return found


def turin_service_robotics(fetch=read):
    """PIC4SeR in Turin. The page has a last day to apply."""
    url, page = "https://pic4ser.polito.it/?p=2257", None
    page = fetch(url)
    last = re.search(r"Application Deadline:\s*(\d\d)/(\d\d)/(\d{4})", text(page))
    end, found = f"{last[3]}-{last[2]}-{last[1]}" if last else "", []
    for title, code in sections(page):
        body = text(code)
        if "Supervisor" in body and "Description" in body:
            found.append(make("pic4ser-" + slug(title), title, url, "PIC4SeR, service robotics", after("Description", body, "APPLY") + " Skills: " + after("Skills", body), [k.strip() for k in after("Topic", body).split(",")], end=end, org="Politecnico di Torino", place="Turin", people=names(after("Supervisor", body))))
    return found


def naples_robotics(fetch=read, words=None):
    """PRISMA Lab in Naples. The proposals are PDF files, so this one needs: pip install pypdf"""
    if words is None:
        from pypdf import PdfReader
        words = lambda file: "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(file)).pages)
    base, found = "https://prisma.dieti.unina.it", []
    for path in sorted(set(re.findall(r'href="(?:https://prisma\.dieti\.unina\.it)?/?(images/[Tt]hesis/[^"]+\.pdf)"', fetch(base + "/index.php/education/theses")))):
        url = f"{base}/{path}"
        sheets = re.split(r"\[?\s*\b([A-Z][A-Za-z]{2,8})\s*-\s*(\d{1,2})\s*\]?\s*[–-]?\s*(?=[^\[]{5,260}?Thesis sheet)", words(fetch(url, raw=True)))
        for lab, number, sheet in zip(sheets[1::3], sheets[2::3], sheets[3::3]):
            title, _, rest = sheet.partition("Thesis sheet")
            body = re.sub(r"\s+", " ", re.sub(r"-\n", "-", rest.partition("THESIS OVERVIEW")[2])).strip()
            found.append(make(f"prisma-{lab}-{number}".lower(), re.sub(r"\s*\([A-Z]{2}\s?[^)]{0,12}\)\.?\s*$", "", re.sub(r"(?<=\w)-\s*\n\s*", "-", title).strip()), url, "PRISMA Lab, robotics", body, ["Robotics"], org="University of Naples Federico II", place="Naples"))
    return found


EUROPE = {"de": "Germany", "it": "Italy", "se": "Sweden", "at": "Austria", "fr": "France", "nl": "Netherlands", "be": "Belgium", "es": "Spain", "pt": "Portugal", "ch": "Switzerland", "pl": "Poland", "ro": "Romania", "hu": "Hungary", "cz": "Czechia"}


def bosch(fetch=read):
    """Bosch has an open job list (SmartRecruiters). Only thesis positions in Europe."""
    base, jobs, found = "https://api.smartrecruiters.com/v1/companies/BoschGroup/postings", {}, []
    for word in ("thesis", "masterarbeit", "abschlussarbeit", "tesi"):
        jobs.update({j["id"]: j for j in json.loads(fetch(f"{base}?q={word}&limit=100"))["content"] if re.search(r"thes[ei]s|\btesi\b|(?:master|abschluss)arbeit", j["name"], re.I) and not re.search(r"\bph\.?d\b|doktor", j["name"], re.I) and j["location"]["country"] in EUROPE})
    for j in jobs.values():
        d = json.loads(fetch(f"{base}/{j['id']}"))
        parts = d["jobAd"]["sections"]
        found.append(make(f"bosch-{j['refNumber']}", re.sub(r"\s*\((?:[mfwdx]/?|div\.?|all genders|/)+\)", "", re.sub(r"^(?:Praktikum oder )?(?:Master ?thesis|Thesis|Masterarbeit|Abschlussarbeit)\s*(?:im Bereich (?:der )?|in der |zur |[:–-]\s*)?(?=\S)", "", j["name"], flags=re.I), flags=re.I), d["postingUrl"], "Thesis in the company", text(parts["jobDescription"]["text"]) + " " + text(parts.get("qualifications", {}).get("text", "")), [], j["releasedDate"][:10], kind="company", org="Bosch", place=f"{j['location']['city']}, {EUROPE[j['location']['country']]}"))
    return found


SOURCES = {"Mechanical Systems, Polimi": polimi_mechanics, "DEIB, Polimi": polimi_electronics, "Space Propulsion Lab, Polimi": polimi_space, "SUPER, Polimi": polimi_chemistry, "IRMA L@B, Bologna": bologna_robotics, "Leonardo": leonardo,
           "PoliMill, Polimi": polimi_milling, "SIAMS, Polimi": polimi_structures, "IC Labs, Polimi": polimi_additive, "CARI, Brescia": brescia_robotics, "PIC4SeR, Turin": turin_service_robotics, "PRISMA Lab, Naples": naples_robotics, "Bosch": bosch}


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()).strip("-")[:60]


def by_hand():
    """Proposals and places that a person found. See data/more.json."""
    more = json.loads((HERE / "data" / "more.json").read_text(encoding="utf-8"))
    return [make(m.pop("key"), m.pop("title"), m.pop("url"), m.pop("group"), m.pop("text"), **m) for m in more["theses"]], more["places"]


def collect(sources=SOURCES, old=None, today=None, say=print):
    """When a source does not answer, or sends nothing, its old proposals stay."""
    today, old = today or date.today(), old or {"theses": [], "sources": {}}
    result, state = [], {}

    def one(name):
        try:
            return name, [x for x in sources[name]() if x], None
        except Exception as problem:                        # one broken page must not stop the others
            return name, [], problem
    with ThreadPoolExecutor(6) as team:
        for name, found, problem in team.map(one, sources):
            if found:
                state[name] = {"count": len(found), "day": today.isoformat()}
            else:
                say(f"{name}: no answer ({problem or 'empty page'}), so I keep the old ones")
                found = [t for t in old["theses"] if t.get("source") == name]
                state[name] = {**old["sources"].get(name, {"day": ""}), "count": len(found)}
            result += [{**t, "source": name} for t in found]
    hand, places = by_hand()
    result += [{**t, "source": "Found by hand"} for t in hand if t]
    limit = (today - timedelta(days=550)).isoformat()
    result = [t for t in {t["id"]: t for t in result}.values() if (not t["end"] or t["end"] >= today.isoformat()) and (not t["day"] or t["day"] >= limit or t["end"])]
    result.sort(key=lambda t: (t["day"] or "0", t["title"]), reverse=True)
    return {"made": today.isoformat(), "theses": result, "sources": state, "places": places}


def save(data, file=HERE / "data.js"):
    fresh = Path(f"{file}.new")
    fresh.write_text("window.DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n", encoding="utf-8", newline="\n")
    fresh.replace(file)


def load(file=HERE / "data.js"):
    return json.loads(file.read_text(encoding="utf-8").removeprefix("window.DATA = ").rstrip().removesuffix(";")) if file.exists() else None


if __name__ == "__main__":
    only = sys.argv[1:]                                     # python collect.py Leonardo: only this source, the others stay
    fresh = collect({k: v if not only or k in only else (lambda: []) for k, v in SOURCES.items()}, old=load(), say=(lambda text: None) if only else print)
    save(fresh)
    print(len(fresh["theses"]), "proposals", {k: v["count"] for k, v in fresh["sources"].items()})

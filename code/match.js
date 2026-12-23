// How well does a thesis fit? Works in the browser and in the tests.
(function (root) {
  // Words that mean the same thing. When you write one, the others also count, but a little less.
  const SAME = [["robot", "robots", "robotics", "robotic", "manipulator", "manipulation", "cobot", "humanoid", "quadruped", "exoskeleton", "legged"], ["ai", "artificial intelligence", "machine learning", "deep learning", "neural", "reinforcement learning"], ["vision", "camera", "image", "images", "computer vision"], ["car", "cars", "vehicle", "vehicles", "automotive", "driving", "veicoli"],
    ["drone", "drones", "uav", "uavs", "quadrotor", "flight"], ["space", "satellite", "planetary", "orbit", "rocket", "spacecraft"], ["control", "controller", "controllo", "mpc", "pid", "automation"], ["vibration", "vibrations", "dynamics", "modal", "dynamic"], ["simulation", "simulations", "modelling", "modeling", "model", "simulazione"], ["fem", "finite element", "fea", "structural"],
    ["electronics", "electronic", "circuit", "embedded", "sensors", "sensor", "mems", "arduino"], ["energy", "battery", "power", "energia", "nuclear", "fusion"], ["medical", "biomedical", "health", "rehabilitation", "healthcare", "patients"], ["wind", "aerodynamics", "cfd", "aerodynamic", "turbulence"], ["train", "trains", "rail", "railway"], ["manufacturing", "production", "factory", "industrial", "logistics", "produzione"], ["3d printing", "additive", "additive manufacturing"], ["software", "programming", "code"]];
  const SMALL = new Set("a an and the of to in on for with or i my me like want do can you is are at by from about good some thesis tesi work working il la di e in per con mi piace".split(" "));
  const flat = (s) => " " + String(s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9+#]+/g, " ").trim() + " ";

  function wishes(text) {
    const line = flat(text), used = [], out = [];
    const add = (word) => { if (!used.includes(word)) { used.push(word); out.push({ word, near: (SAME.find((g) => g.includes(word)) || []).filter((w) => w !== word) }); } };
    let rest = line;
    for (const phrase of SAME.flat().filter((w) => w.includes(" ")).sort((a, b) => b.length - a.length)) if (rest.includes(` ${phrase} `)) { add(phrase); rest = rest.replace(` ${phrase} `, " "); }
    for (const w of rest.trim().split(" ")) if (w && (w.length > 1 || w === "c") && !SMALL.has(w)) add(w);
    return out.slice(0, 14);
  }
  const has = (text, word) => text.includes(` ${word} `) || (word.length > 4 && text.includes(` ${word}s `)) || (word.length > 4 && word.endsWith("s") && text.includes(` ${word.slice(0, -1)} `));

  // Title 6, tags and skills 4, topic 3, text 2. A word that means the same gets 60 percent.
  function score(thesis, list) {
    const miss = [], parts = [[flat(thesis.title), 6], [flat([...thesis.tags, ...thesis.skills].join(" | ")), 4], [flat([...thesis.topics, thesis.group, thesis.course || ""].join(" | ")), 3], [flat(thesis.text), 2]], why = [];
    let sum = 0;
    for (const { word, near } of list) {
      const best = (w) => Math.max(0, ...parts.map(([text, points]) => (has(text, w) ? points : 0)));
      const direct = best(word), other = near.map((w) => [best(w), w]).sort((a, b) => b[0] - a[0])[0];
      if (direct) { sum += direct; why.push(word); } else if (other?.[0]) { sum += other[0] * 0.6; why.push(other[1]); } else miss.push(word);
    }
    return { points: list.length ? sum / list.length : 0, hits: why.length, why, miss };
  }
  // First the ones that fit more of your wishes, then the points, then the newest.
  function rank(theses, text) {
    const list = wishes(text);
    if (!list.length) return theses.map((t) => ({ t, points: 0, hits: 0, why: [], miss: [] }));
    return theses.map((t) => ({ t, ...score(t, list) })).filter((r) => r.hits).sort((a, b) => b.hits - a.hits || b.points - a.points || (b.t.day || "").localeCompare(a.t.day || ""));
  }

  function letter({ lang, thesis, me, study, good, when, person }) {
    const v = (x, empty) => (x && x.trim()) || empty;
    if (lang === "it") return `Oggetto: Tesi magistrale: ${thesis.title}\n\nBuongiorno${person ? ` ${person}` : ""},\n\nmi chiamo ${v(me, "[il tuo nome]")} e studio ${v(study, "[il tuo corso e la tua università]")}.\n\nHo letto la vostra proposta di tesi "${thesis.title}" e mi interessa molto. [Una frase: perché proprio questo tema.]\n\nHo esperienza con ${v(good, "[due o tre competenze o progetti]")}. Potrei iniziare a ${v(when, "[mese]")}.\n\nLa proposta è ancora disponibile? In caso, possiamo fissare un breve incontro?\n\nAllego il CV e l'elenco degli esami.\n\nCordiali saluti,\n${v(me, "[il tuo nome]")}`;
    return `Subject: Master's thesis: ${thesis.title}\n\nDear ${person || "all"},\n\nMy name is ${v(me, "[your name]")}, and I study ${v(study, "[your course and university]")}.\n\nI read your thesis proposal "${thesis.title}", and it interests me a lot. [One sentence: why this topic.]\n\nI have experience with ${v(good, "[two or three skills or projects]")}. I could start in ${v(when, "[month]")}.\n\nIs the topic still available? If so, could we have a short meeting?\n\nI attach my CV and my transcript.\n\nKind regards,\n${v(me, "[your name]")}`;
  }
  // How sure can you be? Days since the page was read, and days until the end.
  const days = (from, to) => Math.round((new Date(to + "T00:00Z") - new Date(from + "T00:00Z")) / 864e5);
  function trust(thesis, read, today) {
    const checked = read ? days(read, today) : null, left = thesis.end ? days(today, thesis.end) : null, old = thesis.day ? days(thesis.day, today) > 270 : false;
    return { left, state: left != null && left < 0 ? "closed" : checked == null || checked > 45 ? "unchecked" : old ? "old" : "fresh" };
  }
  const later = (day, plus) => new Date(Date.parse(day + "T00:00Z") + plus * 864e5).toISOString().slice(0, 10);
  root.Match = { trust, later, wishes, score, rank, letter, flat };
  if (typeof module !== "undefined") module.exports = root.Match;
})(typeof window === "undefined" ? {} : window);

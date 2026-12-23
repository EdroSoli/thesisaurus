(() => {
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (v != null && v !== false) k in e && k !== "list" ? (e[k] = v) : e.setAttribute(k, v); e.append(...kids.filter((k) => k != null && k !== "")); return e; };
  const read = (k, empty) => { try { return JSON.parse(localStorage.getItem(k)) ?? empty; } catch { return empty; } }, write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window */ } };
  const { theses, places, sources, made } = window.DATA, today = new Date().toISOString().slice(0, 10), PAGE = 24;
  const STATES = { idea: "I like it", sent: "I wrote to them", answer: "They answered", yes: "It is mine", no: "Not this one" };
  const nice = (d) => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(d + "T12:00"));
  let chosen = new Set(), shown = PAGE, showGone = false;
  const REPORT = (t) => `mailto:abode_na200151@outlook.com?subject=${encodeURIComponent("Thesisaurus: " + t.title)}&body=${encodeURIComponent(`This proposal is taken, old or wrong:\n${t.title}\n${t.url}\n\nWhat is wrong: `)}`;
  const gone = () => read("thesis-gone", []), hide = (id, yes) => write("thesis-gone", yes ? [...new Set([...gone(), id])] : gone().filter((x) => x !== id));
  const mine = () => read("thesis-list", {});
  const save = (id, change) => { const all = mine(); if (change) all[id] = { ...all[id], ...change }; else delete all[id]; write("thesis-list", all); badge(); };
  const badge = () => { const all = Object.values(mine()), n = all.length, due = all.some((e) => e.again && e.again <= today); $("#count").textContent = n; $("#count").hidden = !n; $("#count").classList.toggle("now", due); $("#count").title = due ? "Time to write again. Be short and kind." : ""; };

  function card({ t, why = [], miss = [] }, i) {
    const inList = !!mine()[t.id], day = sources[t.source]?.day, { left, state } = Match.trust(t, day, today), old = state === "old", away = gone().includes(t.id);
    const star = el("button", { type: "button", className: "star", ariaPressed: inList, title: inList ? "Remove from my list" : "Add to my list", ariaLabel: (inList ? "Remove from my list: " : "Add to my list: ") + t.title }, inList ? "★" : "☆");
    star.onclick = () => { save(t.id, mine()[t.id] ? null : { state: "idea", title: t.title, url: t.url, org: t.org, added: today }); draw(); };
    const write_ = el("button", { type: "button", className: "plain" }, "Write to them"); write_.onclick = () => openLetter(t);
    const off = el("button", { type: "button", className: "link" }, away ? "Show it again" : "Hide it, it is taken"); off.onclick = () => { hide(t.id, !away); draw(); };
    return el("li", { className: t.kind + (away ? " away" : ""), style: `--i:${i % PAGE}` },
      el("p", { className: "who" }, el("b", {}, t.org), ` ${t.group}`), star,
      el("h2", { dir: "auto", "data-raw": "1" }, el("a", { href: t.url, target: "_blank", rel: "noopener" }, t.title)),
      t.text ? el("p", { dir: "auto", "data-raw": "1" }, t.text) : null,
      why.length ? el("p", { className: "why" }, "Fits: ", ...why.map((w) => el("mark", {}, w))) : null,
      why.length && miss.length ? el("p", { className: "small" }, "Not found here: " + miss.join(", ")) : null,
      t.skills.length ? el("p", { className: "small" }, "Useful: " + t.skills.join(", ")) : null,
      t.project ? el("p", { className: "small" }, "This is a research project of the lab. Ask which part can be your thesis.") : null,
      t.people.length ? el("p", { className: "small" }, "Ask: " + t.people.join(", ")) : null,
      el("p", { className: "small" }, [t.place, t.day && `since ${nice(t.day)}`, t.paid && "with money"].filter(Boolean).join(", "), old ? ". This one is old, so ask if it is still open" : "", left != null ? el("b", { className: left < 31 ? "soon" : "" }, `. Open until ${nice(t.end)}`) : ""),
      el("p", { className: "buttons" }, el("a", { className: "button", href: t.url, target: "_blank", rel: "noopener" }, "Open their page"), write_),
      el("p", { className: "small foot" }, state === "unchecked" ? "Not checked for a long time" : `Checked on ${nice(day)}`, off, el("a", { href: REPORT(t) }, "Tell me it is wrong")));
  }

  function results() {
    const away = new Set(gone());
    let list = Match.rank(theses.filter((t) => (!t.end || t.end >= today) && (showGone || !away.has(t.id)) && (!$("#kind").value || t.kind === $("#kind").value) && (!$("#place").value || t.place === $("#place").value) && (!$("#paid").checked || t.paid) && (!chosen.size || [...chosen].every((c) => t.topics.includes(c)))), window.ARABIC_SEARCH ? ARABIC_SEARCH($("#words").value) : $("#words").value);
    if ($("#order").value === "new") list.sort((a, b) => (b.t.day || "").localeCompare(a.t.day || ""));
    if ($("#order").value === "end") list = list.filter((r) => r.t.end).sort((a, b) => a.t.end.localeCompare(b.t.end));
    return list;
  }
  function draw() {
    const list = results(), n = list.length;
    $("#found").replaceChildren(el("b", {}, n), n === 1 ? " thesis found" : " theses found", n ? "" : ". Try fewer words, or take away a topic.");
    const hidden = gone().length; $("#gone").hidden = !hidden; $("#gone").textContent = showGone ? "Hide the ones that are taken" : `Show the ${hidden} that you hid`;
    $("#list").replaceChildren(...list.slice(0, shown).map(card));
    $("#more").hidden = n <= shown;
    for (const b of $$("#topics button")) b.ariaPressed = chosen.has(b.dataset.topic);
  }
  const again = () => { shown = PAGE; write("thesis-words", $("#words").value); draw(); };

  // The email. The person sends it, never this page.
  let now = null;
  const fields = ["me", "study", "good", "when", "lang"];
  function fill() { const v = Object.fromEntries(fields.map((f) => [f, $("#" + f).value])); write("thesis-me", v); $("#mail").value = Match.letter({ ...v, thesis: now, person: now.people[0] || "" }); }
  function openLetter(t) { now = t; const v = read("thesis-me", {}); for (const f of fields) if (v[f]) $("#" + f).value = v[f]; $("#letter-for").textContent = t.title; $("#source").href = t.url; $("#copy").textContent = "Copy the email"; fill(); $("#letter").showModal(); }
  for (const f of fields) $("#" + f).oninput = fill;
  $("#copy").onclick = async () => { try { await navigator.clipboard.writeText($("#mail").value); $("#copy").textContent = "Copied"; } catch { $("#mail").select(); $("#copy").textContent = "Press Ctrl and C"; } };
  $("#letter").onclick = (e) => { if (e.target === $("#letter")) $("#letter").close(); };

  function drawMine() {
    const all = Object.entries(mine()), board = $("#board");
    if (!all.length) return board.replaceChildren(el("p", { className: "empty" }, "Nothing here yet. Press the star on a thesis."));
    board.replaceChildren(...Object.entries(STATES).map(([state, label]) => {
      const rows = all.filter(([, e]) => e.state === state);
      return rows.length ? el("section", { className: "state" }, el("h2", {}, `${label} (${rows.length})`), ...rows.map(([id, e]) => {
        const pick = el("select", { ariaLabel: "Where are you with this one?" }, ...Object.entries(STATES).map(([v, l]) => el("option", { value: v, selected: v === e.state }, l))); pick.onchange = () => { save(id, { state: pick.value, ...(pick.value === "sent" ? { sent: today, again: Match.later(today, 10) } : pick.value === "idea" ? {} : { again: "" }) }); drawMine(); };
        const next = el("input", { type: "date", value: e.again || "" }); next.onchange = () => { save(id, { again: next.value }); drawMine(); };
        const note = el("input", { value: e.note || "", placeholder: "A note, for example: meeting on Monday", ariaLabel: "Note" }); note.onchange = () => save(id, { note: note.value.slice(0, 300) });
        const out = el("button", { type: "button", className: "plain" }, "Remove"); out.onclick = () => { save(id, null); drawMine(); };
        const lost = !theses.some((t) => t.id === id), due = e.again && e.again <= today;
        return el("article", {}, el("h3", { "data-raw": "1" }, el("a", { href: /^https?:/.test(e.url) ? e.url : "#", target: "_blank", rel: "noopener" }, e.title)), el("p", { className: "small" }, e.org, lost ? ". It is not on the list any more, so ask if it is still open" : ""), due ? el("p", { className: "due" }, "Time to write again. Be short and kind.") : null, el("div", { className: "row" }, pick, note, el("label", { className: "again" }, "Write again on ", next), out));
      })) : "";
    }).filter(Boolean));
  }
  $("#export").onclick = () => { const cell = (v) => { v = String(v ?? ""); if (/^[=+\-@\t]/.test(v)) v = "'" + v; return `"${v.replaceAll('"', '""')}"`; }; const csv = ["Title,Group,State,Note,Added,Sent,Write again,Link", ...Object.values(mine()).map((e) => [e.title, e.org, STATES[e.state], e.note, e.added, e.sent, e.again, e.url].map(cell).join())].join("\r\n"); const a = el("a", { href: URL.createObjectURL(new Blob(["\ufeff" + csv], { type: "text/csv" })), download: "my-thesis-list.csv" }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };

  function page() {
    const id = ["find", "mine", "places", "help"].find((x) => location.hash === "#" + x) || "find";
    for (const s of $$("main > section")) s.hidden = s.id !== id;
    for (const a of $$("nav a")) a.hash === "#" + id ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
    if (id === "mine") drawMine(); if (id === "find") draw(); scrollTo(0, 0);
  }

  // Start
  const by = (f) => theses.filter(f).length, amount = Object.entries(theses.reduce((s, t) => { for (const x of t.topics) s[x] = (s[x] || 0) + 1; return s; }, {})).sort((a, b) => b[1] - a[1]);
  $("#lead").textContent = `${theses.length} open proposals from university groups and companies, most of them in Italy, in one place.`;
  $("#made").textContent = nice(made);
  $("#topics").append(...amount.filter(([k]) => k !== "Other").map(([k, n]) => { const b = el("button", { type: "button", ariaPressed: false }, k, el("span", {}, n)); b.dataset.topic = k; b.onclick = () => { chosen.has(k) ? chosen.delete(k) : chosen.add(k); again(); }; return b; }));
  $("#place").append(...[...new Set(theses.map((t) => t.place))].sort().map((p) => el("option", { value: p }, `${p} (${by((t) => t.place === p)})`)));
  for (const w of ["robots and control", "machine learning, Python", "space", "exoskeleton", "racing cars", "wind and CFD"]) { const b = el("button", { type: "button" }, w); b.onclick = () => { $("#words").value = w; again(); }; $("#try").append(b); }
  $("#sources").append(...Object.entries(sources).filter(([, s]) => s.count).map(([k, s]) => el("li", {}, `${k}: ${s.count} proposals, read on ${nice(s.day)}`)));
  for (const kind of ["Polimi", "Italy", "Company", "Abroad"]) $("#spots").append(el("h2", {}, { Polimi: "Politecnico di Milano", Italy: "Other universities and centres in Italy", Company: "Companies", Abroad: "Abroad" }[kind]), el("ul", { className: "spots" }, ...places.filter((p) => p.kind === kind).map((p) => el("li", {}, el("h3", {}, el("a", { href: p.url, target: "_blank", rel: "noopener" }, p.name)), el("p", {}, p.what), el("p", { className: "small" }, p.how)))));
  $("#words").value = read("thesis-words", "");
  $("#ask").onsubmit = (e) => { e.preventDefault(); again(); $("#found").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" }); };
  let wait; $("#words").oninput = () => { clearTimeout(wait); wait = setTimeout(again, 180); };
  for (const x of ["kind", "place", "order", "paid"]) $("#" + x).onchange = again;
  $("#gone").onclick = () => { showGone = !showGone; draw(); };
  $("#more").onclick = () => { shown += PAGE; draw(); };
  addEventListener("hashchange", page); badge(); page();
})();

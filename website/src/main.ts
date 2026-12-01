import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";

type Strength = "none" | "half" | "full";
interface Point { value: number; text: string; claim: string }
interface ChartRow { key: string; label: string; delta: Point | null; low: Point; high: Point }
interface Candidate { code: string; name: string; logp: number; train_lines: number; shift: number }
interface Case {
  key: string; title: string; gold: string; gold_name: string; line_id: number; sentence: string; lang: string; dir: string;
  decisions: Record<Strength, string>; candidates: Candidate[]; claim_ids: string[];
}
interface SiteData extends StudyData { chart: { tie_margin: Point; rows: ChartRow[] }; cases: Case[] }

const STRENGTHS: Strength[] = ["none", "half", "full"];
const FACTOR: Record<Strength, number> = { none: 0, half: 0.5, full: 1 };
const LABEL: Record<Strength, string> = { none: "None", half: "Half strength", full: "Full" };
const LONG: Record<Strength, string> = { none: "no correction", half: "half strength", full: "full correction" };
const PREFS_KEY = "lid-prior-inspector";
const SHOWN = 3;

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const chartBox = document.querySelector<HTMLElement>("#chart")!;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, ...kids: (Node | string)[]): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...kids);
  return node;
}

const holder = (code: string, gold = false) => el("span", { class: gold ? "holder gold" : "holder" }, code);

function isSiteData(d: StudyData): d is SiteData {
  const s = d as SiteData;
  return Array.isArray(s.cases) && s.cases.length > 0 && !!s.chart && Array.isArray(s.chart.rows);
}

function renderChart(data: SiteData): void {
  const lo = -0.006, hi = 0.006;
  const pos = (v: number) => `${(((v - lo) / (hi - lo)) * 100).toFixed(2)}%`;
  const tie = data.chart.tie_margin.value;
  const strip = el("div", { class: "strip" });
  for (const row of data.chart.rows) {
    const track = el("div", { class: "strip-track", "aria-hidden": "true" },
      el("span", { class: "band", style: `left:${pos(-tie)};right:calc(100% - ${pos(tie)})` }),
      el("span", { class: "zero", style: `left:${pos(0)}` }),
      el("span", { class: "target", style: `left:${pos(tie)}` }),
      el("span", { class: `ci ci-${row.key}`, style: `left:${pos(row.low.value)};right:calc(100% - ${pos(row.high.value)})` }));
    if (row.delta) track.append(el("span", { class: `dot dot-${row.key}`, style: `left:${pos(row.delta.value)}` }));
    const value = row.delta
      ? `${row.delta.text}, interval ${row.low.text.replace("+", "")} to ${row.high.text.replace("+", "")}`
      : `from ${row.low.text} to ${row.high.text}`;
    strip.append(el("div", { class: "strip-row" }, el("p", { class: "strip-label" }, row.label), track, el("p", { class: "strip-value" }, value)));
  }
  const tieText = data.chart.tie_margin.text.replace("+", "");
  strip.append(el("div", { class: "strip-row axis-row", "aria-hidden": "true" }, el("span", { class: "strip-label" }),
    el("div", { class: "strip-axis" },
      el("span", { style: `left:${pos(-tie)}` }, `-${tieText}`), el("span", { style: `left:${pos(0)}` }, "0"), el("span", { style: `left:${pos(tie)}` }, `+${tieText}`)),
    el("span", { class: "strip-value" })));
  chartBox.replaceChildren(strip);
}

function ordered(c: Case, s: Strength): { cand: Candidate; score: number }[] {
  return c.candidates.map((cand) => ({ cand, score: cand.logp - FACTOR[s] * cand.shift })).sort((a, b) => b.score - a.score);
}

function renderInspector(data: SiteData): void {
  const cases = data.cases;
  const saved = readPrefs<{ case: string; strength: string }>(PREFS_KEY, { case: cases[0].key, strength: "full" });
  let current = cases.find((c) => c.key === saved.case) ?? cases[0];
  let strength: Strength = (STRENGTHS as string[]).includes(saved.strength) ? (saved.strength as Strength) : "full";

  const select = el("select", { id: "case" });
  for (const c of cases) select.append(el("option", { value: c.key }, `${c.gold} line ${c.line_id}`));
  select.value = current.key;
  select.addEventListener("change", () => { current = cases.find((c) => c.key === select.value) ?? cases[0]; update(); });
  const picker = el("div", { class: "picker" }, el("label", { for: "case", class: "small-label" }, "Saved line"), select);

  const lineTitle = el("h3", { class: "line-title" });
  const lineMeta = el("p", { class: "small-label" });
  const sentence = el("p", { class: "sentence" });
  const card = el("div", { class: "line-card" }, lineTitle, lineMeta, sentence);

  const strengthButtons = STRENGTHS.map((s) => {
    const b = el("button", { type: "button", class: "step", "data-strength": s, "aria-pressed": "false" }, LABEL[s]);
    b.addEventListener("click", () => { playback.pause(); strength = s; update(); });
    return b;
  });
  const play = el("button", { type: "button", id: "play", class: "play" }, "Play steps");
  const playState = el("p", { id: "playstate", class: "small-label", "aria-live": "polite" }, "Stopped");
  const controls = el("div", { class: "strength-row" },
    el("p", { id: "strength-label", class: "small-label" }, "Correction strength"),
    el("div", { class: "steps", role: "group", "aria-labelledby": "strength-label" }, ...strengthButtons),
    el("div", { class: "play-group" }, play, playState));

  const rawList = el("ol", { class: "ladder-list", id: "col-raw" });
  const adjList = el("ol", { class: "ladder-list", id: "col-adj" });
  const adjHeading = el("h3", { id: "col-adj-h" });
  const ladder = el("div", { class: "ladder" },
    el("section", { class: "ladder-col", "aria-labelledby": "col-raw-h" }, el("h3", { id: "col-raw-h" }, "Model's order, raw scores"), rawList),
    el("section", { class: "ladder-col", "aria-labelledby": "col-adj-h" }, adjHeading, adjList));
  const barNote = el("p", { class: "note" }, "Top 3 candidates, plus the gold label when it ranks lower. Each bar shows the score relative to the column's top candidate.");

  const cmpGold = el("dd", { id: "cmp-gold" });
  const cmpNone = el("dd", { id: "cmp-none" });
  const cmpAfterLabel = el("dt", {});
  const cmpAfter = el("dd", { id: "cmp-after" });
  const compare = el("dl", { class: "pair-list compare" }, el("dt", {}, "Gold label"), cmpGold, el("dt", {}, "Model's decision"), cmpNone, cmpAfterLabel, cmpAfter);

  const exportBtn = el("button", { type: "button", id: "export" }, "Download this line's record");
  const exportStatus = el("p", { id: "export-status", class: "small-label", role: "status" });
  exportBtn.addEventListener("click", () => {
    const name = `openlid-line-${current.key}.json`;
    downloadJson(name, { case: { key: current.key, gold: current.gold, line_id: current.line_id, sentence: current.sentence }, strength, decisions: current.decisions, candidates: current.candidates }, data, current.claim_ids);
    exportStatus.textContent = `Saved ${name} with the data hash and claim ids ${current.claim_ids.join(", ")}`;
  });

  const playback = new Playback(3, 1400, (i) => { strength = STRENGTHS[i]; update(); }, (s) => {
    play.textContent = s === "playing" ? "Pause" : "Play steps";
    playState.textContent = s === "playing" ? "Playing" : s === "paused" ? "Paused" : "Done";
  });
  play.addEventListener("click", () => {
    if (play.textContent === "Pause") { playback.pause(); return; }
    if (strength === "full") playback.jump(0);
    else playback.jump(STRENGTHS.indexOf(strength));
    playback.play();
  });
  const syncMotion = () => { play.hidden = reducedMotion.matches; playState.hidden = reducedMotion.matches; };
  reducedMotion.addEventListener("change", syncMotion);
  syncMotion();

  function decisionCell(code: string): (Node | string)[] {
    const ok = code === current.gold;
    return [holder(code, ok), " ", el("span", { class: ok ? "mark right" : "mark wrong" }, ok ? "right" : "wrong")];
  }

  function fill(list: HTMLOListElement, s: Strength): void {
    const all = ordered(current, s);
    const top = all[0].score;
    const rows = all.map((r, i) => ({ ...r, rank: i + 1 })).filter((r) => r.rank <= SHOWN || r.cand.code === current.gold);
    list.replaceChildren(...rows.map(({ cand, score, rank }) => {
      const gold = cand.code === current.gold;
      const tags: (Node | string)[] = [];
      if (gold) tags.push(el("span", { class: "tag" }, "gold label"));
      if (rank === 1) tags.push(el("span", { class: "tag" }, "decision"));
      const bar = el("span", { class: "bar", "aria-hidden": "true" }, el("span", { class: gold ? "bar-fill gold" : "bar-fill", style: `transform:scaleX(${Math.exp(score - top).toFixed(4)})` }));
      return el("li", { class: gold ? "rung is-gold" : "rung", value: String(rank) }, el("span", { class: "rung-head" }, holder(cand.code, gold), ` ${cand.name} `, ...tags), bar);
    }));
  }

  function update(): void {
    lineTitle.textContent = current.title;
    lineMeta.replaceChildren("FLORES-200 devtest line ", String(current.line_id), ", gold label ", holder(current.gold, true), ` ${current.gold_name}`);
    sentence.textContent = current.sentence;
    sentence.setAttribute("lang", current.lang);
    sentence.setAttribute("dir", current.dir);
    for (const b of strengthButtons) b.setAttribute("aria-pressed", String(b.dataset.strength === strength));
    adjHeading.textContent = `After dividing by the prior: ${LONG[strength]}`;
    fill(rawList, "none");
    fill(adjList, strength);
    cmpGold.replaceChildren(holder(current.gold, true), ` ${current.gold_name}`);
    cmpNone.replaceChildren(...decisionCell(current.decisions.none));
    cmpAfterLabel.textContent = `After the prior, ${LONG[strength]}`;
    cmpAfter.replaceChildren(...decisionCell(current.decisions[strength]));
    exportStatus.textContent = "";
    writePrefs(PREFS_KEY, { case: current.key, strength });
  }

  app.replaceChildren(picker, el("div", { class: "inspect-body" }, card, controls, ladder, barNote, compare, el("p", { class: "actions" }, exportBtn), exportStatus));
  update();
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    if (!isSiteData(data)) throw new Error("data.json lacks the chart or the saved lines");
    renderChart(data);
    renderInspector(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results not loaded";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();

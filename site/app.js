import { $, esc, cobolLine, json } from "./kit.js";

const site = await json("data/site.json"), { steps } = site;
$("[data-commit]").textContent = site.commit.slice(0, 7);
$("[data-commit]").href = `https://github.com/cobolverse/cobreduce/commit/${site.commit}`;

const count = (text) => text.split("\n").filter((l) => l.trim()).length;
steps.push({ pass: "", what: "Indented again. This is the result.", text: site.final, lines: count(site.final), runs: site.runs, t: site.seconds });
// Columns 1 to 7 are empty here, except for a comment's asterisk.
const rows = steps.map((s) => s.text.split("\n").filter((l) => l.trim()).map((l) => (l[6] === "*" ? l.slice(6) : l.slice(7))));
$("#from").textContent = steps[0].lines;
$("#to").textContent = steps.at(-1).lines;
const day = new Date(site.date + "T00:00:00Z").toLocaleDateString("en", { dateStyle: "long", timeZone: "UTC" });
$("#note").innerHTML = `A recording of one real run on ${day}: ${site.runs} tests in ${Math.floor(site.seconds / 60)} minutes ${site.seconds % 60} seconds, using cobol2rust <a href="https://github.com/cobolverse/cobol2rust/commit/${site.cobol2rust}">${site.cobol2rust.slice(0, 7)}</a>. It shows the ${steps.length - 2} cuts that worked.`;
for (const when of ["before", "after"]) $("#" + when).insertAdjacentHTML("beforeend", `<td>${esc(site[when].gnucobol)}</td><td>${esc(site[when].rust)}</td>`);

const ABOUT = {
  comments: "Comments", paragraphs: "A paragraph, with every PERFORM of it", statements: "Half the statements, then a quarter, then single ones",
  collapse: "An IF down to one branch, a loop down to its body", data: "Data items nothing refers to", clauses: "VALUE, OCCURS, USAGE and so on",
  pics: "PICTUREs: shorter, and without the sign or decimals", literals: "Shorter strings and smaller numbers", rename: "Names, to D1 and P1",
  tokens: "Single words, and pairs", lines: "Raw lines, whatever they are",
};
$("#table").innerHTML = "<tr><th>Pass</th><th>What it cuts or simplifies</th><th>Cuts here</th></tr>" + site.passes.map((p) =>
  `<tr><td>${p}</td><td>${ABOUT[p] ?? ""}</td><td>${steps.filter((s) => s.pass === p).length}</td></tr>`).join("");

/** Lines of a that b doesn't have, taken in order. */
function gone(a, b) {
  const left = new Map(), out = new Set();
  for (const l of b) left.set(l.trim(), (left.get(l.trim()) ?? 0) + 1);
  a.forEach((l, i) => { const n = left.get(l.trim()) ?? 0; if (n) left.set(l.trim(), n - 1); else out.add(i); });
  return out;
}

let at = 0, timer;
const src = $("#src"), frame = $(".frame");
function fit() {
  const s = getComputedStyle(frame), wide = Math.max(...rows[at].map((l) => l.length));
  const w = frame.clientWidth - 2 * parseFloat(s.paddingLeft), h = frame.clientHeight - 2 * parseFloat(s.paddingTop);
  src.style.fontSize = `${Math.min(h / (rows[at].length * 1.32), w / (wide * 0.601), 40) * 0.985}px`;
}
function show(i) {
  at = i;
  const s = steps[i], next = steps[i + 1], going = next ? gone(rows[i], rows[i + 1]) : new Set();
  src.innerHTML = rows[i].map((l, n) => `<span class="ln ${going.has(n) ? "going" : ""}">${cobolLine(l)}</span>`).join("");
  $("#lines").textContent = s.lines;
  $("#what").textContent = next ? (next.pass ? `next, ${next.pass}: ${next.what}` : "next: indent it again") : s.what;
  $("#at").value = i;
  $("#at").setAttribute("aria-valuetext", `${s.lines} lines`);
  fit();
}
function stop() { clearTimeout(timer); timer = null; $("#play").textContent = at === steps.length - 1 ? "Again" : "Reduce it"; }
function tick() {
  if (at === steps.length - 1) return stop();
  show(at + 1);
  // slower where a cut takes out more
  timer = setTimeout(tick, Math.min(700, 90 + 25 * (steps[at].lines - (steps[at + 1]?.lines ?? 0))));
}
$("#at").max = steps.length - 1;
$("#at").addEventListener("input", (e) => { show(+e.target.value); stop(); });
$("#play").addEventListener("click", () => {
  if (timer) return stop();
  if (at === steps.length - 1) show(0);
  $("#play").textContent = "Pause";
  timer = setTimeout(tick, 500);
});
new ResizeObserver(fit).observe(frame);
document.fonts?.ready.then(fit);
show(0);

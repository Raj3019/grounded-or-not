import {check, clauses} from "./rules.mjs?v=4"

const el = id => document.getElementById(id)
const policy = el("policy"), answer = el("answer"), run = el("run")
const examples = [
  [policy.value, answer.value],
  ["Loans last 14 days. Members can borrow up to 4 books.", "Loans last two weeks. Renewals are free."],
  ["Shipping costs $4.99. Tracking is included.", "Shipping costs $9.99 and tracking is included."],
  ["", ""]
]
let rows = []

// Draw the two contour lines as a family of curves around the sun.
for (let i = 0; i < 36; i++) {
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path")
  path.setAttribute("d", `M0 ${185+i*3} C180 ${235-i*3} 250 ${40+i*6} 410 ${140+i*3} S670 ${245-i*6} 800 ${55+i*6}`)
  el("hills").append(path)
}

function node(tag, text, style) {
  const item = document.createElement(tag)
  item.textContent = text
  if (style) item.className = style
  return item
}

function route() {
  const challenges = location.hash === "#challenges"
  el("playground").hidden = challenges
  el("challenges").hidden = !challenges
  document.querySelectorAll("nav a").forEach(a => {
    if (a.hash === (challenges ? "#challenges" : "#playground")) a.setAttribute("aria-current", "page")
    else a.removeAttribute("aria-current")
  })
}
window.onhashchange = route
route()

function selected() {
  return Array.from(el("facts").querySelectorAll(":checked"), input => input.value)
}

function invalidate() {
  for (const field of [policy, answer]) {
    const n = field.value.match(/\S+/g)?.length || 0
    el(field.id + "Words").textContent = n + (n === 1 ? " word" : " words")
  }
  el("results").replaceChildren()
  el("count").textContent = selected().length || ""
}

function refresh(auto = false) {
  const facts = el("facts")
  facts.replaceChildren(node("legend", "Choose the facts this answer must include."))
  for (const fact of new Set(clauses(policy.value))) {
    const label = node("label", "")
    const input = document.createElement("input")
    input.type = "checkbox"
    input.value = fact
    label.append(input, fact)
    facts.append(label)
  }
  if (!facts.querySelector("input")) facts.append("Enter a policy statement first.")
  invalidate()
  if (auto) submit()
}

function load(pair, index) {
  policy.value = pair[0]
  answer.value = pair[1]
  el("sample").selectedIndex = index
  el("requirements").open = false
  location.hash = "playground"
  refresh(Boolean(pair[0]))
  window.scrollTo(0, 0)
}

el("sample").onchange = e => load(examples[e.target.selectedIndex], e.target.selectedIndex)
policy.oninput = () => {
  el("sample").selectedIndex = 4
  refresh()
}
answer.oninput = () => {
  el("sample").selectedIndex = 4
  invalidate()
}
el("facts").onchange = invalidate

function submit() {
  const required = selected()
  if (!policy.value.trim() || (!answer.value.trim() && !required.length)) {
    el("results").textContent = "Enter a policy and an answer, or select required facts to check an empty answer."
    return
  }
  render(check(policy.value, answer.value, required))
}
el("editor").onsubmit = e => { e.preventDefault(); submit() }

function render(results) {
  const out = el("results")
  const head = node("div", "", "reviewHead")
  head.append(node("h2", "Claim review"))
  for (const type of ["supported", "contradicted", "unsupported", "omitted"]) {
    const total = results.filter(r => r.verdict === type).length
    if (total) head.append(node("span", total + " " + type, type))
  }
  out.replaceChildren(head)
  if (!results.length) out.append(node("p", "No claims detected. Try a statement instead of a question."))
  for (const {claim, verdict, reason, evidence} of results) {
    const row = node("details", "", "result " + verdict)
    const line = node("summary", "")
    line.append(badge(verdict), node("span", claim))
    row.append(line, node("p", reason))
    if (evidence) {
      const quote = node("blockquote", "Policy · " + evidence)
      const locate = node("button", "Show in policy", "locate")
      locate.onclick = () => {
        const start = policy.value.indexOf(evidence)
        policy.focus()
        policy.setSelectionRange(start, start + evidence.length)
      }
      quote.append(locate)
      row.append(quote)
    }
    row.open = verdict === "contradicted"
    out.append(row)
  }
}

function badge(verdict) {
  const tag = node("span", verdict, "badge " + verdict)
  const symbol = node("i", ({supported:"✓", contradicted:"×", unsupported:"?", omitted:"−"})[verdict])
  symbol.setAttribute("aria-hidden", "true")
  tag.prepend(symbol)
  return tag
}

function challenges() {
  const hits = rows.filter(r => r.expected === r.actual).length
  const chart = node("div", "", "chart")
  chart.setAttribute("aria-hidden", "true")
  for (const r of rows) chart.append(node("span", "", r.actual === r.expected ? "hit" : "miss"))
  el("score").replaceChildren(node("strong", hits + " / " + rows.length),
    node("span", "matching verdicts"), chart, node("span", (rows.length - hits) + " misses", "misses"))
  const list = el("cases")
  list.replaceChildren()
  for (const row of rows) {
    const correct = row.actual === row.expected
    if (correct && el("filter").selectedIndex) continue
    const button = node("button", "", "case")
    const expected = node("span", row.expected, "expected")
    expected.prepend(node("span", "Expected ", "sr"))
    const actual = badge(row.actual)
    actual.prepend(node("span", "Got ", "sr"))
    button.append(node("small", row.topic), node("strong", row.claim), expected,
      actual, node("span", "↗", "arrow"))
    if (!correct) button.classList.add("wrong")
    button.onclick = () => load([row.reference, row.claim], 4)
    list.append(button)
  }
}
el("filter").onchange = challenges

// Checking pasted text never waits on the optional challenge dataset.
run.disabled = false
refresh(true)
el("status").textContent = "Ready · Runs locally"

async function loadChallenges() {
  const response = await fetch("cases.psv", {signal: AbortSignal.timeout(12000)})
  if (!response.ok) throw Error("Challenge data unavailable")
  const text = await response.text()
  rows = text.trim().split(/\r?\n/).slice(1).map(line => {
    const [topic, expected, reference, claim] = line.split("|")
    const results = check(reference, claim)
    const actual = results.length === 1 ? results[0].verdict : "split error"
    return {topic, expected, reference, claim, actual}
  })
  challenges()
  el("filter").disabled = false
}

function fetchCases() {
  el("score").textContent = "Loading challenges…"
  loadChallenges().catch(() => {
    const retry = node("button", "Retry")
    retry.onclick = fetchCases
    el("score").replaceChildren("Could not load challenges. ", retry)
  })
}
fetchCases()

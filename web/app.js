const el = id => document.getElementById(id)
const policy = el("policy"), answer = el("answer"), run = el("run")
const examples = [
  [policy.value, answer.value],
  ["Loans last 14 days. Members can borrow up to 4 books.", "Loans last two weeks. Renewals are free."],
  ["Shipping costs $4.99. Tracking is included.", "Shipping costs $9.99 and tracking is included."],
  ["", ""]
]
const worker = new Worker("worker.js")
let ready = false, version = 0, rows = [], policyVersion = 0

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
  version++
  el("results").replaceChildren()
  run.disabled = !ready
  el("count").textContent = selected().length || ""
}

function refresh(auto = false) {
  policyVersion++
  el("facts").replaceChildren(node("legend", "Choose the facts this answer must include."))
  invalidate()
  if (!ready) return
  worker.postMessage({mode:"facts", id:policyVersion, reference:policy.value})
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
  if (!ready) return
  const required = selected()
  if (!policy.value.trim() || (!answer.value.trim() && !required.length)) {
    el("results").textContent = "Enter a policy and an answer, or select required facts to check an empty answer."
    return
  }
  run.disabled = true
  worker.postMessage({mode:"check", id:version, reference:policy.value, answer:answer.value, required})
}
el("editor").onsubmit = e => { e.preventDefault(); submit() }

function render(results) {
  const out = el("results")
  out.replaceChildren(node("h2", "Claim review"))
  if (!results.length) out.append(node("p", "No claims detected. Try a statement instead of a question."))
  for (const {claim, verdict, reason, evidence} of results) {
    const row = node("details", "", "result " + verdict)
    const line = node("summary", "")
    line.append(node("span", verdict, "badge"), node("span", claim))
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

function challenges() {
  const hits = rows.filter(r => r.expected === r.actual).length
  el("score").textContent = hits + " / " + rows.length + " match the expected verdict"
  const list = el("cases")
  list.replaceChildren()
  for (const row of rows) {
    const correct = row.actual === row.expected
    if (correct && el("filter").selectedIndex) continue
    const button = node("button", "", "case")
    button.append(node("small", row.topic), node("strong", row.claim),
      node("span", "Expected " + row.expected), node("span", "Got " + row.actual, correct ? "hit" : "miss"),
      node("span", "↗"))
    button.onclick = () => load([row.reference, row.claim], 4)
    list.append(button)
  }
}
el("filter").onchange = challenges

function failure() {
  ready = false
  run.disabled = true
  el("status").textContent = "Python failed to load. Refresh the page or try the CLI on GitHub."
}
worker.onerror = failure
worker.onmessage = ({data:{mode, output, id}}) => {
  if (mode === "failed") return failure()
  if (mode === "ready") {
    ready = true
    rows = output
    el("status").textContent = "Python ready · Runs locally"
    challenges()
    refresh(Boolean(policy.value && answer.value))
  } else if (mode === "facts") {
    if (id !== policyVersion) return
    el("facts").replaceChildren(node("legend", "Choose the facts this answer must include."))
    for (const fact of new Set(output)) {
      const label = node("label", "")
      const input = document.createElement("input")
      input.type = "checkbox"
      input.value = fact
      label.append(input, fact)
      el("facts").append(label)
    }
    if (!output.length) el("facts").append("Enter a policy statement first.")
  } else if (id === version) {
    run.disabled = false
    if (mode === "check") render(output)
    else el("results").textContent = "Unable to check this input. Try a shorter statement."
  }
}

// Keep the CLI as the single source of verdicts. User input is data, never code.
async function source(path) {
  const response = await fetch(path)
  if (!response.ok) throw Error(path)
  return response.text()
}

async function start() {
  importScripts("runtime/pyodide.js")
  const [py, code, cases] = await Promise.all([
    loadPyodide({indexURL: new URL("runtime/", location.href).href}),
    source("checker.py"), source("cases.psv")
  ])
  py.FS.writeFile("checker.py", code)
  py.globals.set("data", cases)
  const scores = py.runPython(`
import json, csv
from checker import check, clauses, asdict
rows = list(csv.DictReader(data.splitlines(), delimiter="|"))
for row in rows:
    results = check(row["reference"], row["claim"])
    row["actual"] = results[0].verdict if len(results) == 1 else "split error"

def run(payload):
    args = json.loads(payload)
    if args["mode"] == "facts":
        return json.dumps(list(clauses(args["reference"])))
    return json.dumps([asdict(r) for r in check(args["reference"], args["answer"], required=args["required"])])

json.dumps(rows)
`)
  self.onmessage = ({data}) => {
    try {
      py.globals.set("payload", JSON.stringify(data))
      const output = JSON.parse(py.runPython("run(payload)"))
      postMessage({mode:data.mode, id:data.id, output})
    } catch {
      postMessage({mode:"error", id:data.id})
    }
  }
  postMessage({mode:"ready", output:JSON.parse(scores)})
}
start().catch(() => postMessage({mode:"failed"}))

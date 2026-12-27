// Browser counterpart of checker.py. verify_web.py checks complete results in CI.
const verb = /\b(is|are|can|cannot|may|must|will|lasts?|takes?|costs?|has|have|accepts?)\b/i
const join = /,?\s+(?:and|but)\s+/gi
const numbers = "zero one two three four five six seven eight nine ten".split(" ")
const units = new Set("% day days business hours hour weeks week months month years year minutes items books dollars".split(" "))

export function clauses(text) {
  const parts = []
  text = text.replace(/^[ \t]*(?:[-*+•]|\d+[.)])[ \t]+/gm, "")
  const boundary = /(?<=[.!?])(?!\s+(?:this|that|it) (?:applies only|only applies)\b)\s+|[;\n]+/i
  for (const raw of text.split(boundary)) {
    const sentence = raw.trim()
    if (!sentence || sentence.endsWith("?")) continue
    let start = 0
    const condition = /^(for|until|with|during|after|before)\b|\b(if|unless|when|provided|only)\b/i
    if (!condition.test(sentence.replaceAll("**", ""))) {
      for (const match of sentence.matchAll(join)) {
        const left = sentence.slice(start, match.index)
        const end = match.index + match[0].length
        const right = sentence.slice(end).split(join, 1)[0]
        if (verb.test(left) && right.search(verb) > 0) {
          parts.push(left)
          start = end
        }
      }
    }
    parts.push(sentence.slice(start))
  }
  return parts
}

function normalize(text) {
  const tokens = text.toLowerCase().replaceAll("’", "'").replaceAll("**", "")
    .replace(/\bwon't\b/g, "will not")
    .replace(/\b(?:cannot|can't)\b/g, "can not")
    .replace(/\b(is|are|do)n't\b/g, "$1 not")
    .replace(/\bdo not\b/g, "not")
    .replace(/(?<=\d)\s*(?:[-–]|to)\s*(?=\d)/g, " to ")
    .replace(/\bat most\b/g, "up to")
    .replace(/\bmay(?=\s+(borrow|return|use|request|cancel)\b)/g, "can")
    .match(/\d+(?:[.,]\d+)*|[\p{L}\p{N}_]+|[^\s.,!?;:]/gu) || []
  const words = tokens.map(t => numbers.includes(t) ? String(numbers.indexOf(t)) : t)
  words.forEach((word, i) => {
    if (["$","£","€","₹"].includes(words[i-1]) &&
        /^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$/.test(word)) {
      const amount = word.replaceAll(",", "")
      words[i] = amount.includes(".") ? amount.replace(/0+$/, "").replace(/\.$/, "") : amount
    }
    if (/^weeks?$/.test(word) && /^\d{1,6}$/.test(words[i-1]) &&
        !["to","and","or","between"].includes(words[i-2])) {
      words[i-1] = String(7 * Number(words[i-1]))
      words[i] = "days"
    }
  })
  return words
}

function conflict(a, b) {
  if (a.length !== b.length) {
    const [long, short] = a.length > b.length ? [a,b] : [b,a]
    if (long.length === short.length + 1 && !short.includes("not") &&
        long.filter(w => w !== "not").join(" ") === short.join(" ")) {
      return "One statement negates the other."
    }
    return
  }
  const i = a.findIndex((w, index) => w !== b[index])
  if (i < 0 || a.some((w, j) => j !== i && w !== b[j])) return
  if (a.includes("within") || (!a.includes("up") && [a[i-1],a[i+1]].includes("to"))) return
  if (!["$","£","€","₹"].includes(a[i-1]) && !units.has(a[i+1])) return
  if ([a[i], b[i]].every(w => /^\d+(?:\.\d+)?$/.test(w))) {
    return "Quantities differ after normalization (" + b[i] + " in policy, " + a[i] + " in answer)."
  }
}

export function check(reference, answer, required = []) {
  const sources = new Map()
  for (const quote of clauses(reference)) {
    const words = normalize(quote)
    sources.set(words.join(" "), {words, quote})
  }
  const results = clauses(answer).map(claim => {
    const words = normalize(claim)
    const match = sources.get(words.join(" "))
    if (words.length && match) {
      return {claim, verdict:"supported", reason:"Matches the policy after normalization.", evidence:match.quote}
    }
    for (const source of sources.values()) {
      const reason = conflict(words, source.words)
      if (reason) return {claim, verdict:"contradicted", reason, evidence:source.quote}
    }
    return {claim, verdict:"unsupported", reason:"No matching policy clause found.", evidence:null}
  })
  const addressed = new Set(results.map(r => r.evidence))
  for (const fact of required) {
    const claim = sources.get(normalize(fact).join(" ")).quote
    if (!addressed.has(claim)) {
      results.push({claim, verdict:"omitted", reason:"Required policy fact missing from the answer.", evidence:null})
      addressed.add(claim)
    }
  }
  return results
}

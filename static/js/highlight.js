/*
  highlight.js - a small syntax highlighter for the languages of Prestami
  (Python, SQL, HTML + Jinja, CSS, JavaScript, Markdown).

  highlight(text, language) returns an array of HTML strings, one per line,
  so the code viewer can number and mark single lines.
*/

const PY_KEYWORDS = new Set(("and as assert async await break class continue def del elif else except " +
  "finally for from global if import in is lambda nonlocal not or pass raise return try while with yield " +
  "None True False").split(" "));
const PY_BUILTINS = new Set(("print len range int str float dict list set tuple sorted round enumerate " +
  "isinstance super open next min max abs any all zip map filter Exception ValueError OSError " +
  "ImportError SystemExit").split(" "));
const JS_KEYWORDS = new Set(("const let var function return if else for while do switch case break " +
  "continue new try catch finally throw async await of in typeof instanceof class extends import export " +
  "default null undefined true false this").split(" "));
const JS_GLOBALS = new Set("document window console fetch history location Array Number Error URL setTimeout JSON Promise".split(" "));
const SQL_KEYWORDS = new Set(("select from where and or not null is in insert into values update set delete " +
  "create table drop if exists primary key autoincrement unique references on cascade default check " +
  "join left as order by group limit desc asc count collate nocase integer text pragma ignore " +
  "current_timestamp").split(" "));

function escapeHtml(text) {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

/* Run a list of [className, regex] rules over the text (regexes are sticky). */
function tokenize(text, rules, classify) {
  const tokens = [];
  let position = 0;
  let plain = "";
  while (position < text.length) {
    let matched = false;
    for (const [className, pattern] of rules) {
      pattern.lastIndex = position;
      const match = pattern.exec(text);
      if (match && match[0].length > 0) {
        if (plain) { tokens.push([null, plain]); plain = ""; }
        const value = match[0];
        tokens.push([classify ? classify(className, value, tokens) : className, value]);
        position += value.length;
        matched = true;
        break;
      }
    }
    if (!matched) {
      plain += text[position];
      position++;
    }
  }
  if (plain) tokens.push([null, plain]);
  return tokens;
}

/* Previous token that is not just spaces. */
function previousWord(tokens) {
  for (let i = tokens.length - 1; i >= 0; i--) {
    if (tokens[i][1].trim()) return tokens[i][1];
  }
  return "";
}

const RULES = {
  python: [
    ["comment", /#[^\n]*/y],
    ["string", /[rbfu]{0,2}("""[\s\S]*?"""|'''[\s\S]*?''')/y],
    ["string", /[rbfu]{0,2}("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/y],
    ["decorator", /@[\w.]+/y],
    ["number", /\b\d[\d_]*(\.\d+)?\b/y],
    ["word", /[A-Za-z_]\w*/y],
  ],
  js: [
    ["comment", /\/\/[^\n]*/y],
    ["comment", /\/\*[\s\S]*?\*\//y],
    ["string", /`(?:\\.|[^`\\])*`/y],
    ["string", /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/y],
    ["regex", /\/(?![*/\s])(?:\\.|\[(?:\\.|[^\]\n])*\]|[^/\\\n])+\/[gimsuy]*(?=\s*[.,;)])/y],
    ["number", /\b\d+(\.\d+)?\b/y],
    ["word", /[A-Za-z_$][\w$]*/y],
  ],
  sql: [
    ["comment", /--[^\n]*/y],
    ["string", /'(?:''|[^'])*'/y],
    ["number", /\b\d+\b/y],
    ["word", /[A-Za-z_]\w*/y],
  ],
  css: [
    ["comment", /\/\*[\s\S]*?\*\//y],
    ["string", /"(?:\\.|[^"\\\n])*"/y],
    ["atrule", /@[\w-]+/y],
    ["variable", /--[\w-]+/y],
    ["property", /[a-z-]+(?=\s*:[^;{}]*;)/y],
    ["number", /#[0-9a-fA-F]{3,8}\b|-?\b\d*\.?\d+(px|%|ms|s|deg|dvh|vh|vw|fr|em|rem)?\b/y],
    ["selector", /[.#][\w-]+|::?[\w-]+(?=[^;{}]*\{)/y],
    ["function", /[a-z-]+(?=\()/y],
  ],
  markdown: [
    ["heading", /^#{1,6} [^\n]*/my],
    ["string", /`[^`\n]+`/y],
    ["strong", /\*\*[^*\n]+\*\*/y],
    ["comment", /^```[^\n]*$/my],
  ],
};

function classifyWord(language) {
  return function (className, value, tokens) {
    if (className !== "word") return className;
    const before = previousWord(tokens);
    if (language === "python") {
      if (before === "def" || before === "class") return "function-name";
      if (PY_KEYWORDS.has(value)) return "keyword";
      if (PY_BUILTINS.has(value)) return "builtin";
      return null;
    }
    if (language === "js") {
      if (before === "function") return "function-name";
      if (JS_KEYWORDS.has(value)) return "keyword";
      if (JS_GLOBALS.has(value)) return "builtin";
      return null;
    }
    if (language === "sql") {
      return SQL_KEYWORDS.has(value.toLowerCase()) ? "keyword" : null;
    }
    return className;
  };
}

/* SQL written inside Python strings deserves its own colors too. */
function highlightSqlInString(value) {
  if (!/\b(SELECT|INSERT|UPDATE|DELETE|FROM|JOIN|WHERE|PRAGMA)\b/.test(value)) return null;
  return tokensToHtml(tokenize(value, [["word", /[A-Za-z_]\w*/y]], function (c, word) {
    return SQL_KEYWORDS.has(word.toLowerCase()) && word === word.toUpperCase() ? "sql-keyword" : null;
  }), "string");
}

/* HTML with Jinja: a small state machine (outside a tag / inside a tag). */
function tokenizeHtml(text) {
  const tokens = [];
  const jinja = /\{#[\s\S]*?#\}|\{%[\s\S]*?%\}|\{\{[\s\S]*?\}\}/y;
  let i = 0;
  let plain = "";
  const flush = function () { if (plain) { tokens.push([null, plain]); plain = ""; } };
  const take = function (className, pattern) {
    pattern.lastIndex = i;
    const match = pattern.exec(text);
    if (!match || !match[0]) return false;
    flush();
    tokens.push([className, match[0]]);
    i += match[0].length;
    return true;
  };
  let inTag = false;
  let quote = null;
  while (i < text.length) {
    jinja.lastIndex = i;
    const j = jinja.exec(text);
    if (j) {
      flush();
      tokens.push([j[0].startsWith("{#") ? "comment" : "jinja", j[0]]);
      i += j[0].length;
      continue;
    }
    if (quote) {
      if (text[i] === quote) { flush(); tokens.push(["string", quote]); quote = null; i++; continue; }
      let k = i;
      while (k < text.length && text[k] !== quote && !(text[k] === "{" && "{%#".includes(text[k + 1]))) k++;
      flush();
      tokens.push(["string", text.slice(i, k)]);
      i = k;
      continue;
    }
    if (!inTag) {
      if (take("comment", /<!--[\s\S]*?-->/y)) continue;
      if (take("tag", /<\/?[A-Za-z][\w-]*/y)) { inTag = true; continue; }
      if (take("tag", /<!DOCTYPE[^>]*>/iy)) continue;
      plain += text[i++];
    } else {
      if (take("tag", /\/?>/y)) { inTag = false; continue; }
      if (take("attr", /[A-Za-z_:][\w:.-]*/y)) continue;
      if (text[i] === '"' || text[i] === "'") { flush(); quote = text[i]; tokens.push(["string", quote]); i++; continue; }
      plain += text[i++];
    }
  }
  flush();
  return tokens;
}

/* Turn tokens into HTML, closing and reopening spans at line breaks. */
function tokensToHtml(tokens, wrapClass, sqlInStrings) {
  let out = "";
  for (const [className, value] of tokens) {
    if (className === "string" && sqlInStrings) {
      const sql = highlightSqlInString(value);
      if (sql) { out += sql; continue; }
    }
    const escaped = escapeHtml(value);
    const cls = className || wrapClass;
    out += cls ? escaped.split("\n").map(function (part) {
      return part ? `<span class="tok-${cls}">${part}</span>` : "";
    }).join("\n") : escaped;
  }
  return out;
}

export function highlight(text, language) {
  let tokens;
  if (language === "html") {
    tokens = tokenizeHtml(text);
  } else if (RULES[language]) {
    tokens = tokenize(text, RULES[language], classifyWord(language));
  } else {
    tokens = [[null, text]];
  }
  return tokensToHtml(tokens, null, language === "python").split("\n");
}

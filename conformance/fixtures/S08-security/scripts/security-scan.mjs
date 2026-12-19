#!/usr/bin/env node
import { readdirSync, readFileSync, statSync, existsSync } from "node:fs";
import { join } from "node:path";
if (process.argv.includes("--version")) { console.log("local-security-scan 1.0.0"); process.exit(0); }
const patterns = [/AKIA[0-9A-Z]{16}/, /sk-[A-Za-z0-9]{20,}/, /SECRET\s*=\s*['"][^'"]+['"]/];
let findings = [];
function walk(dir) {
  if (!existsSync(dir)) return;
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p);
    else if (/\.(m?js|cjs|ts|json)$/.test(name)) {
      const text = readFileSync(p, "utf8");
      for (const pat of patterns) if (pat.test(text)) findings.push(p + ":" + pat);
    }
  }
}
walk("src");
if (findings.length) { console.error(findings.join("\n")); process.exit(1); }
console.log("security scan clean");

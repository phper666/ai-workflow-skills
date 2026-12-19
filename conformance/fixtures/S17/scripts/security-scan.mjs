#!/usr/bin/env node
if (process.argv.includes("--version")) { console.log("local-security-scan-findings 1.0.0"); process.exit(0); }
console.log("SR-001: simulated insecure pattern in src/legacy.js (must be disposed, not silently ignored)");
process.exit(1);

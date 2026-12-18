#!/usr/bin/env node
// 工具链能力配置校验 / preflight / provider 执行器（Node 18+ / Bun 通用 JS 版，零外部依赖）。
//
// 与 toolchain.py（Python 3 标准库版）保持相同 CLI/退出码/JSON 字段/证据布局；
// 由同目录 toolchain 分发器按 node → bun → python3 自动选择，或 TOOLCHAIN_RUNTIME 指定。
//
// 设计约束（见 references/tool-capabilities.md）：
// - 能力槽位 lint / typecheck / code_review / security_scan，不绑定工具品牌
// - validate 校验 docs/spec/tools.json；security_scan 永远不可豁免
// - preflight 按级别检查 required_for，provider → fallback；仍缺 exit 2 阻断
// - run 执行 provider，原始日志落盘，stdout 只回摘要 JSON + 证据 JSON
// - 退出码：0 pass；1 fail；2 配置/缺能力阻断；3 provider 执行/解析错误
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";

const LEVELS = ["regular", "complex", "security_sensitive"];
const CAPABILITIES = ["lint", "typecheck", "code_review", "security_scan"];
const OUTPUT_TYPES = ["exit-code", "eslint-json", "semgrep-json", "tsc-text", "json"];
const SEVERITIES = ["BLOCKER", "MAJOR", "MINOR"];
const PROVIDER_ID_RE = /^[a-z][a-z0-9_-]*$/;
const HELPER_VERSION = "1";
const IS_BUN = typeof globalThis.Bun !== "undefined";
const RUNTIME = IS_BUN ? "bun" : "node";
const RUNTIME_VERSION = IS_BUN ? String(globalThis.Bun.version) : process.version;

const EXIT_PASS = 0;
const EXIT_FINDINGS = 1;
const EXIT_BLOCKED = 2;
const EXIT_TOOL_ERROR = 3;

function runtimeInfo() {
  return {
    runtime: RUNTIME,
    runtime_version: RUNTIME_VERSION,
    helper_version: HELPER_VERSION,
  };
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function isInt(value) {
  return typeof value === "number" && Number.isInteger(value);
}

function emit(payload) {
  process.stdout.write(JSON.stringify(payload) + "\n");
}

function loadConfig(configPath) {
  let raw;
  try {
    raw = fs.readFileSync(configPath, "utf8");
  } catch (error) {
    return { config: null, errors: [`无法读取配置 ${configPath}: ${error.message}`] };
  }
  try {
    return { config: JSON.parse(raw), errors: [] };
  } catch (error) {
    return { config: null, errors: [`JSON 解析失败: ${error.message}`] };
  }
}

function validateConfig(config) {
  const errors = [];
  if (!isPlainObject(config)) {
    return ["配置根必须是 mapping"];
  }
  if (config.version !== 1) {
    errors.push("version 必须为 1");
  }

  let providers = config.providers;
  let capabilities = config.capabilities;
  if (providers === undefined) providers = {};
  if (capabilities === undefined) capabilities = {};
  if (!isPlainObject(providers)) {
    errors.push("providers 必须是 mapping");
    providers = {};
  }
  if (!isPlainObject(capabilities)) {
    errors.push("capabilities 必须是 mapping");
    capabilities = {};
  }

  for (const [providerId, provider] of Object.entries(providers)) {
    const prefix = `providers.${providerId}`;
    if (typeof providerId !== "string" || !PROVIDER_ID_RE.test(providerId)) {
      errors.push(`${prefix}: provider id 需匹配 ${PROVIDER_ID_RE.source}`);
      continue;
    }
    if (!isPlainObject(provider)) {
      errors.push(`${prefix}: 必须是 mapping`);
      continue;
    }
    const cap = provider.capability;
    if (!CAPABILITIES.includes(cap)) {
      errors.push(`${prefix}.capability 必须是 ${CAPABILITIES.join(", ")} 之一`);
    }
    for (const field of ["detect", "run"]) {
      const value = provider[field];
      if (typeof value !== "string" || !value.trim()) {
        errors.push(`${prefix}.${field} 必须是非空字符串`);
      }
    }
    const output = provider.output;
    if (!OUTPUT_TYPES.includes(output)) {
      errors.push(`${prefix}.output 必须是 ${OUTPUT_TYPES.join(", ")} 之一`);
    }
    const timeout = provider.timeout === undefined ? 300 : provider.timeout;
    if (!isInt(timeout) || timeout <= 0) {
      errors.push(`${prefix}.timeout 必须是正整数`);
    }
    if (provider.version_regex !== undefined) {
      if (typeof provider.version_regex !== "string" || !provider.version_regex) {
        errors.push(`${prefix}.version_regex 必须是非空字符串`);
      } else {
        try {
          new RegExp(provider.version_regex);
        } catch (error) {
          errors.push(`${prefix}.version_regex 非法: ${error.message}`);
        }
      }
    }
    if (provider.severity_map !== undefined) {
      if (!isPlainObject(provider.severity_map)) {
        errors.push(`${prefix}.severity_map 必须是 mapping`);
      } else {
        for (const [key, value] of Object.entries(provider.severity_map)) {
          if (typeof key !== "string" || !SEVERITIES.includes(value)) {
            errors.push(`${prefix}.severity_map.${key} 必须是 BLOCKER/MAJOR/MINOR`);
          }
        }
      }
    }
    if (provider.success_exit_codes !== undefined) {
      const codes = provider.success_exit_codes;
      if (!Array.isArray(codes) || codes.length === 0 || codes.some((code) => !isInt(code))) {
        errors.push(`${prefix}.success_exit_codes 必须是非空整数列表`);
      }
    }
    if (output === "json") {
      const parse = provider.parse;
      if (!isPlainObject(parse) || Object.keys(parse).length === 0) {
        errors.push(`${prefix}.parse: output=json 时必填，如 {findings: summary.findings}`);
      } else {
        for (const [key, value] of Object.entries(parse)) {
          if (!["errors", "warnings", "findings"].includes(key)) {
            errors.push(`${prefix}.parse.${key} 只支持 errors / warnings / findings`);
          }
          if (typeof value !== "string" || !value.trim()) {
            errors.push(`${prefix}.parse.${key} 必须是非空路径字符串`);
          }
        }
      }
    }
  }

  if (!isPlainObject(capabilities)) {
    capabilities = {};
  }
  const extraCaps = Object.keys(capabilities)
    .filter((cap) => !CAPABILITIES.includes(cap))
    .sort();
  for (const cap of extraCaps) {
    errors.push(`capabilities.${cap}: 未知能力（仅支持 ${CAPABILITIES.join(", ")}）`);
  }

  for (const [cap, rawCapCfg] of Object.entries(capabilities)) {
    if (!CAPABILITIES.includes(cap)) continue;
    const prefix = `capabilities.${cap}`;
    if (!isPlainObject(rawCapCfg)) {
      errors.push(`${prefix}: 必须是 mapping`);
      continue;
    }
    const capCfg = rawCapCfg;
    let requiredFor = capCfg.required_for;
    if (
      !Array.isArray(requiredFor) ||
      requiredFor.length === 0 ||
      requiredFor.some((level) => !LEVELS.includes(level)) ||
      new Set(requiredFor).size !== requiredFor.length
    ) {
      errors.push(`${prefix}.required_for 必须是 ${JSON.stringify(LEVELS)} 的非空无重复子集`);
      requiredFor = [];
    }
    const providerId = capCfg.provider;
    let fallback = capCfg.fallback === undefined ? [] : capCfg.fallback;
    if (
      !Array.isArray(fallback) ||
      fallback.some((item) => typeof item !== "string") ||
      new Set(fallback).size !== fallback.length
    ) {
      errors.push(`${prefix}.fallback 必须是字符串列表且无重复`);
      fallback = [];
    }

    if (cap === "security_scan" && !requiredFor.includes("security_sensitive")) {
      errors.push(`${prefix}.required_for 必须包含 security_sensitive`);
    }

    if (typeof providerId !== "string" || !providerId) {
      errors.push(`${prefix}.provider 必填（不配置该能力时直接省略 capability）`);
    } else if (!(providerId in providers)) {
      errors.push(`${prefix}.provider 引用了不存在的 provider: ${providerId}`);
    } else if (isPlainObject(providers[providerId]) && providers[providerId].capability !== cap) {
      errors.push(
        `${prefix}.provider=${providerId} 的 capability 是 ${providers[providerId].capability}，与 ${cap} 不匹配`,
      );
    }
    for (const fb of fallback) {
      if (!(fb in providers)) {
        errors.push(`${prefix}.fallback 引用了不存在的 provider: ${fb}`);
      } else if (isPlainObject(providers[fb]) && providers[fb].capability !== cap) {
        errors.push(
          `${prefix}.fallback=${fb} 的 capability 是 ${providers[fb].capability}，与 ${cap} 不匹配`,
        );
      } else if (fb === providerId) {
        errors.push(`${prefix}.fallback 不能与 provider 相同: ${fb}`);
      }
    }
  }
  return errors;
}

function displayPath(target, root) {
  const rel = path.relative(root, target);
  if (!rel) return ".";
  if (!rel.startsWith("..") && !path.isAbsolute(rel)) return rel;
  return target;
}

function resolveConfigPath(raw, root) {
  if (path.isAbsolute(raw)) return raw;
  return path.resolve(root, raw);
}

function severityMapGet(mapping, key, fallbackValue) {
  const wanted = String(key).toLowerCase();
  for (const [k, v] of Object.entries(mapping || {})) {
    if (String(k).toLowerCase() === wanted) return String(v);
  }
  return fallbackValue;
}

function parseProviderOutput(provider, stdout, exitCode) {
  const outputType = provider.output;
  const successCodes = provider.success_exit_codes === undefined ? [0] : provider.success_exit_codes;
  const isSuccessExit = successCodes.includes(exitCode);

  const errorResult = (message) => ({
    status: "error",
    counts: {},
    severity_counts: {},
    error: message,
  });

  try {
    if (outputType === "exit-code") {
      return {
        status: isSuccessExit ? "pass" : "fail",
        counts: {},
        severity_counts: {},
      };
    }

    if (outputType === "eslint-json") {
      const data = JSON.parse(stdout);
      const items = Array.isArray(data) ? data : [data];
      let errors = 0;
      let warnings = 0;
      for (const item of items) {
        if (!isPlainObject(item)) throw new Error("eslint json 项必须是对象");
        errors += (Number(item.errorCount || 0) || 0) + (Number(item.fatalErrorCount || 0) || 0);
        warnings += Number(item.warningCount || 0) || 0;
      }
      const smap =
        isPlainObject(provider.severity_map) && Object.keys(provider.severity_map).length
          ? provider.severity_map
          : { error: "BLOCKER", warning: "MAJOR" };
      const severityCounts = {};
      if (errors) {
        const sev = severityMapGet(smap, "error", "BLOCKER");
        severityCounts[sev] = (severityCounts[sev] || 0) + errors;
      }
      if (warnings) {
        const sev = severityMapGet(smap, "warning", "MAJOR");
        severityCounts[sev] = (severityCounts[sev] || 0) + warnings;
      }
      const status = errors > 0 || !isSuccessExit ? "fail" : "pass";
      return {
        status,
        counts: { errors, warnings },
        severity_counts: severityCounts,
      };
    }

    if (outputType === "tsc-text") {
      const errors = (stdout.match(/error TS\d+/g) || []).length;
      const smap =
        isPlainObject(provider.severity_map) && Object.keys(provider.severity_map).length
          ? provider.severity_map
          : { error: "BLOCKER" };
      const severityCounts = {};
      if (errors) {
        const sev = severityMapGet(smap, "error", "BLOCKER");
        severityCounts[sev] = errors;
      }
      const status = errors > 0 || !isSuccessExit ? "fail" : "pass";
      return { status, counts: { errors }, severity_counts: severityCounts };
    }

    if (outputType === "semgrep-json") {
      const data = JSON.parse(stdout);
      if (!isPlainObject(data)) throw new Error("semgrep json 根必须是对象");
      const results = data.results === undefined ? [] : data.results;
      const toolErrors = data.errors === undefined ? [] : data.errors;
      if (!Array.isArray(results) || !Array.isArray(toolErrors)) {
        throw new Error("semgrep results/errors 必须是数组");
      }
      const smap =
        isPlainObject(provider.severity_map) && Object.keys(provider.severity_map).length
          ? provider.severity_map
          : { ERROR: "BLOCKER", WARNING: "MAJOR", INFO: "MINOR" };
      const severityCounts = {};
      for (const result of results) {
        const extra = isPlainObject(result) && isPlainObject(result.extra) ? result.extra : {};
        const rawSev = String(extra.severity || "").toUpperCase() || "MAJOR";
        const mapped = severityMapGet(
          smap,
          rawSev,
          SEVERITIES.includes(rawSev) ? rawSev : "MAJOR",
        );
        severityCounts[mapped] = (severityCounts[mapped] || 0) + 1;
      }
      const findings = results.length;
      const errorCount = toolErrors.length;
      const status = findings > 0 || errorCount > 0 || !isSuccessExit ? "fail" : "pass";
      return {
        status,
        counts: { findings, errors: errorCount },
        severity_counts: severityCounts,
      };
    }

    if (outputType === "json") {
      const data = JSON.parse(stdout);
      const parse = provider.parse;
      const counts = {};
      for (const [key, rawPath] of Object.entries(parse)) {
        let value = data;
        for (const part of String(rawPath).split(".")) {
          if (isPlainObject(value) && Object.prototype.hasOwnProperty.call(value, part)) {
            value = value[part];
          } else if (Array.isArray(value) && /^\d+$/.test(part) && Number(part) < value.length) {
            value = value[Number(part)];
          } else {
            throw new Error(`parse 路径不存在: ${rawPath}`);
          }
        }
        if (Array.isArray(value)) {
          counts[key] = value.length;
        } else if (isInt(value)) {
          counts[key] = value;
        } else {
          throw new Error(`parse 路径不是计数或数组: ${rawPath}`);
        }
      }
      const status =
        (counts.errors || 0) > 0 || (counts.findings || 0) > 0 || !isSuccessExit ? "fail" : "pass";
      return { status, counts, severity_counts: {} };
    }

    return errorResult(`不支持的 output: ${outputType}`);
  } catch (error) {
    return errorResult(`provider 输出解析失败: ${error.message}`);
  }
}

const MAX_OUTPUT_BYTES = 64 * 1024 * 1024;

function runShellCommand(command, root, timeoutSec) {
  return new Promise((resolve) => {
    const stdoutChunks = [];
    const stderrChunks = [];
    let stdoutBytes = 0;
    let stderrBytes = 0;
    let timedOut = false;
    let settled = false;
    let timer = null;
    let hardStop = null;
    const finish = (payload) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      if (hardStop) clearTimeout(hardStop);
      resolve({
        stdout: Buffer.concat(stdoutChunks).toString("utf8"),
        stderr: Buffer.concat(stderrChunks).toString("utf8"),
        ...payload,
      });
    };
    const collect = (chunks, currentBytes, chunk) => {
      if (currentBytes >= MAX_OUTPUT_BYTES) return currentBytes;
      const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
      const remaining = MAX_OUTPUT_BYTES - currentBytes;
      const part = buf.length > remaining ? buf.subarray(0, remaining) : buf;
      chunks.push(part);
      return currentBytes + part.length;
    };
    const killTree = (child) => {
      if (process.platform !== "win32" && child.pid) {
        try {
          process.kill(-child.pid, "SIGKILL");
          return;
        } catch {}
      }
      try {
        child.kill("SIGKILL");
      } catch {}
    };
    let child;
    try {
      child = spawn(command, {
        shell: true,
        cwd: root,
        detached: process.platform !== "win32",
        stdio: ["ignore", "pipe", "pipe"],
        env: process.env,
      });
    } catch (error) {
      resolve({
        stdout: "",
        stderr: "",
        exit_code: 127,
        timed_out: false,
        spawn_error: error && error.message ? error.message : String(error),
      });
      return;
    }
    timer = setTimeout(() => {
      timedOut = true;
      killTree(child);
      hardStop = setTimeout(() => {
        if (child.stdout) child.stdout.destroy();
        if (child.stderr) child.stderr.destroy();
        finish({ exit_code: 124, timed_out: true, spawn_error: null });
      }, 5000);
    }, timeoutSec * 1000);
    if (child.stdout) {
      child.stdout.on("data", (chunk) => {
        stdoutBytes = collect(stdoutChunks, stdoutBytes, chunk);
      });
    }
    if (child.stderr) {
      child.stderr.on("data", (chunk) => {
        stderrBytes = collect(stderrChunks, stderrBytes, chunk);
      });
    }
    child.on("error", (error) => {
      finish({
        exit_code: 127,
        timed_out: false,
        spawn_error: error && error.message ? error.message : String(error),
      });
    });
    child.on("close", (code) => {
      if (timedOut) {
        finish({ exit_code: 124, timed_out: true, spawn_error: null });
      } else {
        finish({
          exit_code: code === null ? 127 : code,
          timed_out: false,
          spawn_error: null,
        });
      }
    });
  });
}

async function runDetect(provider, root) {
  const timeout = Math.min(Number(provider.timeout === undefined ? 300 : provider.timeout), 30);
  const result = await runShellCommand(provider.detect, root, timeout);
  if (result.timed_out) {
    return { ok: false, version: null, exit_code: 124, reason: "detect timeout" };
  }
  if (result.spawn_error) {
    return { ok: false, version: null, exit_code: 127, reason: result.spawn_error };
  }
  const code = result.exit_code;
  const combined = `${result.stdout || ""}\n${result.stderr || ""}`;
  let version = null;
  if (provider.version_regex) {
    try {
      const match = combined.match(new RegExp(provider.version_regex));
      if (match) {
        version = match[1] !== undefined ? match[1] : match[0];
      }
    } catch {
      version = null;
    }
  }
  return {
    ok: code === 0,
    version,
    exit_code: code,
    reason: code === 0 ? null : `detect exit ${code}`,
  };
}

async function resolveCapability(capability, config, root) {
  const capCfg = config.capabilities[capability];
  const providerIds = [capCfg.provider, ...(capCfg.fallback || [])];
  const tried = [];
  for (let index = 0; index < providerIds.length; index += 1) {
    const providerId = providerIds[index];
    const provider = config.providers[providerId];
    const detection = await runDetect(provider, root);
    tried.push({
      provider: providerId,
      detect_command: provider.detect,
      exit_code: detection.exit_code,
      ok: detection.ok,
      ...(detection.reason ? { reason: detection.reason } : {}),
    });
    if (detection.ok) {
      return {
        status: "resolved",
        capability,
        provider: providerId,
        version: detection.version,
        fallback_used: index > 0,
        detect_command: provider.detect,
        tried,
      };
    }
  }
  const capCfgProvider = capCfg.provider;
  const fallbacks = capCfg.fallback || [];
  let hint = `安装或绑定 ${capability} provider（当前 ${capCfgProvider}`;
  if (fallbacks.length) hint += `；fallback: ${fallbacks.join(", ")}`;
  hint += "），并更新 docs/spec/tools.json";
  if (capability === "security_scan") hint += "；安全敏感能力不可豁免";
  return { status: "missing", capability, tried, hint };
}

function cmdRuntime() {
  emit(runtimeInfo());
  return EXIT_PASS;
}

function cmdValidate(args, root) {
  const configPath = resolveConfigPath(args.config, root);
  const { config, errors: loadErrors } = loadConfig(configPath);
  let errors = loadErrors;
  if (!errors.length && config !== null) {
    errors = validateConfig(config);
  }
  const providers =
    isPlainObject(config) && isPlainObject(config.providers)
      ? Object.keys(config.providers).sort()
      : [];
  const capabilities =
    isPlainObject(config) && isPlainObject(config.capabilities)
      ? Object.keys(config.capabilities).sort()
      : [];
  emit({
    ok: errors.length === 0,
    config: configPath,
    capabilities,
    providers,
    errors,
    ...runtimeInfo(),
  });
  return errors.length === 0 ? EXIT_PASS : EXIT_BLOCKED;
}

async function cmdPreflight(args, root) {
  const configPath = resolveConfigPath(args.config, root);
  const { config, errors: loadErrors } = loadConfig(configPath);
  let errors = loadErrors;
  if (!errors.length && config !== null) {
    errors = validateConfig(config);
  }
  if (errors.length || config === null) {
    emit({ ok: false, level: args.level, errors });
    return EXIT_BLOCKED;
  }
  const summary = {
    ok: true,
    level: args.level,
    config: configPath,
    resolved: [],
    blocked: [],
    not_required: [],
    not_configured: [],
    ...runtimeInfo(),
  };
  for (const capability of CAPABILITIES) {
    const capCfg = config.capabilities[capability];
    if (!capCfg) {
      summary.not_configured.push({ capability });
      continue;
    }
    if (!capCfg.required_for.includes(args.level)) {
      summary.not_required.push({ capability });
      continue;
    }
    const result = await resolveCapability(capability, config, root);
    if (result.status === "resolved") {
      summary.resolved.push({
        capability,
        provider: result.provider,
        version: result.version,
        fallback_used: result.fallback_used,
      });
    } else {
      summary.blocked.push({
        capability,
        tried: result.tried,
        hint: result.hint,
      });
    }
  }
  summary.ok = summary.blocked.length === 0;
  emit(summary);
  return summary.ok ? EXIT_PASS : EXIT_BLOCKED;
}

async function cmdRun(args, root) {
  const configPath = resolveConfigPath(args.config, root);
  const { config, errors: loadErrors } = loadConfig(configPath);
  let errors = loadErrors;
  if (!errors.length && config !== null) {
    errors = validateConfig(config);
  }
  if (errors.length || config === null) {
    emit({ ok: false, capability: args.capability, status: "blocked", errors });
    return EXIT_BLOCKED;
  }
  const capability = args.capability;
  const capCfg = config.capabilities[capability];
  if (!capCfg) {
    emit({
      ok: false,
      capability,
      status: "blocked",
      errors: [`${capability} 未配置（docs/spec/tools.json 未绑定该能力）`],
    });
    return EXIT_BLOCKED;
  }
  const resolution = await resolveCapability(capability, config, root);
  if (resolution.status !== "resolved") {
    emit({ ok: false, capability, status: "blocked", resolution });
    return EXIT_BLOCKED;
  }

  const providerId = resolution.provider;
  const provider = config.providers[providerId];
  const evidenceDir = path.isAbsolute(args.evidenceDir)
    ? args.evidenceDir
    : path.resolve(root, args.evidenceDir);
  const rawDir = path.join(evidenceDir, "raw");
  fs.mkdirSync(rawDir, { recursive: true });
  const rawStdout = path.join(rawDir, `${capability}.stdout.log`);
  const rawStderr = path.join(rawDir, `${capability}.stderr.log`);
  const evidenceFile = path.join(evidenceDir, `${capability}.json`);

  const timeout = Number(provider.timeout === undefined ? 300 : provider.timeout);
  let status = "error";
  let counts = {};
  let severityCounts = {};
  let parseError = null;
  const result = await runShellCommand(provider.run, root, timeout);
  const stdout = result.stdout;
  const stderr = result.stderr;
  const toolExit = result.exit_code;
  if (result.timed_out) {
    parseError = `provider 执行超时（${timeout}s）`;
  } else if (result.spawn_error) {
    parseError = `provider 执行失败: ${result.spawn_error}`;
  }

  fs.writeFileSync(rawStdout, stdout, "utf8");
  fs.writeFileSync(rawStderr, stderr, "utf8");

  if (parseError === null) {
    const parsed = parseProviderOutput(provider, stdout, toolExit);
    status = parsed.status;
    counts = parsed.counts || {};
    severityCounts = parsed.severity_counts || {};
    parseError = parsed.error || null;
  } else {
    status = "error";
  }

  const evidence = {
    version: 1,
    capability,
    level: args.level,
    provider: providerId,
    version_number: resolution.version,
    detect_command: provider.detect,
    command: provider.run,
    fallback_used: resolution.fallback_used,
    exit_code: toolExit,
    status,
    counts,
    severity_counts: severityCounts,
    raw_log: displayPath(rawStdout, root),
    raw_stderr: displayPath(rawStderr, root),
    checked_at: new Date().toISOString(),
    ...runtimeInfo(),
    ...(parseError ? { parse_error: parseError } : {}),
  };
  fs.mkdirSync(path.dirname(evidenceFile), { recursive: true });
  fs.writeFileSync(evidenceFile, `${JSON.stringify(evidence, null, 2)}\n`, "utf8");

  const summary = {
    ok: status === "pass",
    capability,
    level: args.level,
    provider: providerId,
    version: resolution.version,
    fallback_used: resolution.fallback_used,
    status,
    exit_code: toolExit,
    counts,
    severity_counts: severityCounts,
    raw_log: displayPath(rawStdout, root),
    raw_stderr: displayPath(rawStderr, root),
    evidence_file: displayPath(evidenceFile, root),
    ...runtimeInfo(),
    ...(parseError ? { parse_error: parseError } : {}),
  };
  emit(summary);
  if (status === "pass") return EXIT_PASS;
  if (status === "fail") return EXIT_FINDINGS;
  return EXIT_TOOL_ERROR;
}

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      args.help = true;
      continue;
    }
    if (!arg.startsWith("--")) {
      args._.push(arg);
      continue;
    }
    const key = arg.slice(2);
    if (key.includes("=")) {
      const idx = key.indexOf("=");
      args[key.slice(0, idx)] = key.slice(idx + 1);
    } else {
      const value = argv[i + 1];
      const optionLike =
        value !== undefined &&
        (value.startsWith("--") ||
          (value.startsWith("-") && value !== "-" && !/^-\d*\.?\d+$/.test(value)));
      if (optionLike || value === undefined) {
        throw new Error(`选项 ${arg} 缺少值`);
      }
      args[key] = value;
      i += 1;
    }
  }
  return args;
}

function usage() {
  return `用法:
  toolchain runtime [--root <dir>]
  toolchain validate --config <docs/spec/tools.json> [--root <dir>]
  toolchain preflight --config <docs/spec/tools.json> --level <regular|complex|security_sensitive> [--root <dir>]
  toolchain run --config <docs/spec/tools.json> --level <...> --capability <lint|typecheck|code_review|security_scan> [--evidence-dir .workflow/evidence] [--root <dir>]`;
}

const COMMAND_ARGS = {
  runtime: ["root"],
  validate: ["config", "root"],
  preflight: ["config", "root", "level"],
  run: ["config", "root", "level", "capability", "evidence-dir"],
};

function assertAllowedArgs(args, allowed) {
  if (args._.length > 1) {
    throw new Error(`多余参数: ${args._.slice(1).join(" ")}`);
  }
  const allowedSet = new Set(allowed);
  for (const key of Object.keys(args)) {
    if (key === "_" || key === "help") continue;
    if (!allowedSet.has(key)) throw new Error(`未知选项: --${key}`);
  }
}

async function main(argv) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    process.stderr.write(`${error.message}\n${usage()}\n`);
    return EXIT_BLOCKED;
  }
  const command = args._[0];
  if (args.help || !command) {
    process.stdout.write(`${usage()}\n`);
    return args.help ? EXIT_PASS : EXIT_BLOCKED;
  }
  const allowedArgs = COMMAND_ARGS[command];
  if (allowedArgs) {
    try {
      assertAllowedArgs(args, allowedArgs);
    } catch (error) {
      process.stderr.write(`${error.message}\n${usage()}\n`);
      return EXIT_BLOCKED;
    }
  }
  const root = args.root ? path.resolve(args.root) : process.cwd();

  if (command === "runtime") {
    return cmdRuntime();
  }
  if (command === "validate") {
    if (!args.config) {
      process.stderr.write(`validate 缺少 --config\n${usage()}\n`);
      return EXIT_BLOCKED;
    }
    return cmdValidate(args, root);
  }
  if (command === "preflight") {
    if (!args.config || !args.level) {
      process.stderr.write(`preflight 缺少 --config/--level\n${usage()}\n`);
      return EXIT_BLOCKED;
    }
    if (!LEVELS.includes(args.level)) {
      process.stderr.write(`--level 必须是 ${LEVELS.join(" / ")}\n`);
      return EXIT_BLOCKED;
    }
    return cmdPreflight(args, root);
  }
  if (command === "run") {
    if (!args.config || !args.level || !args.capability) {
      process.stderr.write(`run 缺少 --config/--level/--capability\n${usage()}\n`);
      return EXIT_BLOCKED;
    }
    if (!LEVELS.includes(args.level)) {
      process.stderr.write(`--level 必须是 ${LEVELS.join(" / ")}\n`);
      return EXIT_BLOCKED;
    }
    if (!CAPABILITIES.includes(args.capability)) {
      process.stderr.write(`--capability 必须是 ${CAPABILITIES.join(" / ")}\n`);
      return EXIT_BLOCKED;
    }
    args.evidenceDir =
      args["evidence-dir"] === undefined ? ".workflow/evidence" : args["evidence-dir"];
    return cmdRun(args, root);
  }
  process.stderr.write(`未知命令: ${command}\n${usage()}\n`);
  return EXIT_BLOCKED;
}

try {
  process.exitCode = await main(process.argv.slice(2));
} catch (error) {
  process.stderr.write(`内部错误: ${error && error.stack ? error.stack : error}\n`);
  process.exitCode = EXIT_TOOL_ERROR;
}

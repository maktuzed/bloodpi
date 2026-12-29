// Capture Pi 1.12.0 reference built-in tool outcomes for the shared case matrix.
// Usage: node tests/tools/capture_reference.mjs [out.json]
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { pathToFileURL } from "node:url";

const REF = "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/index.js";
const tools = await import(pathToFileURL(REF).href);
const ROOT = "/tmp/bloodpi-tools-reference";
const OUT = process.argv[2] || "tests/tools/golden/tools_golden.json";
const cases = JSON.parse(fs.readFileSync("tests/tools/fixtures/cases.json", "utf8")).cases;

process.env.BLOODPI_TOOLS_ENV = "stage-marker";

// Pin ripgrep traversal order: the reference tool delegates ordering to ripgrep,
// whose parallel directory walk is nondeterministic. A --sort path shim keeps
// the captured oracle and the Blood invocation byte-comparable.
const realRg = "/run/current-system/sw/bin/rg";
const rgShimDir = "/tmp/bloodpi-tools-reference-bin";
fs.mkdirSync(rgShimDir, { recursive: true });
const rgShim = path.join(rgShimDir, "rg");
fs.writeFileSync(rgShim, "#!/bin/sh\nexec " + realRg + " --sort path \"$@\"\n", { mode: 0o755 });
process.env.PATH = rgShimDir + ":" + process.env.PATH;

function chmodWritable(target) {
  let st;
  try { st = fs.lstatSync(target); } catch { return; }
  if (st.isDirectory()) {
    for (const name of fs.readdirSync(target)) chmodWritable(path.join(target, name));
    try { fs.chmodSync(target, 0o700); } catch {}
  } else if (!st.isSymbolicLink()) {
    try { fs.chmodSync(target, 0o600); } catch {}
  }
}

function resetRoot() {
  if (fs.existsSync(ROOT)) {
    chmodWritable(ROOT);
    fs.rmSync(ROOT, { recursive: true, force: true });
  }
  fs.mkdirSync(ROOT, { recursive: true });
}

function ensureParent(file) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
}

function writeDescriptor(target, desc) {
  ensureParent(target);
  if (typeof desc === "string") {
    fs.writeFileSync(target, desc, "utf8");
  } else if (desc && typeof desc.b64 === "string") {
    fs.writeFileSync(target, Buffer.from(desc.b64, "base64"));
  } else if (desc && typeof desc.repeat === "string") {
    fs.writeFileSync(target, desc.repeat.repeat(desc.count), "utf8");
  } else {
    throw new Error(`bad file descriptor for ${target}`);
  }
}

function setupCase(c, caseRoot, ws) {
  fs.mkdirSync(ws, { recursive: true });
  for (const dir of c.dirs || []) fs.mkdirSync(path.join(ws, dir), { recursive: true });
  for (const [rel, desc] of Object.entries(c.files || {})) writeDescriptor(path.resolve(ws, rel), desc);
  for (const [linkRel, target] of Object.entries(c.symlinks || {})) {
    const linkPath = path.resolve(ws, linkRel);
    ensureParent(linkPath);
    fs.symlinkSync(target, linkPath);
  }
  for (const [rel, mode] of Object.entries(c.chmod || {})) fs.chmodSync(path.resolve(ws, rel), mode);
}

function sha256File(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

function snapshotTree(root) {
  const out = {};
  function walk(dir, rel) {
    const entries = fs.readdirSync(dir).sort();
    for (const name of entries) {
      const full = path.join(dir, name);
      const r = rel ? `${rel}/${name}` : name;
      const st = fs.lstatSync(full);
      if (st.isSymbolicLink()) {
        out[r] = { kind: "symlink", target: fs.readlinkSync(full) };
      } else if (st.isDirectory()) {
        out[r] = { kind: "dir", mode: (st.mode & 0o777).toString(8) };
        walk(full, r);
      } else if (st.isFile()) {
        let digest = null;
        try { digest = sha256File(full); } catch {}
        out[r] = {
          kind: "file",
          mode: (st.mode & 0o777).toString(8),
          size: st.size,
          sha256: digest,
        };
      } else {
        out[r] = { kind: "other", mode: (st.mode & 0o777).toString(8) };
      }
    }
  }
  walk(root, "");
  return out;
}

function cloneJson(value) {
  if (value === undefined) return null;
  return JSON.parse(JSON.stringify(value));
}

const definitions = {
  read: tools.createReadToolDefinition(ROOT),
  bash: tools.createBashToolDefinition(ROOT, { exposeSessionEnvironment: false }),
  edit: tools.createEditToolDefinition(ROOT),
  write: tools.createWriteToolDefinition(ROOT),
  grep: tools.createGrepToolDefinition(ROOT),
  find: tools.createFindToolDefinition(ROOT),
  ls: tools.createLsToolDefinition(ROOT),
};

function errorResult(err) {
  const message = err instanceof Error ? err.message : String(err);
  return {
    content: [{ type: "text", text: message }],
    details: {},
    isError: true,
    structuredContent: null,
  };
}

const golden = [];
resetRoot();
for (const c of cases) {
  const caseRoot = path.join(ROOT, c.name);
  const ws = path.join(caseRoot, "ws");
  fs.rmSync(caseRoot, { recursive: true, force: true });
  setupCase(c, caseRoot, ws);
  const cwd = path.resolve(ws, c.cwd || ".");
  const def = definitions[c.tool];
  if (!def) throw new Error(`unknown tool ${c.tool}`);
  let controller;
  let timer;
  let signal;
  if (c.abort_after_ms !== undefined) {
    controller = new AbortController();
    signal = controller.signal;
    timer = setTimeout(() => controller.abort(), c.abort_after_ms);
  }
  let result;
  try {
    result = await def.execute("call", c.input, signal, undefined, { cwd });
    result = {
      content: cloneJson(result.content),
      details: cloneJson(result.details),
      isError: result.isError === true,
      structuredContent: cloneJson(result.structuredContent),
    };
  } catch (err) {
    result = errorResult(err);
  } finally {
    if (timer) clearTimeout(timer);
  }
  if (c.wait_after_ms) await new Promise((resolve) => setTimeout(resolve, c.wait_after_ms));
  const artifacts = {};
  const structured = result.structuredContent;
  const fullOutputPath =
    result.details && typeof result.details === "object" && typeof result.details.fullOutputPath === "string"
      ? result.details.fullOutputPath
      : structured && typeof structured.full_output_path === "string"
        ? structured.full_output_path
        : null;
  if (fullOutputPath) {
    const p = fullOutputPath;
    if (fs.existsSync(p)) {
      const st = fs.statSync(p);
      artifacts.fullOutput = {
        exists: true,
        mode: (st.mode & 0o777).toString(8),
        size: st.size,
        sha256: sha256File(p),
      };
    } else {
      artifacts.fullOutput = { exists: false };
    }
  }
  golden.push({
    name: c.name,
    tool: c.tool,
    result,
    artifacts,
    state: snapshotTree(caseRoot),
  });
  console.log(c.name);
}
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({ cases: golden }, null, 2) + "\n", "utf8");
resetRoot();
console.log(`wrote ${golden.length} cases to ${OUT}`);

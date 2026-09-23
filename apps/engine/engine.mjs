#!/usr/bin/env node
/**
 * Brand Engine — local HTTP server and Claude runner.
 *
 * The studio's client process as a navigable local browser app: the project
 * folder is the database, Claude Code skills are the engine, this server is the
 * window. No dependencies, Node >= 20, 127.0.0.1 only.
 *
 *   node apps/engine/engine.mjs [--port 4321] [--root ~/dev/clients] [--stages <path>]
 *
 * See apps/engine/SPEC.md for the contract.
 */

import http from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { spawn, execFile } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { fileURLToPath } from 'node:url';

// ---------------------------------------------------------------------------
// Paths and configuration
// ---------------------------------------------------------------------------

const ENGINE_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(ENGINE_DIR, '..', '..');
const SKILLS_DIR = path.join(REPO_ROOT, 'skills');
const SCAFFOLD_SH = path.join(SKILLS_DIR, 'new-brand-project', 'scripts', 'scaffold.sh');
const UI_DIR = path.join(ENGINE_DIR, 'ui');

// project.json schema 2 (docs/folder-spec.md): phases -> { status, steps: { id: status }, gate }.
const PHASE_STATUSES = new Set(['todo', 'active', 'review', 'approved', 'skipped']);
const STEP_STATUSES = new Set(['todo', 'active', 'review', 'done', 'skipped']);
const PHASE_IDS = ['discovery', 'immersion', 'exploration', 'direction', 'system', 'expression', 'handover'];
const WEBSITE_STACKS = new Set(['nextjs', 'framer', 'webflow', 'custom', 'none']);
const V1_NOTE = 'v1 — migrate';
const DEFAULT_TIMEOUT_MIN = 30;
const MAX_EVENTS_PER_RUN = 5000;
const MAX_RAW_LINE = 2000;
const MAX_BODY = 25 * 1024 * 1024;
const MAX_UPLOAD_BODY = 80 * 1024 * 1024;
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_TEXT_BYTES = 8 * 1024 * 1024;
const FINISHED_RUNS_KEPT = 20;

function expandTilde(p) {
  if (typeof p !== 'string' || p.length === 0) return p;
  if (p === '~') return os.homedir();
  if (p.startsWith('~/')) return path.join(os.homedir(), p.slice(2));
  return p;
}

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') { out.help = true; continue; }
    if (a.startsWith('--')) {
      const eq = a.indexOf('=');
      if (eq > -1) out[a.slice(2, eq)] = a.slice(eq + 1);
      else if (i + 1 < argv.length && !argv[i + 1].startsWith('--')) out[a.slice(2)] = argv[++i];
      else out[a.slice(2)] = true;
      continue;
    }
    out._.push(a);
  }
  return out;
}

const ARGS = parseArgs(process.argv.slice(2));

if (ARGS.help) {
  process.stdout.write(`Brand Engine

  node apps/engine/engine.mjs [options]

  --port <n>      port to listen on (default 4321, env BRAND_ENGINE_PORT)
  --root <dir>    projects root (default ~/dev/clients, env BRAND_ENGINE_ROOT)
  --stages <file> phase/step definitions (default apps/engine/stages.json)
  --help          this text
`);
  process.exit(0);
}

const PORT = Number(ARGS.port || process.env.BRAND_ENGINE_PORT || 4321);
const ROOT = path.resolve(expandTilde(ARGS.root || process.env.BRAND_ENGINE_ROOT || path.join(os.homedir(), 'dev', 'clients')));
const STAGES_PATH = path.resolve(expandTilde(typeof ARGS.stages === 'string' ? ARGS.stages : path.join(ENGINE_DIR, 'stages.json')));

if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
  console.error(`Invalid port: ${ARGS.port}`);
  process.exit(1);
}

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------

class HttpError extends Error {
  constructor(status, message, extra) {
    super(message);
    this.status = status;
    this.extra = extra || null;
  }
}

const bad = (msg, extra) => new HttpError(400, msg, extra);

function sendJson(res, status, body) {
  const payload = Buffer.from(JSON.stringify(body, null, 2) + '\n', 'utf8');
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': payload.length,
    'Cache-Control': 'no-store',
  });
  res.end(payload);
}

function sendText(res, status, text, type = 'text/plain; charset=utf-8') {
  const payload = Buffer.from(text, 'utf8');
  res.writeHead(status, { 'Content-Type': type, 'Content-Length': payload.length, 'Cache-Control': 'no-store' });
  res.end(payload);
}

function nowIso() { return new Date().toISOString(); }
function today() { return new Date().toISOString().slice(0, 10); }

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jsonl': 'application/x-ndjson; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.csv': 'text/csv; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.ico': 'image/x-icon',
  '.pdf': 'application/pdf',
  '.zip': 'application/zip',
  '.mp4': 'video/mp4',
  '.mov': 'video/quicktime',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.tsx': 'text/plain; charset=utf-8',
  '.ts': 'text/plain; charset=utf-8',
  '.py': 'text/plain; charset=utf-8',
  '.sh': 'text/plain; charset=utf-8',
};

function mimeFor(p) {
  return MIME[path.extname(p).toLowerCase()] || 'application/octet-stream';
}

function readBody(req, limit = MAX_BODY) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    let stopped = false;
    req.on('data', (c) => {
      if (stopped) return;
      size += c.length;
      if (size > limit) {
        stopped = true;
        reject(new HttpError(413, `Request body larger than ${Math.round(limit / (1024 * 1024))} MB`));
        req.destroy();
        return;
      }
      chunks.push(c);
    });
    req.on('end', () => { if (!stopped) resolve(Buffer.concat(chunks)); });
    req.on('error', (err) => { if (!stopped) reject(new HttpError(400, `Could not read request body: ${err.message}`)); });
  });
}

async function readJsonBody(req, limit = MAX_BODY) {
  const buf = await readBody(req, limit);
  if (buf.length === 0) return {};
  let parsed;
  try { parsed = JSON.parse(buf.toString('utf8')); } catch { throw bad('Invalid JSON body'); }
  if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) throw bad('JSON body must be an object');
  return parsed;
}

// ---------------------------------------------------------------------------
// Path safety
// ---------------------------------------------------------------------------

/** Resolve `rel` inside `baseDir`, following symlinks; throws 400 when it escapes. */
function resolveInside(baseDir, rel, label = 'path') {
  if (typeof rel !== 'string' || rel.trim() === '') throw bad(`${label} is required`);
  if (rel.includes('\0')) throw bad(`${label} contains an invalid character`);
  const base = realOrSelf(baseDir);
  const target = path.resolve(baseDir, rel);

  // Walk up to the closest existing ancestor so symlinked parents cannot escape.
  const missing = [];
  let probe = target;
  while (!fs.existsSync(probe)) {
    const parent = path.dirname(probe);
    if (parent === probe) break;
    missing.unshift(path.basename(probe));
    probe = parent;
  }
  const resolved = path.join(realOrSelf(probe), ...missing);
  if (resolved !== base && !resolved.startsWith(base + path.sep)) {
    throw bad(`${label} escapes the project folder`);
  }
  return resolved;
}

function realOrSelf(p) {
  try { return fs.realpathSync(p); } catch { return path.resolve(p); }
}

function validSlug(slug) {
  return typeof slug === 'string' && /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(slug) && !slug.includes('..');
}

function slugify(name) {
  const folded = String(name == null ? '' : name)
    .replace(/[ä]/g, 'ae').replace(/[ö]/g, 'oe').replace(/[ü]/g, 'ue')
    .replace(/[Ä]/g, 'ae').replace(/[Ö]/g, 'oe').replace(/[Ü]/g, 'ue')
    .replace(/ß/g, 'ss').replace(/[æ]/g, 'ae').replace(/[ø]/g, 'oe').replace(/[å]/g, 'aa')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  return folded.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 64);
}

// ---------------------------------------------------------------------------
// Stages
// ---------------------------------------------------------------------------

let stagesCache = { mtimeMs: -1, def: null };

/**
 * stages.json: `{ schema: 2, phases: [{ id, title, summary, gate, pseudo?, steps: [step] }] }`.
 * Step ids are unique across all phases, so a step can be addressed by its id alone.
 */
function loadStages() {
  let stat;
  try { stat = fs.statSync(STAGES_PATH); } catch {
    throw new HttpError(500, `stages file not found: ${STAGES_PATH}`);
  }
  if (stagesCache.def && stagesCache.mtimeMs === stat.mtimeMs) return stagesCache.def;
  let parsed;
  try { parsed = JSON.parse(fs.readFileSync(STAGES_PATH, 'utf8')); } catch (err) {
    throw new HttpError(500, `stages file is not valid JSON (${STAGES_PATH}): ${err.message}`);
  }
  const phases = Array.isArray(parsed?.phases) ? parsed.phases : null;
  if (!phases) throw new HttpError(500, 'stages file must be an object with a "phases" array');
  const seen = new Set();
  for (const p of phases) {
    if (!p || typeof p.id !== 'string') throw new HttpError(500, 'every phase needs a string id');
    if (!Array.isArray(p.steps)) throw new HttpError(500, `phase "${p.id}" needs a steps array`);
    for (const s of p.steps) {
      if (!s || typeof s.id !== 'string') throw new HttpError(500, `every step in phase "${p.id}" needs a string id`);
      if (seen.has(s.id)) throw new HttpError(500, `step id "${s.id}" is used twice; step ids must be unique across phases`);
      seen.add(s.id);
    }
  }
  stagesCache = { mtimeMs: stat.mtimeMs, def: parsed };
  return parsed;
}

/** The real phases (not the pseudo "protocol" view), in order. */
function phaseIds() {
  try {
    const ids = loadStages().phases.filter((p) => !p.pseudo).map((p) => p.id);
    return ids.length ? ids : PHASE_IDS;
  } catch { return PHASE_IDS; }
}

/** Every step as { phase, step }, in order. */
function allSteps(def) {
  const out = [];
  for (const p of def.phases) for (const s of p.steps) out.push({ phase: p, step: s });
  return out;
}

function findStep(def, stepId, phaseId) {
  return allSteps(def).find((x) => x.step.id === stepId && (!phaseId || x.phase.id === phaseId)) || null;
}

function stageFilePaths(def) {
  const out = [];
  for (const { step: s } of allSteps(def)) {
    if (typeof s.output === 'string' && s.output) out.push(s.output);
    for (const n of Array.isArray(s.needs) ? s.needs : []) if (typeof n === 'string' && n) out.push(n);
    for (const f of Array.isArray(s.files) ? s.files : []) if (typeof f === 'string' && f) out.push(f);
  }
  return [...new Set(out)];
}

// ---------------------------------------------------------------------------
// project.json (schema 2; v1 is listed read-only)
// ---------------------------------------------------------------------------

function projectDirFor(slug) {
  if (!validSlug(slug)) throw bad('Invalid project slug');
  const dir = path.join(ROOT, slug);
  let stat;
  try { stat = fs.statSync(dir); } catch { throw new HttpError(404, `No project "${slug}"`); }
  if (!stat.isDirectory()) throw new HttpError(404, `No project "${slug}"`);
  return dir;
}

const isObj = (v) => !!v && typeof v === 'object' && !Array.isArray(v);

/** v1 = the old `stages` layout without schema 2 / `phases`. Read-only in the app. */
function isV1(project) {
  if (!isObj(project)) return false;
  if (project.schema === 2 || isObj(project.phases)) return false;
  return 'stages' in project;
}

function emptyPhase() { return { status: 'todo', steps: {}, gate: null }; }

function defaultProject(name, slug) {
  const phases = {};
  for (const id of phaseIds()) phases[id] = emptyPhase();
  return {
    schema: 2,
    name: name || slug,
    slug,
    created: today(),
    studio: 'smalltribe',
    client: { name: '', contacts: [], signoff: '' },
    modules: [],
    stack: { website: null, product: null },
    links: { notion: '', figma: '', repo: '', website: '', guide: '', drive: '' },
    phases,
  };
}

function readProjectJson(dir) {
  try {
    const parsed = JSON.parse(fs.readFileSync(path.join(dir, 'project.json'), 'utf8'));
    if (isObj(parsed)) return parsed;
    return null;
  } catch { return null; }
}

function writeProjectJson(dir, project) {
  const file = path.join(dir, 'project.json');
  const tmp = `${file}.tmp-${process.pid}`;
  fs.writeFileSync(tmp, JSON.stringify(project, null, 2) + '\n', 'utf8');
  fs.renameSync(tmp, file);
  return project;
}

/**
 * Read project.json, filling in anything schema 2 needs; never deletes unknown keys.
 * A v1 file is returned untouched (read-only). A missing file is written as schema 2.
 */
function ensureProjectJson(dir, name, slug) {
  const existing = readProjectJson(dir);
  const base = defaultProject(name, slug);
  if (!existing) return writeProjectJson(dir, base);
  if (isV1(existing)) return existing;

  let changed = false;
  const project = existing;
  if (project.schema !== 2) { project.schema = 2; changed = true; }
  if (typeof project.name !== 'string' || !project.name) { project.name = base.name; changed = true; }
  // The folder name is the authoritative slug: it is what the API routes use.
  if (project.slug !== slug) { project.slug = slug; changed = true; }
  if (typeof project.created !== 'string' || !project.created) { project.created = base.created; changed = true; }
  if (typeof project.studio !== 'string' || !project.studio) { project.studio = 'smalltribe'; changed = true; }
  for (const key of ['client', 'stack', 'links']) {
    if (!isObj(project[key])) { project[key] = base[key]; changed = true; }
    else for (const [k, v] of Object.entries(base[key])) if (!(k in project[key])) { project[key][k] = v; changed = true; }
  }
  if (!Array.isArray(project.modules)) { project.modules = []; changed = true; }
  if (!isObj(project.phases)) { project.phases = {}; changed = true; }
  for (const id of Object.keys(base.phases)) {
    const ph = project.phases[id];
    if (!isObj(ph)) { project.phases[id] = emptyPhase(); changed = true; continue; }
    if (!PHASE_STATUSES.has(ph.status)) { ph.status = 'todo'; changed = true; }
    if (!isObj(ph.steps)) { ph.steps = {}; changed = true; }
    if (!('gate' in ph)) { ph.gate = null; changed = true; }
  }
  if (changed) writeProjectJson(dir, project);
  return project;
}

function projectFor(dir, slug) {
  return ensureProjectJson(dir, readProjectJson(dir)?.name || slug, slug);
}

function assertV2(project) {
  if (isV1(project)) {
    throw new HttpError(409, `This project.json uses the v1 "stages" layout (${V1_NOTE}). Migrate the folder to spec v2 (docs/folder-spec.md, Migration from v1) first.`, { legacy: 'v1' });
  }
}

function stepStatusOf(project, phaseId, stepId) {
  const v = project?.phases?.[phaseId]?.steps?.[stepId];
  return STEP_STATUSES.has(v) ? v : 'todo';
}

/** Set one step's status; a phase still at `todo` becomes `active` once work starts on it. */
function setStepStatus(dir, slug, phaseId, stepId, status) {
  const project = projectFor(dir, slug);
  assertV2(project);
  if (!isObj(project.phases)) project.phases = {};
  if (!isObj(project.phases[phaseId])) project.phases[phaseId] = emptyPhase();
  const ph = project.phases[phaseId];
  if (!isObj(ph.steps)) ph.steps = {};
  ph.steps[stepId] = status;
  if ((status === 'active' || status === 'review') && (ph.status === 'todo' || !PHASE_STATUSES.has(ph.status))) ph.status = 'active';
  project.updated = nowIso();
  writeProjectJson(dir, project);
  return project;
}

/** Listing shape: { id: { status, steps: { id: status }, gate } } for v2; null for v1. */
function phaseMap(project) {
  if (!isObj(project?.phases)) return null;
  const out = {};
  for (const [id, ph] of Object.entries(project.phases)) {
    if (!isObj(ph)) { out[id] = { status: 'todo', steps: {}, gate: null }; continue; }
    const steps = {};
    for (const [sid, sv] of Object.entries(isObj(ph.steps) ? ph.steps : {})) steps[sid] = STEP_STATUSES.has(sv) ? sv : 'todo';
    out[id] = { status: PHASE_STATUSES.has(ph.status) ? ph.status : 'todo', steps, gate: ph.gate ?? null };
  }
  return out;
}

/** v1 statuses, read-only, for the listing. */
function v1StageMap(project) {
  const out = {};
  for (const [id, val] of Object.entries(isObj(project?.stages) ? project.stages : {})) {
    out[id] = isObj(val) && typeof val.status === 'string' ? val.status : 'todo';
  }
  return out;
}

function projectSummary(project, slug, dir) {
  const legacy = isV1(project);
  const out = {
    name: typeof project.name === 'string' && project.name ? project.name : slug,
    slug,
    path: dir,
    created: project.created || null,
    schema: legacy ? 1 : 2,
    legacy: legacy ? 'v1' : null,
  };
  if (legacy) { out.note = V1_NOTE; out.stages = v1StageMap(project); }
  else { out.stack = isObj(project.stack) ? project.stack : null; out.phases = phaseMap(project) || {}; }
  return out;
}

function listProjects() {
  let entries = [];
  try { entries = fs.readdirSync(ROOT, { withFileTypes: true }); } catch { return []; }
  const out = [];
  for (const e of entries) {
    if (!e.isDirectory() && !e.isSymbolicLink()) continue;
    if (e.name.startsWith('.')) continue;
    const dir = path.join(ROOT, e.name);
    try {
      if (!fs.statSync(dir).isDirectory()) continue;
      const project = readProjectJson(dir) || defaultProject(e.name, e.name);
      out.push(projectSummary(project, e.name, dir));
    } catch (err) {
      // One broken folder never takes the listing down.
      out.push({ name: e.name, slug: e.name, path: dir, created: null, schema: null, legacy: null, error: err.message });
    }
  }
  out.sort((a, b) => a.name.localeCompare(b.name));
  return out;
}

function countPlaceholders(file) {
  try {
    const buf = fs.readFileSync(file);
    if (buf.includes(0)) return 0;
    const text = buf.toString('utf8');
    let count = 0;
    let i = 0;
    while ((i = text.indexOf('_[', i)) !== -1) { count++; i += 2; }
    return count;
  } catch { return 0; }
}

function fileInfo(dir, rel) {
  let abs;
  try { abs = resolveInside(dir, rel); } catch { return { exists: false, size: 0, placeholders: 0 }; }
  let stat;
  try { stat = fs.statSync(abs); } catch { return { exists: false, size: 0, placeholders: 0 }; }
  if (!stat.isFile()) return { exists: false, size: 0, placeholders: 0 };
  return { exists: true, size: stat.size, placeholders: countPlaceholders(abs) };
}

// ---------------------------------------------------------------------------
// Prompt templating
// ---------------------------------------------------------------------------

const NOT_GIVEN = '(not provided)';

function formatValue(value) {
  if (value == null) return '';
  if (Array.isArray(value)) return value.map((v) => String(v).trim()).filter(Boolean).join(', ');
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

function renderTemplate(template, context) {
  if (typeof template !== 'string') return '';
  return template.replace(/\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g, (_match, key) => {
    const raw = Object.prototype.hasOwnProperty.call(context, key) ? context[key] : undefined;
    const value = formatValue(raw).trim();
    return value === '' ? NOT_GIVEN : value;
  });
}

function buildContext(project, projectDir, inputs) {
  const ctx = Object.create(null);
  for (const [k, v] of Object.entries(inputs || {})) ctx[k] = v;
  ctx['project.name'] = project.name;
  ctx['project.slug'] = project.slug;
  ctx['skillsDir'] = SKILLS_DIR;
  ctx['projectDir'] = projectDir;
  ctx['repoRoot'] = REPO_ROOT;
  ctx['today'] = today();
  return ctx;
}

// ---------------------------------------------------------------------------
// Runs
// ---------------------------------------------------------------------------

/** runId -> run */
const runs = new Map();
/** slug -> runId */
const activeByProject = new Map();

function pruneRuns() {
  const finished = [...runs.values()].filter((r) => r.done).sort((a, b) => a.endedAt - b.endedAt);
  while (finished.length > FINISHED_RUNS_KEPT) {
    const r = finished.shift();
    runs.delete(r.id);
  }
}

function emit(run, event) {
  const ev = { seq: run.seq++, ...event };
  run.events.push(ev);
  if (run.events.length > MAX_EVENTS_PER_RUN) {
    run.events.splice(0, run.events.length - MAX_EVENTS_PER_RUN);
    run.dropped = true;
  }
  const data = `data: ${JSON.stringify(ev)}\n\n`;
  for (const res of run.subscribers) {
    try { res.write(data); } catch { run.subscribers.delete(res); }
  }
  return ev;
}

function summarizeInput(input) {
  let text;
  try { text = typeof input === 'string' ? input : JSON.stringify(input); } catch { text = String(input); }
  if (text == null) text = '';
  text = text.replace(/\s+/g, ' ').trim();
  return text.length > 120 ? `${text.slice(0, 120)}…` : text;
}

function forwardRaw(run, line) {
  const text = line.length > MAX_RAW_LINE ? `${line.slice(0, MAX_RAW_LINE)}…` : line;
  emit(run, { type: 'raw', line: text });
}

function handleEvent(run, event, line) {
  const type = event && typeof event === 'object' ? event.type : null;

  if (type === 'assistant' || type === 'user') {
    const content = event.message?.content ?? event.content;
    let mapped = false;
    if (typeof content === 'string' && content.trim()) {
      emit(run, { type: 'assistant', text: content });
      mapped = true;
    } else if (Array.isArray(content)) {
      for (const block of content) {
        if (!block || typeof block !== 'object') continue;
        if (block.type === 'text' && typeof block.text === 'string' && block.text.trim()) {
          emit(run, { type: 'assistant', text: block.text });
          mapped = true;
        } else if (block.type === 'tool_use' || block.type === 'server_tool_use') {
          emit(run, { type: 'tool', name: typeof block.name === 'string' ? block.name : 'tool', summary: summarizeInput(block.input) });
          mapped = true;
        }
      }
    }
    if (mapped) return;
    forwardRaw(run, line);
    return;
  }

  if (type === 'result') {
    // Kept; the single authoritative result event is emitted when the process exits.
    run.result = event;
    return;
  }

  forwardRaw(run, line);
}

function handleLine(run, line) {
  if (!line || !line.trim()) return;
  try { run.logStream?.write(`${line}\n`); } catch { /* logging must never break a run */ }
  let event;
  try { event = JSON.parse(line); } catch {
    forwardRaw(run, line);
    return;
  }
  try { handleEvent(run, event, line); } catch (err) {
    emit(run, { type: 'error', message: `Failed to map event: ${err.message}` });
  }
}

function appendRunsLog(run, exit, seconds) {
  try {
    fs.mkdirSync(path.join(run.projectDir, '.engine'), { recursive: true });
    fs.appendFileSync(
      path.join(run.projectDir, '.engine', 'runs.log'),
      `${nowIso()}  ${run.phase.id}/${run.stage.id}  ${run.action.id}  ${exit}  ${seconds}\n`,
      'utf8',
    );
  } catch (err) {
    log(`warn: could not write runs.log: ${err.message}`);
  }
}

function finishRun(run, code, signal) {
  if (run.done) return;
  run.done = true;
  run.endedAt = Date.now();
  if (run.timer) clearTimeout(run.timer);
  if (run.killTimer) clearTimeout(run.killTimer);

  const seconds = Math.round((run.endedAt - run.startedAt) / 100) / 10;
  const resultEvent = run.result;
  const resultIsError = resultEvent
    ? resultEvent.is_error === true || (typeof resultEvent.subtype === 'string' && resultEvent.subtype !== 'success')
    : false;
  const ok = code === 0 && !run.timedOut && !run.spawnError && !resultIsError;

  const output = run.outputRel;
  const outputExists = output ? fileInfo(run.projectDir, output).exists : true;
  // Success with the file written -> review; anything else puts the step back where it was.
  const status = ok && outputExists ? 'review' : run.prevStatus;

  let message = null;
  if (!ok) {
    if (run.timedOut) message = `Timed out after ${run.timeoutMin} minutes and was killed.`;
    else if (run.spawnError) message = run.spawnError;
    else if (run.stderr.trim()) message = run.stderr.trim().slice(-2000);
    else if (resultIsError && typeof resultEvent?.result === 'string') message = resultEvent.result.slice(-2000);
    else message = `claude exited with code ${code}${signal ? ` (signal ${signal})` : ''}`;
  } else if (output && !outputExists) {
    message = `Run finished but ${output} was not written.`;
  }
  if (message) emit(run, { type: 'error', message });

  emit(run, {
    type: 'result',
    ok: ok && outputExists,
    seconds,
    exit: code === null || code === undefined ? null : code,
    signal: signal || null,
    status,
    output,
    outputExists,
    error: message,
  });

  try { setStepStatus(run.projectDir, run.slug, run.phase.id, run.stage.id, status); } catch (err) {
    log(`warn: could not update project.json: ${err.message}`);
  }
  appendRunsLog(run, code === null || code === undefined ? `sig:${signal || 'unknown'}` : code, seconds);

  try { run.logStream?.end(); } catch { /* ignore */ }
  run.logStream = null;
  run.child = null;
  if (activeByProject.get(run.slug) === run.id) activeByProject.delete(run.slug);

  for (const res of [...run.subscribers]) {
    try { res.write(': end\n\n'); res.end(); } catch { /* ignore */ }
  }
  run.subscribers.clear();
  pruneRuns();
  log(`run ${run.id} ${run.slug}/${run.phase.id}/${run.stage.id}/${run.action.id} finished exit=${code} ok=${ok && outputExists} ${seconds}s`);
}

function startRun({ slug, projectDir, project, phase, stage, action, inputs }) {
  const runId = randomUUID();
  const timeoutMin = Number(action.timeoutMin) > 0 ? Number(action.timeoutMin) : DEFAULT_TIMEOUT_MIN;
  const context = buildContext(project, projectDir, inputs);
  const prompt = renderTemplate(action.prompt, context);
  // The file this run has to produce: the action's own output when it declares one
  // (a stage can have several actions writing different files), else the stage output.
  const outputTemplate = typeof action.output === 'string' && action.output
    ? action.output
    : (typeof stage.output === 'string' && stage.output ? stage.output : '');
  const outputRel = outputTemplate ? renderTemplate(outputTemplate, context) : null;

  const run = {
    id: runId,
    slug,
    projectDir,
    phase,
    stage,
    prevStatus: stepStatusOf(project, phase.id, stage.id),
    action,
    prompt,
    outputRel,
    timeoutMin,
    startedAt: Date.now(),
    endedAt: null,
    seq: 0,
    events: [],
    subscribers: new Set(),
    child: null,
    done: false,
    timedOut: false,
    spawnError: null,
    stderr: '',
    result: null,
    dropped: false,
    logStream: null,
  };
  runs.set(runId, run);
  activeByProject.set(slug, runId);

  const engineDir = path.join(projectDir, '.engine');
  try {
    fs.mkdirSync(engineDir, { recursive: true });
    run.logStream = fs.createWriteStream(path.join(engineDir, 'last-run.jsonl'), { flags: 'w' });
    run.logStream.on('error', (err) => log(`warn: last-run.jsonl: ${err.message}`));
    run.logStream.write(`${JSON.stringify({
      type: 'engine_run',
      runId,
      project: slug,
      phase: phase.id,
      step: stage.id,
      action: action.id,
      started: nowIso(),
      cwd: projectDir,
      inputs: inputs || {},
      prompt,
    })}\n`);
  } catch (err) {
    log(`warn: could not open last-run.jsonl: ${err.message}`);
  }

  try { setStepStatus(projectDir, slug, phase.id, stage.id, 'active'); } catch (err) {
    log(`warn: could not set step active: ${err.message}`);
  }

  emit(run, { type: 'start', runId, phase: phase.id, stage: stage.id, action: action.id, prompt, cwd: projectDir, timeoutMin });

  const argv = ['-p', prompt, '--output-format', 'stream-json', '--verbose', '--permission-mode', 'acceptEdits'];
  let child;
  try {
    child = spawn('claude', argv, { cwd: projectDir, env: process.env, stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (err) {
    run.spawnError = `Could not start claude: ${err.message}`;
    emit(run, { type: 'error', message: run.spawnError });
    finishRun(run, 1, null);
    return run;
  }
  run.child = child;
  log(`run ${runId} ${slug}/${phase.id}/${stage.id}/${action.id} started (pid ${child.pid})`);

  child.on('error', (err) => {
    run.spawnError = `Could not start claude: ${err.message}`;
    emit(run, { type: 'error', message: run.spawnError });
    finishRun(run, 1, null);
  });

  let buffer = '';
  child.stdout.setEncoding('utf8');
  child.stdout.on('data', (chunk) => {
    buffer += chunk;
    let idx;
    while ((idx = buffer.indexOf('\n')) !== -1) {
      const line = buffer.slice(0, idx).replace(/\r$/, '');
      buffer = buffer.slice(idx + 1);
      handleLine(run, line);
    }
    if (buffer.length > 8 * 1024 * 1024) { handleLine(run, buffer); buffer = ''; }
  });
  child.stdout.on('end', () => { if (buffer.trim()) { handleLine(run, buffer); buffer = ''; } });
  child.stdout.on('error', (err) => emit(run, { type: 'error', message: `stdout: ${err.message}` }));

  child.stderr.setEncoding('utf8');
  child.stderr.on('data', (chunk) => {
    run.stderr = (run.stderr + chunk).slice(-8000);
  });
  child.stderr.on('error', () => { /* ignore */ });

  run.timer = setTimeout(() => {
    if (run.done) return;
    run.timedOut = true;
    emit(run, { type: 'error', message: `Timeout: ${timeoutMin} minutes reached, stopping the run.` });
    killRun(run);
  }, timeoutMin * 60 * 1000);

  child.on('close', (code, signal) => finishRun(run, code, signal));
  return run;
}

function killRun(run) {
  const child = run.child;
  if (!child || run.done) return false;
  try { child.kill('SIGTERM'); } catch { /* ignore */ }
  run.killTimer = setTimeout(() => {
    if (!run.done && run.child) { try { run.child.kill('SIGKILL'); } catch { /* ignore */ } }
  }, 5000);
  return true;
}

// ---------------------------------------------------------------------------
// claude --version (cached)
// ---------------------------------------------------------------------------

let claudeVersionPromise = null;
function claudeVersion() {
  if (!claudeVersionPromise) {
    claudeVersionPromise = new Promise((resolve) => {
      execFile('claude', ['--version'], { timeout: 15000, env: process.env }, (err, stdout) => {
        if (err) { resolve(null); return; }
        const text = String(stdout || '').trim().split('\n')[0].trim();
        resolve(text || null);
      });
    }).catch(() => null);
  }
  return claudeVersionPromise;
}

// ---------------------------------------------------------------------------
// Static UI
// ---------------------------------------------------------------------------

const PLACEHOLDER_PAGE = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Brand Engine</title>
<style>
  :root { --bg:#fff; --ink:#111; --muted:#6b6b6b; --rule:#e4e4e4; --accent:#8a5a2b; }
  @media (prefers-color-scheme: dark) { :root { --bg:#111; --ink:#f2f2f2; --muted:#9a9a9a; --rule:#2a2a2a; --accent:#d3a06a; } }
  * { box-sizing:border-box }
  body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif; }
  main { max-width:44rem; margin:0 auto; padding:4rem 16px; }
  h1 { font-size:1.4rem; font-weight:600; margin:0 0 .25rem; }
  p { color:var(--muted); margin:.5rem 0; }
  code { font-family:ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.92em; }
  ul { padding-left:1.1rem; }
  li { margin:.2rem 0; }
  hr { border:0; border-top:1px solid var(--rule); margin:2rem 0; }
  .label { color:var(--accent); text-transform:uppercase; letter-spacing:.08em; font-size:.7rem; }
</style></head>
<body><main>
  <div class="label">smalltribe</div>
  <h1>Brand Engine</h1>
  <p>The server is running, but <code>apps/engine/ui/index.html</code> does not exist yet. Drop the UI file there and reload.</p>
  <hr>
  <p>The API is live:</p>
  <ul>
    <li><code>GET /api/health</code></li>
    <li><code>GET /api/stages</code></li>
    <li><code>GET /api/projects</code></li>
  </ul>
</main></body></html>
`;

function serveStatic(req, res, pathname) {
  const rel = decodeURIComponent(pathname.replace(/^\/ui\//, '/').replace(/^\/+/, ''));
  if (rel === '' || rel === 'index.html') {
    const index = path.join(UI_DIR, 'index.html');
    if (fs.existsSync(index)) return sendFile(req, res, index);
    return sendText(res, 200, PLACEHOLDER_PAGE, 'text/html; charset=utf-8');
  }
  let abs;
  try { abs = resolveInside(UI_DIR, rel); } catch { return sendJson(res, 400, { error: 'Invalid path' }); }
  let stat;
  try { stat = fs.statSync(abs); } catch { return sendJson(res, 404, { error: `Not found: ${pathname}` }); }
  if (stat.isDirectory()) {
    const index = path.join(abs, 'index.html');
    if (fs.existsSync(index)) return sendFile(req, res, index);
    return sendJson(res, 404, { error: `Not found: ${pathname}` });
  }
  return sendFile(req, res, abs);
}

function sendFile(req, res, abs, { download = false } = {}) {
  let stat;
  try { stat = fs.statSync(abs); } catch { return sendJson(res, 404, { error: 'File not found' }); }
  if (!stat.isFile()) return sendJson(res, 404, { error: 'Not a file' });
  const headers = {
    'Content-Type': mimeFor(abs),
    'Content-Length': stat.size,
    'Cache-Control': 'no-store',
  };
  if (download) {
    const name = path.basename(abs).replace(/["\\]/g, '_');
    headers['Content-Disposition'] = `attachment; filename="${name}"`;
  }
  res.writeHead(200, headers);
  if (req.method === 'HEAD') return res.end();
  const stream = fs.createReadStream(abs);
  stream.on('error', () => { try { res.destroy(); } catch { /* ignore */ } });
  stream.pipe(res);
  return undefined;
}

// ---------------------------------------------------------------------------
// Scaffold
// ---------------------------------------------------------------------------

function runScaffold(dir, name, stack) {
  // `--stack` is optional and passed only when the caller chose one.
  const argv = [SCAFFOLD_SH, name];
  if (stack) argv.push('--stack', stack);
  return new Promise((resolve) => {
    execFile('bash', argv, {
      cwd: dir,
      env: process.env,
      timeout: 5 * 60 * 1000,
      maxBuffer: 8 * 1024 * 1024,
    }, (err, stdout, stderr) => {
      resolve({
        ok: !err,
        code: err ? (typeof err.code === 'number' ? err.code : 1) : 0,
        stdout: String(stdout || ''),
        stderr: String(stderr || '') + (err && err.killed ? '\nscaffold.sh timed out' : ''),
      });
    });
  });
}

// ---------------------------------------------------------------------------
// API handlers
// ---------------------------------------------------------------------------

async function handleApi(req, res, url) {
  const { pathname } = url;
  const method = req.method;
  const seg = pathname.split('/').filter(Boolean); // ['api', ...]

  // GET /api/health
  if (pathname === '/api/health' && method === 'GET') {
    const version = await claudeVersion();
    return sendJson(res, 200, {
      ok: true,
      root: ROOT,
      claude: version,
      repo: REPO_ROOT,
      stages: STAGES_PATH,
      node: process.version,
    });
  }

  // GET /api/stages
  if (pathname === '/api/stages' && method === 'GET') {
    return sendJson(res, 200, loadStages());
  }

  // /api/projects
  if (pathname === '/api/projects') {
    if (method === 'GET') return sendJson(res, 200, listProjects());
    if (method === 'POST') return createProject(req, res);
    throw new HttpError(405, `${method} not allowed on ${pathname}`);
  }

  // /api/runs/:runId/...
  if (seg[0] === 'api' && seg[1] === 'runs' && seg[2]) {
    const run = runs.get(seg[2]);
    if (!run) throw new HttpError(404, 'Unknown run');
    if (seg[3] === 'stream' && method === 'GET') return subscribe(req, res, run);
    if (seg[3] === 'stop' && method === 'POST') {
      const stopped = killRun(run);
      return sendJson(res, 200, { ok: true, stopped, runId: run.id, done: run.done });
    }
    throw new HttpError(404, `No route for ${method} ${pathname}`);
  }

  // /api/projects/:slug[/...]
  if (seg[0] === 'api' && seg[1] === 'projects' && seg[2]) {
    const slug = decodeURIComponent(seg[2]);
    const dir = projectDirFor(slug);
    const tail = seg[3];

    if (!tail) {
      if (method === 'GET') return getProject(res, dir, slug);
      if (method === 'PATCH') return patchProject(req, res, dir, slug);
      throw new HttpError(405, `${method} not allowed on ${pathname}`);
    }
    if (tail === 'file') {
      if (method === 'GET') return getFile(res, dir, url.searchParams.get('path'));
      if (method === 'PUT') return putFile(req, res, dir);
      throw new HttpError(405, `${method} not allowed on ${pathname}`);
    }
    if (tail === 'list' && method === 'GET') return listDir(res, dir, url.searchParams.get('dir'));
    if (tail === 'download' && method === 'GET') {
      const abs = resolveInside(dir, url.searchParams.get('path') || '', 'path');
      return sendFile(req, res, abs, { download: true });
    }
    if (tail === 'upload' && method === 'POST') return uploadFile(req, res, dir);
    if (tail === 'run' && method === 'POST') return postRun(req, res, dir, slug);
    if (tail === 'runs' && method === 'GET') {
      const active = activeByProject.get(slug);
      return sendJson(res, 200, {
        active: active || null,
        runs: [...runs.values()].filter((r) => r.slug === slug).map((r) => ({
          runId: r.id, phase: r.phase.id, stage: r.stage.id, action: r.action.id, done: r.done, started: new Date(r.startedAt).toISOString(),
        })),
      });
    }
    throw new HttpError(404, `No route for ${method} ${pathname}`);
  }

  throw new HttpError(404, `No route for ${method} ${pathname}`);
}

async function createProject(req, res) {
  const body = await readJsonBody(req);
  const name = typeof body.name === 'string' ? body.name.trim() : '';
  if (!name) throw bad('name is required');
  const slug = typeof body.slug === 'string' && body.slug.trim() ? slugify(body.slug) : slugify(name);
  if (!slug) throw bad('name must contain at least one letter or digit');
  const stack = typeof body.stack === 'string' && body.stack.trim() ? body.stack.trim() : null;
  if (stack && !WEBSITE_STACKS.has(stack)) throw bad(`stack must be one of ${[...WEBSITE_STACKS].join(', ')}`);

  fs.mkdirSync(ROOT, { recursive: true });
  const dir = path.join(ROOT, slug);
  if (fs.existsSync(dir)) throw new HttpError(409, `A project folder "${slug}" already exists`);

  fs.mkdirSync(dir);
  const result = await runScaffold(dir, name, stack);
  if (!result.ok) {
    // Remove the folder we just created so the name can be retried.
    try {
      if (path.dirname(dir) === ROOT && validSlug(slug)) fs.rmSync(dir, { recursive: true, force: true });
    } catch { /* ignore */ }
    throw new HttpError(500, `scaffold.sh failed (exit ${result.code})`, {
      stdout: result.stdout.slice(-4000),
      stderr: result.stderr.slice(-4000),
    });
  }

  const project = ensureProjectJson(dir, name, slug);
  // Belt and braces: record the stack when the scaffold did not.
  if (stack && !isV1(project) && isObj(project.stack) && !project.stack.website) {
    project.stack.website = stack;
    writeProjectJson(dir, project);
  }
  return sendJson(res, 201, {
    ...projectSummary(project, slug, dir),
    project,
    scaffold: `${result.stdout}${result.stderr}`.trim().slice(-4000),
  });
}

function getProject(res, dir, slug) {
  const project = projectFor(dir, slug);
  const def = loadStages();
  const files = {};
  for (const rel of stageFilePaths(def)) files[rel] = fileInfo(dir, rel);
  // Action-specific outputs and upload targets (templated with project values) so the UI can offer them.
  const ctx = buildContext(project, dir, {});
  for (const { step: s } of allSteps(def)) {
    for (const a of Array.isArray(s.actions) ? s.actions : []) {
      if (typeof a.output === 'string' && a.output) { const rel = renderTemplate(a.output, ctx); files[rel] = fileInfo(dir, rel); }
    }
    for (const i of Array.isArray(s.inputs) ? s.inputs : []) {
      if (i.type === 'file' && typeof i.path === 'string' && i.path) { const rel = renderTemplate(i.path, ctx); files[rel] = fileInfo(dir, rel); }
    }
  }
  const active = activeByProject.get(slug) || null;
  const legacy = isV1(project);
  return sendJson(res, 200, {
    slug, path: dir, schema: legacy ? 1 : 2, legacy: legacy ? 'v1' : null, note: legacy ? V1_NOTE : null,
    project, files, activeRun: active,
  });
}

async function patchProject(req, res, dir, slug) {
  const body = await readJsonBody(req);
  const project = projectFor(dir, slug);
  assertV2(project);
  if (body.stages !== undefined) throw bad('"stages" is the v1 layout; send { phases: { <phase>: { status?, steps?, gate? } } }');

  if (body.phases !== undefined) {
    if (!isObj(body.phases)) throw bad('phases must be an object');
    const known = new Set(phaseIds());
    if (!isObj(project.phases)) project.phases = {};
    for (const [id, val] of Object.entries(body.phases)) {
      if (!known.has(id)) throw bad(`Unknown phase "${id}"; use ${[...known].join(', ')}`);
      if (!isObj(val)) throw bad(`phases.${id} must be an object`);
      if (val.status !== undefined && !PHASE_STATUSES.has(val.status)) {
        throw bad(`Invalid status "${val.status}" for phase ${id}; use ${[...PHASE_STATUSES].join(', ')}`);
      }
      if (val.steps !== undefined) {
        if (!isObj(val.steps)) throw bad(`phases.${id}.steps must be an object`);
        for (const [sid, sv] of Object.entries(val.steps)) {
          if (!STEP_STATUSES.has(sv)) throw bad(`Invalid status "${sv}" for step ${id}.${sid}; use ${[...STEP_STATUSES].join(', ')}`);
        }
      }
      if (val.gate !== undefined && val.gate !== null && !isObj(val.gate)) throw bad(`phases.${id}.gate must be an object or null`);

      if (!isObj(project.phases[id])) project.phases[id] = emptyPhase();
      const ph = project.phases[id];
      if (!isObj(ph.steps)) ph.steps = {};
      if (val.steps) {
        Object.assign(ph.steps, val.steps);
        const started = Object.values(val.steps).some((sv) => sv === 'active' || sv === 'review' || sv === 'done');
        if (started && val.status === undefined && ph.status === 'todo') ph.status = 'active';
      }
      if (val.status !== undefined) {
        const was = ph.status;
        ph.status = val.status;
        // Gate approval records who and when; leaving `approved` clears the gate.
        if (val.status === 'approved' && val.gate === undefined && (was !== 'approved' || !isObj(ph.gate))) {
          ph.gate = { approved: today(), by: 'studio', log: null };
        } else if (val.status !== 'approved' && val.gate === undefined) {
          ph.gate = null;
        }
      }
      if (val.gate !== undefined) ph.gate = val.gate;
      // Any other keys on the phase are merged, never dropped.
      for (const [k, v] of Object.entries(val)) if (!['status', 'steps', 'gate'].includes(k)) ph[k] = v;
    }
  }
  if (body.stack !== undefined) {
    if (!isObj(body.stack)) throw bad('stack must be an object');
    const w = body.stack.website;
    if (w !== undefined && w !== null && w !== '' && !WEBSITE_STACKS.has(w)) {
      throw bad(`stack.website must be one of ${[...WEBSITE_STACKS].join(', ')}`);
    }
  }
  for (const key of ['links', 'client', 'stack']) {
    if (body[key] === undefined) continue;
    if (!isObj(body[key])) throw bad(`${key} must be an object`);
    if (!isObj(project[key])) project[key] = {};
    Object.assign(project[key], body[key]);
    if (key === 'stack' && project.stack.website === '') project.stack.website = null;
  }
  if (body.modules !== undefined) {
    if (!Array.isArray(body.modules)) throw bad('modules must be an array');
    project.modules = body.modules.map(String);
  }
  project.updated = nowIso();
  writeProjectJson(dir, project);
  return sendJson(res, 200, { slug, project });
}

function getFile(res, dir, rel) {
  const abs = resolveInside(dir, rel || '', 'path');
  let stat;
  try { stat = fs.statSync(abs); } catch { throw new HttpError(404, `File not found: ${rel}`); }
  if (!stat.isFile()) throw new HttpError(404, `Not a file: ${rel}`);
  if (stat.size > MAX_TEXT_BYTES) throw bad(`File is larger than ${Math.round(MAX_TEXT_BYTES / (1024 * 1024))} MB; use /download`);
  const buf = fs.readFileSync(abs);
  if (buf.includes(0)) throw bad('Binary file; use /download');
  return sendJson(res, 200, {
    path: path.relative(realOrSelf(dir), abs),
    content: buf.toString('utf8'),
    size: stat.size,
    modified: stat.mtime.toISOString(),
  });
}

/** GET /api/projects/:slug/list?dir=… — the files in one folder, not recursive. */
function listDir(res, dir, rel) {
  const abs = resolveInside(dir, rel || '', 'dir');
  let stat;
  try { stat = fs.statSync(abs); } catch { return sendJson(res, 200, []); }
  if (!stat.isDirectory()) throw bad(`Not a folder: ${rel}`);
  const files = fs.readdirSync(abs, { withFileTypes: true })
    .filter((e) => e.isFile() && !e.name.startsWith('.'))
    .map((e) => {
      let size = 0;
      try { size = fs.statSync(path.join(abs, e.name)).size; } catch { /* ignore */ }
      return { name: e.name, size };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
  return sendJson(res, 200, files);
}

async function putFile(req, res, dir) {
  const body = await readJsonBody(req);
  if (typeof body.content !== 'string') throw bad('content must be a string');
  const abs = resolveInside(dir, body.path || '', 'path');
  fs.mkdirSync(path.dirname(abs), { recursive: true });
  fs.writeFileSync(abs, body.content, 'utf8');
  const stat = fs.statSync(abs);
  return sendJson(res, 200, { ok: true, path: path.relative(realOrSelf(dir), abs), size: stat.size });
}

async function uploadFile(req, res, dir) {
  const body = await readJsonBody(req, MAX_UPLOAD_BODY);
  if (typeof body.base64 !== 'string' || body.base64 === '') throw bad('base64 is required');
  const abs = resolveInside(dir, body.path || '', 'path');
  const payload = body.base64.replace(/^data:[^;,]*;base64,/, '').replace(/\s+/g, '');
  const buf = Buffer.from(payload, 'base64');
  if (buf.length === 0) throw bad('base64 did not decode to any bytes');
  if (buf.length > MAX_UPLOAD_BYTES) throw bad('Upload is larger than 50 MB');
  fs.mkdirSync(path.dirname(abs), { recursive: true });
  fs.writeFileSync(abs, buf);
  return sendJson(res, 200, { ok: true, path: path.relative(realOrSelf(dir), abs), size: buf.length });
}

/** An action's `when` map ({ "stack.website": "framer" }) against project.json; returns a reason or null. */
function unmetWhen(action, project) {
  if (!isObj(action.when)) return null;
  for (const [keyPath, want] of Object.entries(action.when)) {
    const have = keyPath.split('.').reduce((o, k) => (isObj(o) ? o[k] : undefined), project);
    if (have !== want) return `project.json ${keyPath} is "${want}" (it is ${have == null || have === '' ? 'not set' : `"${have}"`})`;
  }
  return null;
}

async function postRun(req, res, dir, slug) {
  const body = await readJsonBody(req);
  const def = loadStages();
  // `step` (or the older `stage`) names the step; `phase` is optional because step ids are unique.
  const stepId = typeof body.step === 'string' ? body.step : body.stage;
  const found = findStep(def, stepId, typeof body.phase === 'string' ? body.phase : null);
  if (!found) throw bad(`Unknown step "${stepId}"`);
  const { phase, step: stage } = found;
  const actions = Array.isArray(stage.actions) ? stage.actions : [];
  const action = actions.find((a) => a && a.id === body.action);
  if (!action) throw bad(`Unknown action "${body.action}" for step "${stage.id}"`);
  if (typeof action.prompt !== 'string' || !action.prompt.trim()) throw new HttpError(500, `Action "${action.id}" has no prompt`);

  const project0 = projectFor(dir, slug);
  assertV2(project0);
  const unmet = unmetWhen(action, project0);
  if (unmet) throw bad(`"${action.label || action.id}" runs only when ${unmet}`);

  const activeId = activeByProject.get(slug);
  if (activeId && runs.get(activeId) && !runs.get(activeId).done) {
    throw new HttpError(409, 'A run is already active for this project', { runId: activeId });
  }

  const inputs = body.inputs && typeof body.inputs === 'object' && !Array.isArray(body.inputs) ? body.inputs : {};

  const missing = [];
  for (const need of Array.isArray(stage.needs) ? stage.needs : []) {
    if (!fileInfo(dir, need).exists) missing.push(need);
  }
  if (missing.length) throw bad(`Missing required files: ${missing.join(', ')}`, { missing });

  for (const field of Array.isArray(stage.inputs) ? stage.inputs : []) {
    if (!field || !field.required) continue;
    if (formatValue(inputs[field.id]).trim() === '') throw bad(`"${field.label || field.id}" is required`);
  }

  // Inputs that are saved as files before the run (intake: transcript, comments).
  const writeInputs = action.writeInputs && typeof action.writeInputs === 'object'
    ? action.writeInputs
    : {};
  const written = [];
  for (const [inputId, rel] of Object.entries(writeInputs)) {
    const value = formatValue(inputs[inputId]);
    if (value.trim() === '') continue;
    const abs = resolveInside(dir, rel, `writeInputs.${inputId}`);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    fs.writeFileSync(abs, value.endsWith('\n') ? value : `${value}\n`, 'utf8');
    written.push(path.relative(realOrSelf(dir), abs));
  }

  const project = projectFor(dir, slug);
  const run = startRun({ slug, projectDir: realOrSelf(dir), project, phase, stage, action, inputs });
  return sendJson(res, 202, { runId: run.id, phase: phase.id, stage: stage.id, action: action.id, written, stream: `/api/runs/${run.id}/stream` });
}

function subscribe(req, res, run) {
  res.writeHead(200, {
    'Content-Type': 'text/event-stream; charset=utf-8',
    'Cache-Control': 'no-cache, no-transform',
    Connection: 'keep-alive',
    'X-Accel-Buffering': 'no',
  });
  res.write(`: run ${run.id}\n\n`);
  if (run.dropped) {
    res.write(`data: ${JSON.stringify({ type: 'raw', line: '[earlier events dropped: run exceeded the event buffer]' })}\n\n`);
  }
  for (const ev of run.events) res.write(`data: ${JSON.stringify(ev)}\n\n`);
  if (run.done) { res.write(': end\n\n'); res.end(); return undefined; }

  run.subscribers.add(res);
  const heartbeat = setInterval(() => { try { res.write(': ping\n\n'); } catch { /* ignore */ } }, 15000);
  const cleanup = () => { clearInterval(heartbeat); run.subscribers.delete(res); };
  res.on('close', cleanup);
  res.on('error', cleanup);
  return undefined;
}

// ---------------------------------------------------------------------------
// Server
// ---------------------------------------------------------------------------

function log(line) {
  process.stdout.write(`${new Date().toISOString().slice(11, 19)}  ${line}\n`);
}

const server = http.createServer((req, res) => {
  const started = Date.now();
  res.on('finish', () => log(`${req.method} ${req.url} → ${res.statusCode} (${Date.now() - started}ms)`));

  let url;
  try {
    url = new URL(req.url, `http://127.0.0.1:${PORT}`);
  } catch {
    return sendJson(res, 400, { error: 'Malformed URL' });
  }

  const finishWithError = (err) => {
    const status = err instanceof HttpError ? err.status : 500;
    const payload = { error: err && err.message ? err.message : 'Internal error' };
    if (err instanceof HttpError && err.extra) Object.assign(payload, err.extra);
    if (status >= 500) log(`error: ${err && err.stack ? err.stack : err}`);
    if (res.headersSent) { try { res.end(); } catch { /* ignore */ } return; }
    sendJson(res, status, payload);
  };

  try {
    if (url.pathname.startsWith('/api/')) {
      Promise.resolve(handleApi(req, res, url)).catch(finishWithError);
      return undefined;
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      return sendJson(res, 405, { error: `${req.method} not allowed on ${url.pathname}` });
    }
    if (url.pathname === '/favicon.ico' && !fs.existsSync(path.join(UI_DIR, 'favicon.ico'))) {
      res.writeHead(204); return res.end();
    }
    return serveStatic(req, res, url.pathname);
  } catch (err) {
    return finishWithError(err);
  }
});

server.on('clientError', (err, socket) => {
  if (socket.writable) socket.end('HTTP/1.1 400 Bad Request\r\n\r\n');
});

process.on('uncaughtException', (err) => log(`uncaught: ${err && err.stack ? err.stack : err}`));
process.on('unhandledRejection', (err) => log(`unhandled rejection: ${err && err.stack ? err.stack : err}`));

function shutdown(signal) {
  log(`${signal} — shutting down`);
  for (const run of runs.values()) {
    if (!run.done && run.child) { try { run.child.kill('SIGTERM'); } catch { /* ignore */ } }
  }
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 2000).unref();
}
process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));

try {
  fs.mkdirSync(ROOT, { recursive: true });
} catch (err) {
  console.error(`Could not create the projects root ${ROOT}: ${err.message}`);
  process.exit(1);
}

try {
  loadStages();
} catch (err) {
  console.error(err.message);
  process.exit(1);
}

server.listen(PORT, '127.0.0.1', () => {
  log(`Brand Engine on http://127.0.0.1:${PORT}`);
  log(`  projects root  ${ROOT}`);
  log(`  stages         ${STAGES_PATH}`);
  log(`  skills         ${SKILLS_DIR}`);
  if (!fs.existsSync(path.join(UI_DIR, 'index.html'))) log('  ui             index.html missing — serving the placeholder page');
});

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') console.error(`Port ${PORT} is already in use. Start with --port <other>.`);
  else console.error(`Server error: ${err.message}`);
  process.exit(1);
});

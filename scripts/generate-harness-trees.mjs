#!/usr/bin/env node
/**
 * generate-harness-trees.mjs
 *
 * Compiles the single canonical skills/ + agents/ source tree into clean,
 * ready-to-install harness bundles:
 *   - dist/universal/   (npx skills add / Codex / Antigravity / OpenCode)
 *   - dist/claude-code/ (Claude Code plugin format with namespaced /study-stack:study-mode)
 *   - dist/cursor/      (Cursor plugin format)
 *
 * Run with `--check` in CI to fail if canonical edits were not regenerated into dist/.
 * Zero external npm dependencies (Node built-ins only).
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const SKILLS_SRC = path.join(ROOT, 'skills');
const AGENTS_SRC = path.join(ROOT, 'agents');
const PLUGIN_JSON = path.join(ROOT, 'plugin.json');
const DIST_DIR = path.join(ROOT, 'dist');

const CHECK_MODE = process.argv.includes('--check');

function walkFiles(dir, base = dir) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...walkFiles(full, base));
    } else if (entry.isFile()) {
      out.push({ full, rel: path.relative(base, full).replace(/\\/g, '/') });
    }
  }
  return out.sort((a, b) => a.rel.localeCompare(b.rel));
}

function collectCanonicalSkills() {
  // Flatten nested skills/principles/principle-*/SKILL.md -> skills/principle-*/SKILL.md
  // while keeping skills/study-mode/playbooks/*.md nested under study-mode/.
  const files = new Map();
  for (const { full, rel } of walkFiles(SKILLS_SRC)) {
    const content = fs.readFileSync(full, 'utf8');
    let targetRel = rel;
    if (rel.startsWith('principles/')) {
      targetRel = rel.slice('principles/'.length);
    }
    files.set(targetRel, content);
  }
  return files;
}

function buildExpectedFiles() {
  const expected = new Map(); // relative to DIST_DIR -> string content
  const canonicalSkills = collectCanonicalSkills();
  const pluginMeta = JSON.parse(fs.readFileSync(PLUGIN_JSON, 'utf8'));
  const agentFiles = walkFiles(AGENTS_SRC).map(({ full, rel }) => ({
    rel,
    content: fs.readFileSync(full, 'utf8'),
  }));

  // 1. Universal (npx skills add / Codex / Antigravity / OpenCode)
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`universal/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of agentFiles) {
    expected.set(`universal/agents/${rel}`, content);
  }

  // 2. Claude Code Plugin
  const claudePlugin = {
    name: pluginMeta.name,
    version: pluginMeta.version,
    description: pluginMeta.description,
    license: pluginMeta.license,
    keywords: pluginMeta.keywords,
  };
  expected.set('claude-code/.claude-plugin/plugin.json', JSON.stringify(claudePlugin, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content
      .replaceAll('skills/principles/', 'skills/')
      .replaceAll('/study-mode', '/study-stack:study-mode');
    expected.set(`claude-code/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of agentFiles) {
    expected.set(`claude-code/agents/${rel}`, content);
  }

  // 3. Cursor Plugin
  expected.set('cursor/plugin.json', JSON.stringify(pluginMeta, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`cursor/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of agentFiles) {
    expected.set(`cursor/agents/${rel}`, content);
  }

  return expected;
}

function run() {
  const expected = buildExpectedFiles();

  if (CHECK_MODE) {
    const actualFiles = new Map();
    for (const { full, rel } of walkFiles(DIST_DIR)) {
      actualFiles.set(rel, fs.readFileSync(full, 'utf8'));
    }

    const diffs = [];
    for (const [rel, expContent] of expected.entries()) {
      if (!actualFiles.has(rel)) {
        diffs.push(`MISSING dist/${rel}`);
      } else if (actualFiles.get(rel) !== expContent) {
        diffs.push(`DRIFTED dist/${rel}`);
      }
    }
    for (const rel of actualFiles.keys()) {
      if (!expected.has(rel)) {
        diffs.push(`EXTRA   dist/${rel}`);
      }
    }

    if (diffs.length > 0) {
      console.error(`BAD harness trees out of sync (${diffs.length} differences):`);
      for (const d of diffs.slice(0, 20)) console.error(`   - ${d}`);
      console.error('Fix: run `node scripts/generate-harness-trees.mjs` (or `npm run build:harnesses`).');
      process.exit(1);
    }
    console.log(`OK  harness trees verified (${expected.size} files across universal, claude-code, cursor)`);
    return;
  }

  fs.rmSync(DIST_DIR, { recursive: true, force: true });
  for (const [rel, content] of expected.entries()) {
    const dest = path.join(DIST_DIR, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, content, 'utf8');
  }
  console.log(`OK  generated ${expected.size} harness files in dist/ (universal, claude-code, cursor)`);
}

run();

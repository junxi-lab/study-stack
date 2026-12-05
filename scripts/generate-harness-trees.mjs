#!/usr/bin/env node
/**
 * generate-harness-trees.mjs
 *
 * Compiles the single canonical skills/ + agents/ + tools/ + templates/ tree into
 * self-contained, ready-to-install harness bundles:
 *   - dist/universal/   (Codex / Antigravity / OpenCode / universal skills + tools)
 *   - dist/claude-code/ (Claude Code plugin format with namespaced /study-stack:study-mode)
 *   - dist/cursor/      (Cursor plugin format at .cursor-plugin/plugin.json)
 *
 * Also enforces Trust Pyramid invariants on every build and `--check`:
 *   1. package.json version === plugin.json version (single source of truth)
 *   2. Every referenced relative skill, principle, playbook, agent, tool, and template path exists
 *   3. Claude Code `/study-mode` -> `/study-stack:study-mode` rewrite matches >= 1 occurrence
 *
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
const TOOLS_SRC = path.join(ROOT, 'tools');
const TEMPLATES_SRC = path.join(ROOT, 'templates');
const PACKAGE_JSON = path.join(ROOT, 'package.json');
const PLUGIN_JSON = path.join(ROOT, 'plugin.json');
const DIST_DIR = path.join(ROOT, 'dist');

const CHECK_MODE = process.argv.includes('--check');

function walkFiles(dir, base = dir) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === '__pycache__' || entry.name === '.DS_Store' || entry.name.endsWith('.pyc')) {
      continue;
    }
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

function collectRuntimeFiles(dir, prefix) {
  return walkFiles(dir).map(({ full, rel }) => ({
    rel: `${prefix}/${rel}`,
    content: fs.readFileSync(full, 'utf8'),
  }));
}

function validateBundleLinks(bundleName, expected) {
  const prefix = `${bundleName}/`;
  const bundlePaths = new Set();
  for (const key of expected.keys()) {
    if (key.startsWith(prefix)) {
      bundlePaths.add(key.slice(prefix.length));
    }
  }

  const hasPathOrDir = (relPath) => {
    const clean = relPath.replace(/\/$/, '');
    if (bundlePaths.has(clean)) return true;
    const dirPrefix = `${clean}/`;
    for (const p of bundlePaths) {
      if (p.startsWith(dirPrefix)) return true;
    }
    return false;
  };

  const errors = [];
  const pathRefRe = /`((?:skills|agents|tools|templates)\/[A-Za-z0-9._/-]+)`/g;
  const playbookRefRe = /`(playbooks\/[A-Za-z0-9._-]+\.md)`/g;
  const principleIndexRe = /^\d+\.\s+\*\*`(principle-[a-z0-9-]+)`\*\*/gm;

  for (const [key, content] of expected.entries()) {
    if (!key.startsWith(`${prefix}skills/`) || !key.endsWith('.md')) continue;
    const relFile = key.slice(prefix.length);

    for (const match of content.matchAll(pathRefRe)) {
      const target = match[1];
      if (!hasPathOrDir(target)) {
        errors.push(`[${bundleName}] ${relFile} references missing path \`${target}\``);
      }
    }

    if (relFile === 'skills/study-mode/SKILL.md') {
      for (const match of content.matchAll(playbookRefRe)) {
        const target = `skills/study-mode/${match[1]}`;
        if (!hasPathOrDir(target)) {
          errors.push(`[${bundleName}] ${relFile} references missing playbook \`${match[1]}\``);
        }
      }
      const indexedPrinciples = [...content.matchAll(principleIndexRe)].map((m) => m[1]);
      if (indexedPrinciples.length < 12) {
        errors.push(
          `[${bundleName}] ${relFile} lists ${indexedPrinciples.length} \`principle-*\` entries (expected >= 12).`,
        );
      }
      for (const pname of indexedPrinciples) {
        const target = `skills/${pname}/SKILL.md`;
        if (!hasPathOrDir(target)) {
          errors.push(`[${bundleName}] ${relFile} indexes missing principle \`${pname}\` (expected ${target})`);
        }
      }
    }
  }
  return errors;
}

function buildExpectedFiles() {
  const pkgMeta = JSON.parse(fs.readFileSync(PACKAGE_JSON, 'utf8'));
  const pluginMeta = JSON.parse(fs.readFileSync(PLUGIN_JSON, 'utf8'));

  if (pkgMeta.version !== pluginMeta.version) {
    console.error(
      `BAD version mismatch: package.json (${pkgMeta.version}) !== plugin.json (${pluginMeta.version}).`,
    );
    console.error('Fix: keep package.json and plugin.json versions identical before building harnesses.');
    process.exit(1);
  }

  const expected = new Map(); // relative to DIST_DIR -> string content
  const canonicalSkills = collectCanonicalSkills();
  const sharedRuntime = [
    ...collectRuntimeFiles(AGENTS_SRC, 'agents'),
    ...collectRuntimeFiles(TOOLS_SRC, 'tools'),
    ...collectRuntimeFiles(TEMPLATES_SRC, 'templates'),
  ];

  const bundles = ['universal', 'claude-code', 'cursor'];

  // 1. Universal (Codex / Antigravity / OpenCode / standalone)
  expected.set('universal/plugin.json', JSON.stringify(pluginMeta, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`universal/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of sharedRuntime) {
    expected.set(`universal/${rel}`, content);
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
  let claudeRewriteHits = 0;
  for (const [rel, content] of canonicalSkills.entries()) {
    const step1 = content.replaceAll('skills/principles/', 'skills/');
    const hits = step1.split('/study-mode').length - 1;
    claudeRewriteHits += hits;
    const adjusted = step1.replaceAll('/study-mode', '/study-stack:study-mode');
    expected.set(`claude-code/skills/${rel}`, adjusted);
  }
  if (claudeRewriteHits === 0) {
    console.error('BAD claude-code namespace rewrite matched 0 occurrences of `/study-mode`.');
    console.error('Fix: ensure skills/study-mode/SKILL.md references `/study-mode` explicitly.');
    process.exit(1);
  }
  for (const { rel, content } of sharedRuntime) {
    expected.set(`claude-code/${rel}`, content);
  }

  // 3. Cursor Plugin (native .cursor-plugin/plugin.json manifest)
  expected.set('cursor/.cursor-plugin/plugin.json', JSON.stringify(pluginMeta, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`cursor/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of sharedRuntime) {
    expected.set(`cursor/${rel}`, content);
  }

  // Validate internal references across every compiled harness bundle
  const linkErrors = [];
  for (const bundle of bundles) {
    linkErrors.push(...validateBundleLinks(bundle, expected));
  }
  if (linkErrors.length > 0) {
    console.error(`BAD broken internal skill references (${linkErrors.length}):`);
    for (const err of linkErrors.slice(0, 25)) console.error(`   - ${err}`);
    console.error('Fix: repair the referenced paths in canonical skills/ and rerun build:harnesses.');
    process.exit(1);
  }

  return { expected, version: pkgMeta.version };
}

function run() {
  const { expected, version } = buildExpectedFiles();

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
    console.log(
      `OK  StudyStack v${version} harness trees verified (${expected.size} files, 0 broken links across universal, claude-code, cursor)`,
    );
    return;
  }

  fs.rmSync(DIST_DIR, { recursive: true, force: true });
  for (const [rel, content] of expected.entries()) {
    const dest = path.join(DIST_DIR, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, content, 'utf8');
  }
  console.log(
    `OK  generated StudyStack v${version} harness trees (${expected.size} files across universal, claude-code, cursor)`,
  );
}

run();

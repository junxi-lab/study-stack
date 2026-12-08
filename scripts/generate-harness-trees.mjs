#!/usr/bin/env node
/**
 * generate-harness-trees.mjs
 *
 * Compiles the single canonical skills/ + agents/ + tools/ + templates/ tree into
 * self-contained, ready-to-install harness bundles:
 *   - dist/universal/            (Codex / Antigravity / OpenCode / universal skills + tools)
 *   - dist/claude-code/          (Claude Code plugin format with namespaced /study-stack:study-mode)
 *   - dist/cursor/               (Cursor plugin format at .cursor-plugin/plugin.json)
 *   - dist/workbuddy/study-stack/ (Tencent WorkBuddy / CodeBuddy single-skill bundle: sole SKILL.md + scripts/ + references/ + assets/)
 *
 * Also enforces Trust Pyramid invariants on every build and `--check`:
 *   1. package.json version === plugin.json version (single source of truth)
 *   2. Every referenced relative skill, principle, playbook, agent, tool, and template path exists
 *   3. Claude Code `/study-mode` -> `/study-stack:study-mode` rewrite matches >= 1 occurrence
 *   4. WorkBuddy single-skill bundle contains exactly 1 SKILL.md, zero frontmatter in references/skills/*.md,
 *      zero unrewritten legacy or bare script paths (including inside commands/code blocks),
 *      and valid entry frontmatter + runtime notes sourced from skills/study-mode/workbuddy-runtime.md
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
const WORKBUDDY_RUNTIME_MD = path.join(SKILLS_SRC, 'study-mode', 'workbuddy-runtime.md');
const PACKAGE_JSON = path.join(ROOT, 'package.json');
const PLUGIN_JSON = path.join(ROOT, 'plugin.json');
const DIST_DIR = path.join(ROOT, 'dist');
const TARGET_DIRS = ['universal', 'claude-code', 'cursor', 'workbuddy'];

const CHECK_MODE = process.argv.includes('--check');

function walkFiles(dir, base = dir) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (
      entry.name === '__pycache__' ||
      entry.name === '.DS_Store' ||
      entry.name.endsWith('.pyc') ||
      entry.name.endsWith('.zip')
    ) {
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

function readTree(dir) {
  return walkFiles(dir).map(({ full, rel }) => ({
    rel,
    content: fs.readFileSync(full, 'utf8'),
  }));
}

function stripFrontmatter(content) {
  return content.replace(/^---\n[\s\S]*?\n---\n+/, '');
}

function collectCanonicalSkills() {
  // Flatten nested skills/principles/principle-*/SKILL.md -> skills/principle-*/SKILL.md
  // while keeping skills/study-mode/playbooks/*.md nested under study-mode/.
  // Exclude skills/study-mode/workbuddy-runtime.md (WorkBuddy-only runtime addendum).
  const files = new Map();
  for (const { full, rel } of walkFiles(SKILLS_SRC)) {
    if (rel === 'study-mode/workbuddy-runtime.md') continue;
    const content = fs.readFileSync(full, 'utf8');
    let targetRel = rel;
    if (rel.startsWith('principles/')) {
      targetRel = rel.slice('principles/'.length);
    }
    files.set(targetRel, content);
  }
  return files;
}

function loadWorkbuddyRuntime() {
  if (!fs.existsSync(WORKBUDDY_RUNTIME_MD)) {
    console.error(`BAD missing ${path.relative(ROOT, WORKBUDDY_RUNTIME_MD)}.`);
    console.error('Fix: restore skills/study-mode/workbuddy-runtime.md with frontmatter `description:` and runtime notes.');
    process.exit(1);
  }
  const raw = fs.readFileSync(WORKBUDDY_RUNTIME_MD, 'utf8');
  const match = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!match) {
    console.error('BAD skills/study-mode/workbuddy-runtime.md missing YAML frontmatter.');
    console.error('Fix: add `---\\ndescription: ...\\n---` at the top of skills/study-mode/workbuddy-runtime.md.');
    process.exit(1);
  }
  const descMatch = match[1].match(/^description:\s*(.+)\s*$/m);
  if (!descMatch) {
    console.error('BAD skills/study-mode/workbuddy-runtime.md missing `description:` in frontmatter.');
    console.error('Fix: add `description: ...` to skills/study-mode/workbuddy-runtime.md frontmatter.');
    process.exit(1);
  }
  return {
    description: descMatch[1].trim(),
    body: match[2].trim(),
  };
}

function createPathChecker(prefix, expected) {
  const bundlePaths = new Set();
  for (const key of expected.keys()) {
    if (key.startsWith(prefix)) {
      bundlePaths.add(key.slice(prefix.length));
    }
  }
  return (relPath) => {
    const clean = relPath.replace(/\/$/, '');
    if (bundlePaths.has(clean)) return true;
    const dirPrefix = `${clean}/`;
    for (const p of bundlePaths) {
      if (p.startsWith(dirPrefix)) return true;
    }
    return false;
  };
}

function validatePrincipleIndex(bundleName, relFile, content, targetForPrinciple, hasPathOrDir) {
  const errors = [];
  const principleIndexRe = /^\d+\.\s+\*\*`(principle-[a-z0-9-]+)`\*\*/gm;
  const indexedPrinciples = [...content.matchAll(principleIndexRe)].map((m) => m[1]);
  if (indexedPrinciples.length < 12) {
    errors.push(
      `[${bundleName}] ${relFile} lists ${indexedPrinciples.length} \`principle-*\` entries (expected >= 12).`,
    );
  }
  for (const pname of indexedPrinciples) {
    const target = targetForPrinciple(pname);
    if (!hasPathOrDir(target)) {
      errors.push(`[${bundleName}] ${relFile} indexes missing principle \`${pname}\` (expected ${target})`);
    }
  }
  return errors;
}

function validateBundleLinks(bundleName, expected) {
  const prefix = `${bundleName}/`;
  const hasPathOrDir = createPathChecker(prefix, expected);

  const errors = [];
  const pathRefRe = /`((?:skills|agents|tools|templates)\/[A-Za-z0-9._/-]+)`/g;
  const playbookRefRe = /`(playbooks\/[A-Za-z0-9._-]+\.md)`/g;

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
      errors.push(
        ...validatePrincipleIndex(bundleName, relFile, content, (p) => `skills/${p}/SKILL.md`, hasPathOrDir),
      );
    }
  }
  return errors;
}

const WORKBUDDY_SECTION4_INTRO =
  'All leaf skills, playbooks, principles, and the reviewer prompt are bundled under `references/` so only this single skill loads into context. Load them on demand via explicit relative paths from `<skill-dir>`:';

function rewriteForWorkbuddy(content, workbuddyRuntime, { isEntrySkill = false } = {}) {
  let out = content
    .replaceAll('skills/principles/', 'skills/')
    .replaceAll('study-mode/SKILL.md', 'SKILL.md')
    .replaceAll('<study-stack>/tools/', '<skill-dir>/scripts/')
    .replace(/(?<![A-Za-z0-9_/-])skills\/([A-Za-z0-9._<>-]+)\/SKILL\.md/g, 'references/skills/$1.md')
    .replace(/(?<![A-Za-z0-9_/-])skills\//g, 'references/skills/')
    .replace(/(?<![A-Za-z0-9_/-])playbooks\//g, 'references/playbooks/')
    .replace(/(?<![A-Za-z0-9_/-])agents\//g, 'references/agents/')
    .replace(/(?<![A-Za-z0-9_/>-])tools\//g, '<skill-dir>/scripts/')
    .replace(/(?<![A-Za-z0-9_/-])templates\//g, 'assets/templates/');

  if (isEntrySkill) {
    out = out
      .replace(/^name:\s*study-mode\s*$/m, 'name: study-stack')
      .replace(/^description:\s*.*$/m, `description: ${workbuddyRuntime.description}`)
      .replaceAll('`/study-mode`', '`study-stack`')
      .replace(/(## 4\. Explicit Leaf Skill Paths\n\n)[^\n]+/, `$1${WORKBUDDY_SECTION4_INTRO}`);

    out = `${out.trimEnd()}\n\n${workbuddyRuntime.body}\n`;
  } else {
    out = stripFrontmatter(out);
  }
  return out;
}

function extractCodeRegions(markdown) {
  const regions = [];
  for (const match of markdown.matchAll(/```[\s\S]*?```|`[^`\n]+`/g)) {
    regions.push(match[0]);
  }
  return regions;
}

function validateWorkbuddyBundle(expected, workbuddyRuntime) {
  const prefix = 'workbuddy/study-stack/';
  const hasPathOrDir = createPathChecker(prefix, expected);

  const errors = [];
  const skillMdFiles = [];
  for (const key of expected.keys()) {
    if (!key.startsWith(prefix)) continue;
    const rel = key.slice(prefix.length);
    if (rel === 'SKILL.md' || rel.endsWith('/SKILL.md')) {
      skillMdFiles.push(rel);
    }
  }
  if (skillMdFiles.length !== 1 || skillMdFiles[0] !== 'SKILL.md') {
    errors.push(
      `[workbuddy] expected exactly 1 SKILL.md at bundle root, found [${skillMdFiles.join(', ')}]`,
    );
  }

  const entry = expected.get(`${prefix}SKILL.md`);
  if (!entry) {
    errors.push('[workbuddy] missing root SKILL.md');
    return errors;
  }
  if (!/^name:\s*study-stack\s*$/m.test(entry)) {
    errors.push('[workbuddy] SKILL.md frontmatter must declare `name: study-stack`');
  }
  if (!entry.includes(`description: ${workbuddyRuntime.description}\n`)) {
    errors.push('[workbuddy] SKILL.md frontmatter `description:` does not match skills/study-mode/workbuddy-runtime.md');
  }
  if (/^disable-model-invocation:\s*true\s*$/m.test(entry)) {
    errors.push('[workbuddy] root SKILL.md must not set `disable-model-invocation: true`');
  }
  if (!entry.includes(WORKBUDDY_SECTION4_INTRO)) {
    errors.push('[workbuddy] SKILL.md Section 4 intro rewrite did not match expected heading');
  }
  if (!entry.includes(workbuddyRuntime.body)) {
    errors.push('[workbuddy] SKILL.md is missing runtime notes body from skills/study-mode/workbuddy-runtime.md');
  }

  const refPathRe = /`((?:references\/(?:skills|playbooks|agents)|assets\/templates)\/[A-Za-z0-9._/-]+)`/g;
  const scriptPathRe = /<skill-dir>\/(scripts\/[A-Za-z0-9._-]+\.py)/g;
  const bareScriptInCodeRe = /(?<!<skill-dir>\/)(?<![A-Za-z0-9_/-])scripts\/[A-Za-z0-9._-]+\.py/g;
  const legacyPathInCodeRe =
    /(?<!references\/)(?<!assets\/)(?<!<skill-dir>\/)(?<![A-Za-z0-9_/-])(?:skills|agents|tools|templates|playbooks)\/[A-Za-z0-9._/-]+/g;

  for (const [key, content] of expected.entries()) {
    if (!key.startsWith(prefix) || !key.endsWith('.md')) continue;
    const relFile = key.slice(prefix.length);

    if (relFile.startsWith('references/skills/') && content.startsWith('---\n')) {
      errors.push(`[workbuddy] ${relFile} must not retain skill YAML frontmatter`);
    }

    if (content.includes('<study-stack>/tools/')) {
      errors.push(`[workbuddy] ${relFile} contains unrewritten \`<study-stack>/tools/\``);
    }

    for (const region of extractCodeRegions(content)) {
      for (const match of region.matchAll(legacyPathInCodeRe)) {
        errors.push(`[workbuddy] ${relFile} contains unrewritten legacy path \`${match[0]}\` in code`);
      }
      for (const match of region.matchAll(bareScriptInCodeRe)) {
        errors.push(`[workbuddy] ${relFile} uses bare \`${match[0]}\` without \`<skill-dir>/\` prefix`);
      }
    }

    for (const match of content.matchAll(refPathRe)) {
      const target = match[1];
      if (!hasPathOrDir(target)) {
        errors.push(`[workbuddy] ${relFile} references missing path \`${target}\``);
      }
    }

    for (const match of content.matchAll(scriptPathRe)) {
      const target = match[1];
      if (!hasPathOrDir(target)) {
        errors.push(`[workbuddy] ${relFile} references missing script \`<skill-dir>/${target}\``);
      }
    }

    if (relFile === 'SKILL.md') {
      errors.push(
        ...validatePrincipleIndex('workbuddy', relFile, content, (p) => `references/skills/${p}.md`, hasPathOrDir),
      );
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
  const workbuddyRuntime = loadWorkbuddyRuntime();
  const agentFiles = readTree(AGENTS_SRC);
  const toolFiles = readTree(TOOLS_SRC);
  const templateFiles = readTree(TEMPLATES_SRC);

  const multiSkillRuntime = [
    ...agentFiles.map(({ rel, content }) => ({ rel: `agents/${rel}`, content })),
    ...toolFiles.map(({ rel, content }) => ({ rel: `tools/${rel}`, content })),
    ...templateFiles.map(({ rel, content }) => ({ rel: `templates/${rel}`, content })),
  ];

  const multiSkillBundles = ['universal', 'claude-code', 'cursor'];

  // 1. Universal (Codex / Antigravity / OpenCode / standalone)
  expected.set('universal/plugin.json', JSON.stringify(pluginMeta, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`universal/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of multiSkillRuntime) {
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
  for (const { rel, content } of multiSkillRuntime) {
    expected.set(`claude-code/${rel}`, content);
  }

  // 3. Cursor Plugin (native .cursor-plugin/plugin.json manifest)
  expected.set('cursor/.cursor-plugin/plugin.json', JSON.stringify(pluginMeta, null, 2) + '\n');
  for (const [rel, content] of canonicalSkills.entries()) {
    const adjusted = content.replaceAll('skills/principles/', 'skills/');
    expected.set(`cursor/skills/${rel}`, adjusted);
  }
  for (const { rel, content } of multiSkillRuntime) {
    expected.set(`cursor/${rel}`, content);
  }

  // 4. WorkBuddy / CodeBuddy Self-Contained Single-Skill Bundle (sole SKILL.md + scripts/ + references/ + assets/)
  for (const [rel, content] of canonicalSkills.entries()) {
    if (rel === 'study-mode/SKILL.md') {
      expected.set(
        'workbuddy/study-stack/SKILL.md',
        rewriteForWorkbuddy(content, workbuddyRuntime, { isEntrySkill: true }),
      );
    } else if (rel.startsWith('study-mode/playbooks/')) {
      const pbName = rel.slice('study-mode/playbooks/'.length);
      expected.set(
        `workbuddy/study-stack/references/playbooks/${pbName}`,
        rewriteForWorkbuddy(content, workbuddyRuntime),
      );
    } else if (rel.endsWith('/SKILL.md')) {
      const skillName = rel.slice(0, -'/SKILL.md'.length);
      expected.set(
        `workbuddy/study-stack/references/skills/${skillName}.md`,
        rewriteForWorkbuddy(content, workbuddyRuntime),
      );
    } else {
      expected.set(
        `workbuddy/study-stack/references/skills/${rel}`,
        rewriteForWorkbuddy(content, workbuddyRuntime),
      );
    }
  }
  for (const { rel, content } of agentFiles) {
    expected.set(`workbuddy/study-stack/references/agents/${rel}`, rewriteForWorkbuddy(content, workbuddyRuntime));
  }
  for (const { rel, content } of toolFiles) {
    expected.set(`workbuddy/study-stack/scripts/${rel}`, content);
  }
  for (const { rel, content } of templateFiles) {
    expected.set(`workbuddy/study-stack/assets/templates/${rel}`, content);
  }

  // Validate internal references across every compiled harness bundle
  const canonicalErrors = [];
  for (const bundle of multiSkillBundles) {
    canonicalErrors.push(...validateBundleLinks(bundle, expected));
  }
  if (canonicalErrors.length > 0) {
    console.error(`BAD broken internal skill references (${canonicalErrors.length}):`);
    for (const err of canonicalErrors.slice(0, 25)) console.error(`   - ${err}`);
    console.error('Fix: repair the referenced paths in canonical skills/ and rerun build:harnesses.');
    process.exit(1);
  }

  const workbuddyErrors = validateWorkbuddyBundle(expected, workbuddyRuntime);
  if (workbuddyErrors.length > 0) {
    console.error(`BAD WorkBuddy single-skill bundle validation failed (${workbuddyErrors.length}):`);
    for (const err of workbuddyErrors.slice(0, 25)) console.error(`   - ${err}`);
    console.error(
      'Fix: update rewriteForWorkbuddy() in scripts/generate-harness-trees.mjs or skills/study-mode/workbuddy-runtime.md and rerun build:harnesses.',
    );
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
      `OK  StudyStack v${version} harness trees verified (${expected.size} files, 0 broken links across universal, claude-code, cursor, workbuddy)`,
    );
    return;
  }

  // Only remove the 4 managed target folders so sibling packaged archives (e.g. dist/*.zip) are preserved.
  fs.mkdirSync(DIST_DIR, { recursive: true });
  for (const target of TARGET_DIRS) {
    fs.rmSync(path.join(DIST_DIR, target), { recursive: true, force: true });
  }
  for (const [rel, content] of expected.entries()) {
    const dest = path.join(DIST_DIR, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, content, 'utf8');
  }
  console.log(
    `OK  generated StudyStack v${version} harness trees (${expected.size} files across universal, claude-code, cursor, workbuddy)`,
  );
}

run();

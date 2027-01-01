import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKBUDDY_SKILL_DIR = REPO_ROOT / "dist" / "workbuddy" / "study-stack"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import pack_workbuddy  # noqa: E402


class WorkBuddyBundleTests(unittest.TestCase):
    def _run_script(self, scripts_dir: Path, script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(scripts_dir / script_name), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_new_lesson_reachable_from_packaged_router(self):
        for target in ("universal", "cursor", "claude-code", "workbuddy"):
            with self.subTest(target=target):
                if target == "workbuddy":
                    root = WORKBUDDY_SKILL_DIR
                    entry = root / "SKILL.md"
                    playbook = "references/playbooks/new-topic.md"
                    leaf = "references/skills/new-lesson.md"
                else:
                    root = REPO_ROOT / "dist" / target
                    entry = root / "skills/study-mode/SKILL.md"
                    playbook = "playbooks/new-topic.md"
                    leaf = "skills/new-lesson/SKILL.md"
                self.assertIn(playbook, entry.read_text(encoding="utf-8"))
                route = (entry.parent / playbook).read_text(encoding="utf-8")
                self.assertIn(leaf, route)
                self.assertTrue((root / leaf).is_file())

    def test_single_skill_tree_structure_and_frontmatter(self):
        entry = WORKBUDDY_SKILL_DIR / "SKILL.md"
        self.assertTrue(entry.is_file(), "dist/workbuddy/study-stack/SKILL.md must exist")
        text = entry.read_text(encoding="utf-8")
        self.assertIn("name: study-stack\n", text)
        self.assertNotIn("disable-model-invocation: true", text)
        self.assertIn("references/playbooks/diagnose-work.md", text)
        self.assertIn("references/skills/micro-lesson.md", text)
        self.assertIn("references/agents/study-reviewer.md", text)
        self.assertIn("<skill-dir>/scripts/check_vault.py", text)

        # Guarantee SKILL.md is the SOLE SKILL.md inside the entire WorkBuddy single-skill bundle
        skill_mds = sorted(p.relative_to(WORKBUDDY_SKILL_DIR).as_posix() for p in WORKBUDDY_SKILL_DIR.rglob("SKILL.md"))
        self.assertEqual(skill_mds, ["SKILL.md"])

        # Ensure bundled reference skills are flat .md files with no residual YAML frontmatter
        ref_skills = sorted((WORKBUDDY_SKILL_DIR / "references" / "skills").glob("*.md"))
        self.assertGreaterEqual(len(ref_skills), 21)
        for ref in ref_skills:
            self.assertFalse(ref.read_text(encoding="utf-8").startswith("---\n"), f"{ref.name} kept frontmatter")

        # Ensure playbooks use explicit <skill-dir>/scripts/ paths (no bare scripts/*.py)
        diagnose_pb = (WORKBUDDY_SKILL_DIR / "references" / "playbooks" / "diagnose-work.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("<skill-dir>/scripts/read_vault.py", diagnose_pb)
        self.assertNotIn("`scripts/read_vault.py`", diagnose_pb)

        # Ensure leaf review docs include explicit environment fallback for screenshots & subagents
        review_skill = (WORKBUDDY_SKILL_DIR / "references" / "skills" / "review-material.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Visual screenshot check: NOT RUN", review_skill)

        # Ensure all runtime folders exist inside the single-skill bundle
        self.assertTrue((WORKBUDDY_SKILL_DIR / "scripts" / "_paths.py").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "scripts" / "init_vault.py").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "scripts" / "build_lecture.py").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "scripts" / "build_board.py").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "assets" / "templates" / "study.config.json").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "assets" / "templates" / "lecture-v4" / "lecture.css").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "assets" / "templates" / "lecture-v4" / "lecture.js").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "references" / "agents" / "study-reviewer.md").is_file())
        playbooks = WORKBUDDY_SKILL_DIR / "references" / "playbooks"
        self.assertEqual({p.name for p in playbooks.glob("*.md")},
                         {p.name for p in (REPO_ROOT / "skills/study-mode/playbooks").glob("*.md")})
        self.assertTrue((playbooks / "card-management.md").is_file())
        self.assertTrue((WORKBUDDY_SKILL_DIR / "scripts/card_mcp.py").is_file())

    def test_pack_zip_folder_and_flat_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            folder_zip = tmp_path / "study-stack-workbuddy.zip"
            flat_zip = tmp_path / "study-stack-workbuddy-flat.zip"

            count1, size1 = pack_workbuddy.pack_workbuddy_zip(WORKBUDDY_SKILL_DIR, folder_zip, flat=False)
            count2, size2 = pack_workbuddy.pack_workbuddy_zip(WORKBUDDY_SKILL_DIR, flat_zip, flat=True)
            self.assertEqual(count1, count2)
            self.assertGreater(size1, 1024)
            self.assertGreater(size2, 1024)

            with zipfile.ZipFile(folder_zip) as zf:
                names = set(zf.namelist())
                self.assertIn("study-stack/SKILL.md", names)
                self.assertEqual([n for n in names if n.endswith("SKILL.md")], ["study-stack/SKILL.md"])
                self.assertIn("study-stack/scripts/build_lecture.py", names)
                self.assertIn("study-stack/references/skills/micro-lesson.md", names)
                self.assertIn("study-stack/assets/templates/study.config.json", names)

            with zipfile.ZipFile(flat_zip) as zf:
                names = set(zf.namelist())
                self.assertIn("SKILL.md", names)
                self.assertEqual([n for n in names if n.endswith("SKILL.md")], ["SKILL.md"])
                self.assertIn("scripts/build_lecture.py", names)
                self.assertIn("references/skills/micro-lesson.md", names)
                self.assertIn("assets/templates/study.config.json", names)

    def test_extracted_workbuddy_skill_runs_standalone_end_to_end(self):
        """Unzip the packaged WorkBuddy skill far from the repo and verify all core Python scripts run."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            zip_path = tmp_path / "study-stack-workbuddy.zip"
            pack_workbuddy.pack_workbuddy_zip(WORKBUDDY_SKILL_DIR, zip_path)

            install_root = tmp_path / "workbuddy-skills"
            with zipfile.ZipFile(zip_path) as zf:
                zf.extractall(install_root)

            scripts_dir = install_root / "study-stack" / "scripts"
            vault_dir = tmp_path / "my-vault"

            # 1. init_vault.py auto-resolves assets/templates/study.config.json and avoids /study-mode-only copy
            init_res = self._run_script(
                scripts_dir,
                "init_vault.py",
                "--root",
                str(vault_dir),
                "--mode",
                "self",
                "--language",
                "zh-CN",
                "--subjects",
                "maths:数学",
                "--rest-weekdays",
                "4",
            )
            self.assertEqual(init_res.returncode, 0, init_res.stdout + init_res.stderr)
            ledger_text = (vault_dir / "maths" / "ledger.md").read_text(encoding="utf-8")
            self.assertIn("study-stack", ledger_text)

            log = vault_dir / "maths" / "log.md"
            log.write_text(
                log.read_text(encoding="utf-8") + '\n- 2026-12-24: @lesson {"block":"反比例","event":"recall-pass","evidence":"独立复述","minutes":8}\n',
                encoding="utf-8",
            )
            for day, actions in (("2026-12-25", []), ("2026-12-26", ["recall-then-mix"])):
                receipt = self._run_script(scripts_dir, "card_learning.py", "--root", str(vault_dir), "--finish")
                self.assertEqual(receipt.returncode, 0, receipt.stderr)
                self.assertEqual(json.loads(receipt.stdout)["status"], "disabled")
                plan = self._run_script(scripts_dir, "lesson_plan.py", "--root", str(vault_dir), "--as-of", day)
                self.assertEqual(plan.returncode, 0, plan.stderr)
                self.assertEqual([t["action"] for t in json.loads(plan.stdout)["today"]], actions)

            # 2. check_vault.py validates the newly initialized vault
            check_res = self._run_script(scripts_dir, "check_vault.py", "--root", str(vault_dir))
            self.assertEqual(check_res.returncode, 0, check_res.stdout + check_res.stderr)

            # 3. read_vault.py outlines weakness-ledger.md cleanly
            read_res = self._run_script(scripts_dir, "read_vault.py", str(vault_dir / "weakness-ledger.md"))
            self.assertEqual(read_res.returncode, 0, read_res.stdout + read_res.stderr)

            # 4. build_board.py generates board.html
            board_res = self._run_script(scripts_dir, "build_board.py", "--root", str(vault_dir))
            self.assertEqual(board_res.returncode, 0, board_res.stdout + board_res.stderr)
            self.assertTrue((vault_dir / "board.html").is_file())

            # 5. build_lecture.py auto-resolves assets/templates/lecture-v4/lecture.css & lecture.js
            src_html = tmp_path / "mini-lesson.src.html"
            out_html = tmp_path / "mini-lesson.html"
            src_html.write_text(
                '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
                '<meta name="lesson-date" content="2026-12-08">'
                '<meta name="source-problem" content="Test problem">'
                "<style>%%LECTURE_CSS%%</style></head>"
                '<body><main><section class="quiz"><div class="q-card">'
                '<div class="dot-pad"></div>'
                '<details class="ans"><summary>查看答案</summary><p>42</p></details>'
                "</div></section></main>"
                "<script>%%LECTURE_JS%%</script></body></html>\n",
                encoding="utf-8",
            )
            rejected = self._run_script(scripts_dir, "build_lecture.py", str(src_html), "-o", str(out_html))
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("answer key", rejected.stdout + rejected.stderr)
            self.assertFalse(out_html.exists())
            src_html.write_text(src_html.read_text(encoding="utf-8").replace(
                '<details class="ans"><summary>查看答案</summary><p>42</p></details>', ''
            ), encoding="utf-8")
            build_res = self._run_script(scripts_dir, "build_lecture.py", str(src_html), "-o", str(out_html))
            self.assertEqual(build_res.returncode, 0, build_res.stdout + build_res.stderr)
            built_text = out_html.read_text(encoding="utf-8")
            self.assertNotIn("%%LECTURE_CSS%%", built_text)
            self.assertNotIn("%%LECTURE_JS%%", built_text)
            self.assertIn("data-theme", built_text)

            # 6. Error hints emitted from scripts/ reference scripts/ rather than tools/
            bad_svg = tmp_path / "bad.svg"
            bad_svg.write_text('<svg viewBox="0 0 100 100"><g transform="translate(5,5)"></g></svg>', encoding="utf-8")
            svg_res = self._run_script(scripts_dir, "check_svg.py", str(bad_svg))
            self.assertNotEqual(svg_res.returncode, 0)
            self.assertIn("scripts/figlib.py", svg_res.stdout + svg_res.stderr)
            self.assertNotIn("tools/figlib.py", svg_res.stdout + svg_res.stderr)

            (vault_dir / "weakness-ledger.md").unlink()
            missing_res = self._run_script(scripts_dir, "check_vault.py", "--root", str(vault_dir))
            self.assertNotEqual(missing_res.returncode, 0)
            self.assertIn("scripts/init_vault.py", missing_res.stdout + missing_res.stderr)
            self.assertNotIn("tools/init_vault.py", missing_res.stdout + missing_res.stderr)

    def test_grading_feedback_and_correction_loop_present_in_all_targets(self):
        for target in ("universal", "cursor", "claude-code", "workbuddy"):
            with self.subTest(target=target):
                if target == "workbuddy":
                    root = WORKBUDDY_SKILL_DIR
                    diagnose = root / "references/skills/diagnose-work.md"
                    micro = root / "references/skills/micro-lesson.md"
                    finish = root / "references/skills/study-finish.md"
                    playbook = root / "references/playbooks/diagnose-work.md"
                    reviewer = root / "references/agents/study-reviewer.md"
                else:
                    root = REPO_ROOT / "dist" / target
                    diagnose = root / "skills/diagnose-work/SKILL.md"
                    micro = root / "skills/micro-lesson/SKILL.md"
                    finish = root / "skills/study-finish/SKILL.md"
                    playbook = root / "skills/study-mode/playbooks/diagnose-work.md"
                    reviewer = root / "agents/study-reviewer.md"
                self.assertIn("Per-Problem Student Feedback", diagnose.read_text(encoding="utf-8"))
                self.assertIn('track: "correction"', diagnose.read_text(encoding="utf-8"))
                self.assertIn("misconception contrast", micro.read_text(encoding="utf-8"))
                self.assertIn('track: "correction"', finish.read_text(encoding="utf-8"))
                self.assertIn("per-problem student feedback", playbook.read_text(encoding="utf-8"))
                self.assertIn("Graded-Work Per-Problem Feedback", reviewer.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

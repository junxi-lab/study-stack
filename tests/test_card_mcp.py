from contextlib import nullcontext, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_mcp as mcp


class CardMCPTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.deck = Path(tmp.name) / "cards.md"
        self.deck.write_text("Angle :: 90°\nLength :: 2\n", encoding="utf-8")
        self.receipt = self.deck.with_suffix(".jsonl")
        self.remote = {}
        self.calls = []
        self.groups = []
        self.bad_read = False

    def invoke(self, tool, **args):
        self.calls.append((tool, args))
        if tool in ("list_card_scopes", "list_write_targets"):
            return dict(subjects=[dict(name="Math", subjectId="s", groups=self.groups, canCreateGroup=True)])
        if tool == "search_cards":
            if not args.get("cursor"):
                return dict(cards=[], nextCursor="page2")
            return dict(cards=[dict(cardId=i, subjectId="s", preview="short") for i in self.remote])
        if tool == "get_cards":
            return dict(cards=[self.remote[i] for i in args["cardIds"]])
        if tool == "create_cards":
            self.assertEqual(json.loads(self.receipt.read_text())["operationId"], args["operationId"])
            ids = []
            for card in args["cards"]:
                cid = str(len(self.remote))
                self.remote[cid] = dict(card, cardId=cid, subjectId="s", groupId="g",
                                        inReview=not self.bad_read, isReversible=False)
                ids.append(cid)
            return dict(status="succeeded", cardIds=ids, groupId="g")
        if tool == "get_operation_result":
            self.assertEqual(args["toolName"], "create_cards")
            return dict(status="succeeded")
        self.fail(tool)

    def cli(self, *args):
        output = io.StringIO()
        with patch.object(mcp, "connect", return_value=nullcontext(self.invoke)), \
                patch.object(sys, "argv", ["card_mcp", *args]), redirect_stdout(output):
            mcp.main()
        return [json.loads(line) for line in output.getvalue().splitlines()]

    def apply(self):
        return self.cli("--subject", "Math", "--apply", "--group", "Test",
                        "--receipt", str(self.receipt), str(self.deck))

    def test_audit_is_read_only_and_second_page_is_checked(self):
        self.assertEqual(self.cli("--subject", "Math", str(self.deck))[0]["counts"]["missing"], 2)
        self.assertEqual([t for t, _ in self.calls], ["list_card_scopes", "search_cards", "search_cards"])
        self.assertFalse(self.receipt.exists())

    def test_verified_import_then_repeat_is_noop(self):
        self.assertEqual(self.apply()[-1], {"verified": 2})
        self.assertEqual(self.apply()[0]["counts"]["matched"], 2)
        writes = [a for t, a in self.calls if t == "create_cards"]
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0]["newGroupName"], "Test")
        self.assertTrue(json.loads(self.receipt.read_text().splitlines()[1])["verified"])
        self.cli("--status", writes[0]["operationId"])

    def test_conflicting_back_blocks_entire_batch(self):
        self.remote["0"] = dict(cardId="0", subjectId="s", front="Angle", back="45°", inReview=True)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.apply()
        self.assertFalse(self.receipt.exists())

    def test_inactive_and_local_duplicates_are_skipped(self):
        self.remote["0"] = dict(cardId="0", subjectId="s", front="Angle", back="90°", inReview=False)
        self.groups = [dict(name="Test", sessionId="g")]
        with self.deck.open("a") as out:
            out.write("Length :: 2\n")
        report, result = self.apply()
        self.assertEqual(result["verified"], 1)
        self.assertEqual(report["counts"]["inactive"], 1)
        self.assertEqual(report["counts"]["repeated"], 1)
        self.assertEqual(next(a for t, a in self.calls if t == "create_cards")["targetGroupId"], "g")

    def test_failed_verification_preserves_operation(self):
        self.bad_read = True
        with self.assertRaisesRegex(ValueError, "Readback mismatch"):
            self.apply()
        self.assertIn("operationId", json.loads(self.receipt.read_text()))

    def test_existing_receipt_blocks_write(self):
        self.receipt.touch()
        with self.assertRaises(FileExistsError):
            self.apply()
        self.assertFalse(self.remote)

    def test_incomplete_and_looping_pages_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            mcp.read_cards(lambda *a, **kw: dict(cards=[]), ["missing"])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            mcp.inventory(lambda *a, **kw: dict(cards=[], nextCursor="loop"), "s")

    def test_only_full_apply_flag_can_enable_creation(self):
        from contextlib import redirect_stderr

        for flags in [("--a",), ("--app",), ("--apply", "--status", "")]:
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.cli(*flags, "--subject", "Math", "--group", "Test",
                         "--receipt", str(self.receipt), str(self.deck))
        self.assertFalse(self.calls)
        self.cli("--subject", "Math", "--group", "Test", "--receipt", str(self.receipt), str(self.deck))
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.remote)

    def test_transport_read_only_and_redacted_failures(self):
        for response, reason in [
            (dict(error=dict(code=401, message="private")), "authorization"),
            (dict(result=dict(isError=True, content=[dict(text="401 private")])), "authorization"),
            (dict(result=dict(structuredContent=dict(error="network private"))), "connection"),
            (dict(result=None), "Missing"),
        ]:
            with self.subTest(response=response), patch.object(mcp.subprocess, "Popen") as popen, \
                    patch.object(mcp.uuid, "uuid4", return_value="id"):
                proc = popen.return_value.__enter__.return_value
                proc.stdout = iter(json.dumps(dict(id="id", **msg)) for msg in [
                    dict(result={}), dict(result=dict(thread=dict(id="t"))), response])
                with mcp.connect("fixture") as invoke:
                    for operation in ("create_cards", "delete_cards", "update_cards"):
                        with self.assertRaisesRegex(ValueError, "not authorized"):
                            invoke(operation)
                    with self.assertRaisesRegex(ValueError, reason) as error:
                        invoke("list_card_scopes")
                    self.assertNotIn("private", str(error.exception))
                    self.assertEqual(proc.stdin.write.call_count, 3)
                proc.terminate.assert_called_once()

    def test_stalled_local_process_is_killed(self):
        # Exercise a real blocked pipe without launching Codex.
        popen = mcp.subprocess.Popen

        def local_process(command, **kwargs):
            return popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)

        with patch.object(mcp.subprocess, "Popen", side_effect=local_process), \
                patch.object(mcp, "RPC_TIMEOUT", 0.1), self.assertRaises(TimeoutError):
            with mcp.connect("fixture"):
                self.fail("Unexpected connection")

    def test_invalid_continuations_never_allow_import(self):
        original = self.invoke
        for page in [dict(cards=[], nextCursor=value) for value in ("", " ", False, 0, {}, [])] + [
            dict(cards={}), dict(cards=[], hasMore=True), dict(cards=[], subjectId="other"),
            dict(cards=[dict(cardId="a", subjectId="other")]),
        ]:
            def broken(tool, **args):
                if tool == "search_cards" and args.get("cursor"):
                    self.assertEqual(args["subjectId"], "s")
                    return page
                return original(tool, **args)

            with self.subTest(page=page), patch.object(self, "invoke", broken), self.assertRaises(ValueError):
                self.apply()
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.remote)

    def test_network_loss_after_submission_keeps_only_operation_id(self):
        original = self.invoke

        def interrupted(tool, **args):
            result = original(tool, **args)
            if tool == "create_cards":
                raise ConnectionResetError()
            return result

        with patch.object(self, "invoke", interrupted), self.assertRaises(ConnectionResetError):
            self.apply()
        self.assertIn("operationId", json.loads(self.receipt.read_text()))
        self.assertEqual(sum(t == "create_cards" for t, _ in self.calls), 1)

    def test_empty_inventory_conflicting_with_scope_count_blocks_creation(self):
        original = self.invoke

        def incomplete(tool, **args):
            result = original(tool, **args)
            if tool == "list_card_scopes":
                result["subjects"][0]["cardCount"] = 1
            return result

        with patch.object(self, "invoke", incomplete), self.assertRaisesRegex(ValueError, "Incomplete"):
            self.apply()
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.remote)

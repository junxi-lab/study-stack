"""Audit InkBrook cards via an authenticated Codex MCP server. Writes are opt-in."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import threading
import unicodedata
import uuid

from check_cards import parse_and_check


RPC_TIMEOUT = 60
READ_TOOLS = frozenset({
    "list_card_scopes", "search_cards", "get_cards", "get_operation_result",
    "get_learning_summary", "get_learning_records", "get_card_learning",
    "list_write_targets",
})


def rpc_failure(error):
    # Raw transport diagnostics can contain private data. Keep them out of receipts.
    message = str(error).lower()
    if any(word in message for word in ("401", "403", "unauthorized", "forbidden", "auth")):
        return ValueError("MCP authorization failed. Check login and scope.")
    if "timeout" in message or "timed out" in message:
        return TimeoutError("MCP timed out. Check operation status before retrying.")
    return ValueError("MCP request failed. Check connection, login and server compatibility.")


@contextmanager
def connect(server, *, allow_create=False):
    """Use Codex's existing OAuth session. No model turn or token handling."""
    with subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8") as proc:
        def rpc(method, **params):
            rid = str(uuid.uuid4())
            request = dict(id=rid, method=method, params=params)
            expired = threading.Event()

            def expire():
                expired.set()
                proc.kill()

            timer = threading.Timer(RPC_TIMEOUT, expire)
            timer.start()
            try:
                proc.stdin.write(json.dumps(request) + "\n")
                proc.stdin.flush()
                for line in proc.stdout:
                    msg = json.loads(line)
                    if not isinstance(msg, dict):
                        raise ValueError("Malformed Codex RPC response")
                    if msg.get("id") == rid:
                        if "error" in msg:
                            raise rpc_failure(msg["error"])
                        if not isinstance(msg.get("result"), dict):
                            raise ValueError("Missing Codex RPC result")
                        return msg["result"]
                if expired.is_set():
                    raise TimeoutError("MCP timed out. Check operation status before retrying.")
                raise ValueError("Codex disconnected. Check operation status before retrying.")
            finally:
                timer.cancel()

        try:
            rpc("initialize", clientInfo=dict(name="study_stack", version="1"),
                capabilities=dict(experimentalApi=True))
            thread = rpc("thread/start", ephemeral=True, sandbox="read-only")["thread"]["id"]

            def invoke(tool, **args):
                if tool not in READ_TOOLS and not (allow_create is True and tool == "create_cards"):
                    raise ValueError("MCP operation not authorized")
                result = rpc("mcpServer/tool/call", threadId=thread, server=server,
                             tool=tool, arguments=args)
                data = result.get("structuredContent")
                if result.get("isError") or not isinstance(data, dict) or "error" in data:
                    raise rpc_failure(result)
                return data

            yield invoke
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()


def read_cards(invoke, ids):
    cards = {}
    for start in range(0, len(ids), 50):
        batch = ids[start:start + 50]
        rows = invoke("get_cards", cardIds=batch)["cards"]
        if (not isinstance(rows, list) or len(rows) != len(batch)
                or {c["cardId"] for c in rows} != set(batch)):
            raise ValueError("Incomplete card readback")
        cards.update((c["cardId"], c) for c in rows)
    return cards


def page_rows(page, field, cursors):
    rows = page.get(field)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Malformed MCP page")
    cursor = page.get("nextCursor")
    if "hasMore" in page and page["hasMore"] is not (cursor is not None):
        raise ValueError("Inconsistent MCP pagination")
    if cursor is not None:
        if not isinstance(cursor, str) or not cursor.strip() or cursor != cursor.strip():
            raise ValueError("Malformed page cursor")
        if cursor in cursors:
            raise ValueError("Repeated page cursor")
        if len(cursors) >= 10000:
            raise ValueError("MCP pagination limit exceeded")
        cursors.add(cursor)
    return rows, cursor


def inventory(invoke, subject):
    ids = []
    cursors = set()
    args = dict(subjectId=subject, limit=50)
    while True:
        page = invoke("search_cards", **args)
        rows, cursor = page_rows(page, "cards", cursors)
        if page.get("subjectId", subject) != subject:
            raise ValueError("Unexpected subject in search page")
        for row in rows:
            if row["subjectId"] != subject:
                raise ValueError("Unexpected subject in search")
            if not isinstance(row["cardId"], str) or not row["cardId"].strip():
                raise ValueError("Invalid card ID")
            ids.append(row["cardId"])
        if cursor is None:
            break
        args["cursor"] = cursor
    if len(set(ids)) != len(ids):
        raise ValueError("Inventory changed during pagination. Repeat the audit.")
    cards = read_cards(invoke, ids)
    if any(c["subjectId"] != subject for c in cards.values()):
        raise ValueError("Subject changed during readback")
    return cards


def key(text):
    return unicodedata.normalize("NFC", text.strip().replace("\r\n", "\n"))


def audit(files, remote):
    cloud = defaultdict(list)
    for row in remote.values():
        cloud[key(row["front"])].append(row)
    local = defaultdict(list)
    for path in files:
        cards, errors, warnings = parse_and_check(path.read_text(encoding="utf-8"))
        warnings = [w for w in warnings if ": duplicate card front (" not in w]
        if errors or warnings:
            raise ValueError(f"{path}: " + " / ".join(errors + warnings))
        for card in cards:
            local[key(card.front)].append((f"{path}:{card.line_no}", card))
    report = dict(missing=[], matched=[], inactive=[], conflict=[], repeated=[])
    pending = []
    for front, entries in local.items():
        location, card = entries[0]
        rows = cloud[front]
        if len({key(c.back) for _, c in entries}) > 1 or len(rows) > 1 or (
                rows and key(rows[0].get("back") or "") != key(card.back)):
            report["conflict"].extend(loc for loc, _ in entries)
            continue
        report["repeated"].extend(loc for loc, _ in entries[1:])
        if rows:
            report["matched" if rows[0]["inReview"] else "inactive"].append(location)
        else:
            report["missing"].append(location)
            pending.append(dict(front=card.front, back=card.back))
    return report, pending


def create(invoke, subject, group, pending, remote, receipt):
    if not pending:
        return
    if len(pending) > 100 or any(len(c["front"]) > 8000 or len(c["back"]) > 16000 for c in pending):
        raise ValueError("Batch exceeds MCP limits. Split the source before importing.")
    targets = invoke("list_write_targets", subjectId=subject)["subjects"]
    target, = [x for x in targets if x["subjectId"] == subject]
    groups = [g["sessionId"] for g in target["groups"] if g["name"] == group]
    if (len(groups) > 1 or (groups and (not isinstance(groups[0], str) or not groups[0].strip()))
            or (not groups and target["canCreateGroup"] is not True)):
        raise ValueError("Ambiguous or unavailable group")
    dest = dict(targetGroupId=groups[0]) if groups else dict(newGroupName=group)
    operation = str(uuid.uuid4())
    # Keep the operation ID even if the connection drops after the server commits.
    with receipt.open("x", encoding="utf-8") as out:
        print(json.dumps(dict(operationId=operation, subjectId=subject, count=len(pending))), file=out)
    result = invoke("create_cards", operationId=operation, subjectId=subject, cards=pending,
                    inReview=True, reversible=False, **dest)
    if result.get("status") != "succeeded":
        raise ValueError(f"Unconfirmed operation {operation}. Check get_operation_result.")
    ids = result["cardIds"]
    if (not isinstance(ids, list) or len(ids) != len(pending)
            or any(not isinstance(cid, str) or not cid.strip() for cid in ids)
            or len(set(ids)) != len(pending) or set(ids).intersection(remote)):
        raise ValueError("Unexpected created card IDs")
    rows = read_cards(invoke, ids).values()
    if (not result["groupId"] or (groups and result["groupId"] != groups[0])
            or any(c["subjectId"] != subject or c["groupId"] != result["groupId"]
                   or c["inReview"] is not True or c["isReversible"] is not False for c in rows)
            or sorted((c["front"], c["back"]) for c in rows)
            != sorted((c["front"], c["back"]) for c in pending)):
        raise ValueError("Readback mismatch. Inspect the operation before retrying.")
    with receipt.open("a", encoding="utf-8") as out:
        print(json.dumps(dict(verified=True, cardIds=ids, groupId=result["groupId"])), file=out)
    print(json.dumps(dict(verified=len(ids))))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--server", default="junjingxiyu")
    parser.add_argument("--status", help="look up a create operation from the last 24 hours")
    parser.add_argument("--subject", help="exact subject name or ID")
    parser.add_argument("--apply", action="store_true", help="import missing cards into --group")
    parser.add_argument("--group")
    parser.add_argument("--receipt", type=Path, help="new local JSONL file for one write operation")
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    if bool(args.files) != bool(args.subject):
        parser.error("provide both --subject and source files, or neither to list scopes")
    if args.apply and not (args.files and args.group and args.group.strip() and args.receipt):
        parser.error("--apply requires files, --subject, --group and --receipt")
    if args.status is not None and (not args.status.strip() or args.files or args.apply):
        parser.error("--status is a standalone read-only lookup")
    with connect(args.server, allow_create=args.apply) as invoke:
        if args.status:
            print(json.dumps(invoke("get_operation_result", toolName="create_cards", operationId=args.status), ensure_ascii=False))
            return
        scopes = invoke("list_card_scopes")
        if not args.files:
            print(json.dumps(scopes, ensure_ascii=False, indent=2))
            return
        matches = [x for x in scopes["subjects"] if args.subject in (x["name"], x["subjectId"])]
        if len(matches) != 1:
            raise ValueError("Select one authorized subject by exact name or ID")
        subject = matches[0]["subjectId"]
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("Missing authorized subject ID")
        remote = inventory(invoke, subject)
        if "cardCount" in matches[0] and matches[0]["cardCount"] != len(remote):
            raise ValueError("Incomplete subject inventory. Repeat the audit.")
        report, pending = audit(args.files, remote)
        print(json.dumps(dict(subjectId=subject, remote=len(remote), counts={k: len(v) for k, v in report.items()},
                              lines=report), ensure_ascii=False), flush=True)
        if args.apply:
            if report["conflict"]:
                raise ValueError("Resolve conflicts before importing this batch")
            create(invoke, subject, args.group.strip(), pending, remote, args.receipt)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"Card MCP: {exc}")

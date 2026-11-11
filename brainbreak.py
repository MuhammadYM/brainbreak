#!/usr/bin/env python3
"""Brainbreak prototype: local queue, optional weekly public feed refresh."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

TOPICS = {
    "coding": ("https://martinfowler.com/feed.atom", [
        ("Refactoring: Improving the Design of Existing Code", "https://martinfowler.com/books/refactoring.html", "read", 5),
        ("Inventing on Principle", "https://www.youtube.com/watch?v=PUv66718DII", "watch", 55),
        ("Things You Should Never Do, Part I", "https://www.joelonsoftware.com/2000/04/06/things-you-should-never-do-part-i/", "read", 7),
    ]),
    "design": ("https://www.smashingmagazine.com/feed/", [
        ("10 Usability Heuristics", "https://www.nngroup.com/articles/ten-usability-heuristics/", "read", 10),
        ("The Shape of Design: Introduction", "https://shapeofdesignbook.com/chapters/00-introduction/", "read", 5),
        ("The Principle of Proximity", "https://www.nngroup.com/articles/gestalt-proximity/", "read", 5),
    ]),
    "science": ("https://www.quantamagazine.org/feed/", [
        ("The Feynman Lectures: Atoms in Motion", "https://www.feynmanlectures.caltech.edu/I_01.html", "read", 18),
        ("Quanta's Cosmology Archive", "https://www.quantamagazine.org/tag/cosmology/", "read", 8),
        ("The Pale Blue Dot", "https://science.nasa.gov/resource/voyager-1s-pale-blue-dot/", "read", 4),
    ]),
    "math": ("https://www.quantamagazine.org/mathematics/feed/", [
        ("Essence of Linear Algebra: Vectors", "https://www.3blue1brown.com/lessons/vectors", "watch", 10),
        ("But What Is a Fourier Series?", "https://www.3blue1brown.com/lessons/fourier-series", "watch", 25),
        ("An Introduction to Proofs", "https://www.whitman.edu/mathematics/higher_math_online/section01.01.html", "read", 8),
    ]),
}
# Private local state. Override for demos and testing.
SETUP_DATA = Path(os.environ.get("BRAINBREAK_SETUP_DATA") or Path.home() / ".local/share/brainbreak")
DATA = Path(os.environ.get("BRAINBREAK_DATA") or os.environ.get("PLUGIN_DATA")
            or os.environ.get("CLAUDE_PLUGIN_DATA") or SETUP_DATA)
INTERESTS_FILE = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "brainbreak/interests.txt"
WEEK = 7 * 86400
DEFAULT_NAME = "guest"
SETUP_INVITE = "Want different topics? Type brainbreak interests to get your editable file."
NICKNAME_PATTERN = r"[a-zA-Z0-9_-]{2,24}"
ALL_SET = "All set! Send a coding prompt for a card, or type brainbreak --help for commands."
HELP = """Brainbreak commands
  brainbreak next             Show a card now
  brainbreak done <id>        Mark a card finished
  brainbreak leaderboard      Show this week's progress
  brainbreak interests        Find your editable interests file
  brainbreak setup            Change your nickname or feed settings
  brainbreak setup guided     Start optional guided setup
  brainbreak answer <value>   Answer the current setup question
  brainbreak skip             Keep the default for this question
  brainbreak skip all         Keep defaults for remaining questions
  brainbreak refresh          Check for weekly feed updates
  brainbreak --help           Show this guide"""


def read_interests():
    try:
        lines = INTERESTS_FILE.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return None, None
    except (OSError, UnicodeError):
        return None, "Could not read the interests file."
    topics = list(dict.fromkeys(line.partition("#")[0].strip().lower() for line in lines))
    topics = [topic for topic in topics if topic]
    unknown = [topic for topic in topics if topic not in TOPICS]
    if unknown:
        return None, f"Unknown topics: {', '.join(unknown)}. Use one supported topic per line."
    return topics or None, None


def saved_topics(conn):
    return json.loads(get(conn, "topics", json.dumps(list(TOPICS))))


def active_topics(conn):
    topics, _ = read_interests()
    return topics or saved_topics(conn)


def interests(conn):
    try:
        INTERESTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with INTERESTS_FILE.open("x", encoding="utf-8") as file:
            file.write(f"# Keep one topic per line. Options: {', '.join(TOPICS)}.\n")
            file.write("\n".join(saved_topics(conn)) + "\n")
    except FileExistsError:
        pass
    except OSError:
        return f"Could not create {INTERESTS_FILE}. Check folder permissions."
    _, error = read_interests()
    return (f"Edit your interests in {INTERESTS_FILE}\n"
            f"Active topics: {', '.join(active_topics(conn))}. "
            "Keep one topic per line. Edits apply to the next card."
            + (f"\n{error} Using saved topics for now." if error else ""))


def setup_questions(conn):
    topics = ", ".join(active_topics(conn))
    name = get(conn, "name", DEFAULT_NAME)
    feeds = "on" if get(conn, "feeds") == "1" else "off"
    return (
        "Brainbreak setup · optional\n"
        f"Active topics: {topics}. Type brainbreak interests to edit them.\n"
        f"What nickname should appear on your leaderboard? Current: @{name}.\n"
        f"Want weekly updates from public feeds? Current: {feeds}.\n"
        "Reply with the settings you want to change. For example:\n"
        "brainbreak setup --nickname sam --feeds\n"
        "Use --no-feeds to turn updates off, or send brainbreak next to skip."
    )


def db():
    DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    conn = sqlite3.connect(DATA / "queue.sqlite3", timeout=0.35, isolation_level="IMMEDIATE")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS cards (
            id TEXT PRIMARY KEY, topic TEXT, title TEXT, url TEXT UNIQUE,
            kind TEXT, minutes INTEGER, source TEXT, shown INTEGER, done INTEGER
        );
    """)
    return conn


def get(conn, key, default=None):
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def put(conn, key, value):
    conn.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))


def add(conn, topic, title, url, kind, minutes, source):
    conn.execute("INSERT OR IGNORE INTO cards VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL)",
                 (hashlib.sha256(url.encode()).hexdigest()[:10], topic, title, url, kind, minutes, source))


def now():
    return int(time.time())


def start_worker(conn):
    if get(conn, "feeds") == "1" and now() - int(get(conn, "attempt", 0)) >= WEEK:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "refresh"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)


def read_feed(url):
    request = Request(url, headers={"User-Agent": "Brainbreak/0.1 (weekly RSS reader)"})
    with urlopen(request, timeout=5) as response:
        data = response.read(1_000_001)
    if len(data) > 1_000_000 or re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", data, re.I):
        raise ValueError("Unsupported feed")
    root = ET.fromstring(data)
    for item in (node for node in root.iter() if node.tag.split("}")[-1] in ("entry", "item")):
        title = next((node.text for node in item if node.tag.split("}")[-1] == "title"), None)
        links = (node for node in item if node.tag.split("}")[-1] == "link")
        link = next((node.get("href") or node.text for node in links
                     if node.get("rel", "alternate") == "alternate"), None)
        title = "".join(c for c in (title or "") if c.isprintable())
        title = " ".join(title.split())[:125]
        if not title or not link or not re.fullmatch(r"https://[^\s<>]+", link) or len(link) > 350:
            continue
        parsed = urlsplit(link)
        if parsed.hostname and not parsed.username and parsed.hostname.removeprefix("www.") == urlsplit(url).hostname.removeprefix("www."):
            yield title, link


def refresh(conn):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if get(conn, "feeds") != "1":
            return "Feeds off. Add --feeds during setup to opt in."
        if now() - int(get(conn, "attempt", 0)) < WEEK:
            return "Weekly cache active. No requests made."
        put(conn, "attempt", now())
        topics = active_topics(conn)
    from itertools import islice
    from concurrent.futures import ThreadPoolExecutor

    def fetch(topic):
        try:
            return list(islice(read_feed(TOPICS[topic][0]), 4))
        except (OSError, ET.ParseError, ValueError):
            return []

    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(fetch, topics))
    with conn:
        count = 0
        if get(conn, "feeds") == "1":
            active = active_topics(conn)
            for topic, items in zip(topics, batches):
                if topic in active:
                    for title, url in items:
                        before = conn.total_changes
                        add(conn, topic, title, url, "read", 6, "feed")
                        count += conn.total_changes - before
            put(conn, "last_result", f"Last refresh: {count} new links.")
    return f"{count} new links. Queue works offline for the next seven days."


def seed_cards(conn, topics):
    for topic in topics:
        for card in TOPICS[topic][1]:
            add(conn, topic, *card, "starter")


def save_preferences(conn, name, topics, feeds):
    put(conn, "name", name)
    put(conn, "topics", json.dumps(topics))
    put(conn, "feeds", int(feeds))
    seed_cards(conn, topics)


ONBOARDING_QUESTIONS = (
    f"Which topics interest you? Send brainbreak answer followed by any of: {', '.join(TOPICS)}. Default: all.",
    "What nickname should appear on your leaderboard? Send brainbreak answer <nickname> (2–24 letters, numbers, _ or -). Default: guest.",
    "Fetch fresh links weekly? Send brainbreak answer yes or brainbreak answer no. Default: no.",
)


def onboarding_question(step):
    return (f"Brainbreak setup · {step + 1}/{len(ONBOARDING_QUESTIONS)}\n"
            f"{ONBOARDING_QUESTIONS[step]}\n"
            "Send brainbreak skip for the default, or brainbreak skip all to finish now.")


def start_onboarding(conn):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        saved = get(conn, "onboarding")
        if saved:
            return onboarding_question(json.loads(saved)["step"])
        draft = {"step": 0, "name": get(conn, "name", DEFAULT_NAME),
                 "topics": saved_topics(conn), "feeds": get(conn, "feeds") == "1"}
        put(conn, "onboarding", json.dumps(draft))
        return onboarding_question(0)


def answer_onboarding(conn, args):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        saved = get(conn, "onboarding")
        if not saved:
            return "No setup question is open. Type brainbreak setup guided to begin."
        draft = json.loads(saved)
        step = draft["step"]
        if args[0] == "answer":
            answer = " ".join(args[1:]).strip()
            if step == 0:
                topics = list(dict.fromkeys(answer.lower().replace(",", " ").split()))
                if not topics or any(topic not in TOPICS for topic in topics):
                    return onboarding_question(step)
                draft["topics"] = topics
            elif step == 1:
                if not re.fullmatch(NICKNAME_PATTERN, answer):
                    return onboarding_question(step)
                draft["name"] = answer
            else:
                if answer.lower() not in ("yes", "no"):
                    return onboarding_question(step)
                draft["feeds"] = answer.lower() == "yes"
        elif args not in (["skip"], ["skip", "all"]):
            return onboarding_question(step)
        draft["step"] += 1
        if args != ["skip", "all"] and draft["step"] < len(ONBOARDING_QUESTIONS):
            put(conn, "onboarding", json.dumps(draft))
            return onboarding_question(draft["step"])
        save_preferences(conn, draft["name"], draft["topics"], draft["feeds"])
        conn.execute("DELETE FROM settings WHERE key='onboarding'")
    start_worker(conn)
    return ALL_SET


def apply_installer_preferences(conn, host):
    try:
        settings = json.loads((SETUP_DATA / f"setup-{host}.json").read_text())
        revision, name, topics, feeds = (settings[key] for key in ("revision", "name", "topics", "feeds"))
        if (not isinstance(revision, str) or not re.fullmatch(NICKNAME_PATTERN, name)
                or not isinstance(topics, list) or not topics
                or any(topic not in TOPICS for topic in topics) or not isinstance(feeds, bool)):
            return
    except (OSError, ValueError, KeyError, TypeError):
        return
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if revision != get(conn, f"installer_revision_{host}"):
            save_preferences(conn, name, topics, feeds)
            conn.execute("DELETE FROM settings WHERE key='onboarding'")
            put(conn, f"installer_revision_{host}", revision)


def next_card(conn, automatic=False):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        first_card = get(conn, "last_card") is None
        if automatic and now() - int(get(conn, "last_card", 0)) < 600:
            return ""
        topics = active_topics(conn)
        seed_cards(conn, topics)
        placeholders = ",".join("?" for _ in topics)
        row = conn.execute(f"""SELECT id, title, url, kind, minutes FROM cards
            WHERE done IS NULL AND topic IN ({placeholders})
            ORDER BY shown IS NOT NULL, shown, minutes > 20, RANDOM() LIMIT 1""", topics).fetchone()
        if row is None:
            return "" if automatic else "Queue finished. Add topics or wait for the next refresh."
        key, title, url, kind, minutes = row
        conn.execute("UPDATE cards SET shown=? WHERE id=?", (now(), key))
        put(conn, "last_card", now())
        card = (f"Brainbreak · {kind} · ~{minutes} min\n{title}\n{url}\n"
                f"Finished? brainbreak done {key}")
        if first_card:
            card += "\n" + SETUP_INVITE
        return card


def leaderboard(conn):
    name = get(conn, "name", DEFAULT_NAME)
    local = dt.datetime.now().astimezone()
    monday = (local - dt.timedelta(days=local.weekday())).date()
    cutoff = int(dt.datetime.combine(monday, dt.time()).timestamp())
    count, minutes = conn.execute(
        "SELECT count(*), coalesce(sum(minutes),0) FROM cards WHERE done>=?", (cutoff,)).fetchone()
    return (f"Brainbreak · personal leaderboard · since Monday\n"
            f"@{name} · {count} finished · ~{minutes} min learning\n"
            f"~{minutes} min of scrolling potentially replaced (based on item lengths).")


def run(conn, args):
    if args == ["interests"]:
        return interests(conn)
    if args == ["setup", "guided"]:
        return start_onboarding(conn)
    if args == ["setup"]:
        return setup_questions(conn)
    if args and args[0] in ("answer", "skip"):
        return answer_onboarding(conn, args)
    if args in (["setup", "--help"], ["setup", "-h"]):
        return setup_questions(conn)
    if args == ["help"] or "--help" in args or "-h" in args:
        return HELP
    parser = argparse.ArgumentParser(prog="brainbreak")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup")
    setup.add_argument("nickname", nargs="?")
    setup.add_argument("topics", nargs="*")
    setup.add_argument("--nickname", dest="new_name")
    setup.add_argument("--topics", dest="new_topics", nargs="+", choices=list(TOPICS))
    setup.add_argument("--feeds", action=argparse.BooleanOptionalAction, default=None)
    done = commands.add_parser("done")
    done.add_argument("id")
    for cmd in ("next", "leaderboard", "refresh"):
        commands.add_parser(cmd)
    opts = parser.parse_args(args)
    if opts.command == "setup":
        nickname = opts.new_name or opts.nickname
        topics = opts.new_topics or opts.topics
        if nickname is None and not topics and opts.feeds is None:
            return setup_questions(conn)
        if nickname is not None and not re.fullmatch(NICKNAME_PATTERN, nickname):
            return "Nickname: 2–24 letters, numbers, underscores, or hyphens."
        if any(topic not in TOPICS for topic in topics):
            return f"Choose from: {', '.join(TOPICS)}."
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            name = nickname or get(conn, "name", DEFAULT_NAME)
            topics = list(dict.fromkeys(topics)) or saved_topics(conn)
            feeds = get(conn, "feeds") == "1" if opts.feeds is None else opts.feeds
            save_preferences(conn, name, topics, feeds)
            conn.execute("DELETE FROM settings WHERE key='onboarding'")
        start_worker(conn)
        return f"Ready, @{name}. Topics: {', '.join(active_topics(conn))}. Feeds: {'on' if feeds else 'off'}.\n{ALL_SET}\n" + next_card(conn)
    if opts.command == "done":
        with conn:
            updated = conn.execute("UPDATE cards SET done=? WHERE id=? AND shown IS NOT NULL AND done IS NULL",
                                   (now(), opts.id)).rowcount
        return "Marked finished. Try brainbreak leaderboard." if updated else "Unknown or already finished card."
    return {"next": next_card, "leaderboard": leaderboard, "refresh": refresh}[opts.command](conn)


def hook(conn, mode, host):
    payload = json.load(sys.stdin)
    if mode == "hook-start":
        apply_installer_preferences(conn, host)
        start_worker(conn)
        return
    prompt = (payload.get("prompt") or "").strip()
    command = re.fullmatch(r"/?leaderboard|/brainbreak:leaderboard|/?brainbreak(?:\s+(.+))?", prompt, re.I)
    if command:
        args = command.group(1)
        try:
            if args and shlex.split(args)[0:1] == ["refresh"]:
                start_worker(conn)
                message = (get(conn, "last_result", "Waiting for first refresh.") + " Weekly refresh only."
                           if get(conn, "feeds") == "1" else "Feeds off. Add --feeds during setup to opt in.")
            else:
                message = run(conn, shlex.split(args) if args else ["leaderboard" if "leaderboard" in prompt.lower() else "next"])
        except (SystemExit, ValueError):
            message = HELP
        # Command belongs to the plugin. Block the normal turn and return its result.
        if host == "claude":
            print(json.dumps({
                "decision": "block",
                "reason": message,
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "suppressOriginalPrompt": True,
                },
            }))
        else:
            print(json.dumps({"systemMessage": message, "continue": False, "stopReason": message}))
    else:
        message = next_card(conn, automatic=True)
        if message:
            print(json.dumps({"systemMessage": message}))


if __name__ == "__main__":
    args = sys.argv[1:]
    mode = args[0] if args else ""
    if mode in ("hook-start", "hook-prompt"):
        try:
            hook(db(), mode, args[1] if len(args) > 1 else "codex")
        except (OSError, ValueError, sqlite3.Error):
            pass  # Never interrupt a coding prompt if local state is unavailable.
    else:
        print(run(db(), args))

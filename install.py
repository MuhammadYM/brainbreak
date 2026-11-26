#!/usr/bin/env python3
"""Install the local Brainbreak marketplace and configure the selected agent."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from uuid import uuid4

from brainbreak import SETUP_DATA, TOPICS, active_topics, db, get, interests, parse_topics

MARKETPLACE = "brainbreak@brainbreak"


def install_plugin(host, root, replace_marketplace=False):
    add = [host, "plugin", "marketplace", "add", str(root)]
    result = subprocess.run(add, text=True, capture_output=True)
    if result.returncode:
        detail = (result.stderr or "") + (result.stdout or "")
        collision = "already added from a different source" in detail
        if host == "codex" and collision and replace_marketplace:
            subprocess.run([host, "plugin", "marketplace", "remove", "brainbreak"], check=True)
            subprocess.run(add, check=True)
        elif host == "codex" and collision:
            raise ValueError(
                "Brainbreak already uses another marketplace source. To switch it to this local checkout, "
                "rerun: python3 install.py codex --replace-marketplace. "
                "This changes only Brainbreak's marketplace source; saved interests and progress stay on disk.")
        else:
            raise ValueError(detail.strip() or f"Marketplace registration failed (exit {result.returncode}).")
    command = "install" if host == "claude" else "add"
    installed = subprocess.run([host, "plugin", command, MARKETPLACE], text=True, capture_output=True)
    if installed.returncode:
        raise ValueError((installed.stderr or installed.stdout or "Plugin installation failed.").strip())


def ask(question, default, parse, default_label=None):
    print(question)
    while True:
        try:
            answer = input(f"Your choice [Enter = {default_label or default}]: ").strip()
        except EOFError:
            return default
        if not answer or answer.lower() == "skip":
            return default
        value = parse(answer)
        if value is not None:
            return value
        print("Choose a listed option or press Enter to skip.")


def topic_answer(answer):
    topics = parse_topics(answer)
    return " ".join(topics) if topics else None


def save_setup(host, settings):
    SETUP_DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", dir=SETUP_DATA, delete=False) as temporary:
        path = Path(temporary.name)
        json.dump(settings, temporary)
    try:
        path.replace(SETUP_DATA / f"setup-{host}.json")
    finally:
        path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", choices=("claude", "codex"))
    parser.add_argument("--defaults", action="store_true", help="Skip all questions and use the defaults")
    parser.add_argument("--replace-marketplace", action="store_true",
                        help="Switch an existing Codex Brainbreak marketplace to this local checkout")
    args = parser.parse_args()
    host = args.agent
    root = Path(__file__).resolve().parent
    try:
        install_plugin(host, root, args.replace_marketplace)

        with db() as conn:
            topics = " ".join(active_topics(conn))
            if not args.defaults:
                label = "Everything" if set(topics.split()) == set(TOPICS) else " + ".join(t.title() for t in topics.split())
                topics = ask("What are you interested in?\n"
                             "Coding · Design · Science · Math · Everything\nPick one or more.",
                             topics, topic_answer, default_label=label)
            save_setup(host, {"revision": uuid4().hex, "topics": topics.split(),
                              "name": get(conn, "name", "guest"), "feeds": get(conn, "feeds") == "1"})
            result = interests(conn, topics)
    except KeyboardInterrupt:
        parser.exit(130, "\nSetup canceled. If installed, Brainbreak will use its current preferences.\n")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Brainbreak setup failed: {error}\n")

    print(f"\n{result}")
    print(f"\nReady for chat. Open a new {'Claude Code' if host == 'claude' else 'Codex'} session.")


if __name__ == "__main__":
    main()

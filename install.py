#!/usr/bin/env python3
"""Install the local Brainbreak marketplace and configure the selected agent."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
from uuid import uuid4

from brainbreak import ALL_SET, DEFAULT_NAME, NICKNAME_PATTERN, SETUP_DATA, TOPICS

MARKETPLACE = "brainbreak@brainbreak"


def ask(question, default, parse):
    while True:
        try:
            answer = input(f"{question} [Enter/skip = {default}]: ").strip()
        except EOFError:
            return default
        if not answer or answer.lower() == "skip":
            return default
        value = parse(answer)
        if value is not None:
            return value
        print("Choose a listed option or press Enter to skip.")


def topic_answer(answer):
    topics = list(dict.fromkeys(answer.lower().replace(",", " ").split()))
    return " ".join(topics) if topics and all(topic in TOPICS for topic in topics) else None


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
    args = parser.parse_args()
    host = args.agent
    root = Path(__file__).resolve().parent
    command = "install" if host == "claude" else "add"
    try:
        subprocess.run([host, "plugin", "marketplace", "add", str(root)], check=True)
        subprocess.run([host, "plugin", command, MARKETPLACE], check=True)

        topics, name, feeds = " ".join(TOPICS), DEFAULT_NAME, "no"
        if not args.defaults:
            print("\nBrainbreak setup. Press Enter or type skip at any question.")
            topics = ask(f"1/3 Which topics? ({', '.join(TOPICS)})", topics, topic_answer)
            name = ask("2/3 What nickname should appear on your leaderboard? (2–24 letters, numbers, _ or -)",
                       name, lambda answer: answer if re.fullmatch(NICKNAME_PATTERN, answer) else None)
            feeds = ask("3/3 Fetch fresh links weekly? (yes/no)", feeds,
                        lambda answer: {"y": "yes", "yes": "yes", "n": "no", "no": "no"}.get(answer.lower()))
        save_setup(host, {"revision": uuid4().hex, "topics": topics.split(), "name": name, "feeds": feeds == "yes"})
    except KeyboardInterrupt:
        parser.exit(130, "\nSetup canceled. If installed, Brainbreak will use its current preferences.\n")
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Brainbreak setup failed: {error}\n")

    print(f"\nAll set! Start a new {'Claude Code' if host == 'claude' else 'Codex'} session.")
    if host == "codex":
        print("Review and trust Brainbreak's hooks in /hooks.")
    print(ALL_SET.removeprefix("All set! "))


if __name__ == "__main__":
    main()

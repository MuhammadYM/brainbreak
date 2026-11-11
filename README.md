# Brainbreak · Codex and Claude Code prototype

When you send a coding prompt, Brainbreak offers a read or video from your queue while your coding agent works. The prototype tests whether one timely suggestion can replace reaching for your phone.

## Install with guided setup

Clone the repository and run the installer for your agent. Python 3.9+ is required.

```sh
gh repo clone MuhammadYM/brainbreak
cd brainbreak
python3 install.py claude
# For Codex, use: python3 install.py codex
```

After installing, Brainbreak asks for topics, a nickname, and whether to fetch fresh links weekly, one at a time. Press Enter or type `skip` at any question. Add `--defaults` to skip all three. Defaults are all topics, @guest, and feeds off.

Start a new agent session after setup. In Codex, review and trust the hooks using `/hooks`. Send a regular prompt for a card or type `brainbreak --help` for commands. Rerunning the installer applies the new choices at the next session start and keeps completed cards.

## Install directly from the marketplace

Install from your agent’s marketplace to answer the setup questions in chat.

**Claude Code**

```sh
claude plugin marketplace add MuhammadYM/brainbreak
claude plugin install brainbreak@brainbreak
```

**Codex**

```sh
codex plugin marketplace add MuhammadYM/brainbreak
codex plugin add brainbreak@brainbreak
```

Start a new session. In Codex, review and trust the hooks using `/hooks`. Your first coding prompt still runs and Brainbreak shows question 1 of 3. Answer with `brainbreak answer <value>`, skip a question with `brainbreak skip`, or finish with `brainbreak skip all`. Skipping keeps the defaults for the remaining questions. Send `brainbreak setup` to see your current question again.

## Try a local checkout

From this folder, with Python 3.9+:

```sh
python3 brainbreak.py next
python3 brainbreak.py setup
python3 brainbreak.py leaderboard
```

This terminal preview uses its own local profile. Set `BRAINBREAK_DATA` to a scratch directory if you want to keep it isolated.

## Install from a local checkout in Codex

From this folder:

```sh
codex plugin marketplace add "$PWD"
codex plugin add brainbreak@brainbreak
```

Start a new Codex session and review/trust Brainbreak's two hooks (in CLI, use `/hooks`). In Codex desktop you can also restart, open Plugins, and install **Brainbreak** from **Brainbreak**. Python 3.9+ must be on the hook's PATH.

## Install from a local checkout in Claude Code

From this folder:

```sh
claude plugin marketplace add "$PWD"
claude plugin install brainbreak@brainbreak
```

Start a new Claude Code session. For a one-session preview, run `claude --plugin-dir "$PWD"` instead. Claude Code registers `/brainbreak:leaderboard` in its command menu.

## Chat commands

Use these in either host:

| Message | Result |
| --- | --- |
| `brainbreak --help` | See the commands and what they do. |
| `brainbreak setup` | Show your current question or view your saved settings. |
| `brainbreak answer <value>` | Answer the current question. |
| `brainbreak skip` | Keep the default for this question. |
| `brainbreak skip all` | Finish setup with defaults for the remaining questions. |
| `brainbreak setup --topics coding math --nickname sam` | Answer either or both questions to change your preferences. |
| `brainbreak setup --feeds` | Opt into weekly public feeds. Use `--no-feeds` to turn them off. |
| `brainbreak next` | Get a card immediately. |
| `brainbreak done <id>` | Log a finished card. Its ID appears on the card. |
| `brainbreak leaderboard` | Show this week's personal totals. In Claude Code use `/brainbreak:leaderboard`. In Codex try `/leaderboard`. |
| `brainbreak refresh` | Check or start a due refresh. |

## How it works

- Built-in articles and videos work immediately. Install the plugin to enable automatic suggestions. Suggestions appear at most once per 10 minutes on regular prompts. Brainbreak never fetches content during a regular prompt.
- With feeds enabled, setup and new Codex sessions can start a background refresh. It checks one public feed per chosen topic, at most once per rolling seven days, even if a fetch fails. The app needn't stay open on a timer; the next session starts any due refresh. Changing interests updates the starter queue immediately.
- A local SQLite file stores the nickname, interests, queue, and completions. Each host uses its own profile by default. To share a profile, launch both hosts with `BRAINBREAK_DATA` set to the same absolute path. No email, account, API key, model calls, or public rankings. Feed publishers get ordinary requests, never your prompts or nickname.
- The leaderboard counts cards you mark finished since Monday. Time estimates come from card lengths. Scroll time replaced assumes you would otherwise have scrolled for the same amount of time.

To stop suggestions, disable Brainbreak in your host's plugin manager.

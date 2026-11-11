# Brainbreak

Get a short article or video while Claude Code or Codex works. Pick your interests once, then use your reading queue during coding breaks.

## Install

You need Python 3.9 or later and access to this private GitHub repo. Run the command for your agent in a terminal.

**Claude Code**

```sh
claude plugin install brainbreak --marketplace MuhammadYM/brainbreak
```

**Codex**

```sh
codex plugin marketplace add MuhammadYM/brainbreak && codex plugin add brainbreak@brainbreak
```

## Start using Brainbreak

1. Open a new agent session. In the Codex CLI, type `/hooks` and trust the Brainbreak hooks.
2. Send your first coding prompt. Brainbreak asks about interests, a nickname, and weekly updates, one question at a time.
3. Answer each question, or send `brainbreak skip all` to start as @guest with all topics and weekly updates off.

Once Brainbreak says **All set!**, send a coding prompt for a suggestion or type `brainbreak next` to get one right away.

| Type in chat | What it does |
| --- | --- |
| `brainbreak --help` | Show all commands. |
| `brainbreak setup` | Resume setup or see your current settings. |
| `brainbreak skip` | Keep the default for the current question. |
| `brainbreak done <id>` | Mark a card finished. Find its ID on the card. |
| `brainbreak leaderboard` | See your weekly progress and estimated scroll time replaced. |

Brainbreak stores your settings and progress on your device. If you enable weekly updates, Brainbreak checks public feeds in the background. It uses the cached queue during coding prompts.

<details>
<summary>Install from a local checkout or ZIP</summary>

Open a terminal in the Brainbreak folder. Run `python3 install.py claude` or `python3 install.py codex` to install and answer the setup questions in the terminal. Add `--defaults` to skip the questions. Then open a new agent session.

To try a card without installing the plugin, run `python3 brainbreak.py next` in the same folder.

</details>

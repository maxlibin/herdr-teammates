# herdr-teammates

Show each [Claude Code agent-team](https://code.claude.com/docs/en/agent-teams) teammate in its own [herdr](https://herdr.dev) pane.

![A team lead on the left with three teammates stacked on the right](docs/screenshot.png)

*Rendered from the terminal output of a real four-session team.*

Claude Code can split teammates into panes in tmux and iTerm2 only. This herdr plugin answers Claude Code's tmux commands with herdr panes, so you don't need tmux.

- The lead stays on the left; teammates stack evenly on the right.
- Each pane is titled with the teammate's name.
- A pane closes when its teammate finishes and stays open if it fails.
- Your Claude Code settings are not modified.

## Install

Needs herdr 0.9.5+, Claude Code and Python 3.9+.

```sh
herdr plugin install maxlibin/herdr-teammates
```

Bind a key in `~/.config/herdr/config.toml`, then run `herdr server reload-config`:

```toml
[[keys.command]]
key = "prefix+t"
type = "plugin_action"
command = "maxlibin.herdr-teammates.open"
description = "Claude team"
```

## Use

Press `prefix+t`. A new tab opens in the current pane's folder with a team lead. Then ask it, for example:

- "Create two teammates named `api-review` and `tests` to review this project"
- "Add a teammate named `docs`"
- "Shut down the `tests` teammate"

To pass Claude arguments, clone this repository and run `bin/herdr-teammates --model sonnet` in a herdr pane.

## Limitations

- Agent teams are experimental, and the tmux commands Claude Code sends are undocumented, so an update can break this plugin. Tested with Claude Code 2.1.358 on macOS; Linux is untested.
- Unsupported tmux calls fail with an error and are logged in `~/.local/state/herdr-teammates/`. A few such errors at startup are expected.
- Real tmux commands don't work inside the lead's session.
- Claude Code applies some agent definition fields differently in split panes. See [its documentation](https://code.claude.com/docs/en/agent-teams).

## Test

Inside a herdr pane:

```sh
python3 -m unittest discover tests
```

## Licence

MIT

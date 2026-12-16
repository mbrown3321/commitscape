# commitscape

**A year of your GitHub contributions, replayed as terminal art.**

![commitscape demo](https://raw.githubusercontent.com/mbrown3321/commitscape/main/docs/demo.gif)

commitscape turns a GitHub contribution calendar into two animated scenes:

- **Landscape**: the year becomes a mountain range under a sky that goes from dusk to night. Busy weeks rise into snow-capped peaks, quiet stretches sink into sea, a hazy ridge in the distance traces the monthly trend, and the sun arcs across the sky as the year replays.
- **Starfield**: every day becomes a star in a two-armed spiral galaxy that grows outward from January. Busier days shine brighter, the newest star flares, and the whole thing twinkles.

| Landscape (`dusk`) | Starfield (`night`) |
| --- | --- |
| ![Landscape view](https://raw.githubusercontent.com/mbrown3321/commitscape/main/docs/landscape.svg) | ![Starfield view](https://raw.githubusercontent.com/mbrown3321/commitscape/main/docs/starfield.svg) |

Built with [Textual](https://github.com/Textualize/textual). It runs offline on bundled sample data, so you can try it without a network connection or a token.

## Install

Requires Python 3.9+.

```bash
pipx install commitscape
```

Or the latest code from GitHub: `pipx install git+https://github.com/mbrown3321/commitscape`.

From a checkout:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

## Run

```bash
commitscape                    # you, if logged in with `gh` or GITHUB_TOKEN is set
commitscape --offline          # bundled sample data, no token or network needed
commitscape torvalds           # anyone's last 365 days
commitscape octocat --year 2025 --view starfield --theme night
commitscape --print --view landscape --width 100 --height 24   # one frame to stdout, no TUI
```

The animated app needs a real terminal. When output goes to a pipe or a non-terminal "run" box, commitscape prints one finished frame instead.

Run `commitscape --help` to see every option.

### Getting live data

Contribution calendars are only available from GitHub's GraphQL API, and that API needs a token. commitscape checks these places, in order:

1. The `GITHUB_TOKEN` or `GH_TOKEN` environment variable.
2. The output of `gh auth token`, if the [GitHub CLI](https://cli.github.com) is installed and logged in.

A token with no scopes is enough to read public data. commitscape sends the token only to `api.github.com` and never writes it to disk. Responses are cached for an hour in `~/.cache/commitscape/` (or under `$XDG_CACHE_HOME`); pass `--no-cache` to refetch.

With no username, commitscape asks GitHub whose token it has and shows that account. Without a token it uses the sample. If a fetch fails (no network, unknown user), the TUI tells you why and falls back to the sample data. `--print` exits with an error instead.

## Keys

| Key | Action |
| --- | --- |
| `space` | play / pause the replay |
| `r` | replay from the start |
| `←` `→` | scrub one week back / forward |
| `+` `-` | faster / slower (0.5x to 8x) |
| `tab`, `1`, `2` | switch view (landscape / starfield) |
| `t` | cycle theme: `dusk`, `night`, `github`, `paper` |
| `s` | save an SVG screenshot to the current directory |
| `q` | quit |

## Making a README GIF

[`docs/demo.tape`](https://github.com/mbrown3321/commitscape/blob/main/docs/demo.tape) is a [vhs](https://github.com/charmbracelet/vhs) script. It replays the landscape, switches theme, then shows the starfield forming, all from the offline sample. From the repo root, after the install steps above:

```bash
brew install vhs   # or see the vhs README for other platforms
vhs docs/demo.tape # writes docs/demo.gif
```

The GIF at the top of this README was made this way.

## Development

```bash
.venv/bin/python -m unittest discover tests
.venv/bin/python scripts/make_sample.py   # regenerate the fictional sample year
```

Layout:

```
src/commitscape/
  __main__.py   CLI and --print mode
  app.py        Textual app: replay loop, header, scrubber, key bindings
  render.py     pure renderers (activity, progress, frame, size, theme) -> rich Text
  data.py       GraphQL fetch, token lookup, cache, stats, bundled sample
  themes.py     color themes
  data/sample.json
```

The renderers do not depend on Textual, so adding a view means writing one function and registering it in `RENDERERS`.

## Roadmap

- GIF and animated-SVG export built in (`--export demo.gif`)
- Compare two users side by side, or two years in one landscape
- More views: a city skyline where repos are buildings, a garden that grows day by day
- Weather in the landscape from issues and pull requests
- Releases on PyPI and Homebrew

## Releasing

Releases go to [PyPI](https://pypi.org/project/commitscape/) through GitHub Actions with trusted publishing (no API tokens). Bump `version` in `pyproject.toml` and `src/commitscape/__init__.py`, push, then:

```bash
gh release create v0.1.1 --generate-notes
```

## License

[MIT](https://github.com/mbrown3321/commitscape/blob/main/LICENSE)

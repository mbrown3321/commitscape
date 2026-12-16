# Records docs/demo.gif for the README. Needs vhs: https://github.com/charmbracelet/vhs
# Run from the repo root after installing commitscape into .venv:
#   vhs docs/demo.tape
# Uses the bundled offline sample, so no token or network is needed.

Output docs/demo.gif

Set Shell "bash"
Set FontSize 14
Set Width 1200
Set Height 680
Set Padding 12
Set Framerate 24
Set TypingSpeed 40ms
Env COLORTERM "truecolor"

Hide
Type "source .venv/bin/activate && clear"
Enter
Show

# Landscape: replay the year at 2x, then hold the finished frame
Type "commitscape --offline --theme dusk"
Enter
Sleep 1s
Type "+"
Sleep 7s

# Switch theme to night on the finished landscape
Type "t"
Sleep 2s

# Starfield: replay the galaxy forming
Type "2"
Type "r"
Sleep 7s

# Scrub back a few weeks and forward again
Left 4
Sleep 1s
Right 4
Sleep 2s

Type "q"
Sleep 500ms

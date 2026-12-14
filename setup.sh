#!/bin/bash
# Installs what the pocketKnife apps need. Safe to run again: it skips what you already have.
#   bash setup.sh                  everything
#   bash setup.sh shrink pdfkit    only what those tools need
#   bash setup.sh --check          show what is missing, install nothing
# Written for the bash 3.2 that ships with macOS.

TOOLS="mediafetch shrink scribe sweep ports reporadar photoprep pdfkit stems"

needs() {  # tool -> Homebrew formulae
  case "$1" in
    mediafetch) echo "python yt-dlp ffmpeg deno" ;;
    shrink) echo "python ffmpeg" ;;
    scribe) echo "python ffmpeg whisper-cpp" ;;
    sweep|ports|reporadar) echo "python" ;;
    photoprep) echo "python exiftool imagemagick" ;;
    pdfkit) echo "python qpdf ghostscript" ;;
    stems) echo "python ffmpeg pipx" ;;
  esac
}

command_of() {  # formula -> the command it provides
  case "$1" in
    python) echo python3 ;;
    whisper-cpp) echo whisper-cli ;;
    imagemagick) echo magick ;;
    ghostscript) echo gs ;;
    *) echo "$1" ;;
  esac
}

# Look only where the apps look (not /usr/bin, whose python3 may be an empty placeholder).
have() {
  for dir in "$PREFIX/bin" /opt/homebrew/bin /usr/local/bin "$HOME/.local/bin" /opt/local/bin; do
    [ -x "$dir/$1" ] && return 0
  done
  return 1
}

main() {
  check=0 chosen=""
  for arg in "$@"; do
    case "$arg" in
      --check) check=1 ;;
      -h|--help) echo "Usage: bash setup.sh [--check] [tool ...]"; echo "Tools: $TOOLS"; return 0 ;;
      *) case " $TOOLS " in
           *" $arg "*) chosen="$chosen $arg" ;;
           *) echo "Unknown tool: $arg"; echo "Tools: $TOOLS"; return 2 ;;
         esac ;;
    esac
  done
  [ -n "$chosen" ] || chosen="$TOOLS"

  BREW="$(command -v brew)"
  [ -n "$BREW" ] || for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && BREW="$b" && break; done
  if [ -z "$BREW" ]; then
    echo "Homebrew is needed first. Install it from https://brew.sh, then run this again."
    return 1
  fi
  PREFIX="$("$BREW" --prefix)"

  formulae="" stems=0
  for tool in $chosen; do
    [ "$tool" = stems ] && stems=1
    for f in $(needs "$tool"); do
      case " $formulae " in *" $f "*) ;; *) formulae="$formulae $f" ;; esac
    done
  done

  missing="" failed=""
  for f in $formulae; do
    if have "$(command_of "$f")"; then echo "  ok       $f"; else echo "  missing  $f"; missing="$missing $f"; fi
  done
  demucs=0
  if [ "$stems" = 1 ]; then
    if have demucs; then echo "  ok       demucs"; else echo "  missing  demucs"; demucs=1; fi
  fi

  if [ "$check" = 1 ]; then
    [ -z "$missing" ] && [ "$demucs" = 0 ]
    return
  fi

  # one at a time, so that one failure does not stop the rest
  for f in $missing; do
    echo; echo "Installing $f..."
    "$BREW" install "$f" </dev/null || failed="$failed $f"
  done
  if [ "$demucs" = 1 ]; then
    echo; echo "Installing demucs (a large download)..."
    pipx="$PREFIX/bin/pipx"
    [ -x "$pipx" ] || pipx="$(command -v pipx)"
    # Demucs has no builds for the newest Python yet, so give it Python 3.12.
    py="$PREFIX/opt/python@3.12/bin/python3.12"
    [ -x "$py" ] || "$BREW" install python@3.12 </dev/null
    if [ -n "$pipx" ] && [ -x "$py" ]; then
      "$pipx" uninstall demucs >/dev/null 2>&1 </dev/null  # clear a half-made earlier install
      "$pipx" install --python "$py" demucs </dev/null || failed="$failed demucs"
    else
      failed="$failed demucs"
    fi
  fi

  echo
  if [ -n "$failed" ]; then
    echo "Could not install:$failed"
    echo "Scroll up to see why, then run this again."
    case "$failed" in *demucs*)
      [ "$(uname -m)" = x86_64 ] && echo "Note: Demucs does not publish everything it needs for Intel Macs." ;;
    esac
    return 1
  fi
  echo "All set."
}

main "$@"

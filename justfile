import? 'adamghill.justfile'
import? '../dotfiles/just/justfile'

src := "src/dj_typed_settings"

# List commands
_default:
    just --list --unsorted --justfile {{ justfile() }} --list-heading $'Available commands:\n'

# Grab default `adamghill.justfile` from GitHub
fetch:
  curl https://raw.githubusercontent.com/adamghill/dotfiles/master/just/justfile > adamghill.justfile

# Update the schema and defaults to the newest version of Django
generate:
  uv run --upgrade scripts/generate_schema.py

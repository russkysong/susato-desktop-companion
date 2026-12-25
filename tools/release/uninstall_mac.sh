#!/bin/sh
# Removes the app from Applications, with its login start and saved settings.
# A copy that runs from the project folder is left alone, and so are the settings it uses.
name="Susato Desktop Companion"
state="$HOME/.coding-pet"
agent="$HOME/Library/LaunchAgents/com.codingpet.desktop.plist"
found=""

for folder in "${SUSATO_APPLICATIONS:-/Applications}" "$HOME/Applications"; do
    app="$folder/$name.app"
    [ -d "$app" ] || continue
    found=yes
    pid=$(cat "$state/pet.pid" 2>/dev/null)
    case "$pid" in
        "" | *[!0-9]*) ;;
        *)
            case "$(ps -o command= -p "$pid" 2>/dev/null)" in
                "$app/"*)
                    kill "$pid"
                    for _ in 1 2 3 4 5 6 7 8 9 10; do
                        kill -0 "$pid" 2>/dev/null || break
                        sleep 0.3
                    done
                    ;;
            esac
            ;;
    esac
    if grep -qF "$app/" "$agent" 2>/dev/null; then rm -f "$agent"; fi
    rm -rf "$app" || exit 1
done

[ -n "$found" ] || { echo "not found"; exit 0; }
pid=$(cat "$state/pet.pid" 2>/dev/null)
if [ ! -e "$agent" ] && ! { [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; }; then
    rm -rf "$state"
fi
echo "removed"

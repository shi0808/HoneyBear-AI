#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$PWD" = "$HOME/honeybear" || { echo 'Install in ~/honeybear'; exit 1; }
umask 077
mkdir -p run luna-empty "$HOME/.config/systemd/user" "$HOME/.config/honeybear"
chmod 700 run luna-empty
codex login status
codex_path="$(command -v codex)"
case "$codex_path" in /*) ;; *) echo 'Expected an absolute path to Codex'; exit 1 ;; esac
printf 'HONEYBEAR_CODEX=%s\nPATH=%s:/usr/local/bin:/usr/bin:/bin\n' "$codex_path" "$(dirname "$codex_path")" > "$HOME/.config/honeybear/runtime.env"
install -m 600 honeybear-luna.service "$HOME/.config/systemd/user/honeybear-luna.service"
systemctl --user daemon-reload
systemctl --user enable honeybear-luna.service
systemctl --user restart honeybear-luna.service
for i in 1 2 3 4 5; do
  if systemctl --user is-active --quiet honeybear-luna && test -S run/luna.sock; then exit 0; fi
  sleep 1
done
exit 1

#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
test "$PWD" = "$HOME/honeybear" || { echo 'Copy server/ contents to ~/honeybear first'; exit 1; }
test "$(id -u)" != 0 || { echo 'Run as a non-root user'; exit 1; }
command -v codex >/dev/null || { echo 'Install Codex CLI first'; exit 1; }
codex login status
docker compose version
if [ ! -e .env ]; then
  printf 'BEAR_UID=%s\nBEAR_GID=%s\n' "$(id -u)" "$(id -g)" > .env
fi
export BEAR_UID="$(id -u)" BEAR_GID="$(id -g)"
mkdir -p data models/sherpa
for f in model.int8.onnx tokens.txt; do
  if [ ! -s "models/sherpa/$f" ]; then
    curl -fSL --retry 3 "https://modelscope.cn/models/pengzhendong/sherpa-onnx-sense-voice-zh-en-ja-ko-yue/resolve/master/$f" -o "models/sherpa/$f.part"
    mv "models/sherpa/$f.part" "models/sherpa/$f"
  fi
done
echo 'c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51  models/sherpa/model.int8.onnx
f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc  models/sherpa/tokens.txt' | sha256sum -c -
if [ ! -e data/.config.yaml ]; then
  cp config.yaml data/.config.yaml
fi
python3 - <<'PY'
import yaml
with open('data/.config.yaml') as f:
    c = yaml.safe_load(f)
if (c["selected_module"]["LLM"] != "Luna" or c["selected_module"].get("VLLM")
        or c["LLM"] != {"Luna": {"type": "honey_luna", "model_name": "gpt-6-luna"}}):
    raise SystemExit("Update data/.config.yaml to the single Luna provider before deployment.")
PY
docker compose config -q
sh install-luna.sh
docker compose up -d --force-recreate voice

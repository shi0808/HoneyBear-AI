#!/bin/bash
set -euo pipefail
: "${BEAR_LAN:?Set BEAR_LAN to the bridge private IPv4 address}"
python /device/prepare.py --lan "$BEAR_LAN" --dest /work/firmware
cd /work/firmware
python scripts/build.py waveshare/esp32-s3-touch-lcd-1.83 --name honeybear-1.83 --language zh-CN --wake-word honeybear --wake-word-display-name 你好奶糖 --zip
grep -q '^CONFIG_LANGUAGE_ZH_CN=y' sdkconfig
grep -q '^CONFIG_USE_CUSTOM_WAKE_WORD=y' sdkconfig
grep -Fxq "CONFIG_OTA_URL=\"http://$BEAR_LAN:18080/xiaozhi/ota/\"" sdkconfig
cp build/merged-binary.bin /out/HoneyBear-S3-1.83-zh.bin
cp build/flash_args /out/flash_args.txt
cp releases/*honeybear*.zip /out/
cd /out
sha256sum HoneyBear-S3-1.83-zh.bin > SHA256SUMS

<div align="center">

# HoneyBear AI · 奶糖熊

一只会说普通话、记住偏好、对轻拍和摇晃做出反应的桌面小熊。

<img src="enclosure/CAD-preview.png" width="400" alt="奶糖熊 EC1 外壳的 CAD 装配渲染，米白熊身、爱心和黑色屏幕">

**[复制为自己的项目](https://github.com/shi0808/HoneyBear-AI/generate)**　·　[部署服务器](#server)　·　[网页试聊](#web)　·　[硬件与烧录](#board)　·　[3D 打印](#print)　·　[下载外壳 ZIP](https://github.com/shi0808/HoneyBear-AI/releases/download/ec1-v1/HoneyBear-EC1-v1-print.zip)

</div>

上图是 EC1 试制外壳的 CAD 渲染。颜色和屏幕表情为效果示意，尚未完成实机装配。没有开发板也可以先在电脑上用麦克风试聊。

> **需要自行部署。** 本仓库不提供共享服务器、模型账号或预设的 SSH 地址。对话固定使用 `gpt-6-luna`，没有备用模型。服务端通过你自己的 Codex 登录调用模型，消耗该账号的可用额度。请先确认账号可以使用这个型号。

## 先选一条体验路线

| 想做什么 | 准备什么 | 第一步 |
| --- | --- | --- |
| 体验文字与语音 | 自己的 Linux 主机、电脑、麦克风 | [部署语音服务](#server)，再[启动网页](#web) |
| 做一只会说话的实体熊 | 上述环境、微雪 S3 1.83、USB-C 数据线、2.4 GHz Wi-Fi | [确认型号并编译](#board) |
| 只想打印或改外壳 | 微雪原装黑壳模组、切片软件、打印机 | [下载试片](enclosure/STL/00_fit_test.stl)，无需启动软件 |
| 复用部分代码 | 按需复制目录，保留对应许可 | [查看模块与许可](#reuse) |

```mermaid
flowchart LR
  W["本机网页"] <-->|"本机回环"| B["电脑上的 Node.js 桥"]
  E["ESP32-S3"] <-->|"可信 Wi-Fi · 18080"| B
  B <-->|"SSH 隧道"| S["自有 Linux 主机 · 小智语音服务"]
  S -->|"语音转文字"| A["本机 SenseVoice"]
  A --> L["Codex · GPT-6 Luna"]
  L -->|"按句输出"| T["EdgeTTS 晓晓"]
  T -->|"语音"| S
```

**这版需要电脑桥在线。** 服务器处理语音识别、记忆和对话，电脑通过 SSH 转发流量。开发板连接电脑的局域网地址。关闭电脑桥后，开发板无法访问语音服务。不需要给服务器开放语音服务公网端口。

<a id="server"></a>
## 1 · 在自己的 Linux 主机上部署

先点页面顶部的 **Use this template → Create a new repository**。在服务器和电脑各克隆一份自己的仓库。以下命令从仓库根目录执行。

**服务器环境**　普通 Linux 用户、用户级 systemd、Docker Engine 和 Compose v2、Python 3.10+、PyYAML、curl、可执行的 [Codex CLI](https://developers.openai.com/codex/cli/)。脚本使用 `/usr/bin/python3`，用户须能运行 Docker。已适配的 Codex CLI 版本为 `0.177.4`，升级后请复测 app-server 协议。

1. 建议用独立的 Linux 用户，在服务器上完成自己的 Codex 登录。服务使用临时只读会话，关闭插件、命令执行、网页搜索和多智能体。如果当前 Codex 用户配置了外部 MCP 服务器，初始化会被拒绝。
2. 把服务端文件复制到当前用户的 `~/honeybear`。首次安装请选择空目录。不要把个人账号目录、密钥或本机 `.env` 复制进去。
3. 执行部署脚本。首次运行会下载并校验识别模型、生成私有配置、启用用户服务和启动语音容器。

```bash
codex login
codex login status
docker compose version
python3 -c 'import yaml'
systemctl --user status --no-pager

mkdir -p "$HOME/honeybear"
cp server/*.py server/*.sh server/*.yaml server/*.service "$HOME/honeybear/"
cd "$HOME/honeybear"
sh setup.sh
docker compose ps
systemctl --user is-active honeybear-luna
```

容器应显示 `healthy`，用户服务应显示 `active`。需要退出 SSH 后持续运行时，按主机管理员的策略为当前用户启用 `loginctl enable-linger "$USER"`。服务使用同机私有 Unix 套接字。检查语音端口只绑定 `127.0.0.1`。

```bash
ss -lnt | grep -E ':(18000|18003) '
journalctl --user -u honeybear-luna -n 10 --no-pager
```

在服务器的**仓库根目录**运行下列命令可测试 OTA、鉴权、Luna 和 Opus 语音。测试会消耗模型额度。

```bash
docker compose --project-directory "$HOME/honeybear" -f "$HOME/honeybear/compose.yaml" exec -T voice python - < tests/cloud.py
```

<details>
<summary>修改角色、音色、网络和服务状态</summary>

- 首次启动从 [server/config.yaml](server/config.yaml) 复制到 `~/honeybear/data/.config.yaml`。修改运行配置中的 `prompt` 或 `TTS.EdgeTTS.voice`，在 `~/honeybear` 运行 `docker compose restart voice`。重新运行安装脚本会重建语音容器，保留原有运行配置。
- 服务默认使用主机网络。需要配置出站代理时，把自己的环境变量放进主机上的 `~/.config/honeybear/luna.env`，权限设为 `600`，再运行 `systemctl --user restart honeybear-luna`。请勿提交这个文件。
- 若系统无法使用默认镜像仓库，检查 [compose.yaml](server/compose.yaml) 中的镜像摘要，在服务器本地的 `~/honeybear/.env` 设置可信的 `XIAOZHI_IMAGE`。保留安装脚本写入的 UID、GID。这份文件与电脑桥的配置独立。
- 查看错误可用 `docker compose logs --tail 60 voice`。日志可能包含对话或设备信息，分享前请先脱敏。
- 临时停用时运行 `docker compose stop voice` 和 `systemctl --user stop honeybear-luna`。恢复用对应的 `start` 命令。

</details>

<a id="web"></a>
## 2 · 启动电脑桥和网页

![网页操作示意，左侧可点按小熊表情，右侧可发送文字或点击说话](docs/images/desktop.svg)

*网页操作示意。左侧模拟动作，不会控制实体开发板。*

电脑需要 Node.js 22+、npm 和 OpenSSH。先在本机 SSH 配置中设置一个指向自己服务器的别名，例如 `my-bear`。指定自己的主机、用户名、端口和 IdentityFile。用 `ssh my-bear` 核实主机指纹，确认可使用密钥非交互登录且服务器允许本地端口转发。

在项目根目录把 [配置样例](.env.example) 复制为 `.env`。首次只填第一项即可。已有配置时不用重复复制。

```dotenv
BEAR_SSH_HOST=my-bear
BEAR_SSH_KEY=
BEAR_LAN=
BEAR_DEVICE=
```

| 字段 | 填写内容 |
| --- | --- |
| `BEAR_SSH_HOST` | 必填。自己的 SSH 别名或 `用户名@主机名`，不含 URL 前缀 |
| `BEAR_SSH_KEY` | 可选。私钥文件的绝对路径，留空使用 OpenSSH 配置。不要填写私钥内容 |
| `BEAR_LAN` | 实物模式才填。电脑和开发板互通的私网 IPv4 地址 |
| `BEAR_DEVICE` | 实物模式才填。开发板的 Wi-Fi STA MAC，六组十六进制数用英文冒号分隔 |

**Windows**　双击 `start.cmd`，停止时双击 `stop.cmd`。修改 `.env` 后先停止再启动。**macOS / Linux**　在仓库根目录运行以下命令，用 Ctrl+C 停止。

```bash
npm ci --ignore-scripts
npm start
```

打开 [本地对话页](http://127.0.0.1:18080/)，先发“你叫什么名字？”，再点“点击说话”，允许麦克风，讲完点“结束说话”。单次录音最长 20 秒。试说“记住我喜欢恐龙故事”，点“新对话”后问“我喜欢什么故事？”。

**隐私和访问范围**　音频会发送到你的服务器识别。对话和相关偏好会交给 OpenAI，回答文本交给 EdgeTTS 合成。偏好保存在 `data/honeybear.sqlite3`，按设备隔离。说“忘掉所有记忆”会删除当前设备保存的偏好，已有会话上下文与外部服务日志不在删除范围。请勿输入敏感信息。电脑端口 18000、18003、18080 须可用。

<a id="board"></a>
## 3 · 开发板与固件

| 配件 | 规格和用途 |
| --- | --- |
| 微雪 ESP32-S3-Touch-LCD-1.83 | 16 MB Flash、8 MB PSRAM、240 × 284 触摸屏。使用板载麦克风、扬声器与惯性传感器 |
| USB-C 数据线 | 烧录和供电。装入外壳时建议选小插头软线 |
| 2.4 GHz Wi-Fi | 开发板和电脑须能在可信局域网互通，访客网络可能隔离设备 |
| 可选的 EC1 外壳 | 预留的是原装黑壳模组尺寸，裸 PCB 或其他屏幕型号要重新核对 |

[微雪开发板实物与接口标注图](https://docs.waveshare.net/assets/images/ESP32-S3-Touch-LCD-1.83_introduce-c228ba6d39c4e29449fd77157dca17a7.webp) · [硬件手册](https://docs.waveshare.net/ESP32-S3-Touch-LCD-1.83/) · [厂商烧录说明](https://docs.waveshare.net/ESP32-S3-Touch-LCD-1.83/Firmware-Flashing/)

![竖屏测试、横放模组和试片方向](docs/images/hardware.svg)

> **先确认方向。** 固件界面为 240 × 284 竖屏。EC1 外壳按横放设计。第二幅图中的箭头表示旋转后画面会侧向，第三幅为适配目标。安装前需同步核对显示旋转、界面布局与触摸坐标。建议先裸机调试，再打试片。

### 3.1 确认串口和备份

用数据线接入电脑，在设备管理器确认串口。以下以 Windows PowerShell、[esptool 5](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/installation.html) 为例。无法连接时，按住 BOOT 重新上电，设备出现后松开并重新确认串口。

```powershell
$Port = Read-Host '输入实际串口，例如 COM7'
esptool --chip esp32s3 --port $Port flash-id
```

只在确认 **ESP32-S3 且 Flash 为 16 MB** 后继续。记下 Wi-Fi STA 的 MAC。若启用了安全启动、Flash 加密或安全下载模式，停止并按厂商流程处理。不要强制覆盖。备份可能包含凭据，妥善保存在本机。

```powershell
New-Item -ItemType Directory -Force .cache | Out-Null
$Backup = ".cache/original-$(Get-Date -Format yyyyMMdd-HHmmss).bin"
esptool --chip esp32s3 --port $Port read-flash 0 0x1000000 $Backup
if ($LASTEXITCODE -or (Get-Item $Backup).Length -ne 16777216) { throw 'Backup failed' }
Get-FileHash $Backup
```

### 3.2 电脑桥与固件使用同一个地址

用 `ipconfig` 查电脑的局域网 IPv4。在电脑 `.env` 中同时填好 `BEAR_LAN` 和 `BEAR_DEVICE`，重启电脑桥。只允许可信私网设备访问电脑 TCP 18080。局域网一段使用 HTTP/WS，MAC 过滤无法防止冒用，请勿把该端口转发到公网。

安装 Docker Desktop 并启用 Linux 容器，在仓库根目录执行以下命令。构建会获取固定版本的上游源码、应用补丁、加入中文唤醒词“你好奶糖”，并写入自己的 OTA 地址。首次编译需下载 ESP-IDF 镜像和依赖。

```powershell
$LanIP = Read-Host '输入与 BEAR_LAN 相同的电脑私网 IPv4'
.\build.ps1 -LanIP $LanIP
```

### 3.3 写入和配网

**写入会覆盖旧固件和分区。** 确认备份可用且板型匹配。以下使用同一 PowerShell 会话，合并镜像写到 `0x0`。不要用合并镜像做单应用 OTA。

```powershell
$Bin = '.\release\HoneyBear-S3-1.83-zh.bin'
$Expected = ((Get-Content .\release\SHA256SUMS -Raw) -split '\s+')[0]
if ((Get-FileHash $Bin).Hash -ne $Expected) { throw 'Checksum mismatch' }
esptool --chip esp32s3 --port $Port write-flash 0x0 $Bin
```

写完重新上电，按屏幕提示用手机配网。自定义 OTA 地址格式为 `http://<电脑私网IPv4>:18080/xiaozhi/ota/`。电脑地址变化时，同步修改电脑桥和配网页中的 OTA 地址。试说“你好奶糖”，再测试 BOOT、触摸、拍打、拿放、摇晃与音量。动作识别依赖加速度阈值，需要实机调校。建议在路由器上为电脑保留固定局域网地址。

<a id="print"></a>
## 4 · EC1 外壳与 3D 打印

**[下载 EC1 v1 打印包，约 5.4 MiB](https://github.com/shi0808/HoneyBear-AI/releases/download/ec1-v1/HoneyBear-EC1-v1-print.zip)**　·　[版本说明与校验值](https://github.com/shi0808/HoneyBear-AI/releases/tag/ec1-v1)

![按 STL 的打印方向渲染，从左至右为试装片、前壳、后盖和身体](docs/images/parts.png)

上图直接由四个 STL 生成，按各自大小单独缩放展示。**第一次只打印最左边的试装片。** 文件用毫米，切片比例设为 100%。试片检验开窗和边缘，不能判断厚度、插头弯折、声孔或按键间隙。

| 从左到右 | 打印尺寸约值，毫米 | 放置方式 | 可编辑模型 |
| --- | --- | --- | --- |
| [00 · 试装片](enclosure/STL/00_fit_test.stl) | 51 × 44 × 6 | 凹槽朝上，不装入成品 | [参数脚本](enclosure/honeybear.py) |
| [01 · 前壳](enclosure/STL/01_face.stl) | 75.2 × 61.6 × 26 | 面朝下，后开口朝上 | [face.step](enclosure/face.step) |
| [02 · 后盖](enclosure/STL/02_back.stl) | 74 × 56 × 19.5 | 外侧朝下，四根支柱朝上 | [back.step](enclosure/back.step) |
| [03 · 身体](enclosure/STL/03_body.stl) | 51.1 × 49.1 × 32 | 脚底朝下，线槽朝后 | [body.step](enclosure/body.step) |

**试装**　开窗 37.4 × 32 mm，内槽 46 × 39 mm。将原装黑壳横放，从试片背面轻放，USB-C 和两个按键朝下。检查不夹边、不压屏，四角触摸和显示方向都正常后再打印完整外壳。

**切片起点**　PLA、0.4 mm 喷嘴、0.16 或 0.20 mm 层高、3 圈墙、15% 填充。逐件检查耳朵下缘、手臂和走线口的悬空部分，按需加局部支撑，避免堵住线道。

**装配顺序**

1. 去毛边，先用空壳对齐。线从身体底部穿到头壳，沿后方底槽引出。走线孔约 18 × 16 mm。
2. 连接模组，装入前壳。用约 2 mm 软泡棉在后柱端轻轻限位，避免压屏或遮住声孔。复测触摸、声音、麦克风和供电。
3. 取出电子件，把头壳与身体接触的两侧平面少量点胶。避开走线孔和可拆后盖。固化后重新穿线装机。
4. 先空壳试拧两颗约 2 × 14 mm 塑料自攻螺钉，最终手拧固定后盖。合不上时先检查垫片、线材和柱高，勿强行拉紧。原型用于桌面摆放，小零件请远离幼儿。

[完整试装说明](enclosure/先读我.txt) · [CAD 渲染](enclosure/CAD-preview.png) · [造型概念图](enclosure/概念图-造型参考.png) · [全部打印文件](enclosure/)

改尺寸时用 CAD 打开 STEP，或在**副本**中用 Python、CadQuery 2.7、NumPy 执行 `python enclosure/honeybear.py`。脚本会覆盖同名 STL 和 STEP。改变腔体后请重新检查按键避空、后柱间隙和走线。此版尚未在 EC1 上完成切片和实体试装。

<a id="reuse"></a>
## 5 · 按模块复用

| 位置 | 内容 |
| --- | --- |
| [server/](server/) | 小智容器、设备记忆、Luna 常驻进程和流式适配器 |
| [bridge.mjs](bridge.mjs) 与 [web/](web/) | SSH 转发、设备过滤、桌面语音与表情页面 |
| [device/](device/) | 固定上游版本、构建脚本、固件补丁、动作逻辑、LVGL 表情和离线音效 |
| [enclosure/](enclosure/) | STL、STEP、参数化建模源码、打印与试装说明 |
| [tests/](tests/) | 离线测试、语音容器和电脑端联调测试 |

### 验证与排错

```bash
python3 -m unittest discover -s tests
g++ -std=c++17 -Idevice tests/pet.cpp -o /tmp/honeybear-pet && /tmp/honeybear-pet
```

运行中的电脑桥可用 `npm test` 测文字转语音，或用 `node tests/chat.mjs <录音文件>` 测 16 kHz 单声道有符号 16 位小端原始 PCM。两者都会调用模型。`first audio` 从发出文字或结束录音计时，直到客户端收到第一包音频。

| 现象 | 优先检查 |
| --- | --- |
| 网页能打开但无法连接 | 验证 SSH 别名、密钥与主机指纹，检查 18000、18003 是否被占用，查看本机 `.cache/bridge.err` |
| 模型没有回答 | 检查 Codex 登录、模型权限、额度、网络、MCP 配置和用户服务日志。服务不会切换对话模型 |
| 有文字没有声音 | 检查服务器到 EdgeTTS 的网络和浏览器播放权限 |
| 网页能聊，开发板不行 | 确认 `BEAR_LAN`、STA MAC、OTA 地址、私网防火墙和 Wi-Fi 隔离设置 |
| 合盖后画面侧向或触摸偏移 | 先取出设备，检查显示旋转、LVGL 布局、触摸坐标。不要靠整体缩放模型解决 |

### 许可与致谢

本项目原创部分采用 [MIT + No Capture License 1.1](LICENSE)（`LicenseRef-MITNC-1.1`）。这是 [MIT + No Claude 项目](https://github.com/the-shop/mitnc) 的后续版本，属于源码可用许可，含适用对象限制。复制、修改或分发时请先阅读并保留完整许可和版权声明。

- [小智 ESP32 固件](https://github.com/78/xiaozhi-esp32/tree/c5d85bdd18ce835fa4e41147c4e57e9e396ceea4) 的上游代码和补丁中的原始部分保留 [MIT 声明](LICENSES/xiaozhi-esp32.txt)。
- [小智服务端](https://github.com/xinnan-tech/xiaozhi-esp32-server/tree/7f157f371bce5d06af4f60c6e646e5c44105a7f3) 保留 [MIT 声明](LICENSES/xiaozhi-server.txt)。实际部署镜像按 Compose 摘要锁定。
- 外壳尺寸参考[微雪文档](https://docs.waveshare.net/ESP32-S3-Touch-LCD-1.83/)，外形参考 [ESP32 Desktop Robot](https://github.com/samaritan1998/esp32-desktop-robot/blob/main/models/walle/README.md)。第三方模型、依赖与在线服务分别适用其许可或服务条款。

# Simple_ATE

Simple_ATE 是一款用于单板 ATE 测试的软件。它按 XML 脚本执行测试工步，向被测板或工装发送命令、解析应答，完成自动判定或引导操作员进行人工判定，并保存测试结果和日志。

## 目录

- [项目进度](#项目进度)
- [环境安装](#环境安装)
- [运行](#运行)
- [测试](#测试)
- [目录结构](#目录结构)
- [产物文件](#数据记录文件)

项目架构和 XML 语法分别见 [设计说明](设计说明.md) 与 [ATE 脚本格式规范](ATE脚本格式规范.md)。

---

## 项目进度

| 里程碑 | 内容 | 状态 | 备注 |
|---|---|---|---|
| **M1** 无头引擎 + Mock | XML 静态校验、工步顺序执行、帧收发与字段解析、限值判定、重试、停止与 action 白名单 | ✅ 已完成 | CLI 支持 JSON 模拟应答，逐步写入测试结果并记录运行日志和通信报文。 |
| **M2** PySide6 界面 | 扫码启动、SN 校验、实时测试进度、人工判定和脚本编辑器 | ✅ 已完成 | 引擎在独立 QThread 运行，脚本编辑器支持 XML 文本与树形表单。 |
| **M3** 真实总线联调 | 已实现经典 CAN、串口、USB CDC 虚拟串口和 Modbus RTU / ASCII / TCP 适配 | ⬜ 进行中 | [BBC micro:bit V2](docs/microbit-v2-m3.md) 已完成 USB 虚拟串口的 CLI 和 GUI 真机联调，验证了通信、LED 点阵和 A/B 按键。CAN、其他串口设备、Modbus 和真机文件传输待验证。 |
| **M4** MES 扩展点与 Outbox | 已提供 `MesUploader` 接口、`NullUploader` 和本地待上传目录 | ⬜ 上传待实现 | 自动上传、退避重试、手动重传和定制上传类的配置化加载待实现。 |

回归测试范围见[测试](#测试)，项目范围与可定制的接口见[设计说明](设计说明.md)。

---

## 环境安装

### 1. 前置条件

- 需要 Python **3.11 或更高版本**。本文命令适用于 Windows `cmd`，请在仓库根目录执行。
- 无头引擎和 Mock 运行时只需 Python 标准库。
- 使用图形界面时，安装可选依赖组 `[gui]`（PySide6 ≥ 6.5）。
- 接入真实 CAN 时，安装 `python-can` 和所用 CAN 适配器的厂商驱动。
- 接入真实串口、USB CDC 或 Modbus RTU / ASCII 时，安装可选依赖组 `[serial]`（pyserial ≥ 3.5）。Modbus TCP 使用 Python 标准库完成网络通信。

### 2. 安装方式

按需要选择以下可编辑安装方式。安装会注册 `simple-ate` 和 `simple-ate-gui` 命令。

```bat
:: 仅无头引擎 / Mock
python -m pip install -e .

:: 含 PySide6 界面
python -m pip install -e ".[gui]"

:: 含 pyserial（串口 / USB CDC / Modbus RTU/ASCII）
python -m pip install -e ".[serial]"
```

### 3. 工位配置

参考 [config/station.toml](config/station.toml) 配置工位号、SN 校验、结果与日志目录、通信资源和扩展 action 白名单。结果、日志、扩展目录和 Mock 应答文件的相对路径以工位 TOML 所在目录为基准。CLI 与 GUI 共用 SN 校验规则，默认只要求 SN 非空。启用 `sn.validation_enabled` 后，按 `sn.pattern` 校验格式。

- `mode = "debug"`（默认）允许使用 Mock，也允许在脚本 `<connect>` 中内联连接参数。默认工位中的 `can_main` 使用 Mock。
- `mode = "production"` 由工位配置绑定真实设备。脚本的 `<connect>` 只声明 `resource` 和可选的 `protocol`，且脚本至少包含一个测试步。例如，将 BMS 样例切换到真实 CAN 时，把 `can_main` 的 `type` 改为 `can`，填写 `interface`、`channel` 和 `bitrate`，并移除 `mock_script`。

`<test version>` 是产品脚本的版本号，由脚本作者维护。固定字节应答匹配和文件分块传输的示例见 [ATE 脚本格式规范](./ATE脚本格式规范.md)。接收文件时从 `size`、`chunks` 和 `idle_gap` 中选择一个终止条件，启用校验时须填写 `checksum_value`。

脚本变量在同一工步内按定义顺序使用。每次尝试（包括重试）都从空变量表开始。脚本如有跨步引用，加载时报 E208，可将采集与引用放入同一工步。

---

## 运行

### 无头模式跑一次测试（M1，无需界面 / 硬件）

下面的命令使用 CAN Mock，预期 BMS 主控板样例的四个工步均通过。

```bat
python -X utf8 -m simple_ate run scripts/bms_ft.xml --sn BMS20260909001 --config config/station.toml
```

CLI 退出码为 `PASS=0`（通过）、`FAIL=1`（产品判定不合格）、`ERROR=2`（脚本、工位或执行异常）、`ABORT=3`（中止）。

以下示例使用内置伪串口，无需安装 pyserial 或连接串口硬件。

```bat
python -X utf8 -m simple_ate run scripts/serial_demo.xml --sn SERDEMO001 --config config/station.toml
```

该脚本在调试模式下使用 `protocol="serial"` 和 `mock_script="mock/serial_demo.json"` 模拟串口应答。生产部署时，在工位 TOML 中为 `rs485_demo` 绑定真实串口，按设备填写端口、波特率等参数，并将脚本中的连接声明改为 `<connect resource="rs485_demo" protocol="serial"/>`。

带人工判定的脚本需要在交互式终端中运行。输入 `y`、`yes` 或 `1` 判合格，输入 `n`、`no` 或 `0` 判不合格，其他输入会中止测试。

### 启动图形界面（M2）

```bat
simple-ate-gui --config config/station.toml
:: 或
python -m simple_ate gui --config config/station.toml
```

启动后选择脚本，输入或扫描被测板的序列号（SN），点击「开始测试」。启用 `sn.auto_start` 时，扫码回车可直接启动。界面显示各工步的进度、最终结论、运行日志，并在人工工步弹出操作或判定提示。

默认脚本目录为工位配置目录上一级的 `scripts/`，可通过环境变量 `SIMPLE_ATE_SCRIPTS` 指定。点击「新建脚本…」或「编辑脚本…」可打开脚本编辑器。

- **XML 编辑**支持直接修改脚本文本。
- **图形化编辑**支持在树中增删、移动节点，并通过表单编辑属性。
- 两个页签同步内容，保存前执行静态校验，一次列出错误码、位置和说明。图形页签重新生成 XML 时会丢弃注释。需要保留注释时，请在 XML 页签中编辑和保存。

---

## 测试

全部测试使用标准库 `unittest`，无需 pytest 等第三方框架。

```bat
:: 引擎、存储和通信（无需 GUI 依赖）
python -m unittest tests.test_parser tests.test_executor tests.test_frame_judge ^
                   tests.test_extension tests.test_storage ^
                   tests.test_file_transfer tests.test_serial_communication -v

:: 全部测试（含 UI）
set QT_QPA_PLATFORM=offscreen
python -m unittest discover -s tests -v
```

测试模块及覆盖范围如下。

| 文件 | 覆盖范围 |
|---|---|
| `tests/test_parser.py` | XML 解析、全量静态校验与错误码 |
| `tests/test_executor.py` | 引擎执行、retry / on_fail、停止与资源生命周期 |
| `tests/test_frame_judge.py` | 拼帧、ID/mask 匹配、字段提取、limit 判定 |
| `tests/test_extension.py` | `<action handler="module:func">` 白名单加载 |
| `tests/test_storage.py` | JSON 结果保存与 Outbox 目录 |
| `tests/test_file_transfer.py` | 分块收发、完整性检查与原子落盘 |
| `tests/test_ui.py` | 主窗口、引擎桥接、信号刷新 |
| `tests/test_script_editor.py` | 脚本编辑器双向同步 / 增删移节点 / 校验拦截 |
| `tests/test_serial_communication.py` | 串口 Mock、分帧/超时、USB 找口、Modbus RTU/ASCII/TCP 模拟 |

> 未安装 PySide6 时，主窗口和脚本编辑器测试会自动跳过。Modbus TCP 回归测试需要允许本机回环连接。

端到端验证可运行上文的无头 Mock 样例，确认最终结论为 PASS，再检查[产物文件](#数据记录文件)中的结果、日志和逐帧记录。

---

## 目录结构

下图列出仓库的目录和主要文件。`data/` 在运行时生成，结果和日志路径见下方「数据记录文件」。

```
Simple_ATE/
├─ src/                         导入名 simple_ate（pyproject package-dir 映射）
│  ├─ __main__.py                python -m simple_ate 入口
│  ├─ cli.py                     run / gui 子命令
│  ├─ config_loader.py          station.toml 加载
│  ├─ errors.py                 统一异常体系与错误码（E1xx/E2xx/E3xx，被所有层引用）
│  ├─ engine/                   脚本引擎包（不依赖 UI）
│  │  ├─ README.md              本模块设计与运行说明
│  │  ├─ parser.py              XML 脚本解析 + 全量静态校验（错误聚合，E1xx/E2xx）
│  │  ├─ executor.py            顺序执行、retry/on_fail、停止标志、资源生命周期
│  │  ├─ frame_io.py            send/wait/field 拼帧、ID/mask 匹配、字段提取
│  │  ├─ judge.py               limit 判定（min/max、eq）
│  │  ├─ extension.py           <action handler="module:func"> 白名单加载
│  │  ├─ context.py             运行上下文（SN、资源句柄和本次工步尝试的变量）
│  │  └─ model.py               脚本 / 语句 / 结果的 dataclass 模型
│  ├─ logging_conf/             日志配置包（横切模块）
│  │  ├─ README.md              本模块设计与运行说明
│  │  └─ logger.py              运行日志和逐帧通信记录
│  ├─ communication/            通信层
│  │  ├─ README.md              本模块设计与运行说明
│  │  ├─ base.py                通信接口与帧数据结构
│  │  ├─ mock.py                按 JSON 规则模拟帧应答
│  │  ├─ can.py                 经典 CAN 适配
│  │  ├─ serial.py              串口与 USB CDC 虚拟串口适配
│  │  ├─ modbus.py              Modbus RTU / ASCII / TCP 主站
│  │  └─ mock_serial.py         串口与串口 Modbus 的伪串口实现
│  ├─ storage/                  结果存储
│  │  ├─ README.md              本模块设计与运行说明
│  │  ├─ base.py                ResultStore 接口与运行结果模型
│  │  └─ file_store.py          JSON 文件存储、Outbox 目录和中止恢复
│  ├─ mes/                      MES 扩展点
│  │  ├─ README.md              本模块设计与运行说明
│  │  └─ base.py                MesUploader 接口与空实现 NullUploader
│  └─ ui/                       PySide6 界面（M2）
│     ├─ README.md              本模块设计与运行说明
│     ├─ app.py                  图形界面入口
│     ├─ main_window.py          测试工位主窗口
│     ├─ engine_bridge.py        引擎事件与 Qt 信号的桥接
│     ├─ worker.py               测试工作线程
│     └─ script_editor.py        XML 文本与树形脚本编辑器
├─ scripts/                     测试脚本（XML）
│  ├─ bms_ft.xml                BMS 主控板 CAN Mock 示例
│  ├─ serial_demo.xml           串口 Mock 示例
│  ├─ microbit_v2_m3.xml        micro:bit V2 联调脚本
│  └─ add_script_test.xml       最小工步示例
├─ config/                      工位配置与模拟应答
│  ├─ station.toml              工位配置（SN、存储、通信资源、扩展白名单）
│  ├─ station.microbit_v2.toml  micro:bit V2 真机工位
│  ├─ station.microbit_v2.mock.toml  micro:bit V2 Mock 工位
│  └─ mock/                     Mock 应答脚本（JSON）
├─ extensions/                  自定义 action 示例
│  └─ sample_ext.py             白名单加载的示例扩展
├─ docs/                        联调文档
│  └─ microbit-v2-m3.md          测试项目、串口协议与真机联调记录
├─ skill/                       测试设计和配套固件开发指引
│  ├─ ate-test-authoring/        测试项目、通信协议与测试包编写
│  │  ├─ SKILL.md               测试设计与脚本编写指引
│  │  ├─ scripts/               测试包校验工具与回归测试
│  │  │  ├─ verify_package.py   XML 静态校验与 Mock 验证
│  │  │  └─ test_verify_package.py
│  │  └─ assets/                测试包样例
│  │     └─ microbit-v2/         测试项目、协议、XML 与验证记录
│  │        └─ config/           样例工位配置与生产模板
│  │           └─ mock/         样例应答 JSON
│  └─ zephyr-ate-firmware/       配套 Zephyr 下位机开发
│     ├─ SKILL.md                固件实现、构建与联调指引
│     └─ references/            固件案例
│        └─ microbit-v2.md        micro:bit V2 固件参考
├─ tests/                       项目回归测试（unittest）
├─ data/                        运行时生成的结果和日志（Git 忽略）
├─ pyproject.toml               包配置（依赖、入口点、package-dir 映射）
├─ ATE脚本格式规范.md             Script XML 标签与属性完整规范
├─ 设计说明.md                    系统架构、执行语义与设计范围
├─ AGENTS.md                     仓库开发与测试约定
├─ .gitignore                    运行产物、构建文件和缓存的忽略规则
├─ LICENSE
└─ README.md
```

可直接查看[测试设计与脚本编写](skill/ate-test-authoring/SKILL.md)和 [Zephyr 下位机实现](skill/zephyr-ate-firmware/SKILL.md)指引。

### 数据记录文件

以下路径以默认工位 `config/station.toml` 为例，可在 `[storage]` 中调整。

- MES 禁用时，测试结果保存在 `data/results/uploaded/*.json`。每个工步完成后更新文件，测试结束时写入最终结论。异常退出遗留的未完成结果会在下次检查时标记为 ABORT，并保留已记录的工步。
- 结果包含 `run_id`、脚本版本和 SHA-256、计划与已记录步数、终止原因、工位模式、工位配置 SHA-256 和各连接的通信后端。每次复测都会生成新的 `run_id`，可用它为同一份结果的 MES 重传去重。
- 启用 MES 后，结果写入 `data/results/pending/`。自动上传属于 M4，`data/results/failed/` 为上传失败归档预留。
- `data/logs/run_*.log` 保存 CLI 或 GUI 的运行日志。
- `data/logs/trace/trace_*.log` 保存逐帧通信记录，包括收发方向、通信资源、ID、扩展帧标志与数据。当前版本保留生成的逐帧记录，`storage.trace_retain_days` 为预留配置。

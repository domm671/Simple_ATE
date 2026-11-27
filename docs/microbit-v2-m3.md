# BBC micro:bit V2 真机联调

电脑通过 USB 连接 micro:bit V2，Windows 的 COM5 由板上的 DAPLink 接口芯片提供。DAPLink 把串口数据桥接到应用处理器 nRF52833 的 UART0。测试只需要 USB 数据线、单板和操作员。[micro:bit V2 原理图](https://tech.microbit.org/hardware/schematic/) · [DAPLink 接口说明](https://tech.microbit.org/firmware/daplink-interface/)

| 编号 | 项目 | 操作和判据 | 判定 |
| --- | --- | --- | --- |
| MB-01 | USB 串口和协议版本 | 查询版本，响应返回版本 `1` | 自动 |
| MB-02 | 5×5 LED 点阵 | 观察至少两个周期，25 个像素同步全亮、全灭，无缺灯或常亮 | 人工 |
| MB-03 | 按键操作 | 点阵停止闪烁后，按下并松开 A 一次，再按下并松开 B 一次，确认已操作 | 人工 |
| MB-04 | A 键 | A 键按下计数恰好为 1 | 自动 |
| MB-05 | B 键 | B 键按下计数恰好为 1 | 自动 |

MB-03 确认操作已经完成，MB-04 和 MB-05 根据回传值判定按键功能。回传值为 0 或大于 1 时，相应按键判为 FAIL。到时仍无匹配应答时记为通讯 ERROR，例如应答头不匹配、长度不足或无应答。点阵判 FAIL 后继续测试按键。操作员取消时，Run 保留已完成工步并记为 ABORT。

## 串口协议 v1

工位采用 115200 波特率、8 数据位、无奇偶校验、1 停止位、无流控。每次发送一个 ASCII 命令字节，然后等一帧应答。应答是原始二进制字节，从 `5A`、命令回显、状态 `00` 开始。版本或按键计数占第 4 字节，所有值均按无符号整数读取。字节流无行尾，ATE 使用 20 ms 串口静默间隔分帧，每步收包超时 1 s。

| 请求 | 十六进制 | 正常应答（十六进制） | 固件行为 |
| --- | --- | --- | --- |
| `V` | `56` | `5A 56 00 01` | 返回协议版本 |
| `L` | `4C` | `5A 4C 00` | 停止原有数字显示模式，点阵循环全亮 250 ms、全灭 250 ms |
| `C` | `43` | `5A 43 00` | 熄灭点阵并清零两路按键计数 |
| `A` | `41` | `5A 41 00 nn` | 读取 A 计数 |
| `B` | `42` | `5A 42 00 nn` | 读取 B 计数 |

`nn` 为 0–255，只有按下事件增加计数，达到 255 后保持 255。上电和 `C` 清零，查询保留计数。按键事件本身不发送 ATE 帧。未知命令和 CR/LF 无应答。固件同时支持原有的 `1`、`2` 交互命令。重跑时按工步重新初始化点阵和计数。若在点阵工步取消，可以发送 `C` 熄屏。

XML 匹配应答头与最小长度。独立的串口验证按协议表核对实际完整应答。

## 运行

固件位于 Zephyr 工作区的 `microbit_serial/`。构建板型为 `bbc_microbit_v2/nrf52833`，将生成的 `zephyr.hex` 烧录到应用处理器。通过 DAPLink 盘烧录时，确认卷名为 `MICROBIT`。[官方 USB 烧录说明](https://support.microbit.org/support/solutions/articles/19000013986-how-do-i-transfer-my-code-onto-the-micro-bit-via-usb)

在 Simple_ATE 根目录运行。关闭占用 COM5 的串口助手，串口依赖安装命令为 `python -m pip install -e ".[serial]"`。

```powershell
python -X utf8 -m simple_ate run scripts/microbit_v2_m3.xml --sn MBV2-M3-001 --config config/station.microbit_v2.toml
```

交互终端在人工工步输入 `y`（合格）、`n`（不合格）或其他字符（中止）。复测时填写实际板号或联调编号。结果 JSON、运行日志和报文分别写入 `data/microbit-v2-m3/results/`、`data/microbit-v2-m3/logs/` 和 `data/microbit-v2-m3/logs/trace/`。

图形界面使用相同的工位配置。有 PySide6 时运行以下命令，选择 `microbit_v2_m3.xml`，填写 SN 并点击「开始测试」。按弹窗提示完成点阵观察和按键操作。

```powershell
python -X utf8 -m simple_ate gui --config config/station.microbit_v2.toml
```

本机也可复用 Zephyr 虚拟环境中的 pySerial 3.5。先在同一个 PowerShell 会话设置 `$env:PYTHONPATH = 'F:/embeded_project/zephyrproject/.venv/Lib/site-packages'`，再运行上述命令。

无硬件时把配置替换为 `config/station.microbit_v2.mock.toml`，可运行同一份 XML。该 Mock 固定返回协议版本和按键计数 1。

## 实测记录

2026-11-27，工位 `MICROBIT-V2-M3-COM5`，样例编号 `MBV2-M3-001`。用 Zephyr 4.4.99 和 SDK 1.0.1 构建应用，经 DAPLink 0256 的 `MICROBIT` 盘烧录。固件 HEX 的 SHA-256 为 `1009a241e9d62639bedccc55066c039ab7c10bf25aa07aa2e18a879fc9a51f4f`。

| 观测 | 实际结果 |
| --- | --- |
| 烧录后独立串口探测 | 版本回包 `5A 56 00 01`。未知命令和 CR/LF 无应答。`C` 后 A、B 均为 0，重复查询 A 仍为 0 |
| MB-01 | 协议版本 1，PASS |
| MB-02 | 操作员确认 25 颗像素同步全亮、全灭，PASS |
| MB-03 | 工位收到清零应答 `5A 43 00`，操作员确认 A、B 各按下并松开一次，PASS |
| MB-04 | `5A 41 00 01`，A 计数 1，PASS |
| MB-05 | `5A 42 00 01`，B 计数 1，PASS |

CLI 退出码为 0。结果 JSON 记录 `production`、USB 真实后端、执行 5/5 步，最终为 PASS。[结果 JSON](../data/microbit-v2-m3/results/uploaded/MBV2-M3-001_20261127_171311.json) · [运行日志](../data/microbit-v2-m3/logs/run_20261127_171311_yg4o_03u.log) · [逐帧记录](../data/microbit-v2-m3/logs/trace/trace_MBV2-M3-001_20261127_171311_yg4o_03u.log)

同日通过 Windows 图形界面复测，编号 `MBV2-M3-UI-001`。界面依次弹出点阵判定和按键操作提示。操作员确认点阵合格，板卡回传 A、B 各 1 次。界面显示「合格 PASS」和「全部 5 项通过」，运行结束后释放 COM5，SN 输入框清空并重新获得焦点。[GUI 结果 JSON](../data/microbit-v2-m3/results/uploaded/MBV2-M3-UI-001_20261127_172127.json) · [GUI 运行日志](../data/microbit-v2-m3/logs/run_20261127_172127_7r3adm04.log) · [GUI 逐帧记录](../data/microbit-v2-m3/logs/trace/trace_MBV2-M3-UI-001_20261127_172127_7r3adm04.log)

Mock 验证了正常通过、人工不合格及取消、A 为 0 与 B 为 2 时的 FAIL，以及 B 应答头不匹配时的 E301。仓库全量回归 197 项通过，原有 BMS Mock 的 CLI 试跑通过。

本次 M3 记录覆盖单板的 USB 虚拟串口、LED 点阵和 A/B 按键。CAN、Modbus、真机文件传输及板载其他外设仍待验证。

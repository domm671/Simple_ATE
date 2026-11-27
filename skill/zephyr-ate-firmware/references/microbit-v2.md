# micro:bit V2 固件案例

本案例用于对照已验证的命令实现与真机验收。完整协议表、XML、工位参数以及 CLI/GUI 实测记录见 [micro:bit V2 真机联调](../../../docs/microbit-v2-m3.md)。

## 工程与实现

- 当时 Zephyr 工作区的应用名是 `microbit_serial/`，构建目标为 `bbc_microbit_v2/nrf52833`。板级 devicetree 使用 `uart0` 和 `zephyr,display`。DAPLink 把 PC 的虚拟串口桥接到 UART0。应用使用板上 UART、显示和输入驱动，关闭该串口的 console 与启动横幅。Windows 的 COM5 和 SDK 安装位置是该工位参数。
- `src/main.c` 负责 UART 与按键事件和 ATE 应答。UART 中断与按键回调把事件投递到同一队列，主线程顺序处理。按键事件编号在 UART 字节取值范围之外。样例的队列依赖工位等到应答再发下一条命令，迁移到批量输入时重新评估。
- `src/board_actions.c` 复用 LED 全亮/全灭例程，补充熄屏和退出计数模式的动作。`L` 发起闪烁，`C` 熄屏并清零，动作就绪后分别回包。输入只统计按下事件，按键释放不计数。`A`/`B` 返回各自的无符号计数，读取保留计数，达到 255 后保持 255。原有 `1`/`2` 命令继续走原有动作。

## 构建与初次上板

在该 west 工作区运行以下命令。如果已有 Zephyr SDK 未被自动找到，可在命令末尾加 `-- "-DZEPHYR_SDK_INSTALL_DIR=<实际 SDK 路径>"`。

```powershell
& .\.venv\Scripts\west.exe build -b bbc_microbit_v2/nrf52833 -d build/microbit_serial microbit_serial
```

此次烧录将 `build/microbit_serial/zephyr/zephyr.hex` 写入 `MICROBIT` 卷。烧录前用 `DETAILS.TXT` 的 Unique ID 对照串口 USB 序列号，并核对 HEX 的构建指纹。等待重启，检查烧录错误提示并通过版本回包确认应用已启动。板型文档规定的烧录方式和匹配的镜像优先。

## 实测顺序

1. 用独立串口探测工具以 115200、8N1、无流控打开实际端口。发 `V` 核对完整应答 `5A 56 00 01`。发未知命令与 CR/LF 核对无应答。发 `C` 后 A、B 均应读到 0，重复读取不改变计数。
2. 退出探测工具，释放串口。用真实工位配置运行 ATE。在收到 `L` 应答并进入人工工步时，提示观察至少两个闪烁周期。收到 `C` 的应答并进入按键工步后，提示分别按下并松开 A、B 各一次。两路实测响应为 `5A 41 00 01` 和 `5A 42 00 01`。
3. 检查最终结果和逐帧记录。若提前取消点阵工步而板上仍在闪烁，可在释放端口后发 `C` 熄屏。此次实测覆盖两路各按一次并读取计数。要验证按键映射或串扰，可清零后每次只按一个键，分别核对两路读数。

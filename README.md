# Sony A7C 原厂全触控菜单

> **仅在虚拟机验证，未上机实测。**
>
> 适用目标：初代 ILCE-7C（A7C），固件 2.00 和 2.03。两个版本的地址和库文件不同，不能混用。

基于 ZV-1 原厂触控菜单移植。通过原厂 WidgetSystem 处理菜单点按、滑动翻页、弹窗、Fn 网格、键盘和右下角返回。取景和回放沿用原厂输入路径，**本版未移植相册双指缩放**。

## 验证范围

| 固件 | 构建标识 | 验证记录 |
| --- | --- | --- |
| 2.00 | `39119_05.2021111501` | QEMU 冷启动、主菜单、FTP 弹窗、手机控制菜单和 Fn。 |
| 2.03 | `39119_08.2026013101` | QEMU 冷启动、主菜单、滑动翻页、FTP 和手机控制弹窗、Fn 子菜单、文件名键盘输入与取消。 |

**已知限制：** 2.00 模拟器开启手机控制后，WLAN 驱动加载出现异常。使用未修改的原厂镜像和模拟实体按键也复现了该异常。当前验证覆盖菜单交互，实际无线连接、FTP 传输及机身稳定性均未验证。FTP 服务器配置页只提供返回操作。

仓库提供源码、离线构建和模拟器回放工具，不含 Sony 固件、相机备份或真机刷写器。请勿把模拟器产物直接写入机身。

## 编译和测试

使用 Linux、Python 3.11+、ARM GNU 交叉编译器和 binutils。参考编译器为 Debian `arm-linux-gnueabi-gcc 14.2.0`。可通过 `CROSS_COMPILE` 指定带末尾短横线的工具链前缀。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B src/touch/widget_a7c.py 200 --ui-only
.venv/bin/python -B src/touch/widget_a7c.py 203 --ui-only
.venv/bin/python -B -m unittest discover -s tests -v
```

这组命令无需固件。测试会运行两套 ARM 回调与视图识别检查，并使用模拟数据测试版本检查。依赖本地固件的两项测试会跳过。

### 可选：验证本地固件

从同一版固件准备 `libObj.so`、`viewUnified2.so` 至 `viewUnified5.so`、`CautionConfig.so` 共六个文件。以下以 2.03 为例，2.00 需替换版本参数及输入目录。

```bash
.venv/bin/python -B src/touch/widget_a7c.py 203 --lib-dir /path/to/lib
.venv/bin/python -B -m unittest discover -s tests -v
```

[构建脚本](src/touch/widget_a7c.py) 核对版本对应的六个输入哈希、输出哈希和逐字节还原结果。文件写入 `build/touch-native/a7c/203/`。校验失败时请核对来源和工具链，不要混用其他机型或固件。

### 可选：QEMU 回放

先按照 [QEMU 工程](https://github.com/ZAKE-Z/sony-zv1-a7c-qemu) 准备本地环境。`build/vmtouch/a7src/` 下需有 `run.sh`、`fw/`、`img/a7c_emmc.img` 及已编译的 QEMU。镜像准备还需 `debugfs` 和 `e2fsck`。2.03 另需在 `roms/A7C/firmware.tar_unpacked/0700_part_image/dev/` 提供 `nflasha3`、`nflasha7`、`nflasha15` 和 `nflasha3_unpacked/`。

```bash
.venv/bin/python -B src/touch/widget_a7c.py 203 --vm ac01
# 等待模拟器进入拍摄界面，再检查版本并打开菜单
.venv/bin/python -B src/touch/replay_a7c.py 203 ac01 verify m
# 中文菜单、初始网络设置下回放
.venv/bin/python -B src/touch/replay_a7c.py 203 ac01 network
.venv/bin/python -B src/touch/replay_a7c.py 203 ac01 quit
```

每次使用新的实例名。回放脚本按画面比对，菜单语言、起始页面或设置不同可导致比对失败。`--stock` 可配合 `--vm` 创建原厂对照实例。

[触控逻辑](src/mods/menu_touch_full/menu_touch_full.c) · [版本配置](src/touch/widget_a7c.h) · [回放工具](src/touch/replay_a7c.py) · [离线测试](tests/test_widget_a7c.py) · [ZV-1 真机实测版](https://github.com/ZAKE-Z/sony-zv1-full-touch-menu)

许可与署名见 [LICENSE](LICENSE) 和 [NOTICE](src/mods/menu_touch_full/NOTICE)。本项目与 Sony 官方无关。

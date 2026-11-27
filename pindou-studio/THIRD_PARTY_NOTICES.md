# 第三方数据与依赖

## 色卡数据

- 数据仓库：https://github.com/HansBug/pindou-color-data
- 固定版本：`178dafbc9e77d3de556550dbd058270200129186`
- 许可：MIT，Copyright (c) 2026 HansBug，全文见 [third_party/palette-LICENSE.txt](third_party/palette-LICENSE.txt)。
- 导入：`mard-221-alfonse-doudou`、`coco-291`、`manman-278`、`panpan-289`、`mixiaowo-290` 的 `colors.json`。
- 转换：仅保留已确认色号及六位 HEX，统一 HEX 为大写；排除 `unidentified`、`UNKNOWN-*` 和非六位 HEX。不合并品牌，不套用其他品牌色号。转换后为 221 / 291 / 278 / 285 / 286 条。
- 重建：`python scripts/update_palettes.py`，需要网络，默认固定版本不变。
- RGB 是数据集的近似显示值，不是本项目的实体测量值。品牌名和色号用于识别商品，不表示品牌官方认证。

## 运行依赖

Pillow 使用 HPND 许可，NumPy 使用 BSD-3-Clause 许可。依赖经 pip 安装，许可证随各依赖分发；项目不打包这些依赖的源码或二进制。

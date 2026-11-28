<div align="center">

# 🧩 Pindou Studio · 拼豆图纸工作台

**把喜欢的图片，变成可以照着拼的图纸。**

照片 / 插画 / 像素画 → 品牌色号图纸 + 成品预览 + 备料清单

五品牌色卡 · 自动选参 · 逐格校验 · 本地制图

[效果展示](#效果展示) · [主要功能](#主要功能) · [快速开始](#快速开始) · [使用示例](#使用示例) · [常见问题](#常见问题)

</div>

Pindou Studio 是一个将图片转换成拼豆图纸的开源工具，可作为 **Codex Skill** 使用，也可以直接运行 Python 脚本。

附上一张图片，说出你的要求，就能按工作流生成带品牌色号和坐标的图纸，查看配色预览，并统计每种豆子的用量。不确定该选多少格、多少种颜色时，可以交给 Skill 比较候选方案；已有尺寸或用色要求时，也可以明确指定。

## 效果展示

以下是仓库内附带的原创猫头鹰像素示例，方便下载后复现。

| 原始图片 | 拼豆配色预览 |
| :---: | :---: |
| <img src="pindou-studio/examples/owl.png" width="240" alt="猫头鹰原始像素图"> | <img src="pindou-studio/examples/result/preview.png" width="240" alt="匹配品牌豆色后的猫头鹰预览"> |

**施工图：色号、坐标、网格与用量图例放在同一张图里。**

![猫头鹰拼豆施工图，包含格内色号、行列坐标和用量图例](pindou-studio/examples/result/pattern.png)

> 预览用于查看像素构图和配色，不模拟实体豆子的质感或熨烫效果。照片转换的细节表现取决于原图、格数和用色数量。

## 主要功能

| 功能 | 可以做什么 |
| --- | --- |
| 🎨 五品牌色卡 | 支持 **MARD、COCO、漫漫、盼盼、咪小窝**，也可导入自定义色卡 |
| 📐 自动选参 | Skill 根据原图生成、比较候选，兼顾主体辨识度、配色和拼制工作量 |
| 🧱 指定格数与色数 | 支持指定长边格数、固定宽高和最多用色数，遵守你给出的限制 |
| 🗺️ 带色号施工图 | 导出含格内色号、四边坐标、每十格加重线和用量图例的图纸 |
| 🧺 分色备料 | 自动统计每种色号的颗数，导出可用 Excel 打开的 CSV 用量表 |
| 🔍 逐格核对 | 重新计算每格用量，核对 CSV、PNG 填色及文件哈希；可查询指定色号的位置 |
| 🔄 背景与镜像 | 支持透明留空、边缘近白背景清除、等比补边和水平镜像 |
| 💻 本地处理 | 基础制图使用 Python、Pillow 和 NumPy，无需为制图脚本配置 API Key |

颜色匹配使用 CIEDE2000 感知色差；自动采样会根据图像特征选择方式，也支持手动调整。

## 快速开始

需要 **Python 3.10 或更新版本**。

### 1. 下载并安装依赖

可以在仓库页面点击 **Code → Download ZIP** 下载并解压。使用 Git 的用户也可以运行：

```bash
git clone https://github.com/pmgotosea-oss/pindou-studio.git pindou-studio-repo
cd pindou-studio-repo/pindou-studio
python -m pip install -r requirements.txt
```

注意进入**包含 `SKILL.md`、`requirements.txt` 和 `scripts/` 的内层文件夹**，再执行安装和制图命令。

### 2. 作为 Codex Skill 使用

将内层完整的 `pindou-studio` 文件夹复制到个人 Skill 目录：

| 系统 | 安装后的目录 |
| --- | --- |
| Windows | `%USERPROFILE%\.agents\skills\pindou-studio\` |
| macOS / Linux | `~/.agents/skills/pindou-studio/` |

安装后应能找到 `pindou-studio/SKILL.md`，并保留同级的脚本、色卡和参考资料。首次使用前，在安装后的 Skill 文件夹中安装依赖。Codex 的本地 Skill 目录说明见 [OpenAI 官方文档](https://learn.chatgpt.com/docs/build-skills)。

在 Codex 中附上图片，然后输入：

```text
使用 $pindou-studio，把这张图片转成拼豆图纸。
自动判断适合的格数和用色，输出图纸、成品预览和备料清单。
```

如果安装后没有出现该 Skill，重启 Codex 后再试。

### 3. 直接运行脚本

也可以在包含 `scripts/` 的内层文件夹中运行下面的命令，先转换仓库自带的示例：

```bash
python scripts/make_pattern.py examples/owl.png --out-dir output/owl --size 32 --max-colors 8
```

结果会保存到 `output/owl/`。每次请使用新的输出目录，程序会拒绝覆盖已有目录。

## 使用示例

附上图片后，可以这样描述你的需求：

**不确定怎么选参数**

> 使用 $pindou-studio，把这张照片转成拼豆。自动选择尺寸和用色，优先保留人物表情，告诉我最终格数、用色数和总豆数。

**已经准备好底板**

> 使用 $pindou-studio，生成 48×64 格的图纸，使用 MARD 色卡，最多 24 色，保持完整构图。

**想做白底小图案**

> 使用 $pindou-studio，把这张插画做成长边 40 格的拼豆图纸，去掉外侧白底，保留主体内部的白色细节。

**需要反面拼制**

> 使用 $pindou-studio，使用 COCO 色卡生成水平镜像图纸，并导出分色用量表。

默认使用 **MARD**，保持原图比例与完整构图，并保留背景。只有明确指定的尺寸和颜色数才作为硬约束；“最多 24 色”表示上限，不会为了凑数强行用满。

## 会得到哪些文件？

| 文件 | 用途 |
| --- | --- |
| **`pattern.png`** | 带品牌色号、坐标、网格和用量图例的施工图 |
| **`preview.png`** | 不带网格的配色预览，空格区域透明 |
| **`materials.csv`** | 各品牌色号、HEX 参考色与颗数，便于备料和采购 |
| `pattern.svg` | 可缩放的矢量图纸 |
| `pattern.json` | 逐格色号、色卡版本、生成参数和质量指标 |
| `manifest.json` | 输入与交付文件的 SHA-256，用于核对文件完整性 |

日常拼制主要查看前三个文件。Skill 工作流还会记录候选比较与选择理由，方便回看参数取舍。

## 命令行进阶

以下命令均在包含 `scripts/` 的内层文件夹中执行，将图片路径替换为自己的文件。

<details>
<summary><strong>展开查看：分析图片、限制参数、去白底、镜像与校验</strong></summary>

只分析图片，查看复杂度与候选参数线索：

```bash
python scripts/make_pattern.py photo.jpg --plan-only
```

自动生成初版，不额外限制品牌色卡：

```bash
python scripts/make_pattern.py photo.jpg --out-dir output/auto
```

指定长边 48 格、最多 16 色：

```bash
python scripts/make_pattern.py photo.jpg --out-dir output/photo48 --size 48 --max-colors 16
```

指定宽 40 格、高 32 格，并清除边缘连通的近白背景：

```bash
python scripts/make_pattern.py sticker.png --out-dir output/sticker --width 40 --height 32 --background white-edge
```

使用 COCO 色卡，输出水平镜像：

```bash
python scripts/make_pattern.py photo.jpg --out-dir output/mirror --size 64 --system COCO --mirror
```

校验交付文件，或查询某个色号的颗数与行列坐标：

```bash
python scripts/verify.py output/photo48
python scripts/verify.py output/photo48 --code F2
```

查看完整参数：

```bash
python scripts/make_pattern.py --help
```

`--size` 表示长边格数；固定宽高请使用 `--width` 和 `--height`，两种方式不能混用。固定宽高默认等比缩放并补透明空格；`--fit cover` 会裁切画面。

省略 `--max-colors` 时，从完整品牌色卡中匹配颜色，实际用色以结果为准。可通过 `--sampling average|dominant|pixel` 手动调整采样方式，通过 `--palette` 载入自定义色卡。

</details>

## 常见问题

**不指定格数和色数，可以直接开始吗？**

可以。作为 Skill 使用时，会结合原图生成候选并比较主体细节。单独运行脚本时，自动参数依据图像复杂度生成初版；一次命令不会完成 Skill 工作流中的视觉比较。选择标准见 [自动选参与视觉验收](pindou-studio/references/auto-selection.md)。

**照片能保留多少细节？**

格数越少，五官、手部和细小配饰越容易丢失；限色也可能合并相近颜色。复杂照片通常需要更多格数与颜色。当前每边最多支持 **200 格**，基础制图不自动重绘或补画人物细节。

**可以去掉白底吗？**

可以清除与边缘或透明区域连通的近白背景。如果主体的白色部分与背景相连，也可能被清除，需要查看预览。默认保留原图白色，并将其计入白豆；透明区域表示不放豆。

**校验通过，就说明图案效果好吗？**

校验确认逐格数据、用量表、PNG 填色和文件哈希一致。主体是否清楚、表情是否保留、配色是否合适，仍需对照原图查看预览。

**需要联网或购买 API 吗？**

首次安装 Python 依赖通常需要联网，基础制图脚本可在本地离线运行，无需 API Key。通过 Codex 调用 Skill 时，仍需具备 Codex 的使用环境和访问权限。

**屏幕上的颜色和实物一致吗？**

色卡 RGB 是屏幕参考值。显示器、批次与拍摄光线都会影响观感，采购和实际拼制请对照对应品牌的实体色卡。

## 开源与致谢

代码采用 [MIT License](pindou-studio/LICENSE)。

内置色卡数据来自 [HansBug/pindou-color-data](https://github.com/HansBug/pindou-color-data)，固定数据版本、转换说明与许可见 [第三方声明](pindou-studio/THIRD_PARTY_NOTICES.md)。品牌名称与色号用于识别对应材料，本项目不代表品牌官方。

欢迎通过 [Issues](https://github.com/pmgotosea-oss/pindou-studio/issues) 反馈问题。反馈时附上原图、生成参数、预览和具体异常位置，会更方便复现与改进。

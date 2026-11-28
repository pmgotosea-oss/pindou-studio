# 拼豆图纸工作台 · Pindou Studio

把照片、插画和像素图转换成带色号的拼豆图纸，同时导出成品预览、备料清单和可逐格检查的数据。可作为 Codex Skill 使用，也可直接运行命令行脚本。图片处理、颜色选择、图纸排版和校验均在本项目内完成，本地运行，无需 API Key。

![原创猫头鹰示例图纸](examples/result/pattern.png)

## 功能

- 五品牌色卡：MARD、COCO、漫漫、盼盼、咪小窝；支持自定义色卡。
- 未指定尺寸时按图像复杂度给出候选；未指定色数时使用完整品牌色卡。Skill 结合原图比较候选并检查主体细节，只有用户指定的尺寸和色数是硬约束。
- CIEDE2000 感知色差匹配，按整张图的加权色差选择有限豆色。
- 少色插画自动使用主色取样，照片使用平均取样，也可手动选择。
- 保持比例、固定行列、透明补边、水平镜像；边缘连通的近白背景可留空。
- 带格内色号、四边坐标、每十格加重线和图例的 PNG/SVG，另有透明成品预览。
- JSON 每格数据和 CSV 用量表，自动逐格重数并核对 PNG 填色与文件哈希。

## 安装与调用

需要 Python 3.10 或更新版本。在项目目录安装依赖：

```bash
python -m pip install -r requirements.txt
```

作为 Skill 使用：将整个项目放到 `~/.codex/skills/pindou-studio/` 或 `~/.agents/skills/pindou-studio/`，新开会话后附上图片并输入：

> 使用 $pindou-studio，把这张照片转成拼豆，自动判断尺寸和用色，输出图纸、成品预览和备料清单。

Windows 中如果 `python` 不可用，请替换为实际解释器路径。

```bash
python scripts/make_pattern.py photo.jpg --plan-only
python scripts/make_pattern.py photo.jpg --out-dir output/auto
python scripts/make_pattern.py photo.jpg --out-dir output/photo --size 48 --max-colors 16
python scripts/make_pattern.py sticker.png --out-dir output/sticker --width 40 --height 32 --background white-edge
python scripts/make_pattern.py photo.jpg --out-dir output/mirror --size 64 --system COCO --mirror
```

`--size` 指长边格数，另一边随比例变化；省略时脚本根据复杂度判断尺寸，省略 `--max-colors` 则不额外限制品牌色卡。`--plan-only` 只输出候选线索，不执行语义验收。作为 Skill 使用时，会查看原图、生成候选并比较五官和主体细节；单独运行一次命令行不会自动完成这些视觉判断。显式提供 `--width`、`--height` 时固定行列，不能与 `--size` 同时使用，默认等比缩放并补透明空格。`--fit cover` 会裁切。透明区域自动留空；默认白色区域会计入白豆。`--background white-edge` 仅移除与边缘或透明空格相连的近白区域，主体白色与背景相连时仍需人工检查。

目前技术边界为每边最多 200 格，未指定参数不代表支持无限格数。复杂人物可能需要更大的尺寸与更多颜色，选择依据见 [自动选参与视觉验收](references/auto-selection.md)；未经用户允许不裁切主体。`--sampling dominant` 适合少色插画，`average` 适合照片，`pixel` 适合像素画；默认 `auto` 自动选择。`--cell-size` 可调整格子大小，`--font` 可指定中文字体。已有输出目录不会被覆盖。

| 文件 | 用途 |
| --- | --- |
| `pattern.png` | 带品牌色号、网格和用量图例的施工图 |
| `preview.png` | 不带网格的透明成品预览 |
| `materials.csv` | 色号、HEX 和颗数，带 UTF-8 BOM，便于 Excel 打开 |
| `pattern.svg` | 可缩放矢量图纸 |
| `pattern.json` | 逐格色号、色卡版本、参数和质量指标 |
| `manifest.json` | 输入与交付文件的 SHA-256 |

## 验收与录屏

```bash
python scripts/verify.py output/photo
python scripts/verify.py output/photo --code F2
```

检查器从 JSON 格子重新计算颗数，对照 CSV 及 PNG 每格填色。指定色号时列出全部行列坐标（从 1 开始），可在录屏中挑少量色逐格点数。校验通过代表交付文件一致，不保证原照片的细节或主体辨识度，仍需查看预览。SVG 的文本显示取决于查看器字体。

## 自定义数据

`--palette my-palette.json` 支持以下格式，色号推荐 1–5 个字符：

```json
{"colors": [{"code": "R1", "hex": "#EE3344"}, {"code": "W1", "hex": "#FFFFFF"}]}
```

像素 JSON 可代替图片输入，按行展开，`null` 留空，纯白是实体白豆：

```json
{"width": 3, "height": 2, "pixels": ["#EE3344", null, "#FFFFFF", "#EE3344", null, "#FFFFFF"]}
```

## 示例与测试

```bash
python examples/make_sample.py
python scripts/make_pattern.py examples/owl.png --out-dir output/owl --size 32 --max-colors 8
python -m unittest discover -s tests -v
```

示例为几何像素绘制，可用于复现和录屏。测试覆盖标准色差参考值、透明与白色、封闭白色细节、矩形、镜像、少量强调色、用量表和篡改检测。首次安装依赖需要联网，制图运行时不需要网络。

## 色卡与许可

代码采用 [MIT License](LICENSE)。内置色卡来自公开数据集 [HansBug/pindou-color-data](https://github.com/HansBug/pindou-color-data)，固定版本与许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。RGB 是屏幕参考值，不能代替实体色卡；本项目不声称品牌官方认证。

# Grounding DINO + SAM：200张图片分割结果

本目录保存 **新生成的 DINO + SAM 标注和预览**。200张原图已位于本仓库先前的 [Release](https://github.com/zjsxlxcoming/food_images_datasets/releases/tag/textured-objects-masks-200-20261203)，还原脚本自动取回这些原图，只提取 images/，不使用旧版mask。

| 数据组 | 图片数 | 目标/物体组数 | 选择规则 |
|---|---:|---:|---|
| central | 100 | 123 | 中心主体 |
| multiple | 100 | 281 | 每张至少2个主要物体或有意义的物体组 |

模型为 `IDEA-Research/grounding-dino-tiny` 与 `facebook/sam-vit-base`（原版 SAM ViT-B）。使用人工整理的类别和粗略区域选择相关DINO检测框；难例增加局部裁切检测，部分SAM结果使用人工点或框提示修正。全部mask由SAM重新预测，未复用旧mask。原图短边≥2048、最长边≤4096；mask与原图同尺寸，SAM编码器内部使用1024像素输入。未包含模型权重。

## 还原方法

下载本仓库完整ZIP或clone本仓库，进入本目录：

```bash
python -m pip install pillow
python restore.py
```

脚本会合并并校验 `parts/` 中的31个数据块，解压新标注，再从已有Release下载原图。逐包验证SHA-256、逐张验证RGB像素哈希及原图/mask尺寸。还原结果位于 `restored/central/` 和 `restored/multiple/`。

如果只需要新标注和预览，使用：

```bash
python restore.py --annotations-only
```

也可用 `--output /your/output/path` 指定输出位置。Python需3.9或更高版本。`parts/` 是二进制分块，不能逐个作为ZIP解压，请使用脚本。

## 还原后的文件

- `images/`：来自已有Release的原图；仅完整还原模式下载。
- `masks/`：原尺寸二值PNG，白色255为选中目标，黑色0为背景。
- `instances/`：16位PNG，背景0，正整数为对应实例编号。
- `object_masks/`：每个目标独立的二值mask，共404个。
- `overlays/`：缩小的彩色叠加预览，共200张。
- `metadata/`、`manifest.json`：标签、DINO框和分数、SAM分数、人工提示修正及复核标记。
- `sources.csv`：逐图来源、作者与原始许可；请按各图要求署名和使用。
- `run.py`、`refine.py`、`curated_targets.json`、`corrections.json`：推理流程和提示记录，输入目录布局见包内README。

本次提交包含约62MB新标注及预览。原图沿用已有Release，避免在Git历史中重复存储约550MB图片。发布副本已无损移除JPEG EXIF/XMP/IPTC/注释元数据，保留ICC；原图RGB像素哈希记录于 `image_pixels_sha256.json`。

## 质量说明

这是经过预览检查和提示修正的模型标注，不是逐像素人工真值。细枝、毛发、轮内空隙、透明物体和遮挡边界可能需要精修；密集陈列中的部分目标按组标记，并非穷尽场景内所有独立物体。

9张低置信度图片仍在manifest中标记：central第56张；multiple第3、5、17、46、72、73、77、96张。SAM预测IoU属于模型置信度，不是相对人工真值测得的准确率。

校验索引：`archives.json`（新标注包及分块）；`original_release.json`（已有原图分包及其SHA-256）；`image_pixels_sha256.json`（200张原图RGB像素哈希）。

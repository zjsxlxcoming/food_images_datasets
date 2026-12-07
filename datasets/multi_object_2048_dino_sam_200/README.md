# 2048多目标图片：DINO + SAM分割结果（200张）

200张原图，734个目标或区域mask，每张2–8个；原图最长边均恰好2048像素。使用Grounding DINO Tiny + SAM ViT-B，27张困难图片带复核标记。少量重叠场景用框/点提示修正，并保留记录。部分密集场景按物体组分割，不保证穷尽所有物体，也不是像素级人工真值。

## 下载和还原

完整压缩包为180,509,911字节，已切成87个二进制分卷，全部位于本目录的`parts/`中。**分卷不能单独解压**，请运行附带的Python脚本合并、校验并解压。原图和mask全部在分卷内，不依赖旧的Release或其他数据集。

下载整个仓库（Code → Download ZIP），或克隆后运行：

```bash
python datasets/multi_object_2048_dino_sam_200/restore.py
```

文件会解压到本目录的`restored/`中。若只下载了本目录的`restore.py`和`manifest.json`，可联网自动补齐分卷：

```bash
python restore.py --download
```

仅合并、不解压：`python restore.py --no-extract`。脚本逐卷检查SHA-256，再检查完整压缩包及解压文件，默认不覆盖已修改的文件。需要Python 3.9或更高版本，仅使用标准库。

## 内容

- `images/`：200张原图，字节保持不变。
- `masks/`：200张合并二值mask，0背景、255前景。
- `instances/`：200张16位实例编号图。
- `object_masks/`：734张独立目标/区域mask，均与对应原图同尺寸。
- `overlays/`、`previews/`：叠加预览和整批拼图。
- 元数据、来源与许可、模型信息、推理代码及提示修正记录。

本目录的`sources.csv`、`mask_catalog.csv`、`summary.json`和预览可以直接在GitHub查看。完整逐图元数据和代码在还原后的压缩包内。图片使用请遵守逐图许可与署名要求。

完整压缩包SHA-256：

```text
ea80b73aa904056778be00ae9d9f79eaeaf7280503767f03196029994d246140
```

## 预览

![001–050](previews/preview_01.jpg)
![051–100](previews/preview_02.jpg)
![101–150](previews/preview_03.jpg)
![151–200](previews/preview_04.jpg)

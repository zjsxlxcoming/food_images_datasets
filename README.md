# 图片与分割数据集

## 最新：2048像素多目标 DINO + SAM 分割（200张）

[打开结果与下载说明](datasets/multi_object_2048_dino_sam_200/) · [预览](datasets/multi_object_2048_dino_sam_200/previews/) · [来源清单](datasets/multi_object_2048_dino_sam_200/sources.csv)

含200张原图、734个目标/区域mask、合并mask、实例图及标注记录。完整结果以87个分卷保存在仓库中，运行目录内的 `restore.py` 即可合并、校验并解压；也支持 `--download` 自动补齐分卷。


## 背景人物较分散的 50 张图片

[浏览并下载这批 50 张图片](tourism_2k_sparse_background_50/) · [来源与许可清单](tourism_2k_sparse_background_50/sources.csv)

这批图片已直接保存在仓库中，可通过 **Code → Download ZIP** 下载。50 张均已完整解码复查，实际短边均 ≥2048 像素。中心人物 1–5 人、全画面目视至少 20 人及背景较分散，沿用包内人工筛选记录；局部可能存在小组，未逐人标注。

## 原有 100 张图片包

[下载照片压缩包 tourism_2k_central_1to5.zip](https://github.com/zjsxlxcoming/food_images_datasets/releases/download/tourism-2k-100-central-1to5-20261130/tourism_2k_central_1to5.zip)

[查看发布页](https://github.com/zjsxlxcoming/food_images_datasets/releases/tag/tourism-2k-100-central-1to5-20261130)

照片压缩包保存在 **Releases → Assets** 中。上面的链接直接下载照片；GitHub 的 **Code → Download ZIP** 和发布页的 **Source code** 只包含仓库文件，不包含照片附件。

## 本版内容

- 100 张真实网络照片：景点观光 31 张、景区导览与国家公园游客活动 16 张、城市街头节庆游客照 53 张。
- 实际图片短边均 ≥2048 像素；没有本地放大、裁切或重编码。
- 中心人物 1–5 人；画面总人数目视至少 20 人，包含背景、远处、侧面和背对镜头的游客。
- 人数经人工目视筛选，没有逐人框标注；中心人物的划分具有主观性，不能作为精确人数真值。
- 按来源图片 ID 和文件 SHA-256 去重；同一人物在不同地点或角度的照片仍可能出现。

包内有 100 张高分辨率图片、`sources.csv`（逐张来源、作者、许可、尺寸、中心人物人数、SHA-256）、`README.md` 和 5 页预览图。使用时请遵守各图对应的许可和署名要求。

文件大小：342,213,054 字节（约 342 MB / 326 MiB）。

SHA-256：

```text
9b65b00225573fd9c118886ceb4dbb0824494039a635901e1f3d41a0498b9080
```

旧的 9 张团体合影包不符合本版“中心人物不超过 5 人”的要求，请使用上面的新版附件。

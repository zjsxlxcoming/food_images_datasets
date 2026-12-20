# 图片候选与纯背景刚体物件

本目录包含 251 张自动检索候选图片，以及 10 张纯色浅背景刚体物件图。251 张候选图尚未逐张核验，类别、主体数量和背景可能不符合要求；图片的使用许可尚未逐一核实。来源信息保存在压缩包中。

## 下载与恢复

下载本目录中的所有文件，包括 61 个 `image_candidates_251.zip.part000` 至 `part060`、2 个 `rigid_objects_10.zip.part000` 至 `part001` 和 `restore.py`。在这些文件所在目录运行：

```bash
python3 restore.py
```

脚本将合并分卷并校验 SHA-256，生成 `image_candidates_unverified_251.zip` 和 `rigid_objects_10.zip`。请确保目标文件不存在，避免覆盖现有文件。可通过仓库页面的 Code → Download ZIP 获取整个仓库，或使用 Git 克隆后进入本目录。

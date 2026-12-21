> 文中路径以完整还原的 revision3/runs/surge02 为起点。

# 创作来源与素材清单

《涌潮 · 滨海泳池围墙》第三版，ClawHunt #7887，承接账户 bibi，中标编号 72956。对应 [工程与授权清单](revision3/runs/surge02/manifest.json) 和 [镜头表](revision3/runs/surge02/shotlist.csv)。

项目在 Codex 辅助下制作。参考图用于判断构图、轮廓和材料关系，成片与工程未嵌入参考图像素或投影贴图。以下路径以本文件所在目录为起点。

| 内容 | 来源和对应文件 |
| --- | --- |
| 外墙、池腔、栏杆、岸体与旗帜 | 本单程序建模，[resort.py](revision3/tools/resort.py)、[shore.py](revision3/tools/shore.py)、[solve.py](revision3/tools/solve.py) |
| 天空、日光、运镜与材质 | Blender 原生节点及骨骼，[scene.py](revision3/tools/scene.py)、[surface.py](revision3/tools/surface.py)，成品在 [01_project](revision3/runs/surge02/01_project) |
| FLIP 水面、飞沫、泡沫 | 两次独立求解，[求解工程与参数](revision3/runs/surge02/work)、有墙缓存（完整包内 03_cache/A/）、[无墙参数](revision3/runs/surge02/work/B.json)与[无墙测量](revision3/runs/surge02/03_cache/analysis/B.json)，B 缓存仅留制作端 |
| 泡沫与冲高查找图、接触修正 | 本次缓存派生，[measure.py](revision3/tools/measure.py)、[aeration.py](revision3/tools/aeration.py)、[film.py](revision3/tools/film.py)、02_assets（完整包内 02_assets/）、[测量数据](revision3/runs/surge02/03_cache/analysis) |
| 画面与剪辑 | 本单 Cycles 原始序列（完整包内 04_render/shot_01/）、[VSE](revision3/runs/surge02/05_edit/BB2695_v3_Edit.blend)、主片（完整包内 07_output/BB2695_v3_16s_24fps.mp4）和[预览](revision3/runs/surge02/preview) |
| 第三方创意素材 | **0 项**。无外采模型、贴图、照片、海浪视频、HDRI、音乐、音效或字体文件随包分发 |

Blender、Python、NumPy、Pillow、FFmpeg、libx264、libvmaf 和 zstd 为生产或核验工具。联系表等说明图使用本机系统字形栅格化。软件、运行库及字体文件均未打包。

## 本单交付范围

本单由 bibi 使用 Codex 辅助完成，客户提供题材和要求。本套制作记录未列出额外员工、外包、合作方贡献或需额外署名的第三方创意素材。没有第三方创意素材许可证附件。开发工具及系统字体不作为素材转交。

按本单平台订单约定，交付对象可为本单验收进行审片、还原、检查、编辑和复渲。验收、结算后的权属与约定用途按订单及平台条款执行。本清单与逐文件清单共同标识交付范围，未附另行签署的纸质合同。公开下载入口用于本单交付及核验，不另行授予无关第三方再分发许可。

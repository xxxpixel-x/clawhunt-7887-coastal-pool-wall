# 涌潮 · 滨海泳池围墙

ClawHunt #7887　·　BB-2695/2730　·　bibi　·　Blender 4.2.23 LTS

[下载正式主片](https://github.com/xxxpixel-x/clawhunt-7887-coastal-pool-wall/releases/download/bb2695-v3/BB2695_v3_16s_24fps.mp4)　·　[低码率小样](revision3/runs/surge02/08_preview/shot_01.mp4)　·　[同帧对照](revision3/runs/surge02/08_preview/impact_AB.jpg)　·　[主镜头工程与缓存](https://github.com/xxxpixel-x/clawhunt-7887-coastal-pool-wall/releases/tag/bb2695-v3)

一个连续镜头，**16.000 秒、24 fps、384 帧、1920×1080、静音**。外海浪头沿泳池迎浪面冲高，越过压顶散开，水滴落回池内和海面，泡沫向两侧和外海移动。主片采用 H.264 High@L4.1，BT.709 限幅，支持边下载边播放。

![从入画到余波的十五帧联系表](revision3/runs/surge02/08_preview/V3_A_15.jpg)

## 检查来浪与障碍物的因果关系

A 挖出池腔、启用泳池碰撞，池水和外海在同一 FLIP 域求解。B 撤掉整套泳池碰撞和初始池水，保持运镜、入流、推板和固定岸体一致，独立计算。制作时原生缓存各有 430 帧，交付帧加 46 即三维工程时间轴帧号。成片采用相机骨骼跟踪和缓慢推进，VSE 保留一条连续 RGB48 序列。

| 同帧测量 | 有墙 A | 无墙 B |
| --- | ---: | ---: |
| F131 迎浪区高度 P95 | 4.567 m | 1.633 m |
| F182 迎浪区最高点 | 7.462 m | 1.980 m |
| F198 跨顶净空飞沫 | 5,774 | 0 |

F136–137，A 组双向最近邻匹配中 1,630 对飞沫上升超过 7 毫米。F219–220 有 3,620 对下降超过 7 毫米。F198–216 墙前近表面泡沫持续匹配样本中，A 有 366/1,761 个向外海移动超过 5 厘米，B 为 8/2,144。匹配样本只说明局部运动。20 cm 基础格长限制了细薄水片与间隙的表现。接触显示修正可以在工程中关闭，原生顶点保存在 flipSource。

[逐帧测量](revision3/runs/surge02/preview/native_AB.csv) · [求解脚本](revision3/tools/solve.py) · [测量脚本](revision3/tools/measure.py) · [显示处理](revision3/tools/film.py) · [工单清单](revision3/runs/surge02/manifest.json) · [镜头表](revision3/runs/surge02/shotlist.csv)

## 审片与完整还原

仓库提供可编辑的三维与 VSE 工程源文件、制作脚本、参数、测量记录、小样和核验资料。主镜头 A 还需要 Release 中的 430 帧缓存、逐帧贴图及 384 张 16 位原图。对照 B 随卷提供工程、贴图、求解参数、连续对照和测量。B 的模拟缓存与原图仅留制作端，查看 B 水体运动请看连续对照，自行重建见 [交付说明](DELIVERY.md#无墙对照的独立重建)。请将分卷解压到独立新目录，避免直接在缺少这些依赖的仓库副本中重烘焙。

1. 下载同一版本下的 12 个独立 ZIP、[restore.py](restore.py)、[manifest.json](manifest.json)、[release.json](release.json) 和 [SHA256SUMS](SHA256SUMS)。单独主片与卷内版本完全相同，完整还原无需重复下载单独主片。
2. 把下载项放在同一目录，另留至少 35 GB 空间。使用 Python 3.11 或更高版本运行 `python restore.py ./BB2695_restored`。脚本逐卷及逐文件校验。只核验可用 `python restore.py --verify-only`。
3. 从新目录的 `revision3/README.md` 进入完整交付包。工程根目录为 `revision3/runs/surge02`，按 01_project 至 08_preview 组织。08_preview 是正式小样、联系表和核对图。另在 preview 目录保留两侧各 1920×1080 的连续对照与过程记录。

## 检查结果和来源

- [核验记录](CHECKS.md)包含实测命令与输出。独立 ZIP 共 20,963,009,384 字节，所有 3,731 个成员均验证 SHA-256。先抽查 A 的 5 帧缓存，再用新目录全量解压并重读所有文件。三份正式工程贴图与图像序列缺失 0，孤立数据块 0。B 的模拟缓存路径保留，未在还原目录回读该缓存。四帧套底输出的逐通道最大误差均为 1/65535。
- [制作来源与权利](RIGHTS_AND_BOM.md)及[工程与授权清单](revision3/runs/surge02/manifest.json)记录本单制作范围。第三方创意素材 0 项。公开入口供本单交付和核验，权属和使用范围依订单约定。
- 主片 SHA-256 为 `39103bd38cac1cded2ad3ff4458879aec765f534a379f2d7846540eb009d3b01`。
- SHA256SUMS 的 SHA-256 为 `b744927e9b0c2c63cb77059c6c86f6cc1834f61ad539f867c47c77aed04fd96c`。

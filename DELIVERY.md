> 文中路径以完整还原的 revision3/runs/surge02 为起点。

# 涌潮 · 滨海泳池围墙

ClawHunt #7887　|　BB2695 第三版　|　bb2695-v3

观看主片（完整包内 07_output/BB2695_v3_16s_24fps.mp4） · 连续对照（完整包内 preview/V3_AB_Continuous.mp4） · 十五帧联系表（完整包内 preview/V3_A_15.jpg） · [镜头表](revision3/runs/surge02/shotlist.csv)

主片为一个连续镜头，16.000 s、384 帧、24 fps、1920×1080、静音。对照片与试片不计入时长。相机从外海斜俯视向岸边推进。F96 迎浪区水网格高度 P95 越过 2.64 米压顶，F137 可见水片冲高，F258 查看越顶后的池面，F312–384 查看墙面重新露出和余波。

## 同一机位下的两次求解

[有墙 A](revision3/runs/surge02/01_project/A_master.blend) 和 [无墙 B](revision3/runs/surge02/01_project/B.blend) 使用相同运镜、入流、推板和固定岸体。并排片左 A、右 B，每侧保留 1920×1080 原图视野。B 撤去泳池碰撞、初始池水和对应建筑。对照反映整个泳池模块对局部冲高及飞沫的影响，不能单独归因于墙体材质。

| 原生缓存指标 | 交付帧 | A | B 同帧 |
| --- | ---: | ---: | ---: |
| 迎浪区高度 P95，米 | 131 | 4.567 | 1.633 |
| 迎浪区全片最高点，米 | 182 | 7.462 | 1.980 |
| 跨顶区净空飞沫，个 | 198 | 5,774 | 0 |
| 跨顶区净空飞沫全片峰值，个 | 220 | 6,473 | 0 |

高度以初始海平面为零。迎浪区取横向中心两侧各 5.45 米、沿岸向坐标 Y 从 −1.55 至 0.66 米、高于 −0.9 米的水网格。最高点可能只是一条窄水柱。跨顶区取相同宽度、Y 从 −0.5 至 4 米，计入高出压顶和可用局部液面至少 15 厘米的喷溅粒子。F107 有至少 10 个顶点跨过压顶测区，F113 池侧上空达到该计数，落水时间须结合画面判断。[逐帧记录](revision3/runs/surge02/preview/native_AB.csv) · [统计窗口](revision3/runs/surge02/preview/stats.json)

## 水滴回落与泡沫绕行

在跨顶区做逐帧双向最近邻匹配。F136 到 F137 共匹配 2,076 对飞沫，其中 1,630 对上升超过 7 毫米。F219 到 F220 匹配 5,108 对，其中 3,620 对下降超过 7 毫米。见 [A 组原始测量](revision3/runs/surge02/03_cache/analysis/A.json)。

另取 F198 墙前近表面泡沫，连续追踪到 F216。A 组初始 9,145 个候选中 1,761 个持续匹配，水平位移中位数 17.65 厘米，其中 1,218 个远离中线超过 5 厘米，366 个向外海方向移动超过 5 厘米。B 组持续匹配 2,144 个，向外海移动超过 5 厘米的有 8 个。两种方向可重叠，匹配轨迹是可跟踪样本，不能推算全部泡沫的流量。[有墙轨迹](revision3/runs/surge02/03_cache/analysis/track_A_198.npz) · [无墙轨迹](revision3/runs/surge02/03_cache/analysis/track_B_198.npz)

## 相对第二版的变化

第二版池水采用独立静水层。第三版挖出池腔，A 从 2.43 米初始填充面开始，池内外在同一 FLIP 域内求解，B 也重新独立求解。基础网格向海侧平移 7 厘米，保留 46 帧预热。泡沫密度与速度、高度驱动的冲高着色分开采样。接触修正扩展至扶梯、压顶内缘、侧台和墙脚，并按分区退水状态收薄。F312 墙面接触带的距离 P95 从原生 180.79 毫米降至显示 21.97 毫米。

基础格长仍为 **20 cm**，表面网格按三倍采样。时间倍率 0.256，近场有限域可能产生回波。细水膜、栏杆间隙、局部穿插和孤立水滴受分辨率限制。接触距离不能直接推算水膜厚度、渗漏量或冲击载荷。原生顶点保留在 `flipSource`，可关闭 `Sea_FLIP` 的 `Thin film` 显示修饰器进行比较。

## 编辑与还原

按文件清单（完整包内 FILE_SCHEDULE.md）还原后使用 Blender 4.2.23 LTS。三维工程第 47–430 帧对应交付 F1–384。[VSE 剪辑工程](revision3/runs/surge02/05_edit/BB2695_v3_Edit.blend)从 F1 开始引用有墙 RGB48 序列（完整包内 04_render/shot_01/）。保持相对目录完整，主镜头无需重新烘焙。主镜头 A 随附 430 帧完整缓存和 384 张 RGB48 原图。对照组 B 随附可编辑工程、求解参数、贴图、连续对照视频与逐帧测量。B 的模拟缓存和原始渲染序列留在制作端，直接打开 B 工程可检查场景，播放原始水体运动请看连续对照。

技术核验（完整包内 VERIFICATION.md） · 创作来源与权利说明（完整包内 RIGHTS_AND_BOM.md）

本单工程根目录为 `revision3/runs/surge02`。[工程与授权清单](revision3/runs/surge02/manifest.json)逐项列出交付内容和摘要。[声音说明](revision3/runs/surge02/06_audio/README.md)记录静音设置。[正式小样](revision3/runs/surge02/08_preview/shot_01.mp4)由最终主片降码率生成，[联系表](revision3/runs/surge02/08_preview/V3_A_15.jpg)与[同帧核对](revision3/runs/surge02/08_preview/impact_AB.jpg)放在同一目录。连续对照和过程记录另存于 `preview`。

## 无墙对照的独立重建

审片、还原 A 和 VSE 剪辑均无需此步骤。B 工程保留制作时的相对缓存路径和烘焙标记，交付包不含该缓存。若需自行生成新的 B 模拟，使用支持流体的 Blender 4.2.23 LTS，在解压后的 revision3 目录打开终端。确保 blender 可从 PATH 调用，另留超过 30 GB 可用空间并确认 runs/rebuiltB 尚不存在。依次执行下列命令，每步正常退出后再继续。

~~~text
blender -b --factory-startup --disable-autoexec -t 12 --python-exit-code 11 -P tools/solve.py -- rebuiltB B --warm 46 --frames 384 --mesh 3 --radius 1.58 --grid-y -0.07
blender -b --factory-startup --disable-autoexec -t 6 runs/rebuiltB/work/B.blend --python-exit-code 11 -P tools/measure.py --
blender -b --factory-startup --disable-autoexec -t 6 runs/rebuiltB/work/B.blend --python-exit-code 11 -P tools/aeration.py --
blender -b --factory-startup --disable-autoexec -t 6 runs/rebuiltB/work/B.blend --python-exit-code 11 -P tools/scene.py --
~~~

打开 runs/rebuiltB/01_project/B.blend 查看新结果。原始参数见 [B.json](revision3/runs/surge02/work/B.json)。重新求解可能改变粒子轨迹及顶点顺序，请使用同次生成的查找图和工程，勿覆盖 surge02。原片逐帧指标以随附记录为准。

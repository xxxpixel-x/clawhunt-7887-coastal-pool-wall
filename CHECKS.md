# 本地核验摘录

Windows，Python 3.12.14，Blender 4.2.23 LTS，FFmpeg 9.0.2。命令从制作工作区执行，以下为实际输出节选。冷还原展开 2,011 个非模拟缓存文件及 20 个 A 抽样缓存文件，其余 1,700 个 A 缓存文件流式核对。第二轮在独立新目录全量解压并重读全部 3,731 个文件，两轮三份工程检查结果一致。B 的缓存由制作端保留。

~~~text
python -B -X utf8 revision3/local_check/cold.py
COLD SCAN PASS 3731 20983423218
RESTORE PASS {'verified': 3731, 'bytes': 20962316758, 'restored': 2031, 'restored_bytes': 5016770159, 'sample_cache': True, 'sha256': 'PASS'}
ORDER MANIFEST PASS 3693
cold A_master.blend PASS
cold B.blend PASS
cold BB2695_v3_Edit.blend PASS
{'frame': 1, 'max': 1, 'mean': 0.3636524241255144, 'values': 6220800, 'nonzero': 2262209}
{'frame': 137, 'max': 1, 'mean': 0.45540959362139916, 'values': 6220800, 'nonzero': 2833012}
{'frame': 258, 'max': 1, 'mean': 0.5423789544753086, 'values': 6220800, 'nonzero': 3374031}
{'frame': 384, 'max': 1, 'mean': 0.49011349022633743, 'values': 6220800, 'nonzero': 3048898}
COLD PASS 110593589248 115615010816 92
~~~
~~~text
python -B -X utf8 revision3/publish_v3.py --dry-run
LOCAL PASS xxxpixel-x/clawhunt-7887-coastal-pool-wall bb2695-v3 17 assets 21057783752 bytes
OFFLINE ONLY
~~~
~~~text
python -B -X utf8 revision3/local_check/final_check.py
PASS: 768 PNG digests, member inventory, Python syntax, published-note hashes, 4 x 384 metrics, ffprobe, cold cleanup and offline receipts.
~~~
独立下载核验命令为 python restore.py --verify-only。在存放完整 12 卷和校验文件的目录执行。以下为本次使用同一还原脚本的实际抽样落盘输出。
~~~text
python restore.py --sample-cache <新建临时目录>
{"verified": 3731, "bytes": 20962316758, "restored": 2031, "restored_bytes": 5016770159, "sample_cache": true, "sha256": "PASS"}
~~~
~~~text
python restore.py ./BB2695_restored
{"verified": 3731, "bytes": 20962316758, "restored": 3731, "restored_bytes": 20962316758, "sample_cache": false, "sha256": "PASS"}
~~~

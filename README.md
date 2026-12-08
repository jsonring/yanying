# 言影 YanYing・本地数字人口播台・部署与使用说明

> 代码位置：
>
> `F:\Aigc\yanying`
>
> 　｜　访问：
>
> `http://127.0.0.1:7860/`

一句话：**一段有人脸的视频 + 一段文案 → 选个音色 → 出一段嘴型对得上的说话视频**，全流程在本机跑，不调用云端接口。



***

## 一、最低配置要求

跑通全流程（配音 + 对口型）的最低要求：



| 项    | 最低                                             | 建议                                                  |
| ---- | ---------------------------------------------- | --------------------------------------------------- |
| 操作系统 | Windows 10 21H2 / Windows 11（需支持 WSL2）         | Windows 11 23H2 以上                                  |
| CPU  | x86\_64 4 核                                    | 6 核以上                                               |
| 内存   | 16GB                                           | 32GB                                                |
| 显卡   | NVIDIA 独显，显存 **≥10GB**（只做对口型）要做克隆配音则 **≥14GB** | 16GB 显存单卡（如 RTX 4060 Ti 16G / 4070 Ti SUPER / 4080） |
| 显卡驱动 | 支持 CUDA 12.x（版本 ≥535）                          | 最新的 Studio / Game Ready 驱动                          |
| 硬盘   | 40GB 可用空间                                      | SSD，60GB 以上                                         |
| 其它   | 可选摄像头（录制素材用）；内置音色需联网                           | —                                                   |

显存不足 14GB 时，克隆配音会自动退回 CPU 合成（`CUDA_VISIBLE_DEVICES=""`），能出结果但慢，3 秒音频约 100 秒；对口型仍然必须用 GPU。

显存 8GB 及以下的卡跑不动 LatentSync 1.5，不建议尝试。



***

## 二、能力边界（先看这个，避免用错）



| 能做                         | 不能做                       |
| -------------------------- | ------------------------- |
| 用现成视频或摄像头录一段画面，换嘴型说任意台词    | 从一张照片生成动作、表情、手势（没有图生视频模型） |
| 13 种内置发音人，或用 5\~15 秒样本克隆音色 | 改变人物长相、服装、背景（原视频是什么就是什么）  |
| 摄像头直接录制素材（服务端采集），不需要浏览器权限  | 多人画面只处理最大的那张脸             |

人物长什么样、做什么动作，**完全取决于你喂进去的素材**。想让人物抬手、比心，得先有一段他抬手的视频。



***

## 三、整体结构



```
文案 ──► IndexTTS-2（配音，可选音色克隆）──┐

&#x20;                                         ├──► LatentSync 1.5（重绘嘴部）──► 成片 mp4

人像视频 / 摄像头录制素材 ────────────────┘

&#x20;                  ▲

&#x20;         言影 app.py（Flask，端口 7860）负责上传、录制、排队、进度、下载
```



* **言影**：本项目，后端 `app.py` + 前端 `index.html`（前端已独立成文件，改样式不用动后端）。

* **LatentSync 1.5**：字节开源的口型同步项目，只重绘人脸嘴部区域，保留原视频分辨率。

* **IndexTTS-2**：B 站开源 TTS，支持零样本音色克隆；本项目中以 "一次性子进程" 调用，用完立刻释放显存。

* **edge-tts**：微软在线发音人，用于 "内置音色"，**这一步需要联网**；其余环节全本地。



***

## 四、项目目录结构（全部文件都在 yanying 下）



```
F:\Aigc\yanying\\

├── 启动.bat            双击这个启动（内部调 启动.ps1）

├── 启动.ps1            探 7860 → 没起就拉 serve.sh → 打开浏览器

├── serve.sh            WSL 内拉起后端，含 binfmt 互操作兜底

├── app.py              后端：Flask 路由、任务队列、ffmpeg 调用、路径常量

├── index.html          前端页面，改样式 / 交互只动这个

├── tts\_daemon.py       IndexTTS-2 克隆合成入口（--once 一次性调用）

├── t2v.ps1             命令行：文字 → 成片

├── lipsync.ps1         命令行：已有配音 → 对口型

├── README.md           本文件

├── patches\            部署期兼容补丁（装完环境各跑一次）

│   ├── patch\_tts\_pkg.py      语义编解码权重改走本地路径

│   ├── patch\_gpt\_mask.py     修 transformers>=5 的 attention\_mask

│   └── dl\_maskgct.sh         下载 semantic\_codec 权重

├── dev\                开发期一次性脚本（扫素材、试音色、拆前端等，运行不需要）

└── server.log          运行日志
```

启动相关、前后端代码、工具脚本都在这里；只有模型和环境在外部目录（见下一节）。



***

## 五、关联项目：地址与放置路径（放对就生效）

本项目只依赖两个模型项目。它们的**源码和权重都不放在 yanying 目录里**，各自放到下表路径；代码里已按这些路径写死读取，放好即可，不必改配置。

### 1. LatentSync（对口型）



| 项     | 内容                                                                                                                         |
| ----- | -------------------------------------------------------------------------------------------------------------------------- |
| 源码地址  | `https://github.com/bytedance/LatentSync`                                                                                  |
| 权重地址  | `https://huggingface.co/ByteDance/LatentSync-1.5`                                                                          |
| 源码放这里 | `F:\Aigc\LatentSync`                                                                                                       |
| 权重放这里 | `F:\Aigc\LatentSync\checkpoints\`（`latentsync_unet.pt`、`whisper\tiny.pt`、`auxiliary\models\buffalo_l\`）                    |
| 谁读它   | `app.py` 的 `REPO` 常量；`F:\Aigc\LatentSync\run.sh` 里的 `REPO`；`--inference_ckpt_path checkpoints/latentsync_unet.pt`（相对仓库根目录） |
| 体积    | 源码约 200MB；权重 4.8GB + 73MB + 326MB                                                                                          |

`checkpoints` 正确结构：



```
checkpoints/

├── latentsync\_unet.pt          4.8GB

├── whisper/tiny.pt             73MB

└── auxiliary/models/buffalo\_l/  1k3d68.onnx 2d106det.onnx det\_10g.onnx genderage.onnx w600k\_r50.onnx
```

> 用 1.5（256 分辨率）而不是 1.6：1.6 显存需求明显更高，16GB 卡上 1.5 更稳、出片更快。

### 2. IndexTTS-2（配音 / 克隆）



| 项      | 内容                                                                                                             |
| ------ | -------------------------------------------------------------------------------------------------------------- |
| 源码地址   | `https://github.com/index-tts/index-tts`                                                                       |
| 权重地址   | `https://huggingface.co/IndexTeam/IndexTTS-2`                                                                  |
| 源码放哪   | 不进项目目录，`pip install -e .` 装进 `/root/venvs/tts`                                                                 |
| 权重放这里  | `F:\Aigc\models\IndexTTS-2`（约 5.7GB）                                                                           |
| 附加权重 1 | `facebook/w2v-bert-2.0` → `F:\Aigc\models\hf_cache`（HF 缓存目录，2.9GB）                                             |
| 附加权重 2 | MaskGCT 语义编解码 → `F:\Aigc\models\IndexTTS-2\auxiliary\semantic_codec_model.safetensors`                         |
| 谁读它    | `tts_daemon.py` 的 `INDEXTTS_MODEL_DIR`（默认 `F:\Aigc\models\IndexTTS-2`）、`HF_HOME`、环境变量 `MASKGCT_SEMANTIC_CODEC` |
| 体积     | 权重 5.7GB + 缓存 2.9GB                                                                                            |

### 3. 其它必需组件



| 组件                     | 地址                                                 | 放这里                                                | 体积      |
| ---------------------- | -------------------------------------------------- | -------------------------------------------------- | ------- |
| SD VAE `sd-vae-ft-mse` | `https://huggingface.co/stabilityai/sd-vae-ft-mse` | `F:\Aigc\models\sd-vae-ft-mse`（被 `SD_VAE_PATH` 读取） | 320MB   |
| ffmpeg（**Windows 版**）  | `https://www.gyan.dev/ffmpeg/builds/`              | `D:\ffmpeg\bin\ffmpeg.exe`（录制走它，被 `WIN_FFMPEG` 读取） | 约 100MB |
| 运行时环境                  | —                                                  | WSL 内 `/root/venvs/lipsync`、`/root/venvs/tts`      | 各约 8GB  |
| 数据目录                   | —                                                  | `F:\Aigc\ui_data`（被 `APP_DIR` 读取）                  | 随生成累积   |

代码里对应的常量（改路径时同步改这里，在 `app.py` 开头）：



```
APP\_DIR    = "/mnt/f/Aigc/ui\_data"          # 上传/输出/录制/音色库

REPO       = "/mnt/f/Aigc/LatentSync"       # 对口型项目

PY         = "/root/venvs/lipsync/bin/python"

TTS\_PY     = "/root/venvs/tts/bin/python"

TTS\_SCRIPT = "/mnt/f/Aigc/yanying/tts\_daemon.py"

WIN\_FFMPEG = "/mnt/d/ffmpeg/bin/ffmpeg.exe" # 录制用 Windows ffmpeg
```



***

## 六、部署方式

### 0. 前置



* 系统与硬件满足第一节「最低配置要求」

* WSL2 + Ubuntu 22.04（`wsl --install -d Ubuntu-22.04`），WSL 内 `nvidia-smi` 有输出

* GPU 直通正常：`nvidia-smi` 能看到显卡型号与显存

* 磁盘预留 40GB 以上（模型 + 环境）

### 1. 装对口型环境（venv: lipsync）



```
\# WSL 内，root 执行

apt -y install python3.10 python3.10-venv libgl1 libglib2.0-0

python3.10 -m venv /root/venvs/lipsync

source /root/venvs/lipsync/bin/activate

pip install -U pip

\# RTX 50 系（Blackwell / sm\_120）必须用 cu128 轮子；40 系及以下用 cu121 也可以

pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

cd /mnt/f/Aigc/LatentSync && pip install -r requirements.txt

pip install edge-tts flask          # 言影额外依赖：配音 + 网页
```

### 2. 下载对口型权重



```
cd /mnt/f/Aigc/LatentSync

export HF\_ENDPOINT=https://hf-mirror.com     # 国内建议；海外可去掉

huggingface-cli download ByteDance/LatentSync-1.5 latentsync\_unet.pt --local-dir checkpoints

huggingface-cli download ByteDance/LatentSync-1.5 whisper/tiny.pt    --local-dir checkpoints

\# auxiliary/models/buffalo\_l 下的 5 个 onnx 一并下到 checkpoints/auxiliary/models/buffalo\_l/
```

### 3. 装克隆配音环境（venv: tts）



```
python3.10 -m venv /root/venvs/tts

source /root/venvs/tts/bin/activate

pip install -U pip

pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

git clone https://github.com/index-tts/index-tts /root/src/indextts

cd /root/src/indextts && pip install -r requirements.txt && pip install -e .
```

权重按第五节放好后，跑两处兼容补丁（脚本在本项目 `patches\` 内）：



```
python /mnt/f/Aigc/yanying/patches/patch\_tts\_pkg.py   # 语义编解码改走本地权重

python /mnt/f/Aigc/yanying/patches/patch\_gpt\_mask.py  # 修 transformers>=5 的 attention\_mask
```

手跑克隆时要带的环境变量（`tts_daemon.py` 一次性调用已内置）：



```
export INDEXTTS\_MODEL\_DIR=/mnt/f/Aigc/models/IndexTTS-2

export MASKGCT\_SEMANTIC\_CODEC=/mnt/f/Aigc/models/IndexTTS-2/auxiliary/semantic\_codec\_model.safetensors

export HF\_HOME=/mnt/f/Aigc/models/hf\_cache
```

### 4. 放好本项目并启动

本目录整体放到 `F:\Aigc\yanying`（`serve.sh` 与该路径绑定）：



```
\#!/bin/bash

cd /mnt/f/Aigc/yanying || exit 1

\# WSL 重启后 binfmt 互操作可能丢失，调 Windows ffmpeg 会报 Exec format error，这里兜底补一次

if \[ ! -e /proc/sys/fs/binfmt\_misc/WSLInterop ]; then

&#x20; echo ":WSLInterop:MZ::/init:PF" > /proc/sys/fs/binfmt\_misc/register 2>/dev/null

fi

exec /root/venvs/lipsync/bin/python app.py >> /mnt/f/Aigc/yanying/server.log 2>&1
```

启动方式：



* 双击 `F:\Aigc\yanying\启动.bat`（推荐）

* 或 `powershell -File F:\Aigc\yanying\启动.ps1`

* 或 `wsl -d Ubuntu-22.04 -u root -- bash /mnt/f/Aigc/yanying/serve.sh`

* 关闭：`wsl -d Ubuntu-22.04 -u root -- pkill -f app.py`

* 日志：`F:\Aigc\yanying\server.log`



***

## 七、怎么用



1. **人像视频**（二选一）

* 上传本地文件：mp4 /mov/webm /mkv，服务端自动转 25fps h264

* 摄像头录制：页面有实时预览和虚线人脸框，10 秒自动停，可回放重录

1. **要说话**：粘贴文案，建议 20 秒以内（越长越慢）

2. **音色**：内置音色 / 我的音色（克隆），可调语速

3. 点「开始生成」，页面显示阶段（配音 → 生成口型视频 → 合并），完成后可直接播放、下载

录制说明：**不走浏览器摄像头**，由服务端调 Windows 版 ffmpeg 直接采集（`-f dshow` 摄像头），所以内嵌浏览器不给摄像头权限也不影响。摄像头名称不是「Web Camera」时，设环境变量 `CAMERA_NAME` 后重启服务。

### 数据目录



```
F:\Aigc\ui\_data\\

├── uploads\   上传/规范化后的素材、任务日志

├── recs\      摄像头录制

├── outputs\   成片

├── voices\    音色库 voices.json + \<id>.wav

└── voice\_tmp\ 配音临时文件
```

### 命令行单跑（不开网页）



```
\# 文字直接出片

F:\Aigc\yanying\t2v.ps1 -Video "F:\你的人像.mp4" -Text "要说的话" -Voice zh-CN-YunxiNeural

\# 已有配音，只做对口型

F:\Aigc\yanying\lipsync.ps1 -Video "F:\你的视频.mp4" -Audio "F:\配音.wav" -Out "F:\out.mp4"
```

WSL 内直接跑上游脚本（这两个脚本随上游仓库放在 LatentSync 里）：



```
bash /mnt/f/Aigc/LatentSync/run.sh <视频> <音频> \[输出.mp4]

bash /mnt/f/Aigc/LatentSync/t2v.sh  <视频> <文案> \[音色] \[输出] \[语速]
```



***

## 八、音色

内置 13 个（edge-tts，需联网）：晓晓、晓伊、云希、云扬、云健、云夏、东北话小北、陕西话小妮、粤语曉曼 / 雲龍、台湾腔曉臻 / 雲哲、英文 Aria。增删改 `app.py` 里的 `VOICES` 列表。

克隆音色：切「我的音色」→「＋ 新增音色」→ 传 5\~15 秒单人干净音频（视频会自动抽音轨）或麦克风录 8 秒 → 选中生成。IndexTTS-2 是零样本克隆，**音色和口音一起学**，方言素材会带出方言味道。



***

## 九、性能与参数

参考耗时（16GB 显存单卡、`--inference_steps 20`、deepcache 开启）：



| 场景      | 耗时      |
| ------- | ------- |
| 6.5 秒视频 | 约 101 秒 |
| 10 秒视频  | 约 126 秒 |
| 13 秒视频  | 约 197 秒 |

克隆配音每次多约 50 秒模型加载（一次性进程的代价，换来显存不被长期占用）；显存不足退回 CPU 时这步会慢到 100 秒上下。

对口型参数在 `F:\Aigc\LatentSync\run.sh`（网页调用的是等价命令行）：



* `--inference_steps 20`：调到 30\~50 更清晰、更慢

* `--guidance_scale 1.5`：调大更贴音频但易抖，建议 1.0\~3.0

* `--enable_deepcache`：默认开启，约提速 2 倍



***

## 十、排错



| 现象                    | 原因 / 处理                                                                                                      |
| --------------------- | ------------------------------------------------------------------------------------------------------------ |
| `CUDA out of memory`  | 先看是不是浏览器在播视频（能吃掉 9GB 显存），关掉再跑；仍不够加 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`，或降 `--inference_steps` |
| 报 `Exec format error` | WSL 的 binfmt 互操作丢了，`serve.sh` 已内置修复，重跑启动脚本即可                                                                 |
| 页面 500 或空白            | `index.html` 必须和 `app.py` 同目录，不可单独移动                                                                         |
| 生成失败「视频里没检测到人脸」       | 素材脸太小、被遮挡或侧脸过多，换素材或重录                                                                                        |
| 网页打不开 7860            | `pkill -f app.py` 后重新启动，看 `server.log` 尾部                                                                    |
| 内置音色没声音               | edge-tts 需要联网，检查网络后重试；离线只能用克隆音色                                                                              |
| 摄像头录制失败               | 设备被微信 / 腾讯会议占用，关掉再试                                                                                          |
| 装 torch 时报找不到匹配版本     | 显卡是 50 系就必须用 cu128 轮子；其余可用 cu121                                                                             |
| 成片结尾定格                | 配音比视频长时会重复最后一帧补齐，属正常行为                                                                                       |



***

## 十一、已知限制



* 输出分辨率跟随原素材；嘴部按 256×256 人脸区域重绘再贴回，贴近看会略软。想要更清晰，先用高清素材，或把 `--inference_steps` 调高。

* 无法生成动作和表情，只能沿用原素材。

* 16GB 级单卡下克隆配音与对口型不能同时常驻，所以配音引擎采用 "用完即退" 的一次性进程。
# 言影 YanYing・本地数字人口播台

一段有人脸的视频 + 一段文案 → 选个音色 → 出一段嘴型对得上的说话视频。全流程本机跑，不调云端接口。

对口型用 **LatentSync 1.5**，配音用 **IndexTTS-2**（零样本克隆）+ edge-tts，界面是单页 Flask，端口 7860。



***

## 一、安装：把下面整段复制给 WorkBuddy / 豆包

> 用法：新建一个对话，把下面代码块里的内容
>
> **整段粘贴**
>
> 发出去，让 AI 按步骤装完并自检。全程约 40~60 分钟，主要时间花在下模型（约 9GB）。



```
请在本机（Windows 10/11 + WSL2 Ubuntu-22.04 + NVIDIA 显卡）安装并跑通开源项目「言影 YanYing」（本地数字人口播：人像视频 + 文案 → 对口型成片）。严格按下面步骤执行，每步做完先验证再做下一步，遇到错误先读日志定位，不要跳过验证。

【最终目录结构】四样东西放在同一个工作目录下（下文统一记为 \<WORK>）：

&#x20; \<WORK>/yanying/        本项目代码（Flask 后端 + index.html 前端 + 启动脚本）

&#x20; \<WORK>/LatentSync/     对口型项目源码 + 权重

&#x20; \<WORK>/models/         IndexTTS-2 / sd-vae-ft-mse / HF 缓存

&#x20; \<WORK>/ui\_data/        运行数据（首次启动自动创建，不用手建）

【步骤 1｜环境检查】

1.1 wsl --status 确认已装 WSL2；wsl -d Ubuntu-22.04 -u root -- bash -lc "nvidia-smi" 必须能看到显卡型号与显存。

1.2 显存要求：只做对口型 ≥10GB；要用克隆音色 ≥14GB。少于 10GB 直接告诉我跑不了，不要硬装。

1.3 磁盘至少留 40GB。确认 \<WORK> 所在盘符（下文 WSL 里写作 /mnt/<盘符>）。

【步骤 2｜放代码】

2.1 在 \<WORK> 下执行：git clone https://github.com/jsonring/yanying.git yanying

2.2 确认 \<WORK>/yanying/app.py、index.html、serve.sh、tts\_daemon.py、patches/ 都在。

&#x20;   注意：代码按「yanying 的上一级就是工作目录」自动推导路径，所以不要改目录层级。

【步骤 3｜对口型环境（venv: lipsync）】

wsl -d Ubuntu-22.04 -u root -- bash -lc "

&#x20; apt -y install python3.10 python3.10-venv libgl1 libglib2.0-0 git ffmpeg

&#x20; python3.10 -m venv /root/venvs/lipsync

&#x20; /root/venvs/lipsync/bin/pip install -U pip

&#x20; /root/venvs/lipsync/bin/pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

"

说明：RTX 50 系（Blackwell / sm\_120）必须用 cu128 轮子；40 系及以下可换成 cu121。装完执行

/root/venvs/lipsync/bin/python -c "import torch;print(torch.\_\_version\_\_, torch.cuda.is\_available())"，必须输出 True。

【步骤 4｜LatentSync 源码 + 权重】

cd \<WORK> && git clone https://github.com/bytedance/LatentSync.git

/root/venvs/lipsync/bin/pip install -r \<WORK>/LatentSync/requirements.txt

/root/venvs/lipsync/bin/pip install edge-tts flask

然后下载 1.5 权重到 \<WORK>/LatentSync/checkpoints/：

&#x20; export HF\_ENDPOINT=https://hf-mirror.com   # 国内加速，海外可去掉

&#x20; huggingface-cli download ByteDance/LatentSync-1.5 latentsync\_unet.pt --local-dir \<WORK>/LatentSync/checkpoints

&#x20; huggingface-cli download ByteDance/LatentSync-1.5 whisper/tiny.pt    --local-dir \<WORK>/LatentSync/checkpoints

&#x20; \# auxiliary/models/buffalo\_l 下 5 个 onnx（1k3d68 / 2d106det / det\_10g / genderage / w600k\_r50）也要下到

&#x20; \# \<WORK>/LatentSync/checkpoints/auxiliary/models/buffalo\_l/

校验：latentsync\_unet.pt ≈4.8GB，whisper/tiny.pt ≈73MB，buffalo\_l 里 5 个文件齐全。

【步骤 5｜配音环境（venv: tts）+ IndexTTS-2】

python3.10 -m venv /root/venvs/tts

/root/venvs/tts/bin/pip install -U pip

/root/venvs/tts/bin/pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

git clone https://github.com/index-tts/index-tts /root/src/indextts

/root/venvs/tts/bin/pip install -r /root/src/indextts/requirements.txt

cd /root/src/indextts && /root/venvs/tts/bin/pip install -e .

权重（放到 \<WORK>/models/ 下）：

&#x20; \- IndexTTS-2 主体：IndexTeam/IndexTTS-2 → \<WORK>/models/IndexTTS-2（约 5.7GB）

&#x20; \- facebook/w2v-bert-2.0 → \<WORK>/models/hf\_cache（HF 缓存目录，约 2.9GB；用 HF\_HOME 指过去再下）

&#x20; \- MaskGCT 语义编解码 semantic\_codec\_model.safetensors → \<WORK>/models/IndexTTS-2/auxiliary/

&#x20; \- 声码器 VAE：stabilityai/sd-vae-ft-mse → \<WORK>/models/sd-vae-ft-mse（约 320MB）

【步骤 6｜打两处兼容补丁（一次性）】

python \<WORK>/yanying/patches/patch\_tts\_pkg.py    # 让语义编解码权重走本地路径

python \<WORK>/yanying/patches/patch\_gpt\_mask.py   # 修 transformers>=5 的 attention\_mask

两个脚本都必须返回成功；报错就把输出贴上来说明。

【步骤 7｜Windows 版 ffmpeg】

录制素材要用 Windows 端 ffmpeg（WSL 里的 ffmpeg 抓不到摄像头）。下载 https://www.gyan.dev/ffmpeg/builds/ 的 release 完整包，解压后确认 ffmpeg.exe 可用，把它的 WSL 路径设为环境变量 WIN\_FFMPEG，例如 /mnt/d/tools/ffmpeg/bin/ffmpeg.exe。

校验：ls -l "\$WIN\_FFMPEG" 能看到文件；如果跳过这步，页面的「摄像头录制」会报找不到 ffmpeg，上传本地文件仍然可用。

【步骤 8｜启动并自检】

wsl -d Ubuntu-22.04 -u root -- bash /mnt/<盘符>/\<WORK>/yanying/serve.sh   # 或双击 yanying/启动.bat

自检三项，全部要通过：

&#x20; 1\) curl -o /dev/null -w "%{http\_code}" http://127.0.0.1:7860/            → 200

&#x20; 2\) curl -s http://127.0.0.1:7860/api/voices | head -c 200                → 返回 {"voices":\[...]}

&#x20; 3\) 页面标题包含「言影 · 本地数字人口播台」

失败就看 \<WORK>/yanying/server.log 最后 30 行。

【步骤 9｜汇报】

告诉我：\<WORK> 的实际路径、显存/驱动版本、三个自检结果、以及 models/ 与 LatentSync/checkpoints/ 的占用大小。如果任何一步装不上，说明卡在哪一步、报什么错、你试过什么，不要假装成功。

【禁止事项】

\- 不要改动 yanying 与 LatentSync / models / ui\_data 的相对位置，代码是按「上一级目录」推导路径的。

\- 不要把模型权重提交进 git，也不要顺手 git push。

\- 不要把 sensitive 的绝对路径写进代码或 README，本机路径只在本地环境变量里用。
```

装完后打开 `http://127.0.0.1:7860/` 就能用。手动排查式安装请参考仓库的提交历史，早期版本 README 里有逐步命令。



***

## 二、怎么用



1. **人像视频**（二选一）

* 上传本地文件：mp4 /mov/webm /mkv，服务端自动转 25fps h264

* 摄像头录制：页面有实时预览和虚线人脸框，10 秒自动停，可回放重录

1. **要说话**：粘贴文案，建议 20 秒以内（越长越慢）

2. **音色**：内置音色 / 我的音色（克隆），可调语速

3. 点「开始生成」，页面显示阶段（配音 → 生成口型视频 → 合并），完成后可直接播放、下载

人物长什么样、做什么动作完全取决于素材：想让人抬手、比心，得先有一段他抬手的视频；一张照片做不出动作。

### 数据目录

生成过程中的素材与成片都在 `../ui_data/`：



```
../ui\_data/

├── uploads/   上传/规范化后的素材、任务日志

├── recs/      摄像头录制

├── outputs/   成片

├── voices/    音色库 voices.json + \<id>.wav

└── voice\_tmp/ 配音临时文件
```

### 命令行单跑（不开网页）



```
\# 文字直接出片

.\t2v.ps1 -Video "<视频绝对路径>" -Text "要说的话" -Voice zh-CN-YunxiNeural

\# 已有配音，只做对口型

.\lipsync.ps1 -Video "<视频绝对路径>" -Audio "<配音.wav>" -Out "<输出.mp4>"
```



***

## 三、音色

内置 13 个（edge-tts，需联网）：晓晓、晓伊、云希、云扬、云健、云夏、东北话小北、陕西话小妮、粤语曉曼 / 雲龍、台湾腔曉臻 / 雲哲、英文 Aria。增删改 `app.py` 里的 `VOICES` 列表。

克隆音色：切「我的音色」→「＋ 新增音色」→ 传 5\~15 秒单人干净音频（视频会自动抽音轨）或麦克风录 8 秒 → 选中生成。IndexTTS-2 是零样本克隆，**音色和口音一起学**，方言素材会带出方言味道。



***

## 四、性能与参数

参考耗时（16GB 显存单卡、`--inference_steps 20`、deepcache 开启）：



| 场景      | 耗时      |
| ------- | ------- |
| 6.5 秒视频 | 约 101 秒 |
| 10 秒视频  | 约 126 秒 |
| 13 秒视频  | 约 197 秒 |

克隆配音每次多约 50 秒模型加载（一次性进程的代价，换来显存不被长期占用）。

对口型参数在 `LatentSync/run.sh`（网页调用的是等价命令行）：



* `--inference_steps 20`：调到 30\~50 更清晰、更慢

* `--guidance_scale 1.5`：调大更贴音频但易抖，建议 1.0\~3.0

* `--enable_deepcache`：默认开启，约提速 2 倍
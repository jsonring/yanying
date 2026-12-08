import io, os
base = r'F:/Aigc/preview'
open(os.path.join(base,'sub1.txt'),'w',encoding='utf-8',newline='').write('家人们，现在在本地搭建一个生成数字人视频也太简单了，来看效果~')
open(os.path.join(base,'sub2.txt'),'w',encoding='utf-8',newline='').write('本地网页操作：填文案 → 选克隆音色 → 点开始生成')

font = r'C\:/Windows/Fonts/msyh.ttc'
f = f"""[0:v]scale=1920:1080,setsar=1,drawtext=fontfile='{font}':textfile='F\\:/Aigc/preview/sub1.txt':fontcolor=white:fontsize=46:line_spacing=8:box=1:boxcolor=black@0.38:boxborderw=20:x=(w-text_w)/2:y=h-160[v0];
[1:v]setpts=PTS/1.3,split=2[bg][fg0];
[bg]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,gblur=sigma=18,eq=brightness=-0.16[bg1];
[fg0]scale=-2:960[fg1];
[bg1][fg1]overlay=(W-w)/2:(H-h)/2[tmp];
[tmp]drawtext=fontfile='{font}':textfile='F\\:/Aigc/preview/sub2.txt':fontcolor=white:fontsize=44:box=1:boxcolor=black@0.42:boxborderw=18:x=(w-text_w)/2:y=h-120,format=yuv420p[v1];
[v0][v1]concat=n=2:v=1:a=0[vout];
[0:a]aresample=48000,apad[kou];
[2:a]atrim=0:17.6,volume=0.11,afade=t=in:st=0:d=1.2,afade=t=out:st=15.4:d=2.2[bgm];
[kou][bgm]amix=inputs=2:duration=longest:normalize=0[aout]"""
open(os.path.join(base,'filter.txt'),'w',encoding='utf-8',newline='').write(f)
print('written')
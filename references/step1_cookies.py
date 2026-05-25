"""
大镖客视频字幕下载脚本
用法: python3 step1_cookies.py <VIDEO_ID> <YYYYMMDD>

示例: python3 step1_cookies.py aPCWDOio4CA 20260519

依赖:
  - Windows Python (PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0)
  - Chrome cookies (需先关闭Chrome)
  - deno in PATH (C:\\Users\\Administrator\\.deno\\bin)
  - mihomo代理 (端口9981)

注意: WSL IP会变，用前先查 hostname -I 确认当前WSL IP
"""
import subprocess
import sys
import os
import time

def main():
    if len(sys.argv) < 3:
        print("用法: python step1_cookies.py <VIDEO_ID> <YYYYMMDD>")
        sys.exit(1)

    VIDEO_ID = sys.argv[1]
    DATE_DIR = sys.argv[2]
    PROXY = "http://172.27.131.66:9981"  # 查hostname -I确认当前WSL IP
    OUTPUT_DIR = rf"H:\大镖客蒸馏\{DATE_DIR}"
    AUDIO_PATH = r"C:\Users\Administrator\Downloads\dbk_audio.wav"

    # 1. 创建目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 2. 关Chrome
    print("关闭Chrome...")
    subprocess.run(["taskkill", "/F", "/IM", "chrome.exe"], capture_output=True)
    time.sleep(2)

    # 3. 注入deno PATH
    env = os.environ.copy()
    env["PATH"] = r"C:\Users\Administrator\.deno\bin;" + env.get("PATH", "")

    # 4. 下载字幕
    print(f"下载字幕: {VIDEO_ID}")
    result = subprocess.run([
        sys.executable, "-m", "yt_dlp",
        "--cookies-from-browser", "chrome",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "zh-Hans,zh-Hant,zh,en",
        "--skip-download",
        "-o", os.path.join(OUTPUT_DIR, f"{VIDEO_ID}.%(ext)s"),
        "--proxy", PROXY,
        f"https://www.youtube.com/watch?v={VIDEO_ID}"
    ], capture_output=True, text=True, env=env)

    if result.stdout:
        print(result.stdout[-500:])
    err = [l for l in result.stderr.split('\n') if l.strip() and 'Deprecation' not in l and l]
    if err:
        print('\n'.join(err[-10:]))

    # 5. VTT -> 纯文本
    vtt_path = os.path.join(OUTPUT_DIR, f"{VIDEO_ID}.zh.vtt")
    txt_path = os.path.join(OUTPUT_DIR, f"{VIDEO_ID}_transcript.txt")

    if os.path.exists(vtt_path):
        with open(vtt_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        text = ' '.join(l.strip() for l in lines if l.strip()
            and '-->' not in l and l != 'WEBVTT' and not l.startswith('NOTE'))
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f"完成: {len(text)} 字 -> {txt_path}")
    else:
        print(f"警告: VTT文件未生成: {vtt_path}")
        sys.exit(1)

if __name__ == "__main__":
    main()

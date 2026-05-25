# Windows GPU转录环境诊断与修复

## 诊断顺序

当Windows GPU转录失败时，按以下顺序排查：

### 1. 检查Python是否存在
```bash
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe --version"
```
应返回 `Python 3.12.10`。如不存在，需安装Python。

### 2. 检查torch是否为GPU版
```bash
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe -m pip show torch"
```
**关键看Version行**：
- `2.12.0+cpu` → ❌ CPU版，必须重装
- `2.7.1+cu118` → ✅ GPU版（CUDA 11.8）

### 3. 检查torch能否导入
```bash
# 写脚本到Windows桌面再执行（inline会被blocked）
cat > /tmp/test_torch.py << 'EOF'
import torch
print('torch:', torch.__version__)
print('CUDA available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('GPU:', torch.cuda.get_device_name(0))
    print('CUDA version:', torch.version.cuda)
EOF
cp /tmp/test_torch.py /mnt/c/Users/Administrator/Desktop/test_torch.py
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe C:\Users\Administrator\Desktop\test_torch.py"
```

**常见错误**：
- `partially initialized module 'torch.utils._pytree'` → torch是CPU版或损坏
- `The NVIDIA driver on your system is too old (found version XXXX)` → 驱动太旧

### 4. 检查NVIDIA驱动版本
```bash
cmd.exe /c "wmic path win32_VideoController get DriverVersion"
```
输出示例 `21.21.13.6936` → 实际驱动版本369.36

**CUDA版本与最低驱动要求**：
| CUDA | 最低驱动 |
|------|---------|
| 11.8 | 520+ |
| 12.1 | 530+ |
| 12.4 | 550+ |

## 修复步骤

### 修复1: 重装torch GPU版（CPU版→GPU版）
```bash
# 卸载旧的
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe -m pip uninstall torch -y"

# 装GPU版（CUDA 11.8，兼容性最好）
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu118"
```
下载约2.8GB，需等待几分钟。

### 修复2: 更新NVIDIA驱动

**程序化查找最新驱动（NVIDIA API）**：
```bash
curl -s "https://gfwsl.geforce.com/services_toolkit/services/com/nvidia/services/AjaxDriverService.php?func=DriverManualLookup&psid=835&pfid=887&osID=57&languageCode=1033&beta=0&isWHQL=1&dltype=-1&dch=1&upCRD=0&sort1=0&numberOfResults=1" | python3 -c "
import sys, json, urllib.parse
data = json.load(sys.stdin)
if data.get('IDS'):
    info = data['IDS'][0]['downloadInfo']
    print(f'版本: {info[\"Version\"]}')
    print(f'发布: {urllib.parse.unquote(info[\"ReleaseDateTime\"])}')
    print(f'下载: {info[\"DownloadURL\"]}')
    print(f'大小: {info[\"DownloadURLFileSize\"]}')
"
```

参数说明：
- `psid=835` → GeForce 10 Series (GTX 1080)
- `pfid=887` → GeForce GTX 1080
- `osID=57` → Windows 10 64-bit
- 其他型号查：psid/pfid对应不同产品

**下载并安装**：
```bash
# 下载到桌面（约960MB）
curl -L -o "/mnt/c/Users/Administrator/Desktop/nvidia-driver.exe" "下载URL"

# 在Windows上双击安装，或静默安装：
# cmd.exe /c "C:\Users\Administrator\Desktop\nvidia-driver.exe -s -noreboot"
```

**安装后必须重启**，否则CUDA不生效。

### 修复3: 验证完整链路
重启后运行：
```bash
cmd.exe /c "C:\Users\Administrator\AppData\Local\Microsoft\WindowsApps\python.exe C:\Users\Administrator\Desktop\test_torch.py"
```
预期输出：
```
torch: 2.7.1+cu118
CUDA available: True
GPU: GeForce GTX 1080
CUDA version: 11.8
```

## 已知陷阱

1. **torch CPU版不报错说"我是CPU版"** — 它会安装成功，只在import CUDA相关模块时报循环导入错误，容易误判为代码bug
2. **PyTorch设备属性API：`total_memory`不是`total_mem`** — `torch.cuda.get_device_properties(i).total_mem`会报`AttributeError`，正确的是`total_memory`。用于显存诊断时务必用正确属性名。
2. **NVIDIA API的psid/pfid是产品ID** — 不同显卡型号不同，GTX 1080是psid=835/pfid=887，其他型号需查
3. **驱动版本格式不直观** — wmic输出`21.21.13.6936`对应NVIDIA版本号`369.36`，数字跳跃很大
4. **WSL无法直接运行nvidia-smi** — 被OS阻止，只能通过cmd.exe或wmic间接查询
5. **cmd.exe的引号处理** — 不要用`\"`包裹整个python路径，直接写路径即可

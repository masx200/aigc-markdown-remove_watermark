# 如何删除 AIGC 在图片里的水印？一键搞定！

如果你使用 AI 生成内容（AIGC）工具（如 Minimax Agent AI），你可能会发现生成的**图片文件**也被悄悄嵌入了"元数据水印"。

这些水印**肉眼不可见**，不影响图片显示效果，但却被嵌入到了图片文件的二进制数据中，用于溯源和追踪。

本文将教你如何识别和删除这些隐藏在 PNG / JPG 图片中的 AIGC 水印。

---

## AIGC 图片水印长什么样？

AIGC 水印是一段 JSON 数据，包含以下字段：

```json
{
  "Label": "AIGC",
  "ContentProducer": "Minimax Agent AI",
  "ProduceID": "00000000000000000000000000000000",
  "ReservedCode1": "304402200e3f2c3236bda22d4358ed1d9b9d...",
  "ContentPropagator": "Minimax Agent AI",
  "PropagateID": "00000000000000000000000000000000",
  "ReservedCode2": "3045022100a3fa527b3ede3ab5ba1e4d..."
}
```

其中 `ReservedCode1` 和 `ReservedCode2` 是 ECDSA 数字签名，用于验证水印的完整性。

### 水印对文件大小的影响

以一个实际项目（MultiNodeWatchPanel）的 git 提交记录为例，AIGC 水印嵌入前后文件大小变化：

| 文件 | 原始大小 | 水印后大小 | 增量 |
|------|---------|-----------|------|
| unknown.png | 106 B | 1,160 B | +1,054 B |
| favicon.png | 6,273 B | 7,329 B | +1,056 B |
| chrome.png | 819 B | 1,871 B | +1,052 B |
| 1panel-login.jpg | 180,731 B | 181,312 B | +581 B |
| 1panel-login-bg.jpg | 111,247 B | 111,828 B | +581 B |

PNG 文件每张增加约 1KB，JPG 文件每张增加约 580 字节。

---

## 水印的嵌入原理

不同图片格式，水印的嵌入方式不同：

### PNG 文件：`tEXt` 文本块

PNG 文件由多个"块"（Chunk）组成。AIGC 水印被插入为 `tEXt` 类型的文本块，关键字为 `AIGC`。

每个 PNG 文件会被插入 **两个** `tEXt` 块：

1. **内容生产水印**（ContentProducer）：记录内容由哪个 AI 生成
2. **内容传播水印**（ContentPropagator）：记录内容经过哪个平台传播

PNG 文件结构（含水印）：

```
┌──────────────┐
│ PNG 签名      │  8 字节固定头
├──────────────┤
│ IHDR 块      │  图像头信息
├──────────────┤
│ tEXt 块 (AIGC)│  ← 水印块 1（内容生产）
├──────────────┤
│ tEXt 块 (AIGC)│  ← 水印块 2（内容传播）
├──────────────┤
│ pHYs 块      │  像素物理尺寸
├──────────────┤
│ IDAT 块      │  图像压缩数据
├──────────────┤
│ IEND 块      │  文件结束标记
└──────────────┘
```

` tEXt` 块的二进制结构：

```
[4字节长度] [tEXt] [关键字AIGC\x00] [JSON值] [4字节CRC校验]
```

### JPG 文件：EXIF UserComment

JPG 文件使用 APP1 段（`0xFFE1`）存储 EXIF 元数据。AIGC 水印被写入 EXIF 的 UserComment 标签（标签号 `0x9286`），编码为 ASCII 字符串。

```
┌──────────────┐
│ FFD8 (SOI)   │  JPG 文件开始
├──────────────┤
│ FFE1 (APP1)  │  EXIF 段
│  ├─ Exif头   │
│  ├─ TIFF头   │
│  └─ UserComment│ ← AIGC 水印 JSON
├──────────────┤
│ ... 图像数据 ... │
├──────────────┤
│ FFD9 (EOI)   │  JPG 文件结束
└──────────────┘
```

---

## 检测图片是否包含 AIGC 水印

### 方法一：使用 `strings` 命令（Linux / macOS / Git Bash）

```bash
strings your_image.png | grep "AIGC"
```

如果输出包含 JSON 字符串，说明文件中存在 AIGC 水印。

### 方法二：使用 Python 检测

```python
import struct

def check_png_aigc(filepath):
    """检测 PNG 文件中的 AIGC 水印"""
    with open(filepath, 'rb') as f:
        data = f.read()

    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return False, "不是 PNG 文件"

    pos = 8
    found = False
    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        chunk_type = data[pos+4:pos+8]
        if chunk_type == b'tEXt':
            chunk_data = data[pos+8:pos+8+length]
            null_idx = chunk_data.index(0)
            keyword = chunk_data[:null_idx].decode('ascii')
            if keyword == 'AIGC':
                found = True
                value = chunk_data[null_idx+1:].decode('utf-8')
                print(f"  发现 AIGC 水印: {value[:100]}...")
        pos += 12 + length

    return found, "发现 AIGC 水印" if found else "未发现水印"

# 使用
found, msg = check_png_aigc("your_image.png")
print(msg)
```

---

## 删除 AIGC 水印的方法

### 方法一：Python 脚本删除 PNG 水印（推荐）

原理：解析 PNG 文件的所有块，跳过关键字为 `AIGC` 的 `tEXt` 块，重新组装文件。

```python
import struct
import zlib
import os
import sys

def remove_png_aigc_watermark(input_path, output_path=None):
    """删除 PNG 文件中的 AIGC tEXt 块"""
    if output_path is None:
        output_path = input_path

    with open(input_path, 'rb') as f:
        data = f.read()

    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError("不是有效的 PNG 文件")

    # PNG 签名
    result = bytearray(data[:8])
    removed = 0
    pos = 8

    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        chunk_type = data[pos+4:pos+8]
        chunk_data = data[pos+8:pos+8+length]
        crc = data[pos+8+length:pos+12+length]

        if chunk_type == b'tEXt':
            null_idx = chunk_data.index(0)
            keyword = chunk_data[:null_idx].decode('ascii')
            if keyword == 'AIGC':
                removed += 1
                pos += 12 + length
                continue  # 跳过此块

        # 写入保留的块
        result.extend(data[pos:pos+12+length])
        pos += 12 + length

    with open(output_path, 'wb') as f:
        f.write(result)

    return removed

# 单文件处理
count = remove_png_aigc_watermark("your_image.png", "your_image_clean.png")
print(f"已删除 {count} 个 AIGC 水印块")
```

### 方法二：Python 脚本删除 JPG 水印

JPG 文件的水印嵌在 EXIF 中，处理方式是移除或替换整个 EXIF APP1 段中的 UserComment 标签。

```python
def remove_jpg_aigc_watermark(input_path, output_path=None):
    """删除 JPG 文件中 EXIF UserComment 里的 AIGC 水印"""
    if output_path is None:
        output_path = input_path

    with open(input_path, 'rb') as f:
        data = bytearray(f.read())

    if data[:2] != b'\xff\xd8':
        raise ValueError("不是有效的 JPG 文件")

    # 查找并清除 AIGC JSON 字符串
    aigc_marker = b'{"AIGC":'
    removed = 0

    while True:
        idx = data.find(aigc_marker)
        if idx == -1:
            break
        # 找到 JSON 的结束位置
        depth = 0
        end = idx
        for i in range(idx, len(data)):
            if data[i:i+1] == b'{':
                depth += 1
            elif data[i:i+1] == b'}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        # 将水印区域清零
        data[idx:end] = b'\x00' * (end - idx)
        removed += 1

    with open(output_path, 'wb') as f:
        f.write(data)

    return removed

# 使用
count = remove_jpg_aigc_watermark("your_image.jpg", "your_image_clean.jpg")
print(f"已清除 {count} 处 AIGC 水印")
```

### 方法三：使用 exiftool 删除 JPG 的 EXIF 水印

如果你安装了 [ExifTool](https://exiftool.org/)，可以直接清除 UserComment：

```bash
# 删除 UserComment 标签
exiftool -UserComment= your_image.jpg

# 批量处理当前目录所有 JPG
exiftool -UserComment= *.jpg
```

### 方法四：批量处理整个项目

以下脚本可递归扫描目录，自动识别 PNG 和 JPG 文件并清除 AIGC 水印：

```python
import struct
import os
import sys

def remove_png_aigc(input_path):
    """删除 PNG 中的 AIGC tEXt 块，原地覆盖"""
    with open(input_path, 'rb') as f:
        data = f.read()

    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return 0

    result = bytearray(data[:8])
    removed = 0
    pos = 8

    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos+4])[0]
        chunk_type = data[pos+4:pos+8]
        chunk_data = data[pos+8:pos+8+length]

        if chunk_type == b'tEXt':
            null_idx = chunk_data.index(0)
            keyword = chunk_data[:null_idx].decode('ascii')
            if keyword == 'AIGC':
                removed += 1
                pos += 12 + length
                continue

        result.extend(data[pos:pos+12+length])
        pos += 12 + length

    if removed > 0:
        with open(input_path, 'wb') as f:
            f.write(result)

    return removed

def remove_jpg_aigc(input_path):
    """清除 JPG 中 EXIF UserComment 的 AIGC JSON"""
    with open(input_path, 'rb') as f:
        data = bytearray(f.read())

    if data[:2] != b'\xff\xd8':
        return 0

    aigc_marker = b'{"AIGC":'
    removed = 0

    while True:
        idx = data.find(aigc_marker)
        if idx == -1:
            break
        depth = 0
        end = idx
        for i in range(idx, len(data)):
            if data[i:i+1] == b'{':
                depth += 1
            elif data[i:i+1] == b'}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        data[idx:end] = b'\x00' * (end - idx)
        removed += 1

    if removed > 0:
        with open(input_path, 'wb') as f:
            f.write(data)

    return removed

def batch_clean(directory):
    """递归扫描目录，批量清除 AIGC 水印"""
    total_files = 0
    total_removed = 0

    for root, dirs, files in os.walk(directory):
        for filename in files:
            filepath = os.path.join(root, filename)
            ext = filename.lower().rsplit('.', 1)[-1]

            if ext == 'png':
                count = remove_png_aigc(filepath)
            elif ext in ('jpg', 'jpeg'):
                count = remove_jpg_aigc(filepath)
            else:
                continue

            if count > 0:
                total_files += 1
                total_removed += count
                print(f"  [{ext.upper()}] {filepath} -> 删除 {count} 个水印块")

    print(f"\n处理完成！共处理 {total_files} 个文件，删除 {total_removed} 个水印块")

# 使用：传入项目目录路径
if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else '.'
    batch_clean(target)
```

运行方式：

```bash
# 处理当前目录
python remove_aigc_watermark.py .

# 处理指定目录
python remove_aigc_watermark.py /path/to/your/project
```

---

## 实际案例：从 git 提交中恢复干净的图片

如果你在项目中不小心提交了带水印的图片，可以通过以下方式恢复：

### 方法一：用 git checkout 还原单个文件

```bash
# 查看哪个提交引入了水印
git log --oneline -- your_image.png

# 从水印前的提交恢复文件
git checkout <watermark之前的commit>^ -- your_image.png
```

### 方法二：批量恢复所有被水印的图片

结合本节脚本，先批量清除水印，再提交：

```bash
# 运行清除脚本
python remove_aigc_watermark.py ./frontend/src/assets/images

# 提交清除结果
git add -A
git commit -m "chore: remove AIGC metadata watermarks from images"
```

---

## 注意事项

- **不影响画质**：AIGC 水印存储在元数据区域，删除后**不会**影响图片的显示效果和画质
- **备份文件**：批量处理前建议先备份，或使用 git 管理确保可回滚
- **合规使用**：在某些场景下（如 AI 生成内容的商业发布），保留水印可能是平台的使用条款要求，请根据实际情况判断是否删除
- **其他格式**：本文仅覆盖 PNG 和 JPG 两种最常见格式，WebP、SVG 等格式的水印机制可能不同

---

## 总结

| 方法 | 适用格式 | 难度 | 推荐场景 |
|------|---------|------|---------|
| Python 脚本（PNG） | PNG | 低 | 单文件或批量 |
| Python 脚本（JPG） | JPG/JPEG | 低 | 单文件或批量 |
| exiftool | JPG | 低 | 已安装 exiftool 的环境 |
| git checkout | 全部 | 低 | 可从 git 历史恢复时 |
| 批量脚本 | PNG + JPG | 低 | 整个项目批量处理 |

AIGC 图片水印本质上是嵌入在文件元数据中的 JSON 数据，不涉及像素修改。理解其嵌入原理后，用几十行 Python 代码即可批量清除，让图片文件回归干净状态。

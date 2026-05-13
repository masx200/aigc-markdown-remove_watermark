#!/usr/bin/env python3
"""
AIGC 图片水印批量清除工具

删除嵌入在 PNG 和 JPG 文件中的 AIGC 元数据水印（Minimax Agent AI 等平台生成）。

PNG: 移除关键字为 "AIGC" 的 tEXt 块
JPG: 移除包含 AIGC JSON 的 EXIF APP1 段

用法:
    python remove_aigc_watermark.py [目录路径]
    python remove_aigc_watermark.py                  # 默认当前目录
    python remove_aigc_watermark.py ./frontend/src   # 指定目录
"""

import struct
import os
import sys


# ── PNG 处理 ──────────────────────────────────────────────────────────────────

def remove_png_aigc(filepath):
    """删除 PNG 文件中关键字为 AIGC 的 tEXt 块，原地覆盖。"""
    with open(filepath, 'rb') as f:
        data = f.read()

    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return 0

    result = bytearray(data[:8])
    removed = 0
    pos = 8

    while pos < len(data):
        length = struct.unpack('>I', data[pos:pos + 4])[0]
        chunk_type = data[pos + 4:pos + 8]
        chunk_data = data[pos + 8:pos + 8 + length]

        if chunk_type == b'tEXt':
            null_idx = chunk_data.index(0)
            keyword = chunk_data[:null_idx].decode('ascii')
            if keyword == 'AIGC':
                removed += 1
                pos += 12 + length
                continue

        result.extend(data[pos:pos + 12 + length])
        pos += 12 + length

    if removed > 0:
        with open(filepath, 'wb') as f:
            f.write(result)

    return removed


# ── JPG 处理 ──────────────────────────────────────────────────────────────────

def remove_jpg_aigc(filepath):
    """删除 JPG 文件中包含 AIGC JSON 的 EXIF APP1 段，原地覆盖。"""
    with open(filepath, 'rb') as f:
        data = bytearray(f.read())

    if data[:2] != b'\xff\xd8':
        return 0

    removed = 0
    result = bytearray(data[:2])  # SOI
    pos = 2

    while pos < len(data) - 1:
        if data[pos] != 0xFF:
            # 已经进入图像数据流，把剩余部分全部拷贝
            result.extend(data[pos:])
            break

        marker = data[pos:pos + 2]

        # SOS (Start of Scan) — 后面是图像数据，不再有元数据
        if marker == b'\xff\xda':
            result.extend(data[pos:])
            break

        # 没有长度的独立标记（RST0-RST7, TEM）
        if 0xD0 <= data[pos + 1] <= 0xD9:
            result.extend(marker)
            pos += 2
            continue

        # 读取段长度
        seg_len = struct.unpack('>H', data[pos + 2:pos + 4])[0]
        seg_data = data[pos + 4:pos + 2 + seg_len]

        is_aigc_app1 = (
            marker == b'\xff\xe1'
            and b'Exif' in seg_data[:6]
            and b'"AIGC"' in seg_data
        )

        if is_aigc_app1:
            removed += 1
        else:
            result.extend(data[pos:pos + 2 + seg_len])

        pos += 2 + seg_len

    if removed > 0:
        with open(filepath, 'wb') as f:
            f.write(result)

    return removed


# ── 批量扫描 ──────────────────────────────────────────────────────────────────

def batch_clean(directory):
    """递归扫描目录，清除所有 PNG/JPG 中的 AIGC 水印。"""
    total_files = 0
    total_chunks = 0

    for root, _dirs, files in os.walk(directory):
        # 跳过隐藏目录和 node_modules
        _dirs[:] = [d for d in _dirs if not d.startswith('.') and d != 'node_modules']

        for filename in sorted(files):
            ext = filename.lower().rsplit('.', 1)[-1] if '.' in filename else ''
            if ext not in ('png', 'jpg', 'jpeg'):
                continue

            filepath = os.path.join(root, filename)

            try:
                if ext == 'png':
                    count = remove_png_aigc(filepath)
                else:
                    count = remove_jpg_aigc(filepath)
            except Exception as e:
                print(f"  [ERROR] {filepath}: {e}")
                continue

            if count > 0:
                total_files += 1
                total_chunks += count
                size = os.path.getsize(filepath)
                label = 'PNG' if ext == 'png' else 'JPG'
                print(f"  [{label}] {filepath}  (-{count} watermark chunks)  {size:,} B")

    print(f"\nDone. {total_files} files cleaned, {total_chunks} watermark chunks removed.")
    return total_files, total_chunks


# ── 入口 ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else '.'
    target = os.path.abspath(target)

    if not os.path.isdir(target):
        print(f"Error: {target} is not a directory", file=sys.stderr)
        sys.exit(1)

    print(f"Scanning: {target}\n")
    batch_clean(target)

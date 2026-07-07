#!/usr/bin/env python3
"""
image_resize.py — 批量为资质材料图片调整尺寸、DPI 并压缩。

功能：
- 遍历源目录中的 jpg/png 文件
- 缩放到目标宽度（默认 4800 DXA ≈ 170mm，适配 A4 打印）
- 重采样到目标 DPI（默认 150）
- 按质量压缩（默认 85）
- 跳过 _HD 后缀的文件
- 输出到目标目录

用法：
    python image_resize.py source_dir/ output_dir/ [--width 4800] [--dpi 150] [--quality 85]

依赖：
    pip install Pillow
"""

import sys
import os
import argparse
from pathlib import Path


def _check_dependencies():
    missing = []
    try:
        import PIL  # noqa: F401
    except ImportError:
        missing.append("Pillow")
    return missing


def _print_install_hint(packages):
    print(f"缺少依赖包：{' '.join(packages)}")
    print(f"请运行：pip install {' '.join(packages)}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# 核心逻辑
# ---------------------------------------------------------------------------
def resize_image(input_path, output_path, target_width_px, target_dpi, quality):
    """调整单张图片的尺寸、DPI 并保存为 JPEG。"""
    from PIL import Image

    img = Image.open(input_path)

    # 原始模式：RGBA → RGB 转换
    if img.mode in ('RGBA', 'P', 'LA'):
        rgb_img = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        rgb_img.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
        img = rgb_img
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    # 计算等比缩放后的高度
    orig_w, orig_h = img.size
    scale = target_width_px / orig_w
    new_w = target_width_px
    new_h = int(orig_h * scale)

    img = img.resize((new_w, new_h), Image.LANCZOS)

    # 设置 DPI
    img.info['dpi'] = (target_dpi, target_dpi)

    # 保存为 JPEG（统一格式）
    output_path = str(output_path)
    if not output_path.lower().endswith(('.jpg', '.jpeg', '.png')):
        output_path = os.path.splitext(output_path)[0] + '.jpg'
    img.save(output_path, 'JPEG', quality=quality, dpi=(target_dpi, target_dpi))
    return output_path


def process_directory(src_dir, dst_dir, width, dpi, quality):
    """遍历源目录，处理所有图片。"""
    src_path = Path(src_dir)
    dst_path = Path(dst_dir)

    if not src_path.exists():
        print(f"错误：源目录不存在 — {src_dir}")
        sys.exit(1)

    dst_path.mkdir(parents=True, exist_ok=True)

    image_extensions = ('.jpg', '.jpeg', '.png')
    files = sorted(
        [f for f in src_path.iterdir()
         if f.suffix.lower() in image_extensions and f.is_file()]
    )

    if not files:
        print(f"未找到 jpg/png 文件：{src_dir}")
        return

    skipped = []
    processed = []

    for file in files:
        stem = file.stem
        # 跳过 _HD 后缀
        if stem.endswith('_HD'):
            skipped.append(file.name)
            continue

        output_name = f"{stem}.jpg"
        output_path = dst_path / output_name

        try:
            result = resize_image(str(file), str(output_path), width, dpi, quality)
            processed.append((file.name, result))
        except Exception as e:
            print(f"处理失败 {file.name}: {e}")

    # 汇总
    print(f"\n处理完成：")
    print(f"  成功: {len(processed)} 张")
    if skipped:
        print(f"  跳过 (_HD): {len(skipped)} 张 — {', '.join(skipped)}")
    for src_name, dst_name in processed:
        src_sz = os.path.getsize(os.path.join(src_dir, src_name))
        dst_sz = os.path.getsize(dst_name)
        ratio = dst_sz / src_sz * 100 if src_sz else 0
        print(f"  {src_name} → {os.path.basename(dst_name)}  "
              f"({src_sz//1024}KB → {dst_sz//1024}KB, {ratio:.0f}%)")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="批量调整资质图片尺寸、DPI 并压缩"
    )
    parser.add_argument('src_dir', help='源图片目录')
    parser.add_argument('dst_dir', help='输出目录')
    parser.add_argument('--width', type=int, default=4800,
                        help='目标宽度（像素），默认 4800（≈170mm A4）')
    parser.add_argument('--dpi', type=int, default=150,
                        help='目标 DPI，默认 150')
    parser.add_argument('--quality', type=int, default=85,
                        help='JPEG 压缩质量 (1-100)，默认 85')

    if len(sys.argv) < 3:
        parser.print_help()
        sys.exit(1)

    args = parser.parse_args()

    missing = _check_dependencies()
    if missing:
        _print_install_hint(missing)

    if not (1 <= args.quality <= 100):
        print("错误：quality 参数应在 1-100 之间")
        sys.exit(1)

    process_directory(args.src_dir, args.dst_dir, args.width, args.dpi, args.quality)


if __name__ == '__main__':
    main()

from PIL import Image

def combine_images_horizontally():
    """
    将三张图片水平拼接成一张，并添加白色边距和间距。
    """
    # --- 配置区域 ---
    # 你的三张图片的文件名
    image_paths = ['talk.png', 'graph.png', 'dashboard.png']
    # 输出的最终图片文件名
    output_path = 'combined_ui.png'
    # 图片之间的间距（像素）
    spacing = 20
    # 整个图片周围的边距（像素）
    padding = 25
    # 背景颜色 (R, G, B) - (255, 255, 255) 是白色
    background_color = (255, 255, 255)

    try:
        # 打开所有图片
        images = [Image.open(path) for path in image_paths]
    except FileNotFoundError as e:
        print(f"错误：找不到图片文件 {e.filename}。请确保图片和脚本在同一个文件夹下。")
        return

    # --- 统一图片高度 ---
    # 找到所有图片中的最小高度，以避免拉伸导致模糊
    min_height = min(img.height for img in images)

    resized_images = []
    for img in images:
        # 如果图片高度与最小高度不同，则按比例缩放
        if img.height != min_height:
            # 计算新的宽度以保持长宽比
            scale_ratio = min_height / img.height
            new_width = int(img.width * scale_ratio)
            # 使用高质量的ANTIALIAS算法进行缩放
            img = img.resize((new_width, min_height), Image.Resampling.LANCZOS)
        resized_images.append(img)

    # --- 计算最终图片的尺寸 ---
    # 总宽度 = 所有图片宽度之和 + 间距 + 两侧边距
    total_width = sum(img.width for img in resized_images) + spacing * (len(images) - 1) + padding * 2
    # 总高度 = 统一后的高度 + 上下边距
    total_height = min_height + padding * 2

    # --- 创建新的空白图片（画布）---
    canvas = Image.new('RGB', (total_width, total_height), background_color)

    # --- 将图片粘贴到画布上 ---
    current_x = padding
    for img in resized_images:
        canvas.paste(img, (current_x, padding))
        current_x += img.width + spacing

    # --- 保存最终的图片 ---
    canvas.save(output_path)
    print(f"成功！三张图片已合并为: {output_path}")

if __name__ == '__main__':
    combine_images_horizontally()
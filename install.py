#!/usr/bin/env python3
"""7 Wonders: Ancient Alien Makeover 简体中文汉化补丁安装器。
用法:
  python install.py "<游戏目录>"           安装汉化
  python install.py "<游戏目录>" --restore 还原英文
需要 Python 3.8+ 与 Pillow（或直接运行 Releases 中的独立 exe），以及正版游戏。
本仓库与安装器不包含任何游戏原始资源。
"""
import io, os, re, shutil, struct, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
FONT_NAMES = ["BremenFull", "BremenGold", "KozukaGothic", "LithosFX", "LithosFull", "LithosGold"]

PATCHES = [
    (
        "7WEngine/ToolTipText.lua",
        b"'[%a%d%.-_\\' ]+'",
        b"'[^\\r\\n]+'      ",
    ),
    (
        "QuestEngine2/Localization.lua",
        b"  if LanguageChangedUserHandler then\r\n    LanguageChangedUserHandler()\r\n  end",
        b"  if ReloadLocalizeConstants then\r\n    ReloadLocalizeConstants()\r\n  end      ",
    ),
    (
        "Shell/Options.lua",
        b"Confirmation( 'Exit to the Main Menu?', 'Are you sure?' )",
        "Confirmation( '返回主菜单？', '确定吗？' )".encode("utf-8"),
    ),
]


def find_chinese_fonts():
    fdir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    bold = None
    reg = None
    for cand in ("msyhbd.ttc", "msyhbd.ttf", "simhei.ttf", "Dengb.ttf"):
        p = os.path.join(fdir, cand)
        if os.path.exists(p):
            bold = p
            break
    for cand in ("msyh.ttc", "msyh.ttf", "simhei.ttf", "Deng.ttf"):
        p = os.path.join(fdir, cand)
        if os.path.exists(p):
            reg = p
            break
    if not bold and reg:
        bold = reg
    if not reg and bold:
        reg = bold
    if not bold:
        sys.exit("找不到 Windows 中文字体（msyh/simhei），请确认系统字体目录正常。")
    return bold, reg


def guess_game():
    cands = [
        r"C:\Program Files (x86)\Steam\steamapps\common\7 Wonders Ancient Alien Makeover",
        r"C:\Program Files\Steam\steamapps\common\7 Wonders Ancient Alien Makeover",
        r"D:\SteamLibrary\steamapps\common\7 Wonders Ancient Alien Makeover",
        r"E:\SteamLibrary\steamapps\common\7 Wonders Ancient Alien Makeover",
    ]
    for p in cands:
        if os.path.exists(os.path.join(p, "Contents.dat")):
            return p
    print("没有自动找到游戏目录。")
    print("请在 Steam 中右键游戏 -> 管理 -> 浏览本地文件，复制地址栏路径。")
    return input("请粘贴游戏目录路径: ").strip().strip('"')


def read_toc(f):
    f.seek(0)
    magic, ver, toc_off, unk = struct.unpack("<IIQQ", f.read(24))
    if magic != 0xECEDDECE:
        sys.exit("Contents.dat 格式异常，请先在 Steam 中验证游戏文件完整性。")
    f.seek(toc_off)
    toc = f.read()
    count = struct.unpack_from("<I", toc, 0)[0]
    names_base = 4 + count * 24 + 4
    entries = {}
    for i in range(count):
        off, sz, flg, noff = struct.unpack_from("<QQII", toc, 4 + i * 24)
        end = toc.find(b"\x00", names_base + noff)
        name = toc[names_base + noff : end].decode("utf-8", "replace")
        entries[name] = (off, sz, flg)
    return entries


def make_gold_glyph(mask_img):
    w, h = mask_img.size
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = grad.load()
    mpx = mask_img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        if t < 0.35:
            u = t / 0.35
            r, g, b = 255, int(245 - 50 * u), int(175 - 125 * u)
        elif t < 0.75:
            u = (t - 0.35) / 0.40
            r, g, b = int(255 - 20 * u), int(195 - 65 * u), int(50 - 35 * u)
        else:
            u = (t - 0.75) / 0.25
            r, g, b = int(235 - 55 * u), int(130 - 50 * u), int(15 - 10 * u)
        for x in range(w):
            a = mpx[x, y]
            if a:
                px[x, y] = (r, g, b, a)

    outline_mask = mask_img.filter(ImageFilter.MaxFilter(3))
    outline = Image.new("RGBA", (w, h), (120, 55, 5, 255))
    outline.putalpha(outline_mask)

    shadow_mask = mask_img.filter(ImageFilter.GaussianBlur(1.2))
    shadow = Image.new("RGBA", (w, h), (40, 18, 0, 170))
    shadow.putalpha(shadow_mask.point(lambda v: int(v * 0.65)))

    canvas = Image.new("RGBA", (w + 3, h + 3), (0, 0, 0, 0))
    canvas.alpha_composite(shadow, (2, 2))
    canvas.alpha_composite(outline, (0, 0))
    canvas.alpha_composite(grad, (0, 0))
    return canvas


def make_fx_glyph(mask_img):
    w, h = mask_img.size
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = grad.load()
    mpx = mask_img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        if t < 0.25:
            v = int(210 - 30 * (t / 0.25))
        elif t < 0.5:
            v = int(180 + 55 * ((t - 0.25) / 0.25))
        elif t < 0.75:
            v = int(235 - 80 * ((t - 0.5) / 0.25))
        else:
            v = int(155 + 35 * ((t - 0.75) / 0.25))
        for x in range(w):
            a = mpx[x, y]
            if a:
                px[x, y] = (v, v, v, a)
    return grad


def build_fonts(dat_path, dict_text, out_fonts_dir):
    ttf_bold, ttf_reg = find_chinese_fonts()
    os.makedirs(out_fonts_dir, exist_ok=True)
    extra_punct = "，。！？：；、“”‘’（）【】《》—…·～返回主菜单确定吗"

    with open(dat_path, "rb") as f:
        entries = read_toc(f)
        for idx_n, fn in enumerate(FONT_NAMES, 1):
            print(f"[{idx_n}/6] 正在生成中文字库 {fn} ...")
            off_fnt, sz_fnt, _ = entries[f"Fonts/{fn}.fnt"]
            f.seek(off_fnt)
            orig_fnt = f.read(sz_fnt).decode("utf-8")

            off_png, sz_png, _ = entries[f"Fonts/{fn}.png"]
            f.seek(off_png)
            orig_png = Image.open(io.BytesIO(f.read(sz_png))).convert("RGBA")

            existing_codes = set(int(x) for x in re.findall(r"CharCode\s+(\d+)", orig_fnt))
            hs = [int(x) for x in re.findall(r"TexSize\s*\[\s*\d+\s+(\d+)\s*\]", orig_fnt)]
            cell_h = max(hs)

            needed = set(ch for ch in dict_text if ord(ch) > 127 and ord(ch) not in existing_codes)
            for ch in extra_punct:
                if ord(ch) not in existing_codes:
                    needed.add(ch)
            needed = sorted(needed)

            if fn == "KozukaGothic":
                font_size, ttf, atlas_w, glyph_h = int(cell_h * 0.60), ttf_reg, 3072, cell_h
            elif fn == "LithosFX":
                font_size, ttf, atlas_w, glyph_h = int(cell_h * 0.58), ttf_bold, 4096, 100
            else:
                font_size, ttf, atlas_w, glyph_h = int(cell_h * 0.68), ttf_bold, 2048, cell_h

            font = ImageFont.truetype(ttf, font_size)
            is_gold = "Gold" in fn
            is_fx = fn == "LithosFX"
            pad = 4 if is_gold else 2

            ow, oh = orig_png.size
            tmp_draw = ImageDraw.Draw(Image.new("L", (10, 10)))
            placements = []
            x, y = 2, oh + 4
            for ch in needed:
                bbox = tmp_draw.textbbox((0, 0), ch, font=font)
                bw = max(bbox[2] - bbox[0], 4)
                gw = bw + pad * 2
                if x + gw + 2 > atlas_w:
                    x = 2
                    y += glyph_h + 2
                placements.append((ch, x, y, gw, bbox))
                x += gw + 2

            atlas_h = (y + glyph_h + 4 + 3) & ~3
            atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
            atlas.paste(orig_png, (0, 0))

            ref_bbox = tmp_draw.textbbox((0, 0), "永", font=font)
            ref_bh = max(ref_bbox[3] - ref_bbox[1], 4)
            base_dy = int((glyph_h - ref_bh) * 0.45) - ref_bbox[1]

            extra_blocks = []
            for ch, gx, gy, gw, bbox in placements:
                mask = Image.new("L", (gw, glyph_h), 0)
                mdraw = ImageDraw.Draw(mask)
                mdraw.text((pad - bbox[0], base_dy), ch, font=font, fill=255)

                if is_gold:
                    gimg = make_gold_glyph(mask)
                    atlas.alpha_composite(
                        gimg.crop((0, 0, min(gimg.width, atlas_w - gx), min(gimg.height, atlas_h - gy))),
                        (gx, gy),
                    )
                elif is_fx:
                    atlas.alpha_composite(make_fx_glyph(mask), (gx, gy))
                else:
                    gimg = Image.new("RGBA", (gw, glyph_h), (255, 255, 255, 255))
                    gimg.putalpha(mask)
                    atlas.alpha_composite(gimg, (gx, gy))

                extra_blocks.append(
                    f'\t\t"Hot::FontChar" {{\r\n'
                    f"\t\t\tCharCode {ord(ch)}\r\n"
                    f"\t\t\tTexPosition [ {gx} {gy} ]\r\n"
                    f"\t\t\tTexSize [ {gw} {glyph_h} ]\r\n"
                    f"\t\t\tACWidths [ 0 0 ]\r\n"
                    f"\t\t}}\r\n"
                )

            # 将空格（CharCode 32）步进宽度缩为 1px，配合字间空格实现全界面自动换行
            def repl_space(m):
                blk = m.group(0)
                blk = re.sub(r"TexSize\s*\[\s*\d+\s+(\d+)\s*\]", r"TexSize [ 1 \1 ]", blk)
                blk = re.sub(r"ACWidths\s*\[\s*-?\d+\s+-?\d+\s*\]", "ACWidths [ 0 0 ]", blk)
                return blk

            patched_fnt, _ = re.subn(
                r'"Hot::FontChar"\s*\{\s*CharCode\s+32\b[^}]*\}', repl_space, orig_fnt, count=1
            )
            idx = patched_fnt.find("\t]\r\n\tPairs [")
            if idx == -1:
                idx = patched_fnt.find("\t]\n\tPairs [")
            if idx == -1:
                sys.exit(f"解析 {fn}.fnt 失败。")
            new_fnt = patched_fnt[:idx] + "".join(extra_blocks) + patched_fnt[idx:]

            open(os.path.join(out_fonts_dir, f"{fn}.fnt"), "w", encoding="utf-8", newline="").write(new_fnt)
            atlas.save(os.path.join(out_fonts_dir, f"{fn}.png"), optimize=True)


def patch_contents_dat(dat_path, reverse=False):
    with open(dat_path, "r+b") as f:
        entries = read_toc(f)
        for rel_name, old_b, new_b in PATCHES:
            assert len(new_b) <= len(old_b), f"Patch too long for {rel_name}"
            new_b = new_b + b" " * (len(old_b) - len(new_b))
            src_b, dst_b = (new_b, old_b) if reverse else (old_b, new_b)
            off, sz, _ = entries[rel_name]
            f.seek(off)
            data = f.read(sz)
            idx = data.find(src_b)
            if idx != -1:
                f.seek(off + idx)
                f.write(dst_b)
                print(f"{'已还原' if reverse else '已修补'} {rel_name}")
            elif data.find(dst_b) != -1:
                print(f"跳过 {rel_name}（已是目标状态）")
            else:
                print(f"警告: 在 {rel_name} 中未找到匹配特征，跳过")
        f.flush()


def restore(game):
    loc = os.path.join(game, "Localization")
    if os.path.isdir(loc):
        shutil.rmtree(loc)
        print("已删除 Localization 汉化目录")
    dat = os.path.join(game, "Contents.dat")
    bak = os.path.join(game, "Contents.dat.bak_zh")
    if os.path.exists(bak):
        shutil.copy2(bak, dat)
        print("已从 Contents.dat.bak_zh 还原原版 Contents.dat")
    elif os.path.exists(dat):
        patch_contents_dat(dat, reverse=True)
    print("还原完成！")


def main():
    game = guess_game()
    if len(sys.argv) >= 2 and not sys.argv[1].startswith("--"):
        game = sys.argv[1]
    print("游戏目录:", game)

    if "--restore" in sys.argv:
        return restore(game)

    dat = os.path.join(game, "Contents.dat")
    if not os.path.exists(dat):
        sys.exit("不是有效的游戏目录（找不到 Contents.dat）")

    bak = os.path.join(game, "Contents.dat.bak_zh")
    if not os.path.exists(bak):
        print("正在备份原版 Contents.dat ...")
        shutil.copy2(dat, bak)
        print("已备份到", bak)

    dict_src = os.path.join(HERE, "translation", "Dictionary.txt")
    dict_text = open(dict_src, encoding="utf-8-sig", newline="").read()

    loc_root = os.path.join(game, "Localization")
    loc_zh = os.path.join(loc_root, "Chinese")
    os.makedirs(loc_zh, exist_ok=True)
    open(os.path.join(loc_root, "Dictionary.txt"), "w", encoding="utf-8-sig", newline="").write(
        "[Chinese]\r\n简体中文\r\n"
    )
    open(os.path.join(loc_zh, "Dictionary.txt"), "w", encoding="utf-8-sig", newline="").write(dict_text)

    build_fonts(dat, dict_text, os.path.join(loc_zh, "Fonts"))
    patch_contents_dat(dat, reverse=False)
    print("\n汉化安装完成！现在可以启动游戏了。")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if str(e):
            print(e)
    except Exception as e:
        print("出错了:", e)
    if len(sys.argv) < 2:
        input("按回车键退出...")

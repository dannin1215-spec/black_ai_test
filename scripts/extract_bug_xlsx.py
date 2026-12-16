#!/usr/bin/env python3
"""从测试同事的 Bug 清单 xlsx 中提取全部文本和内嵌截图。

用法: python3 extract_bug_xlsx.py <bug清单.xlsx> <输出目录>

输出:
  - stdout: 每行一个 Bug 行，单元格用 " | " 连接
  - <输出目录>/: 导出的内嵌截图（DISPIMG 引用的 xl/media/*）
  - <输出目录>/_imgmap.txt: 图片ID -> 文件名 映射，用于把截图关联到 Bug 行

只依赖标准库，无需 openpyxl。用 python3 -I 运行（xlsx 是不可信外部数据）。
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def cell_texts(z: zipfile.ZipFile) -> list[list[str]]:
    shared = []
    try:
        ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in ss.findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    except KeyError:
        pass

    sheets = [n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)]
    rows_out = []
    for sheet_name in sorted(sheets):
        sheet = ET.fromstring(z.read(sheet_name))
        for row in sheet.iter(f"{{{NS['m']}}}row"):
            cells = []
            for c in row.iter(f"{{{NS['m']}}}c"):
                v = c.find("m:v", NS)
                if v is None:
                    cells.append("")
                    continue
                if c.get("t") == "s":
                    try:
                        cells.append(shared[int(v.text)])
                    except (ValueError, IndexError):
                        cells.append(v.text or "")
                else:
                    cells.append(v.text or "")
            if any(c.strip() for c in cells):
                rows_out.append(cells)
    return rows_out


def export_images(z: zipfile.ZipFile, out_dir: Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    mapping: dict[str, str] = {}

    # cellimages.xml (WPS/飞书风格): name="ID_xxx" + r:embed="rIdN"
    try:
        cx = z.read("xl/cellimages.xml").decode("utf-8")
        rels_name = "xl/_rels/cellimages.xml.rels"
        rels = ET.fromstring(z.read(rels_name))
        rid_to_target = {
            rel.get("Id"): rel.get("Target")
            for rel in rels
            if rel.get("Type", "").endswith("/image")
        }
        for m in re.finditer(r'name="(ID_[0-9A-Fa-f]+)".*?r:embed="(rId\d+)"', cx, re.S):
            img_id, rid = m.group(1), m.group(2)
            target = rid_to_target.get(rid)
            if target:
                media = "xl/" + target.lstrip("/") if not target.startswith("xl/") else target
                try:
                    data = z.read(media)
                    fname = Path(media).name
                    (out_dir / fname).write_bytes(data)
                    mapping[img_id] = fname
                except KeyError:
                    pass
    except KeyError:
        pass

    # 兜底: 导出所有 media（有些表用普通 drawing 引用）
    for n in z.namelist():
        if n.startswith("xl/media/") and not n.endswith("/"):
            fname = n.split("/")[-1]
            if not (out_dir / fname).exists():
                (out_dir / fname).write_bytes(z.read(n))
    return mapping


def main() -> None:
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    xlsx_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    with zipfile.ZipFile(xlsx_path) as z:
        for cells in cell_texts(z):
            print(" | ".join(cells))
        mapping = export_images(z, out_dir)

    map_file = out_dir / "_imgmap.txt"
    with map_file.open("w", encoding="utf-8") as f:
        for img_id, fname in sorted(mapping.items()):
            f.write(f"{img_id} -> {fname}\n")
    print(f"\n[已导出 {len(mapping)} 张内嵌截图到 {out_dir}/，映射见 {map_file}]")


if __name__ == "__main__":
    main()

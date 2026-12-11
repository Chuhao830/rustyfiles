#!/usr/bin/env python3
"""让「直角界面」开关覆盖新代码：把界面里写死的圆角全部改走 crate::theme::corner()。

上游更新后，只要新代码里还写着 .rounded(px(6.)) 这种硬编码半径，
这个开关就管不到它。跑一遍本脚本，所有圆角都会经过同一个出口，开关重新完整生效。

    python normalize_corners.py            改写（幂等：已经改过的不再动）
    python normalize_corners.py --check    只报告还剩多少处没走开关，不改文件

规则（与手工版本保持一致）：
    .rounded_full()              -> .rounded(crate::theme::radius_full())
    .rounded(theme::RADIUS)      -> .rounded(crate::theme::radius())
    .rounded(theme::RADIUS_SM)   -> .rounded(crate::theme::radius_sm())
    .rounded(<别的表达式>)        -> .rounded(crate::theme::corner(<别的表达式>))
    .rounded_tl/tr/bl/br/t/b/l/r(<表达式>) -> 同样包一层 corner(...)

顺带把设置项的文案补进 zh-Hans / zh-Hant / _source（已存在就跳过）。
"""

import json
import os
import re
import sys

METHODS = (
    "rounded_full", "rounded_tl", "rounded_tr", "rounded_bl", "rounded_br",
    "rounded_t", "rounded_b", "rounded_l", "rounded_r", "rounded",
)
ROOTS = ("crates/rf-app/src", "crates/rf-win/src")

ALREADY = ("crate::theme::corner(", "crate::theme::radius()",
           "crate::theme::radius_sm()", "crate::theme::radius_full()")

LOCALES = {
    "crates/rf-app/locales/zh-Hans.json": (
        '"4440417b": "直角界面（方角）"',
        '"ab5e2dab": "界面的所有圆角都变成直角：卡片、按钮、菜单、对话框和窗口边框。关闭时保持原版的圆角外观。"',
    ),
    "crates/rf-app/locales/zh-Hant.json": (
        '"4440417b": "直角介面（方角）"',
        '"ab5e2dab": "介面的所有圓角都變成直角：卡片、按鈕、選單、對話框和視窗邊框。關閉時保持原版的圓角外觀。"',
    ),
}


def match_paren(text, open_idx, limit):
    """open_idx 指向 '('，返回配对 ')' 的下标；跳过字符串与注释里的括号。"""
    depth = 0
    i = open_idx
    while i < limit:
        c = text[i]
        if c == '"':
            i += 1
            while i < limit:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    break
                i += 1
        elif c == "'" and i + 2 < limit and text[i + 2] == "'":
            i += 3
            continue
        elif c == "/" and i + 1 < limit and text[i + 1] == "/":
            j = text.find("\n", i)
            i = limit if j < 0 else j
            continue
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def rewrite(text):
    out = []
    i = 0
    n = len(text)
    hits = 0
    while i < n:
        if text[i] == ".":
            for m in METHODS:
                head = "." + m + "("
                if text.startswith(head, i):
                    open_idx = i + len(head) - 1
                    close_idx = match_paren(text, open_idx, n)
                    if close_idx < 0:
                        break
                    arg = text[open_idx + 1:close_idx].strip()
                    if m == "rounded_full" and arg == "":
                        out.append(".rounded(crate::theme::radius_full())")
                        i = close_idx + 1
                        hits += 1
                        break
                    if arg.startswith(ALREADY):
                        out.append(text[i:close_idx + 1])
                        i = close_idx + 1
                        break
                    tail = arg.split("::")[-1] if re.fullmatch(r"[A-Za-z0-9_:]+", arg) else ""
                    if tail == "RADIUS":
                        new = ".%s(crate::theme::radius())" % m
                    elif tail == "RADIUS_SM":
                        new = ".%s(crate::theme::radius_sm())" % m
                    else:
                        new = ".%s(crate::theme::corner(%s))" % (m, arg)
                    out.append(new)
                    i = close_idx + 1
                    hits += 1
                    break
            else:
                out.append(text[i])
                i += 1
            continue
        out.append(text[i])
        i += 1
    result = "".join(out)
    before = result
    result = re.sub(r"(?<!crate::)\btheme::RADIUS_SM\b", "crate::theme::radius_sm()", result)
    result = re.sub(r"(?<!crate::)\btheme::RADIUS\b(?!_)", "crate::theme::radius()", result)
    if result != before:
        hits += result.count("crate::theme::radius")
    return result, hits


def inject_locales(root):
    added = []
    for rel, entries in LOCALES.items():
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        if "4440417b" in raw:
            continue
        end = raw.rstrip()
        close = end.rfind("}")
        if close < 0:
            continue
        body = end[:close].rstrip()
        if not body.endswith("{"):
            body += ","
        new = body + "\n " + ",\n ".join(entries) + "\n}\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        added.append(rel)

    src = os.path.join(root, "crates/rf-app/locales/_source.json")
    if os.path.exists(src):
        with open(src, encoding="utf-8") as f:
            raw = f.read()
        if "4440417b" not in raw:
            entries = [
                ("4440417b", "Köşeler dik (kare)", "Köşeler dik (kare)", "Square corners"),
                ("ab5e2dab",
                 "Arayüzün bütün köşeleri düz olur: kartlar, düğmeler, menüler, kutular ve pencere çerçeveleri. Kapalıyken köşeler özgün hâlinde, yuvarlak kalır.",
                 "Arayüzün bütün köşeleri düz olur: kartlar, düğmeler, menüler, kutular ve pencere çerçeveleri. Kapalıyken köşeler özgün hâlinde, yuvarlak kalır.",
                 "Every corner of the interface is square: cards, buttons, menus, boxes and the window frames. Off, the corners stay as they always were, round."),
            ]
            block = ",\n".join(
                " {\n  \"id\": \"%s\",\n  \"key\": %s,\n  \"tr\": %s,\n  \"en\": %s\n }"
                % (i, json.dumps(k, ensure_ascii=False), json.dumps(t, ensure_ascii=False), json.dumps(e, ensure_ascii=False))
                for i, k, t, e in entries
            )
            end = raw.rstrip()
            close = end.rfind("]")
            body = end[:close].rstrip()
            if not body.endswith("["):
                body += ","
            new = body + "\n" + block + "\n]\n"
            with open(src, "w", encoding="utf-8") as f:
                f.write(new)
            added.append("crates/rf-app/locales/_source.json")
    return added


def main():
    args = [a for a in sys.argv[1:]]
    check = "--check" in args
    args = [a for a in args if not a.startswith("--")]
    root = args[0] if args else "."
    total_files = 0
    total_hits = 0
    leftovers = []
    for sub in ROOTS:
        for dirpath, _dirs, files in os.walk(os.path.join(root, sub)):
            for name in files:
                if not name.endswith(".rs"):
                    continue
                path = os.path.join(dirpath, name)
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                new, hits = rewrite(text)
                if hits:
                    total_files += 1
                    total_hits += hits
                    leftovers.append((os.path.relpath(path, root), hits))
                    if not check:
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(new)
    added = [] if check else inject_locales(root)

    print(("仍需改写：%d 处圆角，分布在 %d 个文件" if check else "已改写：%d 处圆角，分布在 %d 个文件")
          % (total_hits, total_files))
    for rel, hits in sorted(leftovers, key=lambda x: -x[1])[:10]:
        print("  %5d  %s" % (hits, rel))
    if added:
        print("已补翻译：" + "、".join(added))
    return 1 if (check and total_hits) else 0


if __name__ == "__main__":
    sys.exit(main())

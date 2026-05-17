"""Fix encoding corruption and deprecated color name in main.py."""
path = r"d:\coding\plantID\src\main.py"
text = open(path, encoding="utf-8").read()

fixes = {
    # Deprecated color
    "ft.Colors.WHITE70": "ft.Colors.WHITE_70",
    # Corrupted bullet character (UTF-8 mojibake of •)
    "\u00e2\u20ac\u00a2": "\u2022",
    # Corrupted Chinese fallback strings
    "\u00ef\u00bc\u0088\u00e6\u009c\u00aa\u00e8\u00bf\u0094\u00e5\u009b\u009e\u00e4\u00b8\u00ad\u00e6\u2013\u20ac\u00e7\u00ae\u20ac\u00e4\u00bb\u008b\u00ef\u00bc\u0089": "\uff08\u672a\u8fd4\u56de\u4e2d\u6587\u7b80\u4ecb\uff09",
    "\u00e6\u009c\u00aa\u00e8\u00bf\u0094\u00e5\u009b\u009e\u00e6\u008a\u00a4\u00e7\u0086\u0086\u00e5\u00bb\u00ba\u00e8\u00ae\u00ae\u00e3\u0080\u0082": "\u672a\u8fd4\u56de\u62a4\u7406\u5efa\u8bae\u3002",
}

for old, new in fixes.items():
    if old in text:
        text = text.replace(old, new)
        print(f"Fixed: {repr(old[:20])} -> {repr(new)}")
    else:
        print(f"NOT FOUND: {repr(old[:20])}")

import ast
ast.parse(text)
open(path, "w", encoding="utf-8").write(text)
print("Done. Syntax OK.")

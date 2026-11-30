import os
import sys
import server

print("Generating offline standalone HTML bundles...")
html_str = server.generate_standalone_html_string()
sz = len(html_str)
print(f"HTML generated: {sz:,} bytes ({sz / 1024 / 1024:.2f} MB)")

targets = ["index.html", "UniMaster_Chay_Moi_Noi_Khong_Can_PC.html"]
for target in targets:
    with open(target, "w", encoding="utf-8") as f:
        f.write(html_str)
    print(f"Written {target}: {os.path.getsize(target):,} bytes")

print("All bundles successfully generated.")

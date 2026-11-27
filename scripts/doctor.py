#!/usr/bin/env python3
"""Read-only checks for the isolated video runtime. Run with python3. Optional deps are reported as warnings."""
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys


OPTIONAL = {"gradio-client", "uv", "codex"}  # 只有图生视频 / uv 临时依赖 / 生图才需要


def main():
    result = {"python": platform.python_version(), "architecture": platform.machine(),
              "packages": {}, "tools": {}, "errors": [], "warnings": []}
    for distribution, module in [("numpy", "numpy"), ("pillow", "PIL"),
                                 ("scipy", "scipy"), ("edge-tts", "edge_tts"),
                                 ("gradio-client", "gradio_client")]:
        try:
            importlib.import_module(module)
            result["packages"][distribution] = importlib.metadata.version(distribution)
        except Exception as error:
            (result["warnings"] if distribution in OPTIONAL else result["errors"]).append(f"{distribution}: {error}")
    for command in ["ffmpeg", "ffprobe", "node", "uv", "codex"]:
        path = shutil.which(command)
        if not path:
            (result["warnings"] if command in OPTIONAL else result["errors"]).append(f"Missing command: {command}")
            continue
        flag = "-version" if command in ["ffmpeg", "ffprobe"] else "--version"
        try:
            version = subprocess.check_output([path, flag], text=True, stderr=subprocess.STDOUT, timeout=15)
            result["tools"][command] = {"path": path, "version": version.splitlines()[0]}
        except Exception as error:
            result["errors"].append(f"{command}: {error}")
    try:
        helper = Path(__file__).with_name("sheet.mjs").as_uri()
        js = (f'import {{loadPlaywright}} from {json.dumps(helper)};'
              'import fs from "node:fs"; const {chromium}=loadPlaywright();'
              'const path=chromium.executablePath();'
              'console.log(JSON.stringify({path,installed:fs.existsSync(path)}));')
        result["chromium"] = json.loads(subprocess.check_output(
            ["node", "--input-type=module", "-e", js], text=True, timeout=15))
        if not result["chromium"]["installed"]:
            result["errors"].append("Playwright Chromium executable is missing")
    except Exception as error:
        result["errors"].append(f"Playwright: {error}")
    result["ok"] = not result["errors"]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

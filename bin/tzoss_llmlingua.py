#!/usr/bin/env python3
"""TZ adapter for microsoft/LLMLingua (MIT). OFF by default: it changes model-visible text (lossy).
  compress FILE [--rate 0.5]   prompt-compress FILE with LLMLingua-2 on this machine, print result
  check                        import check only (no model download)
First 'compress' downloads model weights from HuggingFace (free, large). HF telemetry is disabled here.
Lossy: never use on code, commands, paths or numbers (fail open; see tz-tool-eval rule 9).
Install (user-level): uv venv ~/.tz/oss/ll-venv && uv pip install --python ~/.tz/oss/ll-venv/bin/python llmlingua"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, pathlib, subprocess, sys

PY = pathlib.Path(os.environ.get("TZ_OSS_HOME", pathlib.Path.home() / ".tz" / "oss")) / "ll-venv" / "bin" / "python"
RUN = ("import sys;from llmlingua import PromptCompressor;"
       "c=PromptCompressor(model_name='microsoft/llmlingua-2-xlm-roberta-large-meta-llama-3-8b-instruct-compressed',use_llmlingua2=True);"
       "print(c.compress_prompt(open(sys.argv[1]).read(),rate=float(sys.argv[2]))['compressed_prompt'])")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not PY.exists():
        sys.exit("tzoss_llmlingua: not installed; see --help")
    env = dict(os.environ, HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1")
    if a[0] == "check":
        r = subprocess.run([str(PY), "-I", "-c", "import llmlingua;print('llmlingua import ok')"], env=env)
        return r.returncode
    if a[0] == "compress" and len(a) >= 2 and os.path.isfile(a[1]):
        rate = a[a.index("--rate") + 1] if "--rate" in a else "0.5"
        return subprocess.run([str(PY), "-I", "-c", RUN, os.path.abspath(a[1]), rate], env=env).returncode
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

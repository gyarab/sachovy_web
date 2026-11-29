#!/usr/bin/env python
from sys import argv, stderr
from yaml import load

replacement_dict_file="frontend_urls.yaml"
replacement_dict = None

def main():
    if len(argv) <= 2:          # argv[0] je řetězec, kterým byl program spuštěn. (Např.: "./generate.py")
        print("Příliš málo argumentů.", file=stderr)
        exit(1)

    load_replacement_dict()
    
    dst = argv[-1]
    for src in argv[1:-1]:
        rekuze(src, dst)

def load_replacement_dict():
    global replacement_dict
    with open(replacement_dict_file, mode="r", encoding="utf-8") as f:
        replacement_dict = {f"<???{key}???>": value for key, value in load(f).items()}

def generate(src, dst):
    with open(src, mode="r", encoding="utf-8") as srcf:
        txt = srcf.read()

    for key, value in replacement_dict.items():
        txt = txt.replace(key, value)

    with open(dst, mode="w", encoding="utf-8") as dstf:
        dstf.write(txt)

def rekurze(src, dst, )
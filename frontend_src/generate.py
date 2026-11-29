#!/usr/bin/env python
from sys import argv
from subprocess import run
from pathlib import Path
import os

from yaml import load
try:
    from yaml import CLoader as Loader
except ImportError:
    from yaml import Loader


command_prefix = ["npx", "@tailwindcss/cli"]
replacement_dict_file="frontend_urls.yaml"
replacement_dict = None

root_path = Path(argv[1])
def wholepath(path):
    return (root_path/path).absolute()

source_directory = wholepath("frontend_src")
dest_directory = wholepath("frontend_dst")
temp_directory = wholepath(".frontend_tmp")

npm_directory = source_directory/"npm"
os.chdir(str(npm_directory))

ignore_items = [str(source_directory/item) for item in ("generate.py", "npm", replacement_dict_file)]


class Match:
    def __init__(self, *ends):
        self.ends = ends
    def __contains__(self, item):
        for end in self.ends:
            print(item[:-len(end)])
            if item[-len(end):] == end:
                print("#")
                return True
        return False

replace_in_files = Match(".html", ".css", ".js", ".c")
twcss_files = Match(".css")


replacement_dict_file = str(source_directory/replacement_dict_file)


for directory in dest_directory, temp_directory:
    if not directory.is_dir():
        os.mkdir(str(directory))

def load_replacement_dict():
    global replacement_dict
    with open(replacement_dict_file, mode="r", encoding="utf-8") as f:
        replacement_dict = load(f, Loader=Loader)
        prefix = replacement_dict["prefix"]
        replacement_dict = {f"<???{key}???>": prefix + value for key, value in replacement_dict.items()}

def generate(src, dst, tmp, replace, twcss):
    with open(src, mode="r", encoding="utf-8") as srcf:
        txt = srcf.read()

    if replace:
        for key, value in replacement_dict.items():
            txt = txt.replace(key, value)

    if not twcss: tmp = dst
    with open(tmp, mode="w", encoding="utf-8") as tmpf:
        tmpf.write(txt)

    if twcss:
        run(command_prefix+["-i", tmp, "-o", dst])
        os.remove(tmp)

def rekurze(src, dst, tmp):
    dests = (dst, tmp)

    for item_rel in os.listdir(str(src)):
        src_item = src/item_rel
        src_item_str = str(src_item)

        if src_item_str in ignore_items:
            continue
        
        dest_items = [None] * len(dests)
        dest_items_str = dest_items.copy()
        for i, d in enumerate(dests):
            item = d/item_rel
            item_str = str(item)
            dest_items[i] = item
            dest_items_str[i] = item_str
            if src_item.is_dir() and not item.is_dir():
                os.mkdir(item_str)

             
        if src_item.is_file():
            replace, twcss = src_item_str in replace_in_files, src_item_str in twcss_files
            generate(src_item_str, *dest_items_str, replace, twcss)
        elif src_item.is_dir():
            rekurze(src_item, *dest_items)

    os.rmdir(tmp)

load_replacement_dict()
rekurze(source_directory, dest_directory, temp_directory)
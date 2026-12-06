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

npm_items_str = ["node_modules", "packeae-lock.json", "package.json"]
ignore_items_str = ["generate.py", replacement_dict_file]

npm_items_src, npm_items_tmp = [[str(directory/item) for item in npm_items_str] for directory in (source_directory, temp_directory)]
ignore_items_str = [str(source_directory/item) for item in ignore_items_str+npm_items_str]

class Match:
    def __init__(self, *types):
        self.types = types
    def __contains__(self, item):
        for end in self.types:
            if item[-len(end):] == end:
                return True
        return False

replace_in_files = Match(".html", ".css", ".js", ".c")
twcss_files = Match(".css")

class MatchWith:
    def __init__(self, types):
        self.types = types.items()
    def __getitem__(self, item):
        for end, typestr in self.types:
            if item[-len(end):] == end:
                return typestr
        return ""

file_types = ["html", "css", "js", "json"]
prefix_keys = {f".{t}": f"{t}_prefix" for t in file_types}


replacement_dict_file = str(source_directory/replacement_dict_file)


for directory in dest_directory, temp_directory:
    if not directory.is_dir():
        os.mkdir(str(directory))

def load_replacement_dict():
    global replacement_dict
    with open(replacement_dict_file, mode="r", encoding="utf-8") as f:
        replacement_dict = load(f, Loader=Loader)

        try:
            prefix = replacement_dict["prefix"]
        except KeyError:
            prefix = ""

        prefixes = {}
        for key, value in prefix_keys.items():
            try:
                prefixes[key] = replacement_dict[value]
            except KeyError:
                pass

        prefixes = MatchWith(prefixes)

        replacement_dict = {f"<???{key}???>": prefix + prefixes[value] + value for key, value in replacement_dict.items()}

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

        if src_item_str in ignore_items_str:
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


    if str(tmp) != str(temp_directory):
        os.rmdir(tmp)

for link_src, link_dst in zip(npm_items_src, npm_items_tmp):
    os.symlink(link_src, link_dst)

load_replacement_dict()
rekurze(source_directory, dest_directory, temp_directory)

for link in os.listdir(str(temp_directory)):
    os.remove(str(temp_directory/link))

os.rmdir(str(temp_directory))

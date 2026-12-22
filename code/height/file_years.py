"""Add the year each lidar sheet file was last written, so plots whose listed acquisition is later than the file can be dropped.

Usage: python file_years.py <plots_or_sampled.csv>   (adds the column file_year in place; -1 = unknown)
"""
from __future__ import annotations

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd


def year(url):
    o = subprocess.run(['curl', '-sI', '-m', '40', url], capture_output=True, text=True).stdout
    m = re.search(r'Last-Modified: \w+, \d+ \w+ (\d{4})', o)
    return int(m.group(1)) if m else -1


def main(path):
    d = pd.read_csv(path)
    urls = sorted(d.url.unique())
    with ThreadPoolExecutor(8) as ex:
        table = dict(zip(urls, ex.map(year, urls)))
    d['file_year'] = d.url.map(table)
    d.to_csv(path, index=False)
    print('sheets', len(urls), 'unknown', sum(v < 0 for v in table.values()), 'plots listed later than file', int((d.lidar_year > d.file_year).sum()))


if __name__ == '__main__':
    main(sys.argv[1])

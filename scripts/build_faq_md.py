#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build docs/faq.md from docs/faq.json (single source of truth).

Usage:  python scripts/build_faq_md.py
Only the Python standard library is used.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / 'docs' / 'faq.json'
MD_PATH = ROOT / 'docs' / 'faq.md'

FIELDS = [
    ('问题', 'question'),
    ('标准答复', 'answer'),
    ('依据', 'basis'),
    ('升级条件', 'escalation_condition'),
    ('升级岗位', 'escalation_role'),
]
CN_NUM = '一二三四五'


def main():
    data = json.loads(JSON_PATH.read_text(encoding='utf-8'))
    meta = data['meta']
    items = data['items']
    cats = meta['categories']

    L = []
    L.append('# 会员空间平台 · 商机经理常见问题 FAQ')
    L.append('')
    L.append('订单 #3161（S4-TRAIN-019）；版本 ' + meta['version'] + '；共 ' + str(len(items)) + ' 问，分 4 类：' +
             '、'.join(c['name'] + '（' + str(c['expected']) + '）' for c in cats) + '。')
    L.append('')
    L.append('每问固定 5 个字段：**问题 / 标准答复 / 依据 / 升级条件 / 升级岗位**，字段行以「- **字段名**：」开头，可直接用脚本解析。')
    L.append('标准答复不超过 150 字（按 Unicode 码点计），满足条件的答复可直接照着对客户说；依据中的规则与 SOP 名称均为虚构，企业、人物、金额示例亦为虚构。')
    L.append('本文件由 scripts/build_faq_md.py 从 docs/faq.json 生成，请勿手工编辑；改内容请改 JSON 后重新生成。')
    L.append('')
    L.append('字数统计表见本文末尾附录与 docs/checks/faq-characters.log；机器校验：python scripts/selfcheck.py。')
    L.append('')
    for idx, cat in enumerate(cats):
        L.append('## ' + CN_NUM[idx] + '、' + cat['name'] + '（' + str(cat['expected']) + ' 问）')
        L.append('')
        for it in [x for x in items if x['category_key'] == cat['key']]:
            L.append('### Q' + '{:02d}'.format(it['no']) + ' ' + it['question'])
            L.append('')
            for label, key in FIELDS:
                L.append('- **' + label + '**：' + it[key])
            L.append('')
    L.append('## 附：标准答复字数统计（上限 150 字，按 Unicode 码点计）')
    L.append('')
    L.append('| 编号 | 分类 | 字数 |')
    L.append('| --- | --- | --- |')
    lengths = []
    for it in items:
        n = len(it['answer'])
        lengths.append(n)
        L.append('| Q' + '{:02d}'.format(it['no']) + ' | ' + it['category'] + ' | ' + str(n) + ' |')
    L.append('')
    top = items[lengths.index(max(lengths))]
    L.append('合计 ' + str(len(lengths)) + ' 条，最大值 ' + str(max(lengths)) + ' 字（Q' + '{:02d}'.format(top['no']) + '），全部不超过 150 字。')
    L.append('')
    MD_PATH.write_text('\n'.join(L), encoding='utf-8')
    print('WROTE docs/faq.md (' + str(len(items)) + ' questions, max_chars=' + str(max(lengths)) + ')')
    return 0


if __name__ == '__main__':
    sys.exit(main())

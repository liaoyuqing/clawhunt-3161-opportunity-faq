#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-check for order #3161 (S4-TRAIN-019) FAQ delivery.

Verifies: 32 questions; category split 8/10/6/8; 5 non-empty fields per item;
the 5 mandatory questions are covered (keyword hits); every answer is <= 150
Unicode code points; docs/faq.md stays in sync with docs/faq.json; no secrets.

Usage:  python scripts/selfcheck.py
Writes: docs/checks/faq-characters.log, docs/checks/selfcheck.log
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / 'docs' / 'faq.json'
MD_PATH = ROOT / 'docs' / 'faq.md'
CHAR_LOG = ROOT / 'docs' / 'checks' / 'faq-characters.log'
SELF_LOG = ROOT / 'docs' / 'checks' / 'selfcheck.log'

FIELDS = [
    ('问题', 'question'),
    ('标准答复', 'answer'),
    ('依据', 'basis'),
    ('升级条件', 'escalation_condition'),
    ('升级岗位', 'escalation_role'),
]
FORBIDDEN = ['cph_', 'ghp_', 'Authorization: Bearer', 'Bearer ey']
PLACEHOLDERS = ['TBD', 'TODO', 'xxx', 'XXX']
EMPTY_MARKERS = ['待定', '不详']

results = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    return bool(ok)


def parse_md(text):
    entries = []
    cur = None
    for line in text.splitlines():
        m = re.match(r'^### Q(\d{2}) (.+)$', line)
        if m:
            cur = {'no': int(m.group(1)), 'question': m.group(2).strip(), 'fields': {}}
            entries.append(cur)
            continue
        if cur is None:
            continue
        for label, _key in FIELDS:
            prefix = '- **' + label + '**：'
            if line.startswith(prefix):
                cur['fields'][label] = line[len(prefix):].strip()
    return entries


def main():
    out = []
    def emit(s=''):
        out.append(s)
        print(s)

    data = json.loads(JSON_PATH.read_text(encoding='utf-8'))
    items = data['items']
    meta = data['meta']
    total = len(items)
    counts = {}
    for it in items:
        counts[it['category_key']] = counts.get(it['category_key'], 0) + 1
    cat_str = '/'.join(str(counts.get(c['key'], 0)) for c in meta['categories'])

    emit('== order #3161 S4-TRAIN-019 FAQ self-check ==')
    emit('run_at=' + datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    emit('json=' + str(JSON_PATH.relative_to(ROOT)) + ' md=' + str(MD_PATH.relative_to(ROOT)))
    emit('')

    ok = check('AC1 total=32', total == 32, 'total=' + str(total))
    emit('[1/8] AC1 total questions == 32: ' + ('PASS' if ok else 'FAIL') + ' (total=' + str(total) + ')')

    expected = {c['key']: c['expected'] for c in meta['categories']}
    ok = check('AC1 category split 8/10/6/8', counts == expected, str(counts))
    emit('[2/8] AC1 category split == ' + cat_str + ': ' + ('PASS' if ok else 'FAIL') + ' ' + str(sorted(counts.items())))

    bad_fields = []
    for it in items:
        for label, key in FIELDS:
            if not str(it.get(key, '')).strip():
                bad_fields.append(it['id'] + '.' + label)
    ok = check('AC2 five fields non-empty', not bad_fields, ','.join(bad_fields))
    emit('[3/8] AC2 5 fields non-empty (x' + str(total) + '): ' + ('PASS' if ok else 'FAIL') + (' bad=' + ','.join(bad_fields) if bad_fields else ''))

    hits = []
    miss = []
    by_id = {it['id']: it for it in items}
    for cov in data['coverage']:
        it = by_id.get(cov['item'])
        if it is None:
            miss.append(cov['id'] + ':missing-item')
            hits.append(False)
            continue
        text = it['question'] + '\n' + it['answer'] + '\n' + it['basis']
        lacking = [k for k in cov['keywords'] if k not in text]
        hits.append(not lacking)
        if lacking:
            miss.append(cov['id'] + ':' + ','.join(lacking))
    ok = check('AC3 coverage 5/5', all(hits), ';'.join(miss))
    emit('[4/8] AC3 mandatory coverage == 5/5: ' + ('PASS' if ok else 'FAIL') + (' ' + ';'.join(miss) if miss else ''))

    lengths = [len(it['answer']) for it in items]
    max_len = max(lengths)
    over = [it['id'] for it in items if len(it['answer']) > meta['max_answer_chars']]
    ok = check('AC4 every answer <= 150', not over, 'max=' + str(max_len))
    emit('[5/8] AC4 every answer <= 150 chars: ' + ('PASS' if ok else 'FAIL') + ' (max_chars=' + str(max_len) + ')' + (' over=' + ','.join(over) if over else ''))

    ids = [it['id'] for it in items]
    nos = [it['no'] for it in items]
    ok = check('ids unique and numbered 1..32', len(set(ids)) == total and sorted(nos) == list(range(1, total + 1)), '')
    emit('[6/8] ids unique, numbers 1..' + str(total) + ': ' + ('PASS' if ok else 'FAIL'))

    md_entries = parse_md(MD_PATH.read_text(encoding='utf-8')) if MD_PATH.exists() else []
    sync_bad = []
    if len(md_entries) != total:
        sync_bad.append('entry_count=' + str(len(md_entries)))
    md_by_no = {e['no']: e for e in md_entries}
    for it in items:
        e = md_by_no.get(it['no'])
        if e is None:
            sync_bad.append('Q' + '{:02d}'.format(it['no']) + ':missing')
            continue
        if e['question'] != it['question']:
            sync_bad.append('Q' + '{:02d}'.format(it['no']) + ':question')
        for label, key in FIELDS:
            if e['fields'].get(label, '') != it[key]:
                sync_bad.append('Q' + '{:02d}'.format(it['no']) + ':' + label)
    ok = check('docs/faq.md in sync with docs/faq.json', not sync_bad, ','.join(sync_bad[:6]))
    emit('[7/8] docs/faq.md sync (' + str(total) + ' entries, 5 fields each): ' + ('PASS' if ok else 'FAIL') + (' ' + ','.join(sync_bad[:6]) if sync_bad else ''))

    blob = JSON_PATH.read_text(encoding='utf-8') + '\n' + MD_PATH.read_text(encoding='utf-8')
    secret_hits = [t for t in FORBIDDEN if t in blob]
    ph_hits = []
    for it in items:
        body = it['question'] + it['answer'] + it['basis']
        if any(p in body for p in PLACEHOLDERS) or it['answer'].strip().strip('。') in EMPTY_MARKERS:
            ph_hits.append(it['id'])
    ok = check('no secrets / placeholders', not secret_hits and not ph_hits, ','.join(secret_hits + ph_hits))
    emit('[8/8] no secrets / placeholder text: ' + ('PASS' if ok else 'FAIL') + (' ' + ','.join(secret_hits + ph_hits) if (secret_hits or ph_hits) else ''))

    CHAR_LOG.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    lines.append('# 标准答复字数统计（按 Unicode 码点计，上限 150）')
    lines.append('# order #3161 S4-TRAIN-019 / version ' + meta['version'])
    lines.append('# generated ' + datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    lines.append('')
    lines.append('| # | 编号 | 分类 | 字数 |')
    lines.append('| --- | --- | --- | --- |')
    for it in items:
        lines.append('| ' + str(it['no']) + ' | ' + it['id'] + ' | ' + it['category'] + ' | ' + str(len(it['answer'])) + ' |')
    lines.append('')
    lines.append('items=' + str(total) + ' max_chars=' + str(max_len) + ' limit=150')
    lines.append('over_limit=' + (','.join(over) if over else 'none'))
    lines.append('ASSERT every answer <= 150: ' + ('PASS' if not over else 'FAIL'))
    CHAR_LOG.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    emit('')
    passed = all(r[1] for r in results)
    summary = 'checks=' + str(sum(1 for r in results if r[1])) + '/' + str(len(results))
    emit('SUMMARY ' + summary + ' char_log=' + str(CHAR_LOG.relative_to(ROOT)))
    tail = 'FAQ OK (total=' + str(total) + ' categories=' + cat_str + ' fields=5 max_chars=' + str(max_len) + ' coverage=' + str(sum(hits)) + '/5)'
    if passed:
        emit(tail)
    else:
        emit('FAQ FAIL (' + ','.join(r[0] for r in results if not r[1]) + ')')
    SELF_LOG.write_text('\n'.join(out) + '\n', encoding='utf-8')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())

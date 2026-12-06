# -*- coding: utf-8 -*-
"""刷新交接说明的自动区，并校验文档是否与代码/仓库一致。

位置约定：<项目根>/<docs_dir>/工具/刷新文档.py
配置：<项目根>/docs.config.json

用法：python <docs_dir>/工具/刷新文档.py
退出码 0 = 全部通过；1 = 有错误需要处理。
"""
import json, os, re, subprocess, sys, datetime

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.dirname(SCRIPTS_DIR)
ROOT = os.path.dirname(DOC)
CFG = json.load(open(os.path.join(ROOT, 'docs.config.json'), encoding='utf-8'))

MAIN = os.path.join(DOC, CFG['entry'])
PROG = os.path.join(DOC, CFG['progress'])
RES = os.path.join(DOC, CFG['results'])

errors, warns = [], []


def git(*args):
    r = subprocess.run(('git',) + args, cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.stdout.strip()


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def block(name, body):
    return '<!-- AUTO:BEGIN %s -->\n%s\n<!-- AUTO:END %s -->' % (name, body, name)


def render_progress(d):
    cols = CFG['progress_columns']
    rows = ['| ' + ' | '.join(c['title'] for c in cols) + ' |',
            '|' + '---|' * len(cols)]
    for t in d['任务']:
        cells = []
        for c in cols:
            v = t.get(c['key'], '')
            v = c.get('map', {}).get(v, v)
            if c.get('code') and v:
                v = '`%s`' % v
            cells.append(str(v) if str(v).strip() else '—')
        rows.append('| ' + ' | '.join(cells) + ' |')

    s = CFG['progress_summary']
    done = sum(1 for t in d['任务'] if t.get(s['status_key']) == s['done_value'])
    rows.append('')
    rows.append('**进度：%d / %d 完成。** 最后更新：%s'
                % (done, len(d['任务']), d.get(s['date_key'], '')))
    return '\n'.join(rows)


def render_results(d):
    out = ['最后更新：%s' % d.get('最后更新', '')]
    for r in d['结果']:
        out += ['', '### %s' % r['标题'], '']
        if '表' in r:
            t = r['表']
            out.append('| ' + ' | '.join(t['列']) + ' |')
            out.append('|' + '---|' * len(t['列']))
            for row in t['行']:
                out.append('| ' + ' | '.join(str(c) for c in row) + ' |')
        else:
            out.append('| 指标 | 值 |')
            out.append('|---|---|')
            for k, v in r.get('数值', {}).items():
                out.append('| %s | %s |' % (k, v))
        meta = []
        for m in CFG['result_meta']:
            v = r.get(m['key'])
            if not v:
                continue
            v = '`%s`' % v if m.get('code') else v
            meta.append('- **%s**：%s' % (m['label'], v))
        if meta:
            out += [''] + meta
    return '\n'.join(out)


def render_commits(n=10):
    return '```\n%s\n```' % git('log', '--oneline', '-%d' % n)


def main():
    text = open(MAIN, encoding='utf-8').read()

    m = re.search(r'<!-- AUTO:BEGIN HEAD -->(.*?)<!-- AUTO:END HEAD -->', text, re.S)
    old_head = None
    if m:
        mm = re.search(r'`([0-9a-f]{7,40})`', m.group(1))
        if mm:
            old_head = mm.group(1)

    head = git('rev-parse', '--short', 'HEAD')
    dirty = git('status', '--porcelain')
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if old_head and head and old_head != head:
        # 只有"代码"变了才提醒；文档自身的提交不算，否则每次提交都会误报
        changed = git('diff', '--name-only', old_head, head).splitlines()
        code = [f for f in changed
                if f.endswith(tuple(CFG['code_exts']))
                and not any(f.startswith(p) for p in CFG['skip_prefixes'])]
        if code:
            warns.append('文档上次刷新（%s）之后，这些代码有改动：%s。请确认本文结论是否仍然成立。'
                         % (old_head, '、'.join(code[:6]) + (' 等' if len(code) > 6 else '')))

    head_body = '\n'.join([
        '最后刷新：%s ｜ 文档对应的提交：`%s`' % (now, head),
        '',
        '工作区：%s' % ('干净' if not dirty else '**有未提交改动**（%d 个文件）' % len(dirty.splitlines())),
    ])

    for name, body in (('HEAD', head_body),
                       ('PROGRESS', render_progress(load(PROG))),
                       ('RESULTS', render_results(load(RES))),
                       ('COMMITS', render_commits())):
        text = re.sub(r'<!-- AUTO:BEGIN %s -->.*?<!-- AUTO:END %s -->' % (name, name),
                      lambda _, b=body, n=name: block(n, b), text, flags=re.S)

    open(MAIN, 'w', encoding='utf-8', newline='\n').write(text)

    # ---- 校验 ----
    exts = '|'.join(e.lstrip('.') for e in CFG['check_exts'])
    pat = re.compile(r'`([^`\n]+?\.(?:%s))`' % exts)
    for fn in [f for f in os.listdir(DOC) if f.endswith('.md')]:
        s = open(os.path.join(DOC, fn), encoding='utf-8').read()
        for ref in set(pat.findall(s)):
            if any(c in ref for c in '*<>') or ':' in ref:
                continue
            if '\\' not in ref and '/' not in ref:
                if os.path.exists(os.path.join(ROOT, ref)) or \
                   any(ref in fs for _, _, fs in os.walk(DOC)):
                    continue
                errors.append('%s 引用了不存在的文件：%s' % (fn, ref))
                continue
            if not os.path.exists(os.path.join(ROOT, ref.replace('/', '\\'))) and \
               not os.path.exists(os.path.join(DOC, ref.replace('/', '\\'))):
                errors.append('%s 引用了不存在的文件：%s' % (fn, ref))

    for r in load(RES)['结果']:
        p = r.get('脚本')
        if p and not os.path.exists(os.path.join(ROOT, p.replace('/', '\\'))):
            errors.append('结果.json 中「%s」引用的脚本不存在：%s' % (r['标题'], p))

    print('=' * 60)
    print('文档已刷新：', MAIN)
    print('当前 HEAD：', head)
    if warns:
        print('\n[提醒]')
        for w in warns:
            print(' -', w)
    if errors:
        print('\n[错误]')
        for e in errors:
            print(' -', e)
        print('\n共 %d 处错误，必须修完才算完成。' % len(errors))
        return 1
    print('\n校验通过：文件引用有效，脚本存在。')
    return 0


if __name__ == '__main__':
    sys.exit(main())

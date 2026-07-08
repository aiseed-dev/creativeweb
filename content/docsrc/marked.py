import sys
import os
import markdown
import json
from pathlib import Path
from pprint import pprint

PATH0 = '/Users/niji/opt/projects/CreativeWeb/CreativeWeb'

def read_markdown(path):
    with open(path, 'r') as f_in:
        text = f_in.read()
    md = markdown.Markdown(extensions = ['meta', 'tables', 'fenced_code', 'codehilite'])
    html = md.convert(text)
    return md.Meta, html

def read_page_json():
    with open(PATH0 + '/App_Data/config/textpage.json', 'r') as f:
        return json.load(f)


def save_page_json(jd):
    with open(PATH0 + '/App_Data/config/textpage.json', 'w') as f:
        f.write(json.dumps(jd,indent=2, ensure_ascii=False))

def read_blog_json():
    with open(PATH0 + '/App_Data/config/blogindex.json', 'r') as f:
        return json.load(f)


def save_blog_json(jd):
    with open(PATH0 + '/App_Data/config/blogindex.json', 'w') as f:
        f.write(json.dumps(jd,indent=2, ensure_ascii=False))


def save_html(path, html):
    with open(path, 'w') as f:
        f.write(html)


def set_dic(path):
    dic = {}
    p = Path(path)
    fname = p.stem
    part = p.parent.name
    meta, html = read_markdown(path)
    if meta['publishdate'][0] == 'null':
        return part, dic, -1, html
    dic['Name'] = fname
    dic['NaviHide'] = int(meta['navihide'][0])
    dic['Menu'] = meta['menu'][0] if meta['menu'] != 'null' else None
    dic['Title'] = meta['title'][0]
    dic['RedirectUrl'] = meta['redirecturl'][0] if meta['redirecturl'][0] != 'null' else None
    dic['PublishDate'] = meta['publishdate'][0]
    dic['UpdateDate'] = meta['updatedate'][0] if meta['updatedate'][0] != 'null' else None
    dic['WriterID'] = int(meta['writerid'][0])
    position = int(meta['position'][0]) if meta['position'][0] != 'null' else None 
    return part, dic, position, html

def set_blog_dic(path):
    dic = {}
    p = Path(path)
    fname = p.stem
    meta, html = read_markdown(path)
    if meta['publishdate'][0] == 'null':
        return dic, html
    dic['Name'] = int(fname)
    dic['Title'] = meta['title'][0]
    dic['Categories'] = meta['categories']
    dic['RedirectUrl'] = meta['redirecturl'][0] if meta['redirecturl'][0] != 'null' else None
    dic['PublishDate'] = meta['publishdate'][0]
    dic['UpdateDate'] = meta['updatedate'][0] if meta['updatedate'][0] != 'null' else None
    dic['WriterID'] = int(meta['writerid'][0]) 
    return dic, html

def convert_blog():
    jd = read_blog_json()
    p = Path(PATH0 + '/docsrc/blog')
    for f in p.glob('*.md'): 
        dic, html_ = set_blog_dic(f)
        if len(dic) == 0:
            continue
        
        pos = -1
        for i in range(len(jd)):
            if jd[i]['Name'] == dic['Name']:
                pos = i
                break
        if pos > 0:
            jd[i] = dic
        else:
            jd.append(dic)
        save_html(f'{PATH0}/App_Data/html/blog/' + str(dic['Name']) + '.html', html_)
    save_blog_json(jd)

def convert_page():
    jd = read_page_json()
    p = Path(PATH0 + '/docsrc')
    for x in p.iterdir(): 
        if x.is_dir() and (x.name not in ('blog', 'img', 'images')):
            for f in x.glob('*.md'):
                part, dic, position, html_ = set_dic(f)
                if position == -1:
                    continue
                p = [dl for dl in jd if dl['Part'] == part ]
                if(len(p) == 0):
                    print(f'区分: {part} は、データにありません')
                    return
                pos = -1
                d = p[0]['TextPages']
                for i in range(len(d)):
                    if d[i]['Name'] == dic['Name']:
                        pos = i
                if position is None:
                    if(pos == -1):
                        d.append(dic)
                    else:
                        d[pos] = dic
                else:
                    if(pos == position):
                        d[pos] = dic
                    else:
                        if(pos > -1 ):
                            d.pop(pos)
                        d.insert(position, dic)
                save_html(os.path.join(PATH0, 'App_Data', 'html', part, dic['Name'] + '.html'), html_)
    save_page_json(jd)
    
def main():
    convert_page()
    convert_blog()

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""发布《拳法里的太极——从天文图谱到双手虚实》到飞天意面公众号"""
import sys, json, subprocess, os, re, time

APPID = "wx6f2600d3acf30196"
APPSECRET = "72f3328bff546478913559b444d05c6b"
TITLE = "拳法里的太极——从天文图谱到双手虚实"
AUTHOR = "难易"

POST = "/home/zc/projects/blog/_posts/2026-12-11-taiji-in-fist.md"
IMG_TAIJI = "/home/zc/projects/blog/images/taiji-original-ink.jpg"
IMG_MACE = "/home/zc/projects/blog/images/martial-arts-origins/mace.jpg"
COVER = IMG_TAIJI

PH_TAIJI = "ZZIMGTaijiZZ"
PH_MACE = "ZZIMGmaceZZ"


def get_token():
    resp = subprocess.run(["curl", "-s", "--connect-timeout", "10",
        f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APPID}&secret={APPSECRET}"],
        capture_output=True, text=True)
    data = json.loads(resp.stdout)
    if "access_token" not in data:
        print(f"❌ token: {data}"); sys.exit(1)
    return data["access_token"]


def prepare_md():
    with open(POST) as f:
        md = f.read()
    if md.startswith("---"):
        md = md.split("---", 2)[2]
    md = "\n".join(l for l in md.split("\n")
                   if not l.startswith("Sign-off-by:") and not l.startswith("Assisted-by:"))
    md = re.sub(r'\n---\n', '\n', md)
    md = md.replace('## 参考资料与原始出处', '**参考资料与原始出处**')
    # 图片 → 占位符
    md = re.sub(r'!\[[^\]]*\]\([^)]*taiji-original-ink\.jpg\)', PH_TAIJI, md)
    md = re.sub(r'!\[[^\]]*\]\([^)]*mace\.jpg\)', PH_MACE, md)
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)
    md = re.sub(r'\n{3,}', '\n\n', md)
    md = re.sub(r'\[\^\d+\]', '', md)
    md = re.sub(r'\[\^(\d+)\]:\s*(.*?)(?=\n\[\^\d+\]:|\n\n|\Z)',
                lambda m: f"{m.group(1)}. {m.group(2).strip()}", md, flags=re.DOTALL)
    # 题图署名（Unsplash）对公众号无意义，去掉
    md = re.sub(r'\*题图：Photo by \[Unsplash\]\([^)]*\)\*', '', md)
    return md.strip()


def clean_html(raw):
    html = raw
    # 有序列表 → 手工编号段落（微信不支持 ol/li）
    def ol_to_p(m):
        inner = m.group(1)
        items = re.findall(r'<li>(.*?)</li>', inner, flags=re.DOTALL)
        out = []
        for i, it in enumerate(items, 1):
            it = re.sub(r'<a[^>]*>([^<]*)</a>', r'\1', it)
            it = re.sub(r'<[^>]+>', '', it)
            it = it.strip()
            out.append(f"<p>{i}. {it}</p>")
        return "".join(out)
    html = re.sub(r'<ol[^>]*>(.*?)</ol>', ol_to_p, html, flags=re.DOTALL)
    # 超链接 → 保留文字，去掉链接
    html = re.sub(r'<a[^>]*>([^<]*)</a>', r'\1', html)
    html = re.sub(r'<section[^>]*class="footnotes[^"]*"[^>]*>.*?</section>', '', html, flags=re.DOTALL)
    html = re.sub(r'<div[^>]*>|</div>', '', html)
    html = re.sub(r'<ul[^>]*>|</ul>|<li[^>]*>|</li>', '', html)
    html = re.sub(r'<sup[^>]*>.*?</sup>', '', html, flags=re.DOTALL)
    html = re.sub(r'<hr\s*/?>', '', html)
    html = re.sub(r'<a[^>]*>\s*</a>', '', html)
    html = re.sub(r'<p>\s*</p>', '', html)
    html = re.sub(r'<thead[^>]*>|</thead>|<tbody[^>]*>|</tbody>', '', html)
    html = html.strip()
    html = re.sub(r'<h2[^>]*>',
        '<h2 style="font-size:1.6em;font-weight:bold;margin:1.2em 0 0.5em;border-left:4px solid #07c160;padding-left:8px">', html)
    html = re.sub(r'<h3[^>]*>',
        '<h3 style="font-size:1.3em;font-weight:bold;margin:1em 0 0.4em">', html)
    return html


def main():
    print("🔑 获取 access_token...")
    token = get_token()
    print("   ✅")

    print("📥 准备文章...")
    md = prepare_md()
    with open("/tmp/wx_article_clean.md", "w") as f:
        f.write(md)
    subprocess.run(["pandoc", "-f", "markdown", "-t", "html", "--wrap=none",
        "-o", "/tmp/wx_article_raw.html", "/tmp/wx_article_clean.md"], check=True)
    with open("/tmp/wx_article_raw.html") as f:
        html = clean_html(f.read())
    print(f"   ✅ html {len(html)} 字符")

    def upload_img(path, alt, ratio):
        resp = subprocess.run(["curl", "-s",
            f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={token}",
            "-F", f"media=@{path}"], capture_output=True, text=True)
        d = json.loads(resp.stdout)
        if "url" not in d:
            print(f"   ⚠️ 上传失败 {os.path.basename(path)}: {d}")
            return ""
        print(f"   ✅ {os.path.basename(path)}")
        return (f'<img data-src="{d["url"]}" data-ratio="{ratio}" data-w="900" src="{d["url"]}" '
                f'alt="{alt}" style="width:100%;margin-bottom:1em">')

    print("🖼️  上传正文图片...")
    h_taiji = upload_img(IMG_TAIJI, "原始太极图：二十四节气图", "1.01")
    h_mace = upload_img(IMG_MACE, "鞭锏：双手双持兵器", "1.52")

    html = html.replace(PH_TAIJI, h_taiji).replace(PH_MACE, h_mace)
    html = re.sub(r'<p>(\s*<img[^>]*/?>)\s*</p>', r'\1', html)
    html = re.sub(r'<p>\s*</p>', '', html)

    print("🖼️  上传封面图缩略图...")
    resp = subprocess.run(["curl", "-s",
        f"https://api.weixin.qq.com/cgi-bin/material/add_material?access_token={token}&type=image",
        "-F", f"media=@{COVER}"], capture_output=True, text=True)
    data = json.loads(resp.stdout)
    if "media_id" not in data:
        print(f"❌ {data}"); sys.exit(1)
    thumb_id = data["media_id"]
    print(f"   ✅ media_id: {thumb_id}")

    print("📋 创建草稿...")
    payload = {"articles": [{
        "title": TITLE,
        "author": AUTHOR,
        "content": html,
        "thumb_media_id": thumb_id,
        "need_open_comment": 0,
        "only_fans_can_comment": 0
    }]}
    with open("/tmp/wx_draft.json", "w") as f:
        json.dump(payload, f, ensure_ascii=False)
    resp = subprocess.run(["curl", "-s",
        f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={token}",
        "-H", "Content-Type: application/json",
        "-d", "@/tmp/wx_draft.json"], capture_output=True, text=True)
    data = json.loads(resp.stdout)
    if "media_id" in data and "errcode" not in data:
        draft_id = data["media_id"]
        print(f"   ✅ draft_id: {draft_id}")
        print(f"   📎 预览链接: https://mp.weixin.qq.com/cgi-bin/appmsg?media_id={draft_id}")
    else:
        print(f"❌ 草稿创建失败: {data}")
        if data.get("errcode") == 40164:
            print("   → IP 不在白名单")
        sys.exit(1)

    print("🚀 尝试发布...")
    with open("/tmp/wx_pub.json", "w") as f:
        json.dump({"media_id": draft_id}, f)
    resp = subprocess.run(["curl", "-s",
        f"https://api.weixin.qq.com/cgi-bin/freepublish/submit?access_token={token}",
        "-H", "Content-Type: application/json",
        "-d", "@/tmp/wx_pub.json"], capture_output=True, text=True)
    data = json.loads(resp.stdout)
    if data.get("errcode") == 0:
        pid = data.get("publish_id")
        print(f"   ✅ publish_id: {pid}")
        for i in range(6):
            time.sleep(5)
            resp = subprocess.run(["curl", "-s",
                f"https://api.weixin.qq.com/cgi-bin/freepublish/get?access_token={token}",
                "-H", "Content-Type: application/json",
                "-d", json.dumps({"publish_id": pid})], capture_output=True, text=True)
            status = json.loads(resp.stdout)
            s = status.get("publish_status", -1)
            if s == 0:
                print("   ✅ 发布成功！")
                aid = status.get("article_id", "")
                if aid:
                    print(f"   🔗 https://mp.weixin.qq.com/s/{aid}")
                break
            elif s == 1:
                print(f"   ⏳ 审核中 ({i+1}/6)...")
            else:
                print(f"   ❌ 发布失败: {status}")
                break
    else:
        print(f"   ⚠️ 无法自动发布: {data}")
        print(f"   → 请手动从后台发布: https://mp.weixin.qq.com/cgi-bin/appmsg?media_id={draft_id}")
    print("\n✅ 完成！")


if __name__ == "__main__":
    main()

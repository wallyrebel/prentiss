"""Correct the quarter comparison on the unchanged New Site recap only."""
from datetime import datetime,timezone
import os,requests,re,html,hashlib
from clarify_tennis_9034 import read
SITE='https://prentissnews.com'
POST=SITE+'/wp-json/wp/v2/posts/9257'
OLD='matching its first-quarter total'
NEW='four more than in the first quarter'
NOTE='Correction, Dec. 30, 2026 — New Site scored nine points in the first quarter and 13 in the second. An earlier version said those totals were equal.'
def digest(text):
    return hashlib.sha256(' '.join(html.unescape(re.sub('<[^>]+>',' ',text)).split()).encode()).hexdigest()
def revised(body):
    if body.count(OLD)!=1 or 'New Site scored 13 points in the second quarter' not in body or '13-9 after the first quarter' not in body or '403dfc96-6d14-44c7-aec1-15ffb95a7085' not in body:
        raise ValueError('Review original scores or source')
    return body.replace(OLD,NEW).rstrip()+'\n<p><em>'+NOTE+'</em></p>'
def check(p):
    if any(p[k]!=v for k,v in EXPECT.items()) or any(digest(p[k]['rendered'])!=v for k,v in HASH.items()):
        raise ValueError('Review metadata or headline')
def verify(p):
    check(p)
    if digest(p['content']['rendered'])!=AFTER:raise ValueError('Check published correction')
def main():
    if os.environ['WORDPRESS_BASE_URL'].rstrip('/') not in [SITE,'https://www.prentissnews.com'] or datetime.now(timezone.utc)>=datetime(2026,12,31,6,tzinfo=timezone.utc):
        raise ValueError('Check site or expiration')
    with requests.Session() as editor:
        editor.auth=(os.environ['WORDPRESS_USERNAME'],os.environ['WORDPRESS_APP_PASSWORD'])
        p=read(editor,POST,context='edit')
        check(p)
        if digest(p['content']['rendered'])!=AFTER:
            if p['modified_gmt']!=p['date_gmt'] or digest(p['content']['rendered'])!=BEFORE:raise ValueError('Human edit')
            update=revised(p['content']['raw'])
            for sub in ('/autosaves','/revisions'):
                if read(editor,POST+sub,context='edit')!=[]:raise ValueError('Pending revision')
            other=read(editor,POST,context='edit')
            check(other)
            if any(other[k]!=p[k] for k in ('modified_gmt','content','title','excerpt')):raise ValueError('Concurrent edit')
            res=editor.post(POST,json={'content':update},timeout=30,allow_redirects=False)
            if res.status_code!=200:raise ValueError('Reconcile before retry')
            verify(res.json())
    with requests.Session() as public:
        post=read(public,POST)
        verify(post)
        r=public.get(post['link'],timeout=25)
        r.raise_for_status()
        if r.url!=post['link'] or NEW not in r.text or OLD in r.text:raise ValueError('Check public page')
    print('Verified correction to New Site quarter comparison on 9257')

EXPECT = {'id': 9257, 'status': 'publish', 'slug': 'new-site-girls-trail-by-five-at-halftime-before-harpeth-hall-wins-5544-ae9ec831b4b0', 'date_gmt': '2026-12-30T19:03:45', 'author': 1, 'featured_media': 9256, 'categories': [2], 'tags': [], 'link': 'https://prentissnews.com/prentiss-county-news/new-site-girls-trail-by-five-at-halftime-before-harpeth-hall-wins-5544-ae9ec831b4b0/'}
HASH = {'title': '17490955affc273c338cd0bbeabf00f6e136df15003ae203ea9e6ef4b6ba9f1b', 'excerpt': 'e2019fb5621c306a2f1e06a91ee1b78f9886721c78a94160baca9cb83596b478'}
BEFORE = '73a5c53ec8806b6e58b69a9f822d98c1ae2594540b90d0e4d016b0bf022f9661'
AFTER = '49d9ca94cd1aac16ca8681345ec7d01d772e64c36bf04bc59712b6c7ea9d9f72'
if __name__=='__main__':main()

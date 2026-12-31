"""Clarify the venue attribution on the unchanged Booneville preview only."""
from datetime import datetime,timezone
import os,requests,re,html,hashlib
from clarify_tennis_9034 import read
SITE='https://prentissnews.com'
POST=SITE+'/wp-json/wp/v2/posts/9267'
EDITS = [('in a non-district game at Pontotoc High School, according to MaxPreps and the matchup listing cited by the source.', 'in a non-district game at Pontotoc High School. MaxPreps lists the tipoff time. The Northeast Mississippi Daily Journal identified the matchup and venue in its Dec. 10 report on the Tangle on the Trail showcase.'), ('which MaxPreps said also came in an 81-49 win over Our Lady Academy in November.', 'a mark they first reached in an 81-49 win over Our Lady Academy in November.'), ('Ravenwood, according to the source.', 'Ravenwood, according to the team’s MaxPreps schedule.'), ('The Jan. 2 game is part of the Tangle on the Trail girls basketball showcase at Pontotoc High School, according to the source’s references to the event schedule.', 'Leake Academy, which is also playing in the showcase, lists Pontotoc High School as the site on its 2026–27 schedule.'), ('>MaxPreps</a></em></p>', '>MaxPreps</a>, <a href="https://sports.yahoo.com/high-school-sports/articles/tupelo-wrestling-continues-growing-winning-045900285.html" rel="noopener">Northeast Mississippi Daily Journal via Yahoo Sports</a>, <a href="https://leakeacademy.org/girls-basketball/" rel="noopener">Leake Academy schedule</a></em></p>')]
OLD = "the matchup listing cited by the source"
NEW = "Northeast Mississippi Daily Journal"
def digest(text):
    return hashlib.sha256(' '.join(html.unescape(re.sub('<[^>]+>',' ',text)).split()).encode()).hexdigest()
def revised(body):
    if "eecdad8a-294c-4cf6-912a-73391eeb7065" not in body:
        raise ValueError("Check original source")
    for old,new in EDITS:
        if old not in body and '’' in old:
            old = old.replace('’',"'")
        if body.count(old)!=1:
            raise ValueError("Check original attribution")
        body=body.replace(old,new,1)
    return body
def check(p):
    if any(p[k]!=v for k,v in EXPECT.items()) or any(digest(p[k]['rendered'])!=v for k,v in HASH.items()):
        raise ValueError('Review metadata or headline')
def verify(p):
    check(p)
    if digest(p['content']['rendered'])!=AFTER:raise ValueError('Check published correction')
def main():
    if os.environ['WORDPRESS_BASE_URL'].rstrip('/') not in [SITE,'https://www.prentissnews.com'] or datetime.now(timezone.utc)>=datetime(2027,1,1,6,tzinfo=timezone.utc):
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
    print('Verified correction to the sources on 9267')

EXPECT = {'id': 9267, 'status': 'publish', 'slug': 'booneville-girls-face-northwest-rankin-after-taking-different-paths-past-choctaw-central-6f4cb649e197', 'date_gmt': '2026-12-31T19:19:43', 'author': 1, 'featured_media': 9266, 'categories': [81, 2], 'tags': [], 'link': 'https://prentissnews.com/prentiss-county-news/booneville-girls-face-northwest-rankin-after-taking-different-paths-past-choctaw-central-6f4cb649e197/'}
HASH = {'title': '48f8385c121d08afe160b6a59157303ba0e210948b4fdcdadbe4035cbb0a9fa1', 'excerpt': 'e23e32ed34edab0627640daf4573b2c23ddc542666514fd02e81ba7f033115e2'}
BEFORE = 'e518e4290aebe970aadeb0d6c4540b4a5a12a76907abba2baabdd24a1b9a94cb'
AFTER = '5f1ce5cc24b53c8b1e5d2c62b1089835796ef6ff344144a3b0574482e896e33b'
if __name__=='__main__':main()

"""Correct the margin comparison on the unchanged Booneville recap only."""
from datetime import datetime,timezone
import os,requests,re,html,hashlib
from clarify_tennis_9034 import read
SITE='https://prentissnews.com'
POST=SITE+'/wp-json/wp/v2/posts/9260'
OLD='the rematch shifted in Starkville'
NEW='15-point swing in the margin'
NOTE='Correction, Dec. 30, 2026 — Starkville won by nine points. An earlier version misstated the change in margin from the teams’ first meeting. It was 15 points.'
COPY='<p>Booneville’s boys beat Winona 67-34 and the girls lost 65-56 to Starkville in neutral-site basketball games Tuesday, Dec. 29. The loss ended a six-game winning streak for the Booneville girls.</p>\n<p>Tuesday’s games completed a 14-2 December for the two Booneville varsity teams. The boys went 8-1 and outscored nine opponents 637-381. The girls went 6-1 with a 466-269 scoring advantage. The totals come from 16 December results on the MaxPreps schedules.</p>\n<h2>Girls</h2>\n<p>Booneville beat Starkville 43-37 on Nov. 24. The six-point win in November and nine-point loss in December amounted to a 15-point swing in the margin. Starkville scored 28 more points in the rematch, while Booneville added 13.</p>\n<p>The teams split their two meetings, with Starkville holding a 102-99 edge in total points. The Blue Devils won their first six games of December, starting with a 69-20 win over Noxubee County on Dec. 1.</p>\n<p>The Booneville girls are now 10-2. The next game on their schedule is against Northwest Rankin on Saturday, Jan. 2, at 2:30 p.m. Central.</p>\n<p>Starkville has already faced the team Booneville will see next. The Yellowjackets went to Northwest Rankin on Dec. 11 and won 45-31. Starkville held three opponents to 31 points or fewer in eight December games, including Forest Hill on Dec. 1 and Jim Hill on Dec. 18.</p>\n<h2>Boys</h2>\n<p>The 33-point victory gave Booneville an 11-2 record and handed Winona its largest loss of the season. The Blue Devils have held three opponents to 34 points or fewer in 13 games. They beat Mantachie 80-33 on Dec. 3 and Belmont 72-28 on Dec. 8.</p>\n<p>Winona fell to 10-4. Its previous largest loss came a week earlier, 48-26 at New Hope on Dec. 22. The Tigers scored 60 points across the two losses, nine fewer than they scored in a win at Eupora on Dec. 21.</p>\n<p>Against Jasper on Dec. 19, the Blue Devils scored a season-low 52 points and lost 54-52. They scored 15 more points against Winona while giving up 20 fewer.</p>\n<p>The next two dates on the Booneville boys’ schedule are Jan. 8 and 9 in the Prentiss County Tournament. The listings give neither a tipoff time nor an opponent for those games.</p>\n<p>Additional results from MaxPreps include the <a href="https://www.maxpreps.com/ms/basketball/girls/game/booneville-vs-starkville/12-29-2026/?c=596e8f39-c6cf-4c25-ab65-9cf0708921f7" rel="noopener">Dec. 29 girls game</a> and the <a href="https://www.maxpreps.com/ms/basketball/girls/game/booneville-vs-starkville/11-24-2026/?c=e20b6a69-483a-410c-8424-d31496b7b396" rel="noopener">Nov. 24 meeting</a>.</p>\n'
def digest(text):
    return hashlib.sha256(' '.join(html.unescape(re.sub('<[^>]+>',' ',text)).split()).encode()).hexdigest()
def revised(body):
    if body.count(OLD)!=1 or body.count('<p><em>Sources:')!=1 or '51d66a1d-69d0-4a4a-8b1a-daed8d70351a' not in body:
        raise ValueError('Recheck original content')
    return COPY+body[body.index('<p><em>Sources:'):].strip()+'\n<p><em>'+NOTE+'</em></p>'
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
    print('Verified correction to Booneville margin comparison on 9260')

EXPECT = {'id': 9260, 'status': 'publish', 'slug': 'booneville-boys-hand-winona-its-largest-loss-as-starkville-ends-girls-six-game-streak-b2c7042320be', 'date_gmt': '2026-12-30T19:14:32', 'author': 1, 'featured_media': 9259, 'categories': [81, 2], 'tags': [], 'link': 'https://prentissnews.com/prentiss-county-news/booneville-boys-hand-winona-its-largest-loss-as-starkville-ends-girls-six-game-streak-b2c7042320be/'}
HASH = {'title': '2f6be0dafc01c2bffe5b29090e42204a367c7935b0338c41d4a7222a6147f07b', 'excerpt': '5381fa5cd7960b8128c68cf3bb47c0a87673b1c7d0b9393bf10a56f33bc6cc73'}
BEFORE = 'ba5c6668fa0791ce3bce4dd023ca76e5bddd096338a2ae4f39e4740e29e2e88d'
AFTER = '9721fe7345eeca7c8f7fbf217b9565cdea02829d0b9d864f2e776baa92b947e1'
if __name__=='__main__':main()

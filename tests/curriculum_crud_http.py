"""Question and activity editing/deletion: isolated test server only."""
from urllib.request import Request, build_opener, HTTPCookieProcessor, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlencode
from http.cookiejar import CookieJar
import json, re, secrets, time, sys

BASE='http://localhost:8090'
PASSWORD='TestOnlyPassword!2026'
checks=0
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None
class Client:
    def __init__(self): self.opener=build_opener(HTTPCookieProcessor(CookieJar()),NoRedirect()); self.csrf=''
    def request(self,path,data=None,files=None,token=True):
        headers={}
        if data is not None:
            data=dict(data)
            if token: data['_csrf']=self.csrf
            if files:
                boundary='vekec-'+secrets.token_hex(12); chunks=[]
                for k,v in data.items(): chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
                for field,(name,mime,content) in files.items(): chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode()+content+b'\r\n')
                chunks.append(f'--{boundary}--\r\n'.encode()); payload=b''.join(chunks);headers['Content-Type']='multipart/form-data; boundary='+boundary
            else: payload=urlencode(data).encode()
        else: payload=None
        try: response=self.opener.open(Request(BASE+path,data=payload,headers=headers),timeout=15)
        except HTTPError as e: response=e
        body=response.read().decode('utf-8',errors='replace')
        match=re.search(r'name="csrf-token" content="([^"]+)"',body)
        if match:self.csrf=match.group(1)
        return response.code,body,response.headers
    def login(self,email):
        self.request('/login');r=self.request('/login',{'email':email,'password':PASSWORD});expect(r,303,'login '+email.split('@')[0]);self.request('/dashboard')
def expect(result,status,label):
    global checks
    if result[0]!=status: raise AssertionError(f'{label}: expected {status}, got {result[0]}: '+re.sub('<[^>]+>',' ',result[1])[-600:])
    checks+=1;print('PASS',label)
def assert_true(value,label):
    global checks
    if not value:raise AssertionError(label)
    checks+=1;print('PASS',label)
def id_from_redirect(result):return int(re.search(r'/(\d+)',result[2]['Location']).group(1))


import base64
from html import escape
from pathlib import Path
artifacts=Path(__file__).parent/'.artifacts'
artifacts.mkdir(exist_ok=True)
teacher, other, admin, student, guest = [Client() for _ in range(5)]
teacher.login('teacher@example.invalid');other.login('otherteacher@example.invalid');admin.login('admin@example.invalid')
student.request('/register')
expect(student.request('/register',{'name':'CRUD learner','email':secrets.token_hex(8)+'@example.invalid','password':PASSWORD,'level':'public'}),303,'register learner')
student.request('/dashboard');guest.request('/login')
course={'title':'Curriculum CRUD','code':'CRUD-'+secrets.token_hex(5),'description':'Test','category':'ทดสอบระบบ','level':'all','hours':'2','color':'teal'}
cid=id_from_redirect(teacher.request('/teach/courses',course))
png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aH3sAAAAASUVORK5CYII=')
file={'attachment':('photo.png','image/png',png)}
def image():
    result=teacher.request(f'/teach/{cid}/images',{}, {'image':('photo.png','image/png',png)})
    expect(result,200,'upload private editor image');return json.loads(result[1])['url']
shared, removed=image(),image()
def add(kind, extra=None, files=None):
    data={'kind':kind,'title':kind+' original','body':'Legacy <literal>','pass_score':'75','time_limit':'12','max_attempts':'4'}
    data.update(extra or {})
    expect(teacher.request(f'/teach/{cid}/lessons',data,files),303,'create '+kind)
    page=teacher.request(f'/teach/{cid}')[1]
    lid=int(re.findall(r'href="/learn/(\d+)"',page)[-1]);return lid,data
article, adata=add('article',{'body':f'<p><strong>Original</strong></p><img src="{removed}">','body_format':'html'})
video, vdata=add('video',{'external_url':'https://www.youtube.com/watch?v=old','duration_seconds':'90','require_watch':'1'})
assignment, sdata=add('assignment',files=file)
quiz, qdata=add('quiz')
question={'prompt':f'<p><strong>Original question</strong></p><img src="{shared}">','option_a':f'<img src="{shared}">','option_b':'<p>B</p>','option_c':'<p>C</p>','option_d':'<p>D</p>','answer':'2','explanation':f'<p>Explanation</p><img src="{removed}">','content_format':'html'}
for i in range(2):expect(teacher.request(f'/teach/quizzes/{quiz}/questions',question),303,'add rich question')
page=teacher.request(f'/teach/quizzes/{quiz}')[1]
qids=list(dict.fromkeys(map(int,re.findall(r'/teach/questions/(\d+)/edit',page))))
assert_true(len(qids)==2,'each question has edit link')
assert_true(page.index('เพิ่มข้อสอบด้วยตัวเอง')<page.index('ข้อสอบในกิจกรรมนี้'),'add form stays above question list')
qid=qids[0];qedit=f'/teach/questions/{qid}/edit';qsave=f'/teach/questions/{qid}/save';qdelete=f'/teach/questions/{qid}/delete'
edit=teacher.request(qedit);expect(edit,200,'question edit page')
(artifacts/'crud-question-edit.html').write_text(edit[1])
assert_true(escape(question['prompt'],quote=True) in edit[1] and 'value="2" selected' in edit[1],'rich prompt and selected answer prefilled safely')
assert_true(edit[1].count('class="rich-editor"')==6,'edit question keeps all six rich editors')
for client,status in [(other,403),(student,403),(guest,303)]:
    expect(client.request(qedit),status,'question edit access restricted')
    expect(client.request(qsave,question),status,'question save access restricted')
    expect(client.request(qdelete,{}),status,'question delete access restricted')
expect(teacher.request(qsave,question,token=False),403,'question save requires CSRF')
expect(teacher.request(qdelete,{},token=False),403,'question delete requires CSRF')
expect(teacher.request(qsave,dict(question,option_a='<p><br></p>')),422,'empty rich option rejected')
expect(teacher.request(qsave,dict(question,answer='8')),422,'invalid answer rejected')
changed=dict(question,prompt='<h2>Updated question</h2><script>BAD_SCRIPT</script>',answer='1',explanation='<p>Updated explanation</p>')
expect(admin.request(qsave,changed),303,'admin updates owned question')
page=teacher.request(f'/teach/quizzes/{quiz}')[1]
assert_true('<h2>Updated question</h2>' in page and 'BAD_SCRIPT' not in page,'edited rich question persists and is sanitized')
expect(teacher.request(qdelete,{}),303,'owner deletes single question')
expect(teacher.request(qedit),404,'deleted question unavailable')
page=teacher.request(f'/teach/quizzes/{quiz}')[1]
assert_true(page.count('class="question-preview"')==1 and shared in page,'deletion preserves other question and shared image')
for lid,data in [(article,adata),(video,vdata),(assignment,sdata),(quiz,qdata)]:
    edit=f'/teach/lessons/{lid}/edit';save=f'/teach/lessons/{lid}/save';delete=f'/teach/lessons/{lid}/delete'
    response=teacher.request(edit)
    expect(response,200,'edit '+data['kind'])
    (artifacts/('crud-'+data['kind']+'-edit.html')).write_text(response[1])
    expect(admin.request(edit),200,'admin may edit activity')
    for client,status in [(other,403),(student,403),(guest,303)]:
        expect(client.request(edit),status,'activity edit access restricted')
        expect(client.request(save,data),status,'activity save access restricted')
        expect(client.request(delete,{}),status,'activity delete access restricted')
    expect(teacher.request(save,data,token=False),403,'activity save requires CSRF')
    expect(teacher.request(delete,{},token=False),403,'activity delete requires CSRF')
    expect(teacher.request(save,dict(data,kind='invalid')),422,'cannot change activity kind')
    updated=dict(data,title=data['kind']+' updated',body='<p><em>Updated activity</em></p>',body_format='html')
    expect(teacher.request(save,updated),303,'save '+data['kind'])
    preview=teacher.request(f'/learn/{lid}');expect(preview,200,'preview updated activity')
    assert_true('<em>Updated activity</em>' in preview[1],'updated activity formatting survives')
    if lid==video:
        assert_true('https://www.youtube.com/watch?v=old' in teacher.request(edit)[1],'video preserved when no replacement selected')
        expect(teacher.request(save,dict(updated,video_source='external',external_url='http://unsafe.invalid')),422,'invalid replacement video rejected')
        expect(teacher.request(save,dict(updated,video_source='external',external_url='https://youtu.be/new',duration_seconds='120')),303,'replace video link')
        assert_true('https://youtu.be/new' in teacher.request(edit)[1],'replacement video saved')
        mp4=(artifacts/'clip.mp4').read_bytes()
        upload={'video':('clip.mp4','video/mp4',mp4)}
        expect(teacher.request(save,dict(updated,video_source='upload'),upload),303,'replace external video with MP4')
        expect(teacher.request(f'/media/{lid}/video'),200,'replacement MP4 is served')
        expect(teacher.request(save,dict(updated,video_source='keep')),303,'retain uploaded MP4 while editing')
        expect(teacher.request(f'/media/{lid}/video'),200,'retained MP4 remains playable')
        expect(teacher.request(save,dict(updated,video_source='upload'),{'video':('bad.mp4','video/mp4',b'not a video')}),422,'invalid MP4 replacement rejected')
        expect(teacher.request(f'/media/{lid}/video'),200,'failed replacement preserves existing MP4')

    if lid==assignment:
        expect(teacher.request(f'/media/{lid}/attachment'),200,'attachment retained without new upload')
        expect(teacher.request(save,dict(updated,remove_attachment='1')),303,'remove attachment')
        expect(teacher.request(f'/media/{lid}/attachment'),404,'removed attachment no longer served')
        expect(teacher.request(save,updated,file),303,'replace attachment')
        expect(teacher.request(f'/media/{lid}/attachment'),200,'replacement attachment served')
# Only remaining question in a published quiz must put course back in draft.
expect(teacher.request(f'/teach/{cid}/status',{'status':'published'}),303,'publish complete course')
expect(teacher.request(f'/teach/questions/{qids[1]}/delete',{}),303,'delete last question')
assert_true('value="draft" selected' in teacher.request(f'/teach/{cid}')[1],'empty quiz returns published course to draft')
expect(teacher.request(f'/teach/{cid}/status',{'status':'published'}),422,'cannot publish empty quiz')
expect(teacher.request(f'/teach/quizzes/{quiz}/questions',question),303,'add question after deletion')
# Delete each activity kind before enrolling, including a quiz containing questions.
for kind in ['article','video','assignment','quiz']:
    lid,_=add(kind,{'external_url':'https://youtu.be/test','duration_seconds':'60'} if kind=='video' else {})
    if kind=='quiz':expect(teacher.request(f'/teach/quizzes/{lid}/questions',question),303,'add question to removable quiz')
    expect(teacher.request(f'/teach/lessons/{lid}/delete',{}),303,'delete '+kind)
    expect(teacher.request(f'/teach/lessons/{lid}/edit'),404,'deleted '+kind+' unavailable')
expect(teacher.request(f'/teach/{cid}/status',{'status':'published'}),303,'publish before enrollment')
expect(student.request(f'/courses/{cid}/enroll',{}),303,'enroll student')
# Removed body image is still used by the remaining question explanation, never as an unlocked body.
expect(student.request(removed),403,'removed body image reference revoked while explanation stays private')
qid=int(re.search(r'/teach/questions/(\d+)/edit',teacher.request(f'/teach/quizzes/{quiz}')[1]).group(1)) if '/edit' in teacher.request(f'/teach/quizzes/{quiz}')[1] else None
assert_true(qid is None,'locked question list hides modification actions')
for lid,data in [(article,adata),(video,vdata),(assignment,sdata),(quiz,qdata)]:
    expect(teacher.request(f'/teach/lessons/{lid}/edit'),409,'enrolled course blocks activity edit')
    expect(teacher.request(f'/teach/lessons/{lid}/save',data),409,'enrolled course blocks activity save')
    expect(teacher.request(f'/teach/lessons/{lid}/delete',{}),409,'enrolled course blocks activity delete')
# Get remaining question ID from its stable anchor even when action links are hidden.
qid=int(re.search(r'id="question-(\d+)"',teacher.request(f'/teach/quizzes/{quiz}')[1]).group(1))
expect(teacher.request(f'/teach/questions/{qid}/edit'),409,'enrolled course blocks question edit')
expect(teacher.request(f'/teach/questions/{qid}/save',question),409,'enrolled course blocks question save')
expect(teacher.request(f'/teach/questions/{qid}/delete',{}),409,'enrolled course blocks question delete')
print(f'All {checks} curriculum CRUD HTTP checks passed.')

"""Course card statistics checks against the isolated test server on port 8090."""
import re
import secrets
from course_delete_http import Client

checks=0

def check(ok,label):
    global checks
    assert ok,label
    checks+=1
    print('PASS',label)

def expect(response,status,label):
    check(response[0]==status,f'{label}: expected {status}, got {response[0]}')
    return response

teacher,student,guest,second=Client(),Client(),Client(),Client()
teacher.login('teacher@example.invalid')
suffix=secrets.token_hex(6)
course={'title':'Card stats '+suffix,'code':'STATS-'+suffix,'description':'Statistics test','category':'ทดสอบระบบ','level':'all','hours':'1','color':'teal'}
response=expect(teacher.request('/teach/courses',course),303,'create statistics course')
cid=int(re.search(r'/teach/(\d+)',response[2]['Location'])[1])
expect(teacher.request(f'/teach/{cid}/lessons',{'kind':'article','title':'Statistics lesson','body':'Complete this lesson'}),303,'add lesson')
lid=int(re.findall(r'href="/learn/(\d+)"',teacher.request(f'/teach/{cid}')[1])[-1])
expect(teacher.request(f'/teach/{cid}/status',{'status':'published'}),303,'publish statistics course')

def cards(client,path,views,enrollments,certificates):
    page=expect(client.request(path),200,'load cards')[1]
    found=[card for card in re.findall(r'<article class="course-card">.*?</article>',page,re.S) if f'href="/courses/{cid}"' in card]
    check(bool(found),'statistics course is present on requested page')
    for card in found:
        text=re.sub(r'\s+',' ',re.sub(r'<[^>]*>',' ',card))
        for label,count,unit in [('เข้าชม',views,'ครั้ง'),('ลงทะเบียน',enrollments,'คน'),('รับเกียรติบัตร',certificates,'คน')]:
            check(f'{label} {count:,} {unit}' in text,f'{label} count is {count}')

cards(guest,'/',0,0,0)
cards(guest,'/courses?q='+suffix,0,0,0)
expect(guest.request(f'/courses/{cid}'),200,'first public course visit')
cards(guest,'/',1,0,0)
expect(guest.request(f'/courses/{cid}'),200,'refresh course details')
cards(guest,'/courses?q='+suffix,1,0,0)
expect(second.request(f'/courses/{cid}'),200,'second browser session visits')
cards(guest,'/courses?q='+suffix,2,0,0)
student.request('/register')
expect(student.request('/register',{'name':'Statistics learner','email':suffix+'@example.invalid','password':'TestOnlyPassword!2026','level':'public'}),303,'register learner')
student.request('/dashboard')
for _ in range(2):expect(student.request(f'/courses/{cid}/enroll',{}),303,'enroll learner idempotently')
cards(guest,'/',2,1,0)
expect(student.request(f'/learn/{lid}/complete',{}),303,'complete course activity')
for _ in range(2):expect(student.request(f'/courses/{cid}/certificate',{'school':'โรงเรียนทดสอบ','grade':'ม.6','phone':'0812345678','email':'learner@example.invalid','consent':'1'}),303,'issue certificate idempotently')
cards(guest,'/',2,1,1)
cards(guest,'/courses?q='+suffix,2,1,1)
print(f'All {checks} course card HTTP checks passed.')

"""Required recipient details and account-bound certificate names (isolated test app)."""
import re
import secrets
from course_delete_http import Client, expect, check

teacher, student, guest = Client(), Client(), Client()
teacher.login('teacher@example.invalid')
suffix = secrets.token_hex(6)
name = 'ผู้เรียนเจ้าของบัญชี ' + suffix
student.request('/register')
expect(student.request('/register', {'name': name, 'email': suffix+'@example.invalid', 'password': 'TestOnlyPassword!2026', 'level': 'public'}), 303, 'register learner')
student.request('/dashboard')
r = teacher.request('/teach/courses', {'title': 'Recipient '+suffix, 'code': suffix, 'description': 'Test', 'category': 'ทดสอบระบบ', 'level': 'all', 'hours': '1', 'color': 'teal'})
expect(r, 303, 'create course')
cid = int(re.search(r'/teach/(\d+)', r[2]['Location'])[1])
expect(teacher.request(f'/teach/{cid}/lessons', {'kind': 'article', 'title': 'Lesson', 'body': 'Test'}), 303, 'add lesson')
lid = int(re.findall(r'href="/learn/(\d+)"', teacher.request(f'/teach/{cid}')[1])[-1])
expect(teacher.request(f'/teach/{cid}/status', {'status': 'published'}), 303, 'publish')
path = f'/courses/{cid}/certificate'
expect(guest.request(path), 303, 'guest must sign in')
expect(student.request(path), 403, 'unenrolled learner blocked')
expect(student.request(f'/courses/{cid}/enroll', {}), 303, 'enroll')
expect(student.request(path), 422, 'incomplete learner cannot access form')
expect(student.request(f'/learn/{lid}/complete', {}), 303, 'complete lesson')
form = student.request(path)
expect(form, 200, 'eligible learner sees form')
check(bool(re.search(r'name="name"[^>]*value="'+name+r'"[^>]*readonly', form[1])), 'name locked to learner account')
data = {'name': 'ชื่อบุคคลอื่น', 'school': 'โรงเรียนทดสอบ', 'grade': 'ม.6', 'phone': '0812345678', 'email': 'LEARNER@example.invalid', 'consent': '1'}
expect(student.request(path, data, token=False), 403, 'CSRF required')
expect(student.request(path, {}), 422, 'empty form rejected')
for field, bad in [('school', ''), ('grade', ''), ('school', 'ก'*241), ('grade', 'ก'*101), ('email', 'invalid'), ('phone', '123'), ('consent', '0')]:
    r = student.request(path, dict(data, **{field: bad}))
    expect(r, 422, 'invalid '+field+' rejected')
    check('name="school"' in r[1] and 'readonly' in r[1], 'invalid form remains editable with locked name')
r = student.request(path, data)
expect(r, 303, 'valid details issue certificate')
cert = r[2]['Location']
paper = student.request(cert)
expect(paper, 200, 'certificate downloadable after details')
check(name in paper[1] and data['name'] not in paper[1], 'forged posted name ignored')
check(data['school'] not in paper[1] and data['email'].lower() not in paper[1], 'private details excluded from certificate')
check(student.request(path, {})[2]['Location'] == cert, 'repeat request reuses certificate')
expect(teacher.request(cert), 403, 'another account blocked')
expect(guest.request(cert.replace('/certificate/', '/verify/')), 200, 'verification still available')
print('All recipient HTTP checks passed.')

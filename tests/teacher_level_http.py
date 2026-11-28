"""Teacher member levels are assigned by administrators, never public signup."""
import json
import re
import secrets
from urllib.request import Request
from urllib.error import HTTPError
import course_delete_http as http

admin, guest = http.Client(), http.Client()
admin.login('admin@example.invalid')
suffix = secrets.token_hex(6)
password = 'TestOnlyPassword!2026'
data = {'name': 'Teacher level test', 'email': f'teacher-level-{suffix}@example.invalid',
        'password': password, 'role': 'teacher', 'level': 'teacher', 'active': '1'}


def import_members(rows, csv=False):
    if csv:
        import csv as csv_module
        from io import StringIO
        stream = StringIO()
        writer = csv_module.DictWriter(stream, fieldnames=list(data))
        writer.writeheader()
        writer.writerows(rows)
        content = stream.getvalue()
    else:
        content = json.dumps(rows)
    boundary = 'lms-' + secrets.token_hex(16)
    payload = (f'--{boundary}\r\nContent-Disposition: form-data; name="_csrf"\r\n\r\n{admin.csrf}\r\n'
               f'--{boundary}\r\nContent-Disposition: form-data; name="members"; filename="members.{"csv" if csv else "json"}"\r\n'
               f'Content-Type: application/octet-stream\r\n\r\n{content}\r\n--{boundary}--\r\n').encode()
    try:
        response = admin.opener.open(Request(http.BASE + '/admin/users/import', data=payload,
                                            headers={'Content-Type': 'multipart/form-data; boundary=' + boundary}), timeout=15)
    except HTTPError as error:
        response = error
    return response.code, response.read().decode(), response.headers


def find(email):
    page = admin.request('/admin?q=' + email)[1]
    for uid, row in re.findall(r'<tr data-member-id="(\d+)">(.*?)</tr>', page, re.S):
        if email in row:
            return uid, row
    raise AssertionError('Member not found: ' + email)


signup = guest.request('/register')[1]
http.check('value="teacher"' not in signup, 'public registration does not offer teacher role or level')
http.expect(guest.request('/register', dict(data)), 422, 'forged teacher level rejected during signup')
http.expect(guest.request('/register', dict(data, email=f'learner-{suffix}@example.invalid', level='public')), 303, 'forged role ignored with valid public level')
guest.request('/dashboard')
http.expect(guest.request('/teach'), 403, 'public signup never grants teaching permissions')
http.check('value="teacher"' not in guest.request('/profile')[1], 'learner profile cannot select teacher level')
http.expect(guest.request('/profile', {'name': data['name'], 'level': 'teacher'}), 422, 'learner cannot assign teacher level through profile')
http.expect(guest.request('/admin/users', data), 403, 'learner cannot assign level through admin endpoint')
http.check('value="teacher"' in admin.request('/admin/users/new')[1], 'admin form offers teacher level')
http.check('teacher = ครูผู้สอน' in admin.request('/admin/users/import')[1], 'import help documents teacher level')
http.expect(admin.request('/admin/users', data), 303, 'admin creates teacher level member')
uid, row = find(data['email'])
http.check('ครูผู้สอน' in row and '>teacher<' not in row, 'member list displays Thai teacher label')
teacher = http.Client()
teacher.login(data['email'])
profile = teacher.request('/profile')[1]
http.check('<option value="teacher" selected>' in profile, 'teacher profile preserves assigned level')
http.expect(teacher.request('/profile', {'name': data['name'], 'level': 'teacher'}), 303, 'teacher can save profile without losing level')
http.expect(teacher.request('/profile', {'name': data['name'], 'level': 'public'}), 422, 'teacher level changes require admin')
http.expect(teacher.request('/teach'), 200, 'role still grants teaching access')
http.expect(admin.request(f'/admin/users/{uid}/save', dict(data, password='', level='voc2')), 303, 'admin can change teacher level to existing education level')
http.expect(admin.request(f'/admin/users/{uid}/save', dict(data, password='')), 303, 'admin can restore teacher level')
for csv in [False, True]:
    imported = dict(data, email=f'import-teacher-{int(csv)}-{suffix}@example.invalid')
    http.expect(import_members([imported], csv=csv), 303, 'admin imports teacher level via ' + ('CSV' if csv else 'JSON'))
    imported_id, _ = find(imported['email'])
    editor = admin.request(f'/admin/users/{imported_id}/edit')[1]
    http.check('<option value="teacher" selected>' in editor, 'imported teacher level persisted')
    http.expect(admin.request(f'/admin/users/{imported_id}/delete', {'confirm_delete': '1'}), 303, 'remove imported fixture')
http.expect(admin.request(f'/admin/users/{uid}/delete', {'confirm_delete': '1'}), 303, 'remove teacher fixture')
for extension in ['csv', 'json']:
    sample = admin.request('/templates/members.' + extension)
    http.expect(sample, 200, extension + ' template served')
    http.check(('teacher,teacher' in sample[1]) if extension == 'csv' else json.loads(sample[1])[1]['level'] == 'teacher', extension + ' template uses teacher level')
print(f'All {http.checks} teacher level HTTP checks passed.')

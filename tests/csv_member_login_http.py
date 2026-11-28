"""Import a CSV batch, then verify each account with its own password."""
import csv
from io import StringIO
import re
import secrets
from urllib.error import HTTPError
from urllib.request import Request
import course_delete_http as http

admin = http.Client()
admin.login('admin@example.invalid')
suffix = secrets.token_hex(6)
rows = []
for index, (role, password) in enumerate([
    ('student', '0012345678901234'),
    ('teacher', 'CSV,Quote"Password!2026'),
    ('student', 'รหัสทดสอบ!2026'),
    ('admin', 'DistinctAdminPassword!2026'),
]):
    rows.append({'name': 'CSV login test', 'email': f'csv-login-{index}-{suffix}@example.invalid',
                 'password': password, 'role': role, 'level': 'teacher' if role == 'teacher' else 'public', 'active': '1'})
stream = StringIO()
writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
writer.writeheader()
writer.writerows(rows)
boundary = 'lms-' + secrets.token_hex(16)
payload = (f'--{boundary}\r\nContent-Disposition: form-data; name="_csrf"\r\n\r\n{admin.csrf}\r\n'
           f'--{boundary}\r\nContent-Disposition: form-data; name="members"; filename="members.csv"\r\n'
           'Content-Type: text/csv\r\n\r\n').encode() + stream.getvalue().encode('utf-8-sig') + f'\r\n--{boundary}--\r\n'.encode()
try:
    response = admin.opener.open(Request(http.BASE + '/admin/users/import', data=payload,
                                        headers={'Content-Type': 'multipart/form-data; boundary=' + boundary}), timeout=15)
except HTTPError as error:
    response = error
http.expect((response.code, response.read().decode(), response.headers), 303, 'CSV batch imports successfully')
for index, row in enumerate(rows):
    account = http.Client()
    account.request('/login')
    http.expect(account.request('/login', {'email': row['email'].upper(), 'password': row['password']}), 303,
                f'imported account {index} accepts its own password and uppercase email')
    http.expect(account.request('/dashboard'), 200, f'imported account {index} has a working session')
    http.expect(account.request('/teach'), 403 if row['role'] == 'student' else 200, 'role permissions preserved')
    account.request('/logout', {})
    account.request('/login')
    http.expect(account.request('/login', {'email': row['email'], 'password': 'IncorrectPassword!2026'}), 422,
                'wrong password rejected')
    page = admin.request('/admin?q=' + row['email'])[1]
    uid = next(uid for uid, text in re.findall(r'<tr data-member-id="(\d+)">(.*?)</tr>', page, re.S) if row['email'] in text)
    http.expect(admin.request(f'/admin/users/{uid}/save', dict(row, password='ReplacementPassword!2026')), 303,
                'admin can reset imported account password')
    account.request('/login')
    http.expect(account.request('/login', {'email': row['email'], 'password': 'ReplacementPassword!2026'}), 303,
                'imported account can log in after password reset')
    http.expect(admin.request(f'/admin/users/{uid}/delete', {'confirm_delete': '1'}), 303, 'test account removed')
print(f'All {http.checks} CSV import and login checks passed.')

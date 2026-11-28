"""Course deletion HTTP checks against the isolated compose.test.yaml app."""
from urllib.request import Request, build_opener, HTTPCookieProcessor, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlencode
from http.cookiejar import CookieJar
import re
import secrets

BASE = 'http://localhost:8090'
checks = 0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()), NoRedirect())
        self.csrf = ''

    def request(self, path, data=None, token=True):
        if data is not None:
            data = dict(data)
            if token:
                data['_csrf'] = self.csrf
            data = urlencode(data).encode()
        try:
            response = self.opener.open(Request(BASE + path, data=data), timeout=15)
        except HTTPError as error:
            response = error
        body = response.read().decode()
        match = re.search(r'name="csrf-token" content="([^"]+)"', body)
        if match:
            self.csrf = match[1]
        return response.code, body, response.headers

    def login(self, email):
        self.request('/login')
        expect(self.request('/login', {'email': email, 'password': 'TestOnlyPassword!2026'}), 303, 'login')
        self.request('/dashboard')


def check(ok, label):
    global checks
    assert ok, label
    checks += 1
    print('PASS', label)


def expect(response, status, label):
    check(response[0] == status, f'{label}: expected {status}, got {response[0]}')


def run():
    teacher, other, admin, student, guest = [Client() for _ in range(5)]
    teacher.login('teacher@example.invalid')
    other.login('otherteacher@example.invalid')
    admin.login('admin@example.invalid')
    student.request('/register')
    expect(student.request('/register', {'name': 'Delete test student', 'email': secrets.token_hex(8) + '@example.invalid', 'password': 'TestOnlyPassword!2026', 'level': 'public'}), 303, 'register student')
    student.request('/dashboard')
    guest.request('/login')
    for deleter, status in [(teacher, 'draft'), (admin, 'published'), (teacher, 'archived')]:
        response = teacher.request('/teach/courses', {'title': 'Delete <script>test</script>', 'code': 'DEL', 'description': 'Test', 'category': 'ทดสอบระบบ', 'level': 'all', 'hours': 3, 'color': 'teal'})
        expect(response, 303, 'create course')
        cid = int(re.search(r'/teach/(\d+)', response[2]['Location'])[1])
        if status != 'draft':
            expect(teacher.request(f'/teach/{cid}/lessons', {'kind': 'article', 'title': 'Lesson', 'body': 'Test'}), 303, 'add lesson')
            expect(teacher.request(f'/teach/{cid}/status', {'status': status}), 303, 'set status')
        path = f'/teach/{cid}/delete'
        for client, expected in [(guest, 303), (other, 403), (student, 403)]:
            expect(client.request(path), expected, 'confirmation access restricted')
            expect(client.request(path, {'confirm_delete': '1'}), expected, 'deletion access restricted')
        page = deleter.request(path)
        expect(page, 200, 'confirmation page renders')
        check('&lt;script&gt;' in page[1] and '<script>test</script>' not in page[1], 'course name escaped')
        check('ใบประกาศ' in page[1] and 'name="confirm_delete"' in page[1], 'confirmation explains consequences')
        expect(deleter.request(path, {'confirm_delete': '1'}, token=False), 403, 'CSRF required')
        expect(deleter.request(path, {}), 422, 'explicit confirmation required')
        expect(teacher.request(f'/teach/{cid}'), 200, 'GET and rejected requests preserve course')
        check(path in teacher.request('/teach')[1], 'list contains deletion link')
        check(path in teacher.request(f'/teach/{cid}')[1], 'editor contains deletion link')
        response = deleter.request(path, {'confirm_delete': '1'})
        expect(response, 303, f'{deleter is admin and "admin" or "owner"} deletes {status} course')
        check(response[2]['Location'] == '/teach', 'redirect to course list')
        expect(teacher.request(f'/teach/{cid}'), 404, 'deleted course unavailable')
        expect(deleter.request(path, {'confirm_delete': '1'}), 404, 'repeated deletion returns 404')
        check(path not in teacher.request('/teach')[1], 'deleted course removed from list')
    print(f'All {checks} course deletion HTTP checks passed.')


if __name__ == '__main__':
    run()

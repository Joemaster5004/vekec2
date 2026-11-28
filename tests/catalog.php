<?php
declare(strict_types=1);
require dirname(__DIR__) . '/app/bootstrap.php';
use App\{Catalog,DB};
use function App\env;

if (PHP_SAPI !== 'cli' || env('APP_ENV') !== 'test' || env('DB_DATABASE') !== 'vekec_test') {
    fwrite(STDERR, "Isolated test environment required.\n");
    exit(1);
}

$checks = 0;
$check = static function (bool $condition, string $label) use (&$checks): void {
    if (!$condition) throw new RuntimeException($label);
    $checks++;
    echo "PASS $label\n";
};
$ids = static fn(array $rows): array => array_map(static fn(array $row): int => (int)$row['id'], $rows);
$db = DB::connection();
$db->begin_transaction();
try {
    // Existing test courses are hidden only in this transaction; the final rollback restores them.
    DB::run("UPDATE courses SET status='draft' WHERE status='published'");
    $check(Catalog::featured() === ['latestCourses' => [], 'popularCourses' => []], 'empty published catalog returns two empty lists');

    $suffix = bin2hex(random_bytes(6));
    $teacherName = 'Catalog teacher ' . $suffix;
    DB::run("INSERT INTO users(name,email,role) VALUES(?,?,'teacher')", [$teacherName, 'catalog-teacher-' . $suffix . '@example.invalid']);
    $teacherId = DB::id();
    $category = 'Catalog category ' . $suffix;
    DB::run('INSERT INTO categories(name) VALUES(?)', [$category]);
    $course = static function (string $code, string $date, string $status = 'published') use ($teacherId, $category, $suffix): int {
        DB::run('INSERT INTO courses(teacher_id,title,code,description,category,status,created_at) VALUES(?,?,?,?,?,?,?)',
            [$teacherId, 'Catalog course ' . $code, 'CAT-' . $suffix . '-' . $code, 'Catalog test course', $category, $status, $date]);
        return DB::id();
    };
    $a = $course('A', '2030-01-01 10:00:00');
    $b = $course('B', '2030-01-02 10:00:00');
    foreach ([[$a,1],[$a,2],[$b,1]] as [$courseId,$position]) {
        DB::run("INSERT INTO lessons(course_id,title,kind,position) VALUES(?,?,'article',?)", [$courseId, 'Catalog lesson ' . $position, $position]);
    }
    $featured = Catalog::featured();
    $check($ids($featured['latestCourses']) === [$b,$a] && $ids($featured['popularCourses']) === [$b,$a], 'fewer than three published courses remain visible in both lists');
    $check(array_map(static fn(array $row): int => (int)$row['enrollment_count'], $featured['popularCourses']) === [0,0], 'popular courses include zero-enrollment courses');
    $check($featured['latestCourses'][0]['teacher_name'] === $teacherName && (int)$featured['latestCourses'][0]['lesson_count'] === 1 && (int)$featured['popularCourses'][1]['lesson_count'] === 2, 'featured rows provide teacher names and correct lesson counts');

    $c = $course('C', '2030-01-03 10:00:00');
    $d = $course('D', '2030-01-03 10:00:00');
    $draft = $course('DRAFT', '2031-01-01 10:00:00', 'draft');
    $archived = $course('ARCHIVED', '2031-01-02 10:00:00', 'archived');
    $students = [];
    for ($i = 0; $i < 5; $i++) {
        DB::run("INSERT INTO users(name,email,role) VALUES(?,?,'student')", ['Catalog student ' . $i, 'catalog-student-' . $suffix . '-' . $i . '@example.invalid']);
        $students[] = DB::id();
    }
    foreach ([$a=>4,$b=>2,$c=>2,$d=>2,$draft=>5,$archived=>5] as $courseId => $count) {
        foreach (array_slice($students, 0, $count) as $studentId) DB::run('INSERT INTO enrollments(user_id,course_id) VALUES(?,?)', [$studentId,$courseId]);
        if ($courseId === $a) {
            $mixed = Catalog::featured()['popularCourses'];
            $check($ids($mixed) === [$a,$d,$c] && (int)$mixed[1]['enrollment_count'] === 0 && (int)$mixed[2]['enrollment_count'] === 0, 'popular list fills remaining places with zero-enrollment published courses');
        }
    }
    $featured = Catalog::featured();
    $check(count($featured['latestCourses']) === 3 && count($featured['popularCourses']) === 3, 'featured lists contain at most three published courses');
    $check($ids($featured['latestCourses']) === [$d,$c,$b], 'latest courses sort by creation time then descending id');
    $check($ids($featured['popularCourses']) === [$a,$d,$c], 'popular courses sort by enrollment count with creation-time and id tie breaks');
    $check(array_map(static fn(array $row): int => (int)$row['enrollment_count'], $featured['popularCourses']) === [4,2,2], 'popular enrollment totals are accurate without lesson-join multiplication');
    $check(!array_intersect([$draft,$archived], array_merge($ids($featured['latestCourses']), $ids($featured['popularCourses']))), 'newer draft and archived courses with more enrollments are excluded');
    $check(count(array_filter(array_merge($featured['latestCourses'],$featured['popularCourses']), static fn(array $row): bool => $row['status'] !== 'published')) === 0, 'every featured course is published');

    DB::run('INSERT IGNORE INTO enrollments(user_id,course_id) VALUES(?,?)', [$students[0],$a]);
    $check((int)Catalog::featured()['popularCourses'][0]['enrollment_count'] === 4, 'duplicate enrollment attempts do not inflate popularity');
    DB::run('INSERT INTO enrollments(user_id,course_id) VALUES(?,?)', [$students[4],$a]);
    $updated = Catalog::featured();
    $check($ids($updated['latestCourses']) === $ids($featured['latestCourses']) && (int)$updated['popularCourses'][0]['enrollment_count'] === 5, 'new enrollments update popularity without changing latest-course order');
    foreach ([$a,$a,$d] as $index=>$courseId) {
        DB::run('INSERT INTO certificates(user_id,course_id,code,recipient_name,course_title,hours,institution,signatory) VALUES(?,?,?,?,?,1,?,?)',[$students[$index],$courseId,bin2hex(random_bytes(16)),'Test recipient','Test course','Test institution','Test signatory']);
    }
    $featured=Catalog::featured();
    $popular=$featured['popularCourses'][0];
    $check((int)$popular['enrollment_count']===5 && (int)$popular['certificate_count']===2 && (int)$popular['lesson_count']===2,'card totals are not multiplied by multiple enrollments, certificates or lessons');
    $check((int)$featured['latestCourses'][0]['enrollment_count']===2 && (int)$featured['latestCourses'][0]['certificate_count']===1,'latest cards contain enrollment and certificate counts');
    $check((int)$featured['latestCourses'][1]['certificate_count']===0 && (int)$popular['view_count']===0,'missing certificates and visit counters default to zero');
    $session=$_SESSION??[];
    $_SESSION['course_visits']=[];
    Catalog::visit(['id'=>$a,'status'=>'published']);
    Catalog::visit(['id'=>$a,'status'=>'published']);
    $check((int)Catalog::featured()['popularCourses'][0]['view_count']===1,'refresh in same session counts only one visit');
    $_SESSION['course_visits']=[];
    Catalog::visit(['id'=>$a,'status'=>'published']);
    $check((int)Catalog::featured()['popularCourses'][0]['view_count']===2,'new session adds one visit');
    Catalog::visit(['id'=>$draft,'status'=>'draft']);
    $check(!DB::one('SELECT setting_key FROM settings WHERE setting_key=?',['course_visit_count_'.$draft]),'draft previews do not count visits');
    $_SESSION=$session;
} finally {
    $db->rollback();
}
echo "All $checks catalog checks passed; fixtures rolled back.\n";

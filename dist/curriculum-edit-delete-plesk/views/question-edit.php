<?php
use function App\e;
$title='แก้ไขข้อสอบ';$richEditor=true;
require __DIR__.'/layout-top.php';
?>
<div class="breadcrumb"><a href="/teach/<?= $lesson['course_id'] ?>">จัดการรายวิชา</a><?= icon('chevron') ?><a href="/teach/quizzes/<?= $lesson['id'] ?>">คลังข้อสอบ</a><?= icon('chevron') ?><span>แก้ไขข้อสอบ</span></div>
<div class="page-heading"><div><h1>แก้ไขข้อสอบ</h1><p><?= e($lesson['title']) ?></p></div></div>
<section class="panel"><?php require __DIR__.'/question-form.php'; ?></section>
<?php require __DIR__.'/layout-bottom.php'; ?>

<?php
use function App\e;
$title='แก้ไขกิจกรรม';$richEditor=true;$lessonToEdit=$lesson;
require __DIR__.'/layout-top.php';
?>
<div class="breadcrumb"><a href="/teach/<?= $course['id'] ?>#curriculum">จัดการรายวิชา</a><?= icon('chevron') ?><span>แก้ไขกิจกรรม</span></div>
<div class="page-heading"><div><h1>แก้ไขกิจกรรม</h1><p><?= e($course['title']) ?> · <?= e($lesson['title']) ?></p></div></div>
<section class="panel"><?php require __DIR__.'/lesson-form.php'; ?></section>
<?php require __DIR__.'/layout-bottom.php'; ?>

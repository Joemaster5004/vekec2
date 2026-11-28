<?php
use App\DB;
use function App\{e,csrfField};
$title='ลบรายวิชา';
require __DIR__.'/layout-top.php';
$counts=DB::one('SELECT (SELECT COUNT(*) FROM lessons WHERE course_id=?) AS lessons,(SELECT COUNT(*) FROM enrollments WHERE course_id=?) AS students,(SELECT COUNT(*) FROM certificates WHERE course_id=?) AS certificates',[$course['id'],$course['id'],$course['id']]);
?>
<div class="breadcrumb"><a href="/teach">จัดการรายวิชา</a><?= icon('chevron') ?><span>ลบรายวิชา</span></div>
<div class="page-heading"><div><h1>ลบรายวิชา</h1><p>ตรวจสอบรายวิชาและข้อมูลที่เกี่ยวข้องก่อนยืนยันการลบ</p></div></div>
<section class="panel member-form-panel">
    <h2><?= e($course['title']) ?></h2><p><?= e($course['code']) ?></p>
    <div class="info-row"><span>บทเรียนและกิจกรรม</span><strong><?= (int)$counts['lessons'] ?> รายการ</strong></div>
    <div class="info-row"><span>ผู้เรียนที่ลงทะเบียน</span><strong><?= (int)$counts['students'] ?> คน</strong></div>
    <div class="info-row"><span>ใบประกาศนียบัตรที่ออกแล้ว</span><strong><?= (int)$counts['certificates'] ?> ฉบับ</strong></div>
    <p class="member-error">การลบนี้เป็นการลบถาวร ไม่สามารถกู้คืนได้ บทเรียน ข้อสอบ งานที่ส่ง ผลสอบ ประวัติการเรียน ใบประกาศนียบัตร และข้อมูล AI ของรายวิชาจะถูกลบด้วย ใบประกาศที่ออกแล้วจะไม่สามารถตรวจสอบผ่านระบบได้อีก</p>
    <p class="form-hint">หากต้องการหยุดรับผู้เรียนโดยเก็บประวัติไว้ ให้เปลี่ยนสถานะรายวิชาเป็นปิดรับสมัครในหน้าแก้ไขรายวิชา</p>
    <form method="post" action="/teach/<?= (int)$course['id'] ?>/delete" class="form-stack">
        <?= csrfField() ?>
        <label class="check-label"><input type="checkbox" name="confirm_delete" value="1" required>ยืนยันลบรายวิชา <?= e($course['title']) ?> และข้อมูลที่เกี่ยวข้องทั้งหมด</label>
        <div class="button-row"><button class="button danger">ยืนยันลบรายวิชา</button><a class="button outline" href="/teach/<?= (int)$course['id'] ?>">ยกเลิก</a></div>
    </form>
</section>
<?php require __DIR__.'/layout-bottom.php'; ?>

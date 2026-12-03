<?php
use function App\{e,csrfField};
$title='ข้อมูลผู้รับเกียรติบัตร';
require __DIR__.'/layout-top.php';
$values=$values??[];
?>
<div class="breadcrumb"><a href="/courses/<?= (int)$course['id'] ?>"><?= e($course['title']) ?></a><?= icon('chevron') ?><span>รับเกียรติบัตร</span></div>
<section class="panel">
<h1>กรอกข้อมูลเพื่อรับเกียรติบัตร</h1>
<p>คุณผ่านเกณฑ์หลักสูตร <?= e($course['title']) ?> แล้ว กรุณากรอกข้อมูลให้ครบก่อนดาวน์โหลดเกียรติบัตร</p>
<?php if(!empty($error)): ?><p class="notice" role="alert"><?= e($error) ?></p><?php endif; ?>
<form method="post" action="/courses/<?= (int)$course['id'] ?>/certificate" class="form-stack">
<?= csrfField() ?>
<label>ชื่อ–นามสกุล<input name="name" value="<?= e($certificate['recipient_name']??$user['name']) ?>" autocomplete="name" readonly aria-describedby="recipient-name-hint"></label>
<p id="recipient-name-hint" class="form-hint">ชื่อผู้รับเกียรติบัตรอ้างอิงจากบัญชีผู้เรียน ไม่สามารถเปลี่ยนเป็นชื่อผู้อื่นในแบบฟอร์มนี้ได้</p>
<label>สถานศึกษาที่ศึกษาอยู่<input name="school" maxlength="240" value="<?= e($values['school']??'') ?>" required></label>
<label>ระดับชั้น<input name="grade" maxlength="100" placeholder="เช่น ม.3 หรือ ม.6" value="<?= e($values['grade']??'') ?>" required></label>
<label>เบอร์โทรศัพท์<input type="tel" name="phone" maxlength="40" autocomplete="tel" value="<?= e($values['phone']??'') ?>" required></label>
<label>อีเมล<input type="email" name="email" maxlength="190" autocomplete="email" value="<?= e($values['email']??$user['email']) ?>" required></label>
<label class="check-label"><input type="checkbox" name="consent" value="1" required <?= ($values['consent']??'')==='1'?'checked':'' ?>>ยินยอมให้วิทยาลัยจัดเก็บข้อมูลนี้เพื่อออกเกียรติบัตร โดยชื่อจะปรากฏบนเกียรติบัตรที่แชร์ได้</label>
<button class="button"><?= icon('award') ?>บันทึกข้อมูลและรับเกียรติบัตร</button>
</form>
</section>
<?php require __DIR__.'/layout-bottom.php'; ?>

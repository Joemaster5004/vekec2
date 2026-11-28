<?php
declare(strict_types=1);
require dirname(__DIR__).'/app/bootstrap.php';
use App\{DB,HttpError,Learning};
use function App\env;
if(PHP_SAPI!=='cli'||env('APP_ENV')!=='test'||env('DB_DATABASE')!=='vekec_test')exit(1);
$checks=0;
$check=static function(bool $ok,string $label)use(&$checks):void{
    if(!$ok)throw new RuntimeException($label);
    $checks++;echo "PASS $label\n";
};
$reject=static function(callable $fn,int $status,string $label)use($check):void{
    try{$fn();}catch(HttpError $e){$check($e->getCode()===$status,$label);return;}
    throw new RuntimeException($label.' was allowed');
};
$teacher=(int)DB::one("SELECT id FROM users WHERE email='teacher@example.invalid'")['id'];
$other=(int)DB::one("SELECT id FROM users WHERE email='otherteacher@example.invalid'")['id'];
$admin=(int)DB::one("SELECT id FROM users WHERE email='admin@example.invalid'")['id'];
// Roll back fixture changes even if an assertion fails.
$rollback=new RuntimeException('Rollback test fixtures');
try{DB::transaction(function()use($teacher,$other,$admin,$check,$reject,$rollback){
    DB::run("INSERT INTO users(name) VALUES('Course deletion learner')");$student=DB::id();
    DB::run("INSERT INTO courses(teacher_id,title,code,description,category) VALUES(?,'Keep course','KEEP','Test','ทดสอบระบบ')",[$other]);$keepCid=DB::id();
    DB::run("INSERT INTO lessons(course_id,title,kind,position) VALUES(?,'Keep lesson','article',1)",[$keepCid]);$keepLid=DB::id();
    DB::run('INSERT INTO enrollments(user_id,course_id) VALUES(?,?)',[$student,$keepCid]);
    DB::run("INSERT INTO courses(teacher_id,title,code,description,category,status) VALUES(?,'Deletion test','DEL','Test','ทดสอบระบบ','published')",[$teacher]);$cid=DB::id();
    DB::run("INSERT INTO lessons(course_id,title,kind,position) VALUES(?,'Quiz','quiz',1)",[$cid]);$lid=DB::id();
    DB::run("INSERT INTO questions(lesson_id,prompt,options,answer) VALUES(?,'Question',JSON_ARRAY('a','b','c','d'),0)",[$lid]);
    DB::run('INSERT INTO enrollments(user_id,course_id) VALUES(?,?)',[$student,$cid]);
    DB::run('INSERT INTO progress(user_id,lesson_id,completed_at) VALUES(?,?,NOW())',[$student,$lid]);
    DB::run('INSERT INTO attempts(user_id,lesson_id) VALUES(?,?)',[$student,$lid]);
    DB::run("INSERT INTO submissions(user_id,lesson_id,body) VALUES(?,?,'Answer')",[$student,$lid]);
    DB::run("INSERT INTO certificates(user_id,course_id,code,recipient_name,course_title,hours,institution,signatory) VALUES(?,?,?,'Learner','Deletion test',3,'School','Director')",[$student,$cid,bin2hex(random_bytes(16))]);
    DB::run("INSERT INTO editor_images(path,course_id,uploaded_by) VALUES(?,?,?)",[str_repeat('a',40).'.png',$cid,$teacher]);
    DB::run("INSERT INTO editor_image_uses(path,lesson_id,context) VALUES(?,?,'body')",[str_repeat('a',40).'.png',$lid]);
    DB::run("INSERT INTO ai_billing(course_id,bindings,accepted_by,accepted_at) VALUES(?,JSON_ARRAY(),?,NOW())",[$cid,$teacher]);
    $reservation=bin2hex(random_bytes(16));
    DB::run("INSERT INTO ai_usage_reservations(id,operation_key,course_id,actor_id,billing_owner_id,capability,binding_revision,payer,provider,model,period,day_key,reserved_micros,status) VALUES(?,'delete-test',?,?,?,'text',1,'teacher','mock','mock','2026-11','2026-11-28',100,'reserved')",[$reservation,$cid,$teacher,$teacher]);
    DB::run("INSERT INTO ai_drafts(actor_id,course_id,operation_key,request_hash,status) VALUES(?,?,'delete-test',?,'processing')",[$teacher,$cid,str_repeat('b',64)]);
    $_POST=['confirm_delete'=>'1'];
    foreach([$other,$student] as $uid){$_SESSION['user_id']=$uid;$reject(fn()=>Learning::deleteCourse($cid),403,'non-owner or student cannot delete');}
    $_SESSION['user_id']=$teacher;
    $_POST=[];$reject(fn()=>Learning::deleteCourse($cid),422,'explicit confirmation required');
    $_POST=['confirm_delete'=>'1'];$reject(fn()=>Learning::deleteCourse($cid),409,'active AI reservation prevents deletion');
    DB::run("UPDATE ai_usage_reservations SET status='settled' WHERE id=?",[$reservation]);
    $reject(fn()=>Learning::deleteCourse($cid),409,'processing AI draft prevents deletion');
    DB::run("UPDATE ai_drafts SET status='completed' WHERE course_id=?",[$cid]);
    Learning::deleteCourse($cid);
    foreach(['courses'=>'id','lessons'=>'course_id','enrollments'=>'course_id','certificates'=>'course_id','editor_images'=>'course_id','ai_billing'=>'course_id','ai_usage_reservations'=>'course_id','ai_drafts'=>'course_id'] as $table=>$key)
        $check(!DB::one("SELECT 1 FROM $table WHERE $key=?",[$cid]),$table.' removed');
    foreach(['questions','progress','attempts','submissions','editor_image_uses'] as $table)
        $check(!DB::one("SELECT 1 FROM $table WHERE lesson_id=?",[$lid]),$table.' removed');
    $check((bool)DB::one("SELECT id FROM audit_logs WHERE action='course.deleted' AND resource=? AND user_id=?",[(string)$cid,$teacher]),'deletion audited');
    $check((bool)DB::one('SELECT id FROM users WHERE id=?',[$student]),'learner account preserved');
    $check((bool)DB::one('SELECT id FROM courses WHERE id=?',[$keepCid])
        &&(bool)DB::one('SELECT id FROM lessons WHERE id=?',[$keepLid])
        &&(bool)DB::one('SELECT id FROM enrollments WHERE user_id=? AND course_id=?',[$student,$keepCid]),'unrelated course and enrollment preserved');
    $reject(fn()=>Learning::deleteCourse($cid),404,'missing course returns 404');
    DB::run("INSERT INTO courses(teacher_id,title,code,description,category) VALUES(?,'Admin deletion','DEL','Test','ทดสอบระบบ')",[$other]);$otherCid=DB::id();
    $_SESSION['user_id']=$admin;Learning::deleteCourse($otherCid);
    $check(!DB::one('SELECT id FROM courses WHERE id=?',[$otherCid]),'admin deletes another teacher course');
    throw $rollback;
});}catch(RuntimeException $e){if($e!==$rollback)throw $e;}
echo "All $checks course deletion checks passed.\n";

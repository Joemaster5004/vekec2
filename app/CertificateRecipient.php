<?php
declare(strict_types=1);
namespace App;

final class CertificateRecipient {
    public static function input(): array {
        $school=input('school',960);$grade=input('grade',400);$phone=input('phone',40);$email=strtolower(input('email',190));
        foreach([[$school,240],[$grade,100]] as [$text,$max])if(preg_match_all('/./us',$text)>$max)abort(422,'ข้อความยาวเกินกำหนด');
        if(!filter_var($email,FILTER_VALIDATE_EMAIL)||!preg_match('/^\+?[0-9 ()-]{8,40}$/',$phone)||strlen(preg_replace('/\D/','',$phone))<8)abort(422,'กรุณาตรวจสอบอีเมลและเบอร์โทรศัพท์');
        if(input('consent',1)!=='1')abort(422,'กรุณายินยอมให้จัดเก็บข้อมูลเพื่อออกเกียรติบัตร');
        return [$school,$grade,$phone,$email];
    }
}

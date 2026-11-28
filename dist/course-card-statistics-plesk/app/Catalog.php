<?php
declare(strict_types=1);
namespace App;

final class Catalog {
    // Independent counts avoid multiplying totals when a course has several lessons or certificates.
    public static function metricsSql(): string {
        return "(SELECT COUNT(*) FROM lessons l WHERE l.course_id=c.id) AS lesson_count,
            (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id) AS enrollment_count,
            (SELECT COUNT(*) FROM certificates cert WHERE cert.course_id=c.id) AS certificate_count,
            COALESCE((SELECT CAST(s.setting_value AS UNSIGNED) FROM settings s WHERE s.setting_key=CONCAT('course_visit_count_',c.id)),0) AS view_count";
    }
    public static function featured(): array {
        $select="SELECT c.*,u.name AS teacher_name,".self::metricsSql()."
            FROM courses c JOIN users u ON u.id=c.teacher_id WHERE c.status='published'";
        $latestCourses=DB::all($select.' ORDER BY c.created_at DESC,c.id DESC LIMIT 3');
        $popularCourses=DB::all($select.' ORDER BY enrollment_count DESC,c.created_at DESC,c.id DESC LIMIT 3');
        return ['latestCourses'=>$latestCourses,'popularCourses'=>$popularCourses];
    }
    public static function visit(array $course): void {
        $id=(int)$course['id'];
        if($course['status']!=='published'||!empty($_SESSION['course_visits'][$id]))return;
        // Count the public detail page once per course/browser session, without storing IPs.
        DB::run("INSERT INTO settings(setting_key,setting_value) VALUES(?, '1')
            ON DUPLICATE KEY UPDATE setting_value=CAST(setting_value AS UNSIGNED)+1",['course_visit_count_'.$id]);
        $_SESSION['course_visits'][$id]=true;
    }
}

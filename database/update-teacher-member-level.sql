-- Apply to the existing LMS database before uploading the updated PHP files.
-- Appending the ENUM value preserves existing education levels.
ALTER TABLE users MODIFY COLUMN level ENUM('voc1','voc2','public','teacher') NOT NULL DEFAULT 'public';
INSERT IGNORE INTO schema_migrations(version) VALUES('012_teacher_member_level');

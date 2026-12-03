-- LMS course certificate recipient details (migration 013).
-- Import into the existing LMS database before uploading the PHP update.
-- Safe to import again. Existing certificates and their details are preserved.
-- This is a schema update, not a full database backup.

SET @lms_recipient_sql = IF(
    EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='certificates' AND COLUMN_NAME='school'),
    'SELECT 1',
    'ALTER TABLE certificates ADD COLUMN school VARCHAR(240) NULL'
);
PREPARE lms_recipient_stmt FROM @lms_recipient_sql;
EXECUTE lms_recipient_stmt;
DEALLOCATE PREPARE lms_recipient_stmt;

SET @lms_recipient_sql = IF(
    EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='certificates' AND COLUMN_NAME='grade'),
    'SELECT 1',
    'ALTER TABLE certificates ADD COLUMN grade VARCHAR(100) NULL'
);
PREPARE lms_recipient_stmt FROM @lms_recipient_sql;
EXECUTE lms_recipient_stmt;
DEALLOCATE PREPARE lms_recipient_stmt;

SET @lms_recipient_sql = IF(
    EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='certificates' AND COLUMN_NAME='phone'),
    'SELECT 1',
    'ALTER TABLE certificates ADD COLUMN phone VARCHAR(40) NULL'
);
PREPARE lms_recipient_stmt FROM @lms_recipient_sql;
EXECUTE lms_recipient_stmt;
DEALLOCATE PREPARE lms_recipient_stmt;

SET @lms_recipient_sql = IF(
    EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='certificates' AND COLUMN_NAME='email'),
    'SELECT 1',
    'ALTER TABLE certificates ADD COLUMN email VARCHAR(190) NULL'
);
PREPARE lms_recipient_stmt FROM @lms_recipient_sql;
EXECUTE lms_recipient_stmt;
DEALLOCATE PREPARE lms_recipient_stmt;

SET @lms_recipient_sql = IF(
    EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='certificates' AND COLUMN_NAME='recipient_details_at'),
    'SELECT 1',
    'ALTER TABLE certificates ADD COLUMN recipient_details_at DATETIME NULL'
);
PREPARE lms_recipient_stmt FROM @lms_recipient_sql;
EXECUTE lms_recipient_stmt;
DEALLOCATE PREPARE lms_recipient_stmt;

INSERT IGNORE INTO schema_migrations(version) VALUES('013_course_certificate_recipients');

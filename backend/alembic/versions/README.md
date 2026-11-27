# Alembic Database Migration Revisions

## Overview
The `backend/alembic/versions` package contains sequential database schema migration scripts for AI-OS. Each migration script encapsulates reversible schema transitions—creating tables, adding columns, establishing foreign key constraints, and managing database indexes to support new platform capabilities.

## Interface
- **Migration `3c54831bebab`**: Adds `phone` column to `students` table [3c54831bebab_add_phone_to_students.py:upgrade, downgrade]
- **Migration `f2ffb28c05c0`**: Replaces cohort model with department, section, and academic batch years on `students` [f2ffb28c05c0_replace_cohort_with_dept_section_batch.py:upgrade, downgrade]
- **Migration `839dde5f3fe7`**: Adds teacher foreign key (`created_by`) and department targeting to quizzes [839dde5f3fe7_quiz_teacher_fk_and_assigned_dept.py:upgrade, downgrade]
- **Migration `a1b2c3d4e5f6`**: Creates peer collaboration tables (`peer_requests`, `conversations`, `chat_messages`) [a1b2c3d4e5f6_peer_requests_and_conversations.py:upgrade, downgrade]
- **Migration `b1c2d3e4f5a6`**: Creates `peer_blocks` table for student mutual exclusion [b1c2d3e4f5a6_add_peer_blocks.py:upgrade, downgrade]
- **Migration `c1d2e3f4a5b6`**: Creates student `attendance` tracking table with composite uniqueness [c1d2e3f4a5b6_add_attendance_table.py:upgrade, downgrade]
- **Migration `d2e3f4a5b6c1`**: Creates `student_competitions` table with proof file metadata [d2e3f4a5b6c1_add_student_competitions.py:upgrade, downgrade]
- **Migration `e3f4a5b6c1d2`**: Adds external `leetcode_id` profile handle to `students` [e3f4a5b6c1d2_add_leetcode_id_to_students.py:upgrade, downgrade]
- **Migration `f60439556b6b`**: Creates course `assignments` and `assignment_submissions` tables [f60439556b6b_add_assignments_and_submissions.py:upgrade, downgrade]
- **Migration `a8b9c0d1e2f3`**: Creates `study_resources` table for document search and storage [a8b9c0d1e2f3_add_study_resources_table.py:upgrade, downgrade]
- **Migration `b9c0d1e2f3a4`**: Creates `study_streaks` gamification table [b9c0d1e2f3a4_add_study_streaks_table.py:upgrade, downgrade]
- **Migration `c9d0e1f2a3b5`**: Creates CIS graph interaction and score tables (`cis_scores`, `forum_interactions`, `peer_chat_interactions`, `assignment_helps`) [c9d0e1f2a3b5_add_cis_tables.py:upgrade, downgrade]
- **Migration `aa11bb22cc33`**: Creates `student_notification_seen` read-tracking table [aa11bb22cc33_add_student_notification_seen.py:upgrade, downgrade]
- **Migration `bb22cc33dd44`**: Adds document attachment columns to `chat_messages` [bb22cc33dd44_add_chat_attachments.py:upgrade, downgrade]
- **Migration `cc33dd44ee55`**: Creates structured curriculum tables (`department_courses`, `department_course_units`) [cc33dd44ee55_add_department_courses_and_units.py:upgrade, downgrade]

## Invariants
- Linear revision dependency: each migration script links to an unambiguous predecessor via `down_revision`, rooted at `3c54831bebab` (`down_revision = None`)
- Idempotent and reversible operations: every revision exposes matched `upgrade()` and `downgrade()` functions using `alembic.op` primitives

## Side Effects
- DDL schema mutations: modifies relational schema via `CREATE TABLE`, `ALTER TABLE`, `ADD COLUMN`, and `DROP TABLE` on the connected MySQL database

## Verification
- Run: `pytest`

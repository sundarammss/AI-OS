# Pydantic Schemas & Data Contracts

## Overview
The `backend/app/schemas` package defines the domain data transfer objects (DTOs), request payloads, response models, and validation invariants across the AI-OS backend. It establishes type-safe contracts for academic entities, risk profiles, forum activities, quizzes, study resources, and collaborative interaction scores.

## Interface
- **Student Entities**: `StudentCreate`, `StudentOut`, `StudentUpdate` [__init__.py]
- **Teacher Entities**: `TeacherCreate`, `TeacherOut`, `TeacherUpdate` [__init__.py]
- **Courses & Curricula**: `CourseCreate`, `CourseOut`, `DepartmentCourseUnitOut`, `DepartmentCourseOut` [__init__.py]
- **Activity & Analytics**: `LMSActivityCreate`, `LMSActivityOut`, `ShapFeature`, `RiskProfileOut`, `WhatIfRequest`, `WhatIfResponse`, `CohortRiskRow`, `CourseDifficultyRow` [__init__.py]
- **Collaboration & Gamification**: `PeerMatch`, `PeerMatchResponse`, `DashboardSummary`, `StudyStreakOut`, `InterventionOut` [__init__.py]
- **Forums & Quizzes**: `ForumReplyCreate`, `ForumReplyOut`, `ForumPostCreate`, `ForumPostOut`, `ForumPostDetail`, `QuizOptionCreate`, `QuizOptionOut`, `QuizOptionOutWithAnswer`, `QuizQuestionCreate`, `QuizQuestionOut`, `QuizQuestionOutWithAnswer`, `QuizCreate`, `QuizOut`, `QuizDetail`, `QuizDetailWithAnswers`, `QuizSubmitAnswer`, `QuizSubmit`, `QuizAttemptOut` [__init__.py]
- **Resource Management**: `StudyResourceUploadOut`, `StudyResourceOut`, `StudyResourceSearchOut`, `YouTubeImportRequest`, `YouTubeVideoImportOut`, `YouTubeImportOut` [__init__.py]
- **CIS Models**: `CISCollaborator`, `CISScoreItem`, `CISStudentDetail`, `CISRefreshResponse` [cis.py]

## Invariants
- LeetCode identifier normalization: whitespace is stripped and empty strings convert to `None` [__init__.py:StudentCreate._strip_leetcode_id, StudentUpdate._strip_leetcode_id]
- Strict email address formatting: email fields enforce RFC compliance validated by `pydantic.EmailStr` [__init__.py:StudentCreate, StudentUpdate, TeacherCreate, TeacherUpdate]

## Side Effects
- None

## Verification
- Run: `pytest`

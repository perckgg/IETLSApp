-- MIGRATION: IELTS Reading Coach - Classroom Roles, Shared Article Assignments & RLS
-- Run in Supabase SQL Editor to enable Teacher/Student classroom features.

-- 1. Add role column to app_profiles (defaults to 'student')
ALTER TABLE IF EXISTS public.app_profiles
ADD COLUMN IF NOT EXISTS role text NOT NULL DEFAULT 'student'
CHECK (role IN ('student', 'teacher'));

-- 2. Shared/Assigned Articles table (teacher assigns an article to a student or entire class when student_id IS NULL)
CREATE TABLE IF NOT EXISTS public.article_assignments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id uuid NOT NULL REFERENCES public.articles(id) ON DELETE CASCADE,
    teacher_id uuid NOT NULL REFERENCES public.app_profiles(id) ON DELETE CASCADE,
    student_id uuid REFERENCES public.app_profiles(id) ON DELETE CASCADE,
    note text,
    created_at timestamptz DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_article_assignments_unique_target
    ON public.article_assignments (article_id, COALESCE(student_id, '00000000-0000-0000-0000-000000000000'::uuid));

CREATE INDEX IF NOT EXISTS idx_article_assignments_student
    ON public.article_assignments (student_id, created_at DESC);

-- 3. Enable Row Level Security (RLS) on user-scoped tables
ALTER TABLE public.app_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.articles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_vocabulary ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_article_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.article_assignments ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users manage own profile" ON public.app_profiles;
CREATE POLICY "Users manage own profile"
    ON public.app_profiles FOR ALL
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

DROP POLICY IF EXISTS "Users manage own articles or read assigned" ON public.articles;
CREATE POLICY "Users manage own articles or read assigned"
    ON public.articles FOR SELECT
    USING (
        auth.uid() = user_id
        OR EXISTS (
            SELECT 1 FROM public.article_assignments aa
            WHERE aa.article_id = articles.id
              AND (aa.student_id IS NULL OR aa.student_id = auth.uid())
        )
    );

DROP POLICY IF EXISTS "Users modify own articles" ON public.articles;
CREATE POLICY "Users modify own articles"
    ON public.articles FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own vocabulary" ON public.user_vocabulary;
CREATE POLICY "Users manage own vocabulary"
    ON public.user_vocabulary FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users manage own article progress" ON public.user_article_progress;
CREATE POLICY "Users manage own article progress"
    ON public.user_article_progress FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Teachers manage own assignments" ON public.article_assignments;
CREATE POLICY "Teachers manage own assignments"
    ON public.article_assignments FOR ALL
    USING (auth.uid() = teacher_id)
    WITH CHECK (auth.uid() = teacher_id);

DROP POLICY IF EXISTS "Students read assigned articles" ON public.article_assignments;
CREATE POLICY "Students read assigned articles"
    ON public.article_assignments FOR SELECT
    USING (student_id IS NULL OR auth.uid() = student_id);

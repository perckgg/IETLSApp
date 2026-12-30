-- MIGRATION: IELTS Reading Coach - Tích hợp Supabase Auth với public.app_profiles
-- Chạy đoạn mã này trong SQL Editor của Supabase để chuẩn bị cho chế độ multi-user.

-- 0. Đảm bảo tài khoản phát triển (dev placeholder) tồn tại trong auth.users để không vi phạm khóa ngoại
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM auth.users WHERE id = '00000000-0000-0000-0000-000000000000') THEN
    INSERT INTO auth.users (id, email, aud, role, raw_app_meta_data, raw_user_meta_data, created_at, updated_at)
    VALUES (
      '00000000-0000-0000-0000-000000000000',
      'dev-placeholder@ieltsapp.internal',
      'authenticated',
      'authenticated',
      '{"provider":"email","providers":["email"]}',
      '{"display_name":"Dev User"}',
      now(),
      now()
    );
  END IF;
END $$;

-- 1. Thêm khóa ngoại từ public.app_profiles trỏ sang auth.users của Supabase Auth
-- Lưu ý: Nếu có app_profiles cũ khác không có trong auth.users, bạn cần xóa hoặc di chuyển chúng trước.
ALTER TABLE IF EXISTS public.app_profiles
ADD CONSTRAINT app_profiles_id_fkey
FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE;

-- 2. Tạo Function tự động đồng bộ hóa thông tin khi người dùng đăng ký mới
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS trigger AS $$
BEGIN
  INSERT INTO public.app_profiles (id, display_name)
  VALUES (
    new.id,
    COALESCE(new.raw_user_meta_data->>'display_name', new.email, 'New Learner')
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN new;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- 3. Tạo Trigger kích hoạt function sau khi insert vào auth.users
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE PROCEDURE public.handle_new_user();

-- 4. Bật Row Level Security (RLS) để cô lập dữ liệu (Tùy chọn)
-- Mặc dù FastAPI sử dụng service_role và lọc bằng mệnh đề WHERE, bạn vẫn có thể bật RLS để bảo mật tối đa.
-- ALTER TABLE public.articles ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE public.user_vocabulary ENABLE ROW LEVEL SECURITY;

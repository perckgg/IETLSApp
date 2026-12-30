# Mẫu Email Xác Nhận và Đặt Lại Mật Khẩu (Supabase Email Templates)

Dưới đây là thiết kế mẫu Email chuẩn Responsive HTML (đã nhúng sẵn CSS inline để tương thích tốt nhất với Gmail, Outlook, Apple Mail). Bạn có thể copy trực tiếp các mẫu này vào cấu hình Email trong Supabase Dashboard.

---

## 1. Mẫu Email Xác Nhận Đăng Ký (Confirm Signup)
**Vị trí cấu hình**: Supabase Dashboard -> **Authentication** -> **Email Templates** -> Tab **Confirm signup**.
* **Subject**: 🌟 Kích hoạt tài khoản IELTS Reading Coach của bạn
* **Body (HTML)**:

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Kích hoạt tài khoản IELTS Reading Coach</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f4f7f5; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased;">
  <table border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color: #f4f7f5; padding: 40px 10px;">
    <tr>
      <td align="center">
        <!-- Card Container -->
        <table border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 500px; background-color: #ffffff; border: 1px solid #c7d8cf; border-radius: 12px; box-shadow: 0 4px 12px rgba(0, 98, 62, 0.05); overflow: hidden; border-collapse: separate;">
          
          <!-- Header Banner -->
          <tr>
            <td style="background-color: #00623e; padding: 30px 20px; text-align: center;">
              <span style="font-size: 28px; font-weight: 800; color: #ffffff; letter-spacing: -0.5px;">LinguistNews</span>
              <div style="font-size: 12px; color: #d9ebe2; margin-top: 5px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase;">IELTS Reading Coach</div>
            </td>
          </tr>

          <!-- Content Body -->
          <tr>
            <td style="padding: 40px 30px; background-color: #ffffff;">
              <h2 style="margin: 0 0 16px 0; font-size: 20px; font-weight: 700; color: #111827; line-height: 1.4;">
                Chào mừng bạn đến với hành trình chinh phục IELTS!
              </h2>
              <p style="margin: 0 0 24px 0; font-size: 15px; color: #4b5563; line-height: 1.6;">
                Cảm ơn bạn đã đăng ký tài khoản tại <strong>LinguistNews</strong>. Để bắt đầu lưu trữ từ vựng cá nhân, tạo các phiên luyện tập Flashcard và theo dõi lộ trình học tập hàng ngày, vui lòng kích hoạt tài khoản của bạn.
              </p>

              <!-- CTA Button -->
              <table border="0" cellpadding="0" cellspacing="0" width="100%" style="margin: 30px 0;">
                <tr>
                  <td align="center">
                    <a href="{{ .ConfirmationURL }}" target="_blank" style="display: inline-block; background-color: #00623e; color: #ffffff; font-size: 15px; font-weight: 600; text-decoration: none; padding: 14px 32px; border-radius: 6px; box-shadow: 0 4px 6px rgba(0, 98, 62, 0.15); transition: background-color 0.2s ease;">
                      Kích Hoạt Tài Khoản
                    </a>
                  </td>
                </tr>
              </table>

              <p style="margin: 24px 0 0 0; font-size: 14px; color: #6b7280; line-height: 1.5; text-align: center;">
                Liên kết này sẽ hết hạn sau 24 giờ.
              </p>
            </td>
          </tr>

          <!-- Divider -->
          <tr>
            <td style="padding: 0 30px;">
              <div style="border-top: 1px solid #e5e7eb;"></div>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding: 30px; background-color: #fafbfc; text-align: center;">
              <p style="margin: 0 0 8px 0; font-size: 12px; color: #9ca3af;">
                Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email này.
              </p>
              <p style="margin: 0; font-size: 11px; color: #9ca3af;">
                &copy; 2026 LinguistNews IELTS Coach. All rights reserved.
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
```

---

## 2. Mẫu Email Yêu Cầu Đặt Lại Mật Khẩu (Reset Password / Recovery)
**Vị trí cấu hình**: Supabase Dashboard -> **Authentication** -> **Email Templates** -> Tab **Reset password**.
* **Subject**: 🔑 Đặt lại mật khẩu tài khoản IELTS Reading Coach
* **Body (HTML)**:

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Đặt lại mật khẩu IELTS Reading Coach</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f4f7f5; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased;">
  <table border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color: #f4f7f5; padding: 40px 10px;">
    <tr>
      <td align="center">
        <!-- Card Container -->
        <table border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 500px; background-color: #ffffff; border: 1px solid #c7d8cf; border-radius: 12px; box-shadow: 0 4px 12px rgba(0, 98, 62, 0.05); overflow: hidden; border-collapse: separate;">
          
          <!-- Header Banner -->
          <tr>
            <td style="background-color: #00623e; padding: 30px 20px; text-align: center;">
              <span style="font-size: 28px; font-weight: 800; color: #ffffff; letter-spacing: -0.5px;">LinguistNews</span>
              <div style="font-size: 12px; color: #d9ebe2; margin-top: 5px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase;">IELTS Reading Coach</div>
            </td>
          </tr>

          <!-- Content Body -->
          <tr>
            <td style="padding: 40px 30px; background-color: #ffffff;">
              <h2 style="margin: 0 0 16px 0; font-size: 20px; font-weight: 700; color: #111827; line-height: 1.4;">
                Yêu cầu đặt lại mật khẩu
              </h2>
              <p style="margin: 0 0 24px 0; font-size: 15px; color: #4b5563; line-height: 1.6;">
                Chúng tôi nhận được yêu cầu khôi phục mật khẩu cho tài khoản của bạn tại <strong>LinguistNews</strong>. Vui lòng bấm vào nút bên dưới để tiến hành tạo mật khẩu mới.
              </p>

              <!-- CTA Button -->
              <table border="0" cellpadding="0" cellspacing="0" width="100%" style="margin: 30px 0;">
                <tr>
                  <td align="center">
                    <a href="{{ .ConfirmationURL }}" target="_blank" style="display: inline-block; background-color: #00623e; color: #ffffff; font-size: 15px; font-weight: 600; text-decoration: none; padding: 14px 32px; border-radius: 6px; box-shadow: 0 4px 6px rgba(0, 98, 62, 0.15); transition: background-color 0.2s ease;">
                      Đặt Lại Mật Khẩu
                    </a>
                  </td>
                </tr>
              </table>

              <p style="margin: 24px 0 0 0; font-size: 14px; color: #6b7280; line-height: 1.5; text-align: center;">
                Nếu bạn không gửi yêu cầu này, bạn có thể bỏ qua email này một cách an toàn. Mật khẩu cũ của bạn vẫn sẽ được giữ nguyên.
              </p>
            </td>
          </tr>

          <!-- Divider -->
          <tr>
            <td style="padding: 0 30px;">
              <div style="border-top: 1px solid #e5e7eb;"></div>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding: 30px; background-color: #fafbfc; text-align: center;">
              <p style="margin: 0 0 8px 0; font-size: 12px; color: #9ca3af;">
                Yêu cầu này được gửi tự động từ hệ thống LinguistNews.
              </p>
              <p style="margin: 0; font-size: 11px; color: #9ca3af;">
                &copy; 2026 LinguistNews IELTS Coach. All rights reserved.
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>

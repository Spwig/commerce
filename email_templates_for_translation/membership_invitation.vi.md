---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Bạn được mời tham gia {{ tier_name }} tại {{ store_name }}

## HTML Content
<mjml>
  <mj-head>
    <mj-attributes>
      <mj-all font-family="'Helvetica Neue', Helvetica, Arial, sans-serif" />
      <mj-text font-size="14px" color="#333333" line-height="20px" />
      <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px" />
    </mj-attributes>
  </mj-head>
  <mj-body background-color="{{ theme.color.background_secondary|default:'#f9fafb' }}">
    <mj-section background-color="{{ theme.color.primary|default:'#2563eb' }}" padding="30px 20px">
      <mj-column>
        <mj-text font-size="28px" font-weight="bold" color="#ffffff" align="center">
          Bạn được mời
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Tham gia {{ tier_name }} tại {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Xin chào {{ first_name|default:'bạn' }},</mj-text>
        <mj-text>
          {{ invited_by }} đã mời bạn trở thành thành viên {{ tier_name }} tại {{ store_name }}.
          Hãy chấp nhận lời mời để mở khóa các quyền lợi thành viên.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Chấp nhận lời mời" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Lời mời này hết hạn vào {{ expires_at }}. Nếu bạn không mong đợi email này, bạn có thể bỏ qua.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Bạn được mời tham gia {{ tier_name }} tại {{ store_name }}

Xin chào {{ first_name|default:'bạn' }},

{{ invited_by }} đã mời bạn trở thành thành viên {{ tier_name }} tại {{ store_name }}. Hãy chấp nhận lời mời để mở khóa các quyền lợi thành viên.

Chấp nhận lời mời của bạn: {{ accept_url }}

Lời mời này hết hạn vào {{ expires_at }}. Nếu bạn không mong đợi email này, bạn có thể bỏ qua.

Cần hỗ trợ? Liên hệ {{ support_email }}
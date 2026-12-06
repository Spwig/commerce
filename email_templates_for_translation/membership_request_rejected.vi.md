---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Cập nhật về yêu cầu thành viên {{ tier_name }} của bạn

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
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Xin chào {{ first_name }},</mj-text>
        <mj-text>
          Cảm ơn bạn đã quan tâm đến {{ tier_name }} tại {{ store_name }}. Hiện tại, chúng tôi không thể phê duyệt yêu cầu thành viên của bạn.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Cập nhật về yêu cầu thành viên {{ tier_name }} của bạn

Xin chào {{ first_name }},

Cảm ơn bạn đã quan tâm đến {{ tier_name }} tại {{ store_name }}. Hiện tại, chúng tôi không thể phê duyệt yêu cầu thành viên của bạn.

{{ review_note }}

Cần hỗ trợ? Liên hệ {{ support_email }}
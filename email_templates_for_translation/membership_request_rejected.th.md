---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
อัปเดตคำขอสมาชิก {{ tier_name }} ของคุณ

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
        <mj-text font-size="16px">สวัสดี {{ first_name }},</mj-text>
        <mj-text>
          ขอบคุณที่สนใจ {{ tier_name }} ที่ {{ store_name }}. เราไม่สามารถอนุมัติคำขอสมาชิกของคุณได้ในขณะนี้
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
อัปเดตคำขอสมาชิก {{ tier_name }} ของคุณ

สวัสดี {{ first_name }},

ขอบคุณที่สนใจ {{ tier_name }} ที่ {{ store_name }}. เราไม่สามารถอนุมัติคำขอสมาชิกของคุณได้ในขณะนี้

{{ review_note }}

ต้องการความช่วยเหลือ? ติดต่อ {{ support_email }}
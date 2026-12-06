---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
คุณได้รับคำเชิญให้เข้าร่วม {{ tier_name }} ที่ {{ store_name }}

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
          คุณได้รับคำเชิญ
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          เข้าร่วม {{ tier_name }} ที่ {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">สวัสดี {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} ได้เชิญคุณให้เป็นสมาชิก {{ tier_name }} ที่ {{ store_name }}
          รับคำเชิญของคุณเพื่อเปิดใช้งานสิทธิประโยชน์ของสมาชิก
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="รับคำเชิญ" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          คำเชิญนี้หมดอายุในวันที่ {{ expires_at }} หากคุณไม่ได้รับคำเชิญนี้ คุณสามารถข้ามอีเมลนี้ได้
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
คุณได้รับคำเชิญให้เข้าร่วม {{ tier_name }} ที่ {{ store_name }}

Hi {{ first_name|default:'there' }},

{{ invited_by }} ได้เชิญคุณให้เป็นสมาชิก {{ tier_name }} ที่ {{ store_name }} รับคำเชิญของคุณเพื่อเปิดใช้งานสิทธิประโยชน์ของสมาชิก

รับคำเชิญของคุณ: {{ accept_url }}

คำเชิญนี้หมดอายุในวันที่ {{ expires_at }} หากคุณไม่ได้รับคำเชิญนี้ คุณสามารถข้ามอีเมลนี้ได้

ต้องการความช่วยเหลือหรือไม่? ติดต่อ {{ support_email }}

จำไว้: ให้รักษาโครงสร้าง Django template ({{ }}, {% %}), แท็ก MJML ทั้งหมด (<mj-*>), คุณสมบัติ HTML และอีโมจิทั้งหมด
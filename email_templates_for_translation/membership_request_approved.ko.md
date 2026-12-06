---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
{{ tier_name }} 멤버십이 승인되었습니다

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
        <mj-text font-size="26px" font-weight="bold" color="#ffffff" align="center">
          {{ tier_name }}에 오신 것을 환영합니다
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">{{ first_name }}님, 안녕하세요.</mj-text>
        <mj-text>
          좋은 소식입니다 — {{ store_name }}에서 {{ tier_name }}에 가입하려는 요청이 승인되었습니다.
          이제 회원 혜택이 활성화되었습니다.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Welcome to {{ tier_name }}

Hi {{ first_name }},

Good news — your request to join {{ tier_name }} at {{ store_name }} has been approved. Your member benefits are active now.

{{ review_note }}

Need help? Contact {{ support_email }}
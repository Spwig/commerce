---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
{{ tier_name }} 멤버십 요청에 대한 업데이트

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
        <mj-text font-size="16px">{{ first_name }}님, 안녕하세요,</mj-text>
        <mj-text>
          {{ store_name }}의 {{ tier_name }}에 관심을 가져주셔서 감사합니다. 현재 시점에서 멤버십 요청을 승인할 수 없습니다.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ tier_name }} 멤버십 요청에 대한 업데이트

{{ first_name }}님, 안녕하세요,

{{ store_name }}의 {{ tier_name }}에 관심을 가져주셔서 감사합니다. 현재 시점에서 멤버십 요청을 승인할 수 없습니다.

{{ review_note }}

도움이 필요하신가요? {{ support_email }}으로 문의해 주세요.
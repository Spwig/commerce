---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
{{ tier_name }}에 참여하라는 {{ store_name }}의 초대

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
          초대되었습니다
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          {{ store_name }}의 {{ tier_name }}에 참여하세요
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">{{ first_name|default:'고객님' }}, 안녕하세요.</mj-text>
        <mj-text>
          {{ invited_by }} 님이 {{ store_name }}에서 {{ tier_name }} 회원이 되시라고 초대하셨습니다.
          초대를 수락하여 회원 혜택을 누리세요.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="초대 수락" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          이 초대는 {{ expires_at }}까지 유효합니다. 예상치 못한 이메일이라면 무시하셔도 됩니다.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ tier_name }}에 참여하라는 {{ store_name }}의 초대

{{ first_name|default:'고객님' }}, 안녕하세요.

{{ invited_by }} 님이 {{ store_name }}에서 {{ tier_name }} 회원이 되시라고 초대하셨습니다. 초대를 수락하여 회원 혜택을 누리세요.

초대 수락: {{ accept_url }}

이 초대는 {{ expires_at }}까지 유효합니다. 예상치 못한 이메일이라면 무시하셔도 됩니다.

도움이 필요하신가요? {{ support_email }}으로 문의하세요.
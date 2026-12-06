---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
あなたの {{ tier_name }} メンバーシップが承認されました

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
          {{ tier_name }} へようこそ
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">{{ first_name }} 様、こんにちは、</mj-text>
        <mj-text>
          お知らせです — {{ store_name }} における {{ tier_name }} への参加申請が承認されました。
          メンバー特典が現在有効になっています。
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ tier_name }} へようこそ

{{ first_name }} 様、こんにちは、

お知らせです — {{ store_name }} における {{ tier_name }} への参加申請が承認されました。メンバー特典が現在有効になっています。

{{ review_note }}

お手伝いが必要ですか？ {{ support_email }} までお問い合わせください
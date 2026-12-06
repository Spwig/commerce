---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
{{ tier_name }} に参加するよう {{ store_name }} から招待されています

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
          招待状
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          {{ store_name }} の {{ tier_name }} に参加する
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">{{ first_name|default:'お客様' }} 様、</mj-text>
        <mj-text>
          {{ invited_by }} 様より、{{ store_name }} の {{ tier_name }} メンバーとして参加するよう招待されています。
          招待を受け入れることで、メンバー特典が利用可能になります。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="招待を受け入れる" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          この招待の有効期限は {{ expires_at }} です。意図しないメールであれば、無視していただいて構いません。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ tier_name }} に参加するよう {{ store_name }} から招待されています

{{ first_name|default:'お客様' }} 様、

{{ invited_by }} 様より、{{ store_name }} の {{ tier_name }} メンバーとして参加するよう招待されています。招待を受け入れることで、メンバー特典が利用可能になります。

招待を受け入れる: {{ accept_url }}

この招待の有効期限は {{ expires_at }} です。意図しないメールであれば、無視していただいて構いません。

ご質問がある場合は、{{ support_email }} までお問い合わせください。